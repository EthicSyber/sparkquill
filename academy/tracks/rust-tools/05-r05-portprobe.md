---
title: "R5: portprobe, a TCP port checker"
group: "Part 2: Real-world tools"
summary: Build portprobe, which checks which TCP ports are open on your own machines, and learn std::net, connection timeouts, a worker pool with threads and channels, Mutex, scoped threads, and why Rust rules out data races.
labs: [linux-incident-triage]
---
## What you'll build

`portprobe` connects to a range of TCP ports on one host and reports which ones are listening. It's the first question in any network check: "what is this machine exposing?"

```text
$ portprobe 127.0.0.1 -p 1-10000
127.0.0.1 (127.0.0.1): 10000 ports in 24.7ms
 2024/tcp  open
 6379/tcp  open      redis
 8080/tcp  open      http-alt
3 open
$ portprobe localhost -p 22,80,6379,8080 --all
localhost (127.0.0.1): 4 ports in 236.8µs
   22/tcp  closed    ssh
   80/tcp  closed    http
 6379/tcp  open      redis
 8080/tcp  open      http-alt
2 open
$ portprobe 8.8.8.8 -p 53
portprobe: 8.8.8.8 is not a private or loopback address.
Only scan machines you own or have written permission to test; then add --i-own-this.
```

Ten thousand ports take a fraction of a second on your own machine because 64 threads work through them at once.

> [!WARNING]
> Scanning machines you don't own or have written permission to test can break the law and the terms of your internet provider or cloud host. `portprobe` refuses public addresses unless you say `--i-own-this`. Practise on your own computer, your home lab, or a lab VM.

## What you'll learn

- `std::net`: `IpAddr`, `SocketAddr`, `TcpStream::connect_timeout` and `ToSocketAddrs`
- Open, closed and filtered ports, and how to tell them apart from an `io::Error`
- Parsing `22,80,8000-8100` into ports, with a `thiserror` error type
- A **worker pool**: jobs in one channel, results back on another
- Sharing a `Receiver` with a `Mutex`, and `thread::scope` so threads can borrow
- Why the compiler rejects a data race, and what `Send` and `Sync` mean
- Testing network code against a listener you start yourself

## Step 1: set up

```bash
cargo new portprobe
cd portprobe
cargo add clap -F derive
cargo add thiserror
```

Put the logic in `src/lib.rs` and keep `src/main.rs` for arguments and printing, as in the earlier modules.

## Step 2: one connection

`TcpStream::connect_timeout` tries the TCP handshake and gives up after the timeout. The result tells you the port's state:

| Result | Means | State |
|---|---|---|
| `Ok(stream)` | the handshake completed: a program is listening | **open** |
| `Err` with kind `ConnectionRefused` | the host answered with a reset: nothing listening | **closed** |
| `Err` with kind `TimedOut` (or another error) | no answer: a firewall probably dropped the packets | **filtered** |

```rust
use std::io;
use std::net::{SocketAddr, TcpStream};
use std::time::Duration;

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum PortState {
    Open,
    Closed,
    Filtered,
}

pub fn classify(err: &io::Error) -> PortState {
    match err.kind() {
        io::ErrorKind::ConnectionRefused => PortState::Closed,
        _ => PortState::Filtered,
    }
}

pub fn probe(addr: SocketAddr, timeout: Duration) -> PortState {
    match TcpStream::connect_timeout(&addr, timeout) {
        Ok(_stream) => PortState::Open, // dropped right away: the connection closes
        Err(e) => classify(&e),
    }
}

let addr: SocketAddr = "127.0.0.1:9".parse()?;
println!("{:?}", probe(addr, Duration::from_millis(300)));
```

`_stream` is dropped at the end of the match arm, which closes the connection; Rust's `Drop` does that clean-up for you, so there's no close call to forget. Deriving `PartialOrd` and `Ord` lets results be sorted later.

> [!NOTE]
> A full handshake is what `nmap -sT` (a "connect scan") does. Tools like nmap's default SYN scan send raw packets instead and need root; a connect scan needs no privileges, which makes it the right tool for checking your own services.

## Step 3: port lists

Users type `22,80,443` or `1-1024` or both. Parse into a sorted `Vec<u16>` with no duplicates, and describe every problem precisely:

