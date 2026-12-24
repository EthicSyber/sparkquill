---
title: "F1.3: Reports and percentiles"
group: "Level 1: Solid (sift)"
summary: "Count requests by path, client or agent, find the slowest one percent without storing every time, and design a report trait whose pieces can be stacked and merged."
tags: [rust, performance]
---
## What you'll build

`sift` learns to answer instead of only finding:

```text
$ sift top path big.log
    count  errors        MB     p50     p99
   375149     784    3822.4    49ms   132ms  /api/orders
   125611     245    1285.7     8ms    11ms  /
   125237     252    1277.6     2ms     2ms  /assets/site.css
   124776     276    1271.6     2ms     3ms  /assets/app.js
   124628    1133    1269.7   120ms  2688ms  /api/search
   124508     252    1270.4   148ms   224ms  /login
   999909    2942   10197.4    40ms   216ms  total
91 lines could not be read
```

Look at `/api/search`. Half of its requests take 120 ms, which is fine. But one in a hundred takes more than 2.6 seconds, and it has four times as many errors as the pages next to it. The average would have hidden that.

## What you'll learn

- A `Report` trait, and small reports that stack into big ones
- What `Self: Sized` on a single method is for
- Looking into a `HashMap` with borrowed text, so only new names are copied
- Percentiles in 7 KB of memory, however many values there are
- Property tests that compare with a slow, simple and surely right version

## The plan

Each question is a small struct that sees all entries and has an answer at the end:

- `Summary` counts, adds up and collects times.
- `By<R>` has one `R` for each path (or client, or agent).
- A pair `(A, B)` is two reports in one run.

`(Summary, By<Summary>)` is the whole table above: a total, and one row for each path. None of the three knows about the others.

There's one more demand. In the next lesson, four threads will each read a part of the file. So every report must be able to **merge** with another one of its kind. It's much easier to demand that now than to add it later.

## Step 1: the trait

```rust
/// Something that watches entries go by and has a result at the end.
pub trait Report {
    fn add(&mut self, entry: &Entry<'_>);

    /// Takes in what another report of the same kind has seen.
    fn merge(&mut self, other: Self)
    where
        Self: Sized;
}

/// Two reports at once are a report.
impl<A: Report, B: Report> Report for (A, B) {
    fn add(&mut self, entry: &Entry<'_>) {
        self.0.add(entry);
        self.1.add(entry);
    }

    fn merge(&mut self, other: Self) {
        self.0.merge(other.0);
        self.1.merge(other.1);
    }
}
```

`merge` takes `other: Self`, "another one of exactly my type". Without the `where` line, this would forbid `dyn Report`:

```text
error[E0038]: the trait `Report` is not dyn compatible
  |
3 |     fn merge(&mut self, other: Self);
  |                                ^^^^ ...because method `merge` references the `Self` type in this parameter
```

Behind `dyn Report`, nobody knows the real type any more. Merging a count of paths into a sum of bytes would be nonsense. `where Self: Sized` takes just this one method out of the table: a `&mut dyn Report` can still `add`, but not `merge`.

The implementation for pairs is tiny, and it does a lot of work. Three reports in one run are `(A, (B, C))`, and it costs nothing while the program runs.

## Step 2: summary and groups

```rust
/// How many, how much, how slow.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct Summary {
    pub count: u64,
    pub errors: u64,
    pub bytes: u64,
    pub timings: Timings,
}
```

```rust
impl<R: Report + Default> Report for By<R> {
    fn add(&mut self, entry: &Entry<'_>) {
        let key = self.field.of(entry);
        if let Some(group) = self.groups.get_mut(key) {
            group.add(entry);
        } else {
            self.groups.entry(key.to_owned()).or_default().add(entry);
        }
    }

    fn merge(&mut self, other: Self) {
        for (key, report) in other.groups {
            self.groups.entry(key).or_default().merge(report);
        }
    }
}
```

Why isn't `add` one line, `self.groups.entry(key.to_owned()).or_default().add(entry)`? Because `entry` wants an owned key every time, even if the group is there already. For a million lines and six paths that's a million copies, and 999,994 of them are thrown away at once.

`get_mut` works with a `&str` although the keys are `String`, because `String` can be borrowed as `str`. So the usual case copies nothing, and only a new name is copied. It's looked up twice then, but that happens six times and not a million times.

> [!NOTE]
> The groups own their names, and `Entry` borrows its text. That's the rule from F1.1: the name has to outlive the line, so it needs its own memory.

## Step 3: percentiles without keeping the values

