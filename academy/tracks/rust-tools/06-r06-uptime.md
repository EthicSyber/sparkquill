---
title: "R6: uptime, a website checker"
group: "Part 3: Networked and shipped"
summary: Build uptime, which checks a list of websites at once and reports which are down and how fast the rest answer, and learn async Rust with tokio, reqwest, JoinSet, a Semaphore, timeouts, TOML config with serde, percentiles and Ctrl+C handling.
---
## What you'll build

`uptime` reads a list of sites from a TOML file, checks them all at the same time, and tells you which are down and why:

```text
$ uptime sites.toml
UP    200       1 ms  shop
UP    200       2 ms  health
DOWN  404       2 ms  old page     status 404, expected 200
DOWN  ---    2001 ms  reports      no answer within 2000 ms
DOWN  ---       0 ms  admin        can't connect
2 of 5 up, p50 1 ms, p95 2 ms
$ echo $?
1
```

The whole run takes about two seconds, the time of the slowest site, not the sum of all of them. `--json` prints the results for other tools, `--watch 60` checks every minute until Ctrl+C, and the exit code is 1 when anything is down, so it fits in cron or a CI job. The output above comes from local test servers; point it at your own sites.

## What you'll learn

- What `async` and `.await` mean, and why Rust needs a **runtime** (tokio)
- Making HTTP requests with **reqwest**, and why you share one `Client`
- Running many tasks at once with `JoinSet`, and limiting them with a `Semaphore`
- Timeouts around a whole operation with `tokio::time::timeout`
- Loading a TOML config into structs with serde, with defaults
- Percentiles (p50, p95) and why they beat averages for response times
- `tokio::select!`, `interval` and `ctrl_c` for a watch mode
- Testing network code against tiny servers started inside the test

## Step 1: set up

```bash
cargo new uptime
cd uptime
cargo add clap -F derive
cargo add tokio -F rt-multi-thread,macros,time,signal,net,sync,io-util
cargo add reqwest
cargo add serde -F derive
cargo add serde_json toml anyhow
```

tokio's features switch on only the parts you use: the multi-threaded scheduler, the `#[tokio::main]` macro, timers, Ctrl+C, sockets, semaphores and async read and write.

## Step 2: async in one page

A website check spends almost all its time **waiting**: for DNS, the TCP handshake, TLS, the server. Threads (as in R5) work, but each waiting thread costs memory. **Async** code lets one thread juggle thousands of waits.

```rust
use std::time::Duration;

async fn slow_add(a: u32, b: u32) -> u32 {
    tokio::time::sleep(Duration::from_millis(100)).await;   // gives the thread back while waiting
    a + b
}

#[tokio::main]
async fn main() {
    let started = std::time::Instant::now();
    // join! runs both futures at the same time on one task.
    let (x, y) = tokio::join!(slow_add(1, 2), slow_add(3, 4));
    println!("{x} {y} after {} ms", started.elapsed().as_millis() / 100 * 100);
}
```

```text
3 7 after 100 ms
```

Calling an `async fn` doesn't run it: it returns a **future**, a value describing work to do. `.await` runs a future to completion, and while it waits the **runtime** (tokio) runs other futures on the same thread. Rust has no built-in runtime, which is why `#[tokio::main]` wraps `main` in one. See [async](/rust-reference/async) for the details.

## Step 3: the config

```toml
# sites.toml
[defaults]
timeout_ms = 2000
expect_status = 200

[[site]]
name = "shop"
url = "http://127.0.0.1:8000/"
contains = "Welcome"

[[site]]
name = "old page"
url = "http://127.0.0.1:8000/old-page"
```

`[[site]]` is a TOML **array of tables**: each one becomes an element of a `Vec<Site>`. With serde, the structs describe the file:

```rust
// src/lib.rs (excerpt)
#[derive(Debug, Deserialize)]
pub struct Config {
    #[serde(default)]
    pub defaults: Defaults,
    #[serde(rename = "site")]
    pub sites: Vec<Site>,
}

#[derive(Debug, Clone, Copy, Deserialize)]
#[serde(default)]
pub struct Defaults {
    pub timeout_ms: u64,
    pub expect_status: u16,
}

#[derive(Debug, Clone, Deserialize)]
pub struct Site {
    pub name: String,
    pub url: String,
    pub expect_status: Option<u16>,
    pub contains: Option<String>,
    pub timeout_ms: Option<u64>,
}
```