```rust
// src/lib.rs (excerpt)
#[derive(Debug, thiserror::Error, PartialEq)]
pub enum PortsError {
    #[error("empty port list")]
    Empty,
    #[error("`{0}` is not a port number (1-65535)")]
    BadPort(String),
    #[error("range `{0}` runs backwards")]
    Backwards(String),
}

pub fn parse_ports(spec: &str) -> Result<Vec<u16>, PortsError> {
    let mut ports = Vec::new();
    for part in spec.split(',').map(str::trim).filter(|p| !p.is_empty()) {
        match part.split_once('-') {
            Some((lo, hi)) => {
                let (lo, hi) = (port(lo)?, port(hi)?);
                if lo > hi {
                    return Err(PortsError::Backwards(part.to_string()));
                }
                ports.extend(lo..=hi);
            }
            None => ports.push(port(part)?),
        }
    }
    // ...
}
```

`u16` holds 0 to 65535, so `"70000".parse::<u16>()` already fails; the helper `port` also rejects 0, which isn't a usable port. `lo..=hi` is an inclusive range, and `extend` adds every value from it.

## Step 4: is the target yours?

A tool that can scan the internet should make the safe thing easy. `IpAddr` has methods for the address classes:

```rust
use std::net::IpAddr;

fn is_private(ip: IpAddr) -> bool {
    match ip {
        IpAddr::V4(v4) => v4.is_loopback() || v4.is_private() || v4.is_link_local(),
        IpAddr::V6(v6) => v6.is_loopback() || v6.is_unique_local() || v6.is_unicast_link_local(),
    }
}

for text in ["192.168.1.10", "8.8.8.8", "fd12::1"] {
    let ip: IpAddr = text.parse()?;
    println!("{text:<14} {}", is_private(ip));
}
```

```text
192.168.1.10   true
8.8.8.8        false
fd12::1        true
```

`is_private` covers 10.0.0.0/8, 172.16.0.0/12 and 192.168.0.0/16; for IPv6, `is_unique_local` is fc00::/7 (the IPv6 private range) and `is_unicast_link_local` is fe80::/10 (both stable since Rust 1.84). To turn a host name into an address, `(name, 0).to_socket_addrs()` uses the system resolver (the `0` is a placeholder port).

## Step 5: a worker pool

Checking ports one after another wastes time waiting. Instead, start N threads, put every port in a **job channel**, and have each worker take the next port, probe it, and send the result back on a **result channel**:

```text
            jobs (mpsc)                 results (mpsc)
ports ───►  [22, 80, 443, ...]  ──►  worker 1  ──►
                                ──►  worker 2  ──►  [(22, Closed), (80, Open), ...]  ──► sort, print
                                ──►  worker N  ──►
```

An `mpsc::Receiver` has a single owner ("multi-producer, single-consumer"), so N workers can't each hold it. Wrap it in a `Mutex`: whoever holds the lock takes the next job.

```rust
// src/lib.rs (excerpt)
pub fn scan(ip: IpAddr, ports: &[u16], workers: usize, timeout: Duration) -> Vec<(u16, PortState)> {
    let (job_tx, job_rx) = mpsc::channel::<u16>();
    let (result_tx, result_rx) = mpsc::channel::<(u16, PortState)>();
    for &p in ports {
        job_tx.send(p).expect("the receiver is still alive");
    }
    drop(job_tx); // no more jobs: recv() fails once the queue is empty

    let jobs = Mutex::new(job_rx);
    thread::scope(|s| {
        for _ in 0..workers.clamp(1, ports.len().max(1)) {
            let result_tx = result_tx.clone();
            let jobs = &jobs;
            s.spawn(move || {
                loop {
                    let next = jobs.lock().expect("a worker panicked").recv();
                    let Ok(port) = next else { break };
                    let state = probe(SocketAddr::new(ip, port), timeout);
                    if result_tx.send((port, state)).is_err() {
                        break;
                    }
                }
            });
        }
    });
    drop(result_tx);
    let mut results: Vec<_> = result_rx.into_iter().collect();
    results.sort_unstable();
    results
}
```

The details that make it work:

- **Dropping senders ends loops.** `recv()` returns `Err` once the queue is empty **and** every sender is gone, which is how workers know to stop. The same rule ends `result_rx.into_iter()`: each worker drops its clone when it finishes, and `drop(result_tx)` drops the original.
- **The lock is short.** `jobs.lock()...recv()` is one statement, so the `MutexGuard` is dropped at its end, before the slow `probe`. Holding the lock during the probe would make the workers take turns and lose all the parallelism.
- **`thread::scope`** waits for every spawned thread before it returns, so the threads may **borrow** `jobs` from the stack. With plain `thread::spawn`, threads can outlive the function, so you'd need `Arc<Mutex<Receiver<u16>>>` and a clone per thread.
- **`workers.clamp(1, ...)`** never starts more threads than ports, and always at least one.

