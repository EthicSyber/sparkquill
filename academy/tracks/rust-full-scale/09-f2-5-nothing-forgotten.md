---
title: "F2.5: Nothing is forgotten"
group: "Level 2: Running (emberwire)"
summary: "Keep a journal, so that every change that was answered survives a crash. Do it without making everybody wait for the disk, and prove it by killing the real server again and again."
tags: [rust, storage, performance]
---
## What you'll build

```text
$ emberwire --journal data.journal
listening on 127.0.0.1:6380
```

You store something, kill the server the hard way, start it again, and everything is there. A test does exactly this, fifteen times in a row, and each time in the middle of its work:

```text
round 0: 16 answered
round 1: 43 answered
round 2: 89 answered
round 3: 137 answered
```

## What you'll learn

- Writing changes to the end of a file, and reading them back
- What "it's written" really means, and what `fsync` costs
- **Group commit**: one trip to the disk for a hundred clients
- Telling an unfinished write from a damaged file
- Stopping in order: finish what has begun, then close

## The plan

The simplest thing would be to write all the data into a file from time to time. Then a crash costs everything since the last time. So instead, write down **each change**, at the end of one file, *before* the client hears "OK". That's a journal. When the server starts, it reads the journal from the beginning and does everything again.

What does it look like inside? You already have a format for changes, with lengths, and a parser for it that's tested down to the last cut. The journal is simply a file full of requests:

```text
*3\r\n$3\r\nSET\r\n$3\r\ntea\r\n$5\r\ngreen\r\n
```

You can read it with `less`, and if you know the trick, you can even send it to a server with `nc`.

## Step 1: write down what happened, not what was asked

```bash
cargo add clap -F derive
cargo add tokio -F signal
cargo add tokio-util -F rt
cargo add --dev tempfile
```

`SET code 4711 EX 30` must not go into the journal like that. Read again tomorrow, it would live for another thirty seconds. And `INCR` depends on what was there before.

```rust
/// Always with the moment and never with "in five seconds", so it can be run again at any time.
fn write_set(out: &mut Vec<u8>, key: &[u8], value: &[u8], expires: Option<Millis>) {
    out.array(if expires.is_some() { 5 } else { 3 });
    out.bulk(b"SET");
    out.bulk(key);
    out.bulk(value);
    if let Some(at) = expires {
        out.bulk(b"PXAT");
        out.bulk(at.to_string().as_bytes());
    }
}
```

So the journal knows only two changes: `SET`, with the finished value and the *moment* when it expires, and `DEL`. `Db` collects them where the change happens, in `put` and `remove`. These are the two doors from F2.3, and now they pay off a second time: a new command can't forget the journal, because it has to go through them.

`PXAT`, "expires at this millisecond", is a real Redis option. It's new in `command.rs`, together with a type that keeps the two meanings of a number apart:

```rust
/// A deadline, as the client says it.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum When {
    In(Millis),
    At(Millis),
}

impl When {
    pub fn at(self, now: Millis) -> Millis {
        match self {
            When::In(lives) => now + lives,
            When::At(at) => at,
        }
    }
}
```

## Step 2: when is it on the disk?

`file.write_all(...)` gives the bytes to the operating system, which writes them to the disk when it suits it. If your program crashes, nothing is lost, because the system still has the bytes. If the *power* fails, up to half a minute can be gone.

`file.sync_data()` waits until the disk says "I have it". That's the real promise, and it's expensive: from a tenth of a millisecond to ten milliseconds, depending on the disk.

## Break it: everybody waits for the disk

The obvious code locks the database, runs the command, writes, syncs and unlocks. It's correct. With 50 clients that all store something:

```text
50 clients, sync inside the lock:     6,800 SET a second, half of them wait over 7.2 ms
```

Without a journal it was 156,000. The disk manages about 7,000 syncs a second, each client needs one, and all of them wait in one line.

But why does each one need its own? A sync covers *everything* that was written before it. While the disk is busy with the first one, 49 more changes arrive. Write those together, and sync them **once**.

```text
50 clients, one sync for all who wait:   77,000 SET a second, half of them wait over 0.5 ms
```

Eleven times as many, with exactly the same promise. This is called **group commit**, and every serious database does it. The nice thing is that nobody has to choose the size of the group. The more clients there are, the more gather during one sync.

## Step 3: the writer's thread

```rust
/// Hands changes to the writer. Call it while the database is locked, so that the order is right.
/// Returns the position that has to be safe before anybody hears about what the database holds.
pub fn append(&self, changes: &[u8]) -> u64 {
    let mut pending = self.shared.pending();
    if !changes.is_empty() {
        pending.bytes.extend_from_slice(changes);
        pending.end += changes.len() as u64;
        self.shared.wake.notify_one();
    }
    pending.end
}

/// Waits until everything up to `position` is as safe as was promised.
pub async fn safe(&self, position: u64) -> io::Result<()> {
    if self.sync == Sync::Second {
        return Ok(());
    }
    let mut safe = self.safe.clone();
    let reached = safe.wait_for(|safe| *safe >= position).await;
    reached.map_err(|_| io::Error::other("the journal can't be written"))?;
    Ok(())
}
```

`append` copies the changes into a buffer and returns at once, with a **position**: "when everything up to here is safe, yours is too". It's called while the database is locked, so the order in the file is the order in which things happened. The lock is open again long before the disk has done anything.

