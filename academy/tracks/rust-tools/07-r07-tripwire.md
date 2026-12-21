---
title: "R7: tripwire, a file integrity monitor"
group: "Part 3: Networked and shipped"
summary: Build tripwire, which records a SHA-256 baseline of a folder and later reports every file that was added, removed or changed, and learn streaming hashes with sha2, hex encoding, serde baselines, BTreeMap diffs, glob ignore rules and parallel work with rayon.
labs: [linux-incident-triage]
---
## What you'll build

Attackers who get onto a server change files: a web shell in the site folder, a new SSH key, a skimming script added to a checkout page. A **file integrity monitor** catches that by remembering what every file looked like. `tripwire` does it in two commands:

```text
$ tripwire init site -i tripwire.toml
recorded 4 files in 803.88µs to tripwire.json
$ tripwire check site -i tripwire.toml
ADDED     www/shell.php
REMOVED   www/style.css
MODIFIED  conf/users.txt
          was 49e29e81e2ff5af9 (12 bytes)
          now 88234bc08679ab79 (26 bytes)
MODIFIED  www/index.html
          was 72c48f9b21b42d12 (14 bytes)
          now 33d33c87a6daa026 (67 bytes)
1 added, 1 removed, 2 modified
$ echo $?
1
```

Log files and caches change all the time, so `tripwire.toml` lists patterns to ignore. Exit code 1 means "something changed", ready for cron to alert on. Tools like AIDE, Tripwire and OSSEC work the same way, and file integrity monitoring is required by standards such as PCI DSS.

## What you'll learn

- Cryptographic hashes, and why SHA-256 rather than a fast checksum
- Hashing a file of any size in fixed memory with the **sha2** crate
- Turning bytes into hex yourself
- A baseline file with serde: structs in, JSON out, and a version number
- Comparing two `BTreeMap`s to find added, removed and modified entries
- Glob ignore rules with **globset**
- Using every CPU core with **rayon**, and measuring whether it helped
- Where to keep a baseline so an attacker can't just update it

## Step 1: set up

```bash
cargo new tripwire
cd tripwire
cargo add clap -F derive
cargo add serde -F derive
cargo add sha2 rayon walkdir globset serde_json toml anyhow
cargo add --dev tempfile
```

## Step 2: why SHA-256

A **cryptographic hash** turns any amount of data into a fixed-size fingerprint (32 bytes for SHA-256) with two properties that matter here: change one bit of the input and about half the output bits change, and nobody knows how to make a **different** file with the **same** hash. A fast checksum such as CRC32 has the first property but not the second: an attacker can pad a modified file until its checksum matches the original. With SHA-256 they can't.

```rust
use sha2::{Digest, Sha256};

let hash = Sha256::digest(b"abc");
let hex: String = hash.iter().map(|b| format!("{b:02x}")).collect();
println!("{hex}");
```

```text
ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad
```

That value is the official test vector for `"abc"` in the SHA-256 standard, so it makes a good unit test. `{b:02x}` prints each byte as two lowercase hex digits; collecting the strings into a `String` joins them.

## Step 3: hash any size of file

`Sha256::digest` needs all the data in memory at once. For files, feed the hasher in chunks so a 10 GB disk image uses the same 64 KiB as a 1 KB config file:

```rust
// src/lib.rs (excerpt)
pub fn hash_file(path: &Path) -> io::Result<FileRecord> {
    let mut file = File::open(path)?;
    let mut hasher = Sha256::new();
    let mut buf = vec![0u8; 64 * 1024];
    let mut size = 0u64;
    loop {
        let n = file.read(&mut buf)?;
        if n == 0 {
            break; // end of file
        }
        hasher.update(&buf[..n]);
        size += n as u64;
    }
    Ok(FileRecord { sha256: to_hex(&hasher.finalize()), size })
}
```

`read` may return fewer bytes than the buffer holds, so only `&buf[..n]` is hashed. `finalize` consumes the hasher and returns the 32-byte result. The buffer is a `Vec` on the heap rather than a 64 KiB array on the stack, which would be large for a thread's stack.