"p99 is 224 ms" means that 99 of 100 requests took 224 ms or less. The exact way: keep all the times, sort them, and look at the place 99% along. For a billion requests, that's 4 GB for one number.

But nobody needs to know whether it's 224 or 225 ms. So make boxes and only count how many values fall into each. The question is how wide the boxes should be. One millisecond each is much too fine for values of an hour, and 100 ms each is useless for values under 10.

The answer is boxes that grow with the values. Each doubling (32 to 64, 64 to 128, and so on) is cut into 32 equal steps:

```text
0..32      width 1    exact
32..64     width 1    exact
64..128    width 2
128..256   width 4
1024..2048 width 32   → never wrong by more than 1/32, about 3%
```

```rust
const FINE: u32 = 5; // each doubling is cut into 2^5 = 32 steps, so a result is at most 1/32 too low
const STEPS: usize = 1 << FINE;
const BUCKETS: usize = (32 - FINE as usize + 1) * STEPS;
```

```rust
fn bucket(value: u32) -> usize {
    if value < STEPS as u32 {
        return value as usize;
    }
    let shift = value.ilog2() - FINE;
    let step = (value >> shift) as usize - STEPS;
    (shift as usize + 1) * STEPS + step
}

/// The smallest value that lands in this bucket.
fn floor(bucket: usize) -> u32 {
    if bucket < STEPS {
        return bucket as u32;
    }
    let shift = bucket / STEPS - 1;
    ((STEPS + bucket % STEPS) as u32) << shift
}
```

`ilog2` finds the doubling, and shifting right leaves the top six bits, of which the first is always 1. The other five are the step. There's no floating point, no loop and no table to look into: it's a handful of instructions.

All of `u32` fits into 896 counters, which are 7 KB. And two of these tables merge by adding box to box:

```rust
impl Timings {
    pub fn add(&mut self, value: u32) {
        self.counts[bucket(value)] += 1;
        self.total += 1;
    }

    pub fn merge(&mut self, other: &Self) {
        for (mine, theirs) in self.counts.iter_mut().zip(other.counts.iter()) {
            *mine += theirs;
        }
        self.total += other.total;
    }

    /// The value that `percent` of all values don't go over. `None` without any values.
    pub fn percentile(&self, percent: f64) -> Option<u32> {
        let rank = (self.total as f64 * percent / 100.0).ceil().max(1.0) as u64;
        let mut seen = 0;
        let hit = self.counts.iter().position(|count| {
            seen += count;
            seen >= rank
        })?;
        Some(floor(hit))
    }
}
```

This idea is well known as an **HDR histogram** (high dynamic range), and most monitoring systems use some form of it.

> [!PITFALL]
> You can't merge percentiles themselves. Take one server with 1,000 requests and a p99 of 10 ms, and one with 10 requests and a p99 of 900 ms. The p99 of both together is *not* 455 ms. Merge the counts, and work out the percentile at the end. Dashboards that show "the average p99 of all servers" show a number that means nothing.

## Step 4: the command line grows

One flat list of options would get confusing now, so there are two commands, `find` and `top`. Both need a file and conditions. `#[command(flatten)]` puts a shared struct into each:

```rust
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
```

`field: TextField` works without another line, because `TextField` already implements `FromStr`. You wrote that for conditions, and it pays off a second time.

How the rows are sorted is a function from a summary to a number:

```rust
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
```

`By::top` in the core takes that function and doesn't know about columns. Rows with the same score are sorted by name, so the same log always gives the same table. Without that, the order would come from the `HashMap`, and that's different in each run.

> [!TIP]
> The path comes from whoever sends a request, and it's printed in *your* terminal. `escape_debug` in `table.rs` makes control characters visible. Otherwise a path with an escape sequence in it could clear your screen or change its title.

## Break it: is the percentile right?

Code full of shifts looks clever and is easily wrong by one. A test with three examples would pass with most of those mistakes. So write the slow way as well, sort everything, and compare them for random values:

```rust
fn a_percentile_is_close(
    mut values in prop::collection::vec(any::<u32>(), 1..200),
    percent in 0.0..=100.0f64,
) {
    let mut timings = Timings::default();
    values.iter().for_each(|v| timings.add(*v));
    values.sort_unstable();
    let rank = (values.len() as f64 * percent / 100.0).ceil().max(1.0) as usize;
    let exact = values[rank - 1];
    let found = timings.percentile(percent).unwrap();
    prop_assert!(found <= exact && exact - found <= exact / 32, "{found} for {exact}");
}
```

`any::<u32>()` includes 0 and 4,294,967,295. Try it: change `FINE` steps to `(shift as usize) * STEPS + step`, so that two doublings share their boxes, and run the test.

