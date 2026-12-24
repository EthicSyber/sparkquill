---
title: "F2.3: Values that expire"
group: "Level 2: Running (emberwire)"
summary: "Sessions, codes and caches should vanish by themselves. Do it without a timer for each value, without a pause when a million expire at once, and with tests that never wait."
tags: [rust, performance]
---
## What you'll build

```text
$ redis-cli -p 6380 set code 4711 ex 30
OK
$ redis-cli -p 6380 ttl code
(integer) 30
$ redis-cli -p 6380 get code          # half a minute later
(nil)
```

## What you'll learn

- Two collections that must always agree, and one door to both
- Removing on reading **and** removing in the background, and why you need both
- Handing time in as an argument, so that tests don't wait
- Work in small portions, so that nobody notices it
- Testing against a model that's too simple to be wrong

## The plan

There's an obvious solution: whenever a value with a time is stored, start a task that sleeps and then removes it. Let's see first why that's wrong.

## Break it: one timer for each value

```rust
fn set(db: &Db, key: &str, value: &str, lives: Duration) {
    db.lock().unwrap().insert(key.to_owned(), value.to_owned());
    let (db, key) = (Arc::clone(db), key.to_owned());
    tokio::spawn(async move {
        tokio::time::sleep(lives).await;
        db.lock().unwrap().remove(&key);
    });
}
```

Store `tea` for 100 milliseconds, and after 50 store it again for a whole second. Look after 150:

```text
None
```

The value should be there for almost another second. But the *first* timer is still running. It wakes up, finds a value called `tea`, and removes it. It doesn't know that it's a different one. In a real program, that's a session that ends although the user has just clicked something. It happens now and then, and nobody can reproduce it.

And there's a price. A million of these sleeping tasks take **366 MB**, before a single value is stored.

You could repair the first problem with a number for each version of a value. The second one stays. So turn it round: don't have a million things that each wait for their time, have **one** that knows what's next.

## Step 1: two collections, one door

```rust
struct Value {
    bytes: Box<[u8]>,
    /// From this moment on, the value isn't there any more.
    expires: Option<Millis>,
}

#[derive(Default)]
pub struct Db {
    values: HashMap<Arc<[u8]>, Value>,
    /// The same keys again, the next one to expire first. Only those that expire.
    deadlines: BTreeSet<(Millis, Arc<[u8]>)>,
}
```

- `values` answers "what's in `tea`?"
- `deadlines` answers "what expires next?". A `BTreeSet` is always sorted, and pairs are sorted by their first half, so the next one to go is always at the front.

Both hold the key. With `Arc<[u8]>` it's in memory once, and both only point at it.

Two collections about the same thing are dangerous, because one day somebody changes only one of them. So there's exactly one function that stores and one that removes, and everything else goes through these:

```rust
/// The only way to store one: both collections change together.
fn put(&mut self, key: &[u8], bytes: Box<[u8]>, expires: Option<Millis>) {
    let key = self.forget(key).map_or_else(|| key.into(), |(key, _)| key);
    if let Some(at) = expires {
        self.deadlines.insert((at, Arc::clone(&key)));
    }
    self.values.insert(key, Value { bytes, expires });
}

fn forget(&mut self, key: &[u8]) -> Option<(Arc<[u8]>, Value)> {
    let (key, value) = self.values.remove_entry(key)?;
    if let Some(at) = value.expires {
        self.deadlines.remove(&(at, Arc::clone(&key)));
    }
    Some((key, value))
}
```

`put` begins with `forget`, which takes out the old deadline together with the old value. That's the bug from above, solved in a place where nobody can forget it.

## Step 2: never show what's expired

```rust
/// The only way to read a value: an expired one is never seen, even if it's still there.
fn get(&self, key: &[u8], now: Millis) -> Option<&Value> {
    let value = self.values.get(key)?;
    value.expires.is_none_or(|at| at > now).then_some(value)
}
```

A value with a deadline in the past is treated as if it weren't there, even if nobody has removed it yet. So answers are right to the millisecond, however lazy the cleaning is. This also means that cleaning has only one purpose, which is to free memory. It may be late, and it may take its time.

## Step 3: sweep in small portions

