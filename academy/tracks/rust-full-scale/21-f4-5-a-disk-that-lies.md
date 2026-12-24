---
title: "F4.5: A disk that lies"
group: "Level 4: Expert (ashkeep)"
summary: "Turn the log into bytes on a disk that loses power in the middle of a write. Checksums tell a torn end from real damage, and snapshots keep the log short without forgetting anything."
tags: [rust, distributed-systems, databases]
---
## What you'll build

Until now, the disk was a `Vec` that never failed. Now it's a file of bytes, and the power can go out **during any operation on it**. After that, a part of the last write is there, or none of it, or zeros. And the log no longer grows for ever:

```text
$ cargo run --release --example worlds 3 20000
0 of 20000 worlds break a promise (30.9 s)
```

## What you'll learn

- What's really on a disk after a crash
- A small binary format, written once for all types with a macro
- How to tell a **torn write** from a **damaged disk**, and why the difference matters so much
- Snapshots: forget the past and keep what came out of it
- What to do when `fsync` fails

## The plan

F2.5 had a journal, too. There, a single machine could cut off a bad end, and all was well. In a group, more is at stake. If a machine loses something that it had **confirmed**, the majority isn't a majority any more, and all the arguments from F4.2 and F4.3 collapse.

```text
one file:
 +-----+-------+------------------+
 | len | crc32 | changes, together|
 +-----+-------+------------------+
 | len | crc32 | changes ...      |
 +-----+-------+------------------+
 | len | cr                 <- torn
```

## Step 1: everything becomes bytes

A `Request` contains a `Command`, which contains `String`s. Each type has to be able to write itself and come back. A trait does it, for small types by hand and for the rest from their parts:

```rust
pub trait Code: Sized {
    fn write(&self, out: &mut Vec<u8>);
    /// Takes its bytes from the front. `None` if they don't make sense.
    fn read(from: &mut &[u8]) -> Option<Self>;

    fn to_bytes(&self) -> Vec<u8> {
        let mut out = Vec::new();
        self.write(&mut out);
        out
    }

    /// The bytes must be exactly one of these, with nothing behind it.
    fn from_bytes(mut bytes: &[u8]) -> Option<Self> {
        let value = Self::read(&mut bytes)?;
        bytes.is_empty().then_some(value)
    }
}
```

```rust
impl<T: Code> Code for Vec<T> {
    fn write(&self, out: &mut Vec<u8>) {
        self.len().write(out);
        self.iter().for_each(|value| value.write(out));
    }

    fn read(from: &mut &[u8]) -> Option<Self> {
        // Don't make room for `len` values first. It may be a lie, and there isn't that much memory.
        let len = usize::read(from)?;
        (0..len).map(|_| T::read(from)).collect()
    }
}
```

`read` gets a `&mut &[u8]`: a view that gets shorter as you read from it. And it never trusts a length. A `Vec` that says "I have a billion elements" fails at the first one that isn't there, instead of reserving memory for a billion.

For a struct, it's always the same: one field after the other. That's work for a macro:

```rust
/// For a struct: one field after the other.
macro_rules! code_fields {
    ($type:ty { $($field:ident),+ }) => {
        impl Code for $type {
            fn write(&self, out: &mut Vec<u8>) {
                $(self.$field.write(out);)+
            }

            fn read(from: &mut &[u8]) -> Option<Self> {
                Some(Self { $($field: Code::read(from)?),+ })
            }
        }
    };
}
```

```rust
code_fields!(Entry { term, request });
code_fields!(Place { term, index });
```

The compiler checks that all fields are there, because `Self { ... }` has to be complete. If you add a field and forget it here, it doesn't build.

Why not `serde`? For JSON or a configuration file, always. Here the bytes on the disk are a promise to all later versions. It's an advantage to see each one of them, and these 200 lines have no secrets.

## Step 2: a disk that treats you badly

```rust
//! What a machine needs from a disk, and a disk that treats it badly.

use crate::random::Random;
use std::io;

/// One file. It's all that a machine has.
pub trait Disk {
    fn read(&mut self) -> io::Result<Vec<u8>>;
    /// Adds this at the end. After a crash, all of it may be gone, or some, or it may be garbage.
    fn append(&mut self, bytes: &[u8]) -> io::Result<()>;
    /// When this returns, everything that was appended is safe.
    fn sync(&mut self) -> io::Result<()>;
    /// Puts something else in place of the file. After a crash, it's the old or the new one.
    fn replace(&mut self, bytes: &[u8]) -> io::Result<()>;
}

#[derive(Debug, Default)]
pub struct BadDisk {
    safe: Vec<u8>,
    /// Not synced yet.
    written: Vec<u8>,
    /// The power goes out during the operation after so many others.
    fails_after: Option<u64>,
}

impl BadDisk {
    pub fn fail_after(&mut self, operations: u64) {
        self.fails_after = Some(operations);
    }

    pub fn repair(&mut self) {
        self.fails_after = None;
    }

    fn operation(&mut self) -> io::Result<()> {
        match &mut self.fails_after {
            Some(0) => Err(io::Error::other("the power is out")),
            Some(left) => {
                *left -= 1;
                Ok(())
            }
            None => Ok(()),
        }
    }

    /// Without power, only a part of what wasn't synced has made it, and it may be garbage.
    pub fn power_cut(&mut self, random: &mut Random) {
        self.repair();
        let mut rest = std::mem::take(&mut self.written);
        rest.truncate(random.within(0..rest.len() as u64 + 1) as usize);
        if !rest.is_empty() && random.percent(50) {
            // The file is already longer, but the end of it was never written.
            let good = random.within(0..rest.len() as u64) as usize;
            rest[good..].fill(0);
        }
        self.safe.extend(rest);
    }
}

impl Disk for BadDisk {
    fn read(&mut self) -> io::Result<Vec<u8>> {
        Ok([&self.safe[..], &self.written].concat())
    }

    fn append(&mut self, bytes: &[u8]) -> io::Result<()> {
        self.written.extend_from_slice(bytes);
        self.operation()
    }

    fn sync(&mut self) -> io::Result<()> {
        self.operation()?;
        self.safe.append(&mut self.written);
        Ok(())
    }

    fn replace(&mut self, bytes: &[u8]) -> io::Result<()> {
        self.operation()?;
        self.written.clear();
        self.safe = bytes.to_vec();
        Ok(())
    }
}
```

The trait has only four operations, and each has a comment that says **what's left after a crash**. That's the real interface. The parameters are the easy part.

`BadDisk` keeps two piles: what's safe, and what was only written. When the power goes out, a random part of the second pile survives, and half of the time, the rest of it is zeros. Real file systems do exactly this. They first note that the file is longer now, and write the content later.

In `Sim`, half of the crashes now happen in the middle of the work, on one of the next few operations on the disk.

## Step 3: torn or damaged?

