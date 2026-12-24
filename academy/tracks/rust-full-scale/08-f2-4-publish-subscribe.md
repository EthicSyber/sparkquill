---
title: "F2.4: Messages to whoever listens"
group: "Level 2: Running (emberwire)"
summary: "Publish and subscribe: the server sends without being asked. That needs two waits at once, a queue for each listener, and an answer to the hardest question: what if somebody doesn't listen fast enough?"
tags: [rust, networking]
---
## What you'll build

One client listens, and another one sends:

```text
$ redis-cli -p 6380 subscribe alarms
subscribe
alarms
1
message
alarms
server room is on fire
```

```text
$ redis-cli -p 6380 publish alarms "server room is on fire"
1
```

The `1` says how many were reached. (In a terminal, `redis-cli` adds numbers and quotation marks around all this.)

## What you'll learn

- Waiting for two things at the same time with `select!`
- **Cancel safety**: which waits can be given up, and which ones lose data
- Queues between tasks, and why "unlimited" is never the right size
- Cleaning up with `Drop`, however a connection ends
- Splitting an `enum` so that a case that can't happen can't be written

## The plan

So far, each connection was a loop of question and answer, and nothing happened without a question. A listener is different. Its connection has to wait for **two** things: the client might say something, and somebody else might publish a message.

There are three parts:

```text
publisher's task ──▶ Hub ──▶ queue ──▶ listener's task ──▶ network
                          └▶ queue ──▶ listener's task ──▶ network
```

The `Hub` knows who listens to what. Each listener has a queue of its own. A publisher only puts the message into the queues, and never waits for anybody's network.

## Step 1: the hub

```rust
/// A listener that lets more than this pile up is disconnected.
pub const MAX_WAITING: usize = 8 * 1024 * 1024;

type Channel = Box<[u8]>;
type Frame = Arc<[u8]>;

#[derive(Default)]
pub struct Hub(Mutex<Lists>);

#[derive(Default)]
struct Lists {
    next_id: u64,
    listeners: HashMap<u64, Listener>,
    channels: HashMap<Channel, HashSet<u64>>,
}

struct Listener {
    queue: UnboundedSender<Frame>,
    /// Bytes in the queue.
    waiting: Arc<AtomicUsize>,
}
```

Two maps again: listeners by number, and for each channel the numbers of its listeners.

```rust
    /// Puts a message into the queue of each listener, and never waits for one.
    /// Returns how many there were.
    pub fn publish(&self, channel: &[u8], message: &[u8]) -> usize {
        let mut lists = self.lists();
        let Lists {
            listeners,
            channels,
            ..
        } = &mut *lists;
        let Some(ids) = channels.get(channel) else {
            return 0;
        };
        let mut frame = Vec::new();
        frame.array(3);
        frame.bulk(b"message");
        frame.bulk(channel);
        frame.bulk(message);
        let frame: Frame = frame.into();
        let mut reached = 0;
        for id in ids {
            let Some(listener) = listeners.get(id) else {
                continue;
            };
            let before = listener.waiting.fetch_add(frame.len(), Ordering::Relaxed);
            if before > MAX_WAITING {
                // Without its sender, the listener's queue ends, and it hangs up.
                listeners.remove(id);
            } else if listener.queue.send(Arc::clone(&frame)).is_ok() {
                reached += 1;
            }
        }
        reached
    }
}
```

The message is put into its final form **once**, as an `Arc<[u8]>`. A thousand listeners share the same bytes, and each queue holds only a pointer. So the publisher has very little to do for each listener.

The channel is an `UnboundedSender`, a queue without a limit. Right next to it, though, is our own limit, and we'll get to it.

## Step 2: a mailbox that cleans up after itself

```rust
impl Drop for Mailbox {
    fn drop(&mut self) {
        let mut lists = self.hub.lists();
        lists.listeners.remove(&self.id);
        for channel in &self.channels {
            lists.leave(self.id, channel);
        }
    }
}
```

