---
title: "F2.1: A protocol without a network"
group: "Level 2: Running (emberwire)"
summary: "Start a server that real Redis clients can talk to. First comes the protocol, as plain functions over bytes, so that every strange input can be tested without a single connection."
tags: [rust, networking]
---
## What you'll build

Level 2 is one program that doesn't end: `emberwire`, a key-value server that speaks Redis's protocol. By the end of the level, it serves thousands of clients, forgets nothing in a crash and can be watched while it runs. Since the protocol is a real one, you don't have to write a client. Every Redis client already works with it:

```text
$ redis-cli -p 6380 set tea green
OK
$ redis-cli -p 6380 get tea
"green"
$ redis-cli -p 6380 incr visits
(integer) 1
$ redis-cli -p 6380 fly
(error) ERR unknown command 'fly'
```

## What you'll learn

- Reading a protocol's documentation and turning it into code
- **Sans-IO**: a protocol as functions over bytes, with no network in it
- Input that arrives in pieces, and saying how much more is needed
- Limits on everything that a stranger can choose
- Why a server with one loop serves exactly one client

You need `redis-cli` for trying it out: `brew install redis` on macOS, or `sudo apt install redis-tools` on Ubuntu.

## The plan

Redis's protocol is called RESP. A request is a list of texts, and each one has its length in front:

```text
*2\r\n        a list of 2
$3\r\n        a text of 3 bytes
GET\r\n
$3\r\n        a text of 3 bytes
tea\r\n
```

The answer is one of these:

| Starts with | Means | Example |
|---|---|---|
| `+` | a short text | `+OK\r\n` |
| `-` | an error | `-ERR unknown command 'fly'\r\n` |
| `:` | a number | `:1\r\n` |
| `$` | a text with its length, or `$-1` for "nothing" | `$5\r\ngreen\r\n` |
| `*` | a list of answers | `*1\r\n:1\r\n` |

The length in front is a good idea. The text can contain anything, line breaks included, and the reader never has to search for an end.

TCP has one property that surprises everybody at first. **It carries a stream of bytes and not messages.** A client sends one request, and you may get it in three pieces. Or it sends fifty, and you get all of them at once, with half of the fifty-first. So the question for the parser is never "what's in this message?". It's "is there a whole request at the start of what I have so far?"

And that question needs no network. You can ask it about any slice of bytes.

## Step 1: what the parser can say

```bash
cargo new emberwire && cd emberwire
cargo add thiserror
cargo add --dev proptest
```

```rust
/// What the start of the buffer holds.
#[derive(Debug, PartialEq)]
pub enum Parsed<'a> {
    /// A whole request. `used` bytes belong to it.
    Request { args: Vec<&'a [u8]>, used: usize },
    /// Not all of it is here yet. Don't ask again before the buffer has `need` bytes.
    Incomplete { need: usize },
}

/// The client doesn't speak our language. Nothing after this can be trusted.
#[derive(Debug, Clone, PartialEq, Eq, thiserror::Error)]
pub enum ProtocolError {
    #[error("Protocol error: expected '{expected}', got '{}'", got.escape_ascii())]
    Unexpected { expected: char, got: u8 },
    #[error("Protocol error: invalid {0}")]
    BadLength(&'static str),
    #[error("Protocol error: too big {0}")]
    TooBig(&'static str),
}
```

There are three results, and all three are normal:

- **A request**, and how many bytes it took. The arguments point into the buffer, as in level 1, so nothing is copied yet.
- **Not everything is here**. `need` says from which size on it's worth asking again. For a value of 8 MB that's one more question instead of five hundred.
- **Nonsense**. After that you can't know where the next request starts, so the connection has to end.

## Step 2: read it

