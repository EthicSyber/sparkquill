---
title: "F2.6: Out in the real world"
group: "Level 2: Running (emberwire)"
summary: "A password, logs, numbers for a dashboard and a service file that allows almost nothing. And a load test that finds out why most load tests lie."
tags: [rust, security, monitoring]
---
## What you'll build

The program learns only one new command in this lesson. It becomes something that you can leave alone for a month:

```text
$ emberwire --listen 0.0.0.0:6380
Error: 0.0.0.0:6380 can be reached from outside: set EMBERWIRE_PASSWORD first
```

And you'll write a second program that puts it under load, and prints two very different answers to the same question:

```text
60000 requests
         from sending:  p50 0.5 ms  p99 1.3 ms  p99.9 10.8 ms  p100 1004.0 ms
 from when it was due:  p50 1.7 ms  p99 952.3 ms  p99.9 1000.7 ms  p100 1006.2 ms
```

## What you'll learn

- Safe defaults: refusing to start is better than a warning that nobody reads
- What a stranger may do before the password was right
- Logs for one event, metrics for all of them
- **Coordinated omission**, or why the slowest moments are missing from most measurements
- Letting systemd take away every right that the program doesn't need

```bash
cargo add tracing
cargo add tracing-subscriber -F env-filter
cargo add subtle
cargo add axum --no-default-features -F http1,tokio
```

## Step 1: a password, and nothing before it

Thousands of Redis servers were once reachable from the whole internet without a password. Nobody had decided that. It was just how they started. So decide it in the program:

```rust
let password = env::var(PASSWORD)
    .ok()
    .filter(|password| !password.is_empty());
if password.is_none() && !args.listen.ip().is_loopback() {
    bail!(
        "{} can be reached from outside: set {PASSWORD} first",
        args.listen
    );
}
```

On your own machine, it works without a password. For everybody else, it doesn't even start. The password comes from the environment and not from an argument, because on most systems, every user can see the arguments of all programs, with `ps`.

```rust
fn check(&mut self, password: &[u8], out: &mut Vec<u8>) {
    let Some(right) = &self.shared.password else {
        return out.error("ERR this server has no password");
    };
    // An ordinary `==` stops at the first wrong byte, and the time it takes tells which one it was.
    self.trusted = right.as_bytes().ct_eq(password).into();
    if self.trusted {
        out.simple("OK");
    } else {
        self.shared.metrics.wrong_passwords.add(1);
        tracing::warn!("wrong password");
        out.error("WRONGPASS invalid password");
    }
}
```

`==` on two texts stops at the first difference. So a password that begins correctly takes a tiny bit longer, and somebody who measures often enough could guess it letter by letter. `ct_eq` from the crate `subtle` always looks at everything. (It does show the length.) Through a network this attack is hard, but the defence is one line.

The second hole is less well known. A stranger isn't trusted, but the *parser* works for everybody. Someone who announces a text of 8 MB as their password gets a buffer of 8 MB. With 10,000 connections, that's 80 GB, and nobody needed a password for it. So before `AUTH`, a request may have 1 KB:

```rust
async fn a_stranger_can_not_fill_the_memory() {
    let address = start_with(Limits::default(), Some("ember glow")).await;
    let mut stream = TcpStream::connect(address).await.unwrap();
    stream
        .write_all(b"*2\r\n$4\r\nAUTH\r\n$8000000\r\n")
        .await
        .unwrap();
    assert!(rest(&mut stream).await.starts_with("-NOAUTH"));
}
```

> [!WARNING]
> The password and all the data travel through the network as readable text. Inside one machine or a private network that you trust, that may be fine. Anywhere else, put it behind TLS, for example with `rustls`, or behind a tunnel such as WireGuard.

## Step 2: logs

`eprintln!` becomes `tracing`. The difference is the **span**: it belongs to a task, and everything that's logged inside it carries its fields.

```rust
clients.spawn(client.instrument(tracing::info_span!("client", %address)));
```

`session.rs` only says `tracing::warn!("wrong password")` and doesn't know any addresses. In the log it says:

```text
2026-12-24T09:47:33.433158Z  WARN client{address=127.0.0.1:40764}: emberwire::session: wrong password
```

What belongs in a log? Not every request, because 100,000 lines a second help nobody, and they'd hold data that isn't yours to write down. The log is for what somebody should *do* something about, and for the reason why a connection ended badly. A client that leaves politely is `debug`, and you switch that on with `RUST_LOG=debug` when you need it. And never the password, not even the wrong one. It's often the right one for something else.

## Step 3: numbers

A log tells you about one event. For "is it getting slower?", you need numbers about all of them:

```text
$ curl -s 127.0.0.1:9380/metrics
emberwire_clients_connected 0
emberwire_keys 2
emberwire_commands_total 200056
emberwire_wrong_passwords_total 1
emberwire_answer_seconds_bucket{le="0.000128"} 4829
emberwire_answer_seconds_bucket{le="0.000256"} 79392
emberwire_answer_seconds_bucket{le="0.000512"} 191947
emberwire_answer_seconds_bucket{le="0.001024"} 199689
...
emberwire_answer_seconds_bucket{le="+Inf"} 200007
emberwire_answer_seconds_sum 59.718476
emberwire_answer_seconds_count 200007
```

This is Prometheus's text format. It comes by every few seconds, reads the page and stores the numbers. They're `counter`s, which only go up, so nothing is lost if it misses one visit. "Requests per second" is the difference between two visits.

```rust
pub fn answered(&self, took: Duration) {
    let micros = took.as_micros() as u64;
    let bucket = (0..BUCKETS).find(|&n| micros <= upper_end(n));
    self.times[bucket.unwrap_or(BUCKETS)].add(1);
    self.time_sum.add(micros);
}
```

The times go into **buckets**: so many were done in up to 0.128 ms, so many in up to 0.256 ms, and so on, always double. From that you can work out percentiles, and unlike finished percentiles, buckets from ten servers can simply be added up. Fifteen counters are all it costs, however many requests come.

Each counter is an `AtomicU64`. There's no lock, so measuring never makes anybody wait.

The page is on an address of its own, `--metrics 127.0.0.1:9380`, and not on the port for the clients. It's meant for a different audience.

## Step 4: a load test that lies

How long do requests take at 10,000 a second? A simple load test sends one, waits for the answer, writes down the time and sends the next. Let's do that and measure in two ways:

```rust
async fn client(args: Args, start: Instant, number: u32) -> std::io::Result<Times> {
    let mut stream = TcpStream::connect(args.server).await?;
    stream.set_nodelay(true)?;
    let step = Duration::from_secs(1) / args.rate;
    let mut times = Times::default();
    // The clients take turns: 0, 1, 2, ... and round again.
    for turn in (number..args.rate * args.seconds).step_by(args.clients as usize) {
        let due = start + step * turn;
        sleep_until(due).await;
        let sent = Instant::now();
        stream
            .write_all(b"*2\r\n$4\r\nINCR\r\n$4\r\nload\r\n")
            .await?;
        while stream.read_u8().await? != b'\n' {}
        times.sent.push(sent.elapsed());
        times.due.push(due.elapsed());
    }
    Ok(times)
}
```

`sent` is the simple way. `due` starts the clock when the request *should have been* sent according to the plan, whether the client got to it or not. On a quiet server, both tell the same story:

```text
         from sending:  p50 0.5 ms  p99 1.2 ms  p99.9 9.8 ms  p100 16.5 ms
 from when it was due:  p50 1.5 ms  p99 3.0 ms  p99.9 17.9 ms  p100 22.4 ms
```

## Break it: one second of silence

Now stop the server for a second in the middle of the test, with `kill -STOP` and `kill -CONT`. In real life, that's a full disk, a sweep without a limit, or a neighbour on the same machine. The test runs for six seconds, so for a sixth of the time, *nothing works*:

```text
60000 requests
         from sending:  p50 0.5 ms  p99 1.3 ms  p99.9 10.8 ms  p100 1004.0 ms
 from when it was due:  p50 1.7 ms  p99 952.3 ms  p99.9 1000.7 ms  p100 1006.2 ms
```

According to the first line, 99.9 % of all requests took less than 11 ms, and everything is fine. How can that be?

Each of the 50 clients had one request on its way when the server stopped. They all waited for a second. So that's 50 slow requests out of 60,000, less than one in a thousand. But in this second, **10,000 requests should have been sent**. They weren't, because the clients were busy waiting. The measurement left out exactly those that would have been slow.

This is called **coordinated omission**: the one who measures and the one who's measured agree, without meaning to, not to look at the bad moments. Real users aren't that polite. They come when they want to, whether the server has time or not.

The second line shows what these users would see: more than one in a hundred waits for almost a second.

> [!INTERVIEW]
> *"Our load test says p99 is 2 ms, and users complain. What do you check?"* First, how the test sends: does it wait for each answer before the next request? Then it slows down together with the server and hides the problem. Measure from the planned time. Second, where it measures: a time taken inside the server doesn't contain the queue in front of it. Our own metric from step 3 has exactly this gap, because its clock starts only when the request has been read.

## Step 5: a home for the server