```rust
/// The writer's thread. While it waits for the disk, the next changes pile up, and go out together.
fn write(mut file: File, shared: &Shared, sync: Sync, safe: &watch::Sender<u64>) -> io::Result<()> {
    const SECOND: Duration = Duration::from_secs(1);
    /// Waiting for the disk makes batches by itself. Where nobody waits, this does.
    const PAUSE: Duration = Duration::from_millis(5);
    let mut batch = Vec::new();
    let mut synced = Instant::now();
    let mut dirty = false;
    loop {
        if sync == Sync::Second {
            thread::sleep(PAUSE);
        }
        let (end, closing) = {
            let idle = |pending: &mut Pending| pending.bytes.is_empty() && !pending.closing;
            let pending = shared.pending();
            let mut pending = if dirty {
                let left = SECOND.saturating_sub(synced.elapsed());
                let waited = shared.wake.wait_timeout_while(pending, left, idle);
                waited.unwrap_or_else(PoisonError::into_inner).0
            } else {
                let waited = shared.wake.wait_while(pending, idle);
                waited.unwrap_or_else(PoisonError::into_inner)
            };
            batch.clear();
            std::mem::swap(&mut batch, &mut pending.bytes);
            (pending.end, pending.closing)
        };
        file.write_all(&batch)?;
        dirty |= !batch.is_empty();
        if dirty && (sync == Sync::Always || closing || synced.elapsed() >= SECOND) {
            file.sync_data()?;
            synced = Instant::now();
            dirty = false;
        }
        safe.send_replace(end);
        if closing {
            return Ok(());
        }
    }
}
```

It's a real thread and not a task, because `sync_data` blocks. In a task, it would take one of `tokio`'s few threads away from hundreds of clients.

- The `Condvar` lets the thread sleep until there's something to do. Then `swap` takes the *whole* buffer, and an empty one stays behind. The lock is held for just this swap.
- A `watch` channel carries one number, the safe position, to everybody who waits. Whoever sees a number that's large enough goes on.

`Sync::Second` is a weaker promise: one sync per second. Losing power can then cost the last second, and it's more than four times as fast with a single client. Many people want exactly this for a cache or a counter. Offer it, but **give it a name that says what it does**, and make the safe one the default.

## Step 4: say nothing too early

In `conn.rs`, this is between answering and sending:

```rust
let (progress, position) = session.answer(&input, &mut out);
if let Some(journal) = &shared.journal {
    journal.safe(position).await?;
}
```

It looks as if only those who changed something would have to wait. Look at `session.answer`, though: it returns a position *always*, even after a `GET`.

```rust
// Even without a change of its own: the answers may show what another client has just changed.
let changes = db.take_changes();
let position = (shared.journal.as_ref()).map_or(0, |journal| journal.append(&changes));
(progress, position)
```

Think it through. Client A stores `paid = yes`. It's in memory, and the disk is still busy. Client B reads `paid`, gets `yes`, and sends out the parcel. Then the power fails. After the restart, `paid` isn't there, and A never got an "OK". For the server, everything is in order. But B has seen something that never happened.

So the rule is: **no answer leaves the server before everything it could be based on is safe.** For a `GET` without any writing around it, the position has long been safe, and nobody waits.

The first version of this lesson had one more hole. When a batch ended with nonsense, the answers before it were sent *without* waiting, because the error took a different path out of the function. That's why the position now stands next to the `Result` and not inside it. An error in the last request doesn't make the earlier ones less true.

## Step 5: start again

```rust
/// Runs every change in the file again. An unfinished one at the end is cut off.
fn load(path: &Path, db: &mut Db) -> io::Result<u64> {
    let mut file = match File::open(path) {
        Ok(file) => file,
        Err(error) if error.kind() == ErrorKind::NotFound => return Ok(0),
        Err(error) => return Err(error),
    };
    let (mut input, mut at, mut need) = (Vec::new(), 0, 1);
    loop {
        let more = (&mut file).take(1 << 20).read_to_end(&mut input)?;
        if more == 0 {
            break;
        }
        if input.len() < need {
            continue;
        }
        let mut used = 0;
        need = loop {
            let damaged = |what: &dyn std::fmt::Display| {
                let place = at + used as u64;
                io::Error::new(
                    ErrorKind::InvalidData,
                    format!("damaged at byte {place}: {what}"),
                )
            };
            match parse(&input[used..]).map_err(|error| damaged(&error))? {
                Parsed::Request { args, used: len } => {
                    match Command::parse(&args) {
                        Ok(Command::Data(data)) => db.run(&data, 0, &mut Vec::new()),
                        _ => return Err(damaged(&"not a change")),
                    }
                    used += len;
                }
                Parsed::Incomplete { need } => break need,
            }
        };
        db.take_changes();
        input.drain(..used);
        at += used as u64;
    }
    if !input.is_empty() {
        eprintln!(
            "journal: cut off {} unfinished bytes at the end",
            input.len()
        );
        let file = OpenOptions::new().write(true).open(path)?;
        file.set_len(at)?;
        file.sync_all()?;
    }
    Ok(at)
}
```

Two things can be wrong with the file, and they're treated in opposite ways:

- **The end is missing.** That's normal. The server died in the middle of writing, and nobody was told "OK" for this change. Cut it off, say so, and go on. If you left it there, the next change would be written behind half a request, and the *next* start would find nonsense.
- **There's nonsense in the middle.** That must never happen, so it's a broken disk, or somebody has edited the file. Don't guess and don't repair. Say where it is, change nothing, and don't start. A server that quietly throws away half its data is worse than one that's down.

The parser gives you this difference for free: `Incomplete` and `ProtocolError`.