A connection can end in many ways: the client says goodbye, the cable is pulled, a time limit is over, a panic. If you had to call `hub.leave(id)` in each case, you'd forget one, and dead listeners would pile up in the lists. `Drop` runs in *all* of these cases. The mailbox belongs to the connection's task, and when that ends, the mailbox goes, and with it every entry.

`leave` also removes a channel that has nobody left. Otherwise a client could fill the memory with a million names that nobody uses.

## Step 3: wait for two things

```rust
/// Talks to one client until it leaves.
pub(crate) async fn talk(mut stream: TcpStream, shared: Arc<Shared>) -> io::Result<()> {
    stream.set_nodelay(true)?;
    let limits = shared.limits.clone();
    let mut session = Session::new(shared);
    let mut input = Vec::new();
    let mut out = Vec::new();
    let mut need = 1;
    loop {
        if input.len() < need {
            input.reserve(CHUNK);
            // Only the waiting is in here. Whichever isn't ready is dropped, and must lose nothing.
            match &mut session.mailbox {
                None => {
                    if timeout(limits.idle, stream.read_buf(&mut input)).await?? == 0 {
                        return Ok(());
                    }
                }
                Some(mailbox) => tokio::select! {
                    read = stream.read_buf(&mut input) => {
                        if read? == 0 {
                            return Ok(());
                        }
                    }
                    kept_up = mailbox.receive(&mut out, ENOUGH) => {
                        if !kept_up {
                            return Err(io::Error::other("listener was too slow"));
                        }
                    }
                },
            }
        }
        if input.len() >= need {
            match session.answer(&input, &mut out) {
                Ok(Progress { used, need: more }) => {
                    input.drain(..used);
                    need = more;
                }
                Err(error) => {
                    out.error(&format!("ERR {error}"));
                    return timeout(limits.write, stream.write_all(&out)).await?;
                }
            }
        }
        timeout(limits.write, stream.write_all(&out)).await??;
        out.clear();
        if need < KEEP {
            input.shrink_to(KEEP);
            out.shrink_to(KEEP);
        }
    }
}
```

`select!` waits for all its branches at once. The first one that's ready wins, **and the others are dropped in the middle of their work.** This is the most important sentence in this lesson. In the next round, they're started again from the beginning. So every branch must be something that can be given up without losing anything. That's called **cancel safe**.

- `read_buf` is cancel safe. Either it has read something, and then it's finished, or it hasn't.
- `recv` on a queue is cancel safe as well: a message is either taken out or still inside.
- `write_all` is **not**. If it's dropped halfway, half the bytes are gone, and nobody knows which half. That's why sending happens outside of the `select!`.

## Break it: a read that forgets

What happens with `read_exact`, which waits until a whole number of bytes has arrived? A client sends 10 bytes in four parts, and next to the read, there's a clock:

```rust
let mut buffer = [0; 10];
loop {
    tokio::select! {
        read = stream.read_exact(&mut buffer) => { read?; println!("{buffer:?}"); }
        _ = ticks.tick() => println!("tick"),
    }
}
```

```text
tick
tick
tick
tick
```

The ten bytes never show up. With every tick, `read_exact` is dropped, together with its knowledge that it already has three bytes. The next one starts again from zero and waits for ten *new* ones.

Without the ticks, this code works. With few of them, it works almost always. In a real server, that's a connection that "sometimes gets stuck", when there's a lot going on.

> [!TIP]
> The documentation of each `tokio` function has a section called "Cancel safety". Read it before you put anything into a `select!`. And whenever you keep the state *outside* of the branch, as we do with `input`, the question mostly disappears.

> [!INTERVIEW]
> *"What does it mean that futures in Rust are lazy, and what follows for cancelling?"* A future does something only while somebody polls it. So stopping it is easy: drop it. It ends at the `await` where it is, without an error and without a last word, and only its `Drop`s run. Then name an example of what can be lost, such as half a `write_all`.

## Step 4: the one who doesn't keep up

A listener subscribes and stops reading. Its queue grows. 50,000 messages of 10 KB each, with an unlimited queue:

```text
no limit:         480 MB of memory, and more with every message
limit of 8 MB:     11 MB of memory, and the listener is gone
```

