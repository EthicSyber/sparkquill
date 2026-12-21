---
title: A tour of the standard library
group: Standard library and tools
summary: The std modules you'll use, grouped by job, with the one or two items in each that matter most.
---
Rust's standard library is smaller than Python's or .NET's on purpose: things like HTTP, JSON, regexes, random numbers and dates live in crates (see [popular crates](/rust-reference/popular-crates)). What `std` does have is solid and fast.

## By job

| Job | Module | Start with |
|---|---|---|
| text | `std::string`, `str` | `String`, `format!`, `split`, `trim`, `parse` |
| collections | `std::collections` | `Vec`, `HashMap`, `HashSet`, `BTreeMap`, `VecDeque` |
| files and folders | `std::fs` | `read_to_string`, `write`, `create_dir_all`, `read_dir`, `metadata` |
| paths | `std::path` | `Path`, `PathBuf`, `join`, `extension`, `file_name` |
| reading and writing | `std::io` | `BufReader`, `BufWriter`, `stdin().lines()`, `Read`, `Write` |
| program arguments, env vars | `std::env` | `args()`, `var("HOME")`, `current_dir()` |
| run other programs | `std::process` | `Command`, `exit` |
| time | `std::time` | `Instant` (measure), `Duration`, `SystemTime` (wall clock) |
| threads | `std::thread` | `spawn`, `scope`, `sleep` |
| sharing between threads | `std::sync` | `Arc`, `Mutex`, `RwLock`, `mpsc`, `OnceLock`, `LazyLock`, `atomic` |
| networking | `std::net` | `TcpListener`, `TcpStream`, `UdpSocket`, `IpAddr`, `SocketAddr` |
| formatting | `std::fmt` | `Display`, `Debug`, `Formatter`, `write!` |
| errors | `std::error` | `Error` trait |
| conversions | `std::convert` | `From`, `TryFrom`, `AsRef` |
| comparing and sorting | `std::cmp` | `Ordering`, `Reverse`, `min`, `max` |
| iterators | `std::iter` | `Iterator`, `once`, `repeat`, `successors`, `zip` |
| smart pointers | `std::rc`, `std::cell`, `Box` | `Rc`, `RefCell`, `Cell` |
| text encoding | `std::ffi` | `OsString`, `CString`, `CStr` |
| maths | primitive methods, `std::f64::consts` | `abs`, `pow`, `sqrt`, `clamp`, `PI` |
| memory tricks | `std::mem` | `take`, `replace`, `swap`, `size_of` |
| hashing | `std::hash` | `Hash`, `DefaultHasher` (not for security) |

## A few that are easy to miss

```rust
use std::mem;

let mut name = String::from("old");
let previous = mem::take(&mut name);              // move out, leave an empty String behind
let older = mem::replace(&mut name, "new".into()); // move out, put something else in
let (mut a, mut b) = (1, 2);
mem::swap(&mut a, &mut b);
println!("{previous:?} {older:?} {name} {a} {b}");

let clamped = 150.clamp(0, 100);                  // 100
let pct = 0.4567_f64;
println!("{clamped} {:.1}% {}", pct * 100.0, 17_i32.rem_euclid(5));
println!("{}", u64::pow(2, 10));                  // 1024
println!("{:?}", 10_u32.checked_div(0));          // None instead of a panic
```

```rust
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

let start = Instant::now();
let total: u64 = (1..=1_000_000).sum();
let took = start.elapsed();
let since_epoch = SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs();
println!("{total} in {:?}; unix time {since_epoch}; {:?}", took < Duration::from_secs(1), Duration::from_millis(1500));
```

> [!NOTE]
> `std` has no calendar dates or time zones. For "2026-12-21 09:00 in Los Angeles", use the **jiff** or **chrono** crate.

## Reading the docs

Every item in `std` has examples at **doc.rust-lang.org/std**, and `rustup doc --std` opens the same pages offline. In an editor with rust-analyzer, hover over any name to read its docs, and press F12 to jump to its source.

Next: [files, I/O and paths](/rust-reference/files-io-and-paths) and [processes and environment](/rust-reference/processes-and-environment).