The journal only ever grows. After a million `INCR`, it has a million lines for one number. So when it's opened, `shrink` writes a new file with only what's still there. The order matters: write the new file under another name, **sync it**, and only then rename it over the old one, because renaming happens completely or not at all. The last sync is for the folder, which has to remember the new name.

> [!NOTE]
> This server only shrinks when it starts. A server that runs for a year needs to do it while it's working. Redis starts a second process for that, and it writes the new file while the first one goes on and keeps a list of what changes meanwhile.

## Step 6: stop in order

Ctrl+C, or the signal from the system, must not cut anything off:

```rust
pub async fn run(self, listener: TcpListener) -> io::Result<()> {
    let places = Arc::new(Semaphore::new(self.limits.clients));
    let grace = self.limits.write;
    let shared = Arc::new(Shared {
        db: Mutex::new(self.db),
        hub: Arc::default(),
        limits: self.limits,
        journal: self.journal,
        stop: self.stop.clone(),
    });
    let clients = TaskTracker::new();
    let sweeper = tokio::spawn(sweep(Arc::clone(&shared)));
    loop {
        let accepted = tokio::select! {
            accepted = listener.accept() => accepted,
            () = self.stop.cancelled() => break,
        };
        let stream = match accepted {
            Ok((stream, _)) => stream,
            Err(error) => {
                // Usually too many open files. Going round at full speed wouldn't help.
                eprintln!("can't accept a client: {error}");
                sleep(Duration::from_millis(100)).await;
                continue;
            }
        };
        let place = Arc::clone(&places).try_acquire_owned();
        clients.spawn(welcome(stream, place.ok(), Arc::clone(&shared)));
    }

    drop(listener);
    clients.close();
    if timeout(grace, clients.wait()).await.is_err() {
        eprintln!("{} clients didn't finish in time", clients.len());
    }
    sweeper.abort();
    let _ = sweeper.await;
    shared.journal.as_ref().map_or(Ok(()), Journal::close)
}
```

First, no new clients. Then each connection finishes what it's doing: in `conn.rs`, `stop.cancelled()` is a branch only where the connection *waits* for a request, so one that has begun is always answered. The `TaskTracker` waits for all of them, but not for ever. The journal comes last, because the others still need it.

It works the other way round, too. If the *disk* is full, the writer's thread ends with an error and calls `failed`, and that cancels the same token. The server stops, and the last clients get a closed connection instead of an "OK" that isn't true.

## Step 7: prove it

```rust
fn whatever_was_answered_survives_a_kill() {
    const INCR: &[u8] = b"*2\r\n$4\r\nINCR\r\n$1\r\nn\r\n";
    let dir = tempdir().unwrap();
    let path = dir.path().join("a.journal");
    let mut last = 0;
    for round in 0..15 {
        let (mut child, mut stream) = start(&path);
        stream.write_all(INCR).unwrap();
        let mut answers = BufReader::new(stream.try_clone().unwrap());
        let first = number(&mut answers).unwrap();
        // One more than the last answer may have been written, without anybody hearing of it.
        assert!(
            first == last + 1 || first == last + 2,
            "{last}, then {first}"
        );
        last = first;
        std::thread::scope(|scope| {
            scope.spawn(|| {
                std::thread::sleep(Duration::from_millis(5 + 3 * round));
                child.kill().unwrap();
            });
            while stream.write_all(INCR).is_ok()
                && let Some(n) = number(&mut answers)
            {
                last = n;
            }
        });
        child.wait().unwrap();
        eprintln!("round {round}: {last} answered");
    }
}
```

It starts the *real* program, counts up as fast as possible and kills it with `kill`, which gives it no chance to clean up. After the restart, the counter must go on where it was. It may be one further: the change was in the file, and the answer didn't make it out any more. Clients have to live with that. **No answer means "I don't know", and never "it didn't happen".**

The second test cuts the file at every single byte and checks that exactly the finished changes are there:

```rust
fn a_file_that_was_cut_anywhere_holds_every_finished_change() {
    let dir = tempdir().unwrap();
    let path = dir.path().join("a.journal");
    let mut db = Db::default();
    let (mut bytes, mut states) = (Vec::new(), vec![(0, contents(&db))]);
    for line in [
        "SET a 1",
        "SET b hello PXAT 99999999999999",
        "INCR a",
        "DEL b",
    ] {
        run(&mut db, line);
        bytes.extend(db.take_changes());
        states.push((bytes.len(), contents(&db)));
    }
    for cut in 0..=bytes.len() {
        fs::write(&path, &bytes[..cut]).unwrap();
        let (found, journal) = open(&path).unwrap();
        journal.close().unwrap();
        let (end, expected) = states.iter().rfind(|(end, _)| *end <= cut).unwrap();
        assert_eq!(&contents(&found), expected, "cut at {cut}");
        assert_eq!(fs::metadata(&path).unwrap().len(), *end as u64);
    }
}
```

> [!WARNING]
> Be honest about what a test shows. After `kill`, the operating system is still alive and writes what it has. So this test would pass *without* `sync_data`. It proves that nothing is answered before it's written, and that starting again works. For the power failure, you'd need a disk that you can cut off. Level 4 builds one, in memory.

> [!INTERVIEW]
> *"What does a database promise when it says 'committed'?"* That the change survives a crash *and* a power failure. So it was synced, or it's on several machines. Then ask back whether that's switched on. Several well-known systems have a faster and weaker setting, and for some it's the default. Knowing which one you run is worth more than knowing the theory.

## Practice

**1.** What would happen if `append` were called *after* the database is unlocked?

