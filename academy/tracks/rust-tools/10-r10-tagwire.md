---
title: "R10: tagwire, code that can't be knocked over"
group: "Part 3: Networked and shipped"
summary: "Decode packets from strangers without ever panicking: find the crashes in a first version, make illegal values impossible with types, give every error a place, let Clippy forbid risky code, and hunt what's left with proptest and cargo-fuzz."
labs: [rust-cargo-workflow]
---
## What you'll build

Sensors around a building send small binary packets. `tagwire` decodes them, and it has to keep working when a packet is damaged, cut short, from another program or sent by someone who wants to do harm:

```text
$ tagwire day.bin
Packet { device: 7, readings: [Temperature(2100), Humidity(Humidity(45)), Label(Label("kitchen")), History(History([2090, 2080]))] }
 WARN tagwire: refused packet=2 error=byte 9: bad humidity
 WARN tagwire: refused packet=3 error=not a tagwire packet
 WARN tagwire: refused packet=4 error=byte 9: 2 more bytes needed, 1 left
Packet { device: 8, readings: [Temperature(-200)] }
 INFO tagwire: finished good=2 bad=3
```

Rust rules out a whole family of disasters: a bad index can't read someone else's memory. But it can still **stop your program**, and a server that anyone can stop with ten bytes is not a safe server.

## What you'll learn

- Where safe Rust still falls over: panics, overflow and memory use
- A `Reader` that takes bytes apart in one place
- Types that can't hold an illegal value
- Error enums that say what went wrong and at which byte
- Clippy lints that refuse risky code
- Logging with **tracing**
- Random tests with **proptest**, and fuzzing with **cargo-fuzz**

## Step 1: the format, and a first version

A packet is `TW`, a version byte (1), a four-byte device number, and then any number of readings. Each reading has a **tag** that says what it is, a **length**, and that many bytes:

```text
54 57  01  00 00 00 07   01 02 08 34            02 01 2d       03 07 6b 69 74 63 68 65 6e
T  W   v1  device 7      temperature, 2 bytes   humidity 45    label, 7 bytes: "kitchen"
                         0x0834 = 21.00 °C
```

| Tag | Reading | Bytes |
|---|---|---|
| 1 | temperature | 2, hundredths of a degree |
| 2 | humidity | 1, percent |
| 3 | label | up to 32, text |
| 4 | history | a four-byte count, then 2 bytes for each earlier temperature |

Tag, length, value: you'll meet this pattern in TLS certificates, Bluetooth, bank cards and DHCP. Numbers are **big-endian**, with the biggest part first, as in most network formats.

```bash
cargo new --lib tagwire && cd tagwire
cargo add anyhow thiserror tracing tracing-subscriber
cargo add --dev proptest
```

This decoder is short, and correct for every correct packet:

```rust
#[derive(Debug, Default)]
pub struct Packet {
    pub device: u32,
    pub celsius: f32,
    pub humidity: u8,
    pub label: String,
    pub history: Vec<i16>,
}

pub fn decode(data: &[u8]) -> Packet {
    let mut packet = Packet {
        device: u32::from_be_bytes(data[3..7].try_into().unwrap()),
        ..Default::default()
    };
    let mut at = 7;
    while at < data.len() {
        let (tag, len) = (data[at], data[at + 1] as usize);
        let value = &data[at + 2..at + 2 + len];
        match tag {
            1 => packet.celsius = i16::from_be_bytes(value.try_into().unwrap()) as f32 / 100.0,
            2 => packet.humidity = value[0],
            3 => packet.label = String::from_utf8(value.to_vec()).unwrap(),
            4 => {
                let count = u32::from_be_bytes(value[..4].try_into().unwrap()) as usize;
                packet.history = Vec::with_capacity(count);
                for pair in value[4..].chunks(2).take(count) {
                    packet
                        .history
                        .push(i16::from_be_bytes(pair.try_into().unwrap()));
                }
            }
            _ => {}
        }
        at += 2 + len;
    }
    packet
}
```

## Step 2: knock it over

Humidity 255 % is accepted without a word. That's the quiet failure. These are the loud ones, each from a packet of at most eleven bytes:

```text
range start index 3 out of range for slice of length 2
index out of bounds: the len is 8 but the index is 8
range end index 11 out of range for slice of length 10
index out of bounds: the len is 0 but the index is 0
called `Result::unwrap()` on an `Err` value: FromUtf8Error { bytes: [255, 254], error: Utf8Error { valid_up_to: 0, error_len: Some(1) } }
```

Every `[...]` and every `unwrap()` is a claim that something can't happen, and the sender decides whether it does. A panic ends the thread. In a small program with one thread, that's the program.

The worst line doesn't panic at all:

```rust
packet.history = Vec::with_capacity(count);
```

`count` comes from the packet. Send `ff ff ff ff` and the program asks for room for 4,294,967,295 numbers, over 8 GB, because thirteen bytes told it to. One such packet may go unnoticed. A few hundred at once will not.