```text
Test failed: 0 for 32 at crates/sift-core/tests/reports.rs:55.
minimal failing input: mut values = [
    32,
], percent = 0.0
```

proptest first found some long list and then cut it down to the shortest that still fails. One value is enough.

The second property is the one the next lesson depends on. Cut the log anywhere, make a report of each half, and merge them. It has to equal the report of the whole:

```rust
fn two_halves_make_a_whole(
    requests in prop::collection::vec((0..5u8, 0..3000u32), 0..60),
    cut in any::<prop::sample::Index>(),
) {
    let lines: Vec<String> =
        requests.iter().map(|(path, ms)| line(&format!("/{path}"), 200, *ms)).collect();
    let (left, right) = lines.split_at(cut.index(lines.len() + 1));
    let mut merged = report(left);
    merged.merge(report(right));
    prop_assert_eq!(merged, report(&lines));
}
```

> [!INTERVIEW]
> *"How would you compute the p99 over many machines?"* Each machine keeps a histogram with the same boxes and sends the counts. Adding them up gives the histogram of all requests, and the percentile comes from that. Say how big the error is, and that averaging the percentiles is wrong.

## Practice

**1.** `Summary` stores `errors` and not "errors in percent". Why would the percentage be a bad field?

:::answer
It can't be merged. From 2% and 4% you can't work out the percentage of both together without knowing how many requests each had. Store what can be added, and work out the rest when you show it.
:::

**2.** Write a report `Clients` that counts how many *different* clients there were.

:::hint
It has the same trap as `By::add`.
:::

:::solution
```rust
/// How many different clients there were.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct Clients(HashSet<String>);

impl Clients {
    pub fn count(&self) -> usize {
        self.0.len()
    }
}

impl Report for Clients {
    fn add(&mut self, entry: &Entry<'_>) {
        if !self.0.contains(entry.client) {
            self.0.insert(entry.client.to_owned());
        }
    }

    fn merge(&mut self, other: Self) {
        self.0.extend(other.0);
    }
}
```

`HashSet::insert` would need a new `String` for each line, even if the client is known. Since the merged count isn't the sum of both counts, the set itself has to be kept.
:::

**3.** Implement `Report` for `Option<R>`, so that a part of a report can be switched off by an argument.

:::solution
```rust
/// `None` watches nothing.
impl<R: Report> Report for Option<R> {
    fn add(&mut self, entry: &Entry<'_>) {
        if let Some(report) = self {
            report.add(entry);
        }
    }

    fn merge(&mut self, other: Self) {
        match (self, other) {
            (Some(mine), Some(theirs)) => mine.merge(theirs),
            (mine @ None, theirs) => *mine = theirs,
            (_, None) => {}
        }
    }
}
```
:::

## The project so far

`entry.rs`, `filter.rs` and `scan.rs` stay as they were.

:::solution crates/sift-core/src/lib.rs
```rust
//! Reads web server logs without copying them, and answers questions about them.

mod entry;
mod filter;
mod report;
mod scan;
mod timings;

pub use entry::{Entry, ParseError, Status};
pub use filter::{
    And, Condition, ConditionError, Filter, NumberField, NumberTest, TextField, TextTest,
};
pub use report::{By, Report, Summary};
pub use scan::{Lines, scan};
pub use timings::Timings;

/// Every line of `text`, parsed. A bad line is an `Err` and doesn't stop the rest.
pub fn entries(text: &str) -> impl Iterator<Item = Result<Entry<'_>, ParseError>> {
    text.lines().map(Entry::parse)
}
```
:::