```rust
/// Removes up to `max` expired values and returns how many it were.
pub fn sweep(&mut self, now: Millis, max: usize) -> usize {
    for done in 0..max {
        match self.deadlines.pop_first() {
            Some((at, key)) if at <= now => {
                self.values.remove(&key);
            }
            Some(later) => {
                self.deadlines.insert(later);
                return done;
            }
            None => return done,
        }
    }
    max
}
```

```rust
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
```

Why at most 500 at a time? The lock is held during `sweep`, and nobody else gets an answer. It happens often that many values expire together: a cache was filled at the start, and everything in it lives for ten minutes. Here a million values expire at the same moment, while a client asks `PING` all the time:

```text
all in one go:       worst answer 416.0 ms, median 0.11 ms
500 at a time:       worst answer   2.8 ms, median 0.11 ms
```

The total work is the same. But in the first case, the whole server stands still for almost half a second. The median shows nothing of it, and only the worst value does.

`yield_now` lets other tasks on this thread go first. `MissedTickBehavior::Delay` is for the case that a round takes longer than 100 ms. The default would then make up for all the missed ticks, without a pause, just when there's a lot to do.

## Step 4: what time is it?

`run` has a new argument, `now`. `Db` never looks at a clock itself. Whoever calls it says what time it is, and in the server that's the real time.

It looks like a detail, and it changes how you can test:

```rust
fn a_value_is_gone_at_its_deadline_and_not_before() {
    let db = &mut Db::default();
    at(db, 1000, "SET a 1 PX 500");
    assert_eq!(at(db, 1499, "GET a"), "$1 1");
    assert_eq!(at(db, 1500, "GET a"), "$-1");
    assert_eq!(at(db, 1500, "EXISTS a"), ":0");
    assert_eq!(at(db, 1500, "DEL a"), ":0");
}
```

"One millisecond before" and "exactly then" are ordinary numbers here. With a real clock, you'd have to sleep, the test would take a second, and on a busy machine it would fail now and then.

There's a second gain. All the requests in one batch see the same time. A value can't expire between two of them.

> [!NOTE]
> **Which clock?** Rust has two. `Instant` only ever goes forward, and that's what you want for measuring. But it's just a number that means nothing to another program or after a restart. `SystemTime` is the date, and somebody can change it. In F2.5 the deadlines go into a file, so they have to be dates. The price: if the clock jumps by an hour, values expire an hour too early or too late. Redis decided the same way.

## Step 5: a model that can't be wrong

A few examples are quickly written, and the bugs are in the combinations: store, store again with a time, sweep, delete, store without a time. So write a second database, as simple as possible. It's a list of everything that was ever stored, and the last entry counts:

```rust
/// The slow and simple way: a list of what was stored and until when.
#[derive(Default)]
struct Model(Vec<(u8, u8, Option<Millis>)>);

impl Model {
    fn get(&self, key: u8, now: Millis) -> Option<u8> {
        let found = self.0.iter().rfind(|(k, ..)| *k == key)?;
        found.2.is_none_or(|at| at > now).then_some(found.1)
    }
}
```

It's slow, it never forgets anything, and you can see that it's right. Now both get the same random steps, and after each one they have to agree:

```rust
fn it_behaves_like_a_simple_list(
    steps in prop::collection::vec((0..4u8, 0..5u8, 0..9u8, 0..40u64, 0..15u64), 0..80),
) {
    let (mut db, mut model, mut now) = (Db::default(), Model::default(), 0);
    for (what, key, value, lives, passes) in steps {
        now += passes;
        match what {
            0 => {
                at(&mut db, now, &format!("SET {key} {value}"));
                model.0.push((key, value, None));
            }
            1 => {
                at(&mut db, now, &format!("SET {key} {value} PX {}", lives + 1));
                model.0.push((key, value, Some(now + lives + 1)));
            }
            2 => {
                at(&mut db, now, &format!("DEL {key}"));
                model.0.retain(|(k, ..)| *k != key);
            }
            _ => {
                db.sweep(now, usize::from(value));
            }
        }
        for key in 0..5 {
            let expected = model.get(key, now).map_or("$-1".to_owned(), |v| format!("$1 {v}"));
            prop_assert_eq!(at(&mut db, now, &format!("GET {key}")), expected);
        }
    }
    db.sweep(now + 1000, usize::MAX);
    let left = (0..5).filter(|key| model.get(*key, now + 1000).is_some()).count();
    prop_assert_eq!(at(&mut db, now, "DBSIZE"), format!(":{left}"));
}
```

