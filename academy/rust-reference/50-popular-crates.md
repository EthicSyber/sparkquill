---
title: The most useful crates
group: Crates
summary: A map of the crates most Rust projects reach for, by job, with the current major version and a one-line reason to pick each.
---
Versions were current in December 2026. `cargo add name` always picks the newest, so you rarely type a version yourself. Before adding any crate, check its downloads, recent releases and docs on crates.io and lib.rs.

## Foundations

| Job | Crate | Why |
|---|---|---|
| serialise to/from JSON, TOML, YAML… | **serde** 1 + **serde_json** 1 / **toml** 1 | derive `Serialize`/`Deserialize` once, use any format. See [serde](/rust-reference/serde). |
| command-line arguments | **clap** 4 | derive a parser from a struct, `--help` for free. See [clap](/rust-reference/clap). |
| errors in apps | **anyhow** 1 | one error type, `.context(…)`. See [anyhow and thiserror](/rust-reference/anyhow-and-thiserror). |
| errors in libraries | **thiserror** 2 | derive `Error` and `Display` for your enums |
| regular expressions | **regex** 1 | fast, linear time, no catastrophic backtracking |
| logging | **tracing** 0.1 + **tracing-subscriber** 0.3 | structured logs and spans; the async ecosystem uses it |
| simple logging | **log** 0.4 + **env_logger** | `info!`, `warn!`, filtered by `RUST_LOG` |
| random numbers | **rand** 0.10 | random values, shuffles, distributions |
| dates, times, time zones | **jiff** 1 or **chrono** 0.4 | jiff is newer with time zones done right; chrono is the long-time standard |
| lazily initialised values | `std::sync::LazyLock` | built in now (was once_cell / lazy_static) |
| extra iterator tools | **itertools** 0.16 | `sorted`, `group_by`/`chunk_by`, `join`, `tuple_windows` |

## Files and the terminal

| Job | Crate | Why |
|---|---|---|
| walk folder trees | **walkdir** 3 | recursive listing with depth limits and symlink control |
| respect .gitignore while walking | **ignore** | the walker from ripgrep |
| temporary files | **tempfile** 3 | cleaned up when dropped |
| CSV | **csv** 1 | fast, with serde support |
| config / data folders | **dirs** 7 | `~/.config`, `%APPDATA%`, `~/Library/Application Support` |
| colours | **owo-colors** 4 / **colored** 3 | coloured text, respecting `NO_COLOR` |
| progress bars | **indicatif** 0.18 | bars and spinners |
| interactive prompts | **dialoguer** | confirm, select, password input |
| full-screen terminal apps | **ratatui** 0.30 + **crossterm** 0.29 | dashboards, TUIs |

## Networking and web

| Job | Crate | Why |
|---|---|---|
| async runtime | **tokio** 1 | the default runtime; timers, TCP, channels. See [tokio and reqwest](/rust-reference/tokio-and-reqwest). |
| HTTP client | **reqwest** 0.13 | async (and blocking) client with JSON |
| web server / API | **axum** 0.8 | built on tokio and hyper, by the tokio team |
| lower-level HTTP | **hyper** 1 | what reqwest and axum are built on |
| URLs | **url** 2 | parse and build URLs correctly |

## Data and storage

| Job | Crate | Why |
|---|---|---|
| SQLite, synchronous | **rusqlite** 0.44 | thin, simple, bundles SQLite with the `bundled` feature |
| SQL, async, checked at compile time | **sqlx** 0.9 | Postgres, MySQL, SQLite |
| ORM | **diesel** / **sea-orm** | when you want models and a query builder |
| unique ids | **uuid** 1 | v4 random, v7 time-ordered |
| hashing | **sha2** 0.11, **blake3** | file integrity, checksums |
| passwords | **argon2** | store password hashes properly |
| dataframes | **polars** | pandas-style analysis, very fast |

## Speed and testing

| Job | Crate | Why |
|---|---|---|
| use every core | **rayon** 1 | `par_iter()` instead of `iter()` |
| benchmarks | **criterion** 0.8 | statistically sound timing |
| property tests | **proptest** 1 | random inputs, shrinking |
| CLI tests | **assert_cmd** 2 | run your binary in tests |
| snapshot tests | **insta** | compare output with saved files |

> [!WARNING]
> A crate runs with all your permissions, and a `build.rs` runs at **build** time. Prefer well-known crates, keep `Cargo.lock` committed, and run `cargo audit` in CI. Typo-squatted names (`serde_jsom`) do appear on crates.io from time to time.
