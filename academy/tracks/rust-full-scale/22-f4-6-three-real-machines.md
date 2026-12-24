---
title: "F4.6: Three real machines"
group: "Level 4: Expert (ashkeep)"
summary: "Take the store out of the simulator: three programs on a real network that redis-cli can talk to. Kill the leader under load, measure how long nobody answers, and check 200,000 real answers for a lie."
tags: [rust, distributed-systems, networking]
---
## What you'll build

Three programs that behave like one. `redis-cli` can talk to any of them, and with `-c` it finds the leader by itself:

```text
$ redis-cli -c -p 7000 set tea hot
OK
$ redis-cli -c -p 7001 get tea
hot
$ redis-cli -p 7002 get tea
MOVED 0 127.0.0.1:7001
```

And now twenty clients at once, for ten seconds. After two seconds, the leader gets a `kill -9`:

```text
$ cargo run --release --example storm 10 20 127.0.0.1:7000 127.0.0.1:7001 127.0.0.1:7002
188581 answers in 10 s, 18858 per second
the longest silence: 490 ms, from second 2.0
one store, one command after another, could have said all of this
```

One machine is gone, and all that the clients notice is half a second of silence. And the checker from F4.4 has looked at all 188,581 answers.

## What you'll learn

- How to put real time, a real disk and a real network around code that knows none of them
- Which thread may wait for the disk
- How clients find the leader, and what an honest error says
- What a real test finds, and what only the simulator finds
- What you need to know to run something like this

## The plan

The logic is finished and tested. What's missing is the shell:

```text
clients ->  talk()  \
                     > queue -> run()
machines -> hear()  /            | store
                                 | disk
machines <- link()  <------------+
clients  <- replies <------------+
```

One thread owns the `Store` and the disk. Tokio's tasks only carry bytes back and forth. There isn't a single lock around the store, because nobody else ever touches it. You know this shape from the journal in F2.5.

The most important thing about this lesson is what *doesn't* happen in it: `raft.rs` and `store.rs` hardly change. What runs here is what lived through all those worlds.

## Step 1: a real disk

```rust
//! A real disk: one folder for each machine.

use crate::disk::Disk;
use std::fs::{self, File};
use std::io::{self, Write};
use std::path::{Path, PathBuf};

pub struct Folder {
    path: PathBuf,
    journal: File,
    /// As long as this is open, no other process gets the folder.
    _lock: File,
}

impl Folder {
    pub fn open(path: &Path) -> io::Result<Self> {
        fs::create_dir_all(path)?;
        let lock = File::create(path.join("lock"))?;
        lock.try_lock()?;
        let folder = Folder {
            path: path.to_owned(),
            journal: open(&path.join("journal"))?,
            _lock: lock,
        };
        folder.sync_names()?;
        Ok(folder)
    }

    /// A file's name isn't in the file but in the folder, and that needs a sync of its own.
    fn sync_names(&self) -> io::Result<()> {
        File::open(&self.path)?.sync_all()
    }
}

fn open(path: &Path) -> io::Result<File> {
    File::options().append(true).create(true).open(path)
}

impl Disk for Folder {
    fn read(&mut self) -> io::Result<Vec<u8>> {
        fs::read(self.path.join("journal"))
    }

    fn append(&mut self, bytes: &[u8]) -> io::Result<()> {
        self.journal.write_all(bytes)
    }

    fn sync(&mut self) -> io::Result<()> {
        self.journal.sync_data()
    }

    fn replace(&mut self, bytes: &[u8]) -> io::Result<()> {
        let (new, old) = (self.path.join("journal.new"), self.path.join("journal"));
        fs::write(&new, bytes)?;
        let file = open(&new)?;
        file.sync_all()?;
        fs::rename(&new, &old)?;
        self.sync_names()?;
        self.journal = file; // it has the other name now, but it's the same file
        Ok(())
    }
}
```

The four promises from F4.5, one after the other:

- `sync` is `sync_data`, which waits until the disk has it.
- `replace` writes a new file, syncs it, and gives it the old name. The system does the renaming in one step. Then the folder itself is synced, or the new name could be gone after a crash.
- The lock is held as long as the program runs. If somebody starts the same machine twice by mistake, the second one stops at once. Two programs that write to one journal would be the end of it.

> [!NOTE]
> On macOS, `sync_data` asks the disk to empty its own cache as well, and that takes several milliseconds. So your numbers will be lower than the ones here. They're measured on a Linux container with a fast virtual disk.

## Step 2: many at once

One `fsync` for each request limits you to a few hundred or a few thousand per second. F2.5 had the answer: whatever comes in while the disk is busy shares the next one. For this, `handle` takes a list of inputs now:

```rust
let mut changes = Vec::new();
let mut asked = false;
for input in inputs {
    match input {
        Input::Alarm => self.raft.alarm(now, &mut changes, out),
        Input::Message { from, message } => {
            self.raft.receive(now, from, message, &mut changes, out)
        }
        Input::Request(request) => {
            self.ask(request, &mut changes, out);
            asked = true;
        }
    }
}
if asked && self.raft.is_leader() {
    self.raft.lead(now, out); // one message and one sync, for all requests together
}
self.save(changes, disk)?;
self.apply(out);
self.answer_reads(out);
self.compact(disk)
```

A batch of a hundred requests is one message to each follower and one `sync`. The simulator has learned that, too. Sometimes, a machine is "busy" for a while and then finds several things at once. If the store runs in a way that the simulator doesn't know, its verdict is worth nothing.

## Step 3: the machine