`#[serde(default)]` fills anything missing from `Defaults::default()`, `Option` fields may be left out, and `rename` maps the TOML key `site` to the field `sites`. A missing required key gives an error that points at the right line:

```text
uptime: in sites.toml: TOML parse error at line 1, column 1
  |
1 | [[site]]
  | ^^^^^^^^
missing field `url`
```

## Step 4: one check

```rust
// src/lib.rs (excerpt)
pub async fn check_site(client: &reqwest::Client, site: &Site, defaults: &Defaults) -> Check {
    let expect = site.expect_status.unwrap_or(defaults.expect_status);
    let timeout = Duration::from_millis(site.timeout_ms.unwrap_or(defaults.timeout_ms));
    let started = Instant::now();

    let outcome = tokio::time::timeout(timeout, async {
        let response = client.get(&site.url).send().await?;
        let status = response.status().as_u16();
        let body = match &site.contains {
            Some(_) => Some(response.text().await?),
            None => None,
        };
        Ok::<_, reqwest::Error>((status, body))
    })
    .await;
    // ...
}
```

`tokio::time::timeout` wraps **any** future and gives up when time runs out, so one limit covers connecting, waiting for headers and reading the body. It returns `Result<inner result, Elapsed>`, so `outcome` is a `Result<Result<(u16, Option<String>), reqwest::Error>, Elapsed>`, and a `match` turns each case into a reason:

| `outcome` | Meaning | Reported as |
|---|---|---|
| `Err(_)` | the timeout fired | `no answer within 2000 ms` |
| `Ok(Err(e))` | the request failed | `can't connect`, `too many redirects`, ... |
| `Ok(Ok((status, _)))` with the wrong status | the server answered, but not as expected | `status 404, expected 200` |
| `Ok(Ok((_, Some(body))))` without the text | the page loaded, but it's an error page or changed | `page doesn't contain "Welcome"` |
| anything else | up | |

The `Ok::<_, reqwest::Error>` turbofish tells the compiler the error type of the `async` block, which it can't infer from `?` alone.

> [!TIP]
> Make **one** `reqwest::Client` and clone it. A client holds a pool of open connections and TLS sessions; a new client per request repeats the TLS handshake every time. Cloning is cheap: the clones share the pool.

## Step 5: all at once, but not too many

```rust
// src/lib.rs (excerpt)
pub async fn check_all(client: &reqwest::Client, config: &Config, limit: usize) -> Vec<Check> {
    let permits = Arc::new(Semaphore::new(limit.max(1)));
    let mut tasks = JoinSet::new();
    for (i, site) in config.sites.iter().enumerate() {
        let (client, site, permits) = (client.clone(), site.clone(), Arc::clone(&permits));
        let defaults = config.defaults; // Defaults is Copy
        tasks.spawn(async move {
            let _permit = permits.acquire_owned().await.expect("semaphore is never closed");
            (i, check_site(&client, &site, &defaults).await)
        });
    }
    let mut results = Vec::with_capacity(config.sites.len());
    while let Some(joined) = tasks.join_next().await {
        results.push(joined.expect("a check panicked"));
    }
    results.sort_by_key(|(i, _)| *i);
    results.into_iter().map(|(_, c)| c).collect()
}
```

- **`JoinSet`** owns a group of spawned tasks; `join_next()` returns each result as it finishes, in whatever order they finish.
- **`Semaphore`** hands out `limit` permits. Every task waits for a permit before it starts and holds it (`_permit`) until it ends, so no more than `limit` requests run at once, which is polite to your servers and your own connection.
- **`async move` and owned copies.** A spawned task may outlive the loop, so it can't borrow `client`, `site` or `permits`; each gets its own clone. `Arc` shares the one semaphore; `acquire_owned` gives a permit that doesn't borrow it.
- **Order.** Tasks finish in any order, so each returns its index `i` and the results are sorted back into the config's order.

## Step 6: percentiles

An average hides slow outliers: nine answers in 10 ms and one in 2000 ms average 209 ms, which describes none of them. **Percentiles** sort the samples and pick a position: p50 (the median) is the typical case, p95 the slow end most users still see.

```rust
fn percentile(sorted: &[u64], pct: f64) -> Option<u64> {
    if sorted.is_empty() {
        return None;
    }
    let rank = ((pct / 100.0) * sorted.len() as f64).ceil() as usize;
    Some(sorted[rank.clamp(1, sorted.len()) - 1])
}