There are four things you can do with somebody who doesn't keep up, and every system for messages has to choose one:

| Choice | What it costs |
|---|---|
| Wait for them | One slow listener stops the publisher, and so everybody |
| Keep everything | The memory is full at some point |
| Throw messages away | They miss something and never find out |
| Throw *them* out | They have to connect again, but they know it |

We take the last one, as Redis does. The listener notices the closed connection, and it can connect again and ask for the current state. A gap that nobody knows about is worse than an error.

Now look at `publish` again. It counts **bytes** and not messages, because 1,000 messages can have 10 KB or 8 GB. Whoever has too much waiting is removed from `listeners`. With that, its sender is dropped, `recv` returns `None` at the other end, `receive` returns `false`, and the connection hangs up. Nobody has to send a "you're out" message through a queue that's full.

```rust
async fn a_listener_that_does_not_read_is_thrown_out() {
    let hub = Arc::new(Hub::default());
    let mut slow = hub.join();
    let mut quick = hub.join();
    slow.subscribe(b"news");
    quick.subscribe(b"news");
    let message = vec![b'x'; 1024 * 1024];
    let mut out = Vec::new();
    let reached: Vec<usize> = (0..12).map(|_| hub.publish(b"news", &message)).collect();
    assert_eq!(reached, [2, 2, 2, 2, 2, 2, 2, 2, 0, 0, 0, 0]);
    assert!(quick.receive(&mut out, usize::MAX).await);
    assert!(!quick.receive(&mut out, usize::MAX).await);
    drop(slow);
}
```

> [!NOTE]
> `Ordering::Relaxed` on the counter: it's only a number, and nothing else depends on it. The messages themselves go through the queue, which takes care of the order. What the other orderings are for is a subject of level 3.

## Step 5: make the impossible unwritable

A client that listens may only subscribe, unsubscribe and ping. And `PUBLISH` isn't a matter for the data at all. In the first version, `Db::run` got every command and had this at the end:

```rust
Command::Publish(..) | Command::Subscribe(..) | Command::Unsubscribe(..) => {
    unreachable!("handled before")
}
```

It's true today. In half a year, somebody adds a command, forgets the place "before", and the server panics as soon as a client sends it. So the type was split instead:

```rust
pub enum Command<'a> {
    Ping(Option<&'a [u8]>),
    Publish(&'a [u8], &'a [u8]),
    Subscribe(&'a [&'a [u8]]),
    Unsubscribe(&'a [&'a [u8]]),
    Data(Data<'a>),
}

/// The commands that only need the data.
#[derive(Debug, PartialEq)]
pub enum Data<'a> {
    Get(&'a [u8]),
    Set {
        key: &'a [u8],
        value: &'a [u8],
        lives: Option<Millis>,
    },
    Del(&'a [&'a [u8]]),
    Exists(&'a [&'a [u8]]),
    Incr(&'a [u8]),
    Expire(&'a [u8], Millis),
    Persist(&'a [u8]),
    Ttl(&'a [u8]),
    Size,
}

#[derive(Debug, PartialEq, thiserror::Error)]
pub enum CommandError {
    #[error("ERR unknown command '{0}'")]
    Unknown(String),
    #[error("ERR wrong number of arguments for '{0}' command")]
    Count(String),
    #[error("ERR syntax error")]
    Syntax,
    #[error("ERR invalid expire time")]
    Time,
}
```

`Db::run` takes a `Data` now. There's no arm for the others, because there *are* no others. The `unreachable!` is gone, and the compiler checks what used to be a promise.

What a client may do depends on its state, and that has moved into a file of its own:

