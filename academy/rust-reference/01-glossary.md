---
title: Rust glossary
group: Start here
summary: The words you'll meet in Rust, A to Z, in one plain sentence each, with links to the pages that go deeper.
---
Use your browser's find (Ctrl+F or ⌘F) to jump to a word.

## A–C

| Term | Meaning |
|---|---|
| **`Arc<T>`** | "Atomically reference counted": shared ownership that is safe across threads. See [smart pointers](/rust-reference/smart-pointers). |
| **associated function** | A function in an `impl` block with no `self`, called with `::`, like `String::new()`. |
| **async / await** | Syntax for code that waits without blocking a thread; needs a runtime such as tokio. See [async](/rust-reference/async). |
| **binary crate** | A crate with a `main` function that builds into a program. |
| **borrow** | Use a value through a reference (`&x` or `&mut x`) without taking ownership. See [ownership](/rust-reference/ownership-and-borrowing). |
| **borrow checker** | The part of the compiler that proves every reference is valid and no data is changed while shared. |
| **`Box<T>`** | An owned value on the heap. |
| **Cargo** | Rust's build tool and package manager: `cargo new`, `build`, `run`, `test`, `add`. See [Cargo](/rust-reference/cargo). |
| **`Cargo.lock`** | The exact versions Cargo picked for every dependency. Commit it for programs. |
| **`Cargo.toml`** | The manifest: package name, version, edition and dependencies. |
| **clippy** | The official linter: `cargo clippy`. See [Clippy and rustfmt](/rust-reference/clippy-rustfmt-and-docs). |
| **clone** | An explicit deep copy: `s.clone()`. |
| **closure** | An anonymous function that can capture variables: `\|x\| x + 1`. See [closures](/rust-reference/closures-and-iterators). |
| **`Copy`** | A trait for small types that are copied instead of moved (integers, `bool`, `char`, shared references). |
| **crate** | One compilation unit: a library or a binary. Also a package on crates.io. |
| **crates.io** | The public registry of Rust packages. |

## D–I

| Term | Meaning |
|---|---|
| **derive** | `#[derive(Debug, Clone, PartialEq)]`: have the compiler write trait impls for you. |
| **`Drop`** | The trait whose `drop` runs when a value goes out of scope: Rust's destructor. |
| **`dyn Trait`** | A trait object: a value of some type that implements `Trait`, chosen at run time. |
| **edition** | A set of language rules a crate opts into (2015, 2018, 2021, 2024). Crates of different editions work together. See [versions](/rust-reference/versions-and-editions). |
| **enum** | A type that is one of several variants, each of which can carry data. See [structs and enums](/rust-reference/structs-enums-and-methods). |
| **expression** | Code that produces a value. Almost everything in Rust is one, including `if` and `match` and blocks. |
| **feature (Cargo)** | An optional part of a crate you switch on: `serde = { version = "1", features = ["derive"] }`. |
| **generic** | Code written once for many types: `fn largest<T: PartialOrd>(xs: &[T]) -> &T`. See [traits and generics](/rust-reference/traits-and-generics). |
| **heap / stack** | The stack holds fixed-size local values; the heap holds data whose size is known only at run time (`String`, `Vec`, `Box`). |
| **immutable** | The default: `let x = 5;` can't change. Use `let mut` to allow changes. |
| **`impl`** | A block that adds methods to a type, or implements a trait for it. |
| **`impl Trait`** | "Some type that implements this trait", in argument or return position. |
| **iterator** | Anything with a `next()` that yields items; chained with `map`, `filter`, `collect`. |

## L–O

