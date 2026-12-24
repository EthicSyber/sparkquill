---
title: "F1.2: Filters that plug together"
group: "Level 1: Solid (sift)"
summary: "Turn typed conditions such as status>=500 into values that can't be nonsense, let closures and lists be filters through one trait, and read any file with one line in memory."
tags: [rust, cli]
---
## What you'll build

The first useful version of the program. It prints the lines that fit your conditions:

```text
$ sift big.log --where 'status>=500' --where 'path^=/api/orders' | head -2
192.0.2.193 - - [24/Dec/2026:00:02:23 +0000] "GET /api/orders HTTP/1.1" 500 15392 "-" "okhttp/4.12" 20ms
192.0.2.64 - - [24/Dec/2026:00:06:54 +0000] "GET /api/orders HTTP/1.1" 500 3621 "-" "curl/8.5.0" 23ms
$ sift big.log --where 'speed>=500'
error: invalid value 'speed>=500' for '--where <CONDITION>': there's no field "speed" (try client, method, path, agent, status, bytes, millis)

For more information, try '--help'.
```

## What you'll learn

- A trait with one job, and implementing it for closures and for lists
- `impl Trait`, generics and `dyn`: what each costs, and when to take which
- Enums that can't hold nonsense, and `FromStr` to get into them
- Why an iterator can't hand out pieces of its own buffer, and what to do instead
- What `| head` does to your program

## The plan

```text
"status>=500"  ──FromStr──►  Condition ─┐
                                        ├─ Filter ──► scan(input, filter, found)
|e| e.millis > 1000  ───────────────────┘                          │
                                                        prints the line
```

Conditions come from a person and are known only when the program runs. Closures come from you and are known when it's compiled. `scan` shouldn't care which it gets.

## Step 1: a trait with one job

```rust
pub trait Filter {
    fn keep(&self, entry: &Entry<'_>) -> bool;

    /// Keeps what both keep.
    fn and<F: Filter>(self, other: F) -> And<Self, F>
    where
        Self: Sized,
    {
        And(self, other)
    }
}
```

`keep` answers one question. `and` is a **provided method**: whoever implements `keep` gets it for free. It needs `where Self: Sized` because it takes `self` by value, and a value can only be moved if its size is known. Without that line, `dyn Filter` wouldn't be allowed at all.

Now the interesting part. One `impl` makes every fitting closure a filter:

```rust
/// Every matching closure is a filter.
impl<F: Fn(&Entry<'_>) -> bool> Filter for F {
    fn keep(&self, entry: &Entry<'_>) -> bool {
        self(entry)
    }
}
```

This is a **blanket implementation**: for *every* type `F` that can be called like this. The same trick works for a list of filters. A slice of filters is a filter as well, one that wants all of them to agree:

```rust
/// Keeps what every filter in the list keeps, and everything if it's empty.
impl<F: Filter> Filter for [F] {
    fn keep(&self, entry: &Entry<'_>) -> bool {
        self.iter().all(|filter| filter.keep(entry))
    }
}

pub struct And<A, B>(A, B);

impl<A: Filter, B: Filter> Filter for And<A, B> {
    fn keep(&self, entry: &Entry<'_>) -> bool {
        self.0.keep(entry) && self.1.keep(entry)
    }
}
```

`all` on an empty list is `true`. So without any `--where`, everything is kept, and there's no special case for it anywhere.

### Generic or dyn?

`And<A, B>` knows both types when it's compiled. The compiler makes a separate version for each pair and usually puts the code of both filters right into the loop. Nothing is looked up while it runs.

| | Decided when | Cost for each call | Take it when |
|---|---|---|---|
| generic (`F: Filter`) | compiling | none, but a copy of the code for each type | the caller knows the type, and it's in a hot loop |
| `&dyn Filter` | running | one jump through a table | many kinds in one list, or shorter compile times |
| an `enum` | running | one `match` | you know all kinds in advance |

Conditions typed by a person are a fixed set of kinds. So they're an enum.

## Step 2: a condition that can't be nonsense

The first idea might be a struct with three texts: `field`, `test` and `value`. Then `path >= 5` and `status ^= hello` are valid values, and each place that uses one has to deal with that. Look at what this enum allows instead:

```rust
/// A filter that was typed by a person, such as `status>=500` or `path^=/api`.
#[derive(Debug, Clone, PartialEq)]
pub enum Condition {
    Text(TextField, TextTest, String),
    Number(NumberField, NumberTest, u64),
}
```