```rust
/// Answers what's in `input`. Never waits.
pub fn answer(&mut self, input: &[u8], out: &mut Vec<u8>) -> Result<Progress, ProtocolError> {
    let shared = Arc::clone(&self.shared);
    // Always in this order: first the data, then (in `publish`) the hub.
    let mut db = shared.db();
    let now = now();
    answer(input, out, |command, out| match *command {
        Command::Subscribe(channels) => self.subscribe(channels, out),
        Command::Unsubscribe(channels) => self.unsubscribe(channels, out),
        Command::Ping(None) => out.simple("PONG"),
        Command::Ping(Some(text)) => out.bulk(text),
        _ if self.mailbox.is_some() => {
            out.error("ERR only SUBSCRIBE, UNSUBSCRIBE and PING are allowed while listening");
        }
        Command::Publish(channel, message) => {
            out.int(shared.hub.publish(channel, message) as i64);
        }
        Command::Data(ref data) => db.run(data, now, out),
    })
}
```

`answer` in `lib.rs` now gets a closure that runs the command. So it knows nothing about databases and hubs any more, only about finding requests and stopping in time.

Two locks are held at the same time here, `Db` and `Hub`. That's a danger: if one task takes them in one order and another task in the other, they wait for each other for ever. The comment names the order, and it holds because the hub never asks for the database.

## Practice

**1.** The network of a listener fails for five seconds, and then it connects again. Which messages does it get?

:::answer
Only the ones from after its new `SUBSCRIBE`. This kind of messaging is "at most once": it's fast, and nothing is stored for anybody who isn't there. It's right for "something has changed, look again". It's wrong for "this order was paid". For that, you need messages that are stored until they're confirmed.
:::

**2.** Write `Hub::listeners`, which says how many listen to a channel. How would you turn it into a command?

:::solution
```rust
/// How many listen to a channel.
pub fn listeners(&self, channel: &[u8]) -> usize {
    self.lists().channels.get(channel).map_or(0, HashSet::len)
}
```

It belongs to `Command` and not to `Data`, because the database doesn't know the answer. In Redis it's called `PUBSUB NUMSUB`. The parser gets `(b"pubsub", [what, channel]) if what.eq_ignore_ascii_case(b"numsub")`, and `session.rs` calls the function.
:::

**3.** Why doesn't a listener have the time limit of five minutes for being silent?

:::answer
It's a listener's job to say nothing. But that opens a hole: a listener whose machine was switched off stays in the lists until the next message to it fails. If no message comes, that's never. Many programs send a small sign of life every 30 seconds for this reason, and hang up if nothing comes back. `PING` is allowed while listening so that clients can do that.
:::

## The project so far

`resp.rs`, `db.rs` (apart from the name `Data`) and `main.rs` stay as they were.