See [concurrency](/rust-reference/concurrency) for channels, `Mutex` and `Arc` in depth.

## Step 6: the data race that can't happen

Try to count open ports in a shared variable from every worker:

```rust
// does not compile
let mut open = 0;
std::thread::scope(|s| {
    for _ in 0..4 {
        s.spawn(|| {
            open += 1;
        });
    }
});
```

The compiler refuses: four closures would each need a mutable borrow of `open` at the same time, and only one mutable borrow may exist. In C this compiles, and the threads race (two of them read 5, both write 6, one increment is lost). The fixes are the same tools you just used: send results over a channel, or share an `AtomicUsize` or a `Mutex<usize>`.

Two marker traits carry these rules across threads. A type is **`Send`** if it can move to another thread, and **`Sync`** if `&T` can be shared between threads. `Mutex<T>` is `Sync`, so `&Mutex` can go to every worker; `Rc` and `RefCell` aren't, and the compiler won't let them cross. You never implement these by hand in normal code.

## Step 7: the command line and output

`main` parses arguments with clap, resolves the target, refuses public addresses without `--i-own-this`, runs `scan`, and prints each open port (or every port with `--all`) with a likely service name from a `match` on well-known ports. Exit code 2 means bad input, like the earlier tools. `{:.1?}` formats a `Duration` to one decimal (`24.7ms`).

## Step 8: test with a real listener

Network tests are reliable when they start their own server. Binding to port `0` asks the operating system for any free port:

```rust
// src/lib.rs (excerpt)
#[test]
fn finds_a_listening_port() {
    let open = TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap();
    let open_port = open.local_addr().unwrap().port();
    // Bind and drop another listener to get a port that is almost certainly closed.
    let closed_port = TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap().local_addr().unwrap().port();

    let results = scan(IpAddr::V4(Ipv4Addr::LOCALHOST), &[open_port, closed_port], 4, Duration::from_millis(500));
    assert!(results.contains(&(open_port, PortState::Open)));
    assert!(results.contains(&(closed_port, PortState::Closed)));
}
```

The listener never calls `accept`, but the operating system completes the handshake anyway (into its backlog), so the port counts as open. Filtered ports are hard to produce on demand, so `classify` gets its own unit test with a made-up `io::Error`.

## Practice

**1.** Add `--json` that prints the open ports as a JSON array of objects (`[{"port": 22, "service": "ssh"}]`).

:::hint
`cargo add serde -F derive` and `cargo add serde_json`, a `#[derive(Serialize)] struct Found { port: u16, service: Option<&'static str> }`, then `serde_json::to_string_pretty(&found)`.
:::

**2.** Why does this version run no faster than a plain loop over the ports?

```rust
// src/lib.rs (excerpt)
let guard = jobs.lock().unwrap();
while let Ok(port) = guard.recv() {
    let state = probe(SocketAddr::new(ip, port), timeout);
    result_tx.send((port, state)).unwrap();
}
```

:::answer
The first worker locks the queue and keeps the guard for the whole loop, so it does every job while the other workers wait on the lock. Lock, take one job, and release (one statement, as in the project) before the slow probe.
:::

**3.** Replace the channel of jobs with a shared `AtomicUsize` index into the `ports` slice. Which is simpler?

:::solution
```rust
// src/lib.rs (excerpt)
use std::sync::atomic::{AtomicUsize, Ordering};

let next = AtomicUsize::new(0);
thread::scope(|s| {
    for _ in 0..workers {
        let (next, result_tx) = (&next, result_tx.clone());
        s.spawn(move || {
            loop {
                let i = next.fetch_add(1, Ordering::Relaxed); // each worker gets a unique index
                let Some(&port) = ports.get(i) else { break };
                let state = probe(SocketAddr::new(ip, port), timeout);
                let _ = result_tx.send((port, state));
            }
        });
    }
});
```

For a fixed list known in advance, the atomic index is simpler and has no lock. The channel version wins when jobs arrive over time, or come from somewhere else (another thread, a file being read).
:::

## Project solution