> [!PITFALL]
> Never reserve memory on the word of the sender. Compare what's **announced** with what's **there** first.

## Step 3: one place that takes bytes apart

All the index mistakes come from the same activity: counting bytes by hand. So do it once, in a type that can't get it wrong:

```rust
use crate::DecodeError;

/// Walks through untrusted bytes. This is the only place that takes slices apart.
pub struct Reader<'a> {
    rest: &'a [u8],
    offset: usize,
}

impl<'a> Reader<'a> {
    pub fn new(data: &'a [u8]) -> Self {
        Reader {
            rest: data,
            offset: 0,
        }
    }

    pub fn offset(&self) -> usize {
        self.offset
    }

    pub fn is_empty(&self) -> bool {
        self.rest.is_empty()
    }

    /// The next `n` bytes, or an error if there aren't that many.
    pub fn take(&mut self, n: usize) -> Result<&'a [u8], DecodeError> {
        let too_short = DecodeError::TooShort {
            offset: self.offset,
            wanted: n,
            left: self.rest.len(),
        };
        let (head, tail) = self.rest.split_at_checked(n).ok_or(too_short)?;
        self.rest = tail;
        self.offset = self.offset.saturating_add(n);
        Ok(head)
    }

    /// The next `N` bytes as an array, ready for `from_be_bytes`.
    pub fn array<const N: usize>(&mut self) -> Result<[u8; N], DecodeError> {
        let mut out = [0; N];
        out.copy_from_slice(self.take(N)?); // take returned exactly N bytes
        Ok(out)
    }

    pub fn u8(&mut self) -> Result<u8, DecodeError> {
        self.array().map(u8::from_be_bytes)
    }
}
```

`split_at_checked` returns `None` when the slice is too short, where `split_at` would panic. The rest of the program never writes `data[7..9]` again. It says "the next two bytes, please" and gets them or an error.

The reader also counts, so every error can say **where**. "Byte 9: 2 more bytes needed, 1 left" can be looked up in a hex dump. "Invalid packet" can't.

## Step 4: types that can't be wrong

```rust
/// Relative humidity, always 0 to 100.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Humidity(u8);

impl Humidity {
    pub fn new(percent: u8) -> Option<Self> {
        (percent <= 100).then_some(Humidity(percent))
    }
    pub fn percent(self) -> u8 {
        self.0
    }
}

/// A name for the sensor: at most 32 bytes, and no control characters.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Label(String);

impl Label {
    pub fn new(text: &str) -> Option<Self> {
        (text.len() <= MAX_LABEL && !text.chars().any(char::is_control))
            .then(|| Label(text.to_owned()))
    }
}
```

The field inside `Humidity` is private, so `Humidity::new` is the only way to make one, and it refuses 101. Every function that receives a `Humidity` can rely on it without checking. The check has moved into the type.

`Label` refuses control characters as well as long text. A label ends up on somebody's screen, and `\x1b[2J` in a terminal clears it. An attacker can use that to hide what's above.

The errors are an enum, because callers may want to treat them differently:

```rust
/// Every way a packet can be wrong. `offset` counts bytes from the start of the packet.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[non_exhaustive]
pub enum DecodeError {
    #[error("the packet has {0} bytes, the limit is {MAX_PACKET}")]
    TooLong(usize),
    #[error("byte {offset}: {wanted} more bytes needed, {left} left")]
    TooShort {
        offset: usize,
        wanted: usize,
        left: usize,
    },
    #[error("not a tagwire packet")]
    BadMagic,
    #[error("version {0} is not supported")]
    BadVersion(u8),
    #[error("byte {offset}: bad {field}")]
    BadValue { offset: usize, field: &'static str },
}
```

`#[non_exhaustive]` tells users of the library that there may be more kinds later, so adding one doesn't break their code. [thiserror](/rust-reference/anyhow-and-thiserror) writes the messages.

## Step 5: decode

```rust
/// Decode one packet.
///
/// # Errors
/// Any input that isn't a valid packet gives a `DecodeError`. This function never panics.
pub fn decode(data: &[u8]) -> Result<Self, DecodeError> {
    if data.len() > MAX_PACKET {
        return Err(DecodeError::TooLong(data.len()));
    }
    let mut r = Reader::new(data);
    if r.array()? != MAGIC {
        return Err(DecodeError::BadMagic);
    }
    match r.u8()? {
        VERSION => {}
        other => return Err(DecodeError::BadVersion(other)),
    }
    let device = u32::from_be_bytes(r.array()?);

    let mut readings = Vec::new();
    while !r.is_empty() {
        let tag = r.u8()?;
        let len = usize::from(r.u8()?);
        let offset = r.offset();
        let value = r.take(len)?;
        match decode_reading(tag, value) {
            Ok(Some(reading)) => readings.push(reading),
            Ok(None) => tracing::debug!(device, tag, offset, "skipped an unknown reading"),
            Err(field) => return Err(DecodeError::BadValue { offset, field }),
        }
    }
    Ok(Packet { device, readings })
}
```