```ini
[Unit]
Description=emberwire, a small key-value server
After=network.target

[Service]
ExecStart=/usr/local/bin/emberwire --journal /var/lib/emberwire/data.journal --metrics 127.0.0.1:9380
EnvironmentFile=-/etc/emberwire.env
Restart=on-failure
RestartSec=1
# A little more than the time it gives its clients to finish
TimeoutStopSec=15
LimitNOFILE=20000
MemoryMax=2G

DynamicUser=yes
UMask=0077
StateDirectory=emberwire
ProtectSystem=strict
ProtectHome=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectKernelLogs=yes
ProtectControlGroups=yes
ProtectClock=yes
ProtectHostname=yes
ProtectProc=invisible
RestrictAddressFamilies=AF_INET AF_INET6
RestrictNamespaces=yes
RestrictRealtime=yes
LockPersonality=yes
MemoryDenyWriteExecute=yes
CapabilityBoundingSet=
SystemCallArchitectures=native
SystemCallFilter=@system-service
SystemCallFilter=~@privileged @resources

[Install]
WantedBy=multi-user.target
```

The second half takes things away. The program needs one folder, a port and a few system calls. It gets no other files, no devices, no home folders, a user that exists only while it runs, and no way to get more rights. If somebody finds a hole in it, they're standing in an empty room. `systemd-analyze security` gives this unit 1.2 ("OK"), where 10 is the worst, and a unit without any of these lines gets more than 9.

- `EnvironmentFile` holds the password, in a file that only `root` can read (`chmod 600`).
- `TimeoutStopSec=15` is longer than the 10 seconds that the server gives its clients. If it were shorter, systemd would kill it in the middle of its orderly end.
- `LimitNOFILE=20000`: each client is an open file, and the usual limit of 1,024 would stop us long before our own.
- `MemoryMax` protects the machine from us. The server itself has no limit for the data, and that's its largest gap.

[LX6](/tracks/linux-foundations/lx06-services-and-timers) explains how to install and start a unit.

Before you go home, write down what somebody else has to know at three in the morning:

```markdown
## emberwire: what to do when
**It doesn't start, "damaged at byte N"**: don't delete anything. Copy the journal first.
Look at the place with `tail -c +N data.journal | head -c 300 | cat -v`.
If only the end is damaged: cut the *copy* there with `head -c N`, and start with that.
**It ends by itself**: `df -h`. It stops when the journal can't be written.
**It's slow**: is `answer_seconds` high as well? If so, look at the disk.
If not, the time is lost before the server: `clients_connected`, network.
```

## Practice

**1.** Look at the buckets in step 3. What are the mean and the 99th percentile, as well as you can tell?

:::answer
The mean is sum divided by count: 59.7 seconds / 200,007 = 0.3 ms. For the 99th percentile you need the 198,007th request. Up to 0.512 ms there were 191,947, and up to 1.024 ms there were 199,689, so it's between these two. That's all a histogram can tell you. If you need it more precisely, make the buckets narrower there.
:::

**2.** With `MemoryMax=2G`, `Restart=on-failure` and a journal, what happens when the data grows over 2 GB?

:::answer
The system kills the server. systemd starts it again. It reads the journal, which contains the same 2 GB, and is killed again, in a circle. So the journal saved everything, and that's exactly why the server doesn't come back. What's missing is a limit *in* the server: count the bytes in `put`, and from a certain size on, answer `SET` with an error while `DEL` and `GET` still work. Redis calls it `maxmemory`.
:::

**3.** How would you find out that somebody is trying out passwords? And what could you do against it?

:::answer
`emberwire_wrong_passwords_total` goes up quickly, so set an alarm on that. The address is in the log. Against it: a long random password makes guessing hopeless, a pause of one second after each wrong one makes it slow, and a firewall that only lets your own machines through makes it impossible. Start with the firewall.
:::

## The project so far

