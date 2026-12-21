---
title: "R4: seek, your own grep"
group: "Part 2: Real-world tools"
summary: Build seek, a fast recursive search tool, with regex options, folder walking that skips hidden and build folders, binary detection, colour only on terminals, grep-style exit codes and end-to-end CLI tests.
labs: [linux-pipes-and-text]
---
## What you'll build

`seek`, a search tool in the spirit of grep and ripgrep:

```text
$ seek -w Detector authscan/src
authscan/src/lib.rs:93:pub trait Detector {
authscan/src/lib.rs:118:impl Detector for BruteForce {
authscan/src/lib.rs:172:impl Detector for SuccessAfterFailures {
authscan/src/main.rs:6:use authscan::{BruteForce, Detector, SuccessAfterFailures, Summary, clock, parse_line, top};
authscan/src/main.rs:28:    let mut detectors: Vec<Box<dyn Detector>> = vec![
$ seek -c -F "?;" --ext rs tally todo
tally/src/lib.rs:1
tally/src/main.rs:2
todo/src/lib.rs:6
todo/src/main.rs:4
$ seek zzzqqq tally; echo $?
1
$ seek "("
seek: bad pattern: regex parse error:
    (
    ^
error: unclosed group
```

On a terminal, every match is highlighted in bold red.

## What you'll learn

- Building a `Regex` from options: case, literal text, whole words
- Reading lines as **bytes**, so files that aren't valid UTF-8 don't stop the search
- Walking folders with **walkdir**, and pruning hidden and build folders
- Returning `impl Iterator` from a function, and closures that `move` their data
- Colour only when output is a terminal (`IsTerminal`), and respecting `NO_COLOR`
- The grep exit-code convention (0, 1, 2) and handling a closed pipe
- Integration tests that run the real binary with **assert_cmd**

## Step 1: set up

```bash
cargo new seek
cd seek
cargo add clap -F derive
cargo add regex walkdir
cargo add --dev assert_cmd predicates tempfile
```

## Step 2: the pattern

```rust
pub fn build_regex(pattern: &str, opts: &PatternOptions) -> Result<Regex, regex::Error> {
    let mut pat = if opts.fixed {
        regex::escape(pattern)
    } else {
        pattern.to_string()
    };
    if opts.word {
        pat = format!(r"\b(?:{pat})\b");
    }
    RegexBuilder::new(&pat)
        .case_insensitive(opts.ignore_case)
        .build()
}
```

- `-F` (fixed strings) escapes the pattern, so `a.b` means a dot, not "any character".
- `-w` wraps it in `\b…\b` (word boundaries). The `(?:…)` group makes `-w 'cat|dog'` mean "the word cat or the word dog".
- `RegexBuilder` sets options without editing the pattern text.

> [!NOTE]
> Rust's **regex** crate guarantees matching in time linear in the input: no pattern can make it hang. The price is no back-references or look-around. For those, the **fancy-regex** crate exists.

## Step 3: search, one line at a time

```rust
pub fn search(mut reader: impl BufRead, re: &Regex) -> io::Result<Vec<Hit>> {
    let mut hits = Vec::new();
    let mut buf = Vec::new();
    let mut line_no = 0;
    loop {
        buf.clear();
        if reader.read_until(b'\n', &mut buf)? == 0 {
            break;
        }
        line_no += 1;
        let text = String::from_utf8_lossy(&buf);
        let text = text.trim_end_matches(['\n', '\r']);
        let spans: Vec<Range<usize>> = re.find_iter(text).map(|m| m.range()).collect();
        // ... keep the line if spans isn't empty
    }
    Ok(hits)
}
```

R1 used `lines()`, which **fails** on the first byte sequence that isn't UTF-8. Real folders contain old Latin-1 files and logs with stray bytes. `read_until` returns raw bytes, and `from_utf8_lossy` replaces bad sequences with `�` and carries on. It also returns a `Cow`: a borrow when the bytes were already valid (no copy), an owned `String` only when it had to fix something. See [smart pointers](/rust-reference/smart-pointers).

Reusing one `buf` for every line means one allocation for the whole file, not one per line.

## Step 4: skip binary files

```rust
pub fn looks_binary(path: &Path) -> io::Result<bool> {
    let mut head = Vec::with_capacity(8192);
    File::open(path)?.take(8192).read_to_end(&mut head)?;
    Ok(head.contains(&0))
}
```