:::solution src/hub.rs
```rust
//! Who listens to what, and the queues between them.

use crate::resp::Reply;
use std::collections::{HashMap, HashSet};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
use tokio::sync::mpsc::{self, UnboundedReceiver, UnboundedSender};

/// A listener that lets more than this pile up is disconnected.
pub const MAX_WAITING: usize = 8 * 1024 * 1024;

type Channel = Box<[u8]>;
type Frame = Arc<[u8]>;

#[derive(Default)]
pub struct Hub(Mutex<Lists>);

#[derive(Default)]
struct Lists {
    next_id: u64,
    listeners: HashMap<u64, Listener>,
    channels: HashMap<Channel, HashSet<u64>>,
}

struct Listener {
    queue: UnboundedSender<Frame>,
    /// Bytes in the queue.
    waiting: Arc<AtomicUsize>,
}

impl Hub {
    fn lists(&self) -> MutexGuard<'_, Lists> {
        self.0.lock().unwrap_or_else(PoisonError::into_inner)
    }

    pub fn join(self: &Arc<Self>) -> Mailbox {
        let (sender, queue) = mpsc::unbounded_channel();
        let waiting = Arc::new(AtomicUsize::new(0));
        let mut lists = self.lists();
        lists.next_id += 1;
        let id = lists.next_id;
        let listener = Listener {
            queue: sender,
            waiting: Arc::clone(&waiting),
        };
        lists.listeners.insert(id, listener);
        Mailbox {
            id,
            hub: Arc::clone(self),
            queue,
            waiting,
            channels: HashSet::new(),
        }
    }

    /// Puts a message into the queue of each listener, and never waits for one.
    /// Returns how many there were.
    pub fn publish(&self, channel: &[u8], message: &[u8]) -> usize {
        let mut lists = self.lists();
        let Lists {
            listeners,
            channels,
            ..
        } = &mut *lists;
        let Some(ids) = channels.get(channel) else {
            return 0;
        };
        let mut frame = Vec::new();
        frame.array(3);
        frame.bulk(b"message");
        frame.bulk(channel);
        frame.bulk(message);
        let frame: Frame = frame.into();
        let mut reached = 0;
        for id in ids {
            let Some(listener) = listeners.get(id) else {
                continue;
            };
            let before = listener.waiting.fetch_add(frame.len(), Ordering::Relaxed);
            if before > MAX_WAITING {
                // Without its sender, the listener's queue ends, and it hangs up.
                listeners.remove(id);
            } else if listener.queue.send(Arc::clone(&frame)).is_ok() {
                reached += 1;
            }
        }
        reached
    }
}

/// One listener's end. Dropping it takes the listener off every list.
pub struct Mailbox {
    id: u64,
    hub: Arc<Hub>,
    queue: UnboundedReceiver<Frame>,
    waiting: Arc<AtomicUsize>,
    channels: HashSet<Channel>,
}

impl Mailbox {
    /// Returns how many channels it listens to now.
    pub fn subscribe(&mut self, channel: &[u8]) -> usize {
        self.channels.insert(channel.into());
        let mut lists = self.hub.lists();
        lists
            .channels
            .entry(channel.into())
            .or_default()
            .insert(self.id);
        self.channels.len()
    }

    pub fn unsubscribe(&mut self, channel: &[u8]) -> usize {
        self.channels.remove(channel);
        self.hub.lists().leave(self.id, channel);
        self.channels.len()
    }

    pub fn channels(&self) -> &HashSet<Channel> {
        &self.channels
    }

    /// Waits for at least one message and takes what's there, up to about `max` bytes.
    /// `false` if this listener was too slow and has been thrown out.
    pub async fn receive(&mut self, out: &mut Vec<u8>, max: usize) -> bool {
        let Some(mut frame) = self.queue.recv().await else {
            return false;
        };
        loop {
            self.waiting.fetch_sub(frame.len(), Ordering::Relaxed);
            out.extend_from_slice(&frame);
            if out.len() >= max {
                return true;
            }
            match self.queue.try_recv() {
                Ok(next) => frame = next,
                Err(_) => return true,
            }
        }
    }
}

impl Drop for Mailbox {
    fn drop(&mut self) {
        let mut lists = self.hub.lists();
        lists.listeners.remove(&self.id);
        for channel in &self.channels {
            lists.leave(self.id, channel);
        }
    }
}

impl Lists {
    fn leave(&mut self, id: u64, channel: &[u8]) {
        if let Some(ids) = self.channels.get_mut(channel) {
            ids.remove(&id);
            if ids.is_empty() {
                self.channels.remove(channel);
            }
        }
    }
}
```
:::

