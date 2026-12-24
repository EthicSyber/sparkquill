---
title: "F1.1: A parser that copies nothing"
group: "Level 1: Solid (sift)"
summary: "Start a log search engine as a workspace. Its parser returns fields that point into the line, so a million lines need no memory of their own, and the compiler checks that no field outlives its line."
tags: [rust, performance]
---
## What you'll build

Over five lessons you build `sift`, a search engine for web server logs. It answers questions such as "which paths were slow between two and three o'clock?", and by lesson 4 it goes through a file of 1 GB in well under a second.

This first lesson builds the part that everything else stands on, a library that reads one line:

```rust
let line = r#"192.0.2.10 - - [24/Dec/2026:09:15:02 +0000] "GET /api/orders?id=7 HTTP/1.1" 200 5123 "-" "curl/8.5.0" 42ms"#;
let entry = Entry::parse(line)?;
assert_eq!((entry.path, entry.query), ("/api/orders", Some("id=7")));
assert_eq!((entry.status.code(), entry.millis), (200, 42));
```

## What you'll learn

- A **workspace**: several crates that are built and checked together
- Structs that **borrow** their text, and what the lifetime in `Entry<'a>` says
- Why leaving out one lifetime can make a function almost unusable
- Newtypes that make a wrong value impossible
- Errors that say where, and tests that throw random text at a parser
- Measuring time **and** allocations before you believe that something is fast

## The plan

A log line has nine things we care about. There are two ways to hand them over:

- **Copy** each one into its own `String`. Easy to use, and each copy asks the allocator for memory.
- **Point** at them. A `&str` is only an address and a length. The text stays where it is, in the line.

The second way costs nothing, and it has one condition: the line has to live at least as long as the fields. In many languages that's a rule you have to remember. In Rust the compiler checks it.

```text
192.0.2.10 - - [24/Dec/2026:09...
└───┬────┘      └──────┬───────
  client             time
```

## Step 1: a workspace

```bash
mkdir -p sift/crates && cd sift
cargo new --lib crates/sift-core
```

```toml
[workspace]
members = ["crates/*"]
resolver = "3"

[workspace.package]
version = "0.1.0"
edition = "2024"

[workspace.lints.rust]
unsafe_code = "deny"

[workspace.lints.clippy]
unwrap_used = "warn"
```

A **workspace** is a folder of crates that share one `Cargo.lock` and one `target` folder. `cargo test` in the top folder tests all of them.

Two crates are planned: `sift-core` knows about logs, and `sift-cli` (from the next lesson on) knows about arguments and terminals. The split isn't tidiness for its own sake. A crate can only use what it lists as a dependency, so the core *can't* start printing or reading arguments by accident. Everything in it can be tested without starting a program.

The lints in the top file count for each crate that says so:

```toml
[package]
name = "sift-core"
version.workspace = true
edition.workspace = true

[dependencies]
thiserror = "2.0.24"

[lints]
workspace = true

[dev-dependencies]
proptest = "1.12.0"
```

`unwrap_used` reminds you that each `unwrap` in real code is a possible crash. In tests a crash is what you want, so each test file switches it off in its first line.

## Step 2: an entry that borrows

```rust
/// One request. The text fields point into the line it was read from.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Entry<'a> {
    pub client: &'a str,
    pub time: &'a str,
    pub method: &'a str,
    pub path: &'a str,
    pub query: Option<&'a str>,
    pub status: Status,
    pub bytes: u64,
    pub agent: &'a str,
    pub millis: u32,
}
```

Read `Entry<'a>` as "an entry that points into some text, and `'a` is how long that text stays". It's a promise to the compiler, not an instruction: a lifetime never makes anything live longer.

The compiler uses it to catch the one mistake you can make here. This function-in-a-block keeps a piece of a line that's already gone:

```rust
// does not compile
let method = {
    let line = String::from("GET /login HTTP/1.1");
    first_word(&line)
};
println!("{method}");
```