```rust
/// The machine itself.
fn run(
    mut store: Store,
    mut folder: Folder,
    inbox: Receiver<Event>,
    links: HashMap<Id, mpsc::Sender<Message>>,
    start: Instant,
    status: watch::Sender<Status>,
) -> io::Result<()> {
    let clock = || start.elapsed().as_millis() as Time;
    let mut waiting: HashMap<(u64, u64), oneshot::Sender<Reply>> = HashMap::new();
    loop {
        let wait = Duration::from_millis(store.deadline().saturating_sub(clock()));
        let first = match inbox.recv_timeout(wait) {
            Ok(event) => Some(event),
            Err(RecvTimeoutError::Timeout) => None,
            Err(RecvTimeoutError::Disconnected) => return Ok(()),
        };
        // While the last sync was running, more has come in. All of it shares the next one.
        let events = first.into_iter().chain(inbox.try_iter()).take(BATCH);
        let mut inputs = Vec::new();
        for event in events {
            inputs.push(match event {
                Event::Message { from, message } => Input::Message { from, message },
                Event::Request(request, reply) => {
                    waiting.insert((request.client, request.number), reply);
                    Input::Request(request)
                }
            });
        }
        inputs.push(Input::Alarm); // it looks at the clock itself
        let mut out = Outbox::default();
        store.handle(clock(), inputs, &mut folder, &mut out)?;
        for (to, message) in out.messages {
            let _ = links[&to].try_send(message);
        }
        for (client, number, reply) in out.replies {
            if let Some(waiting) = waiting.remove(&(client, number)) {
                let _ = waiting.send(reply);
            }
        }
        let raft = &store.raft;
        if !raft.is_leader() {
            waiting.clear(); // the next leader may finish them, but nobody here will know
        }
        status.send_replace(Status {
            is_leader: raft.is_leader(),
            leader: raft.leader,
            term: raft.term,
            commit: raft.commit,
            in_log: raft.len(),
        });
    }
}
```

This is a normal thread and not a task. It waits for the disk, and a task that does that blocks a whole thread of Tokio.

`recv_timeout` does two things at once. It waits for work, and it's the alarm clock. If nothing comes, it returns exactly at the `deadline`.

`try_send` never waits. If another machine is slow or dead, its queue is full after 1000 messages, and further ones are thrown away. **That's allowed.** We've lived through thousands of worlds with lost messages. Because the logic can cope with that, the network code can be simple: no confirmations, no repeats.

```rust
/// Carries messages to one other machine, and connects again for as long as it takes.
async fn link(own: Id, to: SocketAddr, mut messages: mpsc::Receiver<Message>) {
    while !messages.is_closed() {
        let _ = carry(own, to, &mut messages).await;
        sleep(Duration::from_millis(100)).await;
        while messages.try_recv().is_ok() {} // too old to be of use
    }
}

async fn carry(own: Id, to: SocketAddr, messages: &mut mpsc::Receiver<Message>) -> io::Result<()> {
    let mut stream = timeout(PATIENCE, TcpStream::connect(to)).await??;
    stream.set_nodelay(true)?;
    stream.write_all(&own.to_bytes()).await?;
    let mut bytes = Vec::new();
    while let Some(message) = messages.recv().await {
        bytes.clear();
        message.to_bytes().write_with_len(&mut bytes);
        while bytes.len() < 1024 * 1024
            && let Ok(message) = messages.try_recv()
        {
            message.to_bytes().write_with_len(&mut bytes);
        }
        timeout(PATIENCE, stream.write_all(&bytes)).await??;
    }
    Ok(())
}
```

## Step 4: honest answers

```rust
/// Serves one client. It may send many requests without waiting for the answers.
async fn talk(mut stream: TcpStream, shared: Arc<Shared>) -> io::Result<()> {
    stream.set_nodelay(true)?;
    let client = shared.next_client.fetch_add(1, Ordering::Relaxed);
    let mut number = 0;
    let (mut input, mut out) = (Vec::new(), Vec::new());
    loop {
        input.reserve(16 * 1024);
        if stream.read_buf(&mut input).await? == 0 {
            return Ok(());
        }
        let mut answers = Vec::new();
        let mut used = 0;
        let broken = loop {
            match resp::parse(&input[used..]) {
                Ok(Parsed::Request { args, used: len }) => {
                    number += 1;
                    answers.push(shared.answer(&args, client, number));
                    used += len;
                }
                Ok(Parsed::Incomplete { .. }) => break None,
                Err(error) => break Some(error),
            }
        };
        input.drain(..used);
        for answer in answers {
            match answer {
                Later::Now(bytes) => out.extend(bytes),
                Later::Then(reply, write) => match timeout(PATIENCE, reply).await {
                    Ok(Ok(Reply::Done(answer))) => write(answer, &mut out),
                    Ok(Ok(Reply::NotMe(leader))) => shared.redirect(leader, &mut out),
                    // Too late, or this machine isn't the leader any more.
                    _ => out.error("UNSURE no majority in time, so it may still happen or not"),
                },
            }
        }
        if let Some(error) = broken {
            out.error(&format!("ERR {error}"));
            return stream.write_all(&out).await;
        }
        stream.write_all(&out).await?;
        out.clear();
    }
}
```

There are three answers that aren't a result, and each says what the client can do:

- `MOVED 0 127.0.0.1:7001`: ask that one. Redis Cluster uses the same words, so every client that knows a cluster can follow. (The `0` is a "slot". Redis Cluster divides the keys into 16,384 of them, and we have one group for everything.)
- `TRYAGAIN`: there's no leader right now. Nothing has happened, so ask again soon.
- `UNSURE`: no answer in two seconds. **Perhaps it happened, perhaps not.** Many programs say "failed" here, and that's a lie. If you then repeat an `append`, you may have it twice.

For clients who want certainty, there's `ONCE`. It gives the request the name that you know from F4.4, and then you can send it again without fear:

```text
$ redis-cli -c -p 7000 once 77 1 append tea ter
```

All other clients are *anonymous*. They get a number that never comes back, and the store doesn't have to remember a session for each connection.