```rust
pub fn frame(changes: &Vec<Change>) -> Vec<u8> {
    let body = changes.to_bytes();
    let len = u32::try_from(body.len())
        .expect("less than 4 GB")
        .to_le_bytes();
    let sum = checksum(&[&len, &body]).to_le_bytes();
    [&len[..], &sum, &body].concat()
}

/// The first frame, and how long it is. `None` if anything about it is wrong.
fn first_frame(bytes: &[u8]) -> Option<(Vec<Change>, usize)> {
    let (len, rest) = bytes.split_first_chunk::<4>()?;
    let (sum, rest) = rest.split_first_chunk::<4>()?;
    let body = rest.get(..u32::from_le_bytes(*len) as usize)?;
    if checksum(&[len, body]) != u32::from_le_bytes(*sum) {
        return None;
    }
    Some((Vec::from_bytes(body)?, HEAD + body.len()))
}

/// All changes, and how many bytes of the file are good.
///
/// A bad end is what a crash leaves behind: that frame was never synced, so nobody has been told
/// about it. A bad frame with a good one after it is something else. There, the disk has lost
/// what it had promised to keep, and a machine that has forgotten its vote must not take part.
pub fn replay(bytes: &[u8]) -> io::Result<(Vec<Change>, usize)> {
    let mut changes = Vec::new();
    let mut good = 0;
    while let Some((more, len)) = first_frame(&bytes[good..]) {
        changes.extend(more);
        good += len;
    }
    if (good + 1..bytes.len()).any(|at| first_frame(&bytes[at..]).is_some()) {
        let text = format!("the journal is damaged at byte {good}, and it goes on after that");
        return Err(io::Error::new(io::ErrorKind::InvalidData, text));
    }
    Ok((changes, good))
}
```

All changes from one call belong in one frame. It counts as a whole or not at all.

A bad frame has two very different meanings:

- **It's the last one.** The power went out while it was being written. `sync` never returned, so this machine never told anybody about it. Cut it off and go on.
- **Good frames come after it.** So it had been written and synced, and *then* the disk lost it. Perhaps it was a vote. Perhaps it was an entry that three clients have been told about.

In the second case, the machine refuses to start. That seems harsh, but the others go on without it. If you delete its folder, it comes back empty, and that isn't harmless either: an empty machine has forgotten its votes just the same. The clean way is to remove it from the group and to add it again as a new member.

> [!WARNING]
> Many programs simply cut the file at the first bad frame, wherever it is. A single flipped bit in the middle of the file then throws away everything after it, without a word. In a group, this can destroy data that was safe on a majority. Researchers found this mistake in several well-known systems in 2018, in a paper called "Protocol-Aware Recovery for Consensus-Based Storage".

## Step 4: first the disk, then the words

```rust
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
```

```rust
fn handle(
    &mut self,
    now: Time,
    input: Input<Message>,
    disk: &mut dyn Disk,
    out: &mut Out,
) -> io::Result<()> {
    let mut changes = Vec::new();
    match input {
        Input::Alarm => self.raft.alarm(now, &mut changes, out),
        Input::Message { from, message } => {
            self.raft.receive(now, from, message, &mut changes, out)
        }
        Input::Request(request) => self.ask(now, request, &mut changes, out),
    }
    self.save(changes, disk)?;
    self.apply(out);
    self.answer_reads(out);
    self.compact(disk)
}
```

`Raft` hasn't changed for this. It still puts its changes into a `Vec`, and the `Store` writes them. The order in `handle` is what counts: `out` is filled the whole time, but the caller may only send it if `handle` returns `Ok`.

And if `sync` fails? The `?` ends the call, and the machine stops. It's tempting to try again, and it would be wrong. After a failed `fsync`, Linux may mark the data as written although it isn't, and the second `fsync` then reports success. PostgreSQL relied on that for twenty years, until it was noticed in 2018. Since then, it stops as well, and reads its journal again.

## Step 5: forget the past

After a year, the log has a billion entries, and a restart runs them all again. But nobody needs them. The *result* is enough. So now and then, the store writes down its whole state and throws away the entries that led to it:

```rust
/// Puts a snapshot in place of a long log.
fn compact(&mut self, disk: &mut dyn Disk) -> io::Result<()> {
    if self.raft.len() < self.keep || self.applied == self.raft.snapshot().0.index {
        return Ok(());
    }
    let state = self.state.to_bytes().into();
    self.raft.compact(self.applied, state);
    disk.replace(&frame(&self.raft.everything()))
}
```

```rust
/// Forgets the entries up to here, because this is what came out of them.
pub fn compact(&mut self, index: Index, state: Arc<[u8]>) {
    assert!(
        index <= self.commit,
        "only what's final can go into a snapshot"
    );
    let last = self.place(index);
    self.log.drain(..index - self.base.index);
    (self.base, self.snapshot) = (last, state);
}

/// Everything that must be on the disk, from the beginning.
pub fn everything(&self) -> Vec<Change> {
    let (last, state) = (self.base, self.snapshot.clone());
    let (term, vote) = (self.term, self.vote);
    let (after, entries) = (last.index, self.log.clone());
    vec![
        Change::Snapshot { last, state },
        Change::Term { term, vote },
        Change::Append { after, entries },
    ]
}
```

`Raft` keeps `base`, the address of the last entry in the snapshot. The next `Append` still needs something to be compared with.

Everything stays in **one** file: the snapshot first, and what came after it. `replace` swaps the old file for the new one in a single step. With two files, there'd be a moment in which one is new and the other is old, and you'd have to prove that this is harmless. With one file, there's no such moment.

But what if a machine comes back after an hour, and the entries it needs are gone? Then it gets the snapshot instead:

```rust
fn send_entries(&mut self, to: Id, out: &mut Outbox<Message>) {
    let Role::Leader(progress) = &mut self.role else {
        return;
    };
    let first = progress[to].next;
    if first <= self.base.index {
        progress[to].next = self.base.index + 1;
        let body = Body::Snapshot {
            last: self.base,
            state: self.snapshot.clone(),
            round: self.round,
        };
        self.send(to, body, out);
        return;
    }
    let skip = first - 1 - self.base.index;
    let count = (self.log.len() - skip).min(self.setup.at_once);
    // Don't wait for the answer: if this gets lost, the next message won't fit, and we'll hear.
    progress[to].next = first + count;
    let body = Body::Append {
        previous: self.place(first - 1),
        entries: self.log[skip..skip + count].to_vec(),
        commit: self.commit,
        round: self.round,
    };
    self.send(to, body, out);
}
```

```rust
/// Takes over the leader's snapshot, and forgets what it had itself up to there.
fn install(&mut self, last: Place, state: Arc<[u8]>, disk: &mut Vec<Change>) {
    if last.index <= self.last_index() && self.place(last.index) == last {
        self.log.drain(..last.index - self.base.index);
    } else {
        self.log.clear();
    }
    (self.base, self.snapshot, self.commit) = (last, state, last.index);
    disk.extend(self.everything());
}
```

## Break it: four ways to forget

| Without | Worlds that break a promise |
|---|---|
| `disk.sync()` | 805 of 1000 |
| stopping after a disk error | 1086 of 2000 |
| cutting off the torn end at the start | 769 of 1000 |
| the sessions in the snapshot | 2437 of 20,000 |

The third one is nice:

```text
world 1: 1: the journal is damaged at byte 381, and it goes on after that
```

The machine starts after a torn write, ignores the bad end and writes new frames *behind* it. All is well until the next start. Then there's a bad frame in the middle with good ones after it, and the machine refuses. It has built its own damage. So the end has to be cut off in the file, and not only in memory.

The last one is the most human. Somebody writes the snapshot and thinks of the data. The sessions? "That's just for repeated requests." So a request that arrives twice, with a snapshot in between, runs twice. **A snapshot has to contain everything that follows from the log.** That's why `State` is one struct with everything in it, and the macro fails to compile if a field is missing.

