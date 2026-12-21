---
title: "R1: tally, a word counter"
group: "Part 1: First tools"
summary: Build tally, a wc-style counter for lines, words, characters and bytes with a top-words report, and learn ownership, String and &str, structs, traits and reading files and stdin.
labs: [rust-evcxr-basics]
---
## What you'll build

`tally`, a counter in the spirit of the Unix `wc`, plus a "most common words" report:

```text
$ tally --top 3 story.txt menu.txt nope.txt
       3       12       61       61 story.txt
       1        2       11       13 menu.txt
tally: nope.txt: No such file or directory (os error 2)
       4       14       72       74 total

       3 the
       2 dog
       1 brown
$ echo "one two" | tally
       1        2        8        8
```

The columns are lines, words, characters and bytes. `menu.txt` holds `café crème`: 11 characters but 13 bytes, because `é` and `è` take two bytes each in UTF-8.

## What you'll learn

- A library crate plus a binary, and why that split helps
- `String` versus `&str`, and borrowing with `&` and `&mut`
- Structs, `#[derive]`, and implementing the `Display` and `AddAssign` traits
- Reading files and standard input with `BufRead`, one line at a time
- `HashMap` and the entry API for counting
- Exit codes with `ExitCode`, and reporting errors without stopping

## Step 1: a library and a binary

```bash
cargo new tally
cd tally
touch src/lib.rs
```

Put the counting logic in `src/lib.rs` and keep `src/main.rs` for the command line. Cargo builds both, and `main.rs` uses the library by the package name: `tally::count`. Logic in a library is easy to test without running the program (see [modules](/rust-reference/modules-crates-and-visibility)).

## Step 2: a struct for the counts

```rust
#[derive(Debug, Default, Clone, Copy, PartialEq)]
pub struct Counts {
    pub lines: usize,
    pub words: usize,
    pub chars: usize,
    pub bytes: usize,
}
```

Each derive earns its place: `Debug` for `{:?}` and test failures, `Default` for an all-zero starting value (`Counts::default()`), `Clone` and `Copy` because four numbers are cheap to copy, and `PartialEq` so tests can compare with `assert_eq!`. See [structs](/rust-reference/structs-enums-and-methods).

`usize` is the type Rust uses for sizes and lengths: `"abc".len()` returns one.

## Step 3: count one input

```rust
use std::io::{self, BufRead};

pub fn count(reader: impl BufRead) -> io::Result<Counts> {
    let mut counts = Counts::default();
    for line in reader.lines() {
        let line = line?;
        counts.lines += 1;
        counts.bytes += line.len() + 1;          // len() is in bytes; + 1 for the newline
        counts.chars += line.chars().count() + 1; // chars() walks Unicode characters
        counts.words += line.split_whitespace().count();
    }
    Ok(counts)
}
```

- `impl BufRead` accepts anything that reads lines: a buffered file, standard input, or a plain `&[u8]` in tests. That's a [trait](/rust-reference/traits-and-generics) bound.
- `reader.lines()` yields `io::Result<String>`, because reading can fail halfway through. `line?` returns the error to the caller.
- `line.len()` counts **bytes**, `line.chars().count()` counts **characters**. In UTF-8 they differ (see [strings](/rust-reference/strings-and-text)).

> [!PITFALL]
> `lines()` strips the newline, so we add one back. That over-counts by one byte when the last line of a file has no newline. `wc` wouldn't. The challenge at the end fixes it with `read_line`.

## Step 4: count the words too

To find the most common words, every word goes into a `HashMap<String, usize>`. The caller owns the map and **lends** it to `count` with `&mut`, so one map can collect words from several files:

```rust
pub fn count(reader: impl BufRead, words: &mut HashMap<String, usize>) -> io::Result<Counts> {
    // ...
    for word in line.split_whitespace() {
        counts.words += 1;
        let clean: String = word
            .chars()
            .filter(|c| c.is_alphanumeric() || *c == '\'')
            .flat_map(char::to_lowercase)
            .collect();
        if !clean.is_empty() {
            *words.entry(clean).or_insert(0) += 1;
        }
    }
    // ...
}
```

