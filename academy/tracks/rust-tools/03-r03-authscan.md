---
title: "R3: authscan, a login attack detector"
group: "Part 2: Real-world tools"
summary: Read SSH auth logs, parse them with regex, count attackers and targeted accounts with HashMap, detect brute-force bursts with a sliding window, and flag a login that follows a string of failures.
labs: [linux-incident-triage, linux-pipes-and-text]
---
## What you'll build

`authscan` reads Linux SSH logs (`/var/log/auth.log` on Debian and Ubuntu) and tells you who's knocking, which accounts they're trying, and what deserves a closer look:

```text
$ authscan sample-auth.log
Scanned 21 lines, 17 SSH login events

Top sources of failed logins:
      8  203.0.113.9
      4  192.0.2.44
      2  2001:db8::bad
      1  198.51.100.7

Most-tried user names:
      5  root
      4  admin
      2  deploy
      1  ada
      1  oracle

Successful logins: 2
  Dec 21 03:14:31  deploy from 203.0.113.9
  Dec 21 09:00:03  ada from 198.51.100.7

Alerts:
  [brute force] Dec 21 03:14:02  203.0.113.9: 8 failed logins within 60 s
  [success after failures] Dec 21 03:14:31  203.0.113.9: logged in as deploy after 8 failures
```

That last alert is the one that matters: an address guessed passwords for 30 seconds and then **got in**.

> [!WARNING]
> Run tools like this only on logs from systems you own or are allowed to examine. The addresses in this lesson come from the ranges reserved for documentation (203.0.113.0/24, 192.0.2.0/24, 198.51.100.0/24, 2001:db8::/32).

## What you'll learn

- Regular expressions with the **regex** crate: named groups, verbose mode, compiling once with `LazyLock`
- Parsing into a struct and an enum, and returning `Option` for "not a line I care about"
- `IpAddr` from the standard library, which accepts IPv4 and IPv6
- Counting with `HashMap`, and a generic `top` function with trait bounds
- A sliding time window with `VecDeque`
- A `Detector` **trait** with two implementations, used through `Vec<Box<dyn Detector>>`

## Step 1: the sample log

Save this as `sample-auth.log`. It has noise (cron, sudo, session lines), a fast password-guessing burst, a slow scanner, a normal user who mistyped once, and an IPv6 address:

```text
Dec 21 03:10:01 web1 CRON[2101]: pam_unix(cron:session): session opened for user root(uid=0) by (uid=0)
Dec 21 03:14:02 web1 sshd[2231]: Failed password for invalid user admin from 203.0.113.9 port 51234 ssh2
Dec 21 03:14:05 web1 sshd[2233]: Failed password for invalid user admin from 203.0.113.9 port 51240 ssh2
Dec 21 03:14:09 web1 sshd[2235]: Failed password for root from 203.0.113.9 port 51248 ssh2
Dec 21 03:14:12 web1 sshd[2237]: Failed password for invalid user oracle from 203.0.113.9 port 51252 ssh2
Dec 21 03:14:16 web1 sshd[2239]: Failed password for invalid user test from 203.0.113.9 port 51260 ssh2
Dec 21 03:14:19 web1 sshd[2241]: Failed password for root from 203.0.113.9 port 51266 ssh2
Dec 21 03:14:23 web1 sshd[2243]: Failed password for deploy from 203.0.113.9 port 51270 ssh2
Dec 21 03:14:27 web1 sshd[2245]: Failed password for deploy from 203.0.113.9 port 51276 ssh2
Dec 21 03:14:31 web1 sshd[2247]: Accepted password for deploy from 203.0.113.9 port 51282 ssh2
Dec 21 03:14:31 web1 sshd[2247]: pam_unix(sshd:session): session opened for user deploy(uid=1002) by (uid=0)
Dec 21 04:00:10 web1 sshd[2301]: Failed password for root from 192.0.2.44 port 40100 ssh2
Dec 21 04:05:12 web1 sshd[2307]: Failed password for root from 192.0.2.44 port 40188 ssh2
Dec 21 04:10:15 web1 sshd[2315]: Failed password for invalid user ubuntu from 192.0.2.44 port 40260 ssh2
Dec 21 04:15:19 web1 sshd[2322]: Failed password for root from 192.0.2.44 port 40311 ssh2
Dec 21 08:59:58 web1 sshd[2990]: Failed password for ada from 198.51.100.7 port 50010 ssh2
Dec 21 09:00:03 web1 sshd[2995]: Accepted publickey for ada from 198.51.100.7 port 50022 ssh2: ED25519 SHA256:Vq1xT2b8
Dec 21 09:00:03 web1 sshd[2995]: pam_unix(sshd:session): session opened for user ada(uid=1000) by (uid=0)
Dec 21 12:30:44 web1 sshd[3410]: Failed password for invalid user admin from 2001:db8::bad port 41000 ssh2
Dec 21 12:30:46 web1 sshd[3412]: Failed password for invalid user admin from 2001:db8::bad port 41002 ssh2
Dec 21 13:45:00 web1 sudo:      ada : TTY=pts/0 ; PWD=/home/ada ; USER=root ; COMMAND=/usr/bin/apt update
```