The end is important. After a sweep in the far future, `DBSIZE` must be exactly the number of values without a deadline. If `put` ever forgot an old deadline, or `sweep` missed a value, this number would be wrong.

> [!INTERVIEW]
> *"How would you expire a million sessions?"* Say that there are two questions. *When is it gone for the user?* Check it when it's read, so it's exact. *When is the memory free?* Clean up in the background, in small portions, sorted by deadline. Then say how long the lock is held at most.

## Practice

**1.** What does `INCR` do with a value that has a deadline? What does `SET`? Why the difference?

:::answer
`INCR` keeps the deadline, because it changes a value that's already there. That's how you count attempts within a minute: the first `INCR` creates the counter, `EXPIRE` gives it a minute, and the following ones don't make it longer. `SET` stores something new, so the old deadline is gone.
:::

**2.** Add `SETNX key value`: store it only if there's nothing yet, and answer with 1 or 0.

:::hint
What should happen when there's a value that's expired and not removed yet?
:::

:::solution
```rust
Command::SetNew(key, value) => {
    let free = self.get(key, now).is_none();
    if free {
        self.put(key, value.into(), None);
    }
    out.int(free.into());
}
```

`self.get` treats an expired value as gone, so the hint is solved already. `self.values.contains_key(key)` would be wrong for up to 100 milliseconds after each deadline.
:::

**3.** `sweep` looks for work ten times a second, even if nothing ever expires. Would it be better to sleep until the next deadline?

:::answer
It would save ten very cheap looks a second, and it's harder than it sounds. While the task sleeps for an hour, somebody stores a value with one minute. So every `SET` would have to check whether it's the new first one, and wake the task up. Forgetting that once means that memory isn't freed. Since the answers are right without the sweeper, the simple way is good enough.
:::

## The project so far

`conn.rs` hands in `now()`, and `lib.rs` passes it on. `resp.rs` and `main.rs` stay as they were.

