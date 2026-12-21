---
title: "R0: Set up your workshop"
group: "Part 1: First tools"
summary: Install Rust with rustup, set up VS Code with rust-analyzer, create a project with Cargo, and learn the check, run, test, fmt and clippy loop.
labs: [rust-cargo-workflow, rust-evcxr-basics]
---
## What you'll learn

- Install Rust with **rustup**, and keep it up to date
- Set up VS Code with **rust-analyzer** and a debugger
- Create, build and run a project with **Cargo**
- The everyday loop: `cargo check`, `run`, `test`, `fmt`, `clippy`
- Read a compiler error and fix it

## Checklist

- [ ] `rustc --version` shows 1.85 or later
- [ ] `cargo --version` works
- [ ] VS Code has the **rust-analyzer** extension
- [ ] `git --version` works

## Install Rust

**macOS:** install Apple's command line tools first (they provide the linker), then rustup:

```bash
xcode-select --install
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
```

**Linux:** install a C toolchain (`sudo apt install build-essential` on Debian and Ubuntu), then run the same `curl` line.

**Windows:** download and run `rustup-init.exe` from rustup.rs. It offers to install the Visual Studio Build Tools (the MSVC linker) if they're missing: say yes.

Accept the defaults. Then open a **new** terminal and check:

```bash
rustc --version
cargo --version
rustup update        # run this every few weeks; a new Rust ships every six weeks
```

> [!NOTE]
> rustup installs everything in your home folder (`~/.cargo` and `~/.rustup`), so you never need `sudo` for Rust itself. It also installs the standard library docs: `rustup doc --std` opens them offline.

## Set up VS Code

Install these extensions:

| Extension | Gives you |
|---|---|
| **rust-analyzer** (rust-lang) | completion, types on hover, inline errors, "Run" and "Debug" above `main` and tests |
| **CodeLLDB** (vadimcn) | step-through debugging |
| **Even Better TOML** (tamasfe) | help editing `Cargo.toml` |

Two settings worth turning on (Settings → search for them):

- **Editor: Format On Save**, so rustfmt tidies your code every time you save.
- **rust-analyzer › Check: Command** set to `clippy`, so you see Clippy's advice as you type.

## Your first project

```bash
cargo new hello
cd hello
code .
```

Cargo made a folder, a Git repository and two files:

```toml
# Cargo.toml: the manifest
[package]
name = "hello"
version = "0.1.0"
edition = "2024"

[dependencies]
```

```rust
// src/main.rs
fn main() {
    println!("Hello, world!");
}
```

Run it:

```bash
cargo run
```

```text
   Compiling hello v0.1.0 (/Users/you/hello)
    Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.41s
     Running `target/debug/hello`
Hello, world!
```

The program was built into `target/debug/hello`. `target/` is build output; Cargo's `.gitignore` already leaves it out of Git.

## The everyday loop

| Command | When |
|---|---|
| `cargo check` | constantly: type-checks without building, the fastest feedback |
| `cargo run` | to try the program; `cargo run -- --help` passes arguments to it |
| `cargo test` | after each change |
| `cargo fmt` | before you commit (or on save) |
| `cargo clippy` | before you commit: catches mistakes and suggests simpler code |
| `cargo build --release` | when you want the fast, optimised binary in `target/release/` |

## Make something happen

Change `src/main.rs`:

```rust
use std::io;

fn main() {
    println!("What's your name?");
    let mut name = String::new();
    io::stdin().read_line(&mut name).expect("couldn't read from the terminal");
    let name = name.trim();
    let shout = name.to_uppercase();
    println!("Hello, {name}! ({} letters, or {shout} if you're far away)", name.chars().count());
}
```

Three Rust ideas are already here:

- `let mut name` is **mutable**; plain `let` would not let `read_line` fill it.
- `&mut name` **lends** the string to `read_line` so it can write into it, and you keep ownership. See [ownership and borrowing](/rust-reference/ownership-and-borrowing).
- `let name = name.trim();` **shadows** the old `name` with a trimmed view of it, a `&str` (see [strings](/rust-reference/strings-and-text)).