> [!INTERVIEW]
> *"You call `write`, it returns successfully, and then the power goes out. Is the data there?"* Nobody knows. `write` hands it to the operating system, which writes it later. Only `fsync` waits for the disk. For a *new* file, you also have to sync the folder, because that's where its name is. If you can add what a failed `fsync` means, you've answered the follow-up question as well.

## Practice

**1.** `replay` looks for good frames after the bad one, at every single byte. Why isn't it enough to jump by the length of the bad frame?

:::answer
Because the length may be what's damaged. Then the jump would land somewhere in the middle of the next frame, nothing there would fit, and the damage would look like a torn end. The test `a_flipped_bit_in_the_middle_is_no_torn_end` flips one bit in each byte of the file, and the lengths are among them.
:::

**2.** Each client leaves a session behind, for ever. Limit it to 10,000, and let go of the one that hasn't been heard for the longest time. Watch out: all machines must forget the *same* one.

:::solution
Don't use the clock, as each machine has another one. Count the requests, since that count is the same everywhere:

```rust
pub struct State {
    kv: Kv,
    sessions: BTreeMap<u64, (u64, Answer)>,
    /// Who was heard when, counted in requests. The oldest comes first.
    by_age: BTreeMap<u64, u64>,
    ages: BTreeMap<u64, u64>,
    requests: u64,
}
```

All five fields go into `code_fields!`. At the beginning of `run`:

```rust
self.requests += 1;
if let Some(old) = self.ages.insert(request.client, self.requests) {
    self.by_age.remove(&old);
}
self.by_age.insert(self.requests, request.client);
if self.by_age.len() > MAX_SESSIONS
    && let Some((_, client)) = self.by_age.pop_first()
{
    self.ages.remove(&client);
    self.sessions.remove(&client);
}
```

What does it cost? If a client is forgotten and then repeats a request, it runs twice. Set `MAX_SESSIONS` to 3 with four clients, and 1576 of 2000 worlds show a lie. With 10,000, none of 5000 does. It's a limit that you have to choose, and write down.
:::

**3.** A follower gets a snapshot, but it has entries after that place, from an old leader. Why does `install` throw them away, unless its own entry at that place is the same?

:::answer
If the entry at that place is another one, then the follower's log had already taken a different path, and what comes after belongs to that path. Kept, they'd be entries behind a snapshot that they don't fit. The rule "the same address means that everything before is the same" would be broken, and with it the comparison in elections.
:::

## The project so far

:::solution src/codec.rs
```rust
//! How everything becomes bytes, and how it comes back.

use crate::kv::{Command, Kv};
use crate::node::Request;
use crate::raft::{Change, Entry, Place};
use std::collections::BTreeMap;
use std::sync::Arc;

pub trait Code: Sized {
    fn write(&self, out: &mut Vec<u8>);
    /// Takes its bytes from the front. `None` if they don't make sense.
    fn read(from: &mut &[u8]) -> Option<Self>;

    fn to_bytes(&self) -> Vec<u8> {
        let mut out = Vec::new();
        self.write(&mut out);
        out
    }

    /// The bytes must be exactly one of these, with nothing behind it.
    fn from_bytes(mut bytes: &[u8]) -> Option<Self> {
        let value = Self::read(&mut bytes)?;
        bytes.is_empty().then_some(value)
    }
}

impl Code for u8 {
    fn write(&self, out: &mut Vec<u8>) {
        out.push(*self);
    }

    fn read(from: &mut &[u8]) -> Option<Self> {
        from.split_off_first().copied()
    }
}

impl Code for u64 {
    fn write(&self, out: &mut Vec<u8>) {
        out.extend_from_slice(&self.to_le_bytes());
    }

    fn read(from: &mut &[u8]) -> Option<Self> {
        let (bytes, rest) = from.split_first_chunk()?;
        *from = rest;
        Some(u64::from_le_bytes(*bytes))
    }
}

impl Code for usize {
    fn write(&self, out: &mut Vec<u8>) {
        (*self as u64).write(out);
    }

    fn read(from: &mut &[u8]) -> Option<Self> {
        u64::read(from)?.try_into().ok()
    }
}

impl Code for Arc<[u8]> {
    fn write(&self, out: &mut Vec<u8>) {
        self.len().write(out);
        out.extend_from_slice(self);
    }

    fn read(from: &mut &[u8]) -> Option<Self> {
        let len = usize::read(from)?;
        from.split_off(..len).map(Arc::from)
    }
}

impl Code for String {
    fn write(&self, out: &mut Vec<u8>) {
        self.len().write(out);
        out.extend_from_slice(self.as_bytes());
    }

    fn read(from: &mut &[u8]) -> Option<Self> {
        let len = usize::read(from)?;
        let bytes = from.split_off(..len)?;
        str::from_utf8(bytes).ok().map(str::to_owned)
    }
}

impl<T: Code> Code for Option<T> {
    fn write(&self, out: &mut Vec<u8>) {
        match self {
            None => out.push(0),
            Some(value) => {
                out.push(1);
                value.write(out);
            }
        }
    }

    fn read(from: &mut &[u8]) -> Option<Self> {
        match u8::read(from)? {
            0 => Some(None),
            1 => T::read(from).map(Some),
            _ => None,
        }
    }
}

impl<A: Code, B: Code> Code for (A, B) {
    fn write(&self, out: &mut Vec<u8>) {
        self.0.write(out);
        self.1.write(out);
    }

    fn read(from: &mut &[u8]) -> Option<Self> {
        Some((A::read(from)?, B::read(from)?))
    }
}

impl<T: Code> Code for Vec<T> {
    fn write(&self, out: &mut Vec<u8>) {
        self.len().write(out);
        self.iter().for_each(|value| value.write(out));
    }

    fn read(from: &mut &[u8]) -> Option<Self> {
        // Don't make room for `len` values first. It may be a lie, and there isn't that much memory.
        let len = usize::read(from)?;
        (0..len).map(|_| T::read(from)).collect()
    }
}

impl<K: Code + Ord, V: Code> Code for BTreeMap<K, V> {
    fn write(&self, out: &mut Vec<u8>) {
        self.len().write(out);
        for (key, value) in self {
            key.write(out);
            value.write(out);
        }
    }

    fn read(from: &mut &[u8]) -> Option<Self> {
        let len = usize::read(from)?;
        (0..len).map(|_| <(K, V)>::read(from)).collect()
    }
}

/// For a struct: one field after the other.
macro_rules! code_fields {
    ($type:ty { $($field:ident),+ }) => {
        impl Code for $type {
            fn write(&self, out: &mut Vec<u8>) {
                $(self.$field.write(out);)+
            }

            fn read(from: &mut &[u8]) -> Option<Self> {
                Some(Self { $($field: Code::read(from)?),+ })
            }
        }
    };
}

/// For an enum: a number for the variant, and then its fields.
macro_rules! code_variants {
    ($type:ty { $($number:literal => $variant:ident { $($field:ident),+ }),+ $(,)? }) => {
        impl Code for $type {
            fn write(&self, out: &mut Vec<u8>) {
                match self {
                    $(Self::$variant { $($field),+ } => {
                        out.push($number);
                        $($field.write(out);)+
                    })+
                }
            }

            fn read(from: &mut &[u8]) -> Option<Self> {
                Some(match u8::read(from)? {
                    $($number => Self::$variant { $($field: Code::read(from)?),+ },)+
                    _ => return None,
                })
            }
        }
    };
}

pub(crate) use code_fields;

code_fields!(Request {
    client,
    number,
    command
});
code_fields!(Entry { term, request });
code_fields!(Place { term, index });
code_fields!(Kv { values });

code_variants!(Command {
    0 => Get { key },
    1 => Set { key, value },
    2 => Append { key, value },
});

code_variants!(Change {
    0 => Term { term, vote },
    1 => Append { after, entries },
    2 => Snapshot { last, state },
});
```
:::