```text
error[E0597]: `line` does not live long enough
 --> src/main.rs:8:20
  |
6 |     let method = {
  |         ------ borrow later stored here
7 |         let line = String::from("GET /login HTTP/1.1");
  |             ---- binding `line` declared here
8 |         first_word(&line)
  |                    ^^^^^ borrowed value does not live long enough
9 |     };
  |     - `line` dropped here while still borrowed
```

`Entry` is also `Copy`. It holds only addresses, lengths and numbers, so copying one is cheap and can't go wrong.

### A status is not just a number

```rust
/// An HTTP status, always between 100 and 599.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub struct Status(u16);

impl Status {
    pub fn new(code: u16) -> Option<Self> {
        (100..=599).contains(&code).then_some(Self(code))
    }

    pub fn code(self) -> u16 {
        self.0
    }

    pub fn is_server_error(self) -> bool {
        self.0 >= 500
    }
}
```

The field inside `Status` is private, and `new` is the only way to make one. So whoever has a `Status` knows that it's between 100 and 599. That's called "parse, don't validate": check once at the door, and let the type remember it.

## Step 3: walk through the line

The parser goes from left to right and always looks for the text that ends the current field:

```rust
/// Walks through a line from left to right.
struct Cursor<'a> {
    line: &'a str,
    rest: &'a str,
}

impl<'a> Cursor<'a> {
    /// Everything up to `stop`. The cursor moves behind it.
    fn until(&mut self, field: &'static str, stop: &str) -> Result<&'a str, ParseError> {
        match self.rest.split_once(stop) {
            Some((found, rest)) if !found.is_empty() => {
                self.rest = rest;
                Ok(found)
            }
            _ => Err(self.error(field)),
        }
    }

    fn number<N: std::str::FromStr>(
        &mut self,
        field: &'static str,
        stop: &str,
    ) -> Result<N, ParseError> {
        let error = self.error(field);
        self.until(field, stop)?.parse().map_err(|_| error)
    }

    fn error(&self, field: &'static str) -> ParseError {
        ParseError {
            field,
            column: self.line.len() - self.rest.len() + 1,
        }
    }
}
```

```rust
impl<'a> Entry<'a> {
    pub fn parse(line: &'a str) -> Result<Self, ParseError> {
        let mut cursor = Cursor { line, rest: line };
        let client = cursor.until("client", " ")?;
        cursor.until("user", " [")?;
        let time = cursor.until("time", "] \"")?;
        let method = cursor.until("method", " ")?;
        let target = cursor.until("path", " ")?;
        cursor.until("protocol", "\" ")?;
        let bad_status = cursor.error("status");
        let status = Status::new(cursor.number("status", " ")?).ok_or(bad_status)?;
        let bytes = cursor.number("size", " \"")?;
        cursor.until("referrer", "\" \"")?;
        let agent = cursor.until("agent", "\" ")?;
        let millis = cursor.number("duration", "ms")?;

        let (path, query) = match target.split_once('?') {
            Some((path, query)) => (path, Some(query)),
            None => (target, None),
        };
        Ok(Entry {
            client,
            time,
            method,
            path,
            query,
            status,
            bytes,
            agent,
            millis,
        })
    }
}
```

Each call names its field, so an error can say what was missing and where:

```text
no valid status at column 77
```

The status needs its error made *before* the cursor moves on. A first version made it afterwards, and the message pointed at the size instead. A wrong place in an error message costs more time than no place at all, so there's a test for it.

There's no list of `split(' ')` results with numbers like `parts[8]`. Those break as soon as a user agent contains a space, and nearly all of them do.

> [!NOTE]
> This works because nginx never writes a `"` inside a quoted field: it writes `\x22` instead. When you read a format, look up how it escapes its own separators. If it doesn't escape them, nobody can parse it reliably.

## Step 4: the lifetime that matters

Here's the most useful lesson in this file. `until` returns `&'a str`. If you leave out the `'a`, it still compiles:

```rust
fn until(&mut self, stop: &str) -> Option<&str> {
```

But now nobody can use it twice:

```text
error[E0499]: cannot borrow `cursor` as mutable more than once at a time
  --> src/main.rs:16:16
   |
15 |     let method = cursor.until(" ");
   |                  ------ first mutable borrow occurs here
16 |     let path = cursor.until(" ");
   |                ^^^^^^ second mutable borrow occurs here
17 |     println!("{method:?} {path:?}");
   |                ------ first borrow later used here
```

When you write no lifetime, the compiler fills one in. For a method, it takes the one of `self`. So the short form says "the result borrows **the cursor**", and as long as you hold `method`, the cursor is locked.

That isn't true, though. The result points into the **line**. The cursor is only a finger that moves along it. `&'a str` says exactly that, and then the cursor is free again as soon as `until` returns.

> [!TIP]
> When the borrow checker refuses two calls in a row that are obviously fine, look at the signature of the method and not at the calls. Ask: what does the result really point into?

## Step 5: all the lines

```rust
/// Every line of `text`, parsed. A bad line is an `Err` and doesn't stop the rest.
pub fn entries(text: &str) -> impl Iterator<Item = Result<Entry<'_>, ParseError>> {
    text.lines().map(Entry::parse)
}
```

It returns `Result`s and doesn't stop at a bad line. Real logs have bad lines: a server was restarted in the middle of a write, or some other program wrote to the same file. What to do about them is up to the caller.

## Step 6: tests that try to break it

A few tests check the fields and the errors. One looks at addresses, because "copies nothing" is a promise as well:

```rust
fn the_fields_point_into_the_line() {
    let line = LINE.to_owned();
    let entry = Entry::parse(&line).unwrap();
    assert!(
        line.as_bytes()
            .as_ptr_range()
            .contains(&entry.path.as_ptr())
    );
}
```

And two don't check a result at all. They only ask that nothing panics, whatever comes in:

```rust
proptest! {
    #[test]
    fn no_text_makes_it_panic(line in ".*") {
        let _ = Entry::parse(&line);
    }

    #[test]
    fn a_damaged_line_does_not_make_it_panic(at in 0..LINE.len(), with in ".{0,3}") {
        let _ = Entry::parse(&format!("{}{with}{}", &LINE[..at], &LINE[at + 1..]));
    }
}
```

The second one is worth a thought. Completely random text is refused at the first field, so it never reaches the later code. A *nearly* right line gets much further. Make your random input almost valid.

## Break it: is it really faster?

"No copies" sounds fast. How much is it worth? Two examples in `sift-core` find out. `make_log` writes an invented log, always the same one, and `compare` reads it twice: once as it is, and once with a `String` for each of the five text fields. It counts allocations too, by putting a counter in front of the system's allocator.

```text
$ cargo run --release --example make_log -- 1000000 > big.log
$ cargo run --release --example compare -- big.log
borrowed     264 ns a line, 0.0 allocations, 4756 slow
owned        316 ns a line, 5.0 allocations, 4756 slow
```

The copies cost about 50 ns a line. That's real, and with several threads fighting for the allocator it gets more. But look at the other number. Even without any copy, a line takes 264 ns, and that's a lot for looking at 106 bytes. **Most of the time goes somewhere else**, and it wasn't in the plan.

We leave that alone for now, on purpose. First the program gets its features, and then a profiler shows where the time goes (F1.4). Guessing would have been wrong here, and it usually is.

> [!PITFALL]
> Always measure with `--release`. Without it, nothing is optimized, and the slow parts are different ones.

> [!INTERVIEW]
> *"When would you use `String` instead of `&str` in a struct?"* When the struct has to live on its own: it's stored, sent to another thread for long, or returned after the source is gone. Borrow for things that are looked at and dropped, own for things that are kept. `Entry` borrows. The groups in F1.3 own their names, because they outlive every line.

## Practice

**1.** Will this compile? Say why before you try it.

```rust
let mut line = String::from(FIRST_LINE);
let entry = Entry::parse(&line)?;
line.clear();
println!("{}", entry.path);
```

:::answer
No. `entry` points into `line`, and `clear` needs `&mut line`, while the `println!` still uses the entry (error E0502). Move the `println!` above `clear` and it compiles, because the borrow ends at its last use.
:::

**2.** Add `entry.hour()`, which returns the day and the hour, such as `24/Dec/2026:09`. It should copy nothing, and the result has to be usable after the entry is gone.

:::hint
The second half of the task is about the return type. What does the text point into?
:::

:::solution
```rust
/// Day and hour, such as `24/Dec/2026:09`.
pub fn hour(&self) -> &'a str {
    let end = self.time.match_indices(':').nth(1).map(|(at, _)| at);
    &self.time[..end.unwrap_or(self.time.len())]
}
```

With `-> &str` it would borrow the entry.
:::

**3.** Add `entry.param("id")`, which finds the value of one parameter in the query.

:::solution
```rust
/// The value of one parameter in the query, such as `7` for `id` in `?id=7&page=2`.
pub fn param(&self, name: &str) -> Option<&'a str> {
    self.query?
        .split('&')
        .filter_map(|pair| pair.split_once('='))
        .find_map(|(key, value)| (key == name).then_some(value))
}
```

The value is as it stands in the log, so `%20` is still `%20`. Turning it into a space needs new text, and with that a copy.
:::

## The project so far

:::solution crates/sift-core/src/lib.rs
```rust
//! Reads web server logs without copying them.