```rust
/// Why reading stopped.
enum Stop {
    Incomplete { need: usize },
    Bad(ProtocolError),
}

struct Reader<'a> {
    input: &'a [u8],
    at: usize,
}

impl<'a> Reader<'a> {
    fn request(&mut self) -> Result<Vec<&'a [u8]>, Stop> {
        let count = self.length('*', "multibulk length", MAX_ARGS)?;
        // Each argument takes at least 6 bytes, so don't reserve more than can be here.
        let mut args = Vec::with_capacity(count.min(self.input.len() / 6 + 1));
        for _ in 0..count {
            let len = self.length('$', "bulk length", MAX_ARG_LEN)?;
            args.push(self.take(len)?);
            if self.take(2)? != b"\r\n" {
                return Err(Stop::Bad(ProtocolError::BadLength("bulk length")));
            }
        }
        Ok(args)
    }

    /// A sign, a number and `\r\n`.
    fn length(&mut self, sign: char, name: &'static str, max: usize) -> Result<usize, Stop> {
        let got = self.take(1)?[0];
        if got != sign as u8 {
            let expected = sign;
            return Err(Stop::Bad(ProtocolError::Unexpected { expected, got }));
        }
        let mut number = 0;
        loop {
            match self.take(1)?[0] {
                digit @ b'0'..=b'9' => number = number * 10 + usize::from(digit - b'0'),
                b'\r' if self.take(1)?[0] == b'\n' => return Ok(number),
                _ => return Err(Stop::Bad(ProtocolError::BadLength(name))),
            }
            if number > max {
                return Err(Stop::Bad(ProtocolError::TooBig(name)));
            }
        }
    }

    fn take(&mut self, len: usize) -> Result<&'a [u8], Stop> {
        let end = self.at + len;
        if end > MAX_REQUEST {
            return Err(Stop::Bad(ProtocolError::TooBig("request")));
        }
        let bytes = self
            .input
            .get(self.at..end)
            .ok_or(Stop::Incomplete { need: end })?;
        self.at = end;
        Ok(bytes)
    }
}
```

`?` does the heavy lifting here. Any `take` can run out of input, deep inside a list inside a length. `Stop::Incomplete` then goes straight up through all the levels. `parse` turns it into an ordinary answer:

```rust
/// Looks for one request at the start of `input`: `*2\r\n$3\r\nGET\r\n$3\r\ntea\r\n`.
pub fn parse(input: &[u8]) -> Result<Parsed<'_>, ProtocolError> {
    let mut reader = Reader { input, at: 0 };
    match reader.request() {
        Ok(args) => Ok(Parsed::Request {
            args,
            used: reader.at,
        }),
        Err(Stop::Incomplete { need }) => Ok(Parsed::Incomplete { need }),
        Err(Stop::Bad(error)) => Err(error),
    }
}
```

It starts from the beginning each time and keeps no state between two calls. A version that remembers where it was would be faster for a request in a hundred pieces, and it would have many more ways to be wrong. `need` gets most of the gain without that.

### Everything a stranger can choose needs a limit

```rust
pub const MAX_ARGS: usize = 10_000;
pub const MAX_ARG_LEN: usize = 8 * 1024 * 1024;
pub const MAX_REQUEST: usize = 32 * 1024 * 1024;
```

Look at what happens without them. `*1000000000\r\n` has 13 bytes, and `Vec::with_capacity(1_000_000_000)` would ask for 16 GB. So a list reserves only what could be in the bytes that are really there. A number with thirty digits would overflow, so `length` stops at the first digit that goes over the limit.

The third limit is easy to forget. Each argument may have 8 MB, and there may be 10,000 of them. Both limits are reasonable, and together they allow 80 GB.

> [!NOTE]
> Real Redis also accepts plain lines, such as `PING` typed in a terminal. We refuse those, and that has a nice effect. A web page can make a browser send an HTTP request to a port on your own machine, and that request is made of plain lines. This trick has been used to attack Redis servers that weren't reachable from outside. Here, the first letter isn't a `*`, and that's the end of it.

## Step 3: from words to a command