```bash
cargo new authscan
cd authscan
cargo add clap -F derive
cargo add regex anyhow
```

## Step 2: what an event is

```rust
#[derive(Debug, Clone, PartialEq)]
pub struct Event {
    pub at: u32,      // seconds since the start of the year
    pub ip: IpAddr,
    pub user: String,
    pub kind: Kind,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Kind {
    Failed,      // a wrong password for a real account
    InvalidUser, // an account that doesn't exist
    Accepted,    // a successful login
}
```

Syslog timestamps (`Dec 21 03:14:02`) have no year, so `at` counts seconds from 1 January. That's enough to measure gaps between events and to print the time back.

## Step 3: a regex, compiled once

```rust
static LINE: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(
        r"(?x)
        ^(?<mon>[A-Z][a-z]{2})\s+(?<day>\d{1,2})\s(?<h>\d\d):(?<m>\d\d):(?<s>\d\d)
        \s\S+\ssshd\[\d+\]:\s
        (?<what>Failed|Accepted)\s\S+\sfor\s
        (?<invalid>invalid\suser\s)?(?<user>\S+)\sfrom\s(?<ip>\S+)\sport",
    )
    .expect("the log pattern is valid")
});
```

- `(?x)` turns on **verbose mode**: whitespace and new lines in the pattern are ignored, so it can be spread out. Real spaces are written `\s`.
- `(?<name>…)` is a **named group**; `caps["name"]` reads it.
- `LazyLock` builds the `Regex` the first time it's used and shares it after that. Compiling a regex is slow compared with matching, so never build one inside a loop.
- `.expect(…)` is right here: the pattern is fixed, so failing to compile it is a bug, not a user error.

## Step 4: parse a line

```rust
pub fn parse_line(line: &str) -> Option<Event> {
    let caps = LINE.captures(line)?;
    let month = MONTHS.iter().position(|m| *m == &caps["mon"])?;
    let num = |name: &str| caps[name].parse::<u32>().ok();
    let day = num("day")?;
    let at = (DAYS_BEFORE[month] + day - 1) * 86_400 + num("h")? * 3600 + num("m")? * 60 + num("s")?;
    let kind = match (&caps["what"], caps.name("invalid").is_some()) {
        ("Accepted", _) => Kind::Accepted,
        (_, true) => Kind::InvalidUser,
        _ => Kind::Failed,
    };
    Some(Event {
        at,
        ip: caps["ip"].parse().ok()?,
        user: caps["user"].to_string(),
        kind,
    })
}
```

Every `?` here works on an `Option`: any piece that doesn't fit and the whole function returns `None`, meaning "skip this line". Matching on a **tuple** handles two questions at once. And `caps["ip"].parse::<IpAddr>()` validates the address for free: `999.1.1.1` is rejected, and IPv6 works too.

## Step 5: count things