:::answer
Two clients set the same key. A comes first and B second, so memory holds B's value. Then B is faster at the journal, and the file says B, then A. After a restart, the value is A's. Everything looks fine until the next crash, and nobody will ever connect the two. That's why the order must be fixed under the *same* lock.
:::

**2.** The journal stores the result of `INCR` as a `SET`. Redis writes the `INCR` itself. What speaks for each?

:::answer
A `SET` can be run twice and gives the same result. That makes mistakes with "was this one already in there?" harmless. The `INCR` is shorter when the value is long, and with `APPEND` the difference is large: adding a byte to a value of 8 MB would write 8 MB with our way. That's why databases often write down small changes and protect themselves against running them twice, with a number for each one.
:::

**3.** `Second` also uses the journal's thread, and it pauses for 5 ms before each round. Why?

:::answer
With `Always`, the sync itself makes everybody wait, and the next group gathers meanwhile. With `Second`, there's no wait in most rounds, so the thread would write each tiny change on its own, as fast as it can, and take processor time and locks away from the clients. With the short pause, it writes a few thousand of them together.
:::

## The project so far

:::solution src/journal.rs
```rust
//! Every change, in a file, so that a crash forgets nothing it has promised.

use crate::command::Command;
use crate::db::{Db, now};
use crate::resp::{Parsed, parse};
use std::fs::{self, File, OpenOptions};
use std::io::{self, BufWriter, ErrorKind, Read, Write};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError};
use std::thread::{self, JoinHandle};
use std::time::{Duration, Instant};
use tokio::sync::watch;

/// When a change counts as safe.
#[derive(Debug, Clone, Copy, PartialEq, Eq, clap::ValueEnum)]
pub enum Sync {
    /// Before anybody hears about it. Nothing is ever lost.
    Always,
    /// Once a second. Losing power can cost the last second.
    Second,
}

/// Positions are counted in bytes since the program started.
pub struct Journal {
    shared: Arc<Shared>,
    safe: watch::Receiver<u64>,
    sync: Sync,
    writer: Mutex<Option<JoinHandle<io::Result<()>>>>,
}

#[derive(Default)]
struct Shared {
    pending: Mutex<Pending>,
    wake: Condvar,
}

#[derive(Default)]
struct Pending {
    bytes: Vec<u8>,
    end: u64,
    closing: bool,
}

impl Shared {
    fn pending(&self) -> MutexGuard<'_, Pending> {
        self.pending.lock().unwrap_or_else(PoisonError::into_inner)
    }
}

impl Journal {
    /// Reads the file and starts writing at its end. `failed` is called if writing fails later.
    pub fn open(
        path: &Path,
        sync: Sync,
        failed: impl FnOnce() + Send + 'static,
    ) -> io::Result<(Db, Self)> {
        let lock = File::create(with_suffix(path, ".lock"))?;
        lock.try_lock()
            .map_err(|_| io::Error::other("another program is using this journal"))?;
        let mut db = Db::default();
        let size = load(path, &mut db)?;
        if size > 1 << 20 {
            shrink(path, &db, size)?;
        }
        let file = OpenOptions::new().append(true).create(true).open(path)?;
        sync_folder(path)?;

        let shared = Arc::new(Shared::default());
        let (sender, safe) = watch::channel(0);
        let writer = {
            let shared = Arc::clone(&shared);
            thread::spawn(move || {
                let _lock = lock; // held as long as this thread writes
                let result = write(file, &shared, sync, &sender);
                if result.is_err() {
                    failed();
                }
                result
            })
        };
        let journal = Journal {
            shared,
            safe,
            sync,
            writer: Mutex::new(Some(writer)),
        };
        Ok((db, journal))
    }

    /// Hands changes to the writer. Call it while the database is locked, so that the order is right.
    /// Returns the position that has to be safe before anybody hears about what the database holds.
    pub fn append(&self, changes: &[u8]) -> u64 {
        let mut pending = self.shared.pending();
        if !changes.is_empty() {
            pending.bytes.extend_from_slice(changes);
            pending.end += changes.len() as u64;
            self.shared.wake.notify_one();
        }
        pending.end
    }

    /// Waits until everything up to `position` is as safe as was promised.
    pub async fn safe(&self, position: u64) -> io::Result<()> {
        if self.sync == Sync::Second {
            return Ok(());
        }
        let mut safe = self.safe.clone();
        let reached = safe.wait_for(|safe| *safe >= position).await;
        reached.map_err(|_| io::Error::other("the journal can't be written"))?;
        Ok(())
    }

    /// Writes what's left and closes the file. After this, nothing becomes safe any more.
    pub fn close(&self) -> io::Result<()> {
        self.shared.pending().closing = true;
        self.shared.wake.notify_one();
        let mut writer = self.writer.lock().unwrap_or_else(PoisonError::into_inner);
        match writer.take().map(JoinHandle::join) {
            Some(Ok(result)) => result,
            _ => Err(io::Error::other("the journal's thread has died")),
        }
    }
}

/// The writer's thread. While it waits for the disk, the next changes pile up, and go out together.
fn write(mut file: File, shared: &Shared, sync: Sync, safe: &watch::Sender<u64>) -> io::Result<()> {
    const SECOND: Duration = Duration::from_secs(1);
    /// Waiting for the disk makes batches by itself. Where nobody waits, this does.
    const PAUSE: Duration = Duration::from_millis(5);
    let mut batch = Vec::new();
    let mut synced = Instant::now();
    let mut dirty = false;
    loop {
        if sync == Sync::Second {
            thread::sleep(PAUSE);
        }
        let (end, closing) = {
            let idle = |pending: &mut Pending| pending.bytes.is_empty() && !pending.closing;
            let pending = shared.pending();
            let mut pending = if dirty {
                let left = SECOND.saturating_sub(synced.elapsed());
                let waited = shared.wake.wait_timeout_while(pending, left, idle);
                waited.unwrap_or_else(PoisonError::into_inner).0
            } else {
                let waited = shared.wake.wait_while(pending, idle);
                waited.unwrap_or_else(PoisonError::into_inner)
            };
            batch.clear();
            std::mem::swap(&mut batch, &mut pending.bytes);
            (pending.end, pending.closing)
        };
        file.write_all(&batch)?;
        dirty |= !batch.is_empty();
        if dirty && (sync == Sync::Always || closing || synced.elapsed() >= SECOND) {
            file.sync_data()?;
            synced = Instant::now();
            dirty = false;
        }
        safe.send_replace(end);
        if closing {
            return Ok(());
        }
    }
}

/// Runs every change in the file again. An unfinished one at the end is cut off.
fn load(path: &Path, db: &mut Db) -> io::Result<u64> {
    let mut file = match File::open(path) {
        Ok(file) => file,
        Err(error) if error.kind() == ErrorKind::NotFound => return Ok(0),
        Err(error) => return Err(error),
    };
    let (mut input, mut at, mut need) = (Vec::new(), 0, 1);
    loop {
        let more = (&mut file).take(1 << 20).read_to_end(&mut input)?;
        if more == 0 {
            break;
        }
        if input.len() < need {
            continue;
        }
        let mut used = 0;
        need = loop {
            let damaged = |what: &dyn std::fmt::Display| {
                let place = at + used as u64;
                io::Error::new(
                    ErrorKind::InvalidData,
                    format!("damaged at byte {place}: {what}"),
                )
            };
            match parse(&input[used..]).map_err(|error| damaged(&error))? {
                Parsed::Request { args, used: len } => {
                    match Command::parse(&args) {
                        Ok(Command::Data(data)) => db.run(&data, 0, &mut Vec::new()),
                        _ => return Err(damaged(&"not a change")),
                    }
                    used += len;
                }
                Parsed::Incomplete { need } => break need,
            }
        };
        db.take_changes();
        input.drain(..used);
        at += used as u64;
    }
    if !input.is_empty() {
        eprintln!(
            "journal: cut off {} unfinished bytes at the end",
            input.len()
        );
        let file = OpenOptions::new().write(true).open(path)?;
        file.set_len(at)?;
        file.sync_all()?;
    }
    Ok(at)
}

/// Writes a new journal with only what's still there, if that saves at least half.
fn shrink(path: &Path, db: &Db, size: u64) -> io::Result<()> {
    let temp = with_suffix(path, ".new");
    let mut out = BufWriter::new(File::create(&temp)?);
    db.write_all(now(), &mut out)?;
    let file = out.into_inner().map_err(|error| error.into_error())?;
    if file.metadata()?.len() > size / 2 {
        return fs::remove_file(&temp);
    }
    file.sync_all()?;
    fs::rename(&temp, path)?;
    sync_folder(path)
}

fn with_suffix(path: &Path, suffix: &str) -> PathBuf {
    let mut name = path.as_os_str().to_owned();
    name.push(suffix);
    name.into()
}

/// A new name in a folder is only safe once the folder itself is on the disk.
fn sync_folder(path: &Path) -> io::Result<()> {
    if cfg!(unix) {
        let folder = path.parent().filter(|p| !p.as_os_str().is_empty());
        File::open(folder.unwrap_or(Path::new(".")))?.sync_all()?;
    }
    Ok(())
}
```
:::