:::solution src/db.rs
```rust
//! The data. No network, no files, no clock: whoever calls says what time it is.

use crate::command::Command;
use crate::resp::Reply;
use std::collections::{BTreeSet, HashMap};
use std::sync::Arc;
use std::time::SystemTime;

/// Milliseconds since 1970.
pub type Millis = u64;

pub fn now() -> Millis {
    let since = SystemTime::now().duration_since(SystemTime::UNIX_EPOCH);
    since.map_or(0, |time| time.as_millis() as Millis)
}

struct Value {
    bytes: Box<[u8]>,
    /// From this moment on, the value isn't there any more.
    expires: Option<Millis>,
}

#[derive(Default)]
pub struct Db {
    values: HashMap<Arc<[u8]>, Value>,
    /// The same keys again, the next one to expire first. Only those that expire.
    deadlines: BTreeSet<(Millis, Arc<[u8]>)>,
}

impl Db {
    /// Runs one command and writes its answer.
    pub fn run(&mut self, command: &Command<'_>, now: Millis, out: &mut Vec<u8>) {
        match *command {
            Command::Ping(None) => out.simple("PONG"),
            Command::Ping(Some(text)) => out.bulk(text),
            Command::Get(key) => match self.get(key, now) {
                Some(value) => out.bulk(&value.bytes),
                None => out.nil(),
            },
            Command::Set { key, value, lives } => {
                self.put(key, value.into(), lives.map(|lives| now + lives));
                out.simple("OK");
            }
            Command::Del(keys) => {
                let gone = keys.iter().filter(|key| self.remove(key, now));
                out.int(gone.count() as i64);
            }
            Command::Exists(keys) => {
                let there = keys.iter().filter(|key| self.get(key, now).is_some());
                out.int(there.count() as i64);
            }
            Command::Incr(key) => match self.incr(key, now) {
                Some(number) => out.int(number),
                None => out.error("ERR value is not an integer or out of range"),
            },
            Command::Expire(key, lives) => {
                out.int(self.change_deadline(key, now, Some(now + lives)));
            }
            Command::Persist(key) => out.int(self.change_deadline(key, now, None)),
            Command::Ttl(key) => out.int(match self.get(key, now) {
                None => -2,
                Some(Value { expires: None, .. }) => -1,
                Some(Value {
                    expires: Some(at), ..
                }) => (at - now).div_ceil(1000) as i64,
            }),
            Command::Size => out.int(self.values.len() as i64),
        }
    }

    /// The only way to read a value: an expired one is never seen, even if it's still there.
    fn get(&self, key: &[u8], now: Millis) -> Option<&Value> {
        let value = self.values.get(key)?;
        value.expires.is_none_or(|at| at > now).then_some(value)
    }

    /// The only way to store one: both collections change together.
    fn put(&mut self, key: &[u8], bytes: Box<[u8]>, expires: Option<Millis>) {
        let key = self.forget(key).map_or_else(|| key.into(), |(key, _)| key);
        if let Some(at) = expires {
            self.deadlines.insert((at, Arc::clone(&key)));
        }
        self.values.insert(key, Value { bytes, expires });
    }

    fn forget(&mut self, key: &[u8]) -> Option<(Arc<[u8]>, Value)> {
        let (key, value) = self.values.remove_entry(key)?;
        if let Some(at) = value.expires {
            self.deadlines.remove(&(at, Arc::clone(&key)));
        }
        Some((key, value))
    }

    /// Whether it was there.
    fn remove(&mut self, key: &[u8], now: Millis) -> bool {
        let there = self.get(key, now).is_some();
        self.forget(key);
        there
    }

    fn change_deadline(&mut self, key: &[u8], now: Millis, expires: Option<Millis>) -> i64 {
        if self.get(key, now).is_none() {
            return 0;
        }
        if let Some((key, value)) = self.forget(key) {
            self.put(&key, value.bytes, expires);
        }
        1
    }

    fn incr(&mut self, key: &[u8], now: Millis) -> Option<i64> {
        let (old, expires) = match self.get(key, now) {
            Some(value) => (
                str::from_utf8(&value.bytes).ok()?.parse().ok()?,
                value.expires,
            ),
            None => (0_i64, None),
        };
        let new = old.checked_add(1)?;
        self.put(key, new.to_string().into_bytes().into(), expires);
        Some(new)
    }

    /// Removes up to `max` expired values and returns how many it were.
    pub fn sweep(&mut self, now: Millis, max: usize) -> usize {
        for done in 0..max {
            match self.deadlines.pop_first() {
                Some((at, key)) if at <= now => {
                    self.values.remove(&key);
                }
                Some(later) => {
                    self.deadlines.insert(later);
                    return done;
                }
                None => return done,
            }
        }
        max
    }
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
            (b"get", [key]) => Command::Get(key),
            (b"set", [key, value, options @ ..]) => {
                let lives = match options {
                    [] => None,
                    [unit, time] if unit.eq_ignore_ascii_case(b"ex") => Some(millis(time, 1000)?),
                    [unit, time] if unit.eq_ignore_ascii_case(b"px") => Some(millis(time, 1)?),
                    _ => return Err(CommandError::Syntax),
                };
                Command::Set { key, value, lives }
            }
            (b"expire", [key, time]) => Command::Expire(key, millis(time, 1000)?),
            (b"pexpire", [key, time]) => Command::Expire(key, millis(time, 1)?),
            (b"persist", [key]) => Command::Persist(key),
            (b"ttl", [key]) => Command::Ttl(key),
            (b"del", keys @ [_, ..]) => Command::Del(keys),
            (b"exists", keys @ [_, ..]) => Command::Exists(keys),
            (b"incr", [key]) => Command::Incr(key),
            (b"dbsize", []) => Command::Size,
            (
                b"ping" | b"get" | b"set" | b"del" | b"exists" | b"incr" | b"expire" | b"pexpire"
                | b"persist" | b"ttl" | b"dbsize",
                _,
            ) => return Err(CommandError::Count(readable(&name))),
            _ => return Err(CommandError::Unknown(readable(&name))),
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

:::solution src/server.rs
```rust
//! Takes clients in, up to a limit.

use crate::conn;
use crate::db::{Db, now};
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

