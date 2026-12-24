---
title: "F1.5: Change it without fear"
group: "Level 1: Solid (sift)"
summary: "Add a second log format to a finished program without breaking anyone who uses it: borrowed JSON that sometimes can't be borrowed, output that other programs rely on, and a tool that checks your promises."
tags: [rust, json]
---
## What you'll build

People use `sift` now, and they come with wishes. The first: "Our new servers run Caddy. It writes JSON."

```text
{"level":"info","ts":1798103702.125,"logger":"http.log.access","msg":"handled request","request":{"remote_ip":"192.0.2.10","proto":"HTTP/2.0","method":"GET","uri":"/api/search?q=lamp\u0026page=2","headers":{"User-Agent":["curl/8.5.0"],"Accept":["*/*"]}},"duration":0.0424,"size":5123,"status":200}
```

The second: "Can a script read the table?"

```text
$ sift top path big.log --rows 2 --json
{"name":"/api/orders","count":375149,"errors":784,"bytes":3822417764,"p50_ms":49,"p99_ms":132}
{"name":"/","count":125611,"errors":245,"bytes":1285673548,"p50_ms":8,"p99_ms":11}
{"name":"total","count":999909,"errors":2942,"bytes":10197420423,"p50_ms":40,"p99_ms":216}
```

Both have to come in without breaking anything for the people who are already there.

## What you'll learn

- Finding the one place where a change belongs
- Reading JSON without copying, and the case in which that's impossible
- `Cow`, for text that's *usually* borrowed
- Treating output as a promise, and testing it word for word
- Checking with a tool whether a library's new version breaks its users
- Build settings for a program that you hand out

## Step 1: where does it belong?

Write down who knows what today:

| Part | Knows about the text of a line? |
|---|---|
| `Entry::parse` | yes |
| `scan` | only that a line ends with a newline |
| filters, reports, threads, the CLI | no |

A JSON log has one object on each line, so it has newlines in the same places. Then filters, reports and threads can stay as they are. Between `scan` and `Entry::parse` goes one new function that looks at a line and picks the right reader.

Should there be a `--format` option? The first byte already says it: JSON starts with `{`, and a client's address never does. A program that can find something out by itself shouldn't ask. It also works for a file where the server was switched over in the middle.

## Step 2: borrowed JSON

serde can borrow from its input. The struct only names what's needed, and the rest is skipped:

```rust
#[derive(Deserialize)]
struct Request<'a> {
    uri: &'a str,
}
```

It works with the first test line. Then somebody searches for two things at once:

```text
Error("invalid type: string \"/a?x=1&y=2\", expected a borrowed string", line: 1, column: 24)
```

Look at the raw line at the top again. The address has `\u0026` in it. Caddy is written in Go, and Go writes `&` in JSON like that. The real text is `q=lamp&page=2`, and **that text isn't in the line**. There's nothing to point at.

The nasty part: every address without `&` works. In a test with three simple lines you'd never see it. In a real log, exactly the interesting requests would be counted as bad lines.

What you need is "borrowed if possible, and owned if not". That's `Cow`, short for *clone on write*:

```rust
enum Cow<'a, str> {
    Borrowed(&'a str),
    Owned(String),
}
```

```rust
/// The fields that `sift` needs. Everything else in the object is skipped.
#[derive(Deserialize)]
struct JsonLine<'a> {
    #[serde(borrow)]
    ts: &'a RawValue,
    #[serde(borrow)]
    request: Request<'a>,
    duration: f64,
    size: u64,
    status: u16,
}

#[derive(Deserialize)]
struct Request<'a> {
    #[serde(borrow)]
    remote_ip: Cow<'a, str>,
    #[serde(borrow)]
    method: Cow<'a, str>,
    #[serde(borrow)]
    uri: Cow<'a, str>,
    #[serde(borrow, default)]
    headers: Headers<'a>,
}

#[derive(Deserialize, Default)]
struct Headers<'a> {
    #[serde(borrow, default, rename = "User-Agent")]
    agent: Vec<Cow<'a, str>>,
}
```

