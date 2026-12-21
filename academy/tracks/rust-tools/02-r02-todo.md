---
title: "R2: todo, a task list"
group: "Part 1: First tools"
summary: Build a to-do list for the terminal with clap subcommands, enums and match, JSON storage with serde, safe saving, and errors with thiserror and anyhow.
labs: [rust-cargo-workflow]
---
## What you'll build

`todo`, a task list that lives in a JSON file:

```text
$ todo add Write the quarterly report --due 2026-12-23
added task 1
$ todo add Patch the web server -p high
added task 2
$ todo add Tidy desk -p low
added task 3
$ todo add Pay invoice --due 2026-12-22
added task 4
$ todo
[ ]   2 ! Patch the web server
[ ]   4   Pay invoice (due 2026-12-22)
[ ]   1   Write the quarterly report (due 2026-12-23)
[ ]   3 ↓ Tidy desk
$ todo done 2
done: Patch the web server
$ todo done 2
Error: task 2 is already done
$ todo add x --due tomorrow
Error: "tomorrow" is not a date like 2026-12-31
```

High-priority tasks come first, then the ones due soonest.

## What you'll learn

- Enums with `#[derive]`, and `match` that must cover every case
- **clap** with derive: subcommands, options, defaults, enum values, an environment variable
- **serde**: turn structs into JSON and back
- Your own error type with **thiserror**, and context-rich errors with **anyhow**
- Methods that borrow (`&self`), change (`&mut self`), and return references into a struct
- Saving a file safely, so a crash never leaves it half written

## Step 1: dependencies

```bash
cargo new todo
cd todo
cargo add clap -F derive,env
cargo add serde -F derive
cargo add serde_json thiserror anyhow
cargo add --dev tempfile
```

`-F` switches on a crate's optional **features**: clap's `derive` gives `#[derive(Parser)]`, and `env` lets an option fall back to an environment variable.

## Step 2: the data

```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize, ValueEnum)]
#[serde(rename_all = "lowercase")]
pub enum Priority {
    High,
    Normal,
    Low,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Task {
    pub id: u32,
    pub title: String,
    pub priority: Priority,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub due: Option<String>,
    #[serde(default)]
    pub done: bool,
}
```

- `Ord` on an enum orders variants **by declaration**: `High < Normal < Low`. Sorting by priority puts urgent tasks first for free.
- `Serialize` and `Deserialize` come from serde; `rename_all = "lowercase"` writes `"high"` in the JSON rather than `"High"`. See [serde](/rust-reference/serde).
- `ValueEnum` lets clap accept `-p high` and list the choices in `--help`.
- `Option<String>` is "a due date, or none": Rust has no null. In the JSON, a missing `due` is skipped.

The list itself keeps the next id, so ids are never reused after a delete:

```rust
#[derive(Debug, Default, Serialize, Deserialize)]
pub struct TodoList {
    next_id: u32,
    tasks: Vec<Task>,
}
```

The fields are private: other code must go through the methods, which keep the ids and dates valid.

## Step 3: errors that say what went wrong

```rust
#[derive(Debug, Error)]
pub enum TodoError {
    #[error("no task with id {0}")]
    NotFound(u32),
    #[error("task {0} is already done")]
    AlreadyDone(u32),
    #[error("a task needs a title")]
    EmptyTitle,
    #[error("{0:?} is not a date like 2026-12-31")]
    BadDate(String),
    #[error("couldn't read or write the task file")]
    Io(#[from] io::Error),
    #[error("the task file is not valid JSON")]
    Json(#[from] serde_json::Error),
}
```

thiserror writes the `Display` and `Error` impls from the `#[error]` messages. `#[from]` also writes `From<io::Error>`, so `?` on an I/O error turns it into `TodoError::Io` automatically. See [anyhow and thiserror](/rust-reference/anyhow-and-thiserror).

## Step 4: methods

```rust
pub fn complete(&mut self, id: u32) -> Result<&Task, TodoError> {
    let task = self
        .tasks
        .iter_mut()
        .find(|t| t.id == id)
        .ok_or(TodoError::NotFound(id))?;
    if task.done {
        return Err(TodoError::AlreadyDone(id));
    }
    task.done = true;
    Ok(task)
}
```