:::solution src/journal.rs
```rust
//! A file of changes. Each frame is its length, a checksum and then the changes that belong
//! together. A frame counts as a whole or not at all.

use crate::codec::Code;
use crate::raft::Change;
use std::io;

const HEAD: usize = 8;

pub fn frame(changes: &Vec<Change>) -> Vec<u8> {
    let body = changes.to_bytes();
    let len = u32::try_from(body.len())
        .expect("less than 4 GB")
        .to_le_bytes();
    let sum = checksum(&[&len, &body]).to_le_bytes();
    [&len[..], &sum, &body].concat()
}

/// The first frame, and how long it is. `None` if anything about it is wrong.
fn first_frame(bytes: &[u8]) -> Option<(Vec<Change>, usize)> {
    let (len, rest) = bytes.split_first_chunk::<4>()?;
    let (sum, rest) = rest.split_first_chunk::<4>()?;
    let body = rest.get(..u32::from_le_bytes(*len) as usize)?;
    if checksum(&[len, body]) != u32::from_le_bytes(*sum) {
        return None;
    }
    Some((Vec::from_bytes(body)?, HEAD + body.len()))
}

/// All changes, and how many bytes of the file are good.
///
/// A bad end is what a crash leaves behind: that frame was never synced, so nobody has been told
/// about it. A bad frame with a good one after it is something else. There, the disk has lost
/// what it had promised to keep, and a machine that has forgotten its vote must not take part.
pub fn replay(bytes: &[u8]) -> io::Result<(Vec<Change>, usize)> {
    let mut changes = Vec::new();
    let mut good = 0;
    while let Some((more, len)) = first_frame(&bytes[good..]) {
        changes.extend(more);
        good += len;
    }
    if (good + 1..bytes.len()).any(|at| first_frame(&bytes[at..]).is_some()) {
        let text = format!("the journal is damaged at byte {good}, and it goes on after that");
        return Err(io::Error::new(io::ErrorKind::InvalidData, text));
    }
    Ok((changes, good))
}

/// CRC-32, the one that zip files and Ethernet use.
fn checksum(parts: &[&[u8]]) -> u32 {
    let mut crc = u32::MAX;
    for byte in parts.iter().copied().flatten() {
        crc = TABLE[((crc ^ u32::from(*byte)) & 0xFF) as usize] ^ (crc >> 8);
    }
    !crc
}

static TABLE: [u32; 256] = {
    let mut table = [0; 256];
    let mut i = 0;
    while i < 256 {
        let mut crc = i as u32;
        let mut bit = 0;
        while bit < 8 {
            crc = (crc >> 1) ^ (0xEDB8_8320 * (crc & 1));
            bit += 1;
        }
        table[i] = crc;
        i += 1;
    }
    table
};

#[cfg(test)]
mod tests {
    use super::*;

    fn some_changes() -> Vec<Vec<Change>> {
        let term = |term| Change::Term {
            term,
            vote: Some(1),
        };
        vec![vec![term(1), term(2)], vec![term(3)], vec![term(4)]]
    }

    fn file() -> Vec<u8> {
        some_changes().iter().flat_map(frame).collect()
    }

    #[test]
    fn the_checksum_is_the_known_one() {
        assert_eq!(checksum(&[b"1234", b"56789"]), 0xCBF4_3926);
    }

    #[test]
    fn everything_comes_back() {
        assert_eq!(
            replay(&file()).unwrap(),
            (some_changes().concat(), file().len())
        );
    }

    #[test]
    fn a_torn_end_is_cut_off_wherever_it_tears() {
        let file = file();
        let last = frame(&some_changes()[2]).len();
        let good = file.len() - last;
        for end in good..file.len() {
            assert_eq!(replay(&file[..end]).unwrap().1, good, "torn at {end}");
            let mut zeros = file.clone();
            zeros[end..].fill(0);
            if zeros != file {
                assert_eq!(replay(&zeros).unwrap().1, good, "zeros from {end}");
            }
        }
    }

    #[test]
    fn a_flipped_bit_in_the_middle_is_no_torn_end() {
        let file = file();
        let last = frame(&some_changes()[2]).len();
        for at in 0..file.len() - last {
            let mut bad = file.clone();
            bad[at] ^= 1;
            assert!(replay(&bad).is_err(), "a flipped bit in byte {at}");
        }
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
use crate::node::{Input, Node, Outbox, Reply, Request, Setup, Time};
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
    fn ask(&mut self, now: Time, request: Request, disk: &mut Vec<Change>, out: &mut Out) {
        if !self.raft.is_leader() {
            let reply = Reply::NotMe(self.raft.leader);
            out.replies.push((request.client, request.number, reply));
        } else if let Command::Get { .. } = request.command {
            let (round, index) = self.raft.read(now, out);
            self.reads.push_back(Read {
                request,
                round,
                index,
            });
        } else {
            self.raft.propose(Some(request), disk);
            self.raft.lead(now, out);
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
        input: Input<Message>,
        disk: &mut dyn Disk,
        out: &mut Out,
    ) -> io::Result<()> {
        let mut changes = Vec::new();
        match input {
            Input::Alarm => self.raft.alarm(now, &mut changes, out),
            Input::Message { from, message } => {
                self.raft.receive(now, from, message, &mut changes, out)
            }
            Input::Request(request) => self.ask(now, request, &mut changes, out),
        }
        self.save(changes, disk)?;
        self.apply(out);
        self.answer_reads(out);
        self.compact(disk)
    }
}
```
:::