```rust
//! A client that isn't afraid of asking twice.

use crate::kv::{Answer, Command};
use crate::random::Random;
use std::io::{self, BufRead, BufReader, Read, Write};
use std::net::TcpStream;
use std::thread;
use std::time::{Duration, Instant};

/// Asks a group of machines, and repeats itself until it has an answer.
pub struct Client {
    id: u64,
    addresses: Vec<String>,
    /// Which one it asks.
    at: String,
    stream: Option<BufReader<TcpStream>>,
    random: Random,
}

impl Client {
    /// Two clients must never have the same id.
    pub fn new(id: u64, addresses: Vec<String>) -> Self {
        Client {
            id,
            at: addresses[0].clone(),
            addresses,
            stream: None,
            random: Random::new(id),
        }
    }

    /// Which machine it asks at the moment.
    pub fn at(&self) -> &str {
        &self.at
    }

    /// Sends the request again and again, to one machine after the other. `None` if time runs out.
    pub fn insist(&mut self, number: u64, command: &Command, end: Instant) -> Option<Answer> {
        while Instant::now() < end {
            match self.ask(number, command) {
                Ok(Ok(answer)) => return Some(answer),
                Ok(Err(error)) if error.starts_with("-MOVED 0 ") => {
                    self.at = error["-MOVED 0 ".len()..].to_owned();
                    self.stream = None;
                }
                Ok(Err(_)) | Err(_) => {
                    let any = self.random.within(0..self.addresses.len() as u64);
                    self.at = self.addresses[any as usize].clone();
                    self.stream = None;
                    thread::sleep(Duration::from_millis(20));
                }
            }
        }
        None
    }

    fn ask(&mut self, number: u64, command: &Command) -> io::Result<Result<Answer, String>> {
        if self.stream.is_none() {
            let stream = TcpStream::connect(&self.at)?;
            stream.set_nodelay(true)?;
            stream.set_read_timeout(Some(Duration::from_millis(300)))?;
            self.stream = Some(BufReader::new(stream));
        }
        let stream = self.stream.as_mut().expect("just connected");
        let (id, number) = (self.id.to_string(), number.to_string());
        let mut words = vec!["ONCE", &id, &number];
        match command {
            Command::Get { key } => words.extend(["GET", key]),
            Command::Set { key, value } => words.extend(["SET", key, value]),
            Command::Append { key, value } => words.extend(["APPEND", key, value]),
        }
        let mut request = format!("*{}\r\n", words.len());
        for word in words {
            request += &format!("${}\r\n{word}\r\n", word.len());
        }
        stream.get_mut().write_all(request.as_bytes())?;
        let mut line = String::new();
        if stream.read_line(&mut line)? == 0 {
            return Err(io::ErrorKind::UnexpectedEof.into());
        }
        let line = line.trim_end();
        match line.strip_prefix('$') {
            Some("-1") => Ok(Ok(None)),
            Some(len) => {
                let len: usize = len.parse().map_err(io::Error::other)?;
                let mut value = vec![0; len + 2];
                stream.read_exact(&mut value)?;
                value.truncate(len);
                let value = String::from_utf8(value).map_err(io::Error::other)?;
                Ok(Ok(Some(value)))
            }
            None => Ok(Err(line.to_owned())),
        }
    }
}
```

## Step 5: start it

```bash
cargo build --release
M="127.0.0.1:7000 127.0.0.1:7001 127.0.0.1:7002"
./target/release/ashkeep 0 $M --data data/0 &
./target/release/ashkeep 1 $M --data data/1 &
./target/release/ashkeep 2 $M --data data/2 &
```

```text
$ redis-cli -p 7001 info
role:leader
leader:127.0.0.1:7001
term:1
commit:1
in_log:1
```

What does it cost? With `redis-benchmark` against the leader, all three on one computer:

| Clients | SET per second | GET per second |
|---|---|---|
| 1 | 2,000 | 4,500 |
| 50 | 34,000 | 91,000 |
| 50, 16 requests each | 239,000 | 842,000 |

A single client waits for its own round trip and its own `fsync` each time. With many, they share. `GET` doesn't need the disk, so it's faster.

## Break it: kill, freeze, burn

Each time, twenty clients and a full check of the history at the end:

| What happens | Longest silence | A lie? |
|---|---|---|
| `kill -9` for the leader | 490 ms | no |
| `kill -9` for all three, restart after 0.5 s | 837 ms | no |
| the leader is frozen for 1.2 s, five times | 703 ms | no |

The half second is the patience from F4.2, plus an election. If you want to be faster, you have to lower it, and then a short hiccup of the network is enough for a needless election.

That's convincing. **It's also a trap.** Let's break the store on purpose, and see whether this test notices. First, reads that don't ask around. The frozen leader wakes up and could give out old data:

```text
211254 answers in 12 s, 17604 per second
one store, one command after another, could have said all of this
```

Three runs, 628,735 answers, and not a single lie found. The moment is too short. The simulator needs one and a half seconds:

```text
$ cargo run --release --example worlds 3 1000
1 of 1000 worlds break a promise (1.5 s)
world 788: 208 operations on coffee have an order.
Then it holds Some("411."), and none of these fits:
  16236..19299  c2 get coffee  got 435.437.439.
  16510..17022  c1 get coffee  got 385.
```

Next, the store without `sync`. All three get a `kill -9` at the same time:

```text
415185 answers in 8 s, 51898 per second
one store, one command after another, could have said all of this
```

Two and a half times as fast, and no lie. Of course not. `kill -9` ends the *program*, and the operating system still has the data and writes it later. Only a power cut would show it, and in F4.5, that was 805 of 1000 worlds. Many people have tested their database with `kill -9` and believed that it's safe against power cuts.

> [!TIP]
> Before you trust a test, **break what it's supposed to check**. A test that stays green with a broken store has told you nothing about the working one. Real runs are still needed, because they check everything that the simulator only pretends: the sockets, the files, the clock. But they don't replace it.

> [!INTERVIEW]
> *"How would you convince me that your replicated store is correct?"* With three layers. The rules, checked at each step in thousands of simulated worlds. The histories, checked from outside for linearizability. And real processes that get killed and frozen, for the parts that are simulated in the other two. Then say what you *haven't* checked. Here, that's machines that lie, clocks that jump, and changing the group while it's running.

## Step 6: run it

What you have to know if this isn't on your laptop:

- **Put the machines in different places.** Three programs on one computer survive a crash of the program and nothing else. Three in one rack survive until the rack loses power.
- **Nobody outside may reach the second port.** The machines talk on port + 10,000 and believe everything they hear there, and clients don't need a password. Use a private network, or a tunnel such as WireGuard.
- **Watch whether there's a leader**, and how often the `term` goes up. A term that rises each hour means that the network or the disk is slow, long before anybody complains.
- **Watch how far each machine is behind.** Compare the `commit` of all three. If one has been dead for a week, you're one failure away from standing still.
- **Replace one at a time.** For an update, restart the followers first and the leader last, and wait each time until the machine has caught up.
- **It isn't a backup.** If somebody deletes a key by mistake, that's replicated in a millisecond as well.

## Practice

**1.** Would five machines be better than three?

:::answer
They survive the loss of two instead of one. That's worth a lot during maintenance: one is being updated, and another one may still fail. The price is that the leader sends everything to four others and waits for two of them instead of one. It doesn't get faster, since each machine does *all* the work. More machines give you more safety and never more speed. For speed, you'd split the keys among several groups, as Redis Cluster and CockroachDB do.
:::