Text files almost never contain a zero byte; images, archives and executables nearly always do in their first few kilobytes. `take(8192)` limits the read, so a 2 GB video costs 8 KB. (grep and ripgrep use the same trick.)

## Step 5: walk the folders

```rust
pub fn files(
    roots: Vec<PathBuf>,
    opts: WalkOptions,
) -> impl Iterator<Item = Result<PathBuf, walkdir::Error>> {
    roots.into_iter().flat_map(move |root| {
        let opts = opts.clone();
        WalkDir::new(root)
            .sort_by_file_name()
            .into_iter()
            .filter_entry(move |e| { /* false skips the entry and, for a folder, everything in it */ })
            .filter_map(move |entry| { /* keep files with a wanted extension, pass errors on */ })
    })
}
```

- `filter_entry` **prunes**: returning `false` for `target/` or `.git/` means walkdir never even opens them. That's the biggest speed-up in the program.
- The function returns `impl Iterator<…>`: a lazy chain. Files are found **while** they're being searched, so results appear immediately even in a huge tree, and memory stays flat.
- `move` closures take ownership of `opts`, because the iterator outlives the function call. Each root's walk gets its own clone.
- Errors (a folder you can't read, a path that doesn't exist) come out as `Err` items instead of disappearing. `main` reports each one and keeps going.

## Step 6: colour, but only for people

```rust
let color = match args.color {
    Color::Always => true,
    Color::Never => false,
    Color::Auto => io::stdout().is_terminal() && std::env::var_os("NO_COLOR").is_none(),
};
```

Escape codes like `\x1b[1;31m` make text bold red in a terminal, but they're junk in a file or in another program's input. `IsTerminal` (in `std` since Rust 1.70) asks whether stdout is a terminal. `NO_COLOR` is a widely followed convention for "never colour".

## Step 7: exit codes and closed pipes

grep's convention, which scripts rely on: **0** something matched, **1** nothing matched, **2** an error happened. So `if seek -q TODO src; then …` works in a shell script.

Output goes through a `BufWriter` with `writeln!`, which returns a `Result`. When you run `seek fn . | head -2`, `head` exits after two lines and the pipe closes. `println!` would **panic** on the next write; checking the `Result` lets `seek` stop quietly instead.

## Step 8: test the real program

Unit tests in `lib.rs` cover the regex, search and walk. Integration tests in `tests/cli.rs` run the actual binary against a temporary folder:

```rust
#[test]
fn no_match_exits_with_1() {
    let dir = project();
    seek(&dir).arg("nothing-like-this").assert().code(1).stdout("");
}
```

`assert_cmd` builds the binary, runs it in the temporary folder, and checks the exit code, stdout and stderr. `tempfile::tempdir()` deletes the folder when the test ends, even if it fails. Tests run in parallel, and each one has its own folder, so they can't interfere.

## Practice

**1.** Add `-v` / `--invert-match` to print lines that **don't** match.

:::hint
Pass a flag into `search` and keep a line when `spans.is_empty() == invert`. Inverted lines have nothing to highlight, so `spans` stays empty for them.
:::

**2.** Why does `files` take `Vec<PathBuf>` and `WalkOptions` by value, instead of `&[PathBuf]` and `&WalkOptions`?

:::answer
The returned iterator is lazy and keeps running after `files` returns, so it must own what it uses. With references, the iterator would borrow from the caller and carry a lifetime; taking owned values (and `move` closures) makes it self-contained. The caller doesn't need them afterwards, so nothing is lost.
:::

**3.** Add `-q` / `--quiet`: print nothing, and exit 0 at the **first** match.

:::solution
Add `#[arg(short, long)] quiet: bool` to `Args`. In the loop, right after `found = true;`:

```rust
if args.quiet {
    return ExitCode::SUCCESS; // no need to look any further
}
```

Stopping early is the point: `seek -q password config/` can answer in milliseconds even in a large tree.
:::

## Project solution

> [!PROJECT]
> Build `seek`:
> 1. `seek PATTERN [PATH]...` searches files and folders (the current folder by default), printing `path:line:text`;
> 2. `-i`, `-F`, `-w`, `-c` and `-l` work like grep's; `--ext rs,md` limits by extension; `--hidden` includes dot files;
> 3. `target`, `node_modules` and `.git` folders and binary files are skipped;
> 4. matches are highlighted on a terminal only (`--color auto|always|never`, `NO_COLOR`);
> 5. exit codes are 0 (found), 1 (not found) or 2 (an error, such as a bad pattern or a missing path);
> 6. unit tests for the library and integration tests for the binary.

