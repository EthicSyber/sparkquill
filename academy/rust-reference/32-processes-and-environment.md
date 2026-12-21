---
title: Processes, environment and arguments
group: Standard library and tools
summary: Command-line arguments, environment variables, exit codes, running other programs with Command, piping between them, and detecting the operating system.
---
## Arguments

```rust
use std::env;

let args: Vec<String> = env::args().collect(); // args[0] is the program itself
let program = &args[0];
let name = args.get(1).map(String::as_str).unwrap_or("world");
println!("{program} says hello, {name}");
```

For anything beyond one or two arguments (flags, `--help`, subcommands), use **clap**. See [clap](/rust-reference/clap).

## Environment variables

```rust
use std::env;

let home = env::var("HOME").unwrap_or_default();           // Err if unset or not UTF-8
let level = env::var("LOG_LEVEL").unwrap_or_else(|_| "info".into());
let threads: usize = env::var("THREADS").ok().and_then(|v| v.parse().ok()).unwrap_or(4);
let debug = env::var_os("DEBUG").is_some();                // just "is it set?"
println!("{home} {level} {threads} {debug} cwd={}", env::current_dir()?.display());
```

> [!WARNING]
> `env::set_var` and `env::remove_var` are `unsafe` in the 2024 edition, because another thread could be reading the environment at the same time. Set variables for a **child process** with `Command::env` instead.

## Exit codes

```rust
use std::process::ExitCode;

fn main() -> ExitCode {
    let ok = std::env::args().count() > 1;
    if !ok {
        eprintln!("usage: tool <file>");
        return ExitCode::from(2); // 2 is the usual code for bad usage
    }
    ExitCode::SUCCESS
}
```

Returning `ExitCode` (or `Result`) from `main` lets destructors run. `std::process::exit(n)` stops immediately without them.

## Running other programs

```rust
use std::process::Command;

let output = Command::new("git").args(["--version"]).output()?; // waits, captures stdout and stderr
if output.status.success() {
    print!("{}", String::from_utf8_lossy(&output.stdout));
} else {
    eprintln!("git failed: {}", String::from_utf8_lossy(&output.stderr));
}

let status = Command::new("ls")
    .arg("-l")
    .current_dir("/tmp")
    .env("LC_ALL", "C")
    .status()?;                                  // inherits stdout: output goes straight to the terminal
println!("exit code {:?}", status.code());
```

| Method | Waits? | Output |
|---|---|---|
| `.output()` | yes | captured in `Output { status, stdout, stderr }` |
| `.status()` | yes | shown in the terminal |
| `.spawn()` | no, returns a `Child` | you choose with `.stdout(Stdio::piped())` |

> [!PITFALL]
> `Command` doesn't use a shell, so arguments are passed exactly as given: safe from injection, but `*.txt` isn't expanded and `|` isn't a pipe. Pass each argument separately with `.arg()`, and never build a `sh -c` string from user input.

## Piping into a program

```rust
use std::io::Write;
use std::process::{Command, Stdio};

let mut child = Command::new("sort").stdin(Stdio::piped()).stdout(Stdio::piped()).spawn()?;
child.stdin.take().expect("stdin was piped").write_all(b"pear\napple\nfig\n")?; // dropping it closes the pipe
let out = child.wait_with_output()?;
print!("{}", String::from_utf8_lossy(&out.stdout));
```

## Which operating system?

```rust
#[cfg(target_os = "windows")]
const NEWLINE: &str = "\r\n";
#[cfg(not(target_os = "windows"))]
const NEWLINE: &str = "\n";

fn main() {
    println!("{} on {} ({}) {:?}", std::env::consts::FAMILY, std::env::consts::OS, std::env::consts::ARCH, NEWLINE);
    if cfg!(target_os = "macos") { println!("hello, Mac"); }
}
```

Time and durations are on the [standard library tour](/rust-reference/std-tour).