`TextTest` has *is*, *is not*, *starts with* and *contains*. `NumberTest` has *is*, *is not*, *at least* and *at most*. A number field with a "starts with" **can't be written down**. It's already gone before the first line of the log is read, and `keep` has no "that makes no sense" case:

```rust
impl Filter for Condition {
    fn keep(&self, entry: &Entry<'_>) -> bool {
        match self {
            Condition::Text(field, test, wanted) => {
                let found = field.of(entry);
                match test {
                    TextTest::Is => found == wanted,
                    TextTest::IsNot => found != wanted,
                    TextTest::StartsWith => found.starts_with(wanted),
                    TextTest::Contains => found.contains(wanted),
                }
            }
            Condition::Number(field, test, wanted) => {
                let found = field.of(entry);
                match test {
                    NumberTest::Is => found == *wanted,
                    NumberTest::IsNot => found != *wanted,
                    NumberTest::AtLeast => found >= *wanted,
                    NumberTest::AtMost => found <= *wanted,
                }
            }
        }
    }
}
```

## Step 3: from text to condition

```rust
impl FromStr for Condition {
    type Err = ConditionError;

    fn from_str(text: &str) -> Result<Self, Self::Err> {
        let end = text
            .find(|c: char| !c.is_ascii_alphabetic())
            .unwrap_or(text.len());
        let (name, rest) = text.split_at(end);
        let test = ["!=", ">=", "<=", "^=", "*=", "="]
            .into_iter()
            .find(|sign| rest.starts_with(sign))
            .unwrap_or("");
        let value = &rest[test.len()..];

        let number = match name {
            "status" => NumberField::Status,
            "bytes" => NumberField::Bytes,
            "millis" => NumberField::Millis,
            _ => {
                let field = name.parse()?;
                let test = match test {
                    "=" => TextTest::Is,
                    "!=" => TextTest::IsNot,
                    "^=" => TextTest::StartsWith,
                    "*=" => TextTest::Contains,
                    _ => return Err(ConditionError::Test("text")),
                };
                return Ok(Condition::Text(field, test, value.to_owned()));
            }
        };
        let test = match test {
            "=" => NumberTest::Is,
            "!=" => NumberTest::IsNot,
            ">=" => NumberTest::AtLeast,
            "<=" => NumberTest::AtMost,
            _ => return Err(ConditionError::Test("a number")),
        };
        let value = value
            .parse()
            .map_err(|_| ConditionError::Number(value.to_owned()))?;
        Ok(Condition::Number(number, test, value))
    }
}
```

`FromStr` is the standard library's trait behind `"...".parse()`. It's worth using because others know it. clap finds it by itself, so in the program this is all it takes:

```rust
/// Only entries like this: status>=500, path^=/api, agent*=curl (can be repeated)
#[arg(long = "where", value_name = "CONDITION")]
conditions: Vec<Condition>,
```

And clap puts our error behind its own words, which gives the message you saw at the top.

> [!PITFALL]
> The order in the list of signs matters. `=` has to come last. If it came first, `!=` would still work, but only by luck, and a new sign such as `=~` would be read as `=` with the value `~...`.

## Step 4: one line in memory

`entries` from the last lesson needs the whole file as one `&str`. For 1 GB that's 1 GB of memory, and one single byte that isn't UTF-8 makes `read_to_string` give up on the file.

It would be nice to have an iterator that reads a line, hands it out, and uses the same buffer for the next. Try to write it, and the compiler stops you:

```text
error: associated type `Iterator::Item` is declared without lifetime parameters, so using a borrowed type for them requires that lifetime to come from the implemented type
 --> src/main.rs:5:17
  |
5 |     type Item = &str;
  |                 ^
```

It's right. `collect()` would keep all the items at once, and they'd all point into the same buffer, whose contents have been replaced ten times by then. `Iterator` promises that items stay valid while you ask for the next one, and here they don't.

So turn it round. Don't hand the entries out, **take a function in** and call it for each entry:

```rust
/// Calls `found` for each entry that the filter keeps, with the line as it was in the file.
/// There is only ever one line in memory.
pub fn scan<F: Filter + ?Sized>(
    mut input: impl BufRead,
    filter: &F,
    mut found: impl FnMut(&Entry<'_>, &[u8]) -> io::Result<()>,
) -> io::Result<Lines> {
    let mut lines = Lines::default();
    let mut line = Vec::new();
    while input.read_until(b'\n', &mut line)? > 0 {
        lines.read += 1;
        match parse(&line) {
            Some(entry) if filter.keep(&entry) => found(&entry, &line)?,
            Some(_) => {}
            None => lines.bad += 1,
        }
        line.clear();
    }
    Ok(lines)
}

fn parse(line: &[u8]) -> Option<Entry<'_>> {
    Entry::parse(str::from_utf8(line).ok()?).ok()
}
```