> [!PROJECT]
> Build `portprobe`:
> 1. `portprobe TARGET [-p PORTS] [-w WORKERS] [-t TIMEOUT_MS] [--all]` resolves the target and checks every port with a pool of worker threads;
> 2. ports accept lists and ranges, with clear errors for bad, zero, out-of-range or backwards values;
> 3. results are sorted by port, show open ports with service names, and with `--all` closed and filtered ones too;
> 4. public addresses are refused unless `--i-own-this` is given; bad input exits with code 2;
> 5. tests cover parsing, the address check, error classification and a scan of a real local listener; `cargo clippy --all-targets -- -D warnings` is clean.

:::hint
Write and test `parse_ports` and `is_private` first: they're pure functions. Then `probe`, then `scan` with the listener test, and `main` last.
:::

:::solution Project solution
`Cargo.toml` dependencies:

```toml
[dependencies]
clap = { version = "4.6.10", features = ["derive"] }
thiserror = "2.0.21"
```

`src/lib.rs`, with its tests:

```rust
//! portprobe: check which TCP ports are open on machines you own.

use std::io;
use std::net::{IpAddr, SocketAddr, TcpStream};
use std::sync::Mutex;
use std::sync::mpsc;
use std::thread;
use std::time::Duration;

/// What a connection attempt to one port told us.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum PortState {
    /// The handshake completed: something is listening.
    Open,
    /// The host answered with a reset ("connection refused").
    Closed,
    /// No answer before the timeout: a firewall probably dropped the packets.
    Filtered,
}

/// Problems with a `--ports` list.
#[derive(Debug, thiserror::Error, PartialEq)]
pub enum PortsError {
    #[error("empty port list")]
    Empty,
    #[error("`{0}` is not a port number (1-65535)")]
    BadPort(String),
    #[error("range `{0}` runs backwards")]
    Backwards(String),
}

/// Parses `22,80,8000-8100` into sorted, unique ports.
pub fn parse_ports(spec: &str) -> Result<Vec<u16>, PortsError> {
    let mut ports = Vec::new();
    for part in spec.split(',').map(str::trim).filter(|p| !p.is_empty()) {
        match part.split_once('-') {
            Some((lo, hi)) => {
                let (lo, hi) = (port(lo)?, port(hi)?);
                if lo > hi {
                    return Err(PortsError::Backwards(part.to_string()));
                }
                ports.extend(lo..=hi);
            }
            None => ports.push(port(part)?),
        }
    }
    if ports.is_empty() {
        return Err(PortsError::Empty);
    }
    ports.sort_unstable();
    ports.dedup();
    Ok(ports)
}

fn port(text: &str) -> Result<u16, PortsError> {
    match text.trim().parse::<u16>() {
        Ok(p) if p > 0 => Ok(p),
        _ => Err(PortsError::BadPort(text.trim().to_string())),
    }
}

/// True for loopback, private (RFC 1918), link-local and IPv6 unique-local addresses:
/// the networks you are most likely to own.
pub fn is_private(ip: IpAddr) -> bool {
    match ip {
        IpAddr::V4(v4) => v4.is_loopback() || v4.is_private() || v4.is_link_local(),
        IpAddr::V6(v6) => v6.is_loopback() || v6.is_unique_local() || v6.is_unicast_link_local(),
    }
}

/// Turns a failed connect into a port state.
pub fn classify(err: &io::Error) -> PortState {
    match err.kind() {
        io::ErrorKind::ConnectionRefused => PortState::Closed,
        _ => PortState::Filtered, // timed out, unreachable, or dropped
    }
}

/// Tries one TCP connection.
pub fn probe(addr: SocketAddr, timeout: Duration) -> PortState {
    match TcpStream::connect_timeout(&addr, timeout) {
        Ok(_stream) => PortState::Open, // dropping the stream closes the connection
        Err(e) => classify(&e),
    }
}

/// Probes every port on `ip` with `workers` threads. Results come back sorted by port.
pub fn scan(ip: IpAddr, ports: &[u16], workers: usize, timeout: Duration) -> Vec<(u16, PortState)> {
    let (job_tx, job_rx) = mpsc::channel::<u16>();
    let (result_tx, result_rx) = mpsc::channel::<(u16, PortState)>();
    for &p in ports {
        job_tx.send(p).expect("the receiver is still alive");
    }
    drop(job_tx); // no more jobs: workers stop when the queue is empty

    // A Receiver can't be shared between threads on its own, so the workers take turns through a Mutex.
    let jobs = Mutex::new(job_rx);
    thread::scope(|s| {
        for _ in 0..workers.clamp(1, ports.len().max(1)) {
            let result_tx = result_tx.clone();
            let jobs = &jobs;
            s.spawn(move || {
                loop {
                    // The lock is released at the end of this statement, before the slow probe.
                    let next = jobs.lock().expect("a worker panicked").recv();
                    let Ok(port) = next else { break };
                    let state = probe(SocketAddr::new(ip, port), timeout);
                    if result_tx.send((port, state)).is_err() {
                        break;
                    }
                }
            });
        }
    });
    drop(result_tx); // the workers' clones are gone too, so the iterator below ends
    let mut results: Vec<_> = result_rx.into_iter().collect();
    results.sort_unstable();
    results
}

/// A well-known service name for common ports.
pub fn service_name(port: u16) -> Option<&'static str> {
    Some(match port {
        21 => "ftp",
        22 => "ssh",
        23 => "telnet",
        25 => "smtp",
        53 => "dns",
        80 => "http",
        110 => "pop3",
        143 => "imap",
        443 => "https",
        445 => "smb",
        993 => "imaps",
        995 => "pop3s",
        1433 => "mssql",
        3306 => "mysql",
        3389 => "rdp",
        5432 => "postgres",
        5900 => "vnc",
        6379 => "redis",
        8080 => "http-alt",
        8443 => "https-alt",
        9200 => "elasticsearch",
        27017 => "mongodb",
        _ => return None,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::net::{Ipv4Addr, TcpListener};

    #[test]
    fn parses_lists_and_ranges() {
        assert_eq!(parse_ports("80,22, 443").unwrap(), vec![22, 80, 443]);
        assert_eq!(
            parse_ports("8000-8003,8001").unwrap(),
            vec![8000, 8001, 8002, 8003]
        );
        assert_eq!(parse_ports("65535").unwrap(), vec![65535]);
    }

    #[test]
    fn rejects_bad_ports() {
        assert_eq!(parse_ports(""), Err(PortsError::Empty));
        assert_eq!(parse_ports("0"), Err(PortsError::BadPort("0".into())));
        assert_eq!(
            parse_ports("70000"),
            Err(PortsError::BadPort("70000".into()))
        );
        assert_eq!(parse_ports("ssh"), Err(PortsError::BadPort("ssh".into())));
        assert_eq!(
            parse_ports("90-80"),
            Err(PortsError::Backwards("90-80".into()))
        );
    }

    #[test]
    fn knows_private_ranges() {
        for ok in [
            "127.0.0.1",
            "10.1.2.3",
            "172.16.0.9",
            "192.168.1.10",
            "169.254.1.1",
            "::1",
            "fd12::1",
            "fe80::1",
        ] {
            assert!(is_private(ok.parse().unwrap()), "{ok}");
        }
        for no in ["8.8.8.8", "172.32.0.1", "2001:4860::8888"] {
            assert!(!is_private(no.parse().unwrap()), "{no}");
        }
    }

    #[test]
    fn refused_is_closed_and_timeout_is_filtered() {
        assert_eq!(
            classify(&io::Error::from(io::ErrorKind::ConnectionRefused)),
            PortState::Closed
        );
        assert_eq!(
            classify(&io::Error::from(io::ErrorKind::TimedOut)),
            PortState::Filtered
        );
    }

    #[test]
    fn finds_a_listening_port() {
        let open = TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap();
        let open_port = open.local_addr().unwrap().port();
        // Bind and drop another listener to get a port that is almost certainly closed.
        let closed_port = TcpListener::bind((Ipv4Addr::LOCALHOST, 0))
            .unwrap()
            .local_addr()
            .unwrap()
            .port();

        let results = scan(
            IpAddr::V4(Ipv4Addr::LOCALHOST),
            &[open_port, closed_port],
            4,
            Duration::from_millis(500),
        );
        assert!(results.contains(&(open_port, PortState::Open)));
        assert!(results.contains(&(closed_port, PortState::Closed)));
        assert!(
            results.windows(2).all(|w| w[0].0 < w[1].0),
            "sorted by port"
        );
    }
}
```