:::solution src/raft.rs
```rust
//! How several machines agree on who's in charge, and on one list of requests.
//!
//! This follows the paper on Raft: "In Search of an Understandable Consensus Algorithm", by
//! Ongaro and Ousterhout.

use crate::node::{Id, Outbox, Request, Setup, Time};
use crate::random::Random;
use std::collections::BTreeSet;
use std::sync::Arc;

/// Counts the elections. Whoever has a lower number is behind the times.
pub type Term = u64;
/// A place in the log. The first entry is number 1.
pub type Index = usize;

/// The leader says something at least this often.
const BEAT: Time = 50;
/// Whoever hears nothing for a time in this range wants to become the leader. Everybody picks
/// another time, so that they don't all start at once.
const PATIENCE: std::ops::Range<Time> = 300..600;

#[derive(Debug, Clone, PartialEq)]
pub struct Entry {
    pub term: Term,
    /// `None` for the entry with which each leader begins.
    pub request: Option<Request>,
}

/// An entry's address. If two logs have the same one, everything before it is the same as well.
/// Sorted so that the more advanced log is the greater one.
#[derive(Debug, Clone, Copy, PartialEq, PartialOrd)]
pub struct Place {
    pub term: Term,
    pub index: Index,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Message {
    /// The term of the sender. It's in every message, and it's what everything depends on.
    pub term: Term,
    pub body: Body,
}

#[derive(Debug, Clone, PartialEq)]
pub enum Body {
    /// "Vote for me! My log goes up to here."
    Vote {
        last: Place,
    },
    Voted {
        yes: bool,
    },
    /// "I'm the leader, and this comes after that place in your log."
    Append {
        previous: Place,
        entries: Vec<Entry>,
        /// Up to here, everything is final.
        commit: Index,
        /// Comes back with the answer.
        round: u64,
    },
    /// "You need something that I've already forgotten. This is what came out of it."
    Snapshot {
        last: Place,
        state: Arc<[u8]>,
        round: u64,
    },
    Appended {
        /// Up to where the two logs are the same, or a guess if they weren't at that place.
        result: Result<Index, Index>,
        round: u64,
    },
}

/// Something that must be on the disk before anybody hears about it.
#[derive(Debug, Clone, PartialEq)]
pub enum Change {
    /// A new term, and who got this machine's vote in it.
    Term { term: Term, vote: Option<Id> },
    /// The log up to `after` stays, and this follows. What was there before is gone.
    Append { after: Index, entries: Vec<Entry> },
    /// Everything up to `last` has been run, and this is what came out.
    Snapshot { last: Place, state: Arc<[u8]> },
}

#[derive(Debug, PartialEq)]
pub enum Role {
    Follower,
    /// With those who have voted for it.
    Candidate(BTreeSet<Id>),
    /// With what it knows about each machine.
    Leader(Vec<Progress>),
}

#[derive(Debug, Clone, PartialEq)]
pub struct Progress {
    /// What to send next. It's a guess, and it can be too high.
    next: Index,
    /// Up to here, its log is surely the same as the leader's.
    matched: Index,
    /// The latest round that it has answered.
    heard: u64,
}

#[derive(Debug)]
pub struct Raft {
    setup: Setup,
    random: Random,
    pub term: Term,
    vote: Option<Id>,
    pub role: Role,
    /// The leader of this term, if it's known.
    pub leader: Option<Id>,
    pub deadline: Time,
    /// Everything up to this place is in the snapshot, and not in the log any more.
    base: Place,
    snapshot: Arc<[u8]>,
    /// What comes after the snapshot.
    pub log: Vec<Entry>,
    /// Up to here, the log is final: it's on the disks of a majority.
    pub commit: Index,
    /// For the leader: how often it has asked everybody. Goes up with each `lead`.
    round: u64,
}

impl Raft {
    pub fn start(setup: Setup, disk: &[Change], now: Time) -> Self {
        let mut raft = Raft {
            random: Random::new(setup.seed),
            setup,
            term: 0,
            vote: None,
            role: Role::Follower,
            leader: None,
            deadline: 0,
            base: Place { term: 0, index: 0 },
            snapshot: Arc::default(),
            log: Vec::new(),
            commit: 0,
            round: 0,
        };
        for change in disk {
            match change {
                Change::Term { term, vote } => (raft.term, raft.vote) = (*term, *vote),
                Change::Append { after, entries } => {
                    raft.log.truncate(*after - raft.base.index);
                    raft.log.extend_from_slice(entries);
                }
                Change::Snapshot { last, state } => {
                    (raft.base, raft.snapshot) = (*last, state.clone());
                    raft.commit = last.index;
                }
            }
        }
        raft.be_patient(now);
        raft
    }

    pub fn is_leader(&self) -> bool {
        matches!(self.role, Role::Leader(_))
    }

    pub fn entry(&self, index: Index) -> &Entry {
        &self.log[index - self.base.index - 1]
    }

    /// The state after all entries up to this place, which are no longer in the log.
    pub fn snapshot(&self) -> (Place, &Arc<[u8]>) {
        (self.base, &self.snapshot)
    }

    /// How many entries the log still has.
    pub fn len(&self) -> usize {
        self.log.len()
    }

    pub fn is_empty(&self) -> bool {
        self.log.is_empty()
    }

    /// Forgets the entries up to here, because this is what came out of them.
    pub fn compact(&mut self, index: Index, state: Arc<[u8]>) {
        assert!(
            index <= self.commit,
            "only what's final can go into a snapshot"
        );
        let last = self.place(index);
        self.log.drain(..index - self.base.index);
        (self.base, self.snapshot) = (last, state);
    }

    /// Everything that must be on the disk, from the beginning.
    pub fn everything(&self) -> Vec<Change> {
        let (last, state) = (self.base, self.snapshot.clone());
        let (term, vote) = (self.term, self.vote);
        let (after, entries) = (last.index, self.log.clone());
        vec![
            Change::Snapshot { last, state },
            Change::Term { term, vote },
            Change::Append { after, entries },
        ]
    }

    /// The address of this entry, if it isn't deeper in the snapshot.
    fn place(&self, index: Index) -> Place {
        let term = if index == self.base.index {
            self.base.term
        } else {
            self.entry(index).term
        };
        Place { term, index }
    }

    fn last(&self) -> Place {
        self.place(self.last_index())
    }

    fn last_index(&self) -> Index {
        self.base.index + self.log.len()
    }

    /// Changes the log, here and on the disk.
    fn append(&mut self, after: Index, entries: Vec<Entry>, disk: &mut Vec<Change>) {
        assert!(after >= self.commit, "what's final must never change");
        self.log.truncate(after - self.base.index);
        self.log.extend_from_slice(&entries);
        disk.push(Change::Append { after, entries });
    }

    fn majority(&self) -> usize {
        self.setup.machines / 2 + 1
    }

    fn send(&self, to: Id, body: Body, out: &mut Outbox<Message>) {
        let term = self.term;
        out.messages.push((to, Message { term, body }));
    }

    fn others(&self) -> impl Iterator<Item = Id> + use<> {
        let own = self.setup.id;
        (0..self.setup.machines).filter(move |id| *id != own)
    }

    fn save_term(&self, disk: &mut Vec<Change>) {
        disk.push(Change::Term {
            term: self.term,
            vote: self.vote,
        });
    }

    /// Waits for a leader, for a while.
    fn be_patient(&mut self, now: Time) {
        self.deadline = now + self.random.within(PATIENCE);
    }

    /// Somebody is ahead. Whatever this machine was, it's a follower now.
    fn enter(&mut self, term: Term, now: Time, disk: &mut Vec<Change>) {
        self.term = term;
        self.vote = None;
        self.leader = None;
        self.save_term(disk);
        if self.is_leader() {
            self.be_patient(now);
        }
        self.role = Role::Follower;
    }

    fn stand_for_election(&mut self, now: Time, disk: &mut Vec<Change>, out: &mut Outbox<Message>) {
        self.term += 1;
        self.vote = Some(self.setup.id);
        self.leader = None;
        self.save_term(disk);
        self.role = Role::Candidate(BTreeSet::from([self.setup.id]));
        self.be_patient(now);
        for to in self.others() {
            self.send(to, Body::Vote { last: self.last() }, out);
        }
        self.count_votes(now, disk, out);
    }

    fn count_votes(&mut self, now: Time, disk: &mut Vec<Change>, out: &mut Outbox<Message>) {
        if let Role::Candidate(votes) = &self.role
            && votes.len() >= self.majority()
        {
            let guess = Progress {
                next: self.last().index + 1,
                matched: 0,
                heard: 0,
            };
            self.role = Role::Leader(vec![guess; self.setup.machines]);
            self.leader = Some(self.setup.id);
            // Entries of earlier leaders are only final once one of this leader's is.
            self.propose(None, disk);
            self.round = 0;
            self.lead(now, out);
        }
    }

    /// For the leader: puts a request at the end of the log. `lead` sends it.
    pub fn propose(&mut self, request: Option<Request>, disk: &mut Vec<Change>) {
        let term = self.term;
        self.append(self.last_index(), vec![Entry { term, request }], disk);
        self.update_commit();
    }

    /// Sends everybody what's missing, or at least a sign of life.
    pub fn lead(&mut self, now: Time, out: &mut Outbox<Message>) {
        self.deadline = now + BEAT;
        self.round += 1;
        for to in self.others() {
            self.send_entries(to, out);
        }
    }

    fn send_entries(&mut self, to: Id, out: &mut Outbox<Message>) {
        let Role::Leader(progress) = &mut self.role else {
            return;
        };
        let first = progress[to].next;
        if first <= self.base.index {
            progress[to].next = self.base.index + 1;
            let body = Body::Snapshot {
                last: self.base,
                state: self.snapshot.clone(),
                round: self.round,
            };
            self.send(to, body, out);
            return;
        }
        let skip = first - 1 - self.base.index;
        let count = (self.log.len() - skip).min(self.setup.at_once);
        // Don't wait for the answer: if this gets lost, the next message won't fit, and we'll hear.
        progress[to].next = first + count;
        let body = Body::Append {
            previous: self.place(first - 1),
            entries: self.log[skip..skip + count].to_vec(),
            commit: self.commit,
            round: self.round,
        };
        self.send(to, body, out);
    }

    /// What a majority has reached, if this is what each of the others has reached.
    fn common<T: Ord + Copy>(&self, own: T, theirs: impl Fn(&Progress) -> T) -> Option<T> {
        let Role::Leader(progress) = &self.role else {
            return None;
        };
        let mut all: Vec<_> = self.others().map(|id| theirs(&progress[id])).collect();
        all.push(own);
        all.sort_unstable_by(|a, b| b.cmp(a));
        Some(all[self.majority() - 1])
    }

    /// For the leader: starts a round for a read. The read may be answered once this round is
    /// `confirmed` and the log has been run up to this index.
    pub fn read(&mut self, now: Time, out: &mut Outbox<Message>) -> (u64, Index) {
        self.lead(now, out);
        // `commit` isn't enough: a new leader doesn't know yet what else is final.
        (self.round, self.last_index())
    }

    /// Up to this round, a majority has said that this machine is still the leader.
    pub fn confirmed(&self) -> Option<u64> {
        self.common(self.round, |progress| progress.heard)
    }

    /// An entry is final once a majority has it, **and** it's from this leader's own term.
    /// Everything before it is final then, too.
    fn update_commit(&mut self) {
        if let Some(common) = self.common(self.last_index(), |progress| progress.matched)
            && common > self.commit
            && self.place(common).term == self.term
        {
            self.commit = common;
        }
    }

    pub fn alarm(&mut self, now: Time, disk: &mut Vec<Change>, out: &mut Outbox<Message>) {
        if now < self.deadline {
            return;
        }
        if self.is_leader() {
            self.lead(now, out);
        } else {
            self.stand_for_election(now, disk, out);
        }
    }

    pub fn receive(
        &mut self,
        now: Time,
        from: Id,
        message: Message,
        disk: &mut Vec<Change>,
        out: &mut Outbox<Message>,
    ) {
        if message.term > self.term {
            self.enter(message.term, now, disk);
        }
        let is_old = message.term < self.term;
        match message.body {
            Body::Vote { last } => {
                // Whoever lacks something that may be final must not become the leader.
                let is_complete = last >= self.last();
                let yes = !is_old && is_complete && self.vote.is_none_or(|vote| vote == from);
                if yes {
                    if self.vote.is_none() {
                        self.vote = Some(from);
                        self.save_term(disk);
                    }
                    self.be_patient(now);
                }
                self.send(from, Body::Voted { yes }, out);
            }
            _ if is_old => {}
            Body::Voted { yes } => {
                if let Role::Candidate(votes) = &mut self.role
                    && yes
                {
                    votes.insert(from);
                    self.count_votes(now, disk, out);
                }
            }
            Body::Snapshot { last, state, round } => {
                self.follow(from, now);
                if last.index > self.commit {
                    self.install(last, state, disk);
                }
                let result = Ok(last.index);
                self.send(from, Body::Appended { result, round }, out);
            }
            Body::Append {
                previous,
                entries,
                commit,
                round,
            } => {
                self.follow(from, now);
                let result = self.accept(previous, entries, commit, disk);
                self.send(from, Body::Appended { result, round }, out);
            }
            Body::Appended { result, round } => {
                let Role::Leader(progress) = &mut self.role else {
                    return;
                };
                let progress = &mut progress[from];
                progress.heard = progress.heard.max(round);
                match result {
                    Ok(index) => {
                        progress.matched = progress.matched.max(index);
                        progress.next = progress.next.max(index + 1);
                        self.update_commit();
                    }
                    Err(guess) => {
                        progress.next = progress.next.min(guess + 1).max(progress.matched + 1);
                    }
                }
                if let Role::Leader(progress) = &self.role
                    && progress[from].next <= self.last_index()
                {
                    self.send_entries(from, out);
                }
            }
        }
    }

    fn follow(&mut self, leader: Id, now: Time) {
        self.role = Role::Follower;
        self.leader = Some(leader);
        self.be_patient(now);
    }

    /// Takes over the leader's snapshot, and forgets what it had itself up to there.
    fn install(&mut self, last: Place, state: Arc<[u8]>, disk: &mut Vec<Change>) {
        if last.index <= self.last_index() && self.place(last.index) == last {
            self.log.drain(..last.index - self.base.index);
        } else {
            self.log.clear();
        }
        (self.base, self.snapshot, self.commit) = (last, state, last.index);
        disk.extend(self.everything());
    }

    /// For a follower: takes over what the leader has.
    fn accept(
        &mut self,
        mut previous: Place,
        mut entries: Vec<Entry>,
        commit: Index,
        disk: &mut Vec<Change>,
    ) -> Result<Index, Index> {
        if previous.index < self.base.index {
            // What's in the snapshot is final, so the leader has the same.
            let known = self.base.index - previous.index;
            entries.drain(..known.min(entries.len()));
            previous = self.base;
        }
        if previous.index > self.last_index() {
            return Err(self.last_index());
        }
        let own = self.place(previous.index);
        if own != previous {
            // Skip the whole term in which the logs differ, instead of going back one by one.
            let same_term = self.log[..own.index - self.base.index].iter().rev();
            let same_term = same_term.take_while(|entry| entry.term == own.term);
            return Err(own.index - same_term.count());
        }
        let end = previous.index + entries.len();
        // A late message may contain only what's already here. It must not cut anything off.
        let known = (previous.index + 1..)
            .zip(&entries)
            .take_while(|(index, entry)| {
                *index <= self.last_index() && self.entry(*index).term == entry.term
            })
            .count();
        if known < entries.len() {
            self.append(previous.index + known, entries[known..].to_vec(), disk);
        }
        self.commit = self.commit.max(commit.min(end));
        Ok(end)
    }
}
```
:::