`for<'x>` isn't written anywhere, but it's there: `FnMut(&Entry<'_>, &[u8])` means "works for *any* lifetime, however short". So `found` can't keep the entry. It may look at it, copy what it needs, and that's all.

Three more things:

- `line` is made once. `clear` keeps its memory, so after the longest line nothing is allocated any more.
- It reads bytes, not text. A line that isn't UTF-8 is *one bad line*, not the end.
- `F: ?Sized` allows a slice as the filter. Slices have no fixed size, so they're refused unless you say this.

## Step 5: the program

```rust
use anyhow::{Context, Result};
use clap::Parser;
use sift_core::{Condition, scan};
use std::fs::File;
use std::io::{self, BufRead, BufReader, BufWriter, ErrorKind, Write};
use std::path::{Path, PathBuf};

/// Find the requests you are looking for in a web server's log.
#[derive(Parser)]
#[command(version)]
struct Args {
    /// The log, or - for standard input
    file: PathBuf,
    /// Only entries like this: status>=500, path^=/api, agent*=curl (can be repeated)
    #[arg(long = "where", value_name = "CONDITION")]
    conditions: Vec<Condition>,
}

fn main() -> Result<()> {
    let args = Args::parse();
    let input = open(&args.file)?;
    let mut out = BufWriter::new(io::stdout().lock());
    let lines = scan(input, args.conditions.as_slice(), |_, line| {
        out.write_all(line)
    })
    .and_then(|lines| out.flush().map(|()| lines));
    match lines {
        Ok(lines) if lines.bad > 0 => eprintln!("{} lines could not be read", lines.bad),
        Ok(_) => {}
        // `sift big.log | head` stops listening after ten lines. That's no failure.
        Err(e) if e.kind() == ErrorKind::BrokenPipe => {}
        Err(e) => return Err(e).context("can't go through the log"),
    }
    Ok(())
}

fn open(path: &Path) -> Result<Box<dyn BufRead>> {
    if path == Path::new("-") {
        return Ok(Box::new(io::stdin().lock()));
    }
    let file = File::open(path).with_context(|| format!("can't open {}", path.display()))?;
    Ok(Box::new(BufReader::with_capacity(1 << 18, file)))
}
```

`open` returns `Box<dyn BufRead>`, since a file and standard input are different types and one variable has to hold either. That's a jump through a table for each line, which you can't measure next to the parsing.

## Break it: `| head`

A first version used `println!`. It works, until somebody does the most normal thing in the world:

```text
$ sift big.log | head -1
192.0.2.151 - - [24/Dec/2026:00:00:00 +0000] "POST /login HTTP/1.1" 201 16719 "-" "Mozilla/5.0 (X11; Linux x86_64)" 75ms
thread 'main' panicked at library/std/src/io/stdio.rs:1209:9:
failed printing to stdout: Broken pipe (os error 32)
```

`head` prints one line and leaves. The next write into the pipe fails with "broken pipe", and `println!` panics when it can't write. A shell script that checks for errors would now think that something went wrong.

In our version the closure returns the error, `scan` stops at once and hands it up, and `main` knows that this one is no failure. It isn't only polite. It also saves the work: `| head` on a file of 1 GB is finished immediately.

> [!TIP]
> `BufWriter` collects small writes into big ones. It writes the rest when it's dropped, but then nobody hears about an error. So `flush` it yourself at the end, and look at the result.

## Practice

**1.** `Filter` is implemented for every `F: Fn(&Entry<'_>) -> bool`, and also for `Condition`. Why isn't that a conflict? Could `Condition` be callable too?

:::answer
Two implementations may not fit the same type. `Condition` is a type of this crate and doesn't implement `Fn`, and since only this crate could add that, the compiler can be sure. With a type from another crate it would refuse, because that crate might implement `Fn` in a later version.
:::

**2.** Add `or` to `Filter`.

:::solution
```rust
/// Keeps what at least one of them keeps.
fn or<F: Filter>(self, other: F) -> Or<Self, F>
where
    Self: Sized,
{
    Or(self, other)
}
```