## Read an error

Delete `mut` from `let mut name` and run `cargo check`:

```text
error[E0596]: cannot borrow `name` as mutable, as it is not declared as mutable
 --> src/main.rs:6:27
  |
6 |     io::stdin().read_line(&mut name).expect("couldn't read from the terminal");
  |                           ^^^^^^^^^ cannot borrow as mutable
  |
help: consider changing this to be mutable
  |
5 |     let mut name = String::new();
  |         +++
```

The error code, the exact place, and a `help:` with the fix. Most Rust errors look like this. Put `mut` back. When an error is unclear, `rustc --explain E0596` prints a full explanation, and [compiler errors, decoded](/rust-reference/compiler-errors) covers the common ones.

## Your first test

Move the greeting into a function so it can be tested. Add this to the end of `src/main.rs`, and add `println!("{}", greeting(name));` as the last line of `main`:

```rust
fn greeting(name: &str) -> String {
    format!("Hello, {}!", name.trim())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn trims_the_name() {
        assert_eq!(greeting("  Ada\n"), "Hello, Ada!");
    }
}
```

```bash
cargo test
```

```text
running 1 test
test tests::trims_the_name ... ok

test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

## Debug it

Click in the gutter left of a line number to set a breakpoint, then click **Debug** above `fn main`. Step with F10, step into a function with F11, and hover over variables to see their values. For a quick look without the debugger, wrap any expression in `dbg!(…)`: it prints the file, line, expression and value to stderr.

## Save your work

```bash
git add .
git commit -m "Hello, Rust"
```

## Practice

**1.** Make the program keep asking until the name isn't empty.

:::solution
```rust
use std::io;

fn main() {
    let name = loop {
        println!("What's your name?");
        let mut line = String::new();
        io::stdin().read_line(&mut line).expect("couldn't read from the terminal");
        let trimmed = line.trim().to_string();
        if !trimmed.is_empty() {
            break trimmed; // loop is an expression: break gives it a value
        }
    };
    println!("Hello, {name}!");
}
```
:::

**2.** Run `cargo build --release` and compare the sizes of `target/debug/hello` and `target/release/hello`. Why are they different?

:::answer
The debug build has no optimisation and includes debug information (for the debugger and backtraces), so it is bigger and slower. The release build is optimised. On Linux this one was about 4.6 MB in debug and 0.46 MB in release; adding `strip = true` under `[profile.release]` shrinks it further.
:::

**3.** Try the Rust REPL lab and the Cargo workflow lab linked at the top of this page.

## Quick reference

| Need | Use |
|---|---|
| Install / update Rust | rustup.rs / `rustup update` |
| New project | `cargo new name` |
| Type-check fast | `cargo check` |
| Run with arguments | `cargo run -- arg1 arg2` |
| Test | `cargo test` |
| Format / lint | `cargo fmt` / `cargo clippy` |
| Optimised build | `cargo build --release` |
| Explain an error | `rustc --explain E0596` |
| Offline docs | `rustup doc --std` |

## Self-check

**Q1.** What's the difference between `cargo check` and `cargo build`?

:::answer
`check` runs the compiler's analysis (types, borrows) but skips generating machine code, so it's much faster. `build` produces a runnable binary. Use `check` while writing code, `build` or `run` when you want to run it.
:::

**Q2.** Why does `read_line` need `&mut name` and not just `name`?

:::answer
Passing `name` would **move** the `String` into `read_line`, and you'd lose it. `&mut name` lends it with permission to change it, so `read_line` can append the line and you still own the string afterwards.
:::

**Q3.** Where do Cargo's build files go, and should they be committed?

:::answer
Into `target/` (`target/debug` or `target/release`). No: they can be rebuilt from source and are large, so `target/` is in `.gitignore`. Do commit `Cargo.lock` for programs.
:::