| Term | Meaning |
|---|---|
| **library crate** | A crate with `src/lib.rs` that other code uses. |
| **lifetime** | The span in which a reference is valid, written `'a` when the compiler needs to be told. See [lifetimes](/rust-reference/lifetimes). |
| **macro** | Code that writes code. Called with `!`: `println!`, `vec!`, `format!`. See [macros](/rust-reference/macros). |
| **`match`** | Compare a value against patterns; must cover every case. See [pattern matching](/rust-reference/pattern-matching). |
| **method** | A function in an `impl` block whose first parameter is `self`, `&self` or `&mut self`. |
| **module** | A namespace inside a crate: `mod parser;`. See [modules](/rust-reference/modules-crates-and-visibility). |
| **monomorphization** | The compiler makes a separate copy of generic code for each concrete type, so generics cost nothing at run time. |
| **move** | Ownership passes to a new owner; the old name can't be used any more. |
| **`mut`** | Marks a binding or reference as changeable. |
| **never type `!`** | The type of expressions that never finish, such as `panic!()` or `loop {}` without `break`. |
| **`Option<T>`** | `Some(value)` or `None`. Rust's replacement for null. |
| **orphan rule** | You may implement a trait for a type only if your crate owns the trait or the type. |
| **ownership** | Every value has exactly one owner; when the owner goes out of scope the value is dropped. |

## P–S

| Term | Meaning |
|---|---|
| **package** | A `Cargo.toml` and the crates it builds (at most one library, any number of binaries). |
| **panic** | An unrecoverable error that unwinds the thread: `panic!`, `unwrap()` on `None`, index out of bounds. |
| **pattern** | The shape on the left of `let`, `match` arms, `if let` and function parameters: `Some(x)`, `(a, b)`, `Point { x, .. }`. |
| **prelude** | Names imported into every module for you: `Vec`, `String`, `Option`, `Result`, `Some`, `Ok`, and more. |
| **`pub`** | Makes an item visible outside its module. |
| **`Rc<T>`** | Reference counted shared ownership on one thread. |
| **`RefCell<T>`** | Borrow rules checked at run time instead of compile time (interior mutability). |
| **reference** | A pointer that borrows: `&T` (shared, read-only) or `&mut T` (exclusive, read-write). |
| **`Result<T, E>`** | `Ok(value)` or `Err(error)`: how functions report failures you can handle. See [error handling](/rust-reference/error-handling). |
| **rustc** | The Rust compiler. Cargo calls it for you. |
| **rustup** | The installer and toolchain manager: `rustup update`, `rustup target add`. |
| **`Self` / `self`** | `Self` is the type an `impl` is for; `self` is the value a method is called on. |
| **shadowing** | Declaring a new variable with the same name: `let x = x.trim();`. |
| **slice** | A view into part of a sequence: `&[T]` or `&str`. |
| **`String` / `&str`** | An owned, growable UTF-8 string / a borrowed view of one. See [strings](/rust-reference/strings-and-text). |
| **struct** | A type with named fields (or a tuple struct with numbered ones). |

## T–Z and symbols

| Term | Meaning |
|---|---|
| **trait** | A set of methods a type promises to have, like an interface. See [traits](/rust-reference/traits-and-generics). |
| **trait bound** | A requirement on a generic type: `T: Display + Clone`. |
| **turbofish** | `::<>` to name a generic type in a call: `"5".parse::<u32>()`. |
| **unit `()`** | The empty tuple: the "no value" type that functions without a return type return. |
| **`unsafe`** | A block or function where you promise rules the compiler can't check. See [unsafe and FFI](/rust-reference/unsafe-and-ffi). |
| **`unwrap` / `expect`** | Get the value out of an `Option` or `Result`, or panic. Fine in tests and prototypes; avoid in libraries. |
| **`Vec<T>`** | A growable array on the heap. See [collections](/rust-reference/collections). |
| **workspace** | Several packages that share one `Cargo.lock` and `target/` folder. |
| **zero-cost abstraction** | High-level code (iterators, generics) that compiles to the same machine code as the hand-written loop. |
| **`?`** | "Return the error early": `let n = s.parse::<u32>()?;`. Works on `Result` and `Option`. |
| **`'static`** | A lifetime that lasts the whole program; string literals are `&'static str`. |
| **`::`** | Path separator: `std::fs::read_to_string`, `Vec::new`. |
| **`!` after a name** | A macro call, not a function: `println!`. |