- `iter_mut().find(…)` gives an `Option<&mut Task>`; `ok_or` turns `None` into our error, and `?` returns it.
- The method returns `&Task`: a reference **into the list**, so the caller can print the title without copying it. While that reference is alive, the borrow checker won't let anything else change the list.

`add` validates first, then pushes. It uses a **let chain** (Rust 2024) to test "there is a due date *and* it isn't valid" in one `if`:

```rust
if let Some(d) = &due
    && !is_date(d)
{
    return Err(TodoError::BadDate(d.clone()));
}
```

`view` sorts with a **tuple key**: tuples compare field by field, so this reads "open before done, then priority, then tasks with a due date, then the earliest date, then id":

```rust
list.sort_by_key(|t| (t.done, t.priority, t.due.is_none(), t.due.clone(), t.id));
```

:::hint
Dates written as `YYYY-MM-DD` sort correctly as plain strings, which is why `due` can stay a `String`. For real date maths (days until, weekdays), use the **jiff** or **chrono** crate.
:::

## Step 5: load and save safely

```rust
pub fn load(path: &Path) -> Result<TodoList, TodoError> {
    match fs::read_to_string(path) {
        Ok(text) => Ok(serde_json::from_str(&text)?),
        Err(e) if e.kind() == io::ErrorKind::NotFound => Ok(TodoList::default()),
        Err(e) => Err(e.into()),
    }
}
```

A missing file means "no tasks yet". Any **other** problem is an error: you don't want a typo in the JSON to silently start an empty list and then overwrite your tasks.

To save, write to a temporary file and **rename** it over the real one. A rename on the same disk is atomic, so a crash or a full disk leaves either the old file or the new one, never half of each.

> [!WARNING]
> `fs::write(path, …)` directly is fine for scratch files, but for data people care about, write-then-rename is the habit to build.

## Step 6: the command line with clap

```rust
#[derive(Parser)]
#[command(version, about)]
struct Cli {
    /// Task file (default: ~/.todo.json)
    #[arg(long, env = "TODO_FILE", global = true)]
    file: Option<PathBuf>,

    #[command(subcommand)]
    command: Option<Command>,
}
```

Each variant of the `Command` enum becomes a subcommand, its fields become arguments, and `///` comments become the help text. `command` is an `Option`, so plain `todo` with no subcommand lists the tasks. See [clap](/rust-reference/clap).

`main` returns `anyhow::Result<()>`. `TodoError` converts into `anyhow::Error` through `?`, and `.with_context(…)` adds what we were doing:

```text
$ TODO_FILE=broken.json todo
Error: loading broken.json

Caused by:
    0: the task file is not valid JSON
    1: key must be a string at line 1 column 3
```

## Practice

**1.** Add `todo edit ID TITLE…` to rename a task.

:::solution
In `lib.rs`:

```rust
pub fn rename(&mut self, id: u32, title: &str) -> Result<(), TodoError> {
    let title = title.trim();
    if title.is_empty() {
        return Err(TodoError::EmptyTitle);
    }
    let task = self.tasks.iter_mut().find(|t| t.id == id).ok_or(TodoError::NotFound(id))?;
    task.title = title.to_string();
    Ok(())
}
```

In `main.rs`, a variant `Edit { id: u32, title: Vec<String> }` and the arm `Command::Edit { id, title } => list.rename(id, &title.join(" "))?`.
:::

**2.** The `find(|t| t.id == id)` lookup appears in three methods. Pull it into one private helper.

:::hint
`fn get_mut(&mut self, id: u32) -> Result<&mut Task, TodoError>` with the `iter_mut().find(…).ok_or(…)` inside. Then `complete` starts with `let task = self.get_mut(id)?;`.
:::

**3.** Why does `todo list` `return Ok(())` before the save at the end of `main`?

:::answer
Listing doesn't change anything, so there's nothing to save. Skipping the write keeps the file's modification time honest and avoids a needless disk write (and an error if the file is read-only).
:::

## Project solution

> [!PROJECT]
> Build `todo`:
> 1. `add` (with `--priority` and `--due`), `list` (with `--all`), `done`, `remove` and `clear` subcommands; plain `todo` lists;
> 2. tasks are stored as pretty JSON in `--file`, else `$TODO_FILE`, else `~/.todo.json`, and saved atomically;
> 3. ids are never reused;
> 4. open tasks are sorted by priority, then due date;
> 5. every failure prints one clear message (with its cause) and exits with code 1.

:::solution Project solution
`src/lib.rs`, with 8 tests:

```rust
//! todo: a task list kept in a JSON file.

use std::fmt;
use std::fs;
use std::io;
use std::path::Path;

use clap::ValueEnum;
use serde::{Deserialize, Serialize};
use thiserror::Error;

/// Everything that can go wrong with the task list.
#[derive(Debug, Error)]
pub enum TodoError {
    #[error("no task with id {0}")]
    NotFound(u32),
    #[error("task {0} is already done")]
    AlreadyDone(u32),
    #[error("a task needs a title")]
    EmptyTitle,
    #[error("{0:?} is not a date like 2026-12-31")]
    BadDate(String),
    #[error("couldn't read or write the task file")]
    Io(#[from] io::Error),
    #[error("the task file is not valid JSON")]
    Json(#[from] serde_json::Error),
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize, ValueEnum)]
#[serde(rename_all = "lowercase")]
pub enum Priority {
    High,
    Normal,
    Low,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Task {
    pub id: u32,
    pub title: String,
    pub priority: Priority,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub due: Option<String>,
    #[serde(default)]
    pub done: bool,
}

impl fmt::Display for Task {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let mark = if self.done { "x" } else { " " };
        let flag = match self.priority {
            Priority::High => "!",
            Priority::Normal => " ",
            Priority::Low => "↓",
        };
        write!(f, "[{mark}] {:>3} {flag} {}", self.id, self.title)?;
        if let Some(due) = &self.due {
            write!(f, " (due {due})")?;
        }
        Ok(())
    }
}

#[derive(Debug, Default, Serialize, Deserialize)]
pub struct TodoList {
    next_id: u32,
    tasks: Vec<Task>,
}

impl TodoList {
    /// Adds a task and returns its id.
    pub fn add(
        &mut self,
        title: &str,
        priority: Priority,
        due: Option<String>,
    ) -> Result<u32, TodoError> {
        let title = title.trim();
        if title.is_empty() {
            return Err(TodoError::EmptyTitle);
        }
        if let Some(d) = &due
            && !is_date(d)
        {
            return Err(TodoError::BadDate(d.clone()));
        }
        self.next_id += 1;
        self.tasks.push(Task {
            id: self.next_id,
            title: title.to_string(),
            priority,
            due,
            done: false,
        });
        Ok(self.next_id)
    }

    pub fn complete(&mut self, id: u32) -> Result<&Task, TodoError> {
        let task = self
            .tasks
            .iter_mut()
            .find(|t| t.id == id)
            .ok_or(TodoError::NotFound(id))?;
        if task.done {
            return Err(TodoError::AlreadyDone(id));
        }
        task.done = true;
        Ok(task)
    }

    pub fn remove(&mut self, id: u32) -> Result<Task, TodoError> {
        let index = self
            .tasks
            .iter()
            .position(|t| t.id == id)
            .ok_or(TodoError::NotFound(id))?;
        Ok(self.tasks.remove(index))
    }

    /// Removes every finished task and returns how many there were.
    pub fn clear_done(&mut self) -> usize {
        let before = self.tasks.len();
        self.tasks.retain(|t| !t.done);
        before - self.tasks.len()
    }

    /// Tasks to show: open ones first, by priority, then due date (none last), then id.
    pub fn view(&self, include_done: bool) -> Vec<&Task> {
        let mut list: Vec<&Task> = self
            .tasks
            .iter()
            .filter(|t| include_done || !t.done)
            .collect();
        list.sort_by_key(|t| (t.done, t.priority, t.due.is_none(), t.due.clone(), t.id));
        list
    }
}

/// True for dates shaped like 2026-12-31 (month 1-12, day 1-31).
pub fn is_date(s: &str) -> bool {
    let parts: Vec<&str> = s.split('-').collect();
    let [y, m, d] = parts.as_slice() else {
        return false;
    };
    let all_digits = |p: &str, len: usize| p.len() == len && p.chars().all(|c| c.is_ascii_digit());
    if !(all_digits(y, 4) && all_digits(m, 2) && all_digits(d, 2)) {
        return false;
    }
    let (m, d): (u32, u32) = (m.parse().unwrap_or(0), d.parse().unwrap_or(0));
    (1..=12).contains(&m) && (1..=31).contains(&d)
}

/// Loads the list, or an empty one if the file doesn't exist yet.
pub fn load(path: &Path) -> Result<TodoList, TodoError> {
    match fs::read_to_string(path) {
        Ok(text) => Ok(serde_json::from_str(&text)?),
        Err(e) if e.kind() == io::ErrorKind::NotFound => Ok(TodoList::default()),
        Err(e) => Err(e.into()),
    }
}

/// Saves the list atomically: write a temporary file, then rename it over the old one,
/// so a crash halfway through never leaves a half-written file.
pub fn save(list: &TodoList, path: &Path) -> Result<(), TodoError> {
    let tmp = path.with_extension("json.tmp");
    fs::write(&tmp, serde_json::to_string_pretty(list)?)?;
    fs::rename(&tmp, path)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample() -> TodoList {
        let mut list = TodoList::default();
        list.add("Write report", Priority::Normal, Some("2026-12-23".into()))
            .unwrap();
        list.add("Patch the server", Priority::High, None).unwrap();
        list.add("Tidy desk", Priority::Low, None).unwrap();
        list
    }

    #[test]
    fn ids_count_up_and_are_never_reused() {
        let mut list = sample();
        list.remove(3).unwrap();
        assert_eq!(list.add("New", Priority::Normal, None).unwrap(), 4);
    }

    #[test]
    fn view_sorts_by_priority_then_due_date() {
        let mut list = sample();
        list.add("Pay invoice", Priority::Normal, Some("2026-12-22".into()))
            .unwrap();
        let titles: Vec<&str> = list.view(false).iter().map(|t| t.title.as_str()).collect();
        assert_eq!(
            titles,
            [
                "Patch the server",
                "Pay invoice",
                "Write report",
                "Tidy desk"
            ]
        );
    }

    #[test]
    fn done_tasks_are_hidden_unless_asked_for() {
        let mut list = sample();
        list.complete(2).unwrap();
        assert_eq!(list.view(false).len(), 2);
        assert_eq!(list.view(true).last().unwrap().id, 2);
    }

    #[test]
    fn errors_are_specific() {
        let mut list = sample();
        assert!(matches!(list.complete(99), Err(TodoError::NotFound(99))));
        list.complete(1).unwrap();
        assert!(matches!(list.complete(1), Err(TodoError::AlreadyDone(1))));
        assert!(matches!(
            list.add("  ", Priority::Low, None),
            Err(TodoError::EmptyTitle)
        ));
        assert!(matches!(
            list.add("x", Priority::Low, Some("31/12/2026".into())),
            Err(TodoError::BadDate(_))
        ));
    }

    #[test]
    fn clear_done_removes_only_finished_tasks() {
        let mut list = sample();
        list.complete(1).unwrap();
        list.complete(3).unwrap();
        assert_eq!(list.clear_done(), 2);
        assert_eq!(list.view(true).len(), 1);
    }

    #[test]
    fn dates_are_checked() {
        assert!(is_date("2026-12-31"));
        for bad in ["2026-13-01", "2026-1-01", "26-12-31", "2026-12-00", "today"] {
            assert!(!is_date(bad), "{bad}");
        }
    }

    #[test]
    fn saves_and_loads_round_trip() {
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("tasks.json");
        assert_eq!(load(&path).unwrap().view(true).len(), 0); // missing file = empty list
        let list = sample();
        save(&list, &path).unwrap();
        let back = load(&path).unwrap();
        assert_eq!(back.view(true), list.view(true));
        assert!(!path.with_extension("json.tmp").exists());
    }

    #[test]
    fn corrupt_file_is_an_error_not_an_empty_list() {
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("tasks.json");
        fs::write(&path, "{ not json").unwrap();
        assert!(matches!(load(&path), Err(TodoError::Json(_))));
    }
}
```