- `word` is a `&str`: a **borrowed** slice of `line`, no copying. `clean` is a new, **owned** `String`, because a map that outlives `line` must own its keys.
- `entry(clean).or_insert(0)` finds the count for the word, inserting 0 the first time, and gives back a `&mut usize` to add to. See [collections](/rust-reference/collections).
- `char::to_lowercase` returns an iterator (some characters lowercase to two), so it's a `flat_map`.

:::hint
Try `words.entry(word)` with the `&str` and the compiler says "expected `String`, found `&str`". That's the ownership rule at work: `word` points into `line`, which is dropped at the end of each loop, so the map needs keys it owns. `word.to_string()` would work too; `clean` already is a `String`.
:::

## Step 5: traits for adding and printing

Totals need `total += c`. Implementing `AddAssign` gives `Counts` the `+=` operator, and `Display` decides how `{}` prints it:

```rust
impl AddAssign for Counts {
    fn add_assign(&mut self, other: Counts) {
        self.lines += other.lines;
        self.words += other.words;
        self.chars += other.chars;
        self.bytes += other.bytes;
    }
}

impl fmt::Display for Counts {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{:>8} {:>8} {:>8} {:>8}", self.lines, self.words, self.chars, self.bytes)
    }
}
```

`{:>8}` right-aligns in 8 columns, like `wc`.

## Step 6: the top words

```rust
pub fn top_words(words: &HashMap<String, usize>, n: usize) -> Vec<(&str, usize)> {
    let mut list: Vec<(&str, usize)> = words.iter().map(|(w, c)| (w.as_str(), *c)).collect();
    list.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(b.0)));
    list.truncate(n);
    list
}
```

