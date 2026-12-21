---
title: tokio and reqwest
group: Crates
summary: Make HTTP requests with reqwest (JSON, headers, timeouts, errors, many requests at once with a limit), and the tokio pieces you need around it.
---
```toml
[dependencies]
tokio = { version = "1", features = ["full"] }
reqwest = { version = "0.13", features = ["json", "query", "form"] }
serde = { version = "1", features = ["derive"] }
```

Since reqwest 0.13, `.json()`, `.query()` and `.form()` each need their feature switched on, as above.

## A GET request with JSON

```rust
use serde::Deserialize;

#[derive(Debug, Deserialize)]
struct CrateInfo {
    name: String,
    max_stable_version: String,
    downloads: u64,
}

#[derive(Debug, Deserialize)]
struct Response {
    #[serde(rename = "crate")]
    info: CrateInfo, // the JSON looks like {"crate": {"name": …}, …}; other fields are ignored
}

#[tokio::main]
async fn main() -> Result<(), reqwest::Error> {
    let client = reqwest::Client::builder()
        .user_agent("sparkquill-example/1.0")      // crates.io (and GitHub) require a user agent
        .timeout(std::time::Duration::from_secs(10))
        .build()?;

    let resp: Response = client
        .get("https://crates.io/api/v1/crates/serde")
        .send()
        .await?
        .error_for_status()?                         // turn 4xx/5xx into an Err
        .json()
        .await?;
    let c = resp.info;
    println!("{} {} has {} downloads", c.name, c.max_stable_version, c.downloads);
    Ok(())
}
```

```text
serde 1.0.230 has 1976288445 downloads
```

> [!TIP]
> Make **one** `Client` and reuse it (clone it freely: it's an `Arc` inside). It keeps a connection pool, so later requests to the same host skip the TCP and TLS handshake.

## Sending data

```rust
use serde::Serialize;

#[derive(Serialize)]
struct NewNote<'a> { title: &'a str, body: &'a str }

async fn post(client: &reqwest::Client, token: &str) -> Result<u16, reqwest::Error> {
    let resp = client
        .post("https://httpbin.org/post")
        .bearer_auth(token)                              // Authorization: Bearer …
        .header("X-Request-Id", "42")
        .query(&[("draft", "true")])                     // ?draft=true
        .json(&NewNote { title: "hi", body: "from Rust" }) // JSON body and Content-Type
        .send()
        .await?;
    Ok(resp.status().as_u16())
}
```

| Builder method | Sets |
|---|---|
| `.query(&[("k", "v")])` | query string (feature `query`) |
| `.header(name, value)` | one header |
| `.bearer_auth(t)` / `.basic_auth(u, Some(p))` | the `Authorization` header |
| `.json(&value)` | a JSON body |
| `.form(&[("k", "v")])` | a form body (feature `form`) |
| `.body(bytes)` | a raw body |
| `.timeout(d)` | a timeout for this request |

| Response method | Gives |
|---|---|
| `.status()` | `StatusCode` (`.is_success()`, `.as_u16()`) |
| `.headers()` | the headers |
| `.error_for_status()` | `Err` on 4xx/5xx |
| `.text().await` / `.bytes().await` | the body |
| `.json::<T>().await` | the body parsed with serde |

## Many requests, at most N at a time

```rust
use std::sync::Arc;
use tokio::sync::Semaphore;
use tokio::task::JoinSet;

async fn check_all(urls: Vec<String>) -> Vec<(String, Result<u16, String>)> {
    let client = reqwest::Client::new();
    let limit = Arc::new(Semaphore::new(4));          // at most 4 in flight
    let mut set = JoinSet::new();
    for url in urls {
        let (client, limit) = (client.clone(), Arc::clone(&limit));
        set.spawn(async move {
            let _permit = limit.acquire_owned().await.expect("semaphore open");
            let result = client.head(&url).send().await
                .map(|r| r.status().as_u16())
                .map_err(|e| e.to_string());
            (url, result)
        });
    }
    let mut out = Vec::new();
    while let Some(done) = set.join_next().await {
        out.push(done.expect("task panicked"));
    }
    out.sort();
    out
}
```

## Errors

A `reqwest::Error` can tell you what kind of failure it was:

```rust
fn explain(e: &reqwest::Error) -> &'static str {
    if e.is_timeout() { "timed out" }
    else if e.is_connect() { "couldn't connect" }
    else if e.is_status() { "the server returned an error status" }
    else if e.is_decode() { "the body wasn't the JSON we expected" }
    else { "other error" }
}
```

## Without async

For a small script, reqwest has a blocking client (feature `blocking`): `reqwest::blocking::get(url)?.text()?`. Don't call it from inside async code.

See [async](/rust-reference/async) for `join!`, `select!` and timeouts.