:::solution src/main.rs
```rust
use anyhow::{Context, bail};
use clap::Parser;
use emberwire::db::Db;
use emberwire::journal::{Journal, Sync};
use emberwire::server::{Limits, Server};
use std::net::SocketAddr;
use std::path::PathBuf;
use std::{env, io};
use tokio::net::TcpListener;
use tokio_util::sync::CancellationToken;
use tracing_subscriber::EnvFilter;

/// A small server that speaks Redis's protocol.
#[derive(Parser)]
#[command(version)]
struct Args {
    #[arg(long, default_value = "127.0.0.1:6380")]
    listen: SocketAddr,
    /// Keep the data in this file. Without it, everything is gone when the server ends
    #[arg(long)]
    journal: Option<PathBuf>,
    /// When a change is on the disk for sure
    #[arg(long, value_enum, default_value_t = Sync::Always)]
    sync: Sync,
    /// Serve numbers for Prometheus at this address, under /metrics
    #[arg(long)]
    metrics: Option<SocketAddr>,
    /// How many clients at the same time
    #[arg(long, default_value_t = Limits::default().clients)]
    clients: usize,
}

/// Not an argument, because every user of a machine can see the arguments of its programs.
const PASSWORD: &str = "EMBERWIRE_PASSWORD";

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let args = Args::parse();
    let filter = EnvFilter::try_from_default_env().unwrap_or_else(|_| EnvFilter::new("info"));
    tracing_subscriber::fmt()
        .with_env_filter(filter)
        .with_writer(io::stderr)
        .init();
    let password = env::var(PASSWORD)
        .ok()
        .filter(|password| !password.is_empty());
    if password.is_none() && !args.listen.ip().is_loopback() {
        bail!(
            "{} can be reached from outside: set {PASSWORD} first",
            args.listen
        );
    }

    let stop = CancellationToken::new();
    let (db, journal) = match &args.journal {
        None => (Db::default(), None),
        Some(path) => {
            let failed = stop.clone();
            let (db, journal) = Journal::open(path, args.sync, move || failed.cancel())
                .with_context(|| format!("can't open {}", path.display()))?;
            tracing::info!(keys = db.len(), "read the journal");
            (db, Some(journal))
        }
    };
    let listener = TcpListener::bind(args.listen).await?;
    let metrics = match args.metrics {
        Some(address) => Some(TcpListener::bind(address).await?),
        None => None,
    };
    println!("listening on {}", listener.local_addr()?);
    tokio::spawn({
        let stop = stop.clone();
        async move {
            stop_signal().await;
            stop.cancel();
        }
    });
    let server = Server {
        limits: Limits {
            clients: args.clients,
            ..Limits::default()
        },
        db,
        journal,
        password,
        metrics,
        stop,
    };
    server.run(listener).await?;
    println!("bye");
    Ok(())
}

/// Waits for Ctrl+C, or for the signal that a service manager sends.
async fn stop_signal() {
    #[cfg(unix)]
    if let Ok(mut terminate) = {
        use tokio::signal::unix::{SignalKind, signal};
        signal(SignalKind::terminate())
    } {
        tokio::select! {
            _ = tokio::signal::ctrl_c() => {}
            _ = terminate.recv() => {}
        }
        return;
    }
    let _ = tokio::signal::ctrl_c().await;
}
```
:::

:::solution src/metrics.rs
```rust
//! Numbers about the server, for whoever has to look after it.

use std::fmt::Write;
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};
use std::time::Duration;

/// Upper ends of the time buckets, in microseconds. The last one is about a second.
const BUCKETS: usize = 14;
const fn upper_end(bucket: usize) -> u64 {
    128 << bucket
}

#[derive(Default)]
pub struct Counter(AtomicU64);

impl Counter {
    pub fn add(&self, more: u64) {
        self.0.fetch_add(more, Relaxed);
    }

    pub fn get(&self) -> u64 {
        self.0.load(Relaxed)
    }
}

#[derive(Default)]
pub struct Metrics {
    pub clients_total: Counter,
    pub clients_refused: Counter,
    pub clients_gone: Counter,
    pub commands: Counter,
    pub wrong_passwords: Counter,
    /// Requests by the time from "it's here" to "the answer is sent". One more for the slower ones.
    times: [Counter; BUCKETS + 1],
    time_sum: Counter,
}

impl Metrics {
    pub fn answered(&self, took: Duration) {
        let micros = took.as_micros() as u64;
        let bucket = (0..BUCKETS).find(|&n| micros <= upper_end(n));
        self.times[bucket.unwrap_or(BUCKETS)].add(1);
        self.time_sum.add(micros);
    }

    /// In the text format that Prometheus reads.
    pub fn text(&self, keys: usize) -> String {
        let mut out = String::new();
        let connected = self.clients_total.get() - self.clients_gone.get();
        for (name, kind, value) in [
            ("clients_connected", "gauge", connected),
            ("keys", "gauge", keys as u64),
            ("clients_total", "counter", self.clients_total.get()),
            (
                "clients_refused_total",
                "counter",
                self.clients_refused.get(),
            ),
            ("commands_total", "counter", self.commands.get()),
            (
                "wrong_passwords_total",
                "counter",
                self.wrong_passwords.get(),
            ),
        ] {
            let _ = writeln!(
                out,
                "# TYPE emberwire_{name} {kind}\nemberwire_{name} {value}"
            );
        }
        let _ = writeln!(out, "# TYPE emberwire_answer_seconds histogram");
        let mut sum = 0;
        for (bucket, count) in self.times.iter().enumerate() {
            sum += count.get();
            let end = match bucket {
                BUCKETS => "+Inf".to_owned(),
                _ => (upper_end(bucket) as f64 / 1e6).to_string(),
            };
            let _ = writeln!(out, "emberwire_answer_seconds_bucket{{le=\"{end}\"}} {sum}");
        }
        let seconds = self.time_sum.get() as f64 / 1e6;
        let _ = writeln!(out, "emberwire_answer_seconds_sum {seconds}");
        let _ = writeln!(out, "emberwire_answer_seconds_count {sum}");
        out
    }
}
```
:::