```rust
impl<'a> Command<'a> {
    pub fn parse(args: &'a [&'a [u8]]) -> Result<Self, CommandError> {
        let (name, args) = args.split_first().ok_or(CommandError::Unknown("".into()))?;
        let name = name.to_ascii_lowercase();
        Ok(match (name.as_slice(), args) {
            (b"ping", []) => Command::Ping(None),
            (b"ping", [text]) => Command::Ping(Some(text)),
            (b"get", [key]) => Command::Get(key),
            (b"set", [key, value]) => Command::Set(key, value),
            (b"del", keys @ [_, ..]) => Command::Del(keys),
            (b"exists", keys @ [_, ..]) => Command::Exists(keys),
            (b"incr", [key]) => Command::Incr(key),
            (b"dbsize", []) => Command::Size,
            (b"ping" | b"get" | b"set" | b"del" | b"exists" | b"incr" | b"dbsize", _) => {
                return Err(CommandError::Count(readable(&name)));
            }
            _ => return Err(CommandError::Unknown(readable(&name))),
        })
    }
}
```

A `match` on a slice checks the name and the number of arguments in one line. `keys @ [_, ..]` means "at least one, and call all of them `keys`".

The name is shown in the error, and it comes from a stranger. `readable` cuts it to 64 bytes and escapes the rest. An answer is one line, so a line break inside it would let a client write a *second* answer into the stream. `error` in `resp.rs` replaces those as well, whoever calls it.

> [!TIP]
> There are two kinds of errors here, and they're treated differently. An unknown command is a mistake inside a *well-formed* request: answer it and carry on. A broken length means that you've lost your place in the stream: answer and hang up.

## Step 4: the data

```rust
impl Db {
    /// Runs one command and writes its answer.
    pub fn run(&mut self, command: &Command<'_>, out: &mut Vec<u8>) {
        match *command {
            Command::Ping(None) => out.simple("PONG"),
            Command::Ping(Some(text)) => out.bulk(text),
            Command::Get(key) => match self.values.get(key) {
                Some(value) => out.bulk(value),
                None => out.nil(),
            },
            Command::Set(key, value) => {
                self.values.insert(key.into(), value.into());
                out.simple("OK");
            }
            Command::Del(keys) => {
                let gone = keys
                    .iter()
                    .filter(|key| self.values.remove(**key).is_some());
                out.int(gone.count() as i64);
            }
            Command::Exists(keys) => {
                let there = keys.iter().filter(|key| self.values.contains_key(**key));
                out.int(there.count() as i64);
            }
            Command::Incr(key) => match self.incr(key) {
                Some(number) => out.int(number),
                None => out.error("ERR value is not an integer or out of range"),
            },
            Command::Size => out.int(self.values.len() as i64),
        }
    }

    fn incr(&mut self, key: &[u8]) -> Option<i64> {
        let old = match self.values.get(key) {
            Some(value) => str::from_utf8(value).ok()?.parse::<i64>().ok()?,
            None => 0,
        };
        let new = old.checked_add(1)?;
        self.values
            .insert(key.into(), new.to_string().into_bytes().into());
        Some(new)
    }
}
```

`Db` knows no network either. It writes its answer straight into the output, so `GET` copies a value once and not twice. `incr` uses `checked_add`, because a counter that goes from the largest number to the smallest is a bug that somebody finds years later.

## Step 5: the server

One function connects the three parts:

```rust
/// Answers every whole request in `input`. Returns how much of it was used, and how much
/// has to be there before it's worth asking again.
pub fn answer(
    input: &[u8],
    db: &mut Db,
    out: &mut Vec<u8>,
) -> Result<(usize, usize), ProtocolError> {
    let mut at = 0;
    loop {
        match resp::parse(&input[at..])? {
            Parsed::Request { args, used } => {
                at += used;
                match Command::parse(&args) {
                    Ok(command) => db.run(&command, out),
                    Err(error) => out.error(&error.to_string()),
                }
            }
            Parsed::Incomplete { need } => return Ok((at, need)),
        }
    }
}
```

It answers *all* the requests in the buffer before anything is sent. Clients can send many requests without waiting for the answers. That's called **pipelining**, and you just got it for free. What it's worth, measured with one client:

```text
$ redis-benchmark -p 6380 -c 1 -n 100000 -t set -q
SET: 30618.49 requests per second
$ redis-benchmark -p 6380 -c 1 -n 1000000 -P 50 -t set -q
SET: 1165501.25 requests per second
```

