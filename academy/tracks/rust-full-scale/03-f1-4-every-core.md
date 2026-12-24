---
title: "F1.4: Every core at work"
group: "Level 1: Solid (sift)"
summary: "Let a profiler find the slow part, make the parser almost twice as fast by changing one function, then cut a file into parts that threads can read without losing a line."
tags: [rust, performance, threads]
---
## What you'll build

The same program with the same answers, about five times as fast on four cores:

| 1 GB, 10 million lines | Time | Memory |
|---|---|---|
| F1.3 | 3.1 s | 13 MB |
| with a faster parser | 2.3 s | 13 MB |
| and on four cores | 0.65 s | 13 MB |

The times are from a server with four cores at 2.3 GHz. Yours will differ, but the steps between them should be similar.

## What you'll learn

- Reading a profile, and why a guess would have picked the wrong thing
- What a general search costs when you use it a million times
- Cutting a file into parts so that each line is read exactly once
- `thread::scope`, one report for each thread, and merging at the end
- Why a shared `Mutex` can make four threads slower than one

## Step 1: ask, don't guess

In F1.1 the copies looked like the expensive part, and they weren't. Now you find out what is. A **profiler** stops the program many times a second and writes down where it is. [samply](https://github.com/mstange/samply) does that on macOS and Linux and shows the result in the browser:

```bash
cargo install --locked samply
CARGO_PROFILE_RELEASE_DEBUG=true cargo build --release
samply record target/release/sift top path big.log
```

`CARGO_PROFILE_RELEASE_DEBUG=true` keeps the names of the functions in the file. The code is just as fast with it.

On Linux you can also use Valgrind's Callgrind. It doesn't measure time but counts every instruction, so the result is the same each time. That's what these numbers come from:

```text
18.57%  <core::str::pattern::StrSearcher>::new
17.60%  <sift_core::entry::Cursor>::until (the search itself)
11.23%  core::slice::memchr::memchr_aligned
 7.48%  <sift_core::entry::Cursor>::until
 4.08%  <core::str::pattern::StrSearcher>::new
 ...
```

The first line is a surprise. `StrSearcher::new` *prepares* a search, before it has looked at a single byte of our line. With its smaller entries further down, that's 28% of the whole program.

## Step 2: the search that thinks too much

`split_once(stop)` with a text as `stop` uses a clever method. It first studies the text that you're looking for, and thanks to that it never gets slow, not even for a nasty text in a long document. The study costs a little.

We search for things like `" "` or `"] \""`, about ten times in each line, and each hit is only a few bytes away. So we pay for the preparation ten million times and never get anything back.

What we need is much simpler. Jump to the next byte that could be the start, and look whether the rest fits:

```rust
/// Everything up to `stop`. The cursor moves behind it.
fn until(&mut self, field: &'static str, stop: &str) -> Result<&'a str, ParseError> {
    let first = stop.as_bytes()[0];
    let mut from = 0;
    while let Some(at) = memchr::memchr(first, &self.rest.as_bytes()[from..]) {
        let (found, rest) = self.rest.split_at(from + at);
        if let Some(rest) = rest.strip_prefix(stop) {
            if found.is_empty() {
                break;
            }
            self.rest = rest;
            return Ok(found);
        }
        from += at + 1;
    }
    Err(self.error(field))
}
```

`memchr` finds one byte, and it's very good at that: it looks at 16 or 32 bytes with one instruction. The crate was written by the author of ripgrep.

`split_at` panics if the place is in the middle of a character. That can't happen here, because `first` is always a plain ASCII byte, and in UTF-8 those never appear inside of other characters.

```text
F1.3   borrowed     264 ns a line
now    borrowed     160 ns a line
```

One function, no new idea in the rest of the program, and the tests from F1.1 say that it still does the same.

> [!NOTE]
> Is `split_once` bad, then? No. It's the right choice nearly everywhere, and it was right in F1.1 too: short, clear and correct. You need to know *that* it matters before you write twelve lines instead of three.

## Step 3: cut the file, not the lines

Now for the other cores. One thread could read lines and hand them to the others, but then each line has to be copied and passed on, and that costs more than parsing it.

It's better if each thread reads its own part. The trouble is that a part doesn't end where a line ends:

```text
      part 1  │ part 2
...ms\n192.0.│2.7 - - [24/Dec...
```

One rule solves it: **a line belongs to the part in which it starts.** So each thread does two things:

1. Go to the start of the part and skip the rest of a line that began earlier.
2. Read lines as long as they *start* inside the part. The last one may end outside.

What thread 2 skips is exactly what thread 1 reads beyond its end. Nobody has to talk to anybody.

