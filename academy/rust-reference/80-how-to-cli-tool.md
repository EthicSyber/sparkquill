---
title: "How to: build a command-line tool"
group: How to
summary: The shape of a well-behaved Rust CLI, from cargo new to an installed command, with clap, anyhow, exit codes, stdin, colour and tests.
---
A good command-line tool reads arguments, reads files or standard input, writes results to standard output and messages to standard error, and exits with a meaningful code. Here is the layout used throughout the [Rust tools](/tracks/rust-tools) track.

## 1. Create the package

```bash
cargo new linecount
cd linecount
cargo add clap -F derive
cargo add anyhow
cargo add --dev assert_cmd predicates tempfile
```

## 2. Keep logic in a library

```rust
// src/lib.rs
use std::io::BufRead;

/// Counts lines, and lines containing `needle` if one is given.
pub fn count(reader: impl BufRead, needle: Option<&str>) -> std::io::Result<(usize, usize)> {
    let (mut lines, mut hits) = (0, 0);
    for line in reader.lines() {
        let line = line?;
        lines += 1;
        if needle.is_some_and(|n| line.contains(n)) {
            hits += 1;
        }
    }
    Ok((lines, hits))
}
```

Taking `impl BufRead` means the same function reads a file, standard input, or a string in a test.

## 3. A thin main

```rust
// src/main.rs
use anyhow::{Context, Result};
use clap::Parser;
use std::fs::File;
use std::io::{self, BufReader};
use std::path::PathBuf;

/// Count lines in files or standard input
#[derive(Parser)]
#[command(version, about)]
struct Args {
    /// Files to read ("-" or nothing for standard input)
    files: Vec<PathBuf>,
    /// Also count lines containing this text
    #[arg(short, long)]
    grep: Option<String>,
}

fn main() -> Result<()> {
    let args = Args::parse();
    let needle = args.grep.as_deref();
    if args.files.is_empty() || args.files == [PathBuf::from("-")] {
        let (lines, hits) = linecount::count(io::stdin().lock(), needle)?;
        println!("{lines}\t{hits}\t-");
        return Ok(());
    }
    for path in &args.files {
        let file = File::open(path).with_context(|| format!("can't open {}", path.display()))?;
        let (lines, hits) = linecount::count(BufReader::new(file), needle)?;
        println!("{lines}\t{hits}\t{}", path.display());
    }
    Ok(())
}
```

## 4. Behave like a Unix tool

| Rule | How |
|---|---|
| results to stdout, messages to stderr | `println!` / `eprintln!` |
| exit 0 on success, non-zero on failure | return `Result` from `main` (an `Err` exits with 1); clap exits with 2 on bad usage |
| read stdin when no file is given | `io::stdin().lock()` is a `BufRead` |
| don't panic on a closed pipe | write with `writeln!(out, …)?` instead of `println!` when output may be piped into `head` |
| colour only on a terminal | `std::io::IsTerminal`: `io::stdout().is_terminal()`; honour `NO_COLOR` |
| fast output | lock stdout once and wrap it in a `BufWriter` |

## 5. Test it end to end

```rust
// tests/cli.rs
use assert_cmd::Command;
use predicates::str::contains;

#[test]
fn counts_stdin() {
    Command::cargo_bin("linecount").unwrap()
        .args(["--grep", "err"])
        .write_stdin("ok\nerror one\nerror two\n")
        .assert()
        .success()
        .stdout("3\t2\t-\n");
}

#[test]
fn missing_file_fails_with_a_message() {
    Command::cargo_bin("linecount").unwrap()
        .arg("/no/such/file")
        .assert()
        .failure()
        .stderr(contains("can't open /no/such/file"));
}
```

## 6. Install and share

```bash
cargo install --path .        # builds in release mode into ~/.cargo/bin
linecount --grep TODO src/*.rs
```

To give it to people without Rust, see [cross-compiling and releasing](/rust-reference/how-to-cross-compile-and-release); to put it on crates.io, see [publishing a crate](/rust-reference/how-to-publish-a-crate).