`src/main.rs`:

```rust
use std::path::PathBuf;

use anyhow::{Context, Result};
use clap::{Parser, Subcommand};
use todo::{Priority, load, save};

/// A to-do list for the terminal, kept in a JSON file
#[derive(Parser)]
#[command(version, about)]
struct Cli {
    /// Task file (default: ~/.todo.json)
    #[arg(long, env = "TODO_FILE", global = true)]
    file: Option<PathBuf>,

    #[command(subcommand)]
    command: Option<Command>,
}

#[derive(Subcommand)]
enum Command {
    /// Add a task
    Add {
        /// What needs doing
        title: Vec<String>,
        /// How urgent it is
        #[arg(short, long, value_enum, default_value_t = Priority::Normal)]
        priority: Priority,
        /// Due date, like 2026-12-31
        #[arg(short, long)]
        due: Option<String>,
    },
    /// List open tasks (the default)
    List {
        /// Include finished tasks
        #[arg(short, long)]
        all: bool,
    },
    /// Mark a task as done
    Done { id: u32 },
    /// Delete a task
    Remove { id: u32 },
    /// Delete every finished task
    Clear,
}

fn default_file() -> Result<PathBuf> {
    let home = std::env::var_os("HOME")
        .or_else(|| std::env::var_os("USERPROFILE"))
        .context("can't find your home folder; use --file or TODO_FILE")?;
    Ok(PathBuf::from(home).join(".todo.json"))
}

fn main() -> Result<()> {
    let cli = Cli::parse();
    let path = match cli.file {
        Some(p) => p,
        None => default_file()?,
    };
    let mut list = load(&path).with_context(|| format!("loading {}", path.display()))?;

    match cli.command.unwrap_or(Command::List { all: false }) {
        Command::Add {
            title,
            priority,
            due,
        } => {
            let id = list.add(&title.join(" "), priority, due)?;
            println!("added task {id}");
        }
        Command::List { all } => {
            let tasks = list.view(all);
            if tasks.is_empty() {
                println!("nothing to do 🎉");
            }
            for task in tasks {
                println!("{task}");
            }
            return Ok(()); // nothing changed, so don't save
        }
        Command::Done { id } => println!("done: {}", list.complete(id)?.title),
        Command::Remove { id } => println!("removed: {}", list.remove(id)?.title),
        Command::Clear => println!("cleared {} finished task(s)", list.clear_done()),
    }

    save(&list, &path).with_context(|| format!("saving {}", path.display()))?;
    Ok(())
}
```