mod entry;

pub use entry::{Entry, ParseError, Status};

/// Every line of `text`, parsed. A bad line is an `Err` and doesn't stop the rest.
pub fn entries(text: &str) -> impl Iterator<Item = Result<Entry<'_>, ParseError>> {
    text.lines().map(Entry::parse)
}
```
:::

:::solution crates/sift-core/src/entry.rs
```rust
//! One line of the log.

/// One request. The text fields point into the line it was read from.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Entry<'a> {
    pub client: &'a str,
    pub time: &'a str,
    pub method: &'a str,
    pub path: &'a str,
    pub query: Option<&'a str>,
    pub status: Status,
    pub bytes: u64,
    pub agent: &'a str,
    pub millis: u32,
}

/// An HTTP status, always between 100 and 599.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub struct Status(u16);

impl Status {
    pub fn new(code: u16) -> Option<Self> {
        (100..=599).contains(&code).then_some(Self(code))
    }

    pub fn code(self) -> u16 {
        self.0
    }

    pub fn is_server_error(self) -> bool {
        self.0 >= 500
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, thiserror::Error)]
#[error("no valid {field} at column {column}")]
pub struct ParseError {
    pub field: &'static str,
    pub column: usize,
}

impl<'a> Entry<'a> {
    pub fn parse(line: &'a str) -> Result<Self, ParseError> {
        let mut cursor = Cursor { line, rest: line };
        let client = cursor.until("client", " ")?;
        cursor.until("user", " [")?;
        let time = cursor.until("time", "] \"")?;
        let method = cursor.until("method", " ")?;
        let target = cursor.until("path", " ")?;
        cursor.until("protocol", "\" ")?;
        let bad_status = cursor.error("status");
        let status = Status::new(cursor.number("status", " ")?).ok_or(bad_status)?;
        let bytes = cursor.number("size", " \"")?;
        cursor.until("referrer", "\" \"")?;
        let agent = cursor.until("agent", "\" ")?;
        let millis = cursor.number("duration", "ms")?;

        let (path, query) = match target.split_once('?') {
            Some((path, query)) => (path, Some(query)),
            None => (target, None),
        };
        Ok(Entry {
            client,
            time,
            method,
            path,
            query,
            status,
            bytes,
            agent,
            millis,
        })
    }
}

/// Walks through a line from left to right.
struct Cursor<'a> {
    line: &'a str,
    rest: &'a str,
}