```rust
/// Moves to the first line that starts at `start` or later. Returns how far behind `start` that is.
fn go_to_line(input: &mut (impl BufRead + Seek), start: u64) -> io::Result<u64> {
    if start == 0 {
        return Ok(0);
    }
    // One byte earlier: if that's the end of a line, a line starts exactly at `start`.
    input.seek(SeekFrom::Start(start - 1))?;
    Ok((input.skip_until(b'\n')? as u64).saturating_sub(1))
}
```

The "one byte earlier" is the detail that's easy to get wrong. If a line starts *exactly* at the cut, then skipping to the next newline would lose it. Starting one byte earlier finds the newline just before it and skips nothing.

The other half is a small change in `scan`. It gets a sibling with a limit:

```rust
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
        match parse(&line) {
            Some(entry) if filter.keep(&entry) => found(&entry, &line)?,
            Some(_) => {}
            None => lines.bad += 1,
        }
        line.clear();
    }
    Ok(lines)
}
```

## Step 4: the threads

```rust
fn scan_parts<F, R>(
    path: &Path,
    part: u64,
    threads: usize,
    filter: &F,
    new: impl Fn() -> R + Sync,
) -> io::Result<(Lines, R)>
where
    F: Filter + Sync + ?Sized,
    R: Report + Send,
{
    let size = File::open(path)?.metadata()?.len();
    let next = AtomicU64::new(0);
    let work = || -> io::Result<(Lines, R)> {
        let mut input = BufReader::with_capacity(1 << 18, File::open(path)?);
        let mut report = new();
        let mut lines = Lines::default();
        loop {
            let start = next.fetch_add(part, Ordering::Relaxed);
            if start >= size {
                return Ok((lines, report));
            }
            let skipped = go_to_line(&mut input, start)?;
            let left = part.min(size - start).saturating_sub(skipped);
            lines += scan_part(&mut input, left, filter, |entry, _| {
                report.add(entry);
                Ok(())
            })?;
        }
    };

    thread::scope(|scope| {
        let others: Vec<_> = (1..threads).map(|_| scope.spawn(work)).collect();
        let (mut lines, mut report) = work()?;
        for other in others {
            let done = other.join().unwrap_or_else(|e| panic::resume_unwind(e));
            let (more, part) = done?;
            lines += more;
            report.merge(part);
        }
        Ok((lines, report))
    })
}
```

- **Who does what?** `next` is a counter that says where the next part starts. Whoever is free takes one and moves the counter on. A thread that gets a hard part just takes fewer. Four fixed quarters would all have to wait for the slowest.
- **Why `thread::scope`?** Normal threads could outlive the function, so they may not borrow anything from it. Threads in a scope are certainly finished at its end. So `path`, `filter` and `next` can be used without an `Arc`.
- **Each thread has a report of its own.** While they work, they share nothing but the counter. At the end the reports are merged, and that was the reason for `merge`.
- **This thread works too.** For four threads, only three are started.
- **Panics and errors both come back.** `join` returns an `Err` when a thread has panicked, and `resume_unwind` lets the panic go on here. If you ignored it, a quarter of the numbers could be missing without a word.

What do `F: Sync` and `R: Send` say? All threads look at the same filter, so sharing it has to be safe (`Sync`). Each report is moved back at the end (`Send`). The compiler asked for exactly these two.

> [!NOTE]
> The parts have 4 MB each. That's large enough for the counter not to matter, and small enough for the work to be spread evenly. Memory stays at 13 MB, because each thread still has only one line and a read buffer.

## Break it: the obvious way

Here's how most people would start. Four quarters, and one report for all behind a `Mutex`:

```rust
let input = file.take(size / 4); // from n * size / 4
scan(BufReader::new(input), filter, |entry, _| {
    shared.lock().unwrap().add(entry);
    Ok(())
})
```

It compiles, and there's no data race. Rust sees to that. But look at the results:

```text
one thread:                  2.3 s   10000000 lines, 1007 bad
four threads, one Mutex:     4.2 s   10000003 lines, 1013 bad
four threads, scan_file:     0.65 s  10000000 lines, 1007 bad
```

**It's slower than one thread.** Parsing takes 160 ns and adding less than half of that, but at every line all four want the same lock. A thread that doesn't get it goes to sleep and has to be woken up, and that takes far longer than the short moment it was waiting for.

**And it's wrong.** Each of the three cuts turned one good line into two bad halves. That's six more bad lines in ten million. Nobody notices that by looking at a table. A compiler that prevents data races can't know what a line is.

So the test asks for the exact number, with parts as short as one byte:

```rust
fn every_line_is_counted_once(
    lines in prop::collection::vec((0..4u8, 0..99u32), 0..20),
    part in 1..700u64,
    threads in 1..4usize,
    ends_with_newline: bool,
) {
    let mut text: String = lines
        .iter()
        .map(|(path, millis)| format!("::1 - - [now] \"GET /{path} HTTP/2\" 200 1 \"-\" \"x\" {millis}ms\n"))
        .collect();
    if !ends_with_newline {
        text.pop();
    }
    let mut file = tempfile::NamedTempFile::new()?;
    file.write_all(text.as_bytes())?;
    let everything: &[Condition] = &[];
    let run = |part, threads| {
        scan_parts(file.path(), part, threads, everything, || {
            (Summary::default(), By::<Summary>::new(TextField::Path))
        })
    };
    let (seen, report) = run(part, threads)?;
    prop_assert_eq!(seen, Lines { read: lines.len() as u64, bad: 0 });
    prop_assert_eq!(report, run(u64::MAX, 1)?.1);
}
```

Parts of 1 to 700 bytes hit every case there is: a cut on a newline, a cut just behind one, a line longer than three parts, and a file without a newline at the end. With the real 4 MB, a test would never see any of them. That's why the size is an argument of the inner function.

> [!TIP]
> When a program has a big constant such as "4 MB for each part", make it an argument for the tests. The interesting mistakes all live at the edges, and small numbers have more edges.

> [!INTERVIEW]
> *"You made it parallel, and it got slower. Why?"* Look for what the threads share: a lock, an allocator, a counter that all of them write, a disk that's busy already. Then say how you'd find out: compare the CPU time with the time on the clock. Here, four threads used no more CPU time in total than one, so nothing was wasted.

## Practice

**1.** `next.fetch_add(part, Ordering::Relaxed)` uses the weakest ordering. Why is it enough here?

:::answer
Each thread must get a different start, and `fetch_add` guarantees that with every ordering, because it's one step that can't be interrupted. A stronger ordering would only matter if the counter told the others that some *other* data is ready now. Here it doesn't: everything the threads read existed before they started, and the results go through `join`, which does its own ordering.
:::

**2.** `HashMap` uses a hash function that an attacker can't trick, and that costs a little. Try `foldhash` in `By` and measure. Would you keep it?

:::solution
```bash
cargo add foldhash -p sift-core
```

```rust
groups: HashMap<String, R, foldhash::fast::RandomState>,
```

and `HashMap::default()` in place of `HashMap::new()`. On one core, 1 GB went from 2.0 to 1.85 seconds, about 8%.

Whether to keep it is a judgement. The names in a log come from strangers. Somebody who can guess the hashes could send paths that all land in the same place and make your report crawl. foldhash uses a random start, which makes that harder, but it doesn't promise to resist it. For 8%, the standard one is a fair choice.
:::

**3.** Somebody runs `sift` on a log that the server is still writing. What can happen at the end of the file?

:::answer
`size` is read once at the start, so lines that arrive later aren't counted, and all threads agree on where the end is. The last line may have been cut off at that moment. If the server has written the rest by the time it's read, the line is complete, because reading goes on to the newline. If not, it's one bad line. Neither is wrong, but the number of bad lines may differ by one between two runs.
:::

## The project so far

`sift-core` has new dependencies: `cargo add memchr -p sift-core` and `cargo add tempfile --dev -p sift-core`.

:::solution crates/sift-core/src/lib.rs
```rust
//! Reads web server logs without copying them, and answers questions about them.

mod entry;
mod filter;
mod parallel;
mod report;
mod scan;
mod timings;

pub use entry::{Entry, ParseError, Status};
pub use filter::{
    And, Condition, ConditionError, Filter, NumberField, NumberTest, TextField, TextTest,
};
pub use parallel::scan_file;
pub use report::{By, Report, Summary};
pub use scan::{Lines, scan};
pub use timings::Timings;

/// Every line of `text`, parsed. A bad line is an `Err` and doesn't stop the rest.
pub fn entries(text: &str) -> impl Iterator<Item = Result<Entry<'_>, ParseError>> {
    text.lines().map(Entry::parse)
}
```
:::