:::solution Project solution
`src/lib.rs`, with 6 unit tests:

```rust
//! seek: search files for a pattern, like a small grep.

use std::fs::File;
use std::io::{self, BufRead, BufReader, Read};
use std::ops::Range;
use std::path::{Path, PathBuf};

use regex::{Regex, RegexBuilder};
use walkdir::{DirEntry, WalkDir};

/// How to turn the user's pattern into a regex.
#[derive(Debug, Default, Clone)]
pub struct PatternOptions {
    pub ignore_case: bool,
    pub fixed: bool,
    pub word: bool,
}

pub fn build_regex(pattern: &str, opts: &PatternOptions) -> Result<Regex, regex::Error> {
    let mut pat = if opts.fixed {
        regex::escape(pattern)
    } else {
        pattern.to_string()
    };
    if opts.word {
        pat = format!(r"\b(?:{pat})\b");
    }
    RegexBuilder::new(&pat)
        .case_insensitive(opts.ignore_case)
        .build()
}

/// One matching line.
#[derive(Debug, PartialEq)]
pub struct Hit {
    pub line_no: usize,
    pub text: String,
    /// Byte ranges of every match in `text`, for highlighting.
    pub spans: Vec<Range<usize>>,
}

/// Every matching line in `reader`. Lines that aren't valid UTF-8 are read lossily.
pub fn search(mut reader: impl BufRead, re: &Regex) -> io::Result<Vec<Hit>> {
    let mut hits = Vec::new();
    let mut buf = Vec::new();
    let mut line_no = 0;
    loop {
        buf.clear();
        if reader.read_until(b'\n', &mut buf)? == 0 {
            break;
        }
        line_no += 1;
        let text = String::from_utf8_lossy(&buf);
        let text = text.trim_end_matches(['\n', '\r']);
        let spans: Vec<Range<usize>> = re.find_iter(text).map(|m| m.range()).collect();
        if !spans.is_empty() {
            hits.push(Hit {
                line_no,
                text: text.to_string(),
                spans,
            });
        }
    }
    Ok(hits)
}

/// A file is treated as binary if its first 8 KiB contain a zero byte.
pub fn looks_binary(path: &Path) -> io::Result<bool> {
    let mut head = Vec::with_capacity(8192);
    File::open(path)?.take(8192).read_to_end(&mut head)?;
    Ok(head.contains(&0))
}

/// Which files to visit.
#[derive(Debug, Default, Clone)]
pub struct WalkOptions {
    pub hidden: bool,
    pub extensions: Vec<String>,
}

const SKIP_DIRS: [&str; 3] = ["target", "node_modules", ".git"];

fn is_hidden(entry: &DirEntry) -> bool {
    entry.depth() > 0 && entry.file_name().to_string_lossy().starts_with('.')
}

/// Every file under `roots`, sorted within each folder, skipping hidden files and
/// build folders unless asked. Errors (unreadable folders) are passed on, not hidden.
pub fn files(
    roots: Vec<PathBuf>,
    opts: WalkOptions,
) -> impl Iterator<Item = Result<PathBuf, walkdir::Error>> {
    roots.into_iter().flat_map(move |root| {
        let opts = opts.clone();
        WalkDir::new(root)
            .sort_by_file_name()
            .into_iter()
            .filter_entry(move |e| {
                let name = e.file_name().to_string_lossy();
                let skipped_dir =
                    e.file_type().is_dir() && e.depth() > 0 && SKIP_DIRS.contains(&name.as_ref());
                !skipped_dir && (opts.hidden || !is_hidden(e))
            })
            .filter_map(move |entry| match entry {
                Ok(e) if !e.file_type().is_file() => None,
                Ok(e) if !wanted_extension(e.path(), &opts.extensions) => None,
                Ok(e) => Some(Ok(e.into_path())),
                Err(err) => Some(Err(err)),
            })
    })
}

/// A walk error as "path: reason". (walkdir's own message leaves the reason in `source()`.)
pub fn describe(err: &walkdir::Error) -> String {
    let path = err
        .path()
        .map(|p| format!("{}: ", p.display()))
        .unwrap_or_default();
    match err.io_error() {
        Some(io) => format!("{path}{io}"),
        None => err.to_string(), // a symlink loop
    }
}

fn wanted_extension(path: &Path, extensions: &[String]) -> bool {
    extensions.is_empty()
        || path
            .extension()
            .and_then(|x| x.to_str())
            .is_some_and(|x| extensions.iter().any(|want| want.eq_ignore_ascii_case(x)))
}

/// Wraps every span in `text` in ANSI bold red.
pub fn highlight(text: &str, spans: &[Range<usize>]) -> String {
    let mut out = String::with_capacity(text.len() + spans.len() * 11);
    let mut last = 0;
    for span in spans {
        out.push_str(&text[last..span.start]);
        out.push_str("\x1b[1;31m");
        out.push_str(&text[span.clone()]);
        out.push_str("\x1b[0m");
        last = span.end;
    }
    out.push_str(&text[last..]);
    out
}

/// Opens a file for searching.
pub fn open(path: &Path) -> io::Result<BufReader<File>> {
    Ok(BufReader::new(File::open(path)?))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn hits(text: &str, pattern: &str, opts: PatternOptions) -> Vec<(usize, Vec<Range<usize>>)> {
        let re = build_regex(pattern, &opts).unwrap();
        search(text.as_bytes(), &re)
            .unwrap()
            .into_iter()
            .map(|h| (h.line_no, h.spans))
            .collect()
    }

    #[test]
    fn finds_lines_and_spans() {
        assert_eq!(
            hits("one\ntwo two\nthree\n", "two", PatternOptions::default()),
            vec![(2, vec![0..3, 4..7])]
        );
    }

    #[test]
    fn ignore_case_fixed_and_word() {
        let text = "Error: a.b\nerrors\naxb\n";
        let ic = PatternOptions {
            ignore_case: true,
            ..Default::default()
        };
        assert_eq!(hits(text, "error", ic).len(), 2);
        let fixed = PatternOptions {
            fixed: true,
            ..Default::default()
        };
        assert_eq!(hits(text, "a.b", fixed)[0].1[0], 7..10); // the dot is literal
        let word = PatternOptions {
            word: true,
            ignore_case: true,
            ..Default::default()
        };
        assert_eq!(hits(text, "error", word).len(), 1); // not "errors"
    }

    #[test]
    fn invalid_utf8_does_not_stop_the_search() {
        let re = build_regex("ok", &PatternOptions::default()).unwrap();
        let found = search(&b"bad \xff byte\nok\n"[..], &re).unwrap();
        assert_eq!(found[0].line_no, 2);
    }

    #[test]
    fn windows_line_endings_are_trimmed() {
        let re = build_regex("end$", &PatternOptions::default()).unwrap();
        assert_eq!(search(&b"the end\r\n"[..], &re).unwrap().len(), 1);
    }

    #[test]
    fn highlight_wraps_each_match() {
        assert_eq!(
            highlight("a-b-a", &[0..1, 4..5]),
            "\x1b[1;31ma\x1b[0m-b-\x1b[1;31ma\x1b[0m"
        );
    }

    #[test]
    fn walks_files_skipping_hidden_and_build_folders() {
        let dir = tempfile::tempdir().unwrap();
        for f in [
            "a.rs",
            "b.md",
            ".secret",
            "target/x.rs",
            ".git/config",
            "src/c.rs",
        ] {
            let path = dir.path().join(f);
            std::fs::create_dir_all(path.parent().unwrap()).unwrap();
            std::fs::write(path, "x").unwrap();
        }
        let names = |opts: &WalkOptions| -> Vec<String> {
            files(vec![dir.path().to_path_buf()], opts.clone())
                .map(|p| {
                    p.unwrap()
                        .strip_prefix(dir.path())
                        .unwrap()
                        .display()
                        .to_string()
                })
                .collect()
        };
        assert_eq!(names(&WalkOptions::default()), ["a.rs", "b.md", "src/c.rs"]);
        let rs_only = WalkOptions {
            extensions: vec!["RS".into()],
            ..Default::default()
        };
        assert_eq!(names(&rs_only), ["a.rs", "src/c.rs"]);
        let hidden = WalkOptions {
            hidden: true,
            ..Default::default()
        };
        assert_eq!(names(&hidden), [".secret", "a.rs", "b.md", "src/c.rs"]);
    }
}
```