:::solution src/server.rs
```rust
//! Takes clients in, up to a limit.

use crate::conn;
use crate::db::{Db, now};
use crate::hub::Hub;
use crate::journal::Journal;
use crate::metrics::Metrics;
use axum::Router;
use axum::routing::get;
use std::io;
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
use std::time::Duration;
use tokio::io::AsyncWriteExt;
use tokio::net::{TcpListener, TcpStream};
use tokio::sync::{OwnedSemaphorePermit, Semaphore};
use tokio::task::{JoinSet, yield_now};
use tokio::time::{MissedTickBehavior, interval, sleep, timeout};
use tokio_util::sync::CancellationToken;
use tokio_util::task::TaskTracker;
use tracing::Instrument;

#[derive(Debug, Clone)]
pub struct Limits {
    pub clients: usize,
    /// How long a client may say nothing.
    pub idle: Duration,
    /// How long a client may take to accept an answer.
    pub write: Duration,
}

impl Default for Limits {
    fn default() -> Self {
        Limits {
            clients: 10_000,
            idle: Duration::from_secs(300),
            write: Duration::from_secs(10),
        }
    }
}

/// Removes expired values. A few at a time, so that clients get the lock in between.
async fn sweep(shared: Arc<Shared>) {
    const AT_ONCE: usize = 500;
    let mut ticks = interval(Duration::from_millis(100));
    ticks.set_missed_tick_behavior(MissedTickBehavior::Delay);
    loop {
        ticks.tick().await;
        while shared.db().sweep(now(), AT_ONCE) == AT_ONCE {
            yield_now().await;
        }
    }
}

/// What all clients share.
pub(crate) struct Shared {
    db: Mutex<Db>,
    pub hub: Arc<Hub>,
    pub limits: Limits,
    pub journal: Option<Journal>,
    pub password: Option<String>,
    pub metrics: Arc<Metrics>,
    pub stop: CancellationToken,
}

impl Shared {
    pub fn db(&self) -> MutexGuard<'_, Db> {
        self.db.lock().unwrap_or_else(PoisonError::into_inner)
    }
}

pub struct Server {
    pub limits: Limits,
    pub db: Db,
    pub journal: Option<Journal>,
    pub password: Option<String>,
    /// Where to serve the numbers over HTTP.
    pub metrics: Option<TcpListener>,
    /// Cancel this, and the server finishes what it has begun and ends.
    pub stop: CancellationToken,
}

impl Server {
    pub async fn run(self, listener: TcpListener) -> io::Result<()> {
        let places = Arc::new(Semaphore::new(self.limits.clients));
        let grace = self.limits.write;
        let shared = Arc::new(Shared {
            db: Mutex::new(self.db),
            hub: Arc::default(),
            limits: self.limits,
            journal: self.journal,
            password: self.password,
            metrics: Arc::default(),
            stop: self.stop.clone(),
        });
        let clients = TaskTracker::new();
        let mut helpers = JoinSet::new();
        helpers.spawn(sweep(Arc::clone(&shared)));
        if let Some(listener) = self.metrics {
            helpers.spawn(show_metrics(listener, Arc::clone(&shared)));
        }
        loop {
            let accepted = tokio::select! {
                accepted = listener.accept() => accepted,
                () = self.stop.cancelled() => break,
            };
            let (stream, address) = match accepted {
                Ok(accepted) => accepted,
                Err(error) => {
                    // Usually too many open files. Going round at full speed wouldn't help.
                    tracing::error!(%error, "can't accept a client");
                    sleep(Duration::from_millis(100)).await;
                    continue;
                }
            };
            let place = Arc::clone(&places).try_acquire_owned();
            let client = welcome(stream, place.ok(), Arc::clone(&shared));
            clients.spawn(client.instrument(tracing::info_span!("client", %address)));
        }

        drop(listener);
        clients.close();
        if timeout(grace, clients.wait()).await.is_err() {
            tracing::warn!(clients = clients.len(), "some didn't finish in time");
        }
        helpers.shutdown().await;
        shared.journal.as_ref().map_or(Ok(()), Journal::close)
    }
}

async fn welcome(mut stream: TcpStream, place: Option<OwnedSemaphorePermit>, shared: Arc<Shared>) {
    let metrics = Arc::clone(&shared.metrics);
    let Some(_place) = place else {
        metrics.clients_refused.add(1);
        let sorry = stream.write_all(b"-ERR max number of clients reached\r\n");
        let _ = timeout(Duration::from_secs(1), sorry).await;
        return;
    };
    metrics.clients_total.add(1);
    match conn::talk(stream, shared).await {
        Ok(()) => tracing::debug!("left"),
        Err(error) => tracing::info!(%error, "gone"),
    }
    metrics.clients_gone.add(1);
}

async fn show_metrics(listener: TcpListener, shared: Arc<Shared>) {
    let text = move || {
        let keys = shared.db().len();
        std::future::ready(shared.metrics.text(keys))
    };
    let routes = Router::new().route("/metrics", get(text));
    if let Err(error) = axum::serve(listener, routes).await {
        tracing::error!(%error, "no metrics any more");
    }
}
```
:::