:::solution src/db.rs
```rust
//! The data. No network, no files, no clock: whoever calls says what time it is.

use crate::command::Data;
use crate::resp::Reply;
use std::collections::{BTreeSet, HashMap};
use std::io::{self, Write};
use std::sync::Arc;
use std::time::SystemTime;

/// Milliseconds since 1970.
pub type Millis = u64;

pub fn now() -> Millis {
    let since = SystemTime::now().duration_since(SystemTime::UNIX_EPOCH);
    since.map_or(0, |time| time.as_millis() as Millis)
}

struct Value {
    bytes: Box<[u8]>,
    /// From this moment on, the value isn't there any more.
    expires: Option<Millis>,
}

#[derive(Default)]
pub struct Db {
    values: HashMap<Arc<[u8]>, Value>,
    /// The same keys again, the next one to expire first. Only those that expire.
    deadlines: BTreeSet<(Millis, Arc<[u8]>)>,
    /// What has changed since `take_changes`, as requests that lead to the same data.
    changes: Vec<u8>,
}

impl Db {
    /// Runs one command and writes its answer.
    pub fn run(&mut self, command: &Data<'_>, now: Millis, out: &mut Vec<u8>) {
        match *command {
            Data::Get(key) => match self.get(key, now) {
                Some(value) => out.bulk(&value.bytes),
                None => out.nil(),
            },
            Data::Set {
                key,
                value,
                expires,
            } => {
                self.put(key, value.into(), expires.map(|when| when.at(now)));
                out.simple("OK");
            }
            Data::Del(keys) => {
                let gone = keys.iter().filter(|key| self.remove(key, now));
                out.int(gone.count() as i64);
            }
            Data::Exists(keys) => {
                let there = keys.iter().filter(|key| self.get(key, now).is_some());
                out.int(there.count() as i64);
            }
            Data::Incr(key) => match self.incr(key, now) {
                Some(number) => out.int(number),
                None => out.error("ERR value is not an integer or out of range"),
            },
            Data::Expire(key, when) => {
                out.int(self.change_deadline(key, now, Some(when.at(now))));
            }
            Data::Persist(key) => out.int(self.change_deadline(key, now, None)),
            Data::Ttl(key) => out.int(match self.get(key, now) {
                None => -2,
                Some(Value { expires: None, .. }) => -1,
                Some(Value {
                    expires: Some(at), ..
                }) => (at - now).div_ceil(1000) as i64,
            }),
            Data::Size => out.int(self.values.len() as i64),
        }
    }

    /// The only way to read a value: an expired one is never seen, even if it's still there.
    fn get(&self, key: &[u8], now: Millis) -> Option<&Value> {
        let value = self.values.get(key)?;
        value.expires.is_none_or(|at| at > now).then_some(value)
    }

    /// The only way to store one: both collections change together.
    fn put(&mut self, key: &[u8], bytes: Box<[u8]>, expires: Option<Millis>) {
        write_set(&mut self.changes, key, &bytes, expires);
        let key = self.forget(key).map_or_else(|| key.into(), |(key, _)| key);
        if let Some(at) = expires {
            self.deadlines.insert((at, Arc::clone(&key)));
        }
        self.values.insert(key, Value { bytes, expires });
    }

    fn forget(&mut self, key: &[u8]) -> Option<(Arc<[u8]>, Value)> {
        let (key, value) = self.values.remove_entry(key)?;
        if let Some(at) = value.expires {
            self.deadlines.remove(&(at, Arc::clone(&key)));
        }
        Some((key, value))
    }

    /// Whether it was there.
    fn remove(&mut self, key: &[u8], now: Millis) -> bool {
        let there = self.get(key, now).is_some();
        if there {
            self.changes.array(2);
            self.changes.bulk(b"DEL");
            self.changes.bulk(key);
        }
        self.forget(key);
        there
    }

    fn change_deadline(&mut self, key: &[u8], now: Millis, expires: Option<Millis>) -> i64 {
        if self.get(key, now).is_none() {
            return 0;
        }
        if let Some((key, value)) = self.forget(key) {
            self.put(&key, value.bytes, expires);
        }
        1
    }

    fn incr(&mut self, key: &[u8], now: Millis) -> Option<i64> {
        let (old, expires) = match self.get(key, now) {
            Some(value) => (
                str::from_utf8(&value.bytes).ok()?.parse().ok()?,
                value.expires,
            ),
            None => (0_i64, None),
        };
        let new = old.checked_add(1)?;
        self.put(key, new.to_string().into_bytes().into(), expires);
        Some(new)
    }

    pub fn take_changes(&mut self) -> Vec<u8> {
        std::mem::take(&mut self.changes)
    }

    /// Writes requests that lead to the data as it is now.
    pub fn write_all(&self, now: Millis, out: &mut impl Write) -> io::Result<()> {
        let mut request = Vec::new();
        for (key, value) in &self.values {
            if self.get(key, now).is_some() {
                request.clear();
                write_set(&mut request, key, &value.bytes, value.expires);
                out.write_all(&request)?;
            }
        }
        Ok(())
    }

    /// Removes up to `max` expired values and returns how many it were.
    pub fn sweep(&mut self, now: Millis, max: usize) -> usize {
        for done in 0..max {
            match self.deadlines.pop_first() {
                Some((at, key)) if at <= now => {
                    self.values.remove(&key);
                }
                Some(later) => {
                    self.deadlines.insert(later);
                    return done;
                }
                None => return done,
            }
        }
        max
    }
}

/// Always with the moment and never with "in five seconds", so it can be run again at any time.
fn write_set(out: &mut Vec<u8>, key: &[u8], value: &[u8], expires: Option<Millis>) {
    out.array(if expires.is_some() { 5 } else { 3 });
    out.bulk(b"SET");
    out.bulk(key);
    out.bulk(value);
    if let Some(at) = expires {
        out.bulk(b"PXAT");
        out.bulk(at.to_string().as_bytes());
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

pub(crate) struct Session {
    shared: Arc<Shared>,
    /// Only for a client that has subscribed to something.
    pub mailbox: Option<Mailbox>,
}

impl Session {
    pub fn new(shared: Arc<Shared>) -> Self {
        Session {
            shared,
            mailbox: None,
        }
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
        let progress = answer(input, out, |command, out| match *command {
            Command::Subscribe(channels) => self.subscribe(channels, out),
            Command::Unsubscribe(channels) => self.unsubscribe(channels, out),
            Command::Ping(None) => out.simple("PONG"),
            Command::Ping(Some(text)) => out.bulk(text),
            _ if self.mailbox.is_some() => {
                out.error("ERR only SUBSCRIBE, UNSUBSCRIBE and PING are allowed while listening");
            }
            Command::Publish(channel, message) => {
                out.int(shared.hub.publish(channel, message) as i64);
            }
            Command::Data(ref data) => db.run(data, now, out),
        });
        // Even without a change of its own: the answers may show what another client has just changed.
        let changes = db.take_changes();
        let position = (shared.journal.as_ref()).map_or(0, |journal| journal.append(&changes));
        (progress, position)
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
use tokio::time::{sleep, timeout};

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
        if input.len() >= need {
            let (progress, position) = session.answer(&input, &mut out);
            if let Some(journal) = &shared.journal {
                journal.safe(position).await?;
            }
            match progress {
                Ok(Progress { used, need: more }) => {
                    input.drain(..used);
                    need = more;
                }
                Err(error) => {
                    out.error(&format!("ERR {error}"));
                    return timeout(limits.write, stream.write_all(&out)).await?;
                }
            }
        }
        timeout(limits.write, stream.write_all(&out)).await??;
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

:::solution src/server.rs
```rust
//! Takes clients in, up to a limit.