That's 38 times as many, with the same code. Reading and writing cost much more than the work itself, and fifty requests share one read and one write.

The server itself uses only the standard library:

```rust
use emberwire::answer;
use emberwire::db::Db;
use emberwire::resp::Reply;
use std::io::{self, Read, Write};
use std::net::{TcpListener, TcpStream};

fn main() -> io::Result<()> {
    let listener = TcpListener::bind("127.0.0.1:6380")?;
    println!("listening on {}", listener.local_addr()?);
    let mut db = Db::default();
    for stream in listener.incoming() {
        if let Err(error) = stream.and_then(|stream| serve(stream, &mut db)) {
            eprintln!("client gone: {error}");
        }
    }
    Ok(())
}

/// Talks to one client until it leaves.
fn serve(mut stream: TcpStream, db: &mut Db) -> io::Result<()> {
    let mut input = Vec::new();
    let mut need = 1;
    loop {
        while input.len() < need {
            let mut chunk = [0; 16 * 1024];
            let len = stream.read(&mut chunk)?;
            if len == 0 {
                return Ok(());
            }
            input.extend(&chunk[..len]);
        }
        let mut out = Vec::new();
        match answer(&input, db, &mut out) {
            Ok((used, more)) => {
                input.drain(..used);
                need = more;
                stream.write_all(&out)?;
            }
            Err(error) => {
                out.error(&format!("ERR {error}"));
                return stream.write_all(&out);
            }
        }
    }
}
```

## Step 6: tests without a connection

Any cut through valid requests has to give "incomplete", and `need` must never ask for too much. If it did, the server would wait for bytes that never come:

```rust
fn any_cut_is_only_unfinished(words in prop::collection::vec("[a-z\r\n]{0,9}", 1..5), cut in any::<prop::sample::Index>()) {
    let words: Vec<&[u8]> = words.iter().map(|word| word.as_bytes()).collect();
    let bytes = request(&words);
    let cut = cut.index(bytes.len());
    let Ok(Parsed::Incomplete { need }) = parse(&bytes[..cut]) else {
        panic!("cut at {cut}: {:?}", parse(&bytes[..cut]));
    };
    prop_assert!(cut < need && need <= bytes.len());
}
```

It takes milliseconds to try this for 256 random requests. Through a real connection, you'd have to persuade the network to cut them at the right place.

And one more, with bytes chosen from the ones that mean something:

```rust
fn no_bytes_make_it_panic(input in prop::collection::vec(prop::sample::select(b"*$019-\r\na".to_vec()), 0..40)) {
    let _ = answer(&input, &mut Db::default(), &mut Vec::new());
}
```

> [!INTERVIEW]
> *"What does sans-IO mean?"* The protocol is a pure state machine: bytes in, events and bytes out. It doesn't read, write or wait. That makes it testable without a network, and the same code works with threads, with tokio and with your own runtime. You'll see that last one for real in level 3.

## Break it: the second client

Open a connection and don't send anything:

```bash
nc 127.0.0.1 6380
```

Now ask the server something from a second terminal:

```text
$ redis-cli -p 6380 ping
```

Nothing comes back. The answer arrives in the moment when you end `nc` in the first terminal, and not before. When this lesson was tried out, the first terminal was forgotten, and `PONG` took three minutes.

`serve` talks to one client *until it leaves*, and all the others wait in a queue that belongs to the operating system. A client doesn't have to be evil for that. It can just be a program that opened its connection early and has nothing to say yet, and almost all of them do that.

A thread for each client would solve it, up to a few thousand. The next lesson takes the other way.

## Practice

**1.** Which of these are answered with an error, and which end the connection? `*1\r\n$3\r\nFLY\r\n`, `PING\r\n`, `*2\r\n$3\r\nGET\r\n$2\r\ntea\r\n`, `*0\r\n`.