:::solution tests/time.rs
```rust
#![allow(clippy::unwrap_used)]

use emberwire::command::Command;
use emberwire::db::{Db, Millis};
use proptest::prelude::*;

/// Runs one command at a given time. No test here waits for anything.
fn at(db: &mut Db, now: Millis, line: &str) -> String {
    let words: Vec<&[u8]> = line.split(' ').map(str::as_bytes).collect();
    let mut out = Vec::new();
    db.run(&Command::parse(&words).unwrap(), now, &mut out);
    String::from_utf8(out)
        .unwrap()
        .replace("\r\n", " ")
        .trim_end()
        .to_owned()
}

#[test]
fn a_value_is_gone_at_its_deadline_and_not_before() {
    let db = &mut Db::default();
    at(db, 1000, "SET a 1 PX 500");
    assert_eq!(at(db, 1499, "GET a"), "$1 1");
    assert_eq!(at(db, 1500, "GET a"), "$-1");
    assert_eq!(at(db, 1500, "EXISTS a"), ":0");
    assert_eq!(at(db, 1500, "DEL a"), ":0");
}

#[test]
fn setting_again_forgets_the_old_deadline_and_counting_keeps_it() {
    let db = &mut Db::default();
    at(db, 0, "SET a 1 EX 1");
    at(db, 0, "SET a 2");
    at(db, 0, "SET n 1 EX 1");
    at(db, 0, "INCR n");
    db.sweep(5000, 100);
    assert_eq!(at(db, 5000, "GET a"), "$1 2");
    assert_eq!(at(db, 5000, "INCR n"), ":1");
}

#[test]
fn ttl_rounds_up() {
    let db = &mut Db::default();
    at(db, 0, "SET a 1 EX 10");
    assert_eq!(at(db, 1, "TTL a"), ":10");
    assert_eq!(at(db, 9999, "TTL a"), ":1");
    assert_eq!(at(db, 9999, "PERSIST a"), ":1");
    assert_eq!(at(db, 99_999, "TTL a"), ":-1");
    assert_eq!(at(db, 0, "TTL b"), ":-2");
}

#[test]
fn sweeping_stops_when_it_is_told_to() {
    let db = &mut Db::default();
    for n in 0..10 {
        at(db, 0, &format!("SET k{n} x PX {}", n + 1));
    }
    assert_eq!(db.sweep(8, 5), 5);
    assert_eq!(db.sweep(8, 5), 3);
    assert_eq!(at(db, 8, "DBSIZE"), ":2");
}

/// The slow and simple way: a list of what was stored and until when.
#[derive(Default)]
struct Model(Vec<(u8, u8, Option<Millis>)>);

impl Model {
    fn get(&self, key: u8, now: Millis) -> Option<u8> {
        let found = self.0.iter().rfind(|(k, ..)| *k == key)?;
        found.2.is_none_or(|at| at > now).then_some(found.1)
    }
}

proptest! {
    #[test]
    fn it_behaves_like_a_simple_list(
        steps in prop::collection::vec((0..4u8, 0..5u8, 0..9u8, 0..40u64, 0..15u64), 0..80),
    ) {
        let (mut db, mut model, mut now) = (Db::default(), Model::default(), 0);
        for (what, key, value, lives, passes) in steps {
            now += passes;
            match what {
                0 => {
                    at(&mut db, now, &format!("SET {key} {value}"));
                    model.0.push((key, value, None));
                }
                1 => {
                    at(&mut db, now, &format!("SET {key} {value} PX {}", lives + 1));
                    model.0.push((key, value, Some(now + lives + 1)));
                }
                2 => {
                    at(&mut db, now, &format!("DEL {key}"));
                    model.0.retain(|(k, ..)| *k != key);
                }
                _ => {
                    db.sweep(now, usize::from(value));
                }
            }
            for key in 0..5 {
                let expected = model.get(key, now).map_or("$-1".to_owned(), |v| format!("$1 {v}"));
                prop_assert_eq!(at(&mut db, now, &format!("GET {key}")), expected);
            }
        }
        db.sweep(now + 1000, usize::MAX);
        let left = (0..5).filter(|key| model.get(*key, now + 1000).is_some()).count();
        prop_assert_eq!(at(&mut db, now, "DBSIZE"), format!(":{left}"));
    }
}
```
:::

## Self-check

> [!CHECK]
> - What went wrong with one timer for each value, apart from the memory?
> - Why are answers right even if the sweeper is late?
> - What does the number 500 protect, and how would you find a better one?
> - What do you gain by handing in the time?

## Checkpoint

Values vanish on time, a million at once if they have to, and nobody notices a pause. Next, in [F2.4](/tracks/rust-full-scale/f2-4-publish-subscribe), the server starts to speak without being asked.