`src/main.rs`:

```rust
use std::io::{self, IsTerminal, Write};
use std::path::PathBuf;
use std::process::ExitCode;

use clap::{Parser, ValueEnum};
use seek::{
    PatternOptions, WalkOptions, build_regex, describe, files, highlight, looks_binary, open,
    search,
};

/// Search files for a regular expression
#[derive(Parser)]
#[command(version, about)]
struct Args {
    /// What to look for (a regular expression, or plain text with -F)
    pattern: String,
    /// Files or folders to search (default: the current folder)
    paths: Vec<PathBuf>,
    /// Ignore upper and lower case
    #[arg(short, long)]
    ignore_case: bool,
    /// Treat the pattern as plain text, not a regex
    #[arg(short = 'F', long)]
    fixed_strings: bool,
    /// Match whole words only
    #[arg(short, long)]
    word: bool,
    /// Print only the number of matching lines per file
    #[arg(short, long)]
    count: bool,
    /// Print only the names of files that match
    #[arg(short = 'l', long)]
    files_with_matches: bool,
    /// Only search files with these extensions (comma-separated, like rs,md)
    #[arg(short, long, value_delimiter = ',')]
    ext: Vec<String>,
    /// Also search hidden files and folders
    #[arg(long)]
    hidden: bool,
    /// When to highlight matches
    #[arg(long, value_enum, default_value_t = Color::Auto)]
    color: Color,
}

#[derive(Clone, Copy, ValueEnum)]
enum Color {
    Auto,
    Always,
    Never,
}

fn main() -> ExitCode {
    let args = Args::parse();
    let opts = PatternOptions {
        ignore_case: args.ignore_case,
        fixed: args.fixed_strings,
        word: args.word,
    };
    let re = match build_regex(&args.pattern, &opts) {
        Ok(re) => re,
        Err(e) => {
            eprintln!("seek: bad pattern: {e}");
            return ExitCode::from(2);
        }
    };
    let color = match args.color {
        Color::Always => true,
        Color::Never => false,
        Color::Auto => io::stdout().is_terminal() && std::env::var_os("NO_COLOR").is_none(),
    };
    let roots = if args.paths.is_empty() {
        vec![PathBuf::from(".")]
    } else {
        args.paths.clone()
    };
    let walk = WalkOptions {
        hidden: args.hidden,
        extensions: args.ext.clone(),
    };

    let mut out = io::BufWriter::new(io::stdout().lock());
    let (mut found, mut errors) = (false, false);

    for entry in files(roots, walk) {
        let path = match entry {
            Ok(p) => p,
            Err(e) => {
                eprintln!("seek: {}", describe(&e));
                errors = true;
                continue;
            }
        };
        let result = looks_binary(&path).and_then(|binary| {
            if binary {
                Ok(Vec::new())
            } else {
                search(open(&path)?, &re)
            }
        });
        let hits = match result {
            Ok(h) => h,
            Err(e) => {
                eprintln!("seek: {}: {e}", path.display());
                errors = true;
                continue;
            }
        };
        if hits.is_empty() {
            continue;
        }
        found = true;
        let name = path.display();
        let written = if args.files_with_matches {
            writeln!(out, "{name}")
        } else if args.count {
            writeln!(out, "{name}:{}", hits.len())
        } else {
            hits.iter().try_for_each(|h| {
                let text = if color {
                    highlight(&h.text, &h.spans)
                } else {
                    h.text.clone()
                };
                writeln!(out, "{name}:{}:{text}", h.line_no)
            })
        };
        if written.is_err() {
            return ExitCode::SUCCESS; // the reader went away (seek … | head): stop quietly
        }
    }
    let _ = out.flush();

    match (errors, found) {
        (true, _) => ExitCode::from(2),
        (false, true) => ExitCode::SUCCESS,
        (false, false) => ExitCode::from(1),
    }
}
```