use crate::conn;
use crate::db::{Db, now};
use crate::hub::Hub;
use crate::journal::Journal;
use std::io;
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
use std::time::Duration;
use tokio::io::AsyncWriteExt;
use tokio::net::{TcpListener, TcpStream};
use tokio::sync::{OwnedSemaphorePermit, Semaphore};
use tokio::task::yield_now;
use tokio::time::{MissedTickBehavior, interval, sleep, timeout};
use tokio_util::sync::CancellationToken;
use tokio_util::task::TaskTracker;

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
            stop: self.stop.clone(),
        });
        let clients = TaskTracker::new();
        let sweeper = tokio::spawn(sweep(Arc::clone(&shared)));
        loop {
            let accepted = tokio::select! {
                accepted = listener.accept() => accepted,
                () = self.stop.cancelled() => break,
            };
            let stream = match accepted {
                Ok((stream, _)) => stream,
                Err(error) => {
                    // Usually too many open files. Going round at full speed wouldn't help.
                    eprintln!("can't accept a client: {error}");
                    sleep(Duration::from_millis(100)).await;
                    continue;
                }
            };
            let place = Arc::clone(&places).try_acquire_owned();
            clients.spawn(welcome(stream, place.ok(), Arc::clone(&shared)));
        }

        drop(listener);
        clients.close();
        if timeout(grace, clients.wait()).await.is_err() {
            eprintln!("{} clients didn't finish in time", clients.len());
        }
        sweeper.abort();
        let _ = sweeper.await;
        shared.journal.as_ref().map_or(Ok(()), Journal::close)
    }
}