```rust
pub struct Or<A, B>(A, B);

impl<A: Filter, B: Filter> Filter for Or<A, B> {
    fn keep(&self, entry: &Entry<'_>) -> bool {
        self.0.keep(entry) || self.1.keep(entry)
    }
}
```
:::

**3.** Let people filter by time: `--where 'time^=24/Dec/2026:14'` for everything from two to three o'clock. Before you start, guess how many places have to change.

:::solution
Three, and the compiler leads you to the second one:

1. Add `Time` to `enum TextField`.
2. `TextField::of` doesn't compile now, because its `match` misses a case: `TextField::Time => entry.time`.
3. Add `"time" => TextField::Time` in `FromStr`. The compiler can't find this one, because the `match` there has a `_`. A test finds it.
:::

## The project so far

New in the top `Cargo.toml`, so that other crates of the workspace can write `sift-core.workspace = true`:

```toml
[workspace.dependencies]
sift-core = { path = "crates/sift-core" }
```

:::solution crates/sift-cli/Cargo.toml
```toml
[package]
name = "sift-cli"
version.workspace = true
edition.workspace = true

[[bin]]
name = "sift"
path = "src/main.rs"

[dependencies]
anyhow = "1.0.105"
clap = { version = "4.6.10", features = ["derive"] }
sift-core.workspace = true

[lints]
workspace = true
```
:::

:::solution crates/sift-core/src/lib.rs
```rust
//! Reads web server logs without copying them, and finds the lines you ask for.

mod entry;
mod filter;
mod scan;

pub use entry::{Entry, ParseError, Status};
pub use filter::{
    And, Condition, ConditionError, Filter, NumberField, NumberTest, TextField, TextTest,
};
pub use scan::{Lines, scan};

/// Every line of `text`, parsed. A bad line is an `Err` and doesn't stop the rest.
pub fn entries(text: &str) -> impl Iterator<Item = Result<Entry<'_>, ParseError>> {
    text.lines().map(Entry::parse)
}
```
:::