:::solution src/session.rs
```rust
//! What one client is allowed to do right now, and what its requests lead to.

use crate::command::Command;
use crate::db::now;
use crate::hub::Mailbox;
use crate::resp::{ProtocolError, Reply};
use crate::server::Shared;
use crate::{Progress, answer};
use std::sync::Arc;
use subtle::ConstantTimeEq;

pub(crate) struct Session {
    shared: Arc<Shared>,
    /// Only for a client that has subscribed to something.
    pub mailbox: Option<Mailbox>,
    /// Whether the password was right, or isn't needed.
    trusted: bool,
}

/// All that strangers may send at once. It's plenty for a password.
const STRANGER: usize = 1024;

impl Session {
    pub fn new(shared: Arc<Shared>) -> Self {
        let trusted = shared.password.is_none();
        Session {
            shared,
            mailbox: None,
            trusted,
        }
    }

    /// Whether it's all right to collect a request of this size.
    pub fn may_send(&self, len: usize) -> bool {
        self.trusted || len <= STRANGER
    }

    /// Answers what's in `input`. Never waits. The answers may be sent once the journal is safe up
    /// to the position that's returned.
    pub fn answer(
        &mut self,
        input: &[u8],
        out: &mut Vec<u8>,
    ) -> (Result<Progress, ProtocolError>, u64) {
        let shared = Arc::clone(&self.shared);
        // Always in this order: first the data, then (in `publish`) the hub.
        let mut db = shared.db();
        let now = now();
        let mut commands = 0;
        let progress = answer(input, out, |command, out| {
            commands += 1;
            match *command {
                Command::Auth(password) => self.check(password, out),
                _ if !self.trusted => out.error("NOAUTH Authentication required."),
                Command::Subscribe(channels) => self.subscribe(channels, out),
                Command::Unsubscribe(channels) => self.unsubscribe(channels, out),
                Command::Ping(None) => out.simple("PONG"),
                Command::Ping(Some(text)) => out.bulk(text),
                _ if self.mailbox.is_some() => {
                    out.error(
                        "ERR only SUBSCRIBE, UNSUBSCRIBE and PING are allowed while listening",
                    );
                }
                Command::Publish(channel, message) => {
                    out.int(shared.hub.publish(channel, message) as i64);
                }
                Command::Data(ref data) => db.run(data, now, out),
            }
        });
        shared.metrics.commands.add(commands);
        // Even without a change of its own: the answers may show what another client has just changed.
        let changes = db.take_changes();
        let position = (shared.journal.as_ref()).map_or(0, |journal| journal.append(&changes));
        (progress, position)
    }

    fn check(&mut self, password: &[u8], out: &mut Vec<u8>) {
        let Some(right) = &self.shared.password else {
            return out.error("ERR this server has no password");
        };
        // An ordinary `==` stops at the first wrong byte, and the time it takes tells which one it was.
        self.trusted = right.as_bytes().ct_eq(password).into();
        if self.trusted {
            out.simple("OK");
        } else {
            self.shared.metrics.wrong_passwords.add(1);
            tracing::warn!("wrong password");
            out.error("WRONGPASS invalid password");
        }
    }

    fn subscribe(&mut self, channels: &[&[u8]], out: &mut Vec<u8>) {
        let mailbox = self.mailbox.get_or_insert_with(|| self.shared.hub.join());
        for channel in channels {
            let count = mailbox.subscribe(channel);
            confirm(b"subscribe", Some(channel), count, out);
        }
    }

    /// Without any names, it leaves all channels.
    fn unsubscribe(&mut self, channels: &[&[u8]], out: &mut Vec<u8>) {
        let Some(mailbox) = &mut self.mailbox else {
            return confirm(b"unsubscribe", channels.first().copied(), 0, out);
        };
        let all: Vec<Box<[u8]>> = match channels {
            [] => mailbox.channels().iter().cloned().collect(),
            some => some.iter().map(|&name| name.into()).collect(),
        };
        for channel in &all {
            let count = mailbox.unsubscribe(channel);
            confirm(b"unsubscribe", Some(channel), count, out);
        }
        if mailbox.channels().is_empty() {
            self.mailbox = None;
        }
    }
}

fn confirm(what: &[u8], channel: Option<&[u8]>, count: usize, out: &mut Vec<u8>) {
    out.array(3);
    out.bulk(what);
    match channel {
        Some(name) => out.bulk(name),
        None => out.nil(),
    }
    out.int(count as i64);
}
```
:::

