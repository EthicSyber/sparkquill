---
title: Unsafe Rust and FFI
group: Language
summary: What unsafe allows and what it doesn't, raw pointers, calling C from Rust and Rust from C, and the tools that check unsafe code.
---
## What unsafe means

Safe Rust guarantees memory safety. Some valid programs can't be proven safe by the compiler, so `unsafe` lets you promise it yourself. An `unsafe` block allows exactly five extra things:

1. Dereference a raw pointer (`*const T`, `*mut T`).
2. Call an `unsafe` function (including foreign C functions).
3. Read or write a `static mut`.
4. Implement an `unsafe` trait (`Send`, `Sync` by hand).
5. Access a field of a `union`.

Everything else (the borrow checker, type checks) still applies inside `unsafe`.

```rust
let mut n = 10;
let p = &raw mut n;          // creating a raw pointer is safe
unsafe {
    *p += 1;                 // dereferencing it is not
}
println!("{n}");
```

> [!WARNING]
> If code inside `unsafe` breaks a rule (a dangling pointer, a data race, an invalid value), the behaviour of the **whole program** is undefined, not just that block. Keep unsafe blocks tiny, wrap them in a safe function, and write a `// SAFETY:` comment saying why the rules hold.

```rust
/// Returns the first element without a bounds check.
fn first_fast(v: &[u32]) -> Option<u32> {
    if v.is_empty() {
        return None;
    }
    // SAFETY: v is not empty, so index 0 is in bounds.
    Some(unsafe { *v.get_unchecked(0) })
}
println!("{:?}", first_fast(&[7, 8]));
```

## Calling C from Rust

Declare the C functions in an `unsafe extern "C"` block (2024 edition syntax). Functions from the C standard library link automatically:

```rust
use std::ffi::{CStr, c_char, c_int};

unsafe extern "C" {
    safe fn abs(n: c_int) -> c_int;                 // promised safe: no unsafe block to call it
    fn strlen(s: *const c_char) -> usize;
    fn getenv(name: *const c_char) -> *const c_char;
}

fn main() {
    println!("{}", abs(-5));
    let text = c"hello";                              // a C string literal: &CStr
    let len = unsafe { strlen(text.as_ptr()) };
    let home = unsafe { getenv(c"HOME".as_ptr()) };
    let home = if home.is_null() { None } else { Some(unsafe { CStr::from_ptr(home) }.to_string_lossy()) };
    println!("{len} {home:?}");
}
```

For your own C code, compile it with the **cc** crate in a `build.rs`, and generate the `extern` declarations from headers with **bindgen**.

## Calling Rust from C

```rust
#[unsafe(no_mangle)] // keep the symbol name so C can find it
pub extern "C" fn add_scores(a: u32, b: u32) -> u32 {
    a.saturating_add(b)
}
```

Build a C-compatible library with `crate-type = ["cdylib"]` (shared) or `["staticlib"]` in `[lib]`, and let **cbindgen** write the header. [C and Rust](/c-reference/c-and-rust) on the C shelf builds both directions as complete, tested examples.

## Types across the boundary

| C | Rust |
|---|---|
| `int`, `unsigned int` | `c_int`, `c_uint` (from `std::ffi`) |
| `int32_t`, `uint8_t` | `i32`, `u8` |
| `size_t` | `usize` |
| `char *` (text) | `*const c_char`; convert with `CStr` / `CString` |
| `struct` | `#[repr(C)] struct` |
| `void *` | `*mut c_void` |
| function pointer | `extern "C" fn(…)` in an `Option` if it may be NULL |

## Checking unsafe code

- `cargo +nightly miri test` runs tests in an interpreter that detects undefined behaviour.
- `cargo clippy` flags common unsafe mistakes; the `undocumented_unsafe_blocks` lint asks for `// SAFETY:` comments.
- `#![forbid(unsafe_code)]` at the top of a crate bans `unsafe` entirely. Most application crates can use it.