:::answer
- `FLY` is well-formed and unknown: an error, and the connection stays.
- `PING` without a `*` isn't our format: the connection ends.
- The third says that the key has 2 bytes and sends 3. After `te`, the parser expects `\r\n` and finds `a\r`: the connection ends.
- `*0` is a well-formed list without a command. We answer "unknown command ''". Redis ignores it.
:::

**2.** Add `APPEND key more`, which puts text at the end of a value and answers with the new length.

:::solution
In `command.rs`, a variant `Append(&'a [u8], &'a [u8])` and the line `(b"append", [key, more]) => Command::Append(key, more)`. In `db.rs`:

```rust
Command::Append(key, more) => {
    let old = self.values.get(key).map_or(&[][..], |value| &value[..]);
    let new = [old, more].concat();
    out.int(new.len() as i64);
    self.values.insert(key.into(), new.into());
}
```

Add `b"append"` to the list for the wrong number of arguments, too. Do you see a problem with the limits? A client can append 8 MB again and again, until the memory is full. Every way in needs its own limit.
:::

**3.** `answer` runs until there's no whole request left. A client sends 700 times `GET big` in one go, and `big` has 1 MB. What happens?

:::answer
All the answers are collected before anything is sent: 700 MB of memory for a request of 15 KB. The next lesson measures it and puts an end to it.
:::

## The project so far

:::solution Cargo.toml
```toml
[package]
name = "emberwire"
version = "0.1.0"
edition = "2024"

[dependencies]
thiserror = "2.0.24"

[lints.rust]
unsafe_code = "forbid"

[lints.clippy]
unwrap_used = "warn"

[dev-dependencies]
proptest = "1.12.0"
```
:::

:::solution src/resp.rs
```rust
//! Redis's wire format, RESP2. This file knows bytes and nothing about networks.

pub const MAX_ARGS: usize = 10_000;
pub const MAX_ARG_LEN: usize = 8 * 1024 * 1024;
pub const MAX_REQUEST: usize = 32 * 1024 * 1024;

/// What the start of the buffer holds.
#[derive(Debug, PartialEq)]
pub enum Parsed<'a> {
    /// A whole request. `used` bytes belong to it.
    Request { args: Vec<&'a [u8]>, used: usize },
    /// Not all of it is here yet. Don't ask again before the buffer has `need` bytes.
    Incomplete { need: usize },
}

/// The client doesn't speak our language. Nothing after this can be trusted.
#[derive(Debug, Clone, PartialEq, Eq, thiserror::Error)]
pub enum ProtocolError {
    #[error("Protocol error: expected '{expected}', got '{}'", got.escape_ascii())]
    Unexpected { expected: char, got: u8 },
    #[error("Protocol error: invalid {0}")]
    BadLength(&'static str),
    #[error("Protocol error: too big {0}")]
    TooBig(&'static str),
}

/// Looks for one request at the start of `input`: `*2\r\n$3\r\nGET\r\n$3\r\ntea\r\n`.
pub fn parse(input: &[u8]) -> Result<Parsed<'_>, ProtocolError> {
    let mut reader = Reader { input, at: 0 };
    match reader.request() {
        Ok(args) => Ok(Parsed::Request {
            args,
            used: reader.at,
        }),
        Err(Stop::Incomplete { need }) => Ok(Parsed::Incomplete { need }),
        Err(Stop::Bad(error)) => Err(error),
    }
}

/// Why reading stopped.
enum Stop {
    Incomplete { need: usize },
    Bad(ProtocolError),
}

struct Reader<'a> {
    input: &'a [u8],
    at: usize,
}

impl<'a> Reader<'a> {
    fn request(&mut self) -> Result<Vec<&'a [u8]>, Stop> {
        let count = self.length('*', "multibulk length", MAX_ARGS)?;
        // Each argument takes at least 6 bytes, so don't reserve more than can be here.
        let mut args = Vec::with_capacity(count.min(self.input.len() / 6 + 1));
        for _ in 0..count {
            let len = self.length('$', "bulk length", MAX_ARG_LEN)?;
            args.push(self.take(len)?);
            if self.take(2)? != b"\r\n" {
                return Err(Stop::Bad(ProtocolError::BadLength("bulk length")));
            }
        }
        Ok(args)
    }

    /// A sign, a number and `\r\n`.
    fn length(&mut self, sign: char, name: &'static str, max: usize) -> Result<usize, Stop> {
        let got = self.take(1)?[0];
        if got != sign as u8 {
            let expected = sign;
            return Err(Stop::Bad(ProtocolError::Unexpected { expected, got }));
        }
        let mut number = 0;
        loop {
            match self.take(1)?[0] {
                digit @ b'0'..=b'9' => number = number * 10 + usize::from(digit - b'0'),
                b'\r' if self.take(1)?[0] == b'\n' => return Ok(number),
                _ => return Err(Stop::Bad(ProtocolError::BadLength(name))),
            }
            if number > max {
                return Err(Stop::Bad(ProtocolError::TooBig(name)));
            }
        }
    }

    fn take(&mut self, len: usize) -> Result<&'a [u8], Stop> {
        let end = self.at + len;
        if end > MAX_REQUEST {
            return Err(Stop::Bad(ProtocolError::TooBig("request")));
        }
        let bytes = self
            .input
            .get(self.at..end)
            .ok_or(Stop::Incomplete { need: end })?;
        self.at = end;
        Ok(bytes)
    }
}

/// Writes answers into a buffer.
pub trait Reply {
    fn simple(&mut self, text: &str);
    fn error(&mut self, text: &str);
    fn int(&mut self, number: i64);
    fn bulk(&mut self, bytes: &[u8]);
    fn nil(&mut self);
    fn array(&mut self, len: usize);
}

impl Reply for Vec<u8> {
    fn simple(&mut self, text: &str) {
        line(self, '+', text);
    }

    fn error(&mut self, text: &str) {
        // A line break in here would start a second answer.
        line(self, '-', &text.replace(['\r', '\n'], " "));
    }

    fn int(&mut self, number: i64) {
        line(self, ':', &number.to_string());
    }

    fn bulk(&mut self, bytes: &[u8]) {
        line(self, '$', &bytes.len().to_string());
        self.extend(bytes);
        self.extend(b"\r\n");
    }

    fn nil(&mut self) {
        line(self, '$', "-1");
    }

    fn array(&mut self, len: usize) {
        line(self, '*', &len.to_string());
    }
}

fn line(out: &mut Vec<u8>, sign: char, text: &str) {
    out.push(sign as u8);
    out.extend(text.as_bytes());
    out.extend(b"\r\n");
}
```
:::