`src/main.rs`:

```rust
use std::net::{IpAddr, ToSocketAddrs};
use std::process::ExitCode;
use std::time::{Duration, Instant};

use clap::Parser;
use portprobe::{PortState, is_private, parse_ports, scan, service_name};

/// Check which TCP ports are open on a machine you own.
#[derive(Parser)]
#[command(version)]
struct Args {
    /// Host name or IP address to check
    target: String,
    /// Ports to check, such as 22,80,443 or 1-1024
    #[arg(short, long, default_value = "1-1024")]
    ports: String,
    /// How many connections to try at once
    #[arg(short, long, default_value_t = 64)]
    workers: usize,
    /// Milliseconds to wait for each connection
    #[arg(short, long, default_value_t = 500)]
    timeout_ms: u64,
    /// Also list closed and filtered ports
    #[arg(short, long)]
    all: bool,
    /// Allow a target outside private and loopback networks (only with permission!)
    #[arg(long)]
    i_own_this: bool,
}

fn resolve(target: &str) -> Option<IpAddr> {
    // ToSocketAddrs needs a port; we only want the address.
    (target, 0).to_socket_addrs().ok()?.next().map(|a| a.ip())
}

fn main() -> ExitCode {
    let args = Args::parse();
    let ports = match parse_ports(&args.ports) {
        Ok(p) => p,
        Err(e) => {
            eprintln!("portprobe: {e}");
            return ExitCode::from(2);
        }
    };
    let Some(ip) = resolve(&args.target) else {
        eprintln!("portprobe: can't resolve {}", args.target);
        return ExitCode::from(2);
    };
    if !is_private(ip) && !args.i_own_this {
        eprintln!("portprobe: {ip} is not a private or loopback address.");
        eprintln!(
            "Only scan machines you own or have written permission to test; then add --i-own-this."
        );
        return ExitCode::from(2);
    }

    let started = Instant::now();
    let results = scan(
        ip,
        &ports,
        args.workers,
        Duration::from_millis(args.timeout_ms),
    );
    let open = results
        .iter()
        .filter(|(_, s)| *s == PortState::Open)
        .count();

    println!(
        "{} ({ip}): {} ports in {:.1?}",
        args.target,
        ports.len(),
        started.elapsed()
    );
    for (port, state) in &results {
        if *state == PortState::Open || args.all {
            let service = service_name(*port).unwrap_or("");
            println!(
                "{port:>5}/tcp  {:<9} {service}",
                format!("{state:?}").to_lowercase()
            );
        }
    }
    println!("{open} open");
    ExitCode::SUCCESS
}
```