`?` does the heavy lifting: the first thing that's missing ends the function with an error. Notice two decisions:

- **An unknown tag is skipped.** Next year's sensors will send more, and today's program should still read the temperature. The length makes that possible. A *known* tag with a wrong value is refused.
- **There's a size limit at the top**, before any work is done.

`decode_reading`, in the solution, matches on the tag and builds one of the types from step 4. The history is the interesting one, now without the trap:

```rust
/// The count must match the bytes that are really there, so nothing is reserved on its word alone.
fn decode_history(value: &[u8]) -> Option<History> {
    let (count, samples) = value.split_first_chunk::<4>()?;
    let (pairs, []) = samples.as_chunks::<2>() else {
        return None;
    };
    if usize::try_from(u32::from_be_bytes(*count)).ok()? != pairs.len() {
        return None;
    }
    History::new(pairs.iter().map(|p| i16::from_be_bytes(*p)).collect())
}
```

The bytes are cut into pairs first, and only then is the count compared with the number of pairs. `collect` reserves room for what's really there: at most 125 numbers, since a length byte can't announce more than 255 bytes.

## Step 6: let the compiler say no

You know now that `[...]` and `unwrap()` are dangerous here. In six months, someone in a hurry won't. Put the rule in the code, at the top of `src/lib.rs`:

```rust
#![deny(
    clippy::unwrap_used,
    clippy::expect_used,
    clippy::panic,
    clippy::indexing_slicing
)]
#![deny(clippy::arithmetic_side_effects, clippy::as_conversions)]
```

With these, `cargo clippy` refuses `unwrap()`, `data[i]`, `a + b` that could overflow, and `as`, which silently cuts numbers off: `300_u32 as u8` is 44. Use `u8::try_from(300)` and get an error instead.

They're too strict for a whole program, and that's fine. Use them where strangers' bytes arrive. In `main.rs`, two counters may simply be added. Tests may use `unwrap()`, which `clippy.toml` allows:

```toml
allow-unwrap-in-tests = true
allow-expect-in-tests = true
allow-panic-in-tests = true
allow-indexing-slicing-in-tests = true
```

Two more settings are in `Cargo.toml`:

```toml
[lints.rust]
unsafe_code = "forbid"

[profile.release]
overflow-checks = true
```

Without `overflow-checks`, a sum that's too big panics in a debug build but **wraps around** in a release build: 250 + 10 becomes 4. A wrong length is worse than a stopped program, so ask for the check in both.

> [!INTERVIEW]
> *"When is `unwrap()` acceptable?"* When a failure would be a bug in your own code and not something the outside world can cause, and in tests. A good answer adds `expect("why this can't fail")`, so the reason is written down where it matters.

## Step 7: the program around it

```rust
use anyhow::{Context, Result};
use std::fs::File;
use std::io::{self, BufRead, BufReader, ErrorKind, Read};
use std::process::ExitCode;
use tagwire::{MAX_PACKET, Packet};
use tracing::{info, warn};

/// The next packet from the stream: two bytes of length, then the packet. `None` at the end.
fn next_packet(input: &mut impl BufRead) -> io::Result<Option<Vec<u8>>> {
    let Some(first) = input.by_ref().bytes().next().transpose()? else {
        return Ok(None); // a clean end, between two packets
    };
    let mut second = [0];
    input.read_exact(&mut second)?;
    let len = usize::from(u16::from_be_bytes([first, second[0]]));
    if len > MAX_PACKET {
        return Err(io::Error::new(
            ErrorKind::InvalidData,
            format!("a packet of {len} bytes is announced"),
        ));
    }
    let mut packet = vec![0; len];
    input.read_exact(&mut packet)?;
    Ok(Some(packet))
}

fn main() -> Result<ExitCode> {
    tracing_subscriber::fmt()
        .with_writer(io::stderr)
        .without_time()
        .init();
    let path = std::env::args_os().nth(1).context("usage: tagwire FILE")?;
    let file = File::open(&path).with_context(|| format!("can't open {}", path.display()))?;
    let mut input = BufReader::new(file);

    let (mut good, mut bad) = (0u64, 0u64);
    while let Some(data) =
        next_packet(&mut input).with_context(|| format!("stopped after {} packets", good + bad))?
    {
        match Packet::decode(&data) {
            Ok(packet) => {
                println!("{packet:?}");
                good += 1;
            }
            Err(error) => {
                warn!(packet = good + bad + 1, %error, "refused");
                bad += 1;
            }
        }
    }
    info!(good, bad, "finished");
    Ok(if bad == 0 {
        ExitCode::SUCCESS
    } else {
        ExitCode::FAILURE
    })
}
```