:::solution crates/sift-core/src/report.rs
```rust
//! Turns many entries into a few numbers.

use crate::{Entry, TextField, Timings};
use std::collections::HashMap;

/// Something that watches entries go by and has a result at the end.
pub trait Report {
    fn add(&mut self, entry: &Entry<'_>);

    /// Takes in what another report of the same kind has seen.
    fn merge(&mut self, other: Self)
    where
        Self: Sized;
}

/// Two reports at once are a report.
impl<A: Report, B: Report> Report for (A, B) {
    fn add(&mut self, entry: &Entry<'_>) {
        self.0.add(entry);
        self.1.add(entry);
    }

    fn merge(&mut self, other: Self) {
        self.0.merge(other.0);
        self.1.merge(other.1);
    }
}

/// How many, how much, how slow.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct Summary {
    pub count: u64,
    pub errors: u64,
    pub bytes: u64,
    pub timings: Timings,
}

impl Report for Summary {
    fn add(&mut self, entry: &Entry<'_>) {
        self.count += 1;
        self.errors += u64::from(entry.status.is_server_error());
        self.bytes += entry.bytes;
        self.timings.add(entry.millis);
    }

    fn merge(&mut self, other: Self) {
        self.count += other.count;
        self.errors += other.errors;
        self.bytes += other.bytes;
        self.timings.merge(&other.timings);
    }
}

/// One report for each value of a field.
#[derive(Debug, Clone, PartialEq)]
pub struct By<R> {
    field: TextField,
    groups: HashMap<String, R>,
}

impl<R> By<R> {
    pub fn new(field: TextField) -> Self {
        By {
            field,
            groups: HashMap::new(),
        }
    }

    /// The groups with the highest score, and in alphabetical order where it's equal.
    pub fn top(&self, count: usize, score: impl Fn(&R) -> u64) -> Vec<(&str, &R)> {
        let mut all: Vec<_> = self.groups.iter().map(|(k, r)| (k.as_str(), r)).collect();
        all.sort_unstable_by(|a, b| score(b.1).cmp(&score(a.1)).then(a.0.cmp(b.0)));
        all.truncate(count);
        all
    }
}

impl<R: Report + Default> Report for By<R> {
    fn add(&mut self, entry: &Entry<'_>) {
        let key = self.field.of(entry);
        if let Some(group) = self.groups.get_mut(key) {
            group.add(entry);
        } else {
            self.groups.entry(key.to_owned()).or_default().add(entry);
        }
    }

    fn merge(&mut self, other: Self) {
        for (key, report) in other.groups {
            self.groups.entry(key).or_default().merge(report);
        }
    }
}
```
:::

:::solution crates/sift-core/src/timings.rs
```rust
//! Percentiles of millions of numbers, in a small table.

const FINE: u32 = 5; // each doubling is cut into 2^5 = 32 steps, so a result is at most 1/32 too low
const STEPS: usize = 1 << FINE;
const BUCKETS: usize = (32 - FINE as usize + 1) * STEPS;

#[derive(Debug, Clone, PartialEq)]
pub struct Timings {
    counts: Box<[u64; BUCKETS]>,
    total: u64,
}

impl Default for Timings {
    fn default() -> Self {
        Timings {
            counts: Box::new([0; BUCKETS]),
            total: 0,
        }
    }
}

fn bucket(value: u32) -> usize {
    if value < STEPS as u32 {
        return value as usize;
    }
    let shift = value.ilog2() - FINE;
    let step = (value >> shift) as usize - STEPS;
    (shift as usize + 1) * STEPS + step
}

/// The smallest value that lands in this bucket.
fn floor(bucket: usize) -> u32 {
    if bucket < STEPS {
        return bucket as u32;
    }
    let shift = bucket / STEPS - 1;
    ((STEPS + bucket % STEPS) as u32) << shift
}

impl Timings {
    pub fn add(&mut self, value: u32) {
        self.counts[bucket(value)] += 1;
        self.total += 1;
    }

    pub fn merge(&mut self, other: &Self) {
        for (mine, theirs) in self.counts.iter_mut().zip(other.counts.iter()) {
            *mine += theirs;
        }
        self.total += other.total;
    }

    /// The value that `percent` of all values don't go over. `None` without any values.
    pub fn percentile(&self, percent: f64) -> Option<u32> {
        let rank = (self.total as f64 * percent / 100.0).ceil().max(1.0) as u64;
        let mut seen = 0;
        let hit = self.counts.iter().position(|count| {
            seen += count;
            seen >= rank
        })?;
        Some(floor(hit))
    }
}
```
:::

:::solution crates/sift-cli/src/main.rs
```rust
mod table;

use anyhow::{Context, Result};
use clap::{Args, Parser, Subcommand, ValueEnum};
use sift_core::{By, Condition, Lines, Report, Summary, TextField, scan};
use std::fs::File;
use std::io::{self, BufRead, BufReader, BufWriter, ErrorKind, Write};
use std::path::{Path, PathBuf};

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
            let mut report = (Summary::default(), By::<Summary>::new(field));
            let lines = fill(&source, &mut report)?;
            let (total, groups) = report;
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

fn fill(source: &Source, report: &mut impl Report) -> Result<Lines> {
    let input = open(&source.file)?;
    let lines = scan(input, source.conditions.as_slice(), |entry, _| {
        report.add(entry);
        Ok(())
    })?;
    Ok(lines)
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

:::solution crates/sift-cli/src/table.rs
```rust
//! Shows summaries as rows.