let times = [10, 10, 10, 10, 10, 10, 10, 10, 10, 2000];
println!("p50 {:?}, p95 {:?}", percentile(&times, 50.0), percentile(&times, 95.0));
```

```text
p50 Some(10), p95 Some(2000)
```

This is the **nearest-rank** method: the smallest sample with at least `pct` percent of the samples at or below it.

## Step 7: output, exit codes and watch mode

`main` is `#[tokio::main] async fn main() -> ExitCode`. It prints a table, or JSON with `serde_json::to_string_pretty` (`Check` derives `Serialize`), and exits with 0 when every site is up, 1 when any is down, and 2 for errors such as a bad config. Colour is used only on a terminal and only when `NO_COLOR` isn't set, as in R4.

Watch mode waits on two things at once with `tokio::select!`, which runs whichever branch is ready first:

```rust
// src/main.rs (excerpt)
let mut ticker = tokio::time::interval(Duration::from_secs(seconds.max(1)));
loop {
    tokio::select! {
        _ = ticker.tick() => {
            let checks = check_all(&client, &config, args.limit).await;
            print_table(&checks, colour);
            println!();
        }
        _ = tokio::signal::ctrl_c() => {
            eprintln!("stopped");
            return Ok(true);
        }
    }
}
```

The first `tick()` completes immediately, so the first check runs at once. Ctrl+C ends the loop cleanly instead of killing the program mid-line.

## Step 8: test without the internet

Tests that call real websites fail when the network does, so the tests start their own tiny HTTP servers on `127.0.0.1:0`. Each answers with a chosen status and body, optionally after a delay:

```rust
// tests/checks.rs (excerpt)
async fn serve(status: u16, body: &'static str, delay: Duration) -> String {
    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
    let url = format!("http://{}", listener.local_addr().unwrap());
    tokio::spawn(async move {
        loop {
            let Ok((mut sock, _)) = listener.accept().await else { return };
            tokio::spawn(async move {
                let mut buf = [0u8; 1024];
                let _ = sock.read(&mut buf).await;
                tokio::time::sleep(delay).await;
                let reply = format!(
                    "HTTP/1.1 {status} X\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
                    body.len()
                );
                let _ = sock.write_all(reply.as_bytes()).await;
            });
        }
    });
    url
}
```

One test then checks six sites covering every outcome: up, wrong text, wrong status, an expected 404, a server that's too slow, and a refused connection. `#[tokio::test]` gives each async test its own runtime.

## Practice

**1.** What's wrong with this loop, compared with `check_all`?

```rust
// src/lib.rs (excerpt)
let mut checks = Vec::new();
for site in &config.sites {
    checks.push(check_site(&client, site, &config.defaults).await);
}
```

:::answer
It's correct but sequential: each `.await` finishes one site before the next starts, so the run takes the **sum** of every site's time instead of the slowest one's. `.await` in a loop doesn't make things concurrent; spawning tasks (or `join_all`) does.
:::

**2.** Add a `header` check: `[[site]] header = "content-type: application/json"` passes only if the response has that header with that value.

:::hint
Add `header: Option<String>` to `Site`, split it once on `':'`, and compare `response.headers().get(name.trim())` with the value (`to_str()` on the header value, case-insensitive name lookup is built in). Check it before reading the body.
:::

**3.** Why does `check_all` clone the client into each task instead of passing `&client`?