:::solution src/command.rs
```rust
//! From a list of words to a command that makes sense.

#[derive(Debug, PartialEq)]
pub enum Command<'a> {
    Ping(Option<&'a [u8]>),
    Get(&'a [u8]),
    Set(&'a [u8], &'a [u8]),
    Del(&'a [&'a [u8]]),
    Exists(&'a [&'a [u8]]),
    Incr(&'a [u8]),
    Size,
}

#[derive(Debug, PartialEq, thiserror::Error)]
pub enum CommandError {
    #[error("ERR unknown command '{0}'")]
    Unknown(String),
    #[error("ERR wrong number of arguments for '{0}' command")]
    Count(String),
}

impl<'a> Command<'a> {
    pub fn parse(args: &'a [&'a [u8]]) -> Result<Self, CommandError> {
        let (name, args) = args.split_first().ok_or(CommandError::Unknown("".into()))?;
        let name = name.to_ascii_lowercase();
        Ok(match (name.as_slice(), args) {
            (b"ping", []) => Command::Ping(None),
            (b"ping", [text]) => Command::Ping(Some(text)),
            (b"get", [key]) => Command::Get(key),
            (b"set", [key, value]) => Command::Set(key, value),
            (b"del", keys @ [_, ..]) => Command::Del(keys),
            (b"exists", keys @ [_, ..]) => Command::Exists(keys),
            (b"incr", [key]) => Command::Incr(key),
            (b"dbsize", []) => Command::Size,
            (b"ping" | b"get" | b"set" | b"del" | b"exists" | b"incr" | b"dbsize", _) => {
                return Err(CommandError::Count(readable(&name)));
            }
            _ => return Err(CommandError::Unknown(readable(&name))),
        })
    }
}

/// The start of what a stranger sent, safe to show.
fn readable(name: &[u8]) -> String {
    name[..name.len().min(64)].escape_ascii().to_string()
}
```
:::