:::solution crates/sift-core/src/filter.rs
```rust
//! Decides which entries count.

use crate::Entry;
use std::str::FromStr;

pub trait Filter {
    fn keep(&self, entry: &Entry<'_>) -> bool;

    /// Keeps what both keep.
    fn and<F: Filter>(self, other: F) -> And<Self, F>
    where
        Self: Sized,
    {
        And(self, other)
    }
}

/// Every matching closure is a filter.
impl<F: Fn(&Entry<'_>) -> bool> Filter for F {
    fn keep(&self, entry: &Entry<'_>) -> bool {
        self(entry)
    }
}

/// Keeps what every filter in the list keeps, and everything if it's empty.
impl<F: Filter> Filter for [F] {
    fn keep(&self, entry: &Entry<'_>) -> bool {
        self.iter().all(|filter| filter.keep(entry))
    }
}

pub struct And<A, B>(A, B);

impl<A: Filter, B: Filter> Filter for And<A, B> {
    fn keep(&self, entry: &Entry<'_>) -> bool {
        self.0.keep(entry) && self.1.keep(entry)
    }
}

/// A filter that was typed by a person, such as `status>=500` or `path^=/api`.
#[derive(Debug, Clone, PartialEq)]
pub enum Condition {
    Text(TextField, TextTest, String),
    Number(NumberField, NumberTest, u64),
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum TextField {
    Client,
    Method,
    Path,
    Agent,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum NumberField {
    Status,
    Bytes,
    Millis,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum TextTest {
    Is,
    IsNot,
    StartsWith,
    Contains,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum NumberTest {
    Is,
    IsNot,
    AtLeast,
    AtMost,
}

impl TextField {
    pub fn of<'a>(self, entry: &Entry<'a>) -> &'a str {
        match self {
            TextField::Client => entry.client,
            TextField::Method => entry.method,
            TextField::Path => entry.path,
            TextField::Agent => entry.agent,
        }
    }
}

impl NumberField {
    pub fn of(self, entry: &Entry<'_>) -> u64 {
        match self {
            NumberField::Status => entry.status.code().into(),
            NumberField::Bytes => entry.bytes,
            NumberField::Millis => entry.millis.into(),
        }
    }
}

impl Filter for Condition {
    fn keep(&self, entry: &Entry<'_>) -> bool {
        match self {
            Condition::Text(field, test, wanted) => {
                let found = field.of(entry);
                match test {
                    TextTest::Is => found == wanted,
                    TextTest::IsNot => found != wanted,
                    TextTest::StartsWith => found.starts_with(wanted),
                    TextTest::Contains => found.contains(wanted),
                }
            }
            Condition::Number(field, test, wanted) => {
                let found = field.of(entry);
                match test {
                    NumberTest::Is => found == *wanted,
                    NumberTest::IsNot => found != *wanted,
                    NumberTest::AtLeast => found >= *wanted,
                    NumberTest::AtMost => found <= *wanted,
                }
            }
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq, thiserror::Error)]
pub enum ConditionError {
    #[error("there's no field {0:?} (try client, method, path, agent, status, bytes, millis)")]
    Field(String),
    #[error("{0} can't be compared that way (text: = != ^= *=, numbers: = != >= <=)")]
    Test(&'static str),
    #[error("{0:?} isn't a number")]
    Number(String),
}

impl FromStr for TextField {
    type Err = ConditionError;

    fn from_str(name: &str) -> Result<Self, Self::Err> {
        Ok(match name {
            "client" => TextField::Client,
            "method" => TextField::Method,
            "path" => TextField::Path,
            "agent" => TextField::Agent,
            _ => return Err(ConditionError::Field(name.to_owned())),
        })
    }
}

impl FromStr for Condition {
    type Err = ConditionError;

    fn from_str(text: &str) -> Result<Self, Self::Err> {
        let end = text
            .find(|c: char| !c.is_ascii_alphabetic())
            .unwrap_or(text.len());
        let (name, rest) = text.split_at(end);
        let test = ["!=", ">=", "<=", "^=", "*=", "="]
            .into_iter()
            .find(|sign| rest.starts_with(sign))
            .unwrap_or("");
        let value = &rest[test.len()..];

        let number = match name {
            "status" => NumberField::Status,
            "bytes" => NumberField::Bytes,
            "millis" => NumberField::Millis,
            _ => {
                let field = name.parse()?;
                let test = match test {
                    "=" => TextTest::Is,
                    "!=" => TextTest::IsNot,
                    "^=" => TextTest::StartsWith,
                    "*=" => TextTest::Contains,
                    _ => return Err(ConditionError::Test("text")),
                };
                return Ok(Condition::Text(field, test, value.to_owned()));
            }
        };
        let test = match test {
            "=" => NumberTest::Is,
            "!=" => NumberTest::IsNot,
            ">=" => NumberTest::AtLeast,
            "<=" => NumberTest::AtMost,
            _ => return Err(ConditionError::Test("a number")),
        };
        let value = value
            .parse()
            .map_err(|_| ConditionError::Number(value.to_owned()))?;
        Ok(Condition::Number(number, test, value))
    }
}
```
:::

:::solution crates/sift-core/src/scan.rs
```rust
//! Runs a log through a filter.

use crate::{Entry, Filter};
use std::io::{self, BufRead};

#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct Lines {
    pub read: u64,
    pub bad: u64,
}

/// Calls `found` for each entry that the filter keeps, with the line as it was in the file.
/// There is only ever one line in memory.
pub fn scan<F: Filter + ?Sized>(
    mut input: impl BufRead,
    filter: &F,
    mut found: impl FnMut(&Entry<'_>, &[u8]) -> io::Result<()>,
) -> io::Result<Lines> {
    let mut lines = Lines::default();
    let mut line = Vec::new();
    while input.read_until(b'\n', &mut line)? > 0 {
        lines.read += 1;
        match parse(&line) {
            Some(entry) if filter.keep(&entry) => found(&entry, &line)?,
            Some(_) => {}
            None => lines.bad += 1,
        }
        line.clear();
    }
    Ok(lines)
}

fn parse(line: &[u8]) -> Option<Entry<'_>> {
    Entry::parse(str::from_utf8(line).ok()?).ok()
}
```
:::

:::solution The tests
`crates/sift-core/tests/filters.rs`:

```rust
#![allow(clippy::unwrap_used)]

use sift_core::{Condition, Entry, Filter, scan};
use std::io;

fn line(path: &str, status: u16, millis: u32) -> String {
    format!(
        "192.0.2.1 - - [24/Dec/2026:09:15:02 +0000] \"GET {path} HTTP/1.1\" {status} 100 \"-\" \"curl/8.5.0\" {millis}ms\n"
    )
}

fn keeps(condition: &str) -> bool {
    let line = line("/api/orders", 503, 42);
    let condition: Condition = condition.parse().unwrap();
    condition.keep(&Entry::parse(&line).unwrap())
}

#[test]
fn conditions_compare_the_right_way() {
    for yes in [
        "status>=500",
        "status!=200",
        "millis<=42",
        "path^=/api",
        "agent*=curl",
        "method=GET",
    ] {
        assert!(keeps(yes), "{yes}");
    }
    for no in [
        "status>=504",
        "bytes=99",
        "path=/api",
        "path!=/api/orders",
        "client^=10.",
    ] {
        assert!(!keeps(no), "{no}");
    }
}

#[test]
fn a_bad_condition_says_what_is_wrong() {
    let error = |text: &str| text.parse::<Condition>().unwrap_err().to_string();
    assert!(error("speed>=5").contains("no field \"speed\""));
    assert!(error("path>=5").contains("text can't be compared"));
    assert_eq!(error("status>=high"), "\"high\" isn't a number");
    assert!(error("").contains("no field"));
}

#[test]
fn filters_can_be_joined() {
    let text = line("/a", 500, 1);
    let entry = Entry::parse(&text).unwrap();
    let failed = |e: &Entry<'_>| e.status.is_server_error();
    let slow = |e: &Entry<'_>| e.millis > 1000;
    assert!(failed.keep(&entry));
    assert!(!failed.and(slow).keep(&entry));
}

#[test]
fn bad_lines_are_counted_and_skipped() {
    let mut text = line("/a", 200, 1).into_bytes();
    text.extend(b"\xff\xfe\n-- worker restarted --\n");
    text.extend(line("/b", 500, 1).bytes());
    let mut paths = Vec::new();
    let everything: &[Condition] = &[];
    let lines = scan(&text[..], everything, |entry, _| {
        paths.push(entry.path.to_owned());
        Ok(())
    })
    .unwrap();
    assert_eq!((lines.read, lines.bad), (4, 2));
    assert_eq!(paths, ["/a", "/b"]);
}

#[test]
fn a_failed_write_stops_the_scan() {
    let text = line("/a", 200, 1).repeat(3);
    let mut calls = 0;
    let everything: &[Condition] = &[];
    let result = scan(text.as_bytes(), everything, |_, _| {
        calls += 1;
        Err(io::ErrorKind::BrokenPipe.into())
    });
    assert_eq!(result.unwrap_err().kind(), io::ErrorKind::BrokenPipe);
    assert_eq!(calls, 1);
}
```

`crates/sift-cli/tests/cli.rs` starts the real program:

```rust
#![allow(clippy::unwrap_used)]

use std::io::Write;
use std::process::{Command, Output, Stdio};

const LOG: &str = "\
192.0.2.1 - - [24/Dec/2026:09:15:02 +0000] \"GET /a HTTP/1.1\" 200 1000000 \"-\" \"curl\" 10ms
192.0.2.2 - - [24/Dec/2026:09:15:03 +0000] \"GET /b HTTP/1.1\" 503 2000000 \"-\" \"curl\" 20ms
broken
";

fn sift(args: &[&str]) -> Output {
    let mut child = Command::new(env!("CARGO_BIN_EXE_sift"))
        .args(args)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    // The program may stop before it reads anything, so a failed write is fine.
    let _ = child.stdin.take().unwrap().write_all(LOG.as_bytes());
    child.wait_with_output().unwrap()
}

#[test]
fn prints_the_lines_that_fit() {
    let output = sift(&["-", "--where", "status>=500"]);
    assert!(output.status.success());
    let second = LOG.lines().nth(1).unwrap();
    assert_eq!(
        String::from_utf8(output.stdout).unwrap(),
        format!("{second}\n")
    );
    assert_eq!(output.stderr, b"1 lines could not be read\n");
}

#[test]
fn refuses_a_condition_it_does_not_know() {
    let output = sift(&["-", "--where", "speed>=5"]);
    assert_eq!(output.status.code(), Some(2));
    assert!(String::from_utf8_lossy(&output.stderr).contains("there's no field \"speed\""));
}
```
:::

## Self-check

> [!CHECK]
> - What does a blanket implementation do, and which one makes closures into filters?
> - Which wrong conditions can't even be written down with this enum?
> - Why does `scan` call a function instead of returning an iterator?
> - What happens in your program when the reader at the other end of a pipe leaves?

## Checkpoint

`sift` finds lines by field, in files of any size, with one line in memory, and it behaves well in a pipe. Next, [F1.3](/tracks/rust-full-scale/f1-3-reports) stops printing lines and starts answering: how many, how much, and how slow.
