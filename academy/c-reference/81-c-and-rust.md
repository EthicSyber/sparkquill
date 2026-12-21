---
title: C and Rust
group: How to
summary: Why Rust exists from a C programmer's view, how C bug classes map to Rust rules, and how to call C from Rust and Rust from C with a real working example of each.
---
Rust was designed to keep C's speed and control while ruling out most of the bugs on the [secure C](/c-reference/secure-c) page at compile time. The two languages also work together: Rust can call any C library, and C can call Rust through a plain C interface. Linux, Windows, Android and curl now mix the two this way.

## The same bugs, side by side

| In C | In Rust |
|---|---|
| Buffer overflow: indexes are not checked | indexing is bounds-checked; out of range **panics** instead of corrupting memory |
| Use after free, double free | the **ownership** rules reject the program at compile time |
| Dangling pointer to a local | the **borrow checker** rejects it (lifetimes) |
| `NULL` dereference | no null references; `Option<&T>` makes "maybe nothing" explicit |
| Forgetting to check an error return | `Result` must be handled; `?` passes it on |
| Data race between threads | `Send` and `Sync` rules reject it at compile time |
| Signed overflow is undefined | overflow **panics** in debug builds and wraps in release; `checked_add` and friends make it explicit |
| Uninitialised variables | rejected at compile time |
| Manual `free` | memory is released when its owner goes out of scope (`Drop`) |

Rust still allows everything C does inside `unsafe` blocks, which is how it talks to C. The idea is to keep `unsafe` small and wrap it in safe functions. The Rust shelf's pages on [ownership](/rust-reference/ownership-and-borrowing) and [unsafe and FFI](/rust-reference/unsafe-and-ffi) cover the Rust side.

## How the two meet: the C ABI

An **ABI** (application binary interface) says how functions pass arguments and return values in machine code. Both languages can use the **C ABI**, so the interface between them is always a C-style function: plain numbers, pointers, and structs marked `#[repr(C)]` on the Rust side.

| C type | Rust type |
|---|---|
| `int`, `unsigned`, `long` | `std::ffi::c_int`, `c_uint`, `c_long` |
| `int32_t`, `uint8_t`, `size_t` | `i32`, `u8`, `usize` |
| `double` | `f64` |
| `const char *` (string) | `*const c_char`, read with `CStr::from_ptr` |
| `char *` you must free | `*mut c_char` from `CString::into_raw` |
| `const uint8_t *data, size_t len` | `*const u8, usize`, or from a slice: `s.as_ptr(), s.len()` |
| `struct point { int x, y; }` | `#[repr(C)] struct Point { x: c_int, y: c_int }` |
| `NULL` | `std::ptr::null()` / `null_mut()` |

## Calling C from Rust