use sift_core::Summary;
use std::io::{self, Write};

pub fn write(out: &mut impl Write, rows: &[(&str, &Summary)]) -> io::Result<()> {
    writeln!(
        out,
        "{:>9} {:>7} {:>9} {:>7} {:>7}",
        "count", "errors", "MB", "p50", "p99"
    )?;
    for (name, summary) in rows {
        let millis = |percent| match summary.timings.percentile(percent) {
            Some(millis) => format!("{millis}ms"),
            None => "-".to_owned(),
        };
        writeln!(
            out,
            "{:>9} {:>7} {:>9.1} {:>7} {:>7}  {}",
            summary.count,
            summary.errors,
            summary.bytes as f64 / 1e6,
            millis(50.0),
            millis(99.0),
            name.escape_debug(),
        )?;
    }
    Ok(())
}
```
:::

:::solution The tests
`crates/sift-core/tests/reports.rs`:

```rust
#![allow(clippy::unwrap_used)]

use proptest::prelude::*;
use sift_core::{By, Condition, Report, Summary, TextField, Timings, scan};

type Both = (Summary, By<Summary>);

fn line(path: &str, status: u16, millis: u32) -> String {
    format!(
        "192.0.2.1 - - [24/Dec/2026:09:15:02 +0000] \"GET {path} HTTP/1.1\" {status} 100 \"-\" \"curl/8.5.0\" {millis}ms\n"
    )
}

fn report(lines: &[String]) -> Both {
    let mut report = (Summary::default(), By::new(TextField::Path));
    let everything: &[Condition] = &[];
    scan(lines.concat().as_bytes(), everything, |entry, _| {
        report.add(entry);
        Ok(())
    })
    .unwrap();
    report
}

#[test]
fn groups_and_counts() {
    let (total, paths) = report(&[
        line("/b", 200, 10),
        line("/a", 500, 20),
        line("/b", 200, 30),
    ]);
    assert_eq!((total.count, total.errors, total.bytes), (3, 1, 300));
    let top = paths.top(5, |s| s.count);
    let top: Vec<_> = top.into_iter().map(|(path, s)| (path, s.count)).collect();
    assert_eq!(top, [("/b", 2), ("/a", 1)]);
}

#[test]
fn nothing_has_no_percentile() {
    assert_eq!(Timings::default().percentile(50.0), None);
}

proptest! {
    #[test]
    fn a_percentile_is_close(
        mut values in prop::collection::vec(any::<u32>(), 1..200),
        percent in 0.0..=100.0f64,
    ) {
        let mut timings = Timings::default();
        values.iter().for_each(|v| timings.add(*v));
        values.sort_unstable();
        let rank = (values.len() as f64 * percent / 100.0).ceil().max(1.0) as usize;
        let exact = values[rank - 1];
        let found = timings.percentile(percent).unwrap();
        prop_assert!(found <= exact && exact - found <= exact / 32, "{found} for {exact}");
    }

    #[test]
    fn two_halves_make_a_whole(
        requests in prop::collection::vec((0..5u8, 0..3000u32), 0..60),
        cut in any::<prop::sample::Index>(),
    ) {
        let lines: Vec<String> =
            requests.iter().map(|(path, ms)| line(&format!("/{path}"), 200, *ms)).collect();
        let (left, right) = lines.split_at(cut.index(lines.len() + 1));
        let mut merged = report(left);
        merged.merge(report(right));
        prop_assert_eq!(merged, report(&lines));
    }
}
```

In `crates/sift-cli/tests/cli.rs`, the arguments of both tests now begin with `"find"`, and there's a new one:

```rust
fn shows_a_table() {
    let output = sift(&["top", "path", "-", "--sort", "errors"]);
    assert_eq!(
        String::from_utf8(output.stdout).unwrap(),
        "    count  errors        MB     p50     p99
        1       1       2.0    20ms    20ms  /b
        1       0       1.0    10ms    10ms  /a
        2       1       3.0    10ms    20ms  total
"
    );
}
```
:::

## Self-check

> [!CHECK]
> - What does `(Summary, By<Summary>)` do, and why does nothing need to know that it's a pair?
> - Why does `By::add` look the name up with `get_mut` first?
> - How big can the error of a percentile be here, and why isn't it the same number of milliseconds everywhere?
> - Why must every report be able to merge?

## Checkpoint

`sift` finds the slow path and the noisy client. It takes 3.1 seconds for 1 GB with 10 million lines, on one core. Next, [F1.4](/tracks/rust-full-scale/f1-4-every-core) finds out where those seconds go and puts the other cores to work.