:::answer
`tasks.spawn` requires a `'static` future: the task might still be running after `check_all` returns, so it can't hold a borrow of a local. A clone of `reqwest::Client` is cheap (it shares the same connection pool through an `Arc` inside), so each task owns one.
:::

## Project solution

> [!PROJECT]
> Build `uptime`:
> 1. `uptime [CONFIG]` reads `sites.toml` (defaults plus `[[site]]` tables with `name`, `url`, optional `expect_status`, `contains` and `timeout_ms`) and reports clear errors for a missing file or bad TOML;
> 2. every site is checked concurrently, at most `--limit` at a time, with one timeout per site covering the whole request;
> 3. the table shows UP or DOWN, the status, the time and the reason, plus p50 and p95 of the sites that are up; `--json` prints the results as JSON;
> 4. exit codes: 0 all up, 1 something down, 2 error; `--watch SECONDS` repeats until Ctrl+C;
> 5. tests run against local servers and cover every outcome, and Clippy is clean.

:::hint
Get `check_site` right first with one local server, then `check_all`, then the table. Keep `main` small: an `async fn run(args) -> anyhow::Result<bool>` does the work and `main` maps it to an exit code.
:::

:::solution Project solution
`Cargo.toml` dependencies:

```toml
[dependencies]
anyhow = "1.0.105"
clap = { version = "4.6.10", features = ["derive"] }
reqwest = "0.13.5"
serde = { version = "1.0.230", features = ["derive"] }
serde_json = "1.0.157"
tokio = { version = "1.55.0", features = ["rt-multi-thread", "macros", "time", "signal", "net", "sync", "io-util"] }
toml = "1.2.3"
```

`src/lib.rs`:

```rust
//! uptime: check that websites are up, concurrently.

use std::sync::Arc;
use std::time::{Duration, Instant};

use serde::{Deserialize, Serialize};
use tokio::sync::Semaphore;
use tokio::task::JoinSet;

/// The whole `sites.toml` file.
#[derive(Debug, Deserialize)]
pub struct Config {
    #[serde(default)]
    pub defaults: Defaults,
    #[serde(rename = "site")]
    pub sites: Vec<Site>,
}

/// Settings every site gets unless it overrides them.
#[derive(Debug, Clone, Copy, Deserialize)]
#[serde(default)]
pub struct Defaults {
    pub timeout_ms: u64,
    pub expect_status: u16,
}

impl Default for Defaults {
    fn default() -> Self {
        Defaults {
            timeout_ms: 5000,
            expect_status: 200,
        }
    }
}

/// One `[[site]]` table.
#[derive(Debug, Clone, Deserialize)]
pub struct Site {
    pub name: String,
    pub url: String,
    pub expect_status: Option<u16>,
    /// Text that must appear in the page body.
    pub contains: Option<String>,
    pub timeout_ms: Option<u64>,
}

/// The result of checking one site.
#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Check {
    pub name: String,
    pub url: String,
    pub up: bool,
    pub status: Option<u16>,
    pub millis: u64,
    /// Why the site is down, when it is.
    pub problem: Option<String>,
}

/// Reads and checks a config file's text.
pub fn parse_config(text: &str) -> Result<Config, toml::de::Error> {
    toml::from_str(text)
}

/// One client for every request: it keeps a pool of connections and TLS sessions.
pub fn client() -> reqwest::Result<reqwest::Client> {
    reqwest::Client::builder()
        .user_agent(concat!("uptime/", env!("CARGO_PKG_VERSION")))
        .redirect(reqwest::redirect::Policy::limited(5))
        .build()
}

/// Checks one site: status, optional body text, and the time it took.
pub async fn check_site(client: &reqwest::Client, site: &Site, defaults: &Defaults) -> Check {
    let expect = site.expect_status.unwrap_or(defaults.expect_status);
    let timeout = Duration::from_millis(site.timeout_ms.unwrap_or(defaults.timeout_ms));
    let started = Instant::now();

    // The timeout covers the whole exchange: connecting, the response and reading the body.
    let outcome = tokio::time::timeout(timeout, async {
        let response = client.get(&site.url).send().await?;
        let status = response.status().as_u16();
        let body = match &site.contains {
            Some(_) => Some(response.text().await?),
            None => None,
        };
        Ok::<_, reqwest::Error>((status, body))
    })
    .await;

    let millis = started.elapsed().as_millis() as u64;
    let (status, problem) = match outcome {
        Err(_) => (
            None,
            Some(format!("no answer within {} ms", timeout.as_millis())),
        ),
        Ok(Err(e)) => (None, Some(describe(&e))),
        Ok(Ok((status, _))) if status != expect => (
            Some(status),
            Some(format!("status {status}, expected {expect}")),
        ),
        Ok(Ok((status, Some(body))))
            if !body.contains(site.contains.as_deref().unwrap_or_default()) =>
        {
            (
                Some(status),
                Some(format!(
                    "page doesn't contain {:?}",
                    site.contains.as_deref().unwrap_or_default()
                )),
            )
        }
        Ok(Ok((status, _))) => (Some(status), None),
    };
    Check {
        name: site.name.clone(),
        url: site.url.clone(),
        up: problem.is_none(),
        status,
        millis,
        problem,
    }
}

/// A short reason for a failed request.
fn describe(e: &reqwest::Error) -> String {
    if e.is_connect() {
        "can't connect".to_string()
    } else if e.is_redirect() {
        "too many redirects".to_string()
    } else if e.is_builder() {
        "bad URL".to_string()
    } else {
        "request failed".to_string()
    }
}

/// Checks every site, at most `limit` at a time. Results keep the config's order.
pub async fn check_all(client: &reqwest::Client, config: &Config, limit: usize) -> Vec<Check> {
    let permits = Arc::new(Semaphore::new(limit.max(1)));
    let mut tasks = JoinSet::new();
    for (i, site) in config.sites.iter().enumerate() {
        // Each task gets its own copies: a spawned task can't borrow from this function.
        let (client, site, permits) = (client.clone(), site.clone(), Arc::clone(&permits));
        let defaults = config.defaults; // Defaults is Copy
        tasks.spawn(async move {
            let _permit = permits
                .acquire_owned()
                .await
                .expect("semaphore is never closed");
            (i, check_site(&client, &site, &defaults).await)
        });
    }
    let mut results: Vec<(usize, Check)> = Vec::with_capacity(config.sites.len());
    while let Some(joined) = tasks.join_next().await {
        results.push(joined.expect("a check panicked"));
    }
    results.sort_by_key(|(i, _)| *i);
    results.into_iter().map(|(_, c)| c).collect()
}

/// The value below which `pct` percent of the samples fall (nearest-rank method).
pub fn percentile(sorted: &[u64], pct: f64) -> Option<u64> {
    if sorted.is_empty() {
        return None;
    }
    let rank = ((pct / 100.0) * sorted.len() as f64).ceil() as usize;
    Some(sorted[rank.clamp(1, sorted.len()) - 1])
}
```

`src/main.rs`:

```rust
use std::io::IsTerminal;
use std::path::PathBuf;
use std::process::ExitCode;
use std::time::Duration;

use anyhow::Context;
use clap::Parser;
use uptime::{Check, check_all, client, parse_config, percentile};

/// Check that websites are up and fast.
#[derive(Parser)]
#[command(version)]
struct Args {
    /// The sites file (TOML)
    #[arg(default_value = "sites.toml")]
    config: PathBuf,
    /// How many sites to check at once
    #[arg(short, long, default_value_t = 8)]
    limit: usize,
    /// Print JSON instead of a table
    #[arg(long)]
    json: bool,
    /// Check again every SECONDS until Ctrl+C
    #[arg(short, long, value_name = "SECONDS")]
    watch: Option<u64>,
}

fn print_table(checks: &[Check], colour: bool) {
    let (green, red, reset) = if colour {
        ("\x1b[32m", "\x1b[31m", "\x1b[0m")
    } else {
        ("", "", "")
    };
    for c in checks {
        let (mark, col) = if c.up { ("UP  ", green) } else { ("DOWN", red) };
        let status = c.status.map_or("---".to_string(), |s| s.to_string());
        let note = c.problem.as_deref().unwrap_or("");
        let line = format!(
            "{col}{mark}{reset}  {status}  {:>6} ms  {:<12} {note}",
            c.millis, c.name
        );
        println!("{}", line.trim_end());
    }
    let mut times: Vec<u64> = checks.iter().filter(|c| c.up).map(|c| c.millis).collect();
    times.sort_unstable();
    if let (Some(p50), Some(p95)) = (percentile(&times, 50.0), percentile(&times, 95.0)) {
        println!(
            "{} of {} up, p50 {p50} ms, p95 {p95} ms",
            times.len(),
            checks.len()
        );
    } else {
        println!("0 of {} up", checks.len());
    }
}

async fn run(args: Args) -> anyhow::Result<bool> {
    let text = std::fs::read_to_string(&args.config)
        .with_context(|| format!("reading {}", args.config.display()))?;
    let config = parse_config(&text).with_context(|| format!("in {}", args.config.display()))?;
    let client = client()?;
    let colour = std::io::stdout().is_terminal() && std::env::var_os("NO_COLOR").is_none();

    let Some(seconds) = args.watch else {
        let checks = check_all(&client, &config, args.limit).await;
        if args.json {
            println!("{}", serde_json::to_string_pretty(&checks)?);
        } else {
            print_table(&checks, colour);
        }
        return Ok(checks.iter().all(|c| c.up));
    };

    let mut ticker = tokio::time::interval(Duration::from_secs(seconds.max(1)));
    loop {
        tokio::select! {
            _ = ticker.tick() => {
                let checks = check_all(&client, &config, args.limit).await;
                print_table(&checks, colour);
                println!();
            }
            _ = tokio::signal::ctrl_c() => {
                eprintln!("stopped");
                return Ok(true);
            }
        }
    }
}

#[tokio::main]
async fn main() -> ExitCode {
    match run(Args::parse()).await {
        Ok(true) => ExitCode::SUCCESS,
        Ok(false) => ExitCode::FAILURE, // at least one site is down
        Err(e) => {
            eprintln!("uptime: {e:#}");
            ExitCode::from(2)
        }
    }
}
```

`tests/checks.rs`:

```rust
//! Tests against tiny HTTP servers started on 127.0.0.1, so they need no internet.

use std::time::Duration;

use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::TcpListener;
use uptime::{Config, check_all, client, parse_config, percentile};

/// Starts a server that answers every request with `status` and `body`,
/// or never answers when `delay` is long. Returns its base URL.
async fn serve(status: u16, body: &'static str, delay: Duration) -> String {
    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
    let url = format!("http://{}", listener.local_addr().unwrap());
    tokio::spawn(async move {
        loop {
            let Ok((mut sock, _)) = listener.accept().await else {
                return;
            };
            tokio::spawn(async move {
                let mut buf = [0u8; 1024];
                let _ = sock.read(&mut buf).await; // the request; we don't need it
                tokio::time::sleep(delay).await;
                let reply = format!(
                    "HTTP/1.1 {status} X\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
                    body.len()
                );
                let _ = sock.write_all(reply.as_bytes()).await;
            });
        }
    });
    url
}

fn config(sites: &str) -> Config {
    parse_config(&format!("[defaults]\ntimeout_ms = 500\n{sites}")).unwrap()
}

#[tokio::test]
async fn up_down_and_slow_sites() {
    let ok = serve(200, "<h1>Welcome home</h1>", Duration::ZERO).await;
    let missing = serve(404, "not here", Duration::ZERO).await;
    let slow = serve(200, "late", Duration::from_secs(5)).await;
    // A port that was free a moment ago: connecting is refused.
    let refused = {
        let l = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        format!("http://{}", l.local_addr().unwrap())
    };
    let cfg = config(&format!(
        r#"
        [[site]]
        name = "home"
        url = "{ok}"
        contains = "Welcome"

        [[site]]
        name = "wrong-text"
        url = "{ok}"
        contains = "Goodbye"

        [[site]]
        name = "missing"
        url = "{missing}/page"

        [[site]]
        name = "expected-404"
        url = "{missing}/gone"
        expect_status = 404

        [[site]]
        name = "slow"
        url = "{slow}"

        [[site]]
        name = "refused"
        url = "{refused}"
        "#
    ));
    let checks = check_all(&client().unwrap(), &cfg, 3).await;
    let names: Vec<&str> = checks.iter().map(|c| c.name.as_str()).collect();
    assert_eq!(
        names,
        [
            "home",
            "wrong-text",
            "missing",
            "expected-404",
            "slow",
            "refused"
        ],
        "config order kept"
    );

    let up: Vec<bool> = checks.iter().map(|c| c.up).collect();
    assert_eq!(up, [true, false, false, true, false, false]);
    assert_eq!(
        checks[1].problem.as_deref(),
        Some("page doesn't contain \"Goodbye\"")
    );
    assert_eq!(
        checks[2].problem.as_deref(),
        Some("status 404, expected 200")
    );
    assert_eq!(
        checks[4].problem.as_deref(),
        Some("no answer within 500 ms")
    );
    assert_eq!(checks[5].problem.as_deref(), Some("can't connect"));
    assert!(
        checks[4].millis >= 500 && checks[4].millis < 2000,
        "the timeout cut the slow site short"
    );
}

#[test]
fn config_errors_name_the_problem() {
    let err = parse_config("[[site]]\nname = \"x\"\n").unwrap_err();
    assert!(err.to_string().contains("missing field `url`"), "{err}");
    let cfg = parse_config("[[site]]\nname = \"x\"\nurl = \"http://a\"\n").unwrap();
    assert_eq!(
        (cfg.defaults.timeout_ms, cfg.defaults.expect_status),
        (5000, 200)
    );
}

#[test]
fn percentiles_use_nearest_rank() {
    let times = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100];
    assert_eq!(percentile(&times, 50.0), Some(50));
    assert_eq!(percentile(&times, 95.0), Some(100));
    assert_eq!(percentile(&[7], 99.0), Some(7));
    assert_eq!(percentile(&[], 50.0), None);
}
```