:::solution src/sim.rs
```rust
//! A world for machines, in one thread and without a clock. Messages get lost, machines crash and
//! the network falls apart, and all of it follows from one number. The same seed is the same world.

use crate::disk::BadDisk;
use crate::kv::{Answer, Command};
use crate::node::{Id, Input, Node, Outbox, Reply, Request, Setup, Time};
use crate::random::Random;
use std::collections::BTreeMap;
use std::fmt;
use std::io;

/// How bad the world is.
#[derive(Debug, Clone)]
pub struct Faults {
    /// So many of 100 messages get lost.
    pub lost: u64,
    /// So many of 100 arrive twice.
    pub doubled: u64,
    /// Something breaks about this often. 0 for never.
    pub trouble_every: Time,
    /// A machine that crashes stays off for up to this long.
    pub off_for: Time,
    /// See `Setup`. With small messages, there are more moments in which something can go wrong.
    pub at_once: usize,
    pub keep: usize,
}

impl Faults {
    pub const NONE: Faults = Faults {
        lost: 0,
        doubled: 0,
        trouble_every: 0,
        off_for: 1,
        at_once: 100,
        keep: 100,
    };

    /// Each world is bad in its own way.
    pub fn of_world(seed: u64) -> Self {
        // Another row of numbers than the one for the world itself.
        let mut random = Random::new(!seed);
        Faults {
            lost: random.within(0..20),
            doubled: random.within(0..20),
            trouble_every: random.within(50..1000),
            off_for: random.within(10..2000),
            at_once: random.within(1..10) as usize,
            keep: random.within(5..100) as usize,
        }
    }
}

struct Machine<N: Node> {
    /// `None` while it's switched off.
    node: Option<N>,
    disk: BadDisk,
    /// Only the alarm that was set last counts. This is its number.
    alarm: u64,
    alarm_at: Time,
}

enum Event<M> {
    Alarm {
        number: u64,
    },
    Message {
        from: Id,
        message: M,
    },
    Request(Request),
    Reply {
        client: u64,
        number: u64,
        reply: Reply,
    },
    /// The client sends its request again, unless something has happened since this attempt.
    AskAgain {
        client: u64,
        attempt: u64,
        whom: Id,
    },
    NextRequest {
        client: u64,
    },
    Trouble,
    Restart,
}

/// A request from the client's point of view.
#[derive(Debug, Clone, PartialEq)]
pub struct Operation {
    pub client: u64,
    pub command: Command,
    pub called: Time,
    /// `None` if no answer ever came. Then nobody knows whether it happened.
    pub returned: Option<(Time, Answer)>,
}

impl fmt::Display for Operation {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let Operation { client, called, .. } = self;
        match &self.returned {
            Some((at, _)) => write!(f, "{called}..{at}")?,
            None => write!(f, "{called}..")?,
        }
        match &self.command {
            Command::Get { key } => write!(f, "  c{client} get {key}")?,
            Command::Set { key, value } => write!(f, "  c{client} set {key} {value}")?,
            Command::Append { key, value } => write!(f, "  c{client} append {key} {value}")?,
        }
        match &self.returned {
            Some((_, Some(answer))) => write!(f, "  got {answer}"),
            Some((_, None)) => write!(f, "  got nothing"),
            None => write!(f, "  no answer"),
        }
    }
}

struct Client {
    asks: Id,
    /// Counts what it has sent, repetitions included.
    attempt: u64,
    number: u64,
    /// The place in the history of the one it's waiting for.
    open: Option<usize>,
}

/// Sorted by time, and what was planned first goes first. The number is the machine's.
type Plan<M> = BTreeMap<(Time, u64), (Id, Event<M>)>;

pub struct Sim<N: Node> {
    pub now: Time,
    machines: Vec<Machine<N>>,
    clients: Vec<Client>,
    events: Plan<N::Message>,
    planned: u64,
    random: Random,
    faults: Faults,
    /// Machines with the same number can hear each other.
    side: Vec<u8>,
    pub history: Vec<Operation>,
    /// Prints everything that happens.
    pub trace: bool,
}

impl<N: Node> Sim<N> {
    pub fn new(seed: u64, machines: usize, clients: usize, faults: Faults) -> Self {
        let mut sim = Sim {
            now: 0,
            machines: Vec::new(),
            clients: Vec::new(),
            events: BTreeMap::new(),
            planned: 0,
            random: Random::new(seed),
            faults,
            side: vec![0; machines],
            history: Vec::new(),
            trace: false,
        };
        for id in 0..machines {
            sim.machines.push(Machine {
                node: None,
                disk: BadDisk::default(),
                alarm: 0,
                alarm_at: 0,
            });
            sim.plan(0, id, Event::Restart);
        }
        for client in 0..clients {
            sim.clients.push(Client {
                asks: 0,
                attempt: 0,
                number: 0,
                open: None,
            });
            sim.plan(
                100,
                client,
                Event::NextRequest {
                    client: client as u64,
                },
            );
        }
        if sim.faults.trouble_every > 0 {
            sim.plan(300, 0, Event::Trouble);
        }
        sim
    }

    fn plan(&mut self, after: Time, place: Id, event: Event<N::Message>) {
        self.planned += 1;
        let key = (self.now + after, self.planned);
        self.events.insert(key, (place, event));
        assert!(self.events.len() < 10_000, "the messages never stop");
    }

    fn say(&self, text: impl FnOnce() -> String) {
        if self.trace {
            println!("{:>6} ms  {}", self.now, text());
        }
    }

    /// Lets the world run until then.
    pub fn run_until(&mut self, end: Time) {
        self.run_and_look(end, |_| {});
    }

    /// The same, with a look at the world after each step.
    pub fn run_and_look(&mut self, end: Time, mut look: impl FnMut(&Self)) {
        while let Some(entry) = self.events.first_entry()
            && entry.key().0 <= end
        {
            let ((at, _), (place, event)) = entry.remove_entry();
            self.now = at;
            self.step(place, event);
            look(self);
        }
        self.now = end;
    }

    /// The machines that are on right now.
    pub fn nodes(&self) -> impl Iterator<Item = (Id, &N)> {
        let nodes = self.machines.iter().enumerate();
        nodes.filter_map(|(id, machine)| Some((id, machine.node.as_ref()?)))
    }

    /// From now on, everything works, and all machines are on.
    pub fn heal(&mut self) {
        self.say(|| "everything is repaired".into());
        self.faults = Faults::NONE;
        self.side.fill(0);
        for id in 0..self.machines.len() {
            self.machines[id].disk.repair();
            if self.machines[id].node.is_none() {
                self.plan(0, id, Event::Restart);
            }
        }
    }

    fn step(&mut self, place: Id, event: Event<N::Message>) {
        match event {
            Event::Alarm { number } => {
                if self.machines[place].alarm == number {
                    self.give(place, Input::Alarm);
                }
            }
            Event::Message { from, message } => {
                if self.side[from] == self.side[place] {
                    self.say(|| format!("{from} -> {place}  {message:?}"));
                    self.give(place, Input::Message { from, message });
                }
            }
            Event::Request(request) => {
                self.say(|| format!("c{} -> {place}  {:?}", request.client, request.command));
                self.give(place, Input::Request(request));
            }
            Event::Reply {
                client,
                number,
                reply,
            } => self.answered(client, number, reply),
            Event::AskAgain {
                client,
                attempt,
                whom,
            } => {
                if self.clients[client as usize].attempt == attempt {
                    self.clients[client as usize].asks = whom;
                    self.ask(client);
                }
            }
            Event::NextRequest { client } => {
                let command = self.random_command();
                let state = &mut self.clients[client as usize];
                state.number += 1;
                state.open = Some(self.history.len());
                self.history.push(Operation {
                    client,
                    command,
                    called: self.now,
                    returned: None,
                });
                self.ask(client);
            }
            Event::Trouble => self.trouble(),
            Event::Restart => self.switch_on(place),
        }
    }

    /// Lets a node work on something, and sends what it wants to send.
    fn give(&mut self, id: Id, input: Input<N::Message>) {
        let machine = &mut self.machines[id];
        let Some(node) = &mut machine.node else {
            return; // it's off, so nobody is listening
        };
        let mut out = Outbox::default();
        let result = node.handle(self.now, input, &mut machine.disk, &mut out);
        if result.is_err() {
            self.crash(id);
            return;
        }
        self.set_alarm(id);
        for (to, message) in out.messages {
            let copies = 1 + u64::from(self.random.percent(self.faults.doubled));
            for _ in 0..copies {
                if !self.random.percent(self.faults.lost) {
                    let delay = self.delay();
                    let message = message.clone();
                    self.plan(delay, to, Event::Message { from: id, message });
                }
            }
        }
        for (client, number, reply) in out.replies {
            if !self.random.percent(self.faults.lost) {
                let event = Event::Reply {
                    client,
                    number,
                    reply,
                };
                let delay = self.delay();
                self.plan(delay, id, event);
            }
        }
    }

    /// Mostly short and sometimes long, so that messages overtake each other.
    fn delay(&mut self) -> Time {
        if self.faults.trouble_every > 0 && self.random.percent(5) {
            self.random.within(10..200)
        } else {
            self.random.within(1..10)
        }
    }

    fn switch_on(&mut self, id: Id) {
        if self.machines[id].node.is_some() {
            return;
        }
        self.say(|| format!("{id} starts"));
        let setup = Setup {
            id,
            machines: self.machines.len(),
            seed: self.random.number(),
            at_once: self.faults.at_once,
            keep: self.faults.keep,
        };
        let machine = &mut self.machines[id];
        match N::start(setup, &mut machine.disk, self.now) {
            Ok(node) => machine.node = Some(node),
            Err(error) if error.kind() == io::ErrorKind::InvalidData => panic!("{id}: {error}"),
            Err(_) => {
                self.crash(id);
                return;
            }
        }
        machine.alarm_at = 0;
        self.set_alarm(id);
    }

    fn set_alarm(&mut self, id: Id) {
        let machine = &mut self.machines[id];
        let Some(node) = &machine.node else { return };
        let at = node.deadline().max(self.now + 1);
        if at != machine.alarm_at {
            machine.alarm_at = at;
            machine.alarm += 1;
            let number = machine.alarm;
            self.plan(at - self.now, id, Event::Alarm { number });
        }
    }

    fn trouble(&mut self) {
        if self.faults.trouble_every == 0 {
            return;
        }
        let next = self.random.within(1..2 * self.faults.trouble_every);
        self.plan(next, 0, Event::Trouble);
        let id = self.any_machine();
        match self.random.within(0..3) {
            0 => {
                if self.random.percent(50) {
                    self.crash(id);
                } else {
                    // Soon, in the middle of whatever it does with its disk then.
                    let operations = self.random.within(0..3);
                    self.machines[id].disk.fail_after(operations);
                }
            }
            1 => {
                for id in 0..self.side.len() {
                    self.side[id] = self.random.within(0..2) as u8;
                }
                self.say(|| format!("the network splits into {:?}", self.side));
            }
            _ => {
                self.say(|| "the network is whole again".into());
                self.side.fill(0);
            }
        }
    }

    fn crash(&mut self, id: Id) {
        self.say(|| format!("{id} crashes"));
        let machine = &mut self.machines[id];
        machine.disk.power_cut(&mut self.random);
        machine.node = None;
        let off = self.random.within(0..self.faults.off_for);
        self.plan(off, id, Event::Restart);
    }

    fn random_command(&mut self) -> Command {
        let key = ["tea", "coffee"][self.random.within(0..2) as usize].to_owned();
        // Each value is another one, so that an answer says whose it is.
        let value = format!("{}.", self.history.len());
        match self.random.within(0..4) {
            0 | 1 => Command::Get { key },
            2 => Command::Append { key, value },
            _ => Command::Set { key, value },
        }
    }

    /// Sends the open request, for the first time or again.
    fn ask(&mut self, client: u64) {
        let whom = self.any_machine();
        let state = &mut self.clients[client as usize];
        let Some(open) = state.open else { return };
        state.attempt += 1;
        let (to, attempt, number) = (state.asks, state.attempt, state.number);
        let request = Request {
            client,
            number,
            command: self.history[open].command.clone(),
        };
        // After half a second without an answer, it tries somebody else.
        let again = Event::AskAgain {
            client,
            attempt,
            whom,
        };
        self.plan(500, 0, again);
        if !self.random.percent(self.faults.lost) {
            let delay = self.delay();
            self.plan(delay, to, Event::Request(request));
        }
    }

    fn answered(&mut self, client: u64, number: u64, reply: Reply) {
        let state = &mut self.clients[client as usize];
        if state.number != number {
            return; // about an earlier request
        }
        let Some(open) = state.open else { return };
        match reply {
            Reply::Done(answer) => {
                state.open = None;
                state.attempt += 1;
                self.say(|| format!("c{client} gets {answer:?}"));
                self.history[open].returned = Some((self.now, answer));
                let pause = self.random.within(1..50);
                self.plan(pause, 0, Event::NextRequest { client });
            }
            Reply::NotMe(other) => {
                let attempt = state.attempt;
                let whom = other.unwrap_or_else(|| self.any_machine());
                let pause = self.random.within(5..30);
                let again = Event::AskAgain {
                    client,
                    attempt,
                    whom,
                };
                self.plan(pause, 0, again);
            }
        }
    }

    fn any_machine(&mut self) -> Id {
        self.random.within(0..self.machines.len() as u64) as Id
    }
}
```
:::