```rust
pub fn top<K: Ord + Clone>(counts: &HashMap<K, usize>, n: usize) -> Vec<(K, usize)> {
    let mut list: Vec<(K, usize)> = counts.iter().map(|(k, v)| (k.clone(), *v)).collect();
    list.sort_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(&b.0)));
    list.truncate(n);
    list
}
```

One generic function serves both top lists: addresses (`HashMap<IpAddr, usize>`) and user names (`HashMap<String, usize>`). The **bounds** say what it needs from `K`: `Ord` to break ties in a fixed order, and `Clone` to copy keys into the result. See [traits and generics](/rust-reference/traits-and-generics).

## Step 6: a trait for detectors

Each kind of alert is a separate rule. A trait gives them one shape:

```rust
pub trait Detector {
    fn name(&self) -> &'static str;
    fn observe(&mut self, event: &Event);
    fn findings(&self) -> Vec<Finding>;
}
```

`main` keeps them in a `Vec<Box<dyn Detector>>`, a list of **different** types behind one interface, and feeds every event to each. Adding a third rule later means writing one struct and one line in `main`.

## Step 7: a sliding window

A brute-force attack is many failures **close together**. For each address, keep the times of recent failures in a `VecDeque`, drop the ones older than the window from the front, and check how many remain:

```rust
let times = self.recent.entry(event.ip).or_default();
times.push_back(event.at);
while let Some(&first) = times.front()
    && event.at.saturating_sub(first) > self.window
{
    times.pop_front(); // slide the window forward
}
if times.len() >= self.threshold {
    // remember the biggest burst for this address
}
```

`VecDeque` makes adding at the back and removing at the front both cheap. The `while let … &&` is a let chain: loop while there is a first item **and** it's too old.

> [!PITFALL]
> Logs are usually in order, but not always (concatenated rotated files, clock changes). `saturating_sub` returns 0 instead of panicking when `first` is later than `event.at`. With plain `-`, an out-of-order line would crash a debug build with "attempt to subtract with overflow".

## Step 8: success after failures

The second detector counts failures per address and raises a finding when that address then logs in. In the sample, `203.0.113.9` tried eight times and then logged in as `deploy`: either the password was guessed, or the real user happened to share that address. Either way, a human should look.

## Practice

**1.** The slow scanner `192.0.2.44` failed four times, five minutes apart, and no alert fired. Write a detector that flags any address with `N` or more failures in total, however slow.

:::solution
```rust
pub struct TotalFailures {
    limit: usize,
    counts: BTreeMap<IpAddr, (usize, u32)>, // count, first seen
}

impl Detector for TotalFailures {
    fn name(&self) -> &'static str {
        "many failures"
    }

    fn observe(&mut self, event: &Event) {
        if event.kind != Kind::Accepted {
            let entry = self.counts.entry(event.ip).or_insert((0, event.at));
            entry.0 += 1;
        }
    }

    fn findings(&self) -> Vec<Finding> {
        self.counts
            .iter()
            .filter(|(_, (n, _))| *n >= self.limit)
            .map(|(&ip, &(n, at))| Finding { ip, at, message: format!("{n} failed logins in total") })
            .collect()
    }
}
```

Add `Box::new(TotalFailures { limit: 4, counts: BTreeMap::new() })` to the list in `main`.
:::

**2.** Why is `parse_line` returning `Option<Event>` better here than `Result<Event, ParseError>`?

:::answer
Most lines in an auth log aren't SSH login lines (cron, sudo, PAM sessions). Skipping them is normal, not an error, and there's nothing useful to tell the user about each one. `Option` says exactly that: "an event, or nothing here".
:::

**3.** Add `--json` that prints the alerts as JSON for a SIEM or a script.

:::hint
Add serde with the `derive` feature and derive `Serialize` on `Finding`. `IpAddr` already implements `Serialize`. Collect every detector's findings into one `Vec` and print `serde_json::to_string_pretty(&all)?`.
:::

## Project solution