:::solution crates/sift-core/src/parallel.rs
```rust
//! Reads one file with many threads.

use crate::scan::scan_part;
use crate::{Filter, Lines, Report};
use std::fs::File;
use std::io::{self, BufRead, BufReader, Seek, SeekFrom};
use std::panic;
use std::path::Path;
use std::sync::atomic::{AtomicU64, Ordering};
use std::thread;

const PART: u64 = 4 << 20;

/// Fills one report for each thread and merges them. The result is the same for any number of threads.
pub fn scan_file<F, R>(
    path: &Path,
    threads: usize,
    filter: &F,
    new: impl Fn() -> R + Sync,
) -> io::Result<(Lines, R)>
where
    F: Filter + Sync + ?Sized,
    R: Report + Send,
{
    scan_parts(path, PART, threads, filter, new)
}

fn scan_parts<F, R>(
    path: &Path,
    part: u64,
    threads: usize,
    filter: &F,
    new: impl Fn() -> R + Sync,
) -> io::Result<(Lines, R)>
where
    F: Filter + Sync + ?Sized,
    R: Report + Send,
{
    let size = File::open(path)?.metadata()?.len();
    let next = AtomicU64::new(0);
    let work = || -> io::Result<(Lines, R)> {
        let mut input = BufReader::with_capacity(1 << 18, File::open(path)?);
        let mut report = new();
        let mut lines = Lines::default();
        loop {
            let start = next.fetch_add(part, Ordering::Relaxed);
            if start >= size {
                return Ok((lines, report));
            }
            let skipped = go_to_line(&mut input, start)?;
            let left = part.min(size - start).saturating_sub(skipped);
            lines += scan_part(&mut input, left, filter, |entry, _| {
                report.add(entry);
                Ok(())
            })?;
        }
    };

    thread::scope(|scope| {
        let others: Vec<_> = (1..threads).map(|_| scope.spawn(work)).collect();
        let (mut lines, mut report) = work()?;
        for other in others {
            let done = other.join().unwrap_or_else(|e| panic::resume_unwind(e));
            let (more, part) = done?;
            lines += more;
            report.merge(part);
        }
        Ok((lines, report))
    })
}

/// Moves to the first line that starts at `start` or later. Returns how far behind `start` that is.
fn go_to_line(input: &mut (impl BufRead + Seek), start: u64) -> io::Result<u64> {
    if start == 0 {
        return Ok(0);
    }
    // One byte earlier: if that's the end of a line, a line starts exactly at `start`.
    input.seek(SeekFrom::Start(start - 1))?;
    Ok((input.skip_until(b'\n')? as u64).saturating_sub(1))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{By, Condition, Summary, TextField};
    use proptest::prelude::*;
    use std::io::Write;

    proptest! {
        #[test]
        fn every_line_is_counted_once(
            lines in prop::collection::vec((0..4u8, 0..99u32), 0..20),
            part in 1..700u64,
            threads in 1..4usize,
            ends_with_newline: bool,
        ) {
            let mut text: String = lines
                .iter()
                .map(|(path, millis)| format!("::1 - - [now] \"GET /{path} HTTP/2\" 200 1 \"-\" \"x\" {millis}ms\n"))
                .collect();
            if !ends_with_newline {
                text.pop();
            }
            let mut file = tempfile::NamedTempFile::new()?;
            file.write_all(text.as_bytes())?;
            let everything: &[Condition] = &[];
            let run = |part, threads| {
                scan_parts(file.path(), part, threads, everything, || {
                    (Summary::default(), By::<Summary>::new(TextField::Path))
                })
            };
            let (seen, report) = run(part, threads)?;
            prop_assert_eq!(seen, Lines { read: lines.len() as u64, bad: 0 });
            prop_assert_eq!(report, run(u64::MAX, 1)?.1);
        }
    }
}
```
:::

:::solution crates/sift-core/src/scan.rs
```rust
//! Runs a log through a filter.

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
        match parse(&line) {
            Some(entry) if filter.keep(&entry) => found(&entry, &line)?,
            Some(_) => {}
            None => lines.bad += 1,
        }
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

fn parse(line: &[u8]) -> Option<Entry<'_>> {
    Entry::parse(str::from_utf8(line).ok()?).ok()
}
```
:::

:::solution crates/sift-cli/src/main.rs
```rust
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
        } => {
            let (lines, (total, groups)) =
                fill(&source, || (Summary::default(), By::<Summary>::new(field)))?;
            let mut rows = groups.top(rows, |summary| sort.score(summary));
            rows.push(("total", &total));
            table::write(out, &rows)?;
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

:::solution New test in crates/sift-cli/tests/cli.rs
```rust
fn a_file_and_standard_input_give_the_same_table() {
    let file = std::env::temp_dir().join(format!("sift-{}.log", std::process::id()));
    std::fs::write(&file, LOG).unwrap();
    let from_file = sift(&["top", "path", file.to_str().unwrap()]);
    std::fs::remove_file(&file).unwrap();
    assert_eq!(from_file, sift(&["top", "path", "-"]));
}
```

Put `#[test]` above it.
:::

## Self-check

> [!CHECK]
> - What did the profile show that nobody had expected?
> - Which thread reads a line that lies across two parts, and how do both sides know?
> - Why does each thread have its own report?
> - Two things were wrong with the version with the `Mutex`. Which one does a stopwatch show, and which one only a test?

## Checkpoint

`sift` reads 1 GB in 0.65 seconds and counts every line once. Next, [F1.5](/tracks/rust-full-scale/f1-5-change-it-safely) asks for something the design never planned: a second log format. That's the real test of all the structure you built.