`tests/cli.rs`, 6 end-to-end tests:

```rust
use assert_cmd::Command;
use predicates::str::contains;
use std::fs;

fn project() -> tempfile::TempDir {
    let dir = tempfile::tempdir().unwrap();
    fs::create_dir_all(dir.path().join("src")).unwrap();
    fs::write(
        dir.path().join("src/main.rs"),
        "fn main() {\n    // TODO: errors\n}\n",
    )
    .unwrap();
    fs::write(dir.path().join("notes.md"), "todo list\nTODO later\n").unwrap();
    fs::write(dir.path().join("logo.png"), b"\x89PNG\0\0TODO").unwrap();
    dir
}

fn seek(dir: &tempfile::TempDir) -> Command {
    let mut cmd = Command::cargo_bin("seek").unwrap();
    cmd.current_dir(dir.path()); // stdout is a pipe in tests, so --color=auto means no colour
    cmd
}

#[test]
fn prints_path_line_and_text() {
    let dir = project();
    seek(&dir)
        .arg("TODO")
        .assert()
        .success()
        .stdout("./notes.md:2:TODO later\n./src/main.rs:2:    // TODO: errors\n");
}

#[test]
fn ignore_case_and_count() {
    let dir = project();
    seek(&dir)
        .args(["-i", "-c", "todo", "notes.md"])
        .assert()
        .success()
        .stdout("notes.md:2\n");
}

#[test]
fn extension_filter_and_file_names() {
    let dir = project();
    seek(&dir)
        .args(["-l", "--ext", "rs", "TODO"])
        .assert()
        .success()
        .stdout("./src/main.rs\n");
}

#[test]
fn no_match_exits_with_1() {
    let dir = project();
    seek(&dir)
        .arg("nothing-like-this")
        .assert()
        .code(1)
        .stdout("");
}

#[test]
fn bad_pattern_and_missing_path_exit_with_2() {
    let dir = project();
    seek(&dir)
        .arg("(")
        .assert()
        .code(2)
        .stderr(contains("bad pattern"));
    seek(&dir)
        .args(["TODO", "missing.txt"])
        .assert()
        .code(2)
        .stderr(contains("missing.txt: No such file"));
}

#[test]
fn color_always_highlights() {
    let dir = project();
    seek(&dir)
        .args(["--color=always", "later", "notes.md"])
        .assert()
        .stdout("notes.md:2:TODO \x1b[1;31mlater\x1b[0m\n");
}
```