> [!PROJECT]
> Build `authscan`:
> 1. reads log files, or standard input, line by line;
> 2. understands `Failed password`, `Failed password for invalid user` and `Accepted …` lines from sshd, for IPv4 and IPv6, and ignores everything else;
> 3. prints the top failing addresses, the most-tried user names and every successful login;
> 4. raises a **brute force** alert for `--threshold` failures within `--window` seconds from one address, and a **success after failures** alert;
> 5. has tests for parsing, the window, and each detector.

:::solution Project solution
`src/lib.rs`, with 7 tests:

```rust
//! authscan: find brute-force attacks and suspicious logins in SSH auth logs.

use std::collections::{BTreeMap, HashMap, VecDeque};
use std::net::IpAddr;
use std::sync::LazyLock;

use regex::Regex;

/// One interesting line from an auth log.
#[derive(Debug, Clone, PartialEq)]
pub struct Event {
    /// Seconds since the start of the year (syslog lines have no year).
    pub at: u32,
    pub ip: IpAddr,
    pub user: String,
    pub kind: Kind,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Kind {
    /// A wrong password for a real account.
    Failed,
    /// A login attempt for an account that doesn't exist.
    InvalidUser,
    /// A successful login.
    Accepted,
}

static LINE: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(
        r"(?x)
        ^(?<mon>[A-Z][a-z]{2})\s+(?<day>\d{1,2})\s(?<h>\d\d):(?<m>\d\d):(?<s>\d\d)
        \s\S+\ssshd\[\d+\]:\s
        (?<what>Failed|Accepted)\s\S+\sfor\s
        (?<invalid>invalid\suser\s)?(?<user>\S+)\sfrom\s(?<ip>\S+)\sport",
    )
    .expect("the log pattern is valid")
});

const MONTHS: [&str; 12] = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
];
const DAYS_BEFORE: [u32; 12] = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];

/// Parses an sshd line; anything else (and anything malformed) gives `None`.
pub fn parse_line(line: &str) -> Option<Event> {
    let caps = LINE.captures(line)?;
    let month = MONTHS.iter().position(|m| *m == &caps["mon"])?;
    let num = |name: &str| caps[name].parse::<u32>().ok();
    let day = num("day")?;
    let at =
        (DAYS_BEFORE[month] + day - 1) * 86_400 + num("h")? * 3600 + num("m")? * 60 + num("s")?;
    let kind = match (&caps["what"], caps.name("invalid").is_some()) {
        ("Accepted", _) => Kind::Accepted,
        (_, true) => Kind::InvalidUser,
        _ => Kind::Failed,
    };
    Some(Event {
        at,
        ip: caps["ip"].parse().ok()?,
        user: caps["user"].to_string(),
        kind,
    })
}

/// Turns seconds since the start of the year back into "Dec 21 03:14:07".
pub fn clock(at: u32) -> String {
    let day_of_year = at / 86_400;
    let month = DAYS_BEFORE
        .iter()
        .rposition(|&d| d <= day_of_year)
        .unwrap_or(0);
    let day = day_of_year - DAYS_BEFORE[month] + 1;
    let secs = at % 86_400;
    format!(
        "{} {day:>2} {:02}:{:02}:{:02}",
        MONTHS[month],
        secs / 3600,
        secs / 60 % 60,
        secs % 60
    )
}

/// Something a detector thinks a human should look at.
#[derive(Debug, Clone, PartialEq)]
pub struct Finding {
    pub ip: IpAddr,
    pub at: u32,
    pub message: String,
}

/// A rule that watches events one by one and reports findings at the end.
pub trait Detector {
    fn name(&self) -> &'static str;
    fn observe(&mut self, event: &Event);
    fn findings(&self) -> Vec<Finding>;
}

/// Flags an address with `threshold` or more failures inside any `window` seconds.
pub struct BruteForce {
    window: u32,
    threshold: usize,
    recent: HashMap<IpAddr, VecDeque<u32>>,
    worst: BTreeMap<IpAddr, (usize, u32)>, // biggest burst seen, and when it started
}

impl BruteForce {
    pub fn new(window: u32, threshold: usize) -> Self {
        Self {
            window,
            threshold,
            recent: HashMap::new(),
            worst: BTreeMap::new(),
        }
    }
}

impl Detector for BruteForce {
    fn name(&self) -> &'static str {
        "brute force"
    }

    fn observe(&mut self, event: &Event) {
        if event.kind == Kind::Accepted {
            return;
        }
        let times = self.recent.entry(event.ip).or_default();
        times.push_back(event.at);
        while let Some(&first) = times.front()
            && event.at.saturating_sub(first) > self.window
        {
            times.pop_front(); // slide the window forward
        }
        if times.len() >= self.threshold {
            let start = times[0];
            let best = self.worst.entry(event.ip).or_insert((0, start));
            if times.len() > best.0 {
                *best = (times.len(), start);
            }
        }
    }

    fn findings(&self) -> Vec<Finding> {
        self.worst
            .iter()
            .map(|(&ip, &(count, at))| Finding {
                ip,
                at,
                message: format!("{count} failed logins within {} s", self.window),
            })
            .collect()
    }
}

/// Flags a successful login from an address that failed at least `min_failures` times first.
pub struct SuccessAfterFailures {
    min_failures: usize,
    failures: HashMap<IpAddr, usize>,
    hits: Vec<Finding>,
}

impl SuccessAfterFailures {
    pub fn new(min_failures: usize) -> Self {
        Self {
            min_failures,
            failures: HashMap::new(),
            hits: Vec::new(),
        }
    }
}

impl Detector for SuccessAfterFailures {
    fn name(&self) -> &'static str {
        "success after failures"
    }

    fn observe(&mut self, event: &Event) {
        let failed = self.failures.entry(event.ip).or_insert(0);
        match event.kind {
            Kind::Failed | Kind::InvalidUser => *failed += 1,
            Kind::Accepted if *failed >= self.min_failures => self.hits.push(Finding {
                ip: event.ip,
                at: event.at,
                message: format!("logged in as {} after {failed} failures", event.user),
            }),
            Kind::Accepted => {}
        }
    }

    fn findings(&self) -> Vec<Finding> {
        self.hits.clone()
    }
}

/// Totals for the summary part of the report.
#[derive(Debug, Default)]
pub struct Summary {
    pub events: usize,
    pub failures_by_ip: HashMap<IpAddr, usize>,
    pub users_tried: HashMap<String, usize>,
    pub accepted: Vec<Event>,
}

impl Summary {
    pub fn add(&mut self, e: &Event) {
        self.events += 1;
        if e.kind == Kind::Accepted {
            self.accepted.push(e.clone());
        } else {
            *self.failures_by_ip.entry(e.ip).or_insert(0) += 1;
            *self.users_tried.entry(e.user.clone()).or_insert(0) += 1;
        }
    }
}

/// The `n` largest entries of a count map, largest first, ties by key.
pub fn top<K: Ord + Clone>(counts: &HashMap<K, usize>, n: usize) -> Vec<(K, usize)> {
    let mut list: Vec<(K, usize)> = counts.iter().map(|(k, v)| (k.clone(), *v)).collect();
    list.sort_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(&b.0)));
    list.truncate(n);
    list
}

#[cfg(test)]
mod tests {
    use super::*;

    const FAILED: &str = "Dec 21 03:14:07 web1 sshd[2231]: Failed password for root from 203.0.113.9 port 51234 ssh2";
    const INVALID: &str = "Dec 21 03:14:09 web1 sshd[2233]: Failed password for invalid user admin from 203.0.113.9 port 51240 ssh2";
    const OK: &str = "Dec 21 09:02:44 web1 sshd[3001]: Accepted publickey for ada from 198.51.100.7 port 50022 ssh2: ED25519 SHA256:abc";

    fn ev(at: u32, ip: &str, kind: Kind) -> Event {
        Event {
            at,
            ip: ip.parse().unwrap(),
            user: "root".into(),
            kind,
        }
    }

    #[test]
    fn parses_the_three_kinds() {
        let e = parse_line(FAILED).unwrap();
        assert_eq!(
            (e.kind, e.user.as_str(), e.ip.to_string().as_str()),
            (Kind::Failed, "root", "203.0.113.9")
        );
        assert_eq!(parse_line(INVALID).unwrap().kind, Kind::InvalidUser);
        assert_eq!(parse_line(INVALID).unwrap().user, "admin");
        assert_eq!(parse_line(OK).unwrap().kind, Kind::Accepted);
    }

    #[test]
    fn ignores_other_lines_and_bad_addresses() {
        assert_eq!(
            parse_line("Dec 21 03:14:07 web1 CRON[11]: session opened for user root"),
            None
        );
        assert_eq!(
            parse_line(&FAILED.replace("203.0.113.9", "999.1.1.1")),
            None
        );
        assert_eq!(parse_line(""), None);
    }

    #[test]
    fn timestamps_round_trip() {
        let e = parse_line(FAILED).unwrap();
        assert_eq!(clock(e.at), "Dec 21 03:14:07");
        assert_eq!(
            clock(parse_line(&FAILED.replace("Dec 21", "Jan  1")).unwrap().at),
            "Jan  1 03:14:07"
        );
    }

    #[test]
    fn brute_force_needs_a_burst_inside_the_window() {
        let mut d = BruteForce::new(60, 3);
        for t in [0, 50, 100, 150] {
            d.observe(&ev(t, "203.0.113.9", Kind::Failed)); // never 3 within 60 s
        }
        assert!(d.findings().is_empty());
        for t in [200, 210, 220, 230] {
            d.observe(&ev(t, "203.0.113.9", Kind::Failed));
        }
        let f = d.findings();
        assert_eq!(f.len(), 1);
        assert_eq!(
            (f[0].at, f[0].message.as_str()),
            (200, "4 failed logins within 60 s")
        );
    }

    #[test]
    fn brute_force_counts_each_address_separately() {
        let mut d = BruteForce::new(60, 3);
        for (i, ip) in ["192.0.2.1", "192.0.2.2", "192.0.2.3"].iter().enumerate() {
            d.observe(&ev(i as u32, ip, Kind::Failed));
        }
        assert!(d.findings().is_empty());
    }

    #[test]
    fn success_after_failures_is_flagged() {
        let mut d = SuccessAfterFailures::new(3);
        for t in 0..3 {
            d.observe(&ev(t, "203.0.113.9", Kind::InvalidUser));
        }
        d.observe(&ev(10, "198.51.100.7", Kind::Accepted)); // a different address: fine
        d.observe(&ev(20, "203.0.113.9", Kind::Accepted));
        let f = d.findings();
        assert_eq!(f.len(), 1);
        assert_eq!(f[0].message, "logged in as root after 3 failures");
    }

    #[test]
    fn top_breaks_ties_by_key() {
        let counts = HashMap::from([("b", 2), ("a", 2), ("c", 5)]);
        assert_eq!(top(&counts, 2), vec![("c", 5), ("a", 2)]);
    }
}
```