:::solution Changes in the other files
`src/lib.rs` gets `codec`, `disk` and `journal`. In `src/node.rs`, `Setup` has a new field `keep`, and the trait takes any disk and may fail:

```rust
pub trait Node: Sized {
    type Message: Clone + Debug;

    /// Starts with what's on the disk. That's all that is left after a crash.
    fn start(setup: Setup, disk: &mut dyn Disk, now: Time) -> io::Result<Self>;

    /// When it wants to be woken, at the latest.
    fn deadline(&self) -> Time;

    /// After an error, nothing in `out` may be sent, and the machine must stop.
    fn handle(
        &mut self,
        now: Time,
        input: Input<Self::Message>,
        disk: &mut dyn Disk,
        out: &mut Outbox<Self::Message>,
    ) -> io::Result<()>;
}
```

In `src/rules.rs`, `log` is now a `HashMap<usize, Entry>`, because nobody can look into a snapshot. In `check`:

```rust
// Nobody can look into a snapshot. What's in it has to show in the answers.
*compared = (*compared).max(raft.snapshot().0.index);
while *compared < raft.commit {
    *compared += 1;
    let entry = raft.entry(*compared);
    let first = self.log.entry(*compared).or_insert(entry.clone());
    assert_eq!(first, entry, "{world}: {id} has another entry {compared}");
}
```

`tests/figure_8.rs` needs `keep: 100` in its `Setup`.
:::

## Self-check

> [!CHECK]
> - What can be at the end of a file after the power went out?
> - Why may a machine cut off a bad last frame, but not a bad one in the middle?
> - Why must a machine stop when `sync` fails?
> - What belongs in a snapshot besides the data?

## Checkpoint

The store now survives everything that the simulator can think of. In [F4.6](/tracks/rust-full-scale/f4-6-three-real-machines), it leaves the simulator. Three real programs, a real network, real clients, and a real `kill -9`.