The library returns errors and decides nothing. `main` decides: a bad **packet** is logged and skipped, but a bad **stream** ends the program. If a length is wrong, everything after it is read from the wrong place, and carrying on would only produce nonsense.

`warn!(packet = ..., %error, "refused")` logs **fields** rather than a sentence. You can count and filter them later, and with `tracing_subscriber`'s `json` feature they come out as JSON. The results go to standard output and the log to standard error, so `tagwire day.bin > readings.txt` keeps them apart.

`examples/samples.rs` in the solution writes the file from the top of this page:

```bash
cargo run --example samples
cargo run -- day.bin
```

## Step 8: tests that invent packets

The example tests check one good packet and one packet for each mistake. **proptest** adds rules, and looks for a case that breaks them:

```rust
proptest! {
    #[test]
    fn what_we_encode_is_what_we_decode(device: u32, readings in vec(reading(), 0..5)) {
        let packet = Packet { device, readings };
        prop_assert_eq!(Packet::decode(&packet.encode().unwrap()), Ok(packet));
    }

    #[test]
    fn a_damaged_packet_never_panics(
        readings in vec(reading(), 1..5),
        damage in vec((any::<prop::sample::Index>(), any::<u8>()), 1..4),
        cut: prop::sample::Index,
    ) {
        let mut data = Packet { device: 7, readings }.encode().unwrap();
        for (at, byte) in damage {
            let at = at.index(data.len());
            data[at] = byte;
        }
        data.truncate(cut.index(data.len() + 1));
        let _ = Packet::decode(&data);
    }
}
```

**The round trip**: whatever you encode, you get back. This one rule tests both directions at once, and it's worth having for every pair of functions that undo each other.

**Damage**: take a good packet, change a few bytes, cut off the end. Completely random bytes would nearly always fail at `TW` and test nothing else. A nearly good packet gets much further in.

If a rule breaks, proptest **shrinks** the case to a small one, prints it, and saves it in `tests/packets.proptest-regressions`. Commit that file, so the case is tried on every run from then on.

## Step 9: fuzzing