`#[serde(borrow)]` is needed. Without it, serde always makes the owned kind for a `Cow`, which is correct and slow. `RawValue` keeps the time as it's written, because all we want is its text.

> [!PITFALL]
> `&'a str` in a serde struct is a trap in general. It works until an escape comes along: `\"`, `\n`, `\/` or `\u00e9`. Use `Cow<'a, str>` with `#[serde(borrow)]`, or just `String` where speed doesn't matter.

## Step 3: hand it out without breaking `Entry`

Now there's a problem of design. `Entry` has `&'a str` fields, and they'd have to be `Cow` as well. Then `Entry` isn't `Copy` any more, and every filter that somebody has written against it breaks.

But `scan` gives entries to a *function*, and only for a moment. So the text can be put together here, lent out during the call, and thrown away afterwards:

```rust
/// Hands the entry in this line to `found`, or `None` if there isn't one.
///
/// This is a callback because a JSON text can contain escapes such as `\u0026`. Then the real text
/// isn't in the line, so it's put together here, and the entry can only borrow it for a moment.
pub fn read_entry<T>(line: &[u8], found: impl FnOnce(Option<Entry<'_>>) -> T) -> T {
    if line.first() == Some(&b'{') {
        let parsed: Option<JsonLine<'_>> = serde_json::from_slice(line).ok();
        found(parsed.as_ref().and_then(JsonLine::entry))
    } else {
        found(
            str::from_utf8(line)
                .ok()
                .and_then(|line| Entry::parse(line).ok()),
        )
    }
}
```

`parsed` owns the odd text, if there is any. The entry borrows from `parsed`. Both are gone when the function returns. Had `scan` been an iterator, this wouldn't be possible. The restriction from F1.2, that `found` can't keep the entry, is what makes room for it now.

In `scan` one block changes, and in `parallel.rs`, `filter.rs` and `report.rs` nothing at all:

```rust
read_entry(&line, |entry| {
    match entry {
        Some(entry) if filter.keep(&entry) => found(&entry, &line)?,
        Some(_) => {}
        None => lines.bad += 1,
    }
    Ok::<_, io::Error>(())
})?;
```

One test puts the same request in both formats and expects the same entry. Another checks that broken JSON is one bad line. The same million requests as JSON are 259 MB and take 0.21 seconds, about as fast for each byte as the plain ones, and with the same table at the end.

## Step 4: output is a promise

The table is for people. You may move a column tomorrow, and nobody minds. As soon as a script reads your output, every name in it is a promise.

So don't put `#[derive(Serialize)]` on `Summary`. It looks practical, but then the names of your private fields are the format, and somebody who renames a field breaks a stranger's script without noticing. A separate struct keeps the two apart:

```rust
//! Shows summaries as JSON. Other programs read this: fields may be added, never renamed or removed.

use serde::Serialize;
use sift_core::Summary;
use std::io::{self, Write};

#[derive(Serialize)]
struct Row<'a> {
    name: &'a str,
    count: u64,
    errors: u64,
    bytes: u64,
    p50_ms: Option<u32>,
    p99_ms: Option<u32>,
}

/// One object for each line, so a reader never needs all of them at once.
pub fn write(out: &mut impl Write, rows: &[(&str, &Summary)]) -> io::Result<()> {
    for (name, summary) in rows {
        let row = Row {
            name,
            count: summary.count,
            errors: summary.errors,
            bytes: summary.bytes,
            p50_ms: summary.timings.percentile(50.0),
            p99_ms: summary.timings.percentile(99.0),
        };
        serde_json::to_writer(&mut *out, &row)?;
        out.write_all(b"\n")?;
    }
    Ok(())
}
```

The unit is part of the name: `p99_ms`. "Is that seconds?" is a question that nobody has to ask.

And one test compares the output **word for word**:

```rust
fn the_json_stays_as_it_is() {
    let output = sift(&["top", "path", "-", "--rows", "1", "--json"]);
    assert_eq!(
        String::from_utf8(output.stdout).unwrap(),
        r#"{"name":"/a","count":1,"errors":0,"bytes":1000000,"p50_ms":10,"p99_ms":10}
{"name":"total","count":2,"errors":1,"bytes":3000000,"p50_ms":10,"p99_ms":20}
"#
    );
}
```

Normally, a test that breaks at every little change is a bad one. Here, that's its job. Whoever has to change this test is changing the promise, and should stop and think about it.

## Step 5: is this a breaking change?

A library makes promises as well. `sift-core` version 0.1.0 is out. May the next one be 0.1.1, which everybody gets with `cargo update`, or must it be 0.2.0?

A tool can compare both versions:

```bash
cargo install --locked cargo-semver-checks
cargo semver-checks -p sift-core --baseline-rev v0.1.0
```

```text
     Checked [   0.019s] 208 checks: 208 pass, 71 skip
     Summary no semver update required
```

The whole second format came in, and nobody has to change a line.

## Break it: one harmless field

Now add what looks like the smallest possible change. The log has the referrer, so give `Entry` one more field, `pub referrer: &'a str`. All your own tests still pass. Ask again:

```text
--- failure constructible_struct_adds_field: struct exhaustively constructible through public API adds field ---

Failed in:
  field Entry.referrer in crates/sift-core/src/entry.rs:14

     Summary semver requires new major version: 1 major and 0 minor checks failed
```

All fields of `Entry` are public, so others can write `Entry { client, time, ... }`, and people do, for their tests. With a new field, that code doesn't compile any more. (Before 1.0, the *second* number counts as the major one, so this needs 0.2.0.)

It could have been avoided at the start:

```rust
#[non_exhaustive]
pub struct Entry<'a> {
```

This says "there may be more fields one day". Others can still read every field, but only this crate can build one. It's worth a thought for each public struct and enum, *before* the first release.

> [!INTERVIEW]
> *"What counts as a breaking change in Rust?"* More than removing something: a new field in a struct with only public fields, a new variant in an enum without `#[non_exhaustive]`, a new method without a default in a trait that others implement, and a type that stops being `Send` because of a private field. The last one is why a tool is better than reading the diff.

## Step 6: a build to hand out

At the end of the top `Cargo.toml`:

```toml
[profile.release]
lto = true
codegen-units = 1
strip = true
```

`lto` lets the compiler look across the borders of crates, `codegen-units = 1` lets it look at each crate as a whole, and `strip` removes the names of functions. The program shrinks from 1.3 MB to 910 KB, and 1 GB takes about 0.6 seconds, a little less than before. The price is a slower build, so it's only for releases.

For everything else about releases, such as programs for other systems, CI and crates.io, [R9: Ship it](/tracks/rust-tools/r09-ship-it) shows the way, and it fits `sift` without a change.

## Practice

**1.** Version 0.1.0 is already out without `#[non_exhaustive]`. Can you add it in 0.1.1?

:::answer
No. It forbids what was allowed before: building an `Entry` with a literal. So adding it is a breaking change itself. Do it together with the first field you need, in 0.2.0, and you'll never need another one for a new field.
:::

**2.** `grep` ends with exit code 1 if it found nothing, so that scripts can write `if grep ...`. Give `sift find` the same.

:::hint
`main` can return `Result<ExitCode>`. Where do you find out whether a line was printed?
:::

:::solution
Let `run` return an `ExitCode`, and count in the closure:

```rust
Command::Find(source) => {
    let mut found = 0_u64;
    let lines = scan(
        open(&source.file)?,
        source.conditions.as_slice(),
        |_, line| {
            found += 1;
            out.write_all(line)
        },
    )?;
    (lines, if found > 0 { ExitCode::SUCCESS } else { ExitCode::from(1) })
}
```

And think about step 4. Exit codes are output, too. A script that runs `sift find` with `set -e` stops now when nothing is found. That's a breaking change, and it belongs in the changelog in bold.
:::

**3.** Someone asks for a third format, with one `key=value` after the other. Which files do you touch?

:::answer
Only `format.rs`, for one more case in `read_entry`, and the tests. If you ever have to touch `report.rs` for a new format, something has leaked: a report has begun to know how a line is written.
:::

## The project so far

`sift-core` needs `cargo add serde -F derive` and `cargo add serde_json -F raw_value`, and `sift-cli` needs `cargo add serde -F derive` and `cargo add serde_json`.

:::solution crates/sift-core/src/format.rs
```rust
//! Works out how a line is written: as plain text, or as one JSON object (as Caddy does).

use crate::entry::split_target;
use crate::{Entry, Status};
use serde::Deserialize;
use serde_json::value::RawValue;
use std::borrow::Cow;

/// Hands the entry in this line to `found`, or `None` if there isn't one.
///
/// This is a callback because a JSON text can contain escapes such as `\u0026`. Then the real text
/// isn't in the line, so it's put together here, and the entry can only borrow it for a moment.
pub fn read_entry<T>(line: &[u8], found: impl FnOnce(Option<Entry<'_>>) -> T) -> T {
    if line.first() == Some(&b'{') {
        let parsed: Option<JsonLine<'_>> = serde_json::from_slice(line).ok();
        found(parsed.as_ref().and_then(JsonLine::entry))
    } else {
        found(
            str::from_utf8(line)
                .ok()
                .and_then(|line| Entry::parse(line).ok()),
        )
    }
}

/// The fields that `sift` needs. Everything else in the object is skipped.
#[derive(Deserialize)]
struct JsonLine<'a> {
    #[serde(borrow)]
    ts: &'a RawValue,
    #[serde(borrow)]
    request: Request<'a>,
    duration: f64,
    size: u64,
    status: u16,
}

#[derive(Deserialize)]
struct Request<'a> {
    #[serde(borrow)]
    remote_ip: Cow<'a, str>,
    #[serde(borrow)]
    method: Cow<'a, str>,
    #[serde(borrow)]
    uri: Cow<'a, str>,
    #[serde(borrow, default)]
    headers: Headers<'a>,
}

#[derive(Deserialize, Default)]
struct Headers<'a> {
    #[serde(borrow, default, rename = "User-Agent")]
    agent: Vec<Cow<'a, str>>,
}

impl JsonLine<'_> {
    fn entry(&self) -> Option<Entry<'_>> {
        let (path, query) = split_target(&self.request.uri);
        Some(Entry {
            client: &self.request.remote_ip,
            time: self.ts.get(),
            method: &self.request.method,
            path,
            query,
            status: Status::new(self.status)?,
            bytes: self.size,
            agent: self.request.headers.agent.first().map_or("-", |a| a),
            millis: (self.duration * 1000.0).round() as u32,
        })
    }
}
```
:::

:::solution crates/sift-core/src/scan.rs
```rust
//! Runs a log through a filter.

use crate::format::read_entry;
use crate::{Entry, Filter};
use std::io::{self, BufRead};
use std::ops::AddAssign;

#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct Lines {
    pub read: u64,
    pub bad: u64,
}

/// Calls `found` for each entry that the filter keeps, with the line as it was in the file.
/// There is only ever one line in memory.
pub fn scan<F: Filter + ?Sized>(
    input: impl BufRead,
    filter: &F,
    found: impl FnMut(&Entry<'_>, &[u8]) -> io::Result<()>,
) -> io::Result<Lines> {
    scan_part(input, u64::MAX, filter, found)
}

/// Like `scan`, but only for lines that start in the first `size` bytes.
pub(crate) fn scan_part<F: Filter + ?Sized>(
    mut input: impl BufRead,
    size: u64,
    filter: &F,
    mut found: impl FnMut(&Entry<'_>, &[u8]) -> io::Result<()>,
) -> io::Result<Lines> {
    let mut lines = Lines::default();
    let mut line = Vec::new();
    let mut start = 0;
    while start < size {
        let len = input.read_until(b'\n', &mut line)?;
        if len == 0 {
            break;
        }
        start += len as u64;
        lines.read += 1;
        read_entry(&line, |entry| {
            match entry {
                Some(entry) if filter.keep(&entry) => found(&entry, &line)?,
                Some(_) => {}
                None => lines.bad += 1,
            }
            Ok::<_, io::Error>(())
        })?;
        line.clear();
    }
    Ok(lines)
}

impl AddAssign for Lines {
    fn add_assign(&mut self, other: Self) {
        self.read += other.read;
        self.bad += other.bad;
    }
}
```
:::

:::solution crates/sift-core/src/entry.rs
`split_target` is a function now, because both formats need it:

```rust
/// Cuts `/search?q=lamp` into its two halves.
pub(crate) fn split_target(target: &str) -> (&str, Option<&str>) {
    match target.split_once('?') {
        Some((path, query)) => (path, Some(query)),
        None => (target, None),
    }
}
```

In `Entry::parse`, the `match` becomes `let (path, query) = split_target(target);`. And `lib.rs` gets the line `mod format;`.
:::

:::solution crates/sift-core/tests/formats.rs
```rust
#![allow(clippy::unwrap_used)]

use sift_core::{Condition, scan};

const CADDY: &str = r#"{"level":"info","ts":1798103702.125,"logger":"http.log.access","msg":"handled request","request":{"remote_ip":"192.0.2.10","proto":"HTTP/2.0","method":"GET","uri":"/api/search?q=lamp\u0026page=2","headers":{"User-Agent":["curl/8.5.0"],"Accept":["*/*"]}},"duration":0.0424,"size":5123,"status":200}"#;
const PLAIN: &str = r#"192.0.2.10 - - [24/Dec/2026:09:15:02 +0000] "GET /api/search?q=lamp&page=2 HTTP/2" 200 5123 "-" "curl/8.5.0" 42ms"#;

/// All fields but the time, or "bad".
fn read(text: &str) -> Vec<String> {
    let mut seen = Vec::new();
    let everything: &[Condition] = &[];
    let lines = scan(text.as_bytes(), everything, |e, _| {
        seen.push(format!(
            "{} {} {} {:?} {} {} {} {}",
            e.client,
            e.method,
            e.path,
            e.query,
            e.status.code(),
            e.bytes,
            e.agent,
            e.millis
        ));
        Ok(())
    })
    .unwrap();
    seen.extend(std::iter::repeat_n("bad".to_owned(), lines.bad as usize));
    seen
}

#[test]
fn both_formats_give_the_same_entry() {
    let entries = read(&format!("{CADDY}\n{PLAIN}\n"));
    assert_eq!(entries[0], entries[1]);
    assert!(entries[0].contains(r#"Some("q=lamp&page=2")"#));
}

#[test]
fn broken_json_is_a_bad_line() {
    for bad in [
        "{}",
        "{",
        &CADDY.replace("200", "9"),
        &CADDY.replace("5123", "-1"),
    ] {
        assert_eq!(read(bad), ["bad"], "{bad}");
    }
}
```
:::

:::solution crates/sift-cli/src/main.rs
```rust
mod json;
mod table;

use anyhow::{Context, Result};
use clap::{Args, Parser, Subcommand, ValueEnum};
use sift_core::{By, Condition, Lines, Report, Summary, TextField, scan, scan_file};
use std::fs::File;
use std::io::{self, BufRead, BufReader, BufWriter, ErrorKind, Write};
use std::num::NonZero;
use std::path::{Path, PathBuf};
use std::thread;

/// Find and count requests in a web server's log.
#[derive(Parser)]
#[command(version)]
struct Cli {
    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    /// Print the lines that fit
    Find(Source),
    /// Count them, one row for each client, method, path or agent
    Top {
        field: TextField,
        #[command(flatten)]
        source: Source,
        /// What the rows are sorted by
        #[arg(long, value_enum, default_value_t = Sort::Count)]
        sort: Sort,
        /// How many rows
        #[arg(long, default_value_t = 10)]
        rows: usize,
        /// Write JSON for another program to read
        #[arg(long)]
        json: bool,
    },
}

#[derive(Args)]
struct Source {
    /// The log, or - for standard input
    file: PathBuf,
    /// Only entries like this: status>=500, path^=/api, agent*=curl (can be repeated)
    #[arg(long = "where", value_name = "CONDITION")]
    conditions: Vec<Condition>,
}

#[derive(Clone, Copy, ValueEnum)]
enum Sort {
    Count,
    Errors,
    Bytes,
    P99,
}

impl Sort {
    fn score(self, summary: &Summary) -> u64 {
        match self {
            Sort::Count => summary.count,
            Sort::Errors => summary.errors,
            Sort::Bytes => summary.bytes,
            Sort::P99 => summary.timings.percentile(99.0).unwrap_or(0).into(),
        }
    }
}

fn main() -> Result<()> {
    let mut out = BufWriter::new(io::stdout().lock());
    let done = run(Cli::parse().command, &mut out).and_then(|()| Ok(out.flush()?));
    match done {
        // `sift find big.log | head` stops listening after ten lines. That's no failure.
        Err(e) if is_broken_pipe(&e) => Ok(()),
        done => done,
    }
}

fn is_broken_pipe(error: &anyhow::Error) -> bool {
    let io = error.downcast_ref::<io::Error>();
    io.is_some_and(|e| e.kind() == ErrorKind::BrokenPipe)
}

fn run(command: Command, out: &mut impl Write) -> Result<()> {
    let lines = match command {
        Command::Find(source) => scan(
            open(&source.file)?,
            source.conditions.as_slice(),
            |_, line| out.write_all(line),
        )?,
        Command::Top {
            field,
            source,
            sort,
            rows,
            json,
        } => {
            let (lines, (total, groups)) =
                fill(&source, || (Summary::default(), By::<Summary>::new(field)))?;
            let mut rows = groups.top(rows, |summary| sort.score(summary));
            rows.push(("total", &total));
            if json {
                json::write(out, &rows)?;
            } else {
                table::write(out, &rows)?;
            }
            lines
        }
    };
    if lines.bad > 0 {
        eprintln!("{} lines could not be read", lines.bad);
    }
    Ok(())
}

/// Fills a report on all cores. Standard input can't be cut into parts, so it gets one.
fn fill<R: Report + Send>(source: &Source, new: impl Fn() -> R + Sync) -> Result<(Lines, R)> {
    let filter = source.conditions.as_slice();
    if source.file == Path::new("-") {
        let mut report = new();
        let lines = scan(io::stdin().lock(), filter, |entry, _| {
            report.add(entry);
            Ok(())
        })?;
        return Ok((lines, report));
    }
    let threads = thread::available_parallelism().map_or(1, NonZero::get);
    scan_file(&source.file, threads, filter, new)
        .with_context(|| format!("can't read {}", source.file.display()))
}

fn open(path: &Path) -> Result<Box<dyn BufRead>> {
    if path == Path::new("-") {
        return Ok(Box::new(io::stdin().lock()));
    }
    let file = File::open(path).with_context(|| format!("can't open {}", path.display()))?;
    Ok(Box::new(BufReader::with_capacity(1 << 18, file)))
}
```
:::

## Self-check

> [!CHECK]
> - Why did a second format change neither the filters nor the reports?
> - When does a `Cow` borrow, and when does it own its text?
> - Why does the JSON output have a struct of its own?
> - Why is one more public field a breaking change?

## Checkpoint

That's level 1. You have a program of about 900 lines in two crates, with a core that knows nothing about terminals, property tests for the parts that are easy to get wrong, and a speed that you measured and can explain. More important, you added something big to it that nobody had planned, and most of the files didn't notice.

Level 2 builds a program that doesn't end: a server that thousands of clients talk to at the same time.