A Cargo project with a C file in `csrc/`, compiled by the [cc](https://crates.io/crates/cc) build crate (`cargo add --build cc`):

```c
// csrc/checksum.c
#include <stddef.h>
#include <stdint.h>

uint32_t checksum(const uint8_t *data, size_t len) {
    uint32_t a = 1, b = 0;                 // Adler-32
    for (size_t i = 0; i < len; i++) {
        a = (a + data[i]) % 65521;
        b = (b + a) % 65521;
    }
    return (b << 16) | a;
}
```

```rust
// build.rs
fn main() {
    cc::Build::new()
        .file("csrc/checksum.c")
        .flag_if_supported("-std=c17")
        .warnings(true)
        .compile("checksum"); // builds libchecksum.a and tells Cargo to link it
    println!("cargo::rerun-if-changed=csrc/checksum.c");
}
```

```rust
// src/main.rs
use std::ffi::c_uint;

unsafe extern "C" {
    // Must match the C prototype: uint32_t checksum(const uint8_t *data, size_t len)
    fn checksum(data: *const u8, len: usize) -> c_uint;
}

/// Safe wrapper: a slice always has a valid pointer and length.
fn adler32(data: &[u8]) -> u32 {
    unsafe { checksum(data.as_ptr(), data.len()) }
}

fn main() {
    println!("{:08x}", adler32(b"Wikipedia"));
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn matches_known_value() {
        assert_eq!(adler32(b"Wikipedia"), 0x11E6_0398);
        assert_eq!(adler32(b""), 1);
    }
}
```

```text
$ cargo run -q
11e60398
$ cargo test -q
test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

The `extern` block must match the C prototype exactly; the compiler cannot check it, which is why calling the function is `unsafe`. The safe `adler32` wrapper is the only code that touches it: a Rust slice always carries a valid pointer and the right length, so the wrapper cannot be called wrongly.

For a big C library with many headers, **bindgen** generates the `extern` block from the header instead of writing it by hand.

## Calling Rust from C

Build a Rust library as a **static library** (`.a`) and export functions with the C ABI:

```toml
# Cargo.toml (added to a `cargo new --lib slugify` project)
[lib]
crate-type = ["staticlib"]
```

```rust
// src/lib.rs
use std::ffi::{CStr, CString, c_char};

/// Turns "Hello, World!" into "hello-world". Returns a new string the caller
/// must release with slug_free, or NULL if `input` is NULL or not UTF-8.
///
/// # Safety
/// `input` must be NULL or point to a NUL-terminated string.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn slug_new(input: *const c_char) -> *mut c_char {
    if input.is_null() {
        return std::ptr::null_mut();
    }
    let Ok(text) = unsafe { CStr::from_ptr(input) }.to_str() else {
        return std::ptr::null_mut();
    };
    let slug = text
        .split(|c: char| !c.is_alphanumeric())
        .filter(|w| !w.is_empty())
        .map(str::to_lowercase)
        .collect::<Vec<_>>()
        .join("-");
    // A slug never contains NUL, so this cannot fail.
    CString::new(slug).map_or(std::ptr::null_mut(), CString::into_raw)
}

/// Releases a string returned by slug_new. Passing NULL does nothing.
///
/// # Safety
/// `s` must be NULL or a pointer returned by slug_new, freed only once.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn slug_free(s: *mut c_char) {
    if !s.is_null() {
        drop(unsafe { CString::from_raw(s) });
    }
}
```

The header the C side includes:

```c
// slug.h
#ifndef SLUG_H
#define SLUG_H

/* Returns a new lowercase, hyphenated copy of input, or NULL.
   Free it with slug_free, never with free(). */
char *slug_new(const char *input);
void slug_free(char *s);

#endif
```

```c
// main.c
#include <stdio.h>
#include "slug.h"

int main(void) {
    char *s = slug_new("Hello, World! C meets Rust");
    if (!s) return 1;
    printf("%s\n", s);
    slug_free(s);
    return 0;
}
```

```bash
cargo build --release
cc -std=c17 -Wall -Wextra main.c target/release/libslugify.a -o slugdemo
./slugdemo
```

```text
hello-world-c-meets-rust
```

Rules that keep this safe:

- `#[unsafe(no_mangle)]` keeps the symbol named `slug_new` so the C linker can find it (Rust 2024 requires the `unsafe(...)` form).
- **Memory goes back to whoever allocated it.** Rust allocated the string, so C must hand it back to `slug_free`. Calling C's `free()` on it is undefined behaviour, because the two sides may use different allocators.
- Check every pointer from C for `NULL`, and never let a Rust **panic** cross into C: return an error value instead. Since Rust 1.81, a panic that reaches an `extern "C"` boundary aborts the process.
- If linking fails with missing symbols, run `cargo rustc --release -- --print native-static-libs`. It lists the system libraries to add on your platform (on Linux it printed `-lgcc_s -lutil -lrt -lpthread -lm -ldl -lc`).
- **cbindgen** generates the C header from the Rust code, so the two cannot drift apart.

## When to pick which

- **C**: firmware for small microcontrollers, existing C codebases, operating-system and driver work where C is required, and reading exploit write-ups and CTF binaries.
- **Rust**: new tools that parse untrusted input, network services, and anything with threads.
- **Both**: rewriting a risky part of a C program (a parser, say) in Rust behind the same C interface, one function at a time.

Learning C first makes Rust's rules make sense: each rule prevents a bug you will have met in C. The [Rust tools](/tracks/rust-tools) track builds command-line tools in Rust.