**2.** Kill two of the three machines. The last one, if it was the leader, still says `role:leader`, and each client waits two seconds for `UNSURE`. Let it step down when it hasn't heard from a majority for a while.

:::solution
In `src/raft.rs`:

```rust
/// A leader gives up after so many rounds without a majority.
const SILENCE: u64 = 10;
```

And in `alarm`, before `self.lead(now, out)`:

```rust
if self.confirmed() < Some(self.round.saturating_sub(SILENCE)) {
    // Most of the others are gone. Tell the clients, instead of letting them wait.
    self.role = Role::Follower;
    self.leader = None;
    self.be_patient(now);
    return;
}
```

```text
$ redis-cli -p 7000 get tea
TRYAGAIN there's no leader right now
$ redis-cli -p 7000 info
role:follower
leader:unknown
```

Now the client knows at once. 0 of 20,000 worlds break a promise with this. The alarm only comes when nothing has been sent for 50 ms, so rounds that are still on their way under load don't count as silence. etcd calls this *CheckQuorum*.
:::

**3.** Someone wants to add a fourth machine and simply restarts all of them, one after the other, with a longer list. What can go wrong?

:::answer
For a while, some count to three and others to four. Two of the old kind are a majority of three, and at the same time, there can be a group that sees itself as a majority of four. The two groups don't have to share a member, and then there are two leaders in one term. That's why a change of the group has to go **through the log** itself, one machine at a time, so that everybody changes at the same place. The Raft paper describes it, and it's the best next step if you want to go on with ashkeep.
:::

## The project so far

:::solution Cargo.toml
`emberwire` is the project from level 2. Only its parser is used here.

```toml
[package]
name = "ashkeep"
version = "0.1.0"
edition = "2024"

[dependencies]
anyhow = "1.0.105"
clap = { version = "4.6.10", features = ["derive"] }
emberwire = { path = "../emberwire" }
tokio = { version = "1.55.0", features = ["rt-multi-thread", "net", "io-util", "time", "sync", "macros"] }

[dev-dependencies]
tempfile = "3.27.0"

[lints.rust]
unsafe_code = "forbid"
```
:::

:::solution src/main.rs
```rust
use anyhow::{Context, ensure};
use ashkeep::folder::Folder;
use ashkeep::node::Setup;
use ashkeep::server::serve;
use clap::Parser;
use std::hash::{BuildHasher, RandomState};
use std::net::SocketAddr;
use std::path::PathBuf;

/// One machine of a store that keeps going as long as most of its machines do.
#[derive(Parser)]
struct Args {
    /// Which of the machines this one is, from 0
    id: usize,
    /// Where all machines listen for clients. The same list, in the same order, for each of them
    #[arg(required = true)]
    machines: Vec<SocketAddr>,
    /// This machine's own folder
    #[arg(long)]
    data: PathBuf,
    /// Make a snapshot when the log has so many entries
    #[arg(long, default_value_t = 10_000)]
    keep: usize,
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let args = Args::parse();
    ensure!(
        args.id < args.machines.len(),
        "there's no machine {}",
        args.id
    );
    let folder = Folder::open(&args.data)
        .with_context(|| format!("can't use the folder {}", args.data.display()))?;
    let setup = Setup {
        id: args.id,
        machines: args.machines.len(),
        seed: RandomState::new().hash_one(()),
        at_once: 500,
        keep: args.keep,
    };
    println!("machine {} listens on {}", args.id, args.machines[args.id]);
    serve(setup, args.machines, folder)
        .await
        .with_context(|| format!("machine {} has to stop", args.id))
}
```
:::