impl<'a> Cursor<'a> {
    /// Everything up to `stop`. The cursor moves behind it.
    fn until(&mut self, field: &'static str, stop: &str) -> Result<&'a str, ParseError> {
        match self.rest.split_once(stop) {
            Some((found, rest)) if !found.is_empty() => {
                self.rest = rest;
                Ok(found)
            }
            _ => Err(self.error(field)),
        }
    }

    fn number<N: std::str::FromStr>(
        &mut self,
        field: &'static str,
        stop: &str,
    ) -> Result<N, ParseError> {
        let error = self.error(field);
        self.until(field, stop)?.parse().map_err(|_| error)
    }

    fn error(&self, field: &'static str) -> ParseError {
        ParseError {
            field,
            column: self.line.len() - self.rest.len() + 1,
        }
    }
}
```
:::

:::solution crates/sift-core/tests/parsing.rs
```rust
#![allow(clippy::unwrap_used)]

use proptest::prelude::*;
use sift_core::{Entry, ParseError, Status, entries};

const LINE: &str = r#"192.0.2.10 - - [24/Dec/2026:09:15:02 +0000] "GET /api/orders?id=7 HTTP/1.1" 200 5123 "-" "curl/8.5.0" 42ms"#;

#[test]
fn reads_every_field() {
    let entry = Entry::parse(LINE).unwrap();
    assert_eq!(entry.client, "192.0.2.10");
    assert_eq!(entry.time, "24/Dec/2026:09:15:02 +0000");
    assert_eq!((entry.method, entry.path), ("GET", "/api/orders"));
    assert_eq!(entry.query, Some("id=7"));
    assert_eq!(entry.status, Status::new(200).unwrap());
    assert_eq!((entry.bytes, entry.millis), (5123, 42));
    assert_eq!(entry.agent, "curl/8.5.0");
}

#[test]
fn the_fields_point_into_the_line() {
    let line = LINE.to_owned();
    let entry = Entry::parse(&line).unwrap();
    assert!(
        line.as_bytes()
            .as_ptr_range()
            .contains(&entry.path.as_ptr())
    );
}

#[test]
fn an_error_says_where() {
    let error = |line: &str| Entry::parse(line).unwrap_err();
    let line = LINE.replace(" 200 ", " 999 ");
    assert_eq!(error("").to_string(), "no valid client at column 1");
    assert_eq!(error(&line).to_string(), "no valid status at column 77");
    assert_eq!(
        error(&LINE.replace("5123", "many")),
        ParseError {
            field: "size",
            column: 81
        }
    );
}

#[test]
fn a_bad_line_does_not_stop_the_rest() {
    let text = format!("{LINE}\n-- worker restarted --\n{LINE}\n");
    let good: Vec<bool> = entries(&text).map(|e| e.is_ok()).collect();
    assert_eq!(good, [true, false, true]);
}

proptest! {
    #[test]
    fn no_text_makes_it_panic(line in ".*") {
        let _ = Entry::parse(&line);
    }

    #[test]
    fn a_damaged_line_does_not_make_it_panic(at in 0..LINE.len(), with in ".{0,3}") {
        let _ = Entry::parse(&format!("{}{with}{}", &LINE[..at], &LINE[at + 1..]));
    }
}
```
:::

:::solution The two examples
`crates/sift-core/examples/make_log.rs`:

```rust
//! Writes an invented log: `cargo run --release --example make_log -- 1000000 > big.log`

use std::io::{self, BufWriter, Write};

/// A tiny random number generator. The same start always gives the same log.
struct Dice(u64);

impl Dice {
    fn roll(&mut self, sides: u64) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        self.0 % sides
    }

    fn pick<T: Copy>(&mut self, from: &[T]) -> T {
        from[self.roll(from.len() as u64) as usize]
    }
}