`src/main.rs`:

```rust
use std::fs::File;
use std::io::{self, BufRead, BufReader};
use std::path::PathBuf;

use anyhow::{Context, Result};
use authscan::{BruteForce, Detector, SuccessAfterFailures, Summary, clock, parse_line, top};
use clap::Parser;

/// Find brute-force attacks and suspicious logins in SSH auth logs
#[derive(Parser)]
#[command(version, about)]
struct Args {
    /// Log files (standard input if none), e.g. /var/log/auth.log
    files: Vec<PathBuf>,
    /// Window for burst detection, in seconds
    #[arg(short, long, default_value_t = 60)]
    window: u32,
    /// Failures inside the window that count as an attack
    #[arg(short, long, default_value_t = 5)]
    threshold: usize,
    /// How many entries to show in each top list
    #[arg(long, default_value_t = 5)]
    top: usize,
}

fn main() -> Result<()> {
    let args = Args::parse();
    let mut detectors: Vec<Box<dyn Detector>> = vec![
        Box::new(BruteForce::new(args.window, args.threshold)),
        Box::new(SuccessAfterFailures::new(args.threshold)),
    ];
    let mut summary = Summary::default();
    let mut lines = 0usize;

    let mut scan = |reader: Box<dyn BufRead>| -> io::Result<()> {
        for line in reader.lines() {
            let line = line?;
            lines += 1;
            if let Some(event) = parse_line(&line) {
                summary.add(&event);
                for d in detectors.iter_mut() {
                    d.observe(&event);
                }
            }
        }
        Ok(())
    };

    if args.files.is_empty() {
        scan(Box::new(io::stdin().lock())).context("reading standard input")?;
    }
    for path in &args.files {
        let file = File::open(path).with_context(|| format!("opening {}", path.display()))?;
        scan(Box::new(BufReader::new(file)))
            .with_context(|| format!("reading {}", path.display()))?;
    }

    println!("Scanned {lines} lines, {} SSH login events", summary.events);
    println!("\nTop sources of failed logins:");
    for (ip, n) in top(&summary.failures_by_ip, args.top) {
        println!("  {n:>5}  {ip}");
    }
    println!("\nMost-tried user names:");
    for (user, n) in top(&summary.users_tried, args.top) {
        println!("  {n:>5}  {user}");
    }
    println!("\nSuccessful logins: {}", summary.accepted.len());
    for e in &summary.accepted {
        println!("  {}  {} from {}", clock(e.at), e.user, e.ip);
    }

    let mut alerts = 0;
    println!("\nAlerts:");
    for d in &detectors {
        for f in d.findings() {
            alerts += 1;
            println!("  [{}] {}  {}: {}", d.name(), clock(f.at), f.ip, f.message);
        }
    }
    if alerts == 0 {
        println!("  none");
    }
    Ok(())
}
```