:::solution src/server.rs
```rust
//! Puts a `Store` into the real world: a clock, a disk, and connections to machines and clients.
//!
//! One thread owns the store. Everything else only carries bytes to it and away from it.

use crate::codec::Code;
use crate::folder::Folder;
use crate::kv::{Answer, Command};
use crate::node::{ANONYMOUS, Id, Input, Node, Outbox, Reply, Request, Setup, Time};
use crate::raft::Message;
use crate::store::Store;
use emberwire::resp::{self, Parsed, Reply as _};
use std::collections::HashMap;
use std::io;
use std::net::SocketAddr;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::mpsc::{Receiver, RecvTimeoutError, Sender};
use std::sync::{Arc, mpsc as std_mpsc};
use std::time::{Duration, Instant};
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream};
use tokio::sync::{mpsc, oneshot, watch};
use tokio::time::{sleep, timeout};

/// The machines talk to each other on another port, this much higher. Redis does the same.
const PEER_PORT: u16 = 10_000;
/// How long a client waits before it hears that nothing is certain.
const PATIENCE: Duration = Duration::from_secs(2);
/// More messages than this don't wait for a slow machine. They get lost, as on any network.
const QUEUE: usize = 1_000;
/// Work on at most so many things before the next sync.
const BATCH: usize = 1_000;
const MAX_MESSAGE: usize = 512 * 1024 * 1024;

enum Event {
    Message { from: Id, message: Message },
    Request(Request, oneshot::Sender<Reply>),
}

/// What a machine says about itself.
#[derive(Debug, Clone, Default)]
struct Status {
    is_leader: bool,
    leader: Option<Id>,
    term: u64,
    commit: usize,
    in_log: usize,
}

/// What all connections share.
struct Shared {
    machines: Vec<SocketAddr>,
    events: Sender<Event>,
    status: watch::Receiver<Status>,
    next_client: AtomicU64,
}

/// Runs until the disk fails. `machines` are the addresses for clients, in the order of the ids.
pub async fn serve(setup: Setup, machines: Vec<SocketAddr>, mut folder: Folder) -> io::Result<()> {
    let id = setup.id;
    let clients = TcpListener::bind(machines[id]).await?;
    let peers = TcpListener::bind(peer_address(machines[id])).await?;
    let start = Instant::now();
    // The seed is another one each time, so the numbers for clients are as well.
    let next_client = AtomicU64::new(ANONYMOUS | setup.seed >> 1);
    let store = Store::start(setup, &mut folder, 0)?;

    let mut links = HashMap::new();
    for (to, address) in machines.iter().enumerate().filter(|(to, _)| *to != id) {
        let (sender, messages) = mpsc::channel(QUEUE);
        links.insert(to, sender);
        tokio::spawn(link(id, peer_address(*address), messages));
    }
    let (events, inbox) = std_mpsc::channel();
    let (status_sender, status) = watch::channel(Status::default());
    let (stopped_sender, mut stopped) = oneshot::channel();
    // Not a task: it waits for the disk, and that would block a thread of tokio.
    std::thread::spawn(move || {
        let result = run(store, folder, inbox, links, start, status_sender);
        let _ = stopped_sender.send(result);
    });
    let shared = Arc::new(Shared {
        machines,
        events,
        status,
        next_client,
    });
    loop {
        tokio::select! {
            result = &mut stopped => {
                return result.unwrap_or_else(|_| Err(io::Error::other("the machine panicked")));
            }
            Ok((stream, _)) = peers.accept() => {
                tokio::spawn(hear(stream, shared.clone()));
            }
            Ok((stream, _)) = clients.accept() => {
                tokio::spawn(talk(stream, shared.clone()));
            }
            else => sleep(Duration::from_millis(50)).await,
        }
    }
}

fn peer_address(mut address: SocketAddr) -> SocketAddr {
    address.set_port(address.port() + PEER_PORT);
    address
}

/// The machine itself.
fn run(
    mut store: Store,
    mut folder: Folder,
    inbox: Receiver<Event>,
    links: HashMap<Id, mpsc::Sender<Message>>,
    start: Instant,
    status: watch::Sender<Status>,
) -> io::Result<()> {
    let clock = || start.elapsed().as_millis() as Time;
    let mut waiting: HashMap<(u64, u64), oneshot::Sender<Reply>> = HashMap::new();
    loop {
        let wait = Duration::from_millis(store.deadline().saturating_sub(clock()));
        let first = match inbox.recv_timeout(wait) {
            Ok(event) => Some(event),
            Err(RecvTimeoutError::Timeout) => None,
            Err(RecvTimeoutError::Disconnected) => return Ok(()),
        };
        // While the last sync was running, more has come in. All of it shares the next one.
        let events = first.into_iter().chain(inbox.try_iter()).take(BATCH);
        let mut inputs = Vec::new();
        for event in events {
            inputs.push(match event {
                Event::Message { from, message } => Input::Message { from, message },
                Event::Request(request, reply) => {
                    waiting.insert((request.client, request.number), reply);
                    Input::Request(request)
                }
            });
        }
        inputs.push(Input::Alarm); // it looks at the clock itself
        let mut out = Outbox::default();
        store.handle(clock(), inputs, &mut folder, &mut out)?;
        for (to, message) in out.messages {
            let _ = links[&to].try_send(message);
        }
        for (client, number, reply) in out.replies {
            if let Some(waiting) = waiting.remove(&(client, number)) {
                let _ = waiting.send(reply);
            }
        }
        let raft = &store.raft;
        if !raft.is_leader() {
            waiting.clear(); // the next leader may finish them, but nobody here will know
        }
        status.send_replace(Status {
            is_leader: raft.is_leader(),
            leader: raft.leader,
            term: raft.term,
            commit: raft.commit,
            in_log: raft.len(),
        });
    }
}

/// Carries messages to one other machine, and connects again for as long as it takes.
async fn link(own: Id, to: SocketAddr, mut messages: mpsc::Receiver<Message>) {
    while !messages.is_closed() {
        let _ = carry(own, to, &mut messages).await;
        sleep(Duration::from_millis(100)).await;
        while messages.try_recv().is_ok() {} // too old to be of use
    }
}

async fn carry(own: Id, to: SocketAddr, messages: &mut mpsc::Receiver<Message>) -> io::Result<()> {
    let mut stream = timeout(PATIENCE, TcpStream::connect(to)).await??;
    stream.set_nodelay(true)?;
    stream.write_all(&own.to_bytes()).await?;
    let mut bytes = Vec::new();
    while let Some(message) = messages.recv().await {
        bytes.clear();
        message.to_bytes().write_with_len(&mut bytes);
        while bytes.len() < 1024 * 1024
            && let Ok(message) = messages.try_recv()
        {
            message.to_bytes().write_with_len(&mut bytes);
        }
        timeout(PATIENCE, stream.write_all(&bytes)).await??;
    }
    Ok(())
}

trait WithLen {
    fn write_with_len(&self, out: &mut Vec<u8>);
}

impl WithLen for Vec<u8> {
    fn write_with_len(&self, out: &mut Vec<u8>) {
        self.len().write(out);
        out.extend_from_slice(self);
    }
}

/// Takes in what another machine sends.
async fn hear(mut stream: TcpStream, shared: Arc<Shared>) -> io::Result<()> {
    let from = stream.read_u64_le().await? as Id;
    if from >= shared.machines.len() {
        return Err(io::ErrorKind::InvalidData.into());
    }
    let mut bytes = Vec::new();
    loop {
        let len = stream.read_u64_le().await? as usize;
        if len > MAX_MESSAGE {
            return Err(io::ErrorKind::InvalidData.into());
        }
        bytes.resize(len, 0);
        stream.read_exact(&mut bytes).await?;
        let message = Message::from_bytes(&bytes).ok_or(io::ErrorKind::InvalidData)?;
        let event = Event::Message { from, message };
        shared.events.send(event).map_err(io::Error::other)?;
    }
}

/// What a client will hear, once it's known.
enum Later {
    Now(Vec<u8>),
    Then(oneshot::Receiver<Reply>, fn(Answer, &mut Vec<u8>)),
}

/// Serves one client. It may send many requests without waiting for the answers.
async fn talk(mut stream: TcpStream, shared: Arc<Shared>) -> io::Result<()> {
    stream.set_nodelay(true)?;
    let client = shared.next_client.fetch_add(1, Ordering::Relaxed);
    let mut number = 0;
    let (mut input, mut out) = (Vec::new(), Vec::new());
    loop {
        input.reserve(16 * 1024);
        if stream.read_buf(&mut input).await? == 0 {
            return Ok(());
        }
        let mut answers = Vec::new();
        let mut used = 0;
        let broken = loop {
            match resp::parse(&input[used..]) {
                Ok(Parsed::Request { args, used: len }) => {
                    number += 1;
                    answers.push(shared.answer(&args, client, number));
                    used += len;
                }
                Ok(Parsed::Incomplete { .. }) => break None,
                Err(error) => break Some(error),
            }
        };
        input.drain(..used);
        for answer in answers {
            match answer {
                Later::Now(bytes) => out.extend(bytes),
                Later::Then(reply, write) => match timeout(PATIENCE, reply).await {
                    Ok(Ok(Reply::Done(answer))) => write(answer, &mut out),
                    Ok(Ok(Reply::NotMe(leader))) => shared.redirect(leader, &mut out),
                    // Too late, or this machine isn't the leader any more.
                    _ => out.error("UNSURE no majority in time, so it may still happen or not"),
                },
            }
        }
        if let Some(error) = broken {
            out.error(&format!("ERR {error}"));
            return stream.write_all(&out).await;
        }
        stream.write_all(&out).await?;
        out.clear();
    }
}

impl Shared {
    fn answer(&self, args: &[&[u8]], client: u64, number: u64) -> Later {
        let mut out = Vec::new();
        let words: Result<Vec<&str>, _> = args.iter().map(|arg| str::from_utf8(arg)).collect();
        let Ok(words) = words else {
            out.error("ERR only text, please");
            return Later::Now(out);
        };
        let (name, rest) = words.split_first().unwrap_or((&"", &[]));
        match (name.to_ascii_uppercase().as_str(), rest) {
            ("PING", []) => out.simple("PONG"),
            ("COMMAND", _) => out.array(0), // redis-cli asks this first
            ("INFO", _) => out.bulk(self.info().as_bytes()),
            // A request with a name, which a client can send again without fear.
            ("ONCE", [client, number, command @ ..]) => {
                if let (Ok(client @ 0..ANONYMOUS), Ok(number @ 1..)) =
                    (client.parse(), number.parse())
                    && let Some((command, _)) = parse(command)
                {
                    return self.ask(client, number, command, |answer, out| match answer {
                        Some(value) => out.bulk(value.as_bytes()),
                        None => out.nil(),
                    });
                }
                out.error("ERR it's ONCE client number, and then GET, SET or APPEND");
            }
            _ => match parse(&words) {
                Some((command, write)) => return self.ask(client, number, command, write),
                None => out.error(&format!("ERR unknown command, or not like that: {name}")),
            },
        }
        Later::Now(out)
    }

    fn ask(&self, client: u64, number: u64, command: Command, write: Write) -> Later {
        let (sender, reply) = oneshot::channel();
        let request = Request {
            client,
            number,
            command,
        };
        // If the machine has stopped, the receiver hears it.
        let _ = self.events.send(Event::Request(request, sender));
        Later::Then(reply, write)
    }

    fn redirect(&self, leader: Option<Id>, out: &mut Vec<u8>) {
        match leader {
            Some(id) => out.error(&format!("MOVED 0 {}", self.machines[id])),
            None => out.error("TRYAGAIN there's no leader right now"),
        }
    }

    fn info(&self) -> String {
        let status = self.status.borrow().clone();
        let leader = status.leader.map(|id| self.machines[id].to_string());
        format!(
            "role:{}\r\nleader:{}\r\nterm:{}\r\ncommit:{}\r\nin_log:{}\r\n",
            if status.is_leader {
                "leader"
            } else {
                "follower"
            },
            leader.as_deref().unwrap_or("unknown"),
            status.term,
            status.commit,
            status.in_log,
        )
    }
}

type Write = fn(Answer, &mut Vec<u8>);

/// One of the commands that go through the log, and how Redis would answer it.
fn parse(words: &[&str]) -> Option<(Command, Write)> {
    let (name, rest) = words.split_first()?;
    match (name.to_ascii_uppercase().as_str(), rest) {
        ("GET", [key]) => Some((
            Command::Get {
                key: key.to_string(),
            },
            |answer, out| match answer {
                Some(value) => out.bulk(value.as_bytes()),
                None => out.nil(),
            },
        )),
        ("SET", [key, value]) => Some((
            Command::Set {
                key: key.to_string(),
                value: value.to_string(),
            },
            |_, out| out.simple("OK"),
        )),
        ("APPEND", [key, value]) => Some((
            Command::Append {
                key: key.to_string(),
                value: value.to_string(),
            },
            |answer, out| out.int(answer.map_or(0, |value| value.len() as i64)),
        )),
        _ => None,
    }
}
```
:::