:::solution src/session.rs
```rust
//! What one client is allowed to do right now, and what its requests lead to.

use crate::command::Command;
use crate::db::now;
use crate::hub::Mailbox;
use crate::resp::{ProtocolError, Reply};
use crate::server::Shared;
use crate::{Progress, answer};
use std::sync::Arc;

pub(crate) struct Session {
    shared: Arc<Shared>,
    /// Only for a client that has subscribed to something.
    pub mailbox: Option<Mailbox>,
}

impl Session {
    pub fn new(shared: Arc<Shared>) -> Self {
        Session {
            shared,
            mailbox: None,
        }
    }

    /// Answers what's in `input`. Never waits.
    pub fn answer(&mut self, input: &[u8], out: &mut Vec<u8>) -> Result<Progress, ProtocolError> {
        let shared = Arc::clone(&self.shared);
        // Always in this order: first the data, then (in `publish`) the hub.
        let mut db = shared.db();
        let now = now();
        answer(input, out, |command, out| match *command {
            Command::Subscribe(channels) => self.subscribe(channels, out),
            Command::Unsubscribe(channels) => self.unsubscribe(channels, out),
            Command::Ping(None) => out.simple("PONG"),
            Command::Ping(Some(text)) => out.bulk(text),
            _ if self.mailbox.is_some() => {
                out.error("ERR only SUBSCRIBE, UNSUBSCRIBE and PING are allowed while listening");
            }
            Command::Publish(channel, message) => {
                out.int(shared.hub.publish(channel, message) as i64);
            }
            Command::Data(ref data) => db.run(data, now, out),
        })
    }

    fn subscribe(&mut self, channels: &[&[u8]], out: &mut Vec<u8>) {
        let mailbox = self.mailbox.get_or_insert_with(|| self.shared.hub.join());
        for channel in channels {
            let count = mailbox.subscribe(channel);
            confirm(b"subscribe", Some(channel), count, out);
        }
    }

    /// Without any names, it leaves all channels.
    fn unsubscribe(&mut self, channels: &[&[u8]], out: &mut Vec<u8>) {
        let Some(mailbox) = &mut self.mailbox else {
            return confirm(b"unsubscribe", channels.first().copied(), 0, out);
        };
        let all: Vec<Box<[u8]>> = match channels {
            [] => mailbox.channels().iter().cloned().collect(),
            some => some.iter().map(|&name| name.into()).collect(),
        };
        for channel in &all {
            let count = mailbox.unsubscribe(channel);
            confirm(b"unsubscribe", Some(channel), count, out);
        }
        if mailbox.channels().is_empty() {
            self.mailbox = None;
        }
    }
}

fn confirm(what: &[u8], channel: Option<&[u8]>, count: usize, out: &mut Vec<u8>) {
    out.array(3);
    out.bulk(what);
    match channel {
        Some(name) => out.bulk(name),
        None => out.nil(),
    }
    out.int(count as i64);
}
```
:::

:::solution src/command.rs
```rust
//! From a list of words to a command that makes sense.

use crate::db::Millis;

#[derive(Debug, PartialEq)]
pub enum Command<'a> {
    Ping(Option<&'a [u8]>),
    Publish(&'a [u8], &'a [u8]),
    Subscribe(&'a [&'a [u8]]),
    Unsubscribe(&'a [&'a [u8]]),
    Data(Data<'a>),
}

/// The commands that only need the data.
#[derive(Debug, PartialEq)]
pub enum Data<'a> {
    Get(&'a [u8]),
    Set {
        key: &'a [u8],
        value: &'a [u8],
        lives: Option<Millis>,
    },
    Del(&'a [&'a [u8]]),
    Exists(&'a [&'a [u8]]),
    Incr(&'a [u8]),
    Expire(&'a [u8], Millis),
    Persist(&'a [u8]),
    Ttl(&'a [u8]),
    Size,
}

#[derive(Debug, PartialEq, thiserror::Error)]
pub enum CommandError {
    #[error("ERR unknown command '{0}'")]
    Unknown(String),
    #[error("ERR wrong number of arguments for '{0}' command")]
    Count(String),
    #[error("ERR syntax error")]
    Syntax,
    #[error("ERR invalid expire time")]
    Time,
}

impl<'a> Command<'a> {
    pub fn parse(args: &'a [&'a [u8]]) -> Result<Self, CommandError> {
        let (name, args) = args.split_first().ok_or(CommandError::Unknown("".into()))?;
        let name = name.to_ascii_lowercase();
        Ok(match (name.as_slice(), args) {
            (b"ping", []) => Command::Ping(None),
            (b"ping", [text]) => Command::Ping(Some(text)),
            (b"publish", [channel, message]) => Command::Publish(channel, message),
            (b"subscribe", channels @ [_, ..]) => Command::Subscribe(channels),
            (b"unsubscribe", channels) => Command::Unsubscribe(channels),
            (b"ping" | b"publish" | b"subscribe", _) => {
                return Err(CommandError::Count(readable(&name)));
            }
            _ => Command::Data(Data::parse(&name, args)?),
        })
    }
}

impl<'a> Data<'a> {
    fn parse(name: &[u8], args: &'a [&'a [u8]]) -> Result<Self, CommandError> {
        Ok(match (name, args) {
            (b"get", [key]) => Data::Get(key),
            (b"set", [key, value, options @ ..]) => {
                let lives = match options {
                    [] => None,
                    [unit, time] if unit.eq_ignore_ascii_case(b"ex") => Some(millis(time, 1000)?),
                    [unit, time] if unit.eq_ignore_ascii_case(b"px") => Some(millis(time, 1)?),
                    _ => return Err(CommandError::Syntax),
                };
                Data::Set { key, value, lives }
            }
            (b"expire", [key, time]) => Data::Expire(key, millis(time, 1000)?),
            (b"pexpire", [key, time]) => Data::Expire(key, millis(time, 1)?),
            (b"persist", [key]) => Data::Persist(key),
            (b"ttl", [key]) => Data::Ttl(key),
            (b"del", keys @ [_, ..]) => Data::Del(keys),
            (b"exists", keys @ [_, ..]) => Data::Exists(keys),
            (b"incr", [key]) => Data::Incr(key),
            (b"dbsize", []) => Data::Size,
            (
                b"get" | b"set" | b"del" | b"exists" | b"incr" | b"expire" | b"pexpire"
                | b"persist" | b"ttl" | b"dbsize",
                _,
            ) => return Err(CommandError::Count(readable(name))),
            _ => return Err(CommandError::Unknown(readable(name))),
        })
    }
}

/// A time that's more than zero and that can be added to the clock without going over the end.
fn millis(text: &[u8], unit: Millis) -> Result<Millis, CommandError> {
    let number = str::from_utf8(text).ok().and_then(|text| text.parse().ok());
    number
        .and_then(|number: u64| number.checked_mul(unit))
        .filter(|millis| (1..=Millis::MAX / 2).contains(millis))
        .ok_or(CommandError::Time)
}

/// The start of what a stranger sent, safe to show.
fn readable(name: &[u8]) -> String {
    name[..name.len().min(64)].escape_ascii().to_string()
}
```
:::