```bash
cargo test
cargo run --release -- 127.0.0.1 -p 1-10000
cargo install --path .
```
:::

> [!CHALLENGE]
> Grab **banners**: after connecting to an open port, wait up to 300 ms for the service to speak first (SSH, SMTP and FTP do) with `stream.set_read_timeout` and `read`, and print the first line, such as `SSH-2.0-OpenSSH_9.6`. Then compare your tool with `nmap -sT -p 1-1024 127.0.0.1` on your own machine.

## Quick reference

| Need | Use |
|---|---|
| Connect with a timeout | `TcpStream::connect_timeout(&addr, Duration::from_millis(300))` |
| Address plus port | `SocketAddr::new(ip, port)` |
| Name to address | `(name, 0).to_socket_addrs()?.next()` |
| Kind of I/O error | `err.kind() == io::ErrorKind::ConnectionRefused` |
| Address classes | `v4.is_private()`, `is_loopback()`, `is_link_local()` |
| A channel | `let (tx, rx) = mpsc::channel();`, `tx.clone()` per producer |
| Many consumers of one channel | `Mutex<Receiver<T>>`, lock only to `recv()` |
| Threads that borrow | `thread::scope(\|s\| { s.spawn(...); })` |
| Threads that outlive the function | `thread::spawn` with `Arc` clones |
| Shared counter | `AtomicUsize::fetch_add(1, Ordering::Relaxed)` |
| Any free port for a test | `TcpListener::bind(("127.0.0.1", 0))` |

## Self-check

**Q1.** How does a worker know there are no more jobs?

:::answer
`recv()` returns `Err` once the channel is empty and every `Sender` has been dropped. `scan` sends all ports and then drops `job_tx`, so each worker's next `recv()` after the queue empties fails and the loop breaks.
:::

**Q2.** Why can the workers use `&jobs` here, when `thread::spawn` would need an `Arc`?

:::answer
`thread::scope` guarantees every thread it spawns has finished before `scope` returns, so a borrow of a local variable lives long enough. `thread::spawn` threads may run after the function returns, so they need data they own, such as an `Arc` clone.
:::

**Q3.** A port reports "filtered" on your home network. What are two possible causes?

:::answer
A firewall on the host or a router dropped the connection attempt without answering, or the host is down or unreachable so nothing answered before the timeout. A too-short timeout on a slow network can also make an open port look filtered; try `-t 2000`.
:::