:::solution src/store.rs
```rust
//! A machine with everything: the log that all agree on, and the data that follows from it.

use crate::codec::{Code, code_fields};
use crate::disk::Disk;
use crate::journal::{frame, replay};
use crate::kv::{Answer, Command, Kv};
use crate::node::{ANONYMOUS, Input, Node, Outbox, Reply, Request, Setup, Time};
use crate::raft::{Change, Index, Message, Raft};
use std::collections::{BTreeMap, VecDeque};
use std::io;

/// What follows from the log. Every machine that has run the same entries has the same.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct State {
    kv: Kv,
    /// The last request of each client, and what came out.
    sessions: BTreeMap<u64, (u64, Answer)>,
}

code_fields!(State { kv, sessions });

impl State {
    /// Runs a request, unless it has been run before. `None` if the client has long moved on.
    fn run(&mut self, request: &Request) -> Option<Answer> {
        if request.client >= ANONYMOUS {
            return Some(self.kv.run(&request.command));
        }
        let session = self.sessions.entry(request.client).or_default();
        if request.number > session.0 {
            *session = (request.number, self.kv.run(&request.command));
        }
        (request.number == session.0).then(|| session.1.clone())
    }
}

/// A read that waits until its answer is sure to be fresh.
struct Read {
    request: Request,
    /// The leader must still have been the leader in this round,
    round: u64,
    /// and must have run the log up to here.
    index: Index,
}

pub struct Store {
    pub raft: Raft,
    pub state: State,
    /// Up to here, the log is in `state`.
    applied: Index,
    keep: usize,
    reads: VecDeque<Read>,
}

impl Store {
    fn ask(&mut self, request: Request, changes: &mut Vec<Change>, out: &mut Out) {
        if !self.raft.is_leader() {
            let reply = Reply::NotMe(self.raft.leader);
            out.replies.push((request.client, request.number, reply));
        } else if let Command::Get { .. } = request.command {
            let (round, index) = self.raft.read();
            self.reads.push_back(Read {
                request,
                round,
                index,
            });
        } else {
            self.raft.propose(Some(request), changes);
        }
    }

    /// Writes down what has changed. Only after this may anybody hear of it.
    fn save(&mut self, changes: Vec<Change>, disk: &mut dyn Disk) -> io::Result<()> {
        let is_all = |change: &Change| matches!(change, Change::Snapshot { .. });
        if changes.iter().any(is_all) {
            disk.replace(&frame(&self.raft.everything()))
        } else if !changes.is_empty() {
            disk.append(&frame(&changes))?;
            disk.sync()
        } else {
            Ok(())
        }
    }

    /// Runs what has become final. The leader sends the answers.
    fn apply(&mut self, out: &mut Out) {
        let (last, state) = self.raft.snapshot();
        if self.applied < last.index {
            self.state = State::from_bytes(state).expect("a snapshot that a machine made");
            self.applied = last.index;
        }
        while self.applied < self.raft.commit {
            self.applied += 1;
            let Some(request) = &self.raft.entry(self.applied).request else {
                continue;
            };
            let answer = self.state.run(request);
            if let Some(answer) = answer
                && self.raft.is_leader()
            {
                let reply = Reply::Done(answer);
                out.replies.push((request.client, request.number, reply));
            }
        }
    }

    /// Puts a snapshot in place of a long log.
    fn compact(&mut self, disk: &mut dyn Disk) -> io::Result<()> {
        if self.raft.len() < self.keep || self.applied == self.raft.snapshot().0.index {
            return Ok(());
        }
        let state = self.state.to_bytes().into();
        self.raft.compact(self.applied, state);
        disk.replace(&frame(&self.raft.everything()))
    }

    fn answer_reads(&mut self, out: &mut Out) {
        let Some(confirmed) = self.raft.confirmed() else {
            self.reads.clear(); // not the leader any more, and the clients will ask again
            return;
        };
        let is_ready = |read: &mut Read| read.round <= confirmed && read.index <= self.applied;
        while let Some(read) = self.reads.pop_front_if(is_ready) {
            let Request {
                client,
                number,
                command,
            } = read.request;
            let reply = Reply::Done(self.state.kv.run(&command));
            out.replies.push((client, number, reply));
        }
    }
}

type Out = Outbox<Message>;

impl Node for Store {
    type Message = Message;

    fn start(setup: Setup, disk: &mut dyn Disk, now: Time) -> io::Result<Self> {
        let file = disk.read()?;
        let (changes, good) = replay(&file)?;
        if good < file.len() {
            disk.replace(&file[..good])?;
        }
        Ok(Store {
            keep: setup.keep,
            raft: Raft::start(setup, &changes, now),
            state: State::default(),
            applied: 0,
            reads: VecDeque::new(),
        })
    }

    fn deadline(&self) -> Time {
        self.raft.deadline
    }

    fn handle(
        &mut self,
        now: Time,
        inputs: Vec<Input<Message>>,
        disk: &mut dyn Disk,
        out: &mut Out,
    ) -> io::Result<()> {
        let mut changes = Vec::new();
        let mut asked = false;
        for input in inputs {
            match input {
                Input::Alarm => self.raft.alarm(now, &mut changes, out),
                Input::Message { from, message } => {
                    self.raft.receive(now, from, message, &mut changes, out)
                }
                Input::Request(request) => {
                    self.ask(request, &mut changes, out);
                    asked = true;
                }
            }
        }
        if asked && self.raft.is_leader() {
            self.raft.lead(now, out); // one message and one sync, for all requests together
        }
        self.save(changes, disk)?;
        self.apply(out);
        self.answer_reads(out);
        self.compact(disk)
    }
}
```
:::