:::solution src/lib.rs
```rust
//! A server that speaks Redis's protocol.

pub mod command;
mod conn;
pub mod db;
pub mod hub;
pub mod resp;
pub mod server;
mod session;

use command::Command;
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

/// Finds the requests in `input` and has them run, until there is no whole one left or `out` is full.
pub fn answer(
    input: &[u8],
    out: &mut Vec<u8>,
    mut run: impl FnMut(&Command<'_>, &mut Vec<u8>),
) -> Result<Progress, ProtocolError> {
    let mut used = 0;
    while out.len() < ENOUGH {
        match resp::parse(&input[used..])? {
            Parsed::Request { args, used: len } => {
                used += len;
                match Command::parse(&args) {
                    Ok(command) => run(&command, out),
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
use crate::db::{Db, now};
use crate::hub::Hub;
use std::io;
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
use std::time::Duration;
use tokio::io::AsyncWriteExt;
use tokio::net::TcpListener;
use tokio::sync::Semaphore;
use tokio::task::yield_now;
use tokio::time::{MissedTickBehavior, interval, sleep, timeout};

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

/// Removes expired values. A few at a time, so that clients get the lock in between.
async fn sweep(shared: Arc<Shared>) {
    const AT_ONCE: usize = 500;
    let mut ticks = interval(Duration::from_millis(100));
    ticks.set_missed_tick_behavior(MissedTickBehavior::Delay);
    loop {
        ticks.tick().await;
        while shared.db().sweep(now(), AT_ONCE) == AT_ONCE {
            yield_now().await;
        }
    }
}

/// What all clients share.
pub(crate) struct Shared {
    db: Mutex<Db>,
    pub hub: Arc<Hub>,
    pub limits: Limits,
}

impl Shared {
    pub fn db(&self) -> MutexGuard<'_, Db> {
        self.db.lock().unwrap_or_else(PoisonError::into_inner)
    }
}

/// Serves clients for ever.
pub async fn serve(listener: TcpListener, limits: Limits) {
    let places = Arc::new(Semaphore::new(limits.clients));
    let shared = Arc::new(Shared {
        db: Mutex::default(),
        hub: Arc::default(),
        limits,
    });
    tokio::spawn(sweep(Arc::clone(&shared)));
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
            if let Err(error) = conn::talk(stream, shared).await
                && error.kind() != io::ErrorKind::ConnectionReset
            {
                eprintln!("client gone: {error}");
            }
        });
    }
}
```
:::