:::solution src/db.rs
```rust
//! The data. No network, no files, no clock.

use crate::command::Command;
use crate::resp::Reply;
use std::collections::HashMap;

#[derive(Default)]
pub struct Db {
    values: HashMap<Box<[u8]>, Box<[u8]>>,
}

impl Db {
    /// Runs one command and writes its answer.
    pub fn run(&mut self, command: &Command<'_>, out: &mut Vec<u8>) {
        match *command {
            Command::Ping(None) => out.simple("PONG"),
            Command::Ping(Some(text)) => out.bulk(text),
            Command::Get(key) => match self.values.get(key) {
                Some(value) => out.bulk(value),
                None => out.nil(),
            },
            Command::Set(key, value) => {
                self.values.insert(key.into(), value.into());
                out.simple("OK");
            }
            Command::Del(keys) => {
                let gone = keys
                    .iter()
                    .filter(|key| self.values.remove(**key).is_some());
                out.int(gone.count() as i64);
            }
            Command::Exists(keys) => {
                let there = keys.iter().filter(|key| self.values.contains_key(**key));
                out.int(there.count() as i64);
            }
            Command::Incr(key) => match self.incr(key) {
                Some(number) => out.int(number),
                None => out.error("ERR value is not an integer or out of range"),
            },
            Command::Size => out.int(self.values.len() as i64),
        }
    }

    fn incr(&mut self, key: &[u8]) -> Option<i64> {
        let old = match self.values.get(key) {
            Some(value) => str::from_utf8(value).ok()?.parse::<i64>().ok()?,
            None => 0,
        };
        let new = old.checked_add(1)?;
        self.values
            .insert(key.into(), new.to_string().into_bytes().into());
        Some(new)
    }
}
```
:::

:::solution src/lib.rs
```rust
//! A server that speaks Redis's protocol.

pub mod command;
pub mod db;
pub mod resp;

use command::Command;
use db::Db;
use resp::{Parsed, ProtocolError, Reply};

/// Answers every whole request in `input`. Returns how much of it was used, and how much
/// has to be there before it's worth asking again.
pub fn answer(
    input: &[u8],
    db: &mut Db,
    out: &mut Vec<u8>,
) -> Result<(usize, usize), ProtocolError> {
    let mut at = 0;
    loop {
        match resp::parse(&input[at..])? {
            Parsed::Request { args, used } => {
                at += used;
                match Command::parse(&args) {
                    Ok(command) => db.run(&command, out),
                    Err(error) => out.error(&error.to_string()),
                }
            }
            Parsed::Incomplete { need } => return Ok((at, need)),
        }
    }
}
```
:::