`cargo test` passes 8 tests and `cargo clippy --all-targets -- -D warnings` is clean. The file it writes looks like this:

```json
{
  "next_id": 4,
  "tasks": [
    {
      "id": 1,
      "title": "Write the quarterly report",
      "priority": "normal",
      "due": "2026-12-23",
      "done": false
    },
    {
      "id": 3,
      "title": "Tidy desk",
      "priority": "low",
      "done": false
    }
  ]
}
```
:::

> [!CHALLENGE]
> Add `--json` to `list` so other tools can read your tasks (`serde_json::to_string_pretty(&tasks)`), and `todo due` which lists only tasks due today or earlier. For "today", add the **jiff** crate and use `jiff::Zoned::now().date()`.

## Quick reference

| Need | Use |
|---|---|
| Subcommands | `#[derive(Subcommand)] enum Command { … }` + `#[command(subcommand)]` |
| Option from an env var | `#[arg(long, env = "NAME")]` (feature `env`) |
| Enum argument | `#[derive(ValueEnum)]` + `#[arg(value_enum)]` |
| JSON ↔ struct | `serde_json::to_string_pretty(&v)?` / `serde_json::from_str(&s)?` |
| Omit `None` in JSON | `#[serde(skip_serializing_if = "Option::is_none")]` |
| Error enum | `#[derive(Error)]` + `#[error("…")]` + `#[from]` |
| Add context | `.with_context(\|\| format!("…"))?` |
| Sort by several keys | `sort_by_key(\|t\| (a, b, c))` |
| Atomic save | write `x.tmp`, then `fs::rename` |

## Self-check

**Q1.** Why is a missing task file treated as an empty list, but invalid JSON treated as an error?

:::answer
A missing file is normal on first use. Invalid JSON means the user's data is damaged; treating it as empty would let the next save overwrite (and lose) their tasks. Failing loudly keeps the damaged file for them to fix.
:::

**Q2.** What does `#[from] io::Error` give you?

:::answer
An `impl From<io::Error> for TodoError`, so `?` on any `io::Result` inside a function returning `Result<_, TodoError>` converts the error automatically. thiserror also makes it the error's `source()`, which is how anyhow prints the "Caused by" chain.
:::

**Q3.** `complete` returns `Result<&Task, TodoError>`. What would stop you calling `list.remove(…)` while holding that `&Task`?

:::answer
The borrow checker. The `&Task` borrows from `list`, and `remove` needs `&mut list`. You can't have a shared and a mutable borrow at once, so you must finish with the reference (print the title) before changing the list.
:::