:::solution tests/server.rs
```rust
#![allow(clippy::unwrap_used)]

use emberwire::hub::Hub;
use emberwire::server::{Limits, serve};
use std::net::SocketAddr;
use std::sync::Arc;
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

#[tokio::test]
async fn messages_reach_those_who_listen() {
    let address = start(Limits::default()).await;
    let mut listener = TcpStream::connect(address).await.unwrap();
    let mut sender = TcpStream::connect(address).await.unwrap();
    send(&mut sender, "PUBLISH news early").await;
    expect(&mut sender, ":0\r\n").await;
    send(&mut listener, "SUBSCRIBE news").await;
    expect(
        &mut listener,
        "*3\r\n$9\r\nsubscribe\r\n$4\r\nnews\r\n:1\r\n",
    )
    .await;
    send(&mut sender, "PUBLISH news hello").await;
    expect(&mut sender, ":1\r\n").await;
    expect(
        &mut listener,
        "*3\r\n$7\r\nmessage\r\n$4\r\nnews\r\n$5\r\nhello\r\n",
    )
    .await;

    send(&mut listener, "GET a").await;
    expect(&mut listener, "-ERR only SUBSCRIBE").await;
    drop(listener);
    // The server notices the closed connection a moment later.
    for _ in 0..100 {
        send(&mut sender, "PUBLISH news anyone?").await;
        let mut answer = [0; 4];
        sender.read_exact(&mut answer).await.unwrap();
        if &answer == b":0\r\n" {
            return;
        }
        tokio::time::sleep(Duration::from_millis(10)).await;
    }
    panic!("the listener is still on the list");
}

#[tokio::test]
async fn whoever_leaves_every_channel_can_use_everything_again() {
    let address = start(Limits::default()).await;
    let mut client = TcpStream::connect(address).await.unwrap();
    send(&mut client, "SUBSCRIBE a b").await;
    send(&mut client, "UNSUBSCRIBE").await;
    send(&mut client, "SET x 1").await;
    let mut text = Vec::new();
    while !text.ends_with(b"+OK\r\n") {
        assert!(client.read_buf(&mut text).await.unwrap() > 0);
    }
    assert!(String::from_utf8(text).unwrap().contains(":0\r\n+OK"));
}

#[tokio::test]
async fn a_listener_that_does_not_read_is_thrown_out() {
    let hub = Arc::new(Hub::default());
    let mut slow = hub.join();
    let mut quick = hub.join();
    slow.subscribe(b"news");
    quick.subscribe(b"news");
    let message = vec![b'x'; 1024 * 1024];
    let mut out = Vec::new();
    let reached: Vec<usize> = (0..12).map(|_| hub.publish(b"news", &message)).collect();
    assert_eq!(reached, [2, 2, 2, 2, 2, 2, 2, 2, 0, 0, 0, 0]);
    assert!(quick.receive(&mut out, usize::MAX).await);
    assert!(!quick.receive(&mut out, usize::MAX).await);
    drop(slow);
}
```
:::

## Self-check

> [!CHECK]
> - What happens to the branches of a `select!` that didn't win?
> - Why isn't `write_all` inside the `select!`?
> - Which four things can you do with a slow listener, and which one did we choose?
> - What does `Drop` on the mailbox save you from?

## Checkpoint

The server talks on its own now, and a listener that falls asleep costs 8 MB at most. All of it still disappears when the program ends. Next, [F2.5](/tracks/rust-full-scale/f2-5-nothing-forgotten) writes it down, and then kills the server in the middle of its work.