## Step 4: the baseline

```rust
// src/lib.rs (excerpt)
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct FileRecord {
    pub sha256: String,
    pub size: u64,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct Baseline {
    pub version: u32,
    pub root: PathBuf,
    pub files: BTreeMap<String, FileRecord>,
}
```

Saved with `serde_json::to_string_pretty`, it looks like this:

```json
{
  "version": 1,
  "root": "/tmp/site",
  "files": {
    "conf/app.toml": {
      "sha256": "...",
      "size": 11
    }
  }
}
```

Three choices worth copying:

- **A version field.** When the format changes, old baselines are rejected with a clear message instead of misread.
- **Relative paths with `/`.** The baseline still works if the folder moves, and reads the same on Windows.
- **`BTreeMap`, not `HashMap`.** It keeps keys sorted, so the JSON is stable (easy to diff and review in git) and the reports come out in path order.

## Step 5: what changed

```rust
// src/lib.rs (excerpt)
pub fn diff(old: &BTreeMap<String, FileRecord>, new: &BTreeMap<String, FileRecord>) -> Changes {
    let mut changes = Changes::default();
    for (path, before) in old {
        match new.get(path) {
            None => changes.removed.push(path.clone()),
            Some(after) if after != before => changes.modified.push((path.clone(), before.clone(), after.clone())),
            Some(_) => {}
        }
    }
    changes.added = new.keys().filter(|p| !old.contains_key(*p)).cloned().collect();
    changes
}
```

Every path in the old snapshot is either gone, different or the same; every path in the new one that the old one lacks was added. Because both maps are sorted, every list comes out sorted with no extra work. Comparing `FileRecord`s with `!=` works because the struct derives `PartialEq`.

## Step 6: ignore rules

`globset` compiles many glob patterns into one matcher:

```rust
use globset::{Glob, GlobSetBuilder};

let mut builder = GlobSetBuilder::new();
for pattern in ["*.log", "cache/**"] {
    builder.add(Glob::new(pattern)?);
}
let ignore = builder.build()?;
for path in ["logs/app.log", "cache/page.bin", "conf/app.toml"] {
    println!("{path:<15} ignored: {}", ignore.is_match(path));
}
```

```text
logs/app.log    ignored: true
cache/page.bin  ignored: true
conf/app.toml   ignored: false
```

In globset, `*` matches across `/` by default, so `*.log` catches log files in any folder; `**` matches any number of folders. The patterns come from a small TOML file, read with serde: `ignore = ["*.log", "cache/**"]`.

> [!WARNING]
> Every ignore rule is a place an attacker can hide. Ignore what genuinely changes on its own (logs, caches, temp files), and nothing in folders that hold code or configuration.

## Step 7: every core with rayon

Hashing is CPU work, and each file is independent, which is the perfect case for **data parallelism**. rayon turns an iterator into a parallel one with one change:

```rust
// src/lib.rs (excerpt)
let hashed: Vec<(String, io::Result<FileRecord>)> = paths
    .into_par_iter()                       // was: .into_iter()
    .map(|(rel, path)| {
        let r = hash_file(&path);
        (rel, r)
    })
    .collect();
```

rayon keeps a pool of one thread per core and splits the list between them, stealing work from busy threads when one finishes early. `collect` puts the results back in the original order. There's no `Mutex` or channel to write, and no data race is possible: the closure only reads its own item.

Was it worth it? Measure. Hashing a 761 MB folder of 159 files (already in the disk cache) on a 4-core machine:

| Threads | Time |
|---|---|
| `RAYON_NUM_THREADS=1` | 562.70 ms |
| default (4) | 260.31 ms |

About twice as fast, not four times: a few very large files dominate, and a single file is still hashed by one thread. On a cold cache the disk is the bottleneck and extra threads help less. Always measure before and after.

> [!NOTE]
> The walk itself (`walkdir`) stays sequential: it's quick compared with hashing, and collecting paths first makes the parallel step simple.

## Step 8: commands and exit codes

