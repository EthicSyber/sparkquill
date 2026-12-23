---
title: "R11: kiln, a store that survives a crash"
group: "Part 3: Networked and shipped"
summary: "Build a small database in one file: write at the end and never over old data, find everything again after a power cut, clean up without stopping, and prove it by cutting the file at every single byte."
labs: [rust-cargo-workflow]
---
## What you'll build

`kiln` is a key-value store. You give it a key and a value, and it gives you the value back, tomorrow and after a crash:

```text
$ kiln pantry.kiln set tea green
$ kiln pantry.kiln set tea black
$ kiln pantry.kiln get tea
black
$ kiln pantry.kiln list
tea
```

It's a library of about 320 lines with a small command line on top. The design is called a **log-structured store**. The same idea is inside Bitcask, Kafka and, with more layers, RocksDB.

## What you'll learn

- Why "write the file again" is slow **and** dangerous
- An **append-only log** with an index in memory
- Checksums, and telling an unfinished write from real damage
- What `write` promises, what `sync_data` promises, and what that costs
- Replacing a file in one step
- File locks, and `Drop` as a way to let go of things
- Testing against a model, at every byte, and with `kill`

## Step 1: the obvious way

Keep a `HashMap`, and write all of it to a JSON file at every change:

```rust
map.insert(key, value);
fs::write("store.json", serde_json::to_string(&map)?)?;
```

Changing one entry of 10,000 takes 2.3 milliseconds, because the other 9,999 are written again too. With ten times the entries, it takes ten times as long.

The bigger problem is hidden in `fs::write`. It first makes the file **empty** and then fills it. If the power goes in between, you haven't lost the last change. You've lost everything.

[R7](/tracks/rust-tools/r07-tripwire) saves its baseline in a safer way, through a temporary file. That cures the danger, but not the speed.

## Step 2: only ever write at the end

Here's the other idea. **Never change anything in the file.** Every `set` adds a record at the end. So does every `delete`, with a record that says "gone". The newest record of a key is the one that counts:

```text
byte 0          byte 24          byte 48
┌──────────────┬────────────────┬──────────────┐
│ tea = green  │ tea = black    │ milk = ...   │  → new records go here
└──────────────┴────────────────┴──────────────┘
  old, ignored   ▲                ▲
index:     tea ──┘        milk ───┘
```

- **Writing** is one short write at the end, however big the store is.
- **Reading** uses an index in memory: a map from each key to the place of its newest record. That's one jump and one read.
- **Opening** reads the file once from start to end and builds the index again.
- **A crash** can only hurt the end of the file. What was finished yesterday isn't touched by a write today.

The price: all keys have to fit into memory, and the file grows with every change until somebody cleans up (step 6).

```bash
cargo new --lib kiln && cd kiln
cargo add anyhow crc32fast thiserror
cargo add --dev proptest serde_json tempfile
```

## Step 3: a record that can be checked

```rust
//! How one record looks in the file.
//!
//! ```text
//! head check (4) | key length (4) | value length (4) | body check (4) | key | value
//! ```

pub const HEAD: usize = 16;
pub const MAX_KEY: usize = 1024;
pub const MAX_VALUE: usize = 16 * 1024 * 1024;
const DELETED: u32 = u32::MAX; // stands where the value's length would be

pub struct Head {
    pub key_len: usize,
    /// `None` for a record that says "this key was deleted".
    pub value_len: Option<usize>,
    body_check: u32,
}

impl Head {
    /// `None` if these bytes were never written as a head, or have changed since.
    pub fn parse(bytes: &[u8; HEAD]) -> Option<Self> {
        let number = |at: usize| {
            u32::from_le_bytes([bytes[at], bytes[at + 1], bytes[at + 2], bytes[at + 3]])
        };
        if crc32fast::hash(&bytes[4..]) != number(0) {
            return None;
        }
        let value_len = (number(8) != DELETED).then_some(number(8) as usize);
        let head = Head {
            key_len: number(4) as usize,
            value_len,
            body_check: number(12),
        };
        (head.key_len <= MAX_KEY && value_len.unwrap_or(0) <= MAX_VALUE).then_some(head)
    }

    pub fn body_len(&self) -> usize {
        self.key_len + self.value_len.unwrap_or(0)
    }

    pub fn matches(&self, body: &[u8]) -> bool {
        crc32fast::hash(body) == self.body_check
    }
}