All 12 tests pass, and `cargo clippy --all-targets -- -D warnings` is clean. Install it with `cargo install --path .`.
:::

> [!CHALLENGE]
> Search files in parallel with **rayon**: collect the paths first, then `paths.par_iter().map(|p| (p, search(…)))` and print in order. Time it on a big folder with `time seek fn ~/src` before and after. Then respect `.gitignore` files by switching from walkdir to the **ignore** crate, which ripgrep uses.

## Quick reference

| Need | Use |
|---|---|
| Regex with options | `RegexBuilder::new(p).case_insensitive(true).build()?` |
| Literal text as a regex | `regex::escape(s)` |
| All matches in a line | `re.find_iter(text).map(\|m\| m.range())` |
| Lines that may not be UTF-8 | `read_until(b'\n', &mut buf)` + `String::from_utf8_lossy` |
| Read only the start of a file | `file.take(8192).read_to_end(&mut v)` |
| Walk folders, pruning | `WalkDir::new(p).into_iter().filter_entry(\|e\| …)` |
| Is stdout a terminal? | `use std::io::IsTerminal; io::stdout().is_terminal()` |
| Fast, checked output | `BufWriter::new(io::stdout().lock())` + `writeln!(out, …)` |
| Test the binary | `Command::cargo_bin("name")?.args([…]).assert().code(1)` |

## Self-check

**Q1.** What does `filter_entry` do that a `filter` after the walk wouldn't?

:::answer
It prunes: when it returns `false` for a folder, walkdir doesn't descend into it at all. A plain `filter` would still walk every file inside `target/` or `.git/` and only discard them afterwards, which can be thousands of wasted reads.
:::

**Q2.** Why print with `writeln!` to a `BufWriter` instead of `println!`?

:::answer
Two reasons. Speed: `println!` locks stdout and may write on every call, while a `BufWriter` batches output into large writes. Robustness: `writeln!` returns a `Result`, so a closed pipe (`seek … | head`) is an error the program can handle, while `println!` panics.
:::

**Q3.** `seek` exits with 1 when nothing matched. Why not 0, since nothing went wrong?

:::answer
Scripts use the exit code to ask "did it find anything?": `if seek -q TODO src; then echo "unfinished work"; fi`. grep, ripgrep and most search tools follow the same 0 = found, 1 = not found, 2 = error convention, so `seek` can drop into existing scripts.
:::