`main` uses a clap **subcommand** enum, as in R2: `tripwire init FOLDER` and `tripwire check FOLDER`, with `--baseline` and `--ignore` options shared by both (`global = true`). Exit code 0 means nothing changed, 1 means changes (or files that couldn't be read), 2 means an error such as a missing or corrupt baseline.

> [!WARNING]
> A baseline on the machine it protects can be edited by an attacker who becomes root: they change a file, run `tripwire init`, and the alarm stays quiet. Keep the baseline somewhere they can't write: copy it to another machine, a read-only mount, or object storage with versioning, and run `check` from there or compare a fresh `init` against it.

## Practice

**1.** Add `--json` to `check` that prints the changes as JSON for a monitoring system.

:::hint
Derive `Serialize` on `Changes` (and make `modified` a `Vec` of a small struct with `path`, `before` and `after` fields so the JSON is readable), then `serde_json::to_string_pretty(&changes)`.
:::

**2.** Two files have the same size and the same modification time. Why does tripwire still hash them, rather than trusting size and time like `rsync` does by default?

:::answer
An attacker controls both: `touch -r original modified` copies the timestamp, and padding can keep the size. Only a cryptographic hash of the contents can't be faked. (Checking size and time first and skipping the hash when they match is a valid speed trick for backups, not for security.)
:::

**3.** Make the walk skip files larger than `--max-size` megabytes and list them as skipped.

:::solution
```rust
// src/lib.rs (excerpt)
Ok(e) if e.file_type().is_file() => {
    let rel = relative(root, e.path());
    let too_big = e.metadata().map(|m| m.len() > max_bytes).unwrap_or(false);
    if too_big {
        skipped.push(rel);
    } else if !ignore.is_match(&rel) {
        paths.push((rel, e.into_path()));
    }
}
```

`DirEntry::metadata()` reads the size without opening the file. Return `skipped` alongside the errors and print it, so a skipped file is never silently unmonitored.
:::

## Project solution

> [!PROJECT]
> Build `tripwire`:
> 1. `tripwire init FOLDER` hashes every regular file with SHA-256 (in 64 KiB chunks, on all cores) and saves a versioned JSON baseline with relative paths;
> 2. `tripwire check FOLDER` lists added, removed and modified files (with the old and new hash prefix and size), sorted by path, and a summary;
> 3. `--ignore FILE` reads glob patterns from TOML; `--baseline FILE` chooses where the baseline lives;
> 4. exit codes: 0 no changes, 1 changes or unreadable files, 2 errors;
> 5. tests check the SHA-256 test vector, ignore rules and a full add/remove/modify cycle in a temporary folder.

:::hint
Test `diff` and `hash_file` first; they don't need the command line. `tempfile::tempdir()` gives each test its own folder that is deleted afterwards.
:::

:::solution Project solution
`Cargo.toml` dependencies:

```toml
[dependencies]
anyhow = "1.0.105"
clap = { version = "4.6.10", features = ["derive"] }
globset = "0.4.22"
rayon = "1.12.0"
serde = { version = "1.0.230", features = ["derive"] }
serde_json = "1.0.157"
sha2 = "0.11.3"
toml = "1.2.3"
walkdir = "3.1.1"

[dev-dependencies]
tempfile = "3.27.0"
```

`src/lib.rs`, with its tests:

```rust
//! tripwire: record SHA-256 hashes of every file in a folder, then report what changed.

use std::collections::BTreeMap;
use std::fs::File;
use std::io::{self, Read};
use std::path::{Path, PathBuf};

use globset::{Glob, GlobSet, GlobSetBuilder};
use rayon::prelude::*;
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use walkdir::WalkDir;

/// What we record for one file.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct FileRecord {
    pub sha256: String,
    pub size: u64,
}

/// A saved snapshot of a folder. Paths are relative to `root`, with `/` separators.
#[derive(Debug, Serialize, Deserialize)]
pub struct Baseline {
    pub version: u32,
    pub root: PathBuf,
    pub files: BTreeMap<String, FileRecord>,
}

/// Files that are in one snapshot and not the other, or differ.
#[derive(Debug, Default, PartialEq)]
pub struct Changes {
    pub added: Vec<String>,
    pub removed: Vec<String>,
    pub modified: Vec<(String, FileRecord, FileRecord)>,
}

impl Changes {
    pub fn is_empty(&self) -> bool {
        self.added.is_empty() && self.removed.is_empty() && self.modified.is_empty()
    }
}

/// Hashes a file 64 KiB at a time, so memory use stays flat for any file size.
pub fn hash_file(path: &Path) -> io::Result<FileRecord> {
    let mut file = File::open(path)?;
    let mut hasher = Sha256::new();
    let mut buf = vec![0u8; 64 * 1024];
    let mut size = 0u64;
    loop {
        let n = file.read(&mut buf)?;
        if n == 0 {
            break;
        }
        hasher.update(&buf[..n]);
        size += n as u64;
    }
    Ok(FileRecord {
        sha256: to_hex(&hasher.finalize()),
        size,
    })
}

/// Lowercase hex, two digits per byte.
pub fn to_hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}

/// Builds the ignore matcher from patterns such as `*.log` or `cache/**`.
pub fn ignore_set(patterns: &[String]) -> Result<GlobSet, globset::Error> {
    let mut builder = GlobSetBuilder::new();
    for p in patterns {
        builder.add(Glob::new(p)?);
    }
    builder.build()
}

/// `root/a/b.txt` becomes `a/b.txt` (with `/` even on Windows).
fn relative(root: &Path, path: &Path) -> String {
    let rel = path.strip_prefix(root).unwrap_or(path);
    rel.components()
        .map(|c| c.as_os_str().to_string_lossy())
        .collect::<Vec<_>>()
        .join("/")
}

/// Hashes every regular file under `root` that isn't ignored, on all CPU cores.
/// Unreadable files and folders are returned as errors alongside the snapshot.
pub fn snapshot(root: &Path, ignore: &GlobSet) -> (BTreeMap<String, FileRecord>, Vec<String>) {
    let mut errors = Vec::new();
    let mut paths = Vec::new();
    for entry in WalkDir::new(root) {
        match entry {
            Ok(e) if e.file_type().is_file() => {
                let rel = relative(root, e.path());
                if !ignore.is_match(&rel) {
                    paths.push((rel, e.into_path()));
                }
            }
            Ok(_) => {} // folders, and symlinks (not followed)
            Err(err) => errors.push(err.to_string()),
        }
    }

    // par_iter splits the list across a thread pool; collect gathers the results.
    let hashed: Vec<(String, io::Result<FileRecord>)> = paths
        .into_par_iter()
        .map(|(rel, path)| {
            let r = hash_file(&path);
            (rel, r)
        })
        .collect();

    let mut files = BTreeMap::new();
    for (rel, result) in hashed {
        match result {
            Ok(record) => {
                files.insert(rel, record);
            }
            Err(e) => errors.push(format!("{rel}: {e}")),
        }
    }
    (files, errors)
}

/// Compares two snapshots. BTreeMap keeps paths sorted, so the lists come out sorted too.
pub fn diff(old: &BTreeMap<String, FileRecord>, new: &BTreeMap<String, FileRecord>) -> Changes {
    let mut changes = Changes::default();
    for (path, before) in old {
        match new.get(path) {
            None => changes.removed.push(path.clone()),
            Some(after) if after != before => {
                changes
                    .modified
                    .push((path.clone(), before.clone(), after.clone()))
            }
            Some(_) => {}
        }
    }
    changes.added = new
        .keys()
        .filter(|p| !old.contains_key(*p))
        .cloned()
        .collect();
    changes
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

    #[test]
    fn known_sha256() {
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("abc.txt");
        fs::write(&path, "abc").unwrap();
        let record = hash_file(&path).unwrap();
        assert_eq!(
            record.sha256,
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        );
        assert_eq!(record.size, 3);
    }

    #[test]
    fn finds_added_removed_and_modified() {
        let dir = tempfile::tempdir().unwrap();
        let root = dir.path();
        fs::create_dir_all(root.join("conf/cache")).unwrap();
        fs::write(root.join("conf/app.toml"), "port = 80").unwrap();
        fs::write(root.join("conf/users.txt"), "alice").unwrap();
        fs::write(root.join("run.log"), "started").unwrap();
        fs::write(root.join("conf/cache/tmp.bin"), "x").unwrap();

        let ignore = ignore_set(&["*.log".into(), "conf/cache/**".into()]).unwrap();
        let (before, errors) = snapshot(root, &ignore);
        assert!(errors.is_empty());
        assert_eq!(
            before.keys().collect::<Vec<_>>(),
            ["conf/app.toml", "conf/users.txt"]
        );

        fs::write(root.join("conf/app.toml"), "port = 8080").unwrap();
        fs::remove_file(root.join("conf/users.txt")).unwrap();
        fs::write(root.join("conf/backdoor.sh"), "nc -l 4444").unwrap();
        fs::write(root.join("run.log"), "changed, but ignored").unwrap();

        let (after, _) = snapshot(root, &ignore);
        let changes = diff(&before, &after);
        assert_eq!(changes.added, ["conf/backdoor.sh"]);
        assert_eq!(changes.removed, ["conf/users.txt"]);
        assert_eq!(changes.modified.len(), 1);
        assert_eq!(changes.modified[0].0, "conf/app.toml");
        assert_ne!(changes.modified[0].1.sha256, changes.modified[0].2.sha256);
        assert!(diff(&after, &after).is_empty());
    }

    #[test]
    fn bad_patterns_are_errors() {
        assert!(ignore_set(&["[".into()]).is_err());
    }
}
```

`src/main.rs`:

```rust
use std::fs;
use std::path::{Path, PathBuf};
use std::process::ExitCode;
use std::time::Instant;

use anyhow::{Context, bail};
use clap::{Parser, Subcommand};
use serde::Deserialize;
use tripwire::{Baseline, diff, ignore_set, snapshot};

/// Detect added, removed and changed files with SHA-256 baselines.
#[derive(Parser)]
#[command(version)]
struct Cli {
    #[command(subcommand)]
    command: Command,
    /// Where the baseline is saved (keep it where an attacker can't edit it)
    #[arg(short, long, global = true, default_value = "tripwire.json")]
    baseline: PathBuf,
    /// A TOML file with `ignore = ["*.log", "cache/**"]`
    #[arg(short, long, global = true)]
    ignore: Option<PathBuf>,
}

#[derive(Subcommand)]
enum Command {
    /// Record a baseline of FOLDER
    Init { folder: PathBuf },
    /// Compare FOLDER with the baseline
    Check { folder: PathBuf },
}

#[derive(Deserialize, Default)]
struct IgnoreFile {
    #[serde(default)]
    ignore: Vec<String>,
}

fn load_ignore(path: Option<&Path>) -> anyhow::Result<globset::GlobSet> {
    let patterns = match path {
        Some(p) => {
            let text = fs::read_to_string(p).with_context(|| format!("reading {}", p.display()))?;
            toml::from_str::<IgnoreFile>(&text)
                .with_context(|| format!("in {}", p.display()))?
                .ignore
        }
        None => Vec::new(),
    };
    Ok(ignore_set(&patterns)?)
}

fn run(cli: Cli) -> anyhow::Result<bool> {
    let ignore = load_ignore(cli.ignore.as_deref())?;
    match cli.command {
        Command::Init { folder } => {
            let started = Instant::now();
            let (files, errors) = snapshot(&folder, &ignore);
            for e in &errors {
                eprintln!("tripwire: {e}");
            }
            let baseline = Baseline {
                version: 1,
                root: fs::canonicalize(&folder)?,
                files,
            };
            fs::write(&cli.baseline, serde_json::to_string_pretty(&baseline)?)
                .with_context(|| format!("writing {}", cli.baseline.display()))?;
            println!(
                "recorded {} files in {:.2?} to {}",
                baseline.files.len(),
                started.elapsed(),
                cli.baseline.display()
            );
            Ok(errors.is_empty())
        }
        Command::Check { folder } => {
            let text = fs::read_to_string(&cli.baseline).with_context(|| {
                format!(
                    "reading {} (run `tripwire init` first)",
                    cli.baseline.display()
                )
            })?;
            let baseline: Baseline =
                serde_json::from_str(&text).context("the baseline is not valid")?;
            if baseline.version != 1 {
                bail!("unsupported baseline version {}", baseline.version);
            }
            let (now, errors) = snapshot(&folder, &ignore);
            for e in &errors {
                eprintln!("tripwire: {e}");
            }
            let changes = diff(&baseline.files, &now);
            for path in &changes.added {
                println!("ADDED     {path}");
            }
            for path in &changes.removed {
                println!("REMOVED   {path}");
            }
            for (path, before, after) in &changes.modified {
                println!("MODIFIED  {path}");
                println!(
                    "          was {} ({} bytes)",
                    &before.sha256[..16],
                    before.size
                );
                println!(
                    "          now {} ({} bytes)",
                    &after.sha256[..16],
                    after.size
                );
            }
            if changes.is_empty() {
                println!("no changes in {} files", now.len());
            } else {
                println!(
                    "{} added, {} removed, {} modified",
                    changes.added.len(),
                    changes.removed.len(),
                    changes.modified.len()
                );
            }
            Ok(changes.is_empty() && errors.is_empty())
        }
    }
}

fn main() -> ExitCode {
    match run(Cli::parse()) {
        Ok(true) => ExitCode::SUCCESS,
        Ok(false) => ExitCode::FAILURE, // changes found, or files that couldn't be read
        Err(e) => {
            eprintln!("tripwire: {e:#}");
            ExitCode::from(2)
        }
    }
}
```

```bash
cargo test
cargo run --release -- init /etc -b ~/etc-baseline.json -i tripwire.toml
cargo run --release -- check /etc -b ~/etc-baseline.json -i tripwire.toml
```
:::

> [!CHALLENGE]
> Record each file's permissions and owner too (`std::os::unix::fs::MetadataExt` gives `mode()` and `uid()`), and report `PERMS` changes separately: a config file that became world-writable, or a binary that gained the setuid bit, is as suspicious as changed contents.

## Quick reference

| Need | Use |
|---|---|
| Hash bytes in one go | `Sha256::digest(data)` |
| Hash in chunks | `let mut h = Sha256::new(); h.update(chunk); h.finalize()` |
| Bytes to hex | `bytes.iter().map(\|b\| format!("{b:02x}")).collect::<String>()` |
| Sorted map | `BTreeMap<K, V>` |
| Keys in one map but not another | `new.keys().filter(\|k\| !old.contains_key(*k))` |
| Glob matcher | `GlobSetBuilder::new()`, `add(Glob::new(p)?)`, `build()?`, `is_match(path)` |
| Parallel iterator | `use rayon::prelude::*;` then `into_par_iter()` / `par_iter()` |
| Limit rayon's threads | `RAYON_NUM_THREADS=1` |
| Path relative to a root | `path.strip_prefix(root)` |
| Temporary test folder | `tempfile::tempdir()?` |

## Self-check

**Q1.** Why does a file integrity monitor use SHA-256 rather than CRC32?

:::answer
CRC32 only detects accidental corruption; an attacker can append bytes to a modified file so its CRC matches the original. Nobody can find a second input with a given SHA-256 hash, so a matching hash means unchanged contents.
:::

**Q2.** What does switching `into_iter()` to `into_par_iter()` change, and what doesn't it change?

:::answer
It spreads the `map` work across rayon's thread pool, so files are hashed on several cores at once. It doesn't change the result: `collect` returns the items in the original order, and the closure has no shared mutable state, so there's nothing to race on.
:::

**Q3.** An attacker with root access changed `/etc/passwd` and then ran `tripwire init /etc`. How do you defend against that?

:::answer
Keep the trusted baseline where the attacker can't write it: on another machine, read-only media, or versioned remote storage. Then compare the server's files (or a fresh baseline from it) against that copy, ideally from the other machine.
:::