A **fuzzer** goes further. It watches which lines of your code each input reaches, keeps the inputs that reach something new, and changes those again. It works its way in. [cargo-fuzz](https://rust-fuzz.github.io/book/cargo-fuzz.html) needs the nightly compiler, only for this, and works on Linux and macOS:

```bash
rustup toolchain install nightly
cargo install cargo-fuzz
cargo fuzz init -t decode
```

`fuzz/fuzz_targets/decode.rs`:

```rust
#![no_main]

use libfuzzer_sys::fuzz_target;
use tagwire::Packet;

fuzz_target!(|data: &[u8]| {
    if let Ok(packet) = Packet::decode(data) {
        let again = packet.encode().expect("what fits once fits again");
        assert_eq!(Packet::decode(&again), Ok(packet));
    }
});
```

It asks for two things: never panic, and if a packet is accepted, it must survive the round trip.

What can it find that the tests can't? To see, we put one mistake back into `decode_history`, `Vec::with_capacity(count)` before the check. The count is still compared afterwards, so every answer is right. **All five tests passed**, the random ones too. Then the fuzzer, starting from one good packet in `fuzz/seeds`:

```bash
mkdir -p fuzz/corpus/decode
cargo +nightly fuzz run decode fuzz/corpus/decode fuzz/seeds -- -max_total_time=60
```

```text
#28	NEW    cov: 191 ft: 272 corp: 11/305b lim: 33 exec/s: 0 rss: 37Mb L: 33/33 MS: 3 ChangeBinInt-ChangeByte-ChangeBinInt-
==5840== ERROR: libFuzzer: out-of-memory (malloc(3604088836))
SUMMARY: libFuzzer: out-of-memory

Failing input:

	fuzz/artifacts/decode/oom-fd262cdb4b3c347e7d3388ef97f7b553c238ef42
```

(Shortened.) In less than a second it had a 33-byte packet that asks for 3.6 GB. The tests only asked "is the answer right?" The fuzzer also watches what the answer **costs**.

With the mistake taken out again, 45 seconds gave this:

```text
Done 4745857 runs in 46 second(s)
```

Nearly five million packets, and nothing found. That isn't proof. It's much more than anyone would try by hand.

> [!TIP]
> When the fuzzer finds something, copy the file from `fuzz/artifacts` into `tests/` and write an ordinary test that reads it with `include_bytes!`. The bug can then never come back unnoticed, even on a machine without a fuzzer.

## Practice

**1.** Which of these can a stranger's packet cause to panic in a release build **with** `overflow-checks = true`? (a) `len - 2` where `len: usize` is 1, (b) `value.first()` on an empty slice, (c) `300_u32 as u8`, (d) `total / count` where `count` is 0.

:::answer
(a) and (d). The subtraction would go below zero, and dividing by zero always panics, with or without the setting. (b) returns `None`. (c) never panics: it quietly gives 44, which can be worse.
:::

**2.** Add tag 5, the battery level in percent. Which places have to change, and which of them does the compiler point out?

:::solution
Give it a type like `Humidity`, or rename that type to `Percent` and use it for both. With `Percent`:

```rust
// src/lib.rs (excerpt)
pub enum Reading {
    // ...
    Battery(Percent),
}

// in encode:
Reading::Battery(b) => (5, vec![b.percent()]),

// in decode_reading:
5 => match value {
    [percent] => Percent::new(*percent).map(Reading::Battery).ok_or("battery")?,
    _ => return Err("battery"),
},
```

The compiler insists on the arm in `encode`, because that `match` must cover every reading. It says nothing about `decode_reading`, where `_` already covers tag 5: battery readings would be skipped as "unknown". The round-trip test finds that, as soon as you add `Battery` to the `reading()` strategy.
:::

**3.** A sensor sends 10,000 bad packets a second. What does `tagwire` do, and what would you change?

:::answer
It writes 10,000 warnings a second. The disk fills up, and the one interesting line is buried. An attacker can use your log against you. Count bad packets per device, and log a summary once a minute, plus the first few in full. The counters `good` and `bad` at the end are the beginning of that.
:::

## Project solution

:::solution Cargo.toml and clippy.toml
```toml
[package]
name = "tagwire"
version = "0.1.0"
edition = "2024"

[dependencies]
anyhow = "1.0.105"
thiserror = "2.0.21"
tracing = "0.1.45"
tracing-subscriber = "0.3.24"

[dev-dependencies]
proptest = "1.12.0"

[lints.rust]
unsafe_code = "forbid"

[profile.release]
overflow-checks = true
```

```toml
allow-unwrap-in-tests = true
allow-expect-in-tests = true
allow-panic-in-tests = true
allow-indexing-slicing-in-tests = true
```
:::

:::solution src/lib.rs
```rust
//! tagwire: decode packets from sensors, whatever the bytes are.
#![deny(
    clippy::unwrap_used,
    clippy::expect_used,
    clippy::panic,
    clippy::indexing_slicing
)]
#![deny(clippy::arithmetic_side_effects, clippy::as_conversions)]

mod reader;

use reader::Reader;
use std::fmt;
use thiserror::Error;

pub const MAX_PACKET: usize = 1024;
pub const MAX_LABEL: usize = 32;
pub const MAX_HISTORY: usize = 100;
const MAGIC: [u8; 2] = *b"TW";
const VERSION: u8 = 1;

/// Every way a packet can be wrong. `offset` counts bytes from the start of the packet.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[non_exhaustive]
pub enum DecodeError {
    #[error("the packet has {0} bytes, the limit is {MAX_PACKET}")]
    TooLong(usize),
    #[error("byte {offset}: {wanted} more bytes needed, {left} left")]
    TooShort {
        offset: usize,
        wanted: usize,
        left: usize,
    },
    #[error("not a tagwire packet")]
    BadMagic,
    #[error("version {0} is not supported")]
    BadVersion(u8),
    #[error("byte {offset}: bad {field}")]
    BadValue { offset: usize, field: &'static str },
}

/// Relative humidity, always 0 to 100.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Humidity(u8);

impl Humidity {
    pub fn new(percent: u8) -> Option<Self> {
        (percent <= 100).then_some(Humidity(percent))
    }
    pub fn percent(self) -> u8 {
        self.0
    }
}

/// A name for the sensor: at most 32 bytes, and no control characters.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Label(String);

impl Label {
    pub fn new(text: &str) -> Option<Self> {
        (text.len() <= MAX_LABEL && !text.chars().any(char::is_control))
            .then(|| Label(text.to_owned()))
    }
}

impl fmt::Display for Label {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.0)
    }
}

/// Up to 100 earlier temperatures, in hundredths of a degree.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct History(Vec<i16>);

impl History {
    pub fn new(values: Vec<i16>) -> Option<Self> {
        (values.len() <= MAX_HISTORY).then_some(History(values))
    }
    pub fn values(&self) -> &[i16] {
        &self.0
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Reading {
    /// Hundredths of a degree Celsius.
    Temperature(i16),
    Humidity(Humidity),
    Label(Label),
    History(History),
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Packet {
    pub device: u32,
    pub readings: Vec<Reading>,
}

impl Packet {
    /// Decode one packet.
    ///
    /// # Errors
    /// Any input that isn't a valid packet gives a `DecodeError`. This function never panics.
    pub fn decode(data: &[u8]) -> Result<Self, DecodeError> {
        if data.len() > MAX_PACKET {
            return Err(DecodeError::TooLong(data.len()));
        }
        let mut r = Reader::new(data);
        if r.array()? != MAGIC {
            return Err(DecodeError::BadMagic);
        }
        match r.u8()? {
            VERSION => {}
            other => return Err(DecodeError::BadVersion(other)),
        }
        let device = u32::from_be_bytes(r.array()?);

        let mut readings = Vec::new();
        while !r.is_empty() {
            let tag = r.u8()?;
            let len = usize::from(r.u8()?);
            let offset = r.offset();
            let value = r.take(len)?;
            match decode_reading(tag, value) {
                Ok(Some(reading)) => readings.push(reading),
                Ok(None) => tracing::debug!(device, tag, offset, "skipped an unknown reading"),
                Err(field) => return Err(DecodeError::BadValue { offset, field }),
            }
        }
        Ok(Packet { device, readings })
    }

    /// Encode a packet, or return `None` if it would be over the size limit.
    pub fn encode(&self) -> Option<Vec<u8>> {
        let mut out = Vec::from(MAGIC);
        out.push(VERSION);
        out.extend(self.device.to_be_bytes());
        for reading in &self.readings {
            let (tag, value) = match reading {
                Reading::Temperature(t) => (1, t.to_be_bytes().to_vec()),
                Reading::Humidity(h) => (2, vec![h.percent()]),
                Reading::Label(l) => (3, l.0.clone().into_bytes()),
                Reading::History(h) => {
                    let count = u32::try_from(h.0.len()).ok()?;
                    let samples = h.0.iter().flat_map(|v| v.to_be_bytes());
                    (4, count.to_be_bytes().into_iter().chain(samples).collect())
                }
            };
            out.push(tag);
            out.push(u8::try_from(value.len()).ok()?);
            out.extend(value);
        }
        (out.len() <= MAX_PACKET).then_some(out)
    }
}

/// One value. `Ok(None)` is a tag from a newer version; `Err` names the field that's wrong.
fn decode_reading(tag: u8, value: &[u8]) -> Result<Option<Reading>, &'static str> {
    let reading = match tag {
        1 => value
            .try_into()
            .ok()
            .map(|b| Reading::Temperature(i16::from_be_bytes(b)))
            .ok_or("temperature")?,
        2 => match value {
            [percent] => Humidity::new(*percent)
                .map(Reading::Humidity)
                .ok_or("humidity")?,
            _ => return Err("humidity"),
        },
        3 => str::from_utf8(value)
            .ok()
            .and_then(Label::new)
            .map(Reading::Label)
            .ok_or("label")?,
        4 => decode_history(value)
            .map(Reading::History)
            .ok_or("history")?,
        _ => return Ok(None),
    };
    Ok(Some(reading))
}

/// The count must match the bytes that are really there, so nothing is reserved on its word alone.
fn decode_history(value: &[u8]) -> Option<History> {
    let (count, samples) = value.split_first_chunk::<4>()?;
    let (pairs, []) = samples.as_chunks::<2>() else {
        return None;
    };
    if usize::try_from(u32::from_be_bytes(*count)).ok()? != pairs.len() {
        return None;
    }
    History::new(pairs.iter().map(|p| i16::from_be_bytes(*p)).collect())
}
```
:::

:::solution src/reader.rs and src/main.rs
```rust
use crate::DecodeError;

/// Walks through untrusted bytes. This is the only place that takes slices apart.
pub struct Reader<'a> {
    rest: &'a [u8],
    offset: usize,
}

impl<'a> Reader<'a> {
    pub fn new(data: &'a [u8]) -> Self {
        Reader {
            rest: data,
            offset: 0,
        }
    }

    pub fn offset(&self) -> usize {
        self.offset
    }

    pub fn is_empty(&self) -> bool {
        self.rest.is_empty()
    }

    /// The next `n` bytes, or an error if there aren't that many.
    pub fn take(&mut self, n: usize) -> Result<&'a [u8], DecodeError> {
        let too_short = DecodeError::TooShort {
            offset: self.offset,
            wanted: n,
            left: self.rest.len(),
        };
        let (head, tail) = self.rest.split_at_checked(n).ok_or(too_short)?;
        self.rest = tail;
        self.offset = self.offset.saturating_add(n);
        Ok(head)
    }

    /// The next `N` bytes as an array, ready for `from_be_bytes`.
    pub fn array<const N: usize>(&mut self) -> Result<[u8; N], DecodeError> {
        let mut out = [0; N];
        out.copy_from_slice(self.take(N)?); // take returned exactly N bytes
        Ok(out)
    }

    pub fn u8(&mut self) -> Result<u8, DecodeError> {
        self.array().map(u8::from_be_bytes)
    }
}
```

```rust
use anyhow::{Context, Result};
use std::fs::File;
use std::io::{self, BufRead, BufReader, ErrorKind, Read};
use std::process::ExitCode;
use tagwire::{MAX_PACKET, Packet};
use tracing::{info, warn};

/// The next packet from the stream: two bytes of length, then the packet. `None` at the end.
fn next_packet(input: &mut impl BufRead) -> io::Result<Option<Vec<u8>>> {
    let Some(first) = input.by_ref().bytes().next().transpose()? else {
        return Ok(None); // a clean end, between two packets
    };
    let mut second = [0];
    input.read_exact(&mut second)?;
    let len = usize::from(u16::from_be_bytes([first, second[0]]));
    if len > MAX_PACKET {
        return Err(io::Error::new(
            ErrorKind::InvalidData,
            format!("a packet of {len} bytes is announced"),
        ));
    }
    let mut packet = vec![0; len];
    input.read_exact(&mut packet)?;
    Ok(Some(packet))
}

fn main() -> Result<ExitCode> {
    tracing_subscriber::fmt()
        .with_writer(io::stderr)
        .without_time()
        .init();
    let path = std::env::args_os().nth(1).context("usage: tagwire FILE")?;
    let file = File::open(&path).with_context(|| format!("can't open {}", path.display()))?;
    let mut input = BufReader::new(file);

    let (mut good, mut bad) = (0u64, 0u64);
    while let Some(data) =
        next_packet(&mut input).with_context(|| format!("stopped after {} packets", good + bad))?
    {
        match Packet::decode(&data) {
            Ok(packet) => {
                println!("{packet:?}");
                good += 1;
            }
            Err(error) => {
                warn!(packet = good + bad + 1, %error, "refused");
                bad += 1;
            }
        }
    }
    info!(good, bad, "finished");
    Ok(if bad == 0 {
        ExitCode::SUCCESS
    } else {
        ExitCode::FAILURE
    })
}
```
:::

:::solution tests/packets.rs
```rust
use proptest::collection::vec;
use proptest::prelude::*;
use tagwire::{DecodeError, History, Humidity, Label, MAX_PACKET, Packet, Reading};

/// "TW", version 1, device 7, then whatever the test adds.
fn packet(readings: &[u8]) -> Vec<u8> {
    [b"TW\x01\0\0\0\x07", readings].concat()
}

fn bad(offset: usize, field: &'static str) -> Result<Packet, DecodeError> {
    Err(DecodeError::BadValue { offset, field })
}

#[test]
fn a_good_packet() {
    let data =
        packet(b"\x01\x02\x08\x34\x02\x01\x2d\x03\x07kitchen\x04\x08\0\0\0\x02\x08\x2a\x08\x20");
    let readings = vec![
        Reading::Temperature(2100),
        Reading::Humidity(Humidity::new(45).unwrap()),
        Reading::Label(Label::new("kitchen").unwrap()),
        Reading::History(History::new(vec![2090, 2080]).unwrap()),
    ];
    assert_eq!(
        Packet::decode(&data),
        Ok(Packet {
            device: 7,
            readings
        })
    );
}

#[test]
fn unknown_readings_are_skipped() {
    let data = packet(b"\x63\x03abc\x02\x01\x2d");
    assert_eq!(Packet::decode(&data).unwrap().readings.len(), 1);
}

#[test]
fn bad_packets_say_what_and_where() {
    assert_eq!(
        Packet::decode(b""),
        Err(DecodeError::TooShort {
            offset: 0,
            wanted: 2,
            left: 0
        })
    );
    assert_eq!(
        Packet::decode(b"GET / HTTP/1.1"),
        Err(DecodeError::BadMagic)
    );
    assert_eq!(
        Packet::decode(b"TW\x02\0\0\0\x07"),
        Err(DecodeError::BadVersion(2))
    );
    assert_eq!(
        Packet::decode(&[0; MAX_PACKET + 1]),
        Err(DecodeError::TooLong(1025))
    );
    let cut = packet(b"\x01\x02\x08");
    assert_eq!(
        Packet::decode(&cut),
        Err(DecodeError::TooShort {
            offset: 9,
            wanted: 2,
            left: 1
        })
    );
    assert_eq!(Packet::decode(&packet(b"\x01\x00")), bad(9, "temperature"));
    assert_eq!(Packet::decode(&packet(b"\x02\x01\x65")), bad(9, "humidity")); // 101 %
    assert_eq!(
        Packet::decode(&packet(b"\x03\x02\xff\xfe")),
        bad(9, "label")
    ); // not UTF-8
    assert_eq!(Packet::decode(&packet(b"\x03\x04\x1b[2J")), bad(9, "label")); // clears a terminal
    assert_eq!(
        Packet::decode(&packet(b"\x04\x04\xff\xff\xff\xff")),
        bad(9, "history")
    ); // "4 billion follow"
}

fn reading() -> impl Strategy<Value = Reading> {
    prop_oneof![
        any::<i16>().prop_map(Reading::Temperature),
        (0u8..=100).prop_map(|p| Reading::Humidity(Humidity::new(p).unwrap())),
        "[a-zé ]{0,16}".prop_map(|s| Reading::Label(Label::new(&s).unwrap())),
        vec(any::<i16>(), 0..=100).prop_map(|v| Reading::History(History::new(v).unwrap())),
    ]
}

proptest! {
    #[test]
    fn what_we_encode_is_what_we_decode(device: u32, readings in vec(reading(), 0..5)) {
        let packet = Packet { device, readings };
        prop_assert_eq!(Packet::decode(&packet.encode().unwrap()), Ok(packet));
    }

    #[test]
    fn a_damaged_packet_never_panics(
        readings in vec(reading(), 1..5),
        damage in vec((any::<prop::sample::Index>(), any::<u8>()), 1..4),
        cut: prop::sample::Index,
    ) {
        let mut data = Packet { device: 7, readings }.encode().unwrap();
        for (at, byte) in damage {
            let at = at.index(data.len());
            data[at] = byte;
        }
        data.truncate(cut.index(data.len() + 1));
        let _ = Packet::decode(&data);
    }
}
```

```bash
cargo test
cargo clippy --all-targets -- -D warnings
```

```text
running 5 tests
test a_good_packet ... ok
test bad_packets_say_what_and_where ... ok
test unknown_readings_are_skipped ... ok
test what_we_encode_is_what_we_decode ... ok
test a_damaged_packet_never_panics ... ok

test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.02s
```
:::

:::solution examples/samples.rs and the fuzz target
```rust
//! cargo run --example samples: write day.bin, five packets of which three are bad.
use std::io::Write;

fn main() -> std::io::Result<()> {
    let packets: [&[u8]; 5] = [
        b"TW\x01\0\0\0\x07\x01\x02\x08\x34\x02\x01\x2d\x03\x07kitchen\x04\x08\0\0\0\x02\x08\x2a\x08\x20",
        b"TW\x01\0\0\0\x07\x02\x01\xff",               // 255 % humidity
        b"GET / HTTP/1.1",                             // somebody else's protocol
        b"TW\x01\0\0\0\x07\x01\x02\x08",               // cut short
        b"TW\x01\0\0\0\x08\x63\x01x\x01\x02\xff\x38",  // tag 0x63 is new to us
    ];
    std::fs::create_dir_all("fuzz/seeds")?;
    std::fs::write("fuzz/seeds/kitchen", packets[0])?;
    let mut file = std::fs::File::create("day.bin")?;
    for packet in packets {
        file.write_all(&u16::try_from(packet.len()).unwrap().to_be_bytes())?;
        file.write_all(packet)?;
    }
    Ok(())
}
```

`fuzz/fuzz_targets/decode.rs`, after `cargo fuzz init -t decode`:

```rust
#![no_main]

use libfuzzer_sys::fuzz_target;
use tagwire::Packet;

fuzz_target!(|data: &[u8]| {
    if let Ok(packet) = Packet::decode(data) {
        let again = packet.encode().expect("what fits once fits again");
        assert_eq!(Packet::decode(&again), Ok(packet));
    }
});
```
:::

> [!CHALLENGE]
> Go back to [R3's authscan](/tracks/rust-tools/r03-authscan), whose input is written by attackers as well. Put the lints from step 6 at the top of its library and see what Clippy says. Then write a fuzz target for its line parser. Start it with a few real log lines in `fuzz/seeds`.

## Quick reference

| Instead of | Use |
|---|---|
| `data[a..b]` | `data.get(a..b)`, `split_at_checked` |
| `data[0]` | `data.first()`, or `match` on a slice pattern |
| `x as u8` | `u8::try_from(x)` |
| `a + b` on untrusted numbers | `checked_add`, `saturating_add` |
| `Vec::with_capacity(announced)` | check it against the bytes that are there |
| `String::from_utf8(v).unwrap()` | `str::from_utf8(v)` and handle the error |
| a `u8` that must be 0 to 100 | a type with a private field and `new() -> Option<Self>` |
| `println!("error")` | `warn!(packet = n, %error, "refused")` |

## Self-check

**Q1.** Rust is memory-safe. Why can this kind of code still take a server down?

:::answer
Memory safety means a bad index can't read or write memory it shouldn't. Rust guarantees that by stopping: it panics. If the sender chooses the index, the sender chooses when you stop. Using too much memory or time is also "safe" in this sense.
:::

**Q2.** Why does the library use an error enum, while `main` uses anyhow?

:::answer
Callers of the library may act differently on each kind, so they need a type they can match on. `main` only adds context and shows the error to a person, and anyhow is made for that.
:::

**Q3.** Why start the fuzzer with a good packet?

:::answer
It changes what it already has. From a good packet, most changes still get past `TW`, the version and the first lengths, so it reaches the interesting code at once instead of first having to discover the format.
:::

**Q4.** Why is a bad packet skipped, but a bad length between packets the end?

:::answer
After a bad packet you still know where the next one starts. After a bad length you don't, and everything you read from then on would be noise that might even look valid.
:::