fn main() -> io::Result<()> {
    let lines: u64 = std::env::args()
        .nth(1)
        .and_then(|n| n.parse().ok())
        .unwrap_or(1000);
    let mut dice = Dice(2026);
    let mut out = BufWriter::new(io::stdout().lock());
    for n in 0..lines {
        if dice.roll(10_000) == 0 {
            writeln!(out, "-- worker restarted --")?;
            continue;
        }
        let second = n * 86_400 / lines;
        let (h, m, s) = (second / 3600, second / 60 % 60, second % 60);
        let (method, path, usual) = dice.pick(&[
            ("GET", "/", 8),
            ("GET", "/assets/site.css", 2),
            ("GET", "/assets/app.js", 3),
            ("GET", "/api/orders", 40),
            ("GET", "/api/orders", 40),
            ("POST", "/api/orders", 90),
            ("GET", "/api/search", 120),
            ("POST", "/login", 150),
        ]);
        // Search breaks between 14:00 and 14:30.
        let broken = path == "/api/search" && h == 14 && m < 30;
        let status = match dice.roll(1000) {
            0..=1 => 500,
            2..=20 => 404,
            _ if broken && dice.roll(3) == 0 => 503,
            _ if method == "POST" => 201,
            _ => 200,
        };
        let mut millis = usual / 2 + dice.roll(usual);
        if broken || dice.roll(200) == 0 {
            millis *= 20;
        }
        let query = if path == "/api/search" { "?q=lamp" } else { "" };
        let agent = dice.pick(&[
            "Mozilla/5.0 (X11; Linux x86_64)",
            "curl/8.5.0",
            "okhttp/4.12",
        ]);
        writeln!(
            out,
            "192.0.2.{} - - [24/Dec/2026:{h:02}:{m:02}:{s:02} +0000] \"{method} {path}{query} HTTP/1.1\" {status} {} \"-\" \"{agent}\" {millis}ms",
            1 + dice.roll(200),
            200 + dice.roll(20_000),
        )?;
    }
    out.flush()
}
```

`crates/sift-core/examples/compare.rs`:

```rust
//! Counts what a copy of every field costs: `cargo run --release --example compare -- big.log`
#![expect(unsafe_code, reason = "an allocator can't be written without it")]

use sift_core::entries;
use std::alloc::{GlobalAlloc, Layout, System};
use std::hint::black_box;
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};
use std::time::Instant;

struct Counting;
static ALLOCATIONS: AtomicU64 = AtomicU64::new(0);

// SAFETY: every call goes straight to the system's allocator.
unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        ALLOCATIONS.fetch_add(1, Relaxed);
        unsafe { System.alloc(layout) }
    }
    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        unsafe { System.dealloc(ptr, layout) }
    }
}

#[global_allocator]
static COUNTING: Counting = Counting;

fn measure(name: &str, lines: usize, work: impl Fn() -> u64) {
    let before = ALLOCATIONS.load(Relaxed);
    let start = Instant::now();
    let slow = black_box(work());
    let nanos = start.elapsed().as_nanos() as f64 / lines as f64;
    let count = (ALLOCATIONS.load(Relaxed) - before) as f64 / lines as f64;
    println!("{name:<10} {nanos:>5.0} ns a line, {count:.1} allocations, {slow} slow");
}

fn main() {
    let path = std::env::args().nth(1).expect("usage: compare FILE");
    let text = std::fs::read_to_string(path).expect("can't read the log");
    let lines = text.lines().count();
    measure("borrowed", lines, || {
        entries(&text).flatten().filter(|e| e.millis > 1000).count() as u64
    });
    measure("owned", lines, || {
        let mut slow = 0;
        for e in entries(&text).flatten() {
            let owned = [e.client, e.time, e.method, e.path, e.agent].map(str::to_owned);
            black_box(&owned);
            slow += u64::from(e.millis > 1000);
        }
        slow
    });
}
```
:::

## Self-check

> [!CHECK]
> - What does `'a` in `Entry<'a>` promise, and to whom?
> - Why does `until` return `&'a str` and not `&str`?
> - What do you know about a number once it's inside a `Status`?
> - Why does `entries` return a `Result` for each line instead of one for the whole file?

## Checkpoint

You have a workspace with a library that reads a log line without copying it, says where a bad line goes wrong, and doesn't panic on anything a random generator came up with. Next, [F1.2](/tracks/rust-full-scale/f1-2-filters) turns it into a program: filters that are typed on the command line, and traits that let them plug together.
