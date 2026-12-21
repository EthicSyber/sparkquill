---
title: clap
group: Crates
summary: Build command-line interfaces by deriving from a struct, with flags, options, defaults, validation, enums, subcommands and environment variables.
---
```toml
[dependencies]
clap = { version = "4", features = ["derive", "env"] }
```

## A struct is the interface

```rust
use clap::Parser;
use std::path::PathBuf;

/// Count lines that match a word (this doc comment becomes the --help text)
#[derive(Parser, Debug)]
#[command(version, about)]
struct Args {
    /// Word to look for
    pattern: String,

    /// Files to search (standard input if none)
    files: Vec<PathBuf>,

    /// Ignore upper and lower case
    #[arg(short, long)]
    ignore_case: bool,

    /// Stop after this many matches
    #[arg(short = 'm', long, default_value_t = 100)]
    max: usize,

    /// Show more detail (-v, -vv)
    #[arg(short, long, action = clap::ArgAction::Count)]
    verbose: u8,
}

fn main() {
    let args = Args::parse_from(["count", "-i", "--max", "5", "-vv", "error", "a.log", "b.log"]); // in a real program: Args::parse()
    println!("{args:#?}");
}
```

Running a real program built like this:

```console
$ count --help
Count lines that match a word (this doc comment becomes the --help text)

Usage: count [OPTIONS] <PATTERN> [FILES]...

Arguments:
  <PATTERN>   Word to look for
  [FILES]...  Files to search (standard input if none)

Options:
  -i, --ignore-case  Ignore upper and lower case
  -m, --max <MAX>    Stop after this many matches [default: 100]
  -v, --verbose...   Show more detail (-v, -vv)
  -h, --help         Print help
  -V, --version      Print version
```

## How fields become arguments

| Field | Becomes |
|---|---|
| `name: String` | a required positional argument |
| `name: Option<String>` | an optional positional (or option, with `#[arg(long)]`) |
| `names: Vec<String>` | zero or more values |
| `#[arg(short, long)] flag: bool` | `-f` / `--flag` |
| `#[arg(long)] level: u8` | `--level 3` (parsed and validated as a `u8`) |
| `#[arg(long, default_value_t = 8)]` | a default shown in `--help` |
| `#[arg(long, env = "APP_TOKEN")]` | read from the environment if not given (needs the `env` feature) |
| `#[arg(value_parser = clap::value_parser!(u16).range(1..))]` | extra validation |
| `#[arg(action = ArgAction::Count)] v: u8` | `-vvv` counts to 3 |

## Choices with an enum

```rust
use clap::{Parser, ValueEnum};

#[derive(Copy, Clone, Debug, ValueEnum)]
enum Format { Text, Json, Csv }

#[derive(Parser, Debug)]
struct Args {
    #[arg(long, value_enum, default_value_t = Format::Text)]
    format: Format,
}

let args = Args::parse_from(["tool", "--format", "json"]);
println!("{:?}", args.format);
let err = Args::try_parse_from(["tool", "--format", "xml"]).unwrap_err();
println!("{}", err.kind()); // invalid value
```

## Subcommands

```rust
use clap::{Parser, Subcommand};

#[derive(Parser)]
#[command(version, about = "A tiny task manager")]
struct Cli {
    /// Data file
    #[arg(long, global = true, default_value = "tasks.json")]
    file: String,
    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    /// Add a task
    Add { title: String, #[arg(long)] due: Option<String> },
    /// List tasks
    List { #[arg(long)] all: bool },
    /// Mark a task done
    Done { id: u32 },
}

fn main() {
    let cli = Cli::parse_from(["tasks", "add", "Write docs", "--due", "friday"]);
    match cli.command {
        Command::Add { title, due } => println!("add {title:?} due {due:?} in {}", cli.file),
        Command::List { all } => println!("list all={all}"),
        Command::Done { id } => println!("done {id}"),
    }
}
```

> [!TIP]
> Use `Args::parse()` in `main`: on bad input it prints a helpful message and exits with code 2. Use `try_parse_from` in tests to check how your interface reacts to arguments, as in the enum example above.