The result **borrows** the words from the map (`&str`), so nothing is copied. The compiler makes sure the map lives at least as long as the list (that's [lifetime elision](/rust-reference/lifetimes): one reference in, so the output borrows from it). Sorting by count descending, then by word, keeps the output the same on every run, because a `HashMap` has no order.

## Step 7: the command line

For now, read the arguments by hand with `std::env::args()` (R2 switches to clap). Then, for each file:

```rust
let result = File::open(path).and_then(|f| count(BufReader::new(f), &mut words));
match result {
    Ok(c) => {
        println!("{c} {path}");
        total += c;
    }
    Err(e) => {
        eprintln!("tally: {path}: {e}"); // report and carry on, like wc
        failed = true;
    }
}
```

`and_then` chains the second step only if opening worked. Errors go to **stderr**, the rest of the files are still counted, and `main` returns `ExitCode::FAILURE` at the end if anything failed. With no files, `count(io::stdin().lock(), …)` reads standard input, so `tally` works in pipes: `cat *.md | tally`.

## Practice

**1.** Add a `--lines` flag that prints only the line count, like `wc -l`.

:::hint
Add `lines_only: bool` to `Options`, set it in `parse_args`, and print `c.lines` instead of `c` when it's on.
:::

**2.** Write a test that `count` treats tabs and several spaces as one gap between words.

:::solution
```rust
#[test]
fn whitespace_runs_are_one_gap() {
    let mut words = HashMap::new();
    let c = count("a\t\tb    c\n".as_bytes(), &mut words).unwrap();
    assert_eq!(c.words, 3);
}
```
:::

**3.** Why does `top_words` return `Vec<(&str, usize)>` and not `Vec<(String, usize)>`? What would change if it returned `String`s?

:::answer
The words already live in the map, so borrowing them is free; the result just can't outlive the map. Returning `String`s would mean cloning every word (an allocation each), but the list could then be kept after the map is gone. Borrow by default; own when the data must outlive its source.
:::

## Project solution

> [!PROJECT]
> Build `tally`:
> 1. `tally FILE...` prints lines, words, characters and bytes for each file, and a total when there are several;
> 2. with no files it reads standard input;
> 3. a missing file prints `tally: NAME: reason` to stderr, the other files are still counted, and the exit code is 1;
> 4. `--top N` lists the N most common words (lowercased, punctuation removed), most common first;
> 5. bad arguments print a message and exit with code 2.

:::hint
Keep `main` thin: parsing in `parse_args`, counting in the library. `ExitCode::from(2)` is the usual code for bad usage.
:::

:::solution Project solution
`src/lib.rs`, with its tests:

```rust
//! tally: count lines, words, characters and bytes, and find the most common words.

use std::collections::HashMap;
use std::fmt;
use std::io::{self, BufRead};
use std::ops::AddAssign;

/// What we count for one input.
#[derive(Debug, Default, Clone, Copy, PartialEq)]
pub struct Counts {
    pub lines: usize,
    pub words: usize,
    pub chars: usize,
    pub bytes: usize,
}

impl AddAssign for Counts {
    fn add_assign(&mut self, other: Counts) {
        self.lines += other.lines;
        self.words += other.words;
        self.chars += other.chars;
        self.bytes += other.bytes;
    }
}

impl fmt::Display for Counts {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(
            f,
            "{:>8} {:>8} {:>8} {:>8}",
            self.lines, self.words, self.chars, self.bytes
        )
    }
}

/// Counts one input, line by line, and adds every word to `words`.
pub fn count(reader: impl BufRead, words: &mut HashMap<String, usize>) -> io::Result<Counts> {
    let mut counts = Counts::default();
    for line in reader.lines() {
        let line = line?;
        counts.lines += 1;
        counts.bytes += line.len() + 1; // + the newline that lines() removed
        counts.chars += line.chars().count() + 1;
        for word in line.split_whitespace() {
            counts.words += 1;
            let clean: String = word
                .chars()
                .filter(|c| c.is_alphanumeric() || *c == '\'')
                .flat_map(char::to_lowercase)
                .collect();
            if !clean.is_empty() {
                *words.entry(clean).or_insert(0) += 1;
            }
        }
    }
    Ok(counts)
}

/// The `n` most common words, most common first; ties in alphabetical order.
pub fn top_words(words: &HashMap<String, usize>, n: usize) -> Vec<(&str, usize)> {
    let mut list: Vec<(&str, usize)> = words.iter().map(|(w, c)| (w.as_str(), *c)).collect();
    list.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(b.0)));
    list.truncate(n);
    list
}

#[cfg(test)]
mod tests {
    use super::*;

    fn run(text: &str) -> (Counts, HashMap<String, usize>) {
        let mut words = HashMap::new();
        let counts = count(text.as_bytes(), &mut words).unwrap();
        (counts, words)
    }

    #[test]
    fn counts_like_wc() {
        let (c, _) = run("one two\nthree\n");
        assert_eq!(
            c,
            Counts {
                lines: 2,
                words: 3,
                chars: 14,
                bytes: 14
            }
        );
    }

    #[test]
    fn chars_and_bytes_differ_for_unicode() {
        let (c, _) = run("café\n");
        assert_eq!((c.chars, c.bytes), (5, 6));
    }

    #[test]
    fn empty_input_is_all_zero() {
        assert_eq!(run("").0, Counts::default());
    }

    #[test]
    fn words_are_lowercased_and_stripped() {
        let (_, words) = run("The cat, the HAT. Don't!\n");
        assert_eq!(words["the"], 2);
        assert_eq!(words["don't"], 1);
        assert!(!words.contains_key("cat,"));
    }

    #[test]
    fn top_words_sorts_by_count_then_name() {
        let (_, words) = run("b a c a b a\n");
        assert_eq!(top_words(&words, 2), vec![("a", 3), ("b", 2)]);
    }

    #[test]
    fn totals_add_up() {
        let mut total = Counts::default();
        total += Counts {
            lines: 1,
            words: 2,
            chars: 3,
            bytes: 4,
        };
        total += Counts {
            lines: 1,
            words: 1,
            chars: 1,
            bytes: 1,
        };
        assert_eq!(
            total,
            Counts {
                lines: 2,
                words: 3,
                chars: 4,
                bytes: 5
            }
        );
    }
}
```

`src/main.rs`:

```rust
use std::collections::HashMap;
use std::fs::File;
use std::io::{self, BufReader};
use std::process::ExitCode;

use tally::{Counts, count, top_words};

const USAGE: &str = "usage: tally [--top N] [FILE]...";

/// The command line, parsed by hand: `--top N` and a list of files.
struct Options {
    top: usize,
    files: Vec<String>,
}

fn parse_args(mut args: impl Iterator<Item = String>) -> Result<Options, String> {
    let mut opts = Options {
        top: 0,
        files: Vec::new(),
    };
    while let Some(arg) = args.next() {
        match arg.as_str() {
            "-h" | "--help" => return Err(USAGE.to_string()),
            "--top" => {
                let value = args.next().ok_or("--top needs a number")?;
                opts.top = value
                    .parse()
                    .map_err(|_| format!("--top: {value:?} is not a number"))?;
            }
            _ => opts.files.push(arg),
        }
    }
    Ok(opts)
}

fn main() -> ExitCode {
    let opts = match parse_args(std::env::args().skip(1)) {
        Ok(o) => o,
        Err(msg) => {
            eprintln!("{msg}");
            return ExitCode::from(2);
        }
    };

    let mut words = HashMap::new();
    let mut total = Counts::default();
    let mut failed = false;

    if opts.files.is_empty() {
        match count(io::stdin().lock(), &mut words) {
            Ok(c) => println!("{c}"),
            Err(e) => {
                eprintln!("tally: stdin: {e}");
                failed = true;
            }
        }
    } else {
        for path in &opts.files {
            let result = File::open(path).and_then(|f| count(BufReader::new(f), &mut words));
            match result {
                Ok(c) => {
                    println!("{c} {path}");
                    total += c;
                }
                Err(e) => {
                    eprintln!("tally: {path}: {e}"); // report and carry on, like wc
                    failed = true;
                }
            }
        }
        if opts.files.len() > 1 {
            println!("{total} total");
        }
    }

    if opts.top > 0 {
        println!();
        for (word, n) in top_words(&words, opts.top) {
            println!("{n:>8} {word}");
        }
    }

    if failed {
        ExitCode::FAILURE
    } else {
        ExitCode::SUCCESS
    }
}
```

Run `cargo test` (6 tests pass), `cargo clippy -- -D warnings` (clean), then try it:

```bash
cargo run -- --top 3 src/lib.rs src/main.rs
cargo install --path .     # now `tally` works anywhere
```
:::

> [!CHALLENGE]
> Make the byte count exact for files without a final newline: replace `lines()` with a loop over `reader.read_line(&mut buf)`, which keeps the newline (and returns 0 at the end). Then add `-c`, `-l` and `-w` flags that pick columns, like `wc`.

## Quick reference

| Need | Use |
|---|---|
| Read lines from anything | `fn f(r: impl BufRead)`, then `r.lines()` |
| Buffered file | `BufReader::new(File::open(path)?)` |
| Standard input | `io::stdin().lock()` |
| Bytes / characters in a string | `s.len()` / `s.chars().count()` |
| Count into a map | `*map.entry(key).or_insert(0) += 1` |
| Give a type `+=` | `impl AddAssign for T` |
| Control `{}` printing | `impl fmt::Display for T` |
| Exit with a code | `fn main() -> ExitCode`, `ExitCode::from(2)` |
| Errors to stderr | `eprintln!` |

## Self-check

**Q1.** `count` takes `words: &mut HashMap<String, usize>`. Why `&mut`, and why not just `HashMap<String, usize>`?

:::answer
Taking the map by value would **move** it into `count`, so the caller would lose it after the first file. `&mut` lends it with permission to change it, so the same map collects words from every file and the caller keeps ownership.
:::

**Q2.** `"café".len()` is 5. Why, and how do you count the characters?

:::answer
`len()` counts bytes, and `é` is two bytes in UTF-8. `"café".chars().count()` is 4.
:::

**Q3.** What does `#[derive(Default)]` give `Counts`, and where is it used?

:::answer
A `Counts::default()` with every field set to its own default, which is 0 for numbers. It's the starting value for each file's counts and for the total.
:::