:::solution examples/storm.rs
```rust
//! Many clients at once, each repeating a request until it's answered, and then the checker.
//! storm SECONDS CLIENTS ADDRESS...

use ashkeep::check::find_lie;
use ashkeep::client::Client;
use ashkeep::kv::Command;
use ashkeep::random::Random;
use ashkeep::sim::Operation;
use std::hash::{BuildHasher, RandomState};
use std::thread;
use std::time::{Duration, Instant};

fn main() {
    let mut args = std::env::args().skip(1);
    let mut number = || args.next()?.parse::<u64>().ok();
    let (Some(seconds), Some(clients)) = (number(), number()) else {
        panic!("storm SECONDS CLIENTS ADDRESS...");
    };
    let addresses: Vec<String> = args.collect();
    let start = Instant::now();
    let end = start + Duration::from_secs(seconds);
    let run = RandomState::new().hash_one(()) >> 2; // other clients and other keys in each run
    let live = &|id: u64| {
        let mut client = Client::new(run + id, addresses.clone());
        let mut random = Random::new(run + id);
        let mut history = Vec::new();
        for number in 1.. {
            let key = format!("{run}:{}", random.within(0..10));
            let value = format!("{id}-{number}.");
            let command = match random.within(0..4) {
                0 | 1 => Command::Get { key },
                2 => Command::Append { key, value },
                _ => Command::Set { key, value },
            };
            let called = start.elapsed().as_micros() as u64;
            let answer = client.insist(number, &command, end);
            let returned = answer.map(|answer| (start.elapsed().as_micros() as u64, answer));
            let is_over = returned.is_none();
            history.push(Operation {
                client: id,
                command,
                called,
                returned,
            });
            if is_over {
                break;
            }
        }
        history
    };
    let history: Vec<Operation> = thread::scope(|scope| {
        let threads: Vec<_> = (0..clients)
            .map(|id| scope.spawn(move || live(id)))
            .collect();
        let histories = threads.into_iter().map(|thread| thread.join().unwrap());
        histories.flatten().collect()
    });

    let mut answers: Vec<_> = history
        .iter()
        .filter_map(|o| Some(o.returned.as_ref()?.0))
        .collect();
    answers.sort_unstable();
    let count = answers.len();
    println!(
        "{count} answers in {seconds} s, {} per second",
        count as u64 / seconds
    );
    let pairs = answers.windows(2).map(|pair| (pair[1] - pair[0], pair[0]));
    if let Some((gap, at)) = pairs.max() {
        let (gap, at) = (gap / 1_000, at as f64 / 1e6);
        println!("the longest silence: {gap} ms, from second {at:.1}");
    }
    match find_lie(&history) {
        None => println!("one store, one command after another, could have said all of this"),
        Some(lie) => println!("a lie! {lie}"),
    }
}
```
:::