```bash
cargo test
cargo run --release -- sites.toml
cargo run --release -- sites.toml --watch 60
```
:::

> [!CHALLENGE]
> Make watch mode remember: keep the last 100 response times per site in a `VecDeque`, show each site's p95 over that window, and print a line only when a site **changes** state (UP to DOWN or back), with the time it happened. That is the core of every uptime service.

## Quick reference

| Need | Use |
|---|---|
| An async main | `#[tokio::main] async fn main()` |
| An async test | `#[tokio::test] async fn name()` |
| Run two futures together | `tokio::join!(a, b)` |
| Spawn many and collect | `JoinSet::new()`, `spawn`, `join_next().await` |
| Limit concurrency | `Arc<Semaphore>`, `acquire_owned().await` per task |
| Time limit on anything | `tokio::time::timeout(dur, future).await` |
| HTTP GET | `client.get(url).send().await?`, `.status()`, `.text().await?` |
| One client for all requests | `reqwest::Client::builder()...build()?`, then `clone()` |
| Repeat on a schedule | `tokio::time::interval(dur)`, `.tick().await` |
| Wait for the first of several | `tokio::select! { _ = a => ..., _ = b => ... }` |
| Ctrl+C | `tokio::signal::ctrl_c().await` |
| TOML to structs | `toml::from_str::<Config>(&text)` with `#[derive(Deserialize)]` |

## Self-check

**Q1.** What does calling `check_site(&client, &site, &defaults)` do if you never `.await` it?

:::answer
Nothing. It creates a future and drops it; no request is sent. Rust's futures are lazy, and the compiler warns: "unused implementer of `Future` that must be used".
:::

**Q2.** With `--limit 3` and ten sites that each take one second, about how long does `check_all` take?

:::answer
About four seconds: three run at a time, so the ten sites go in four rounds (3, 3, 3, 1). Without the semaphore it would be about one second, at the cost of ten requests at once.
:::

**Q3.** Why report p95 instead of the average response time?

:::answer
A few very slow answers drag an average up (or a lot of fast ones hide them), so it describes no real request. p95 says "95% of checks were at least this fast", which shows the slow experiences that users actually notice, while p50 shows the typical one.
:::