On a real server, try it on today's log (reading it needs root or the `adm` group):

```bash
cargo build --release
sudo ./target/release/authscan /var/log/auth.log
journalctl -u ssh --since today | ./target/release/authscan    # systems that log only to the journal
```
:::

> [!CHALLENGE]
> Read compressed rotated logs (`auth.log.2.gz`) with the **flate2** crate's `GzDecoder`, so `authscan /var/log/auth.log*` covers the last few weeks. Then turn the "success after failures" finding into an exit code of 3, so a cron job or a CI check can react to it.

## Quick reference

| Need | Use |
|---|---|
| Compile a regex once | `static RE: LazyLock<Regex> = LazyLock::new(\|\| Regex::new(…).expect(…));` |
| Named groups | `(?<name>…)`, then `caps["name"]` or `caps.name("name")` |
| Readable pattern | `(?x)` verbose mode |
| Parse an IP address | `s.parse::<IpAddr>()` |
| Sliding window | `VecDeque`: `push_back`, `front`, `pop_front` |
| Count into a map | `*map.entry(k).or_insert(0) += 1` |
| Different types, one interface | `Vec<Box<dyn Trait>>` |
| Subtract without panicking | `a.saturating_sub(b)` |

## Self-check

**Q1.** Why is `LINE` a `static LazyLock<Regex>` instead of a `Regex::new` call inside `parse_line`?

:::answer
Compiling a regex is far more expensive than matching one. Inside `parse_line` it would be rebuilt for every line of the log. `LazyLock` compiles it once, on first use, and shares it (safely, even across threads) after that.
:::

**Q2.** What does `Vec<Box<dyn Detector>>` let you do that `Vec<BruteForce>` can't?

:::answer
Hold different detector types in one list. Each `Box<dyn Detector>` is a pointer to some type that implements the trait, and calls go through the trait at run time. `Vec<BruteForce>` can only hold `BruteForce` values.
:::

**Q3.** An attacker sends one guess every 90 seconds. With the default `--window 60 --threshold 5`, what does authscan report, and how could you catch them?

:::answer
No brute-force alert: there's never more than one failure in any 60-second window. They'd still appear at the top of "Top sources of failed logins". To alert on them, widen the window (`--window 3600`) or add a total-failures detector like the one in practice task 1.
:::