:::solution tests/real.rs
```rust
//! Three real programs, and the one in charge gets killed.

use ashkeep::client::Client;
use ashkeep::kv::Command;
use std::net::TcpListener;
use std::process::{Child, Command as Program};
use std::time::{Duration, Instant};

/// Kills the program when the test ends, however it ends.
struct Machine(Child);

impl Drop for Machine {
    fn drop(&mut self) {
        let _ = self.0.kill(); // on Unix, that's kill -9
        let _ = self.0.wait();
    }
}

/// An address on which nobody listens, and nobody does 10,000 ports further up.
fn free_address() -> String {
    loop {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let port = listener.local_addr().unwrap().port();
        // The system hands out high numbers, so use the lower one of the pair.
        if port > 20_000 && TcpListener::bind(("127.0.0.1", port - 10_000)).is_ok() {
            return format!("127.0.0.1:{}", port - 10_000);
        }
    }
}

#[test]
fn a_killed_leader_takes_nothing_with_it() {
    let folder = tempfile::tempdir().unwrap();
    let addresses: Vec<String> = (0..3).map(|_| free_address()).collect();
    let start = |id: usize| {
        let program = Program::new(env!("CARGO_BIN_EXE_ashkeep"))
            .arg(id.to_string())
            .args(&addresses)
            .arg("--data")
            .arg(folder.path().join(id.to_string()))
            .args(["--keep", "50"])
            .spawn();
        Some(Machine(program.unwrap()))
    };
    let mut machines: Vec<_> = (0..3).map(start).collect();

    let mut client = Client::new(1, addresses.clone());
    let end = Instant::now() + Duration::from_secs(30);
    let (key, mut expected) = ("all".to_owned(), String::new());
    for number in 1..=300 {
        let value = format!("{number}.");
        expected += &value;
        let key = key.clone();
        let answer = client.insist(number, &Command::Append { key, value }, end);
        assert_eq!(answer.expect("an answer in time").as_ref(), Some(&expected));
        if number % 100 == 50 {
            let leader = addresses.iter().position(|a| a == client.at()).unwrap();
            machines[leader] = None;
        }
        if number % 100 == 90 {
            for (id, machine) in machines.iter_mut().enumerate() {
                if machine.is_none() {
                    *machine = start(id);
                }
            }
        }
    }
}
```
:::

:::solution New in src/codec.rs
`bool` and `Result` are written like `Option`: one byte that says which case it is. And the messages, with `code_variants` in the `pub(crate) use` line:

```rust
impl Code for bool {
    fn write(&self, out: &mut Vec<u8>) {
        out.push(u8::from(*self));
    }

    fn read(from: &mut &[u8]) -> Option<Self> {
        match u8::read(from)? {
            0 => Some(false),
            1 => Some(true),
            _ => None,
        }
    }
}
```

```rust
impl<T: Code, E: Code> Code for Result<T, E> {
    fn write(&self, out: &mut Vec<u8>) {
        match self {
            Ok(value) => {
                out.push(0);
                value.write(out);
            }
            Err(error) => {
                out.push(1);
                error.write(out);
            }
        }
    }

    fn read(from: &mut &[u8]) -> Option<Self> {
        match u8::read(from)? {
            0 => T::read(from).map(Ok),
            1 => E::read(from).map(Err),
            _ => None,
        }
    }
}
```

```rust
code_fields!(Message { term, body });

code_variants!(Body {
    0 => Vote { last },
    1 => Voted { yes },
    2 => Append { previous, entries, commit, round },
    3 => Snapshot { last, state, round },
    4 => Appended { result, round },
```

(and the closing `});`)
:::

:::solution Changes in the other files
`src/lib.rs` gets `client`, `folder` and `server`. In `src/node.rs`, `handle` takes `inputs: Vec<Input<Self::Message>>`, and there's this constant:

```rust
/// Clients from this number on never repeat a request, so nobody has to remember their last one.
pub const ANONYMOUS: u64 = 1 << 63;
```

In `src/raft.rs`, `read` no longer starts the round itself:

```rust
/// For the leader: a read may be answered once this round, the next one, is `confirmed` and
/// the log has been run up to this index. `lead` starts the round.
pub fn read(&self) -> (u64, Index) {
    // `commit` isn't enough: a new leader doesn't know yet what else is final.
    (self.round + 1, self.last_index())
}
```

In `src/sim.rs`, a `Machine` has an `inbox` and `is_busy`, `Faults` has `busy` (0 in `NONE`, and `random.within(0..20)` in `of_world`), and there's an event `Ready`, which sets `is_busy` to `false` and calls `work`:

```rust
/// Sometimes a machine is busy for a while, and then it finds many things at once.
fn give(&mut self, id: Id, input: Input<N::Message>) {
    if self.machines[id].node.is_none() {
        return; // it's off, so nobody is listening
    }
    self.machines[id].inbox.push(input);
    if !self.machines[id].is_busy && self.random.percent(self.faults.busy) {
        self.machines[id].is_busy = true;
        let pause = self.random.within(1..30);
        self.plan(pause, id, Event::Ready);
    }
    if !self.machines[id].is_busy {
        self.work(id);
    }
}

/// Lets a node work on what has come in, and sends what it wants to send.
fn work(&mut self, id: Id) {
    let machine = &mut self.machines[id];
    let Some(node) = &mut machine.node else {
        return;
    };
    let inputs = std::mem::take(&mut machine.inbox);
    let mut out = Outbox::default();
    let result = node.handle(self.now, inputs, &mut machine.disk, &mut out);
    if result.is_err() {
        self.crash(id);
        return;
    }
    self.set_alarm(id);
```

The rest of `work` is what `give` did before. A crash also empties the `inbox`.
:::

## Self-check

> [!CHECK]
> - Why does the store have a thread of its own, and why does it need no lock?
> - Why may the network code throw messages away?
> - What's the difference between `TRYAGAIN` and `UNSURE`?
> - Which two broken stores passed the test with real programs, and why?

## Checkpoint

That's the last lesson of this track. Look back at how far it goes: from a parser that copies nothing, to a server that runs for weeks, to a runtime in raw memory, to a store that keeps its word while its machines die.

One thing was the same on all four levels. You wrote down **what must always be true**, then tried to break it, and measured instead of believing. That works in every language and in every system, and it's what separates a program that runs from one that you can rely on.

Where to go from here? Give ashkeep a changing group, or put it on `cinderloop` from level 3. Read the source code of `etcd`'s Raft: you'll know your way around. Or take a tool that you use every day, and find out what it promises.