async fn welcome(mut stream: TcpStream, place: Option<OwnedSemaphorePermit>, shared: Arc<Shared>) {
    let Some(_place) = place else {
        let sorry = stream.write_all(b"-ERR max number of clients reached\r\n");
        let _ = timeout(Duration::from_secs(1), sorry).await;
        return;
    };
    if let Err(error) = conn::talk(stream, shared).await
        && error.kind() != io::ErrorKind::ConnectionReset
    {
        eprintln!("client gone: {error}");
    }
}
```
:::

:::solution src/main.rs
```rust
use clap::Parser;
use emberwire::db::Db;
use emberwire::journal::{Journal, Sync};
use emberwire::server::{Limits, Server};
use std::io;
use std::net::SocketAddr;
use std::path::PathBuf;
use tokio::net::TcpListener;
use tokio_util::sync::CancellationToken;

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
}

#[tokio::main]
async fn main() -> io::Result<()> {
    let args = Args::parse();
    let stop = CancellationToken::new();
    let (db, journal) = match &args.journal {
        None => (Db::default(), None),
        Some(path) => {
            let failed = stop.clone();
            let (db, journal) = Journal::open(path, args.sync, move || failed.cancel())?;
            (db, Some(journal))
        }
    };
    let listener = TcpListener::bind(args.listen).await?;
    println!("listening on {}", listener.local_addr()?);
    tokio::spawn({
        let stop = stop.clone();
        async move {
            stop_signal().await;
            stop.cancel();
        }
    });
    let server = Server {
        limits: Limits::default(),
        db,
        journal,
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

:::solution tests/journal.rs
```rust
#![allow(clippy::unwrap_used)]

use emberwire::command::Command;
use emberwire::db::Db;
use emberwire::journal::{Journal, Sync};
use emberwire::resp::{Parsed, parse};
use std::fs;
use std::path::Path;
use tempfile::tempdir;

fn run(db: &mut Db, line: &str) -> String {
    let words: Vec<&[u8]> = line.split(' ').map(str::as_bytes).collect();
    let Command::Data(data) = Command::parse(&words).unwrap() else {
        panic!("{line} doesn't only need the data");
    };
    let mut out = Vec::new();
    db.run(&data, 1000, &mut out);
    String::from_utf8(out).unwrap()
}

/// Everything in it, in a fixed order.
fn contents(db: &Db) -> Vec<String> {
    let mut text = Vec::new();
    db.write_all(1000, &mut text).unwrap();
    let (mut rest, mut all) = (&text[..], Vec::new());
    while let Ok(Parsed::Request { args, used }) = parse(rest) {
        all.push(args.join(&b' ').escape_ascii().to_string());
        rest = &rest[used..];
    }
    all.sort();
    all
}

fn open(path: &Path) -> std::io::Result<(Db, Journal)> {
    Journal::open(path, Sync::Always, || {})
}

#[test]
fn everything_is_there_again() {
    let dir = tempdir().unwrap();
    let path = dir.path().join("a.journal");
    let (mut db, journal) = open(&path).unwrap();
    for line in [
        "SET a 1",
        "SET b 2 PXAT 99999999999999",
        "INCR a",
        "DEL c",
        "SET d 4",
        "DEL d",
        "EXPIRE a 100",
    ] {
        run(&mut db, line);
        journal.append(&db.take_changes());
    }
    assert!(
        open(&path).is_err(),
        "two programs must not share one journal"
    );
    journal.close().unwrap();
    let (again, journal) = open(&path).unwrap();
    assert_eq!(contents(&again), contents(&db));
    journal.close().unwrap();
}

#[test]
fn a_file_that_was_cut_anywhere_holds_every_finished_change() {
    let dir = tempdir().unwrap();
    let path = dir.path().join("a.journal");
    let mut db = Db::default();
    let (mut bytes, mut states) = (Vec::new(), vec![(0, contents(&db))]);
    for line in [
        "SET a 1",
        "SET b hello PXAT 99999999999999",
        "INCR a",
        "DEL b",
    ] {
        run(&mut db, line);
        bytes.extend(db.take_changes());
        states.push((bytes.len(), contents(&db)));
    }
    for cut in 0..=bytes.len() {
        fs::write(&path, &bytes[..cut]).unwrap();
        let (found, journal) = open(&path).unwrap();
        journal.close().unwrap();
        let (end, expected) = states.iter().rfind(|(end, _)| *end <= cut).unwrap();
        assert_eq!(&contents(&found), expected, "cut at {cut}");
        assert_eq!(fs::metadata(&path).unwrap().len(), *end as u64);
    }
}

#[test]
fn damage_in_the_middle_is_reported_and_nothing_is_changed() {
    let dir = tempdir().unwrap();
    let path = dir.path().join("a.journal");
    let text = b"*2\r\n$3\r\nDEL\r\n$1\r\na\r\n\0\0\0\0*2\r\n$3\r\nDEL\r\n$1\r\nb\r\n";
    fs::write(&path, text).unwrap();
    let error = open(&path).err().unwrap().to_string();
    assert!(error.starts_with("damaged at byte 20"), "{error}");
    assert_eq!(fs::read(&path).unwrap(), text);
}

#[test]
fn a_file_full_of_old_values_shrinks_when_it_is_opened() {
    let dir = tempdir().unwrap();
    let path = dir.path().join("a.journal");
    let (mut db, journal) = open(&path).unwrap();
    for _ in 0..60_000 {
        run(&mut db, "INCR n");
    }
    journal.append(&db.take_changes());
    journal.close().unwrap();
    assert!(fs::metadata(&path).unwrap().len() > 1 << 20);
    let (mut db, journal) = open(&path).unwrap();
    journal.close().unwrap();
    assert!(fs::metadata(&path).unwrap().len() < 100);
    assert_eq!(run(&mut db, "GET n"), "$5\r\n60000\r\n");
}
```
:::

:::solution tests/crash.rs
```rust
//! Starts the real program and stops it, politely or not.
#![allow(clippy::unwrap_used)]

use std::io::{BufRead, BufReader, Read, Write};
use std::net::TcpStream;
use std::path::Path;
use std::process::{Child, Command, Stdio};
use std::time::Duration;
use tempfile::tempdir;

/// The real program, on a port of its own.
fn start(path: &Path) -> (Child, TcpStream) {
    let mut child = Command::new(env!("CARGO_BIN_EXE_emberwire"))
        .args(["--listen", "127.0.0.1:0", "--journal"])
        .arg(path)
        .stdout(Stdio::piped())
        .spawn()
        .unwrap();
    let mut line = String::new();
    BufReader::new(child.stdout.as_mut().unwrap())
        .read_line(&mut line)
        .unwrap();
    let address = line.trim().strip_prefix("listening on ").expect(&line);
    let stream = TcpStream::connect(address).unwrap();
    stream
        .set_read_timeout(Some(Duration::from_secs(10)))
        .unwrap();
    (child, stream)
}

fn number(stream: &mut impl BufRead) -> Option<u64> {
    let mut line = String::new();
    stream.read_line(&mut line).ok()?;
    line.strip_prefix(':')?.strip_suffix("\r\n")?.parse().ok()
}

#[test]
fn whatever_was_answered_survives_a_kill() {
    const INCR: &[u8] = b"*2\r\n$4\r\nINCR\r\n$1\r\nn\r\n";
    let dir = tempdir().unwrap();
    let path = dir.path().join("a.journal");
    let mut last = 0;
    for round in 0..15 {
        let (mut child, mut stream) = start(&path);
        stream.write_all(INCR).unwrap();
        let mut answers = BufReader::new(stream.try_clone().unwrap());
        let first = number(&mut answers).unwrap();
        // One more than the last answer may have been written, without anybody hearing of it.
        assert!(
            first == last + 1 || first == last + 2,
            "{last}, then {first}"
        );
        last = first;
        std::thread::scope(|scope| {
            scope.spawn(|| {
                std::thread::sleep(Duration::from_millis(5 + 3 * round));
                child.kill().unwrap();
            });
            while stream.write_all(INCR).is_ok()
                && let Some(n) = number(&mut answers)
            {
                last = n;
            }
        });
        child.wait().unwrap();
        eprintln!("round {round}: {last} answered");
    }
}

#[cfg(unix)]
#[test]
fn it_ends_politely_when_asked() {
    let dir = tempdir().unwrap();
    let (mut child, mut stream) = start(&dir.path().join("a.journal"));
    let kill = Command::new("kill").arg(child.id().to_string()).status();
    assert!(kill.unwrap().success());
    assert_eq!(stream.read(&mut [0; 10]).unwrap(), 0);
    assert!(child.wait().unwrap().success());
}
```
:::

## Self-check

> [!CHECK]
> - What's the difference between a crash of the program and a power failure, for bytes that were written and not synced?
> - Why does group commit get better with more clients?
> - Why does a `GET` wait for the journal, too?
> - What do you do with half a change at the end of the file, and what with nonsense in the middle?

## Checkpoint

You can kill `emberwire` whenever you like, and it keeps every promise it has made. Next, in [F2.6](/tracks/rust-full-scale/f2-6-in-production), it goes to a real machine, where strangers knock and somebody wants to know at night whether it's all right.