/// The bytes for one record. `None` as the value means "deleted".
pub fn encode(key: &[u8], value: Option<&[u8]>) -> Vec<u8> {
    let body = [key, value.unwrap_or_default()].concat();
    let value_len = value.map_or(DELETED, |v| v.len() as u32);
    let mut record = vec![0; 4];
    record.extend((key.len() as u32).to_le_bytes());
    record.extend(value_len.to_le_bytes());
    record.extend(crc32fast::hash(&body).to_le_bytes());
    let check = crc32fast::hash(&record[4..]);
    record[..4].copy_from_slice(&check.to_le_bytes());
    record.extend(body);
    record
}
```

A **checksum** is a short number worked out from the data. If any of the data changes, the number doesn't fit any more. CRC-32 is quick and finds accidents. It's no protection against a person who changes the data on purpose, because they can work out a new one too.

Why two of them? Imagine that one bit flips in "value length", and 5 becomes 5,000,005. A reader who believes that jumps far past the end of the file. It would think the last record is unfinished and throw away everything from here on. So the head has a check of its own, and the length is believed only when that fits.

`to_le_bytes` fixes the byte order, so a file made on one computer can be read on every other.

## Step 4: open it, and find the end

```rust
/// Read the whole file once, to find out where the newest record of each key is.
fn replay(&mut self) -> Result<()> {
    let size = self.file.metadata()?.len();
    let mut input = BufReader::with_capacity(1 << 20, self.file.try_clone()?);
    input.seek(SeekFrom::Start(0))?;
    let mut body = Vec::new();
    while self.end < size {
        let left = size - self.end;
        if left < HEAD as u64 {
            break; // unfinished
        }
        let mut bytes = [0; HEAD];
        input.read_exact(&mut bytes)?;
        let Some(head) = Head::parse(&bytes) else {
            if bytes == [0; HEAD] && only_zeros(&mut input)? {
                break; // the file had grown already, but its contents never arrived
            }
            return Err(KilnError::Damaged(self.end));
        };
        let len = (HEAD + head.body_len()) as u64;
        if left < len {
            break; // unfinished
        }
        body.resize(head.body_len(), 0);
        input.read_exact(&mut body)?;
        if !head.matches(&body) {
            if left == len {
                break; // the last record: unfinished
            }
            return Err(KilnError::Damaged(self.end));
        }
        let place = Place {
            offset: self.end,
            len,
        };
        self.remember(&body[..head.key_len], head.value_len.map(|_| place));
        self.end += len;
    }
    self.cut_off = size - self.end;
    if self.cut_off > 0 {
        self.file.set_len(self.end)?;
        self.file.sync_all()?;
    }
    Ok(())
}
```

This is the heart of the program. Four things can be wrong, and there are two answers to them:

| What it finds | What it means | What it does |
|---|---|---|
| fewer bytes than a head or a body needs | the write was cut short | cut it off, carry on |
| the last record, with a wrong body check | the write was cut short | cut it off, carry on |
| nothing but zeros up to the end | the file system made room, and the data never came | cut it off, carry on |
| anything wrong **before** the end | real damage: a failing disk, or another program | stop with an error, change nothing |

An unfinished record at the end is normal. The program that wrote it never got as far as saying "it's safe", so nobody was promised anything. A wrong record in the *middle* was finished once. Leaving it out quietly would mean losing data that somebody relies on. So `kiln` refuses to open the file, and it leaves it exactly as it is, because the owner may want to rescue the rest.

```text
$ kiln cut.kiln list
removed an unfinished record of 21 bytes at the end
milk
$ kiln damaged.kiln list
Error: can't open damaged.kiln

Caused by:
    the file is damaged at byte 0
```

> [!PITFALL]
> `body.resize(head.body_len(), 0)` reserves memory because a file says so. That's only all right because `Head::parse` refuses lengths over a limit, and because `left < len` was checked first.

## Step 5: write, and wait for the disk

```rust
fn append(&mut self, record: &[u8]) -> Result<Place> {
    if self.broken {
        return Err(KilnError::Broken);
    }
    if let Err(e) = self.file.write_all(record) {
        // Half a record may be in the file. Take it out, or stop writing.
        self.broken = self.file.set_len(self.end).is_err();
        return Err(e.into());
    }
    let place = Place {
        offset: self.end,
        len: record.len() as u64,
    };
    self.end += place.len;
    Ok(place)
}