:::solution tests/protocol.rs
```rust
#![allow(clippy::unwrap_used)]

use emberwire::answer;
use emberwire::db::Db;
use emberwire::resp::{Parsed, Reply, parse};
use proptest::prelude::*;

/// A request as a client sends it.
fn request(words: &[&[u8]]) -> Vec<u8> {
    let mut out = Vec::new();
    out.array(words.len());
    words.iter().for_each(|word| out.bulk(word));
    out
}

/// Sends whole requests and returns the answers as text.
fn talk(lines: &[&str]) -> String {
    let mut input = Vec::new();
    for line in lines {
        let words: Vec<&[u8]> = line.split(' ').map(str::as_bytes).collect();
        input.extend(request(&words));
    }
    let mut out = Vec::new();
    let (used, _) = answer(&input, &mut Db::default(), &mut out).unwrap();
    assert_eq!(used, input.len());
    String::from_utf8(out)
        .unwrap()
        .replace("\r\n", " ")
        .trim_end()
        .to_owned()
}

#[test]
fn commands() {
    assert_eq!(talk(&["PING", "ping hello"]), "+PONG $5 hello");
    assert_eq!(talk(&["SET a 1", "GET a", "GET b"]), "+OK $1 1 $-1");
    assert_eq!(
        talk(&["SET a 1", "SET b 2", "DEL a b c", "DBSIZE"]),
        "+OK +OK :2 :0"
    );
    assert_eq!(talk(&["INCR n", "INCR n", "EXISTS n x n"]), ":1 :2 :2");
}

#[test]
fn a_wrong_command_is_answered_and_the_next_one_works() {
    assert_eq!(
        talk(&["FLY", "GET", "SET a x", "INCR a", "PING"]),
        "-ERR unknown command 'fly' \
         -ERR wrong number of arguments for 'get' command \
         +OK -ERR value is not an integer or out of range +PONG"
    );
}

#[test]
fn counting_stops_at_the_largest_number() {
    let answer = talk(&["SET n 9223372036854775807", "INCR n", "GET n"]);
    assert!(answer.contains("-ERR value is not an integer or out of range"));
    assert!(answer.ends_with("9223372036854775807"));
}

#[test]
fn what_is_not_a_request_is_refused() {
    let error = |input: &[u8]| parse(input).unwrap_err().to_string();
    assert_eq!(
        error(b"GET / HTTP/1.1\r\n"),
        "Protocol error: expected '*', got 'G'"
    );
    assert_eq!(
        error(b"*1\r\n:5\r\n"),
        "Protocol error: expected '$', got ':'"
    );
    assert_eq!(
        error(b"*-1\r\n"),
        "Protocol error: invalid multibulk length"
    );
    assert_eq!(
        error(b"*99999999999999999999"),
        "Protocol error: too big multibulk length"
    );
    assert_eq!(
        error(b"*1\r\n$999999999\r\n"),
        "Protocol error: too big bulk length"
    );
    assert_eq!(
        error(b"*1\r\n$1\r\nabc\r\n"),
        "Protocol error: invalid bulk length"
    );
}

#[test]
fn many_large_arguments_are_refused_before_they_are_all_here() {
    let mut input = b"*100\r\n".to_vec();
    (0..5).for_each(|_| input.bulk(&vec![b'x'; 7 * 1024 * 1024]));
    let error = parse(&input).unwrap_err();
    assert_eq!(error.to_string(), "Protocol error: too big request");
}

proptest! {
    #[test]
    fn what_is_written_can_be_read(words in prop::collection::vec(prop::collection::vec(any::<u8>(), 0..20), 0..8)) {
        let words: Vec<&[u8]> = words.iter().map(Vec::as_slice).collect();
        let bytes = request(&words);
        prop_assert_eq!(parse(&bytes), Ok(Parsed::Request { args: words, used: bytes.len() }));
    }

    #[test]
    fn any_cut_is_only_unfinished(words in prop::collection::vec("[a-z\r\n]{0,9}", 1..5), cut in any::<prop::sample::Index>()) {
        let words: Vec<&[u8]> = words.iter().map(|word| word.as_bytes()).collect();
        let bytes = request(&words);
        let cut = cut.index(bytes.len());
        let Ok(Parsed::Incomplete { need }) = parse(&bytes[..cut]) else {
            panic!("cut at {cut}: {:?}", parse(&bytes[..cut]));
        };
        prop_assert!(cut < need && need <= bytes.len());
    }

    #[test]
    fn no_bytes_make_it_panic(input in prop::collection::vec(prop::sample::select(b"*$019-\r\na".to_vec()), 0..40)) {
        let _ = answer(&input, &mut Db::default(), &mut Vec::new());
    }
}
```
:::

## Self-check

> [!CHECK]
> - Why isn't there such a thing as "a message" in TCP?
> - What does `need` save, and what would go wrong if it were too large?
> - Which errors end the connection, and why?
> - Where in this program could you put a value of 80 GB if the third limit were missing?

## Checkpoint

You have a server that real clients can use, one after the other, and its protocol is tested down to every single cut. Next, [F2.2](/tracks/rust-full-scale/f2-2-many-clients) lets in ten thousand of them at the same time.