:::solution src/conn.rs
```rust
//! One client.

use crate::hub::Mailbox;
use crate::resp::Reply;
use crate::server::Shared;
use crate::session::Session;
use crate::{ENOUGH, Progress};
use std::future::pending;
use std::io;
use std::sync::Arc;
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::TcpStream;
use tokio::time::{Instant, sleep, timeout};

/// Room for each read. Without it, `read_buf` makes room for only 64 bytes.
const CHUNK: usize = 16 * 1024;

/// Buffers that grew larger than this for one big request are given back.
const KEEP: usize = 256 * 1024;

/// Talks to one client until it leaves, or the server stops.
pub(crate) async fn talk(mut stream: TcpStream, shared: Arc<Shared>) -> io::Result<()> {
    stream.set_nodelay(true)?;
    let limits = &shared.limits;
    let mut session = Session::new(Arc::clone(&shared));
    let mut input = Vec::new();
    let mut out = Vec::new();
    let mut need = 1;
    loop {
        if input.len() < need {
            input.reserve(CHUNK);
            let listening = session.mailbox.is_some();
            // Only the waiting is in here. Whatever isn't ready is dropped, and must lose nothing.
            tokio::select! {
                read = stream.read_buf(&mut input) => {
                    if read? == 0 {
                        return Ok(());
                    }
                }
                kept_up = receive(&mut session.mailbox, &mut out) => {
                    if !kept_up {
                        return Err(io::Error::other("listener was too slow"));
                    }
                }
                () = sleep(limits.idle), if !listening => {
                    return Err(io::ErrorKind::TimedOut.into());
                }
                () = shared.stop.cancelled() => return Ok(()),
            }
        }
        let arrived = Instant::now();
        let asked = input.len() >= need;
        if asked {
            let (progress, position) = session.answer(&input, &mut out);
            if let Some(journal) = &shared.journal {
                journal.safe(position).await?;
            }
            match progress {
                Ok(Progress { used, need: more }) => {
                    input.drain(..used);
                    need = more;
                    if !session.may_send(need) {
                        out.error("NOAUTH Authentication required.");
                        return timeout(limits.write, stream.write_all(&out)).await?;
                    }
                }
                Err(error) => {
                    out.error(&format!("ERR {error}"));
                    return timeout(limits.write, stream.write_all(&out)).await?;
                }
            }
        }
        timeout(limits.write, stream.write_all(&out)).await??;
        if asked {
            shared.metrics.answered(arrived.elapsed());
        }
        out.clear();
        if need < KEEP {
            input.shrink_to(KEEP);
            out.shrink_to(KEEP);
        }
    }
}

/// Waits for messages, and for ever if this client doesn't listen to anything.
async fn receive(mailbox: &mut Option<Mailbox>, out: &mut Vec<u8>) -> bool {
    match mailbox {
        Some(mailbox) => mailbox.receive(out, ENOUGH).await,
        None => pending().await,
    }
}
```
:::

