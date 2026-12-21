---
title: Files, I/O and paths
group: Standard library and tools
summary: Reading and writing whole files, line by line and in buffers; walking folders; metadata; Path and PathBuf; stdin and stdout; and error kinds.
---
## Whole files

```rust
use std::fs;

fs::create_dir_all("/tmp/sq-demo/notes")?;                 // like mkdir -p
fs::write("/tmp/sq-demo/notes/todo.txt", "buy milk\nship it\n")?; // create or replace
let text = fs::read_to_string("/tmp/sq-demo/notes/todo.txt")?;   // must be UTF-8
let bytes = fs::read("/tmp/sq-demo/notes/todo.txt")?;            // any data
fs::copy("/tmp/sq-demo/notes/todo.txt", "/tmp/sq-demo/backup.txt")?;
fs::rename("/tmp/sq-demo/backup.txt", "/tmp/sq-demo/old.txt")?;
fs::remove_file("/tmp/sq-demo/old.txt")?;
println!("{} lines, {} bytes", text.lines().count(), bytes.len());
```

Each of these returns `io::Result<T>`, so `?` passes errors up.

## Line by line, and big files

`read_to_string` loads everything into memory. For large logs, stream with a `BufReader`:

```rust
use std::fs::File;
use std::io::{BufRead, BufReader};

let file = File::open("/etc/passwd")?;
let mut shells = std::collections::BTreeMap::new();
for line in BufReader::new(file).lines() {
    let line = line?;                              // each line can fail (bad UTF-8, I/O error)
    if let Some(shell) = line.rsplit(':').next() {
        *shells.entry(shell.to_string()).or_insert(0) += 1;
    }
}
println!("{shells:?}");
```

## Writing efficiently and appending

```rust
use std::fs::OpenOptions;
use std::io::{BufWriter, Write};

let file = OpenOptions::new().create(true).append(true).open("/tmp/sq-demo/app.log")?;
let mut out = BufWriter::new(file);         // batches many small writes into few system calls
for i in 1..=3 {
    writeln!(out, "event {i}")?;
}
out.flush()?;                               // dropping also flushes, but silently ignores errors
```

| OpenOptions | Means |
|---|---|
| `.read(true)` | open for reading |
| `.write(true)` | open for writing |
| `.append(true)` | write at the end |
| `.truncate(true)` | empty it first |
| `.create(true)` | create if missing |
| `.create_new(true)` | create, and fail if it already exists (no overwrite) |

## Paths

```rust
use std::path::{Path, PathBuf};

let base = Path::new("/home/ada/projects");
let mut file: PathBuf = base.join("report").join("summary.csv");
println!("{}", file.display());                       // /home/ada/projects/report/summary.csv
println!("{:?}", file.file_name());                   // Some("summary.csv")
println!("{:?}", file.file_stem());                   // Some("summary")
println!("{:?}", file.extension());                   // Some("csv")
println!("{:?}", file.parent());                      // Some("/home/ada/projects/report")
file.set_extension("json");
println!("{} {}", file.display(), file.starts_with(base));
let rel = file.strip_prefix(base)?;                   // report/summary.json
println!("{}", rel.display());
```

`Path` is to `PathBuf` what `&str` is to `String`. Take `impl AsRef<Path>` or `&Path` as parameters so callers can pass a `&str`, `String` or `PathBuf`.

## Folders and metadata

```rust
use std::fs;

let mut entries: Vec<_> = fs::read_dir("/tmp/sq-demo")?
    .filter_map(Result::ok)
    .map(|e| e.path())
    .collect();
entries.sort();
for path in &entries {
    let meta = fs::metadata(path)?;
    let kind = if meta.is_dir() { "dir " } else { "file" };
    println!("{kind} {:>6} {}", meta.len(), path.display());
}
println!("{}", fs::exists("/tmp/sq-demo/notes")?);   // Ok(true) / Ok(false), or an error if it can't tell
```

`read_dir` lists one folder. To walk a whole tree, use the **walkdir** crate:

```rust
use walkdir::WalkDir;

let rust_files = WalkDir::new(".")
    .into_iter()
    .filter_map(Result::ok)
    .filter(|e| e.path().extension().is_some_and(|x| x == "rs"))
    .count();
println!("{rust_files} .rs files");
```

## stdin, stdout, stderr

```rust
use std::io::{self, BufRead, Write};

let stdin = io::stdin();
let mut total = 0i64;
for line in stdin.lock().lines() {                 // reads until end of input (Ctrl+D)
    total += line?.trim().parse::<i64>().unwrap_or(0);
}
let mut out = io::stdout().lock();                 // lock once for fast output
writeln!(out, "total: {total}")?;
eprintln!("done");                                 // stderr: messages, not data
```

## Error kinds

```rust
use std::fs;
use std::io::ErrorKind;

match fs::read_to_string("/root/secret") {
    Ok(text) => println!("{} bytes", text.len()),
    Err(e) => match e.kind() {
        ErrorKind::NotFound => eprintln!("no such file"),
        ErrorKind::PermissionDenied => eprintln!("permission denied"),
        _ => eprintln!("other error: {e}"),
    },
}
```