/// Wait until everything is on the disk.
pub fn sync(&mut self) -> Result<()> {
    if let Err(e) = self.file.sync_data() {
        self.broken = true; // nobody can say what's on the disk now
        return Err(e.into());
    }
    Ok(())
}
```

**When is data safe?** `write_all` hands it to the operating system, which keeps it in memory for a while. If your *program* dies now, nothing is lost. If the *computer* loses power, it is. `sync_data` waits until the disk has it.

| | Time for each |
|---|---|
| JSON file with 10,000 entries | 2.3 ms |
| `set` | 1.2 µs |
| `set` and `sync` | 248 µs |
| `get` | 1.3 µs |

Those are from `cargo run --release --example compare` on a server's fast disk. On a laptop, `sync` can take several milliseconds. So `kiln` leaves the choice to you: sync after every change if each one matters, or after a hundred if you can repeat the last hundred.

**And if a write fails?** With a full disk, half a record may be in the file. The next record would come after that half, and `open` would call it damage. So `append` cuts the half off again. If even that fails, the store marks itself as broken and takes no more changes.

> [!PITFALL]
> If `sync_data` fails, don't just call it again. On Linux, the second call can return `Ok` although the data never reached the disk, because the system has already given up on it. PostgreSQL had exactly this problem for twenty years. The only safe answer is to stop writing, open the file again and see what's there.

## Step 6: clean up

After 200,000 changes to 10,000 keys, the file has 24.8 MB, and only 1.2 MB of that are needed. `compact` writes the needed records to a new file:

```rust
/// Write a new file with only the newest record of each key, and swap it in.
pub fn compact(&mut self) -> Result<()> {
    let temp = with_suffix(&self.path, ".new");
    let mut output = BufWriter::new(File::create(&temp)?);
    for key in self.index.keys() {
        let value = self.get(key)?;
        output.write_all(&encode(key, value.as_deref()))?;
    }
    output
        .into_inner()
        .map_err(|e| e.into_error())?
        .sync_all()?;
    fs::rename(&temp, &self.path)?;
    self.broken = true; // until the new file is open
    sync_folder(&self.path)?;

    self.file = OpenOptions::new()
        .read(true)
        .append(true)
        .open(&self.path)?;
    self.index.clear();
    (self.end, self.live) = (0, 0);
    self.replay()?;
    self.broken = false;
    Ok(())
}
```

The order of the lines is what makes it safe. At every moment, the name `pantry.kiln` belongs to a complete file:

1. Write the new file under another name. A crash here leaves a useless `.new` file, and the next `compact` writes over it.
2. `sync_all`, **before** the rename. Otherwise the new name could reach the disk before the contents do.
3. `rename` swaps them in one step.
4. Sync the folder. A name is stored in the folder and not in the file, so the folder has to reach the disk as well.

It takes 25 ms for this store. Changes have to wait during that time, since `compact` needs `&mut self`.

> [!NOTE]
> `into_inner` on a `BufWriter` writes what's left in the buffer and tells you if that failed. If you just drop a `BufWriter`, it writes too, but nobody hears about an error.

## Step 7: one at a time

Two programs that write to the same file would destroy it: each keeps its own idea of where the end is. `open` therefore takes a lock:

```rust
pub fn open(path: impl AsRef<Path>) -> Result<Self> {
    let path = path.as_ref().to_path_buf();
    let lock = File::create(with_suffix(&path, ".lock"))?;
    match lock.try_lock() {
        Ok(()) => {}
        Err(TryLockError::WouldBlock) => return Err(KilnError::InUse),
        Err(TryLockError::Error(e)) => return Err(e.into()),
    }
```

`File::try_lock` is in the standard library since Rust 1.89. The lock belongs to the open file, so it ends when the `File` is closed. That happens when the `Kiln` is dropped, and also when the program crashes. There's never a forgotten lock to delete by hand.

The lock is on a second file, `pantry.kiln.lock`. It can't be on the store itself, because `compact` puts another file in its place, and the lock would stay with the old one.

Inside one program, Rust does the same job without a lock. `set` needs `&mut self`, so two threads can't be in it at once. If you share a `Kiln` between threads, the compiler makes you wrap it in a `Mutex`.

## Step 8: prove it

A normal test shows that it works when nothing goes wrong. Three others are more interesting.

**Compare it with something simple.** From the outside, `kiln` is a map. So make random changes to a `Kiln` and to a `BTreeMap`, and compare them after every step. In between, compact it and open it again:

```rust
proptest! {
    #[test]
    fn behaves_like_a_map(steps in prop::collection::vec(step(), 0..40)) {
        let dir = tempdir().unwrap();
        let path = dir.path().join("a.kiln");
        let mut kiln = Kiln::open(&path).unwrap();
        let mut model = BTreeMap::new();
        for step in steps {
            match step {
                Step::Set(k, v) => {
                    kiln.set(&k, &v).unwrap();
                    model.insert(k, v);
                }
                Step::Delete(k) => prop_assert_eq!(kiln.delete(&k).unwrap(), model.remove(&k).is_some()),
                Step::Compact => {
                    kiln.compact().unwrap();
                    prop_assert_eq!(kiln.size().0, kiln.size().1);
                }
                Step::Reopen => {
                    drop(kiln);
                    kiln = Kiln::open(&path).unwrap();
                    prop_assert_eq!(kiln.cut_off(), 0);
                }
            }
            prop_assert_eq!(&contents(&kiln), &model);
        }
    }
}
```

**Cut it at every byte.** A power cut can stop a write anywhere, so try anywhere:

```rust
fn cut_anywhere_and_the_finished_records_are_there() {
    let (bytes, states) = sample();
    let dir = tempdir().unwrap();
    let path = dir.path().join("cut.kiln");
    for cut in 0..=bytes.len() {
        for zeros in [0, 1, 40] {
            let mut damaged = bytes[..cut].to_vec();
            damaged.resize(cut + zeros, 0);
            fs::write(&path, damaged).unwrap();
            let (_, expected) = states.iter().rfind(|(end, _)| *end <= cut).unwrap();
            match Kiln::open(&path) {
                Ok(kiln) => assert_eq!(&contents(&kiln), expected, "cut at {cut}, {zeros} zeros"),
                // half a record and then zeros can look like damage, and then nothing is removed
                Err(KilnError::Damaged(_)) => assert!(zeros > 0),
                Err(e) => panic!("cut at {cut}: {e}"),
            }
        }
    }
}
```

A second test of this kind changes each byte in turn, and checks that the store notices: it reports the damage, or drops the unfinished-looking last record, but never returns a wrong value.

**Kill it.** `tests/crash.rs` starts a program that stores 0, 1, 2 and so on, and prints each number once `sync` has returned. After some milliseconds the test kills it and checks that every number that was printed is there. It does that 30 times.

```text
$ cargo test --test crash -- --nocapture
round 0: Some(98) safe, 0 bytes cut off
round 1: Some(231) safe, 0 bytes cut off
```

Look at "0 bytes cut off". It was 0 in every round. The system finishes a short write even if the program is killed in the middle of it, so this test never makes an unfinished record. What it does hit is the middle of a `compact`. Without that line in the output you'd believe that you'd tested something you hadn't.

> [!INTERVIEW]
> *"How do you test that a program survives a power cut?"* Killing the process isn't enough, because the system's memory survives it. Say which failures each test can produce: cutting the file for unfinished writes, a kill for the steps in between, and for the rest a virtual machine that's switched off, or a layer under the file system that forgets unsynced writes.

## Practice

**1.** The index is a `BTreeMap`. A `HashMap` finds a key faster. What does the `BTreeMap` give you for it?

:::answer
Its keys are in order. `list` comes out sorted, `compact` writes the same file for the same contents every time, and you can go through a range of keys, which practice 2 needs.
:::

**2.** Add `starting_with(prefix)`, which returns all keys that begin with `user/`, for example. Don't look at every key.

:::hint
`BTreeMap::range` starts at a key. When can you stop?
:::

:::solution
```rust
/// The keys that start with `prefix`.
pub fn starting_with<'a>(&'a self, prefix: &'a [u8]) -> impl Iterator<Item = &'a [u8]> {
    self.index
        .range(prefix.to_vec()..)
        .map(|(key, _)| key.as_slice())
        .take_while(move |key| key.starts_with(prefix))
}
```

The keys are sorted, so all that start with the prefix stand next to each other. Jump to the first and stop at the first that doesn't fit.
:::

**3.** Nobody will remember to call `compact`. Add `tidy()`, which does it when more than half the file isn't needed, but never for small files.

:::solution
```rust
/// Compact if more than half of a file over 1 MB isn't needed any more.
pub fn tidy(&mut self) -> Result<bool> {
    let wasteful = self.end > 1 << 20 && self.live < self.end / 2;
    if wasteful {
        self.compact()?;
    }
    Ok(wasteful)
}
```

With "more than half", each cleaning frees at least as many bytes as it writes. So over time, cleaning at most doubles the work, however long the store runs.
:::

## Project solution

:::solution Cargo.toml
```toml
[package]
name = "kiln"
version = "0.1.0"
edition = "2024"

[dependencies]
anyhow = "1.0.105"
crc32fast = "1.5.6"
thiserror = "2.0.22"

[dev-dependencies]
proptest = "1.12.0"
serde_json = "1.0.157"
tempfile = "3.27.0"
```
:::

:::solution src/lib.rs
```rust
//! A key-value store in one file that survives crashes.

mod record;

use record::{HEAD, Head, MAX_KEY, MAX_VALUE, encode};
use std::collections::BTreeMap;
use std::fs::{self, File, OpenOptions, TryLockError};
use std::io::{self, BufRead, BufReader, BufWriter, Read, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};

#[derive(Debug, thiserror::Error)]
pub enum KilnError {
    #[error("{0}")]
    Io(#[from] io::Error),
    #[error("another program has this store open")]
    InUse,
    #[error("the file is damaged at byte {0}")]
    Damaged(u64),
    #[error("a key can have 1 to {MAX_KEY} bytes and a value up to {MAX_VALUE}")]
    TooBig,
    #[error("an earlier write failed half-way: open the store again")]
    Broken,
}

pub type Result<T> = std::result::Result<T, KilnError>;

/// Where a record is in the file.
#[derive(Debug, Clone, Copy)]
struct Place {
    offset: u64,
    len: u64,
}

pub struct Kiln {
    path: PathBuf,
    file: File,
    index: BTreeMap<Vec<u8>, Place>,
    end: u64,
    live: u64,
    cut_off: u64,
    broken: bool,
    _lock: File, // the lock ends when this is dropped
}

impl Kiln {
    /// Open a store, or make a new one. An unfinished record at the end is cut off.
    pub fn open(path: impl AsRef<Path>) -> Result<Self> {
        let path = path.as_ref().to_path_buf();
        let lock = File::create(with_suffix(&path, ".lock"))?;
        match lock.try_lock() {
            Ok(()) => {}
            Err(TryLockError::WouldBlock) => return Err(KilnError::InUse),
            Err(TryLockError::Error(e)) => return Err(e.into()),
        }
        let is_new = !path.exists();
        let file = OpenOptions::new()
            .read(true)
            .append(true)
            .create(true)
            .open(&path)?;
        if is_new {
            sync_folder(&path)?;
        }
        let mut kiln = Kiln {
            path,
            file,
            index: BTreeMap::new(),
            end: 0,
            live: 0,
            cut_off: 0,
            broken: false,
            _lock: lock,
        };
        kiln.replay()?;
        Ok(kiln)
    }

    /// Read the whole file once, to find out where the newest record of each key is.
    fn replay(&mut self) -> Result<()> {
        let size = self.file.metadata()?.len();
        let mut input = BufReader::with_capacity(1 << 20, self.file.try_clone()?);
        input.seek(SeekFrom::Start(0))?;
        let mut body = Vec::new();
        while self.end < size {
            let left = size - self.end;
            if left < HEAD as u64 {
                break; // unfinished
            }
            let mut bytes = [0; HEAD];
            input.read_exact(&mut bytes)?;
            let Some(head) = Head::parse(&bytes) else {
                if bytes == [0; HEAD] && only_zeros(&mut input)? {
                    break; // the file had grown already, but its contents never arrived
                }
                return Err(KilnError::Damaged(self.end));
            };
            let len = (HEAD + head.body_len()) as u64;
            if left < len {
                break; // unfinished
            }
            body.resize(head.body_len(), 0);
            input.read_exact(&mut body)?;
            if !head.matches(&body) {
                if left == len {
                    break; // the last record: unfinished
                }
                return Err(KilnError::Damaged(self.end));
            }
            let place = Place {
                offset: self.end,
                len,
            };
            self.remember(&body[..head.key_len], head.value_len.map(|_| place));
            self.end += len;
        }
        self.cut_off = size - self.end;
        if self.cut_off > 0 {
            self.file.set_len(self.end)?;
            self.file.sync_all()?;
        }
        Ok(())
    }

    fn remember(&mut self, key: &[u8], place: Option<Place>) {
        let old = match place {
            Some(new) => {
                self.live += new.len;
                self.index.insert(key.to_vec(), new)
            }
            None => self.index.remove(key),
        };
        self.live -= old.map_or(0, |old| old.len);
    }

    pub fn get(&self, key: &[u8]) -> Result<Option<Vec<u8>>> {
        let Some(place) = self.index.get(key) else {
            return Ok(None);
        };
        let mut file = &self.file;
        file.seek(SeekFrom::Start(place.offset))?;
        let mut bytes = [0; HEAD];
        file.read_exact(&mut bytes)?;
        let head = Head::parse(&bytes).ok_or(KilnError::Damaged(place.offset))?;
        let mut body = vec![0; head.body_len()];
        file.read_exact(&mut body)?;
        if !head.matches(&body) {
            return Err(KilnError::Damaged(place.offset));
        }
        Ok(Some(body.split_off(head.key_len)))
    }

    /// Store a value. It's safe from a power cut after the next `sync`.
    pub fn set(&mut self, key: &[u8], value: &[u8]) -> Result<()> {
        if key.is_empty() || key.len() > MAX_KEY || value.len() > MAX_VALUE {
            return Err(KilnError::TooBig);
        }
        let place = self.append(&encode(key, Some(value)))?;
        self.remember(key, Some(place));
        Ok(())
    }

    /// Returns whether the key was there.
    pub fn delete(&mut self, key: &[u8]) -> Result<bool> {
        if !self.index.contains_key(key) {
            return Ok(false);
        }
        self.append(&encode(key, None))?;
        self.remember(key, None);
        Ok(true)
    }

    fn append(&mut self, record: &[u8]) -> Result<Place> {
        if self.broken {
            return Err(KilnError::Broken);
        }
        if let Err(e) = self.file.write_all(record) {
            // Half a record may be in the file. Take it out, or stop writing.
            self.broken = self.file.set_len(self.end).is_err();
            return Err(e.into());
        }
        let place = Place {
            offset: self.end,
            len: record.len() as u64,
        };
        self.end += place.len;
        Ok(place)
    }

    /// Wait until everything is on the disk.
    pub fn sync(&mut self) -> Result<()> {
        if let Err(e) = self.file.sync_data() {
            self.broken = true; // nobody can say what's on the disk now
            return Err(e.into());
        }
        Ok(())
    }

    /// Write a new file with only the newest record of each key, and swap it in.
    pub fn compact(&mut self) -> Result<()> {
        let temp = with_suffix(&self.path, ".new");
        let mut output = BufWriter::new(File::create(&temp)?);
        for key in self.index.keys() {
            let value = self.get(key)?;
            output.write_all(&encode(key, value.as_deref()))?;
        }
        output
            .into_inner()
            .map_err(|e| e.into_error())?
            .sync_all()?;
        fs::rename(&temp, &self.path)?;
        self.broken = true; // until the new file is open
        sync_folder(&self.path)?;

        self.file = OpenOptions::new()
            .read(true)
            .append(true)
            .open(&self.path)?;
        self.index.clear();
        (self.end, self.live) = (0, 0);
        self.replay()?;
        self.broken = false;
        Ok(())
    }

    pub fn keys(&self) -> impl Iterator<Item = &[u8]> {
        self.index.keys().map(Vec::as_slice)
    }

    /// Bytes in the file, and how many of them are still needed.
    pub fn size(&self) -> (u64, u64) {
        (self.end, self.live)
    }

    /// How many bytes of an unfinished record `open` removed.
    pub fn cut_off(&self) -> u64 {
        self.cut_off
    }
}

fn with_suffix(path: &Path, suffix: &str) -> PathBuf {
    let mut name = path.as_os_str().to_owned();
    name.push(suffix);
    name.into()
}

fn only_zeros(input: &mut impl BufRead) -> io::Result<bool> {
    for byte in input.bytes() {
        if byte? != 0 {
            return Ok(false);
        }
    }
    Ok(true)
}

/// A new name in a folder is only safe once the folder itself is on the disk.
fn sync_folder(path: &Path) -> io::Result<()> {
    if cfg!(unix) {
        let folder = path
            .parent()
            .filter(|p| !p.as_os_str().is_empty())
            .unwrap_or(Path::new("."));
        File::open(folder)?.sync_all()?;
    }
    Ok(())
}
```
:::

:::solution src/main.rs
```rust
use anyhow::{Context, Result, bail};
use kiln::Kiln;
use std::io::{self, Write};
use std::process::ExitCode;

const USAGE: &str = "usage: kiln FILE set KEY VALUE | get KEY | delete KEY | list | compact";

fn main() -> Result<ExitCode> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let args: Vec<&str> = args.iter().map(String::as_str).collect();
    let [path, command @ ..] = args.as_slice() else {
        bail!(USAGE);
    };
    let mut kiln = Kiln::open(path).with_context(|| format!("can't open {path}"))?;
    if kiln.cut_off() > 0 {
        eprintln!(
            "removed an unfinished record of {} bytes at the end",
            kiln.cut_off()
        );
    }
    match command {
        ["set", key, value] => {
            kiln.set(key.as_bytes(), value.as_bytes())?;
            kiln.sync()?;
        }
        ["get", key] => {
            let Some(value) = kiln.get(key.as_bytes())? else {
                return Ok(ExitCode::FAILURE);
            };
            let mut out = io::stdout();
            out.write_all(&value)?;
            out.write_all(b"\n")?;
        }
        ["delete", key] => {
            if !kiln.delete(key.as_bytes())? {
                return Ok(ExitCode::FAILURE);
            }
            kiln.sync()?;
        }
        ["list"] => {
            for key in kiln.keys() {
                println!("{}", key.escape_ascii());
            }
        }
        ["compact"] => {
            let (before, _) = kiln.size();
            kiln.compact()?;
            println!("{before} bytes before, {} after", kiln.size().0);
        }
        _ => bail!(USAGE),
    }
    Ok(ExitCode::SUCCESS)
}
```
:::

:::solution The tests
`tests/store.rs`:

```rust
use kiln::{Kiln, KilnError};
use proptest::prelude::*;
use std::collections::BTreeMap;
use std::fs;
use tempfile::tempdir;

type Map = BTreeMap<Vec<u8>, Vec<u8>>;

fn contents(kiln: &Kiln) -> Map {
    kiln.keys()
        .map(|k| (k.to_vec(), kiln.get(k).unwrap().unwrap()))
        .collect()
}

#[test]
fn values_are_there_after_opening_again() {
    let dir = tempdir().unwrap();
    let path = dir.path().join("a.kiln");
    let mut kiln = Kiln::open(&path).unwrap();
    kiln.set(b"tea", b"green").unwrap();
    kiln.set(b"tea", b"black").unwrap();
    kiln.set(b"milk", b"").unwrap();
    kiln.set(b"sugar", b"2").unwrap();
    assert!(kiln.delete(b"sugar").unwrap());
    assert!(!kiln.delete(b"sugar").unwrap());
    drop(kiln);

    let kiln = Kiln::open(&path).unwrap();
    assert_eq!(kiln.get(b"tea").unwrap().unwrap(), b"black");
    assert_eq!(kiln.get(b"milk").unwrap().unwrap(), b"");
    assert_eq!(kiln.get(b"sugar").unwrap(), None);
}

#[test]
fn only_one_at_a_time() {
    let dir = tempdir().unwrap();
    let path = dir.path().join("a.kiln");
    let first = Kiln::open(&path).unwrap();
    assert!(matches!(Kiln::open(&path), Err(KilnError::InUse)));
    drop(first);
    assert!(Kiln::open(&path).is_ok());
}

/// A file with four records, and what the store holds after each of them.
fn sample() -> (Vec<u8>, Vec<(usize, Map)>) {
    let dir = tempdir().unwrap();
    let path = dir.path().join("a.kiln");
    let mut kiln = Kiln::open(&path).unwrap();
    let mut states = vec![(0, contents(&kiln))];
    for step in 0..4 {
        match step {
            0 => kiln.set(b"tea", b"green").unwrap(),
            1 => kiln.set(b"milk", b"a little").unwrap(),
            2 => kiln.set(b"tea", b"black").unwrap(),
            _ => drop(kiln.delete(b"milk").unwrap()),
        }
        states.push((kiln.size().0 as usize, contents(&kiln)));
    }
    (fs::read(&path).unwrap(), states)
}

#[test]
fn cut_anywhere_and_the_finished_records_are_there() {
    let (bytes, states) = sample();
    let dir = tempdir().unwrap();
    let path = dir.path().join("cut.kiln");
    for cut in 0..=bytes.len() {
        for zeros in [0, 1, 40] {
            let mut damaged = bytes[..cut].to_vec();
            damaged.resize(cut + zeros, 0);
            fs::write(&path, damaged).unwrap();
            let (_, expected) = states.iter().rfind(|(end, _)| *end <= cut).unwrap();
            match Kiln::open(&path) {
                Ok(kiln) => assert_eq!(&contents(&kiln), expected, "cut at {cut}, {zeros} zeros"),
                // half a record and then zeros can look like damage, and then nothing is removed
                Err(KilnError::Damaged(_)) => assert!(zeros > 0),
                Err(e) => panic!("cut at {cut}: {e}"),
            }
        }
    }
}

#[test]
fn a_changed_byte_never_gives_a_wrong_value() {
    let (bytes, states) = sample();
    let last_record = states[3].0;
    let dir = tempdir().unwrap();
    let path = dir.path().join("flipped.kiln");
    for at in 0..bytes.len() {
        let mut damaged = bytes.clone();
        damaged[at] ^= 0x10;
        fs::write(&path, &damaged).unwrap();
        match Kiln::open(&path) {
            Ok(kiln) => {
                assert!(at >= last_record, "byte {at} wasn't noticed");
                assert_eq!(contents(&kiln), states[3].1);
            }
            Err(KilnError::Damaged(_)) => assert_eq!(fs::read(&path).unwrap(), damaged),
            Err(e) => panic!("byte {at}: {e}"),
        }
    }
}

#[derive(Debug, Clone)]
enum Step {
    Set(Vec<u8>, Vec<u8>),
    Delete(Vec<u8>),
    Compact,
    Reopen,
}

fn step() -> impl Strategy<Value = Step> {
    let key = prop::collection::vec(0u8..4, 1..3); // few different keys, so that they meet again
    let value = prop::collection::vec(any::<u8>(), 0..20);
    prop_oneof![
        5 => (key.clone(), value).prop_map(|(k, v)| Step::Set(k, v)),
        2 => key.prop_map(Step::Delete),
        1 => Just(Step::Compact),
        1 => Just(Step::Reopen),
    ]
}

proptest! {
    #[test]
    fn behaves_like_a_map(steps in prop::collection::vec(step(), 0..40)) {
        let dir = tempdir().unwrap();
        let path = dir.path().join("a.kiln");
        let mut kiln = Kiln::open(&path).unwrap();
        let mut model = BTreeMap::new();
        for step in steps {
            match step {
                Step::Set(k, v) => {
                    kiln.set(&k, &v).unwrap();
                    model.insert(k, v);
                }
                Step::Delete(k) => prop_assert_eq!(kiln.delete(&k).unwrap(), model.remove(&k).is_some()),
                Step::Compact => {
                    kiln.compact().unwrap();
                    prop_assert_eq!(kiln.size().0, kiln.size().1);
                }
                Step::Reopen => {
                    drop(kiln);
                    kiln = Kiln::open(&path).unwrap();
                    prop_assert_eq!(kiln.cut_off(), 0);
                }
            }
            prop_assert_eq!(&contents(&kiln), &model);
        }
    }
}
```

`tests/crash.rs`:

```rust
//! Kill the writer again and again. Everything it called safe must still be there.
use kiln::Kiln;
use std::io::{BufRead, BufReader};
use std::process::{Command, Stdio};
use std::time::Duration;

#[test]
fn killed_at_any_moment() {
    // `cargo test` builds the examples too, next to the folder this test is in
    let writer = std::env::current_exe()
        .unwrap()
        .ancestors()
        .nth(2)
        .unwrap()
        .join("examples/writer");
    for round in 0..30 {
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("a.kiln");
        let mut child = Command::new(&writer)
            .arg(&path)
            .stdout(Stdio::piped())
            .spawn()
            .unwrap();
        std::thread::sleep(Duration::from_millis(20 + 7 * round));
        child.kill().unwrap();
        child.wait().unwrap();

        let output = BufReader::new(child.stdout.take().unwrap());
        let safe = output
            .lines()
            .map_while(Result::ok)
            .filter_map(|n| n.parse::<u32>().ok())
            .last();
        let kiln = Kiln::open(&path).unwrap();
        for n in 0..=safe.unwrap_or(0) {
            if safe.is_some() {
                assert_eq!(
                    kiln.get(format!("key {n}").as_bytes()).unwrap().unwrap(),
                    n.to_string().as_bytes()
                );
            }
        }
        println!(
            "round {round}: {:?} safe, {} bytes cut off",
            safe,
            kiln.cut_off()
        );
    }
}
```

`examples/writer.rs`, the program it kills:

```rust
//! Stores 0, 1, 2, ... and prints each number once it's safe. For tests/crash.rs.
use kiln::Kiln;

fn main() -> kiln::Result<()> {
    let path = std::env::args().nth(1).expect("usage: writer FILE");
    let mut kiln = Kiln::open(path)?;
    for n in 0u32.. {
        kiln.set(format!("key {n}").as_bytes(), n.to_string().as_bytes())?;
        if n % 100 == 99 {
            kiln.compact()?; // crashes in the middle of this must be harmless too
        }
        kiln.sync()?;
        println!("{n}");
    }
    Ok(())
}
```
:::

:::solution examples/compare.rs
```rust
//! The obvious way (rewrite a JSON file at every change) against kiln.
use kiln::Kiln;
use std::collections::HashMap;
use std::fs;
use std::time::Instant;

fn time(name: &str, count: u32, mut work: impl FnMut(u32)) {
    let start = Instant::now();
    (0..count).for_each(&mut work);
    let each = start.elapsed() / count;
    println!("{name:<28} {count:>7} times, {each:>10.1?} each");
}

fn main() -> anyhow::Result<()> {
    let dir = tempfile::tempdir_in(".")?;
    let value = "x".repeat(100);

    let json = dir.path().join("naive.json");
    let mut map: HashMap<String, String> = (0..10_000)
        .map(|n| (format!("key {n}"), value.clone()))
        .collect();
    time("JSON: change one of 10,000", 200, |n| {
        map.insert(format!("key {n}"), "new".into());
        fs::write(&json, serde_json::to_string(&map).unwrap()).unwrap();
    });

    let mut kiln = Kiln::open(dir.path().join("a.kiln"))?;
    time("kiln: set", 200_000, |n| {
        kiln.set(format!("key {}", n % 10_000).as_bytes(), value.as_bytes())
            .unwrap();
    });
    time("kiln: get", 200_000, |n| {
        kiln.get(format!("key {}", n % 10_000).as_bytes())
            .unwrap()
            .unwrap();
    });
    time("kiln: set and sync", 200, |n| {
        kiln.set(format!("key {n}").as_bytes(), b"new").unwrap();
        kiln.sync().unwrap();
    });
    println!("file: {:?} (bytes, still needed)", kiln.size());
    let start = Instant::now();
    kiln.compact()?;
    println!("compact: {:.1?}, then {:?}", start.elapsed(), kiln.size());
    Ok(())
}
```
:::

`src/record.rs` is complete in step 3.

> [!CHALLENGE]
> Give values a time to live: `set_for(key, value, seconds)`. After that time, `get` returns `None`. Where do you store the time, and what does that do to old files? What should `compact` do with a record that has run out? And how do you test it without waiting?

## Quick reference

| Need | Use |
|---|---|
| Always write at the end | `OpenOptions::new().append(true)` |
| Put data on the disk | `file.sync_data()`, and `sync_all()` for a new file |
| Put a new name on the disk | open the folder as a `File` and `sync_all()` |
| Replace a file in one step | write another, sync it, `fs::rename` |
| Take the end off a file | `file.set_len(n)` |
| Only one program at a time | `File::try_lock()` |
| Numbers as bytes | `n.to_le_bytes()`, `u32::from_le_bytes(...)` |
| Notice changed bytes | `crc32fast::hash(&bytes)` |
| Errors when a buffer is flushed | `BufWriter::into_inner()` |

## Self-check

**Q1.** Why can a crash during a `set` never damage older data?

:::answer
Because older data is never written to. A new record goes at the end, so only the end can be unfinished.
:::

**Q2.** You `set` a value, don't call `sync`, and the program crashes. Is it there afterwards? And after a power cut?

:::answer
After the crash, yes: the operating system has it and writes it to the disk in its own time. After a power cut it may be gone, because the system's memory is gone too.
:::

**Q3.** Why does `open` cut off a bad record at the end, but refuse a file with a bad record in the middle?

:::answer
The last one was never finished, so nobody was told that it's safe. One in the middle was complete once, since others follow it. That's lost data, and a person should decide what happens now.
:::

**Q4.** What goes wrong if `compact` renames first and syncs afterwards?

:::answer
After a power cut, the store's name could belong to a new file whose contents never reached the disk. The old file, which was fine, has lost its name.
:::