:::solution src/bin/emberload.rs
```rust
//! Sends requests at a fixed rate, as real users do, and measures how long they wait.

use clap::Parser;
use std::net::SocketAddr;
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::TcpStream;
use tokio::task::JoinSet;
use tokio::time::{Duration, Instant, sleep_until};

#[derive(Parser, Clone)]
struct Args {
    #[arg(default_value = "127.0.0.1:6380")]
    server: SocketAddr,
    /// Requests per second, over all clients
    #[arg(long, default_value_t = 10_000)]
    rate: u32,
    #[arg(long, default_value_t = 50)]
    clients: u32,
    #[arg(long, default_value_t = 10)]
    seconds: u32,
}

/// Two ways to measure the same request.
#[derive(Default)]
struct Times {
    /// From the moment it was really sent.
    sent: Vec<Duration>,
    /// From the moment it should have been sent.
    due: Vec<Duration>,
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let args = Args::parse();
    let start = Instant::now() + Duration::from_millis(100);
    let mut clients = JoinSet::new();
    for number in 0..args.clients {
        clients.spawn(client(args.clone(), start, number));
    }
    let mut all = Times::default();
    while let Some(times) = clients.join_next().await {
        let times = times??;
        all.sent.extend(times.sent);
        all.due.extend(times.due);
    }
    println!("{} requests", all.sent.len());
    show("from sending", all.sent);
    show("from when it was due", all.due);
    Ok(())
}

async fn client(args: Args, start: Instant, number: u32) -> std::io::Result<Times> {
    let mut stream = TcpStream::connect(args.server).await?;
    stream.set_nodelay(true)?;
    let step = Duration::from_secs(1) / args.rate;
    let mut times = Times::default();
    // The clients take turns: 0, 1, 2, ... and round again.
    for turn in (number..args.rate * args.seconds).step_by(args.clients as usize) {
        let due = start + step * turn;
        sleep_until(due).await;
        let sent = Instant::now();
        stream
            .write_all(b"*2\r\n$4\r\nINCR\r\n$4\r\nload\r\n")
            .await?;
        while stream.read_u8().await? != b'\n' {}
        times.sent.push(sent.elapsed());
        times.due.push(due.elapsed());
    }
    Ok(times)
}

fn show(name: &str, mut times: Vec<Duration>) {
    times.sort_unstable();
    let at = |percent: f64| {
        let place = (times.len() as f64 * percent / 100.0) as usize;
        times.get(place.min(times.len().saturating_sub(1)))
    };
    print!("{name:>21}:");
    for percent in [50.0, 99.0, 99.9, 100.0] {
        let time = at(percent).copied().unwrap_or_default();
        print!("  p{percent} {:.1} ms", time.as_secs_f64() * 1000.0);
    }
    println!();
}
```
:::

:::solution Cargo.toml
```toml
[package]
name = "emberwire"
version = "0.1.0"
edition = "2024"
default-run = "emberwire"

[dependencies]
anyhow = "1.0.105"
axum = { version = "0.8.9", default-features = false, features = ["http1", "tokio"] }
clap = { version = "4.6.10", features = ["derive"] }
subtle = "2.6.1"
thiserror = "2.0.24"
tokio = { version = "1.55.0", features = ["rt-multi-thread", "net", "io-util", "time", "sync", "macros", "signal"] }
tokio-util = { version = "0.7.20", features = ["rt"] }
tracing = "0.1.45"
tracing-subscriber = { version = "0.3.24", features = ["env-filter"] }

[lints.rust]
unsafe_code = "forbid"

[lints.clippy]
unwrap_used = "warn"

[dev-dependencies]
proptest = "1.12.0"
tempfile = "3.27.0"
```
:::

:::solution New in src/command.rs
`Auth(&'a [u8])` is a new variant of `Command`, with this line in `Command::parse` (clients may send a user name in front, which we ignore):

```rust
(b"auth", [password] | [_, password]) => Command::Auth(password),
```

And `b"auth"` joins the names that are checked for the wrong number of arguments.
:::

:::solution tests/metrics.rs
```rust
use emberwire::metrics::Metrics;
use std::time::Duration;

#[test]
fn the_buckets_add_up() {
    let metrics = Metrics::default();
    for micros in [1, 128, 129, 3_000_000] {
        metrics.answered(Duration::from_micros(micros));
    }
    metrics.commands.add(7);
    let text = metrics.text(3);
    for line in [
        "emberwire_keys 3",
        "emberwire_commands_total 7",
        "emberwire_answer_seconds_bucket{le=\"0.000128\"} 2",
        "emberwire_answer_seconds_bucket{le=\"0.000256\"} 3",
        "emberwire_answer_seconds_bucket{le=\"1.048576\"} 3",
        "emberwire_answer_seconds_bucket{le=\"+Inf\"} 4",
        "emberwire_answer_seconds_count 4",
        "emberwire_answer_seconds_sum 3.000258",
    ] {
        assert!(
            text.lines().any(|l| l == line),
            "{line} is missing in\n{text}"
        );
    }
}
```
:::

## Self-check

> [!CHECK]
> - What can a stranger cost you before the password was right?
> - Which question does a log answer, and which one a metric?
> - Why did 99.9 % of the requests look fast, although nothing worked for a sixth of the time?
> - Why must systemd's time limit be longer than the server's own?

## Checkpoint

That's the end of level 2. You've built a server that real clients use, that serves thousands of them at once, survives crashes and slow neighbours, and tells you how it's doing. All of it stands on `tokio`, on `Mutex`, on `Arc` and on `Vec`. In level 3, you'll go below that and build those yourself.
