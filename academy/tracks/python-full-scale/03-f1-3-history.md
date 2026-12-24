---
title: "F1.3: What changed, and when"
group: "Level 1: Solid (flintcheck)"
summary: Keep every version of every configuration in SQLite, compare trees instead of text, and change the database later without losing what's in it.
decks: [python]
labs: [python-data-drills]
tags: [python, device-management]
---
## What you'll build

It worked yesterday, and it doesn't work today. The first question is always the same: what changed?

```text
$ flintcheck save configs/*.cfg
branch-r2: first copy
core-sw1: first copy
edge-r1: first copy
$ flintcheck save later/core-sw1.cfg
core-sw1: 5 changes
  - enable secret 9 (hidden)
  - snmp-server community (hidden) RO
  + enable secret 9 (hidden)
    interface GigabitEthernet1/0/3
  +   shutdown
    line vty 5 15
  +   access-class MGMT in
```

`flintcheck log core-sw1` shows the same for every change since the first copy.

## What you'll learn

- Comparing two trees, and why comparing text isn't enough
- Order: where it matters, and where it's noise
- Transactions that are safe when two programs run at once
- **Migrations**: changing a database that already has data in it
- Refactoring with tests behind you

## Break it: comparing text

Python can compare texts, and so can `diff`. Here are two copies of the same switch:

```text
$ diff configs/core-sw1.cfg later/core-sw1.cfg
2c2
< ! Last configuration change at 16:02:10 UTC Fri Dec 4 2026 by tlam
---
> ! Last configuration change at 08:41:37 UTC Tue Dec 8 2026 by tlam
9c9
< enable secret 9 $9$7example$q0exampleexampleexampleexampleexample
---
> enable secret 9 $9$8example$t4exampleexampleexampleexampleexample
23a24
>  shutdown
35,36d35
< snmp-server community public RO
< !
41a41
>  access-class MGMT in
```

Three things are wrong with it:

- The first "change" is only a date. With a date in every file, every file has changed, every night. After a week nobody looks any more.
- ` shutdown` was added. To **what**? You'd have to open the file and scroll up from line 24.
- Two password hashes are now in the terminal, and in the mail that a nightly job would send.

We already have trees. So we compare trees.

## Step 1: comparing two sections

```python
def compare(old: Section, new: Section, path: tuple[str, ...] = ()) -> Iterator[Change]:
    if old.line.startswith(ORDERED):
        yield from compare_in_order(old, new, path)
        return
    before = {child.line: child for child in old.children}
    after = {child.line: child for child in new.children}
    for line, child in before.items():
        if line not in after:
            yield from whole("-", child, path)
    for line, child in after.items():
        if line in before:
            yield from compare(before[line], child, (*path, line))
        else:
            yield from whole("+", child, path)
    for name in numbered_lists(before) & numbered_lists(after):
        start = f"access-list {name} "
        first = [line for line in before if line.startswith(start)]
        second = [line for line in after if line.startswith(start)]
        if first != second and sorted(first) == sorted(second):
            yield Change("~", path, f"access-list {name}: the same lines in another order")
```

The idea is short. Put the lines of both sections into dictionaries. Lines that are only in the old one were removed, and lines that are only in the new one were added. For a line that's in **both**, do the same with its children.

`compare` calls itself, and takes along the **path**: the sections it went through on its way down. That's how ` shutdown` knows it belongs to `interface GigabitEthernet1/0/3`.

`yield from` passes on everything that another generator yields. In a recursive function that saves you from collecting lists and joining them.

## Step 2: when order matters

Because of the dictionaries, order plays no part. If a device lists its interfaces in a different order after an update, nothing is reported. That's what we want.

For an access list, it would be a disaster. The device goes through it from the top and stops at the first line that fits:

```text
10 deny ip 10.0.0.0 0.255.255.255 any          permit ip any any
20 permit ip any any                           deny ip 10.0.0.0 0.255.255.255 any
```

Both have the same two lines. The left one blocks a network, and the right one blocks nothing. A comparison that ignores order would report **no change**, for one of the most dangerous changes there is.

So these sections are compared in order, with `SequenceMatcher` from the standard library:

```python
def compare_in_order(old: Section, new: Section, path: tuple[str, ...]) -> Iterator[Change]:
    a, b = [c.line for c in old.children], [c.line for c in new.children]
    for what, a1, a2, b1, b2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if what != "equal":
            yield from (Change("-", path, line) for line in a[a1:a2])
            yield from (Change("+", path, line) for line in b[b1:b2])
```

Banners go the same way, for a different reason: the same line can be in there twice, and a dictionary would keep only one.

There's one more trap. Old lists aren't sections at all. They're single lines on the top level, `access-list 5 permit ...`, and that's what the last part of `compare` is for.

> [!NOTE]
> When you write a comparison, ask two questions: "what could change without being reported?" and "what could be reported without having changed?" The first is dangerous and the second is annoying. Enough of the second kind leads to the first, because people stop reading.

## Step 3: the database

SQLite is a good home for this: one file, no server, and safe when the power goes out. All SQL lives in `store.py`, behind three methods: `add`, `seen` and `history`. The rest of the program doesn't know there's a database.

```python
def __init__(self, path: Path):
    # Configurations hold password hashes: nobody else on this computer may read them.
    os.close(os.open(path, os.O_CREAT | os.O_RDWR, 0o600))
    self.db = sqlite3.connect(path, isolation_level=None, timeout=10)
    try:
        self._migrate()
    except sqlite3.DatabaseError as e:
        self.db.close()
        raise StoreError(f"{path}: {e}") from e
    except StoreError:
        self.db.close()
        raise

def __enter__(self) -> Self:
    return self

def __exit__(self, kind: type[BaseException] | None, e: BaseException | None, tb: TracebackType | None) -> None:
    self.db.close()

@contextmanager
```

The first line of code creates the file with `0o600`: only you can read and write it. It has password hashes in it. SQLite by itself would create a file that others on the computer can read, on most systems.

Saving happens in one function that uses both sides:

```python
def save(store: Store, text: str, now: datetime) -> Saved:
    device = read_device(parse(text))       # refuses half a configuration before we touch the database
    with store.transaction():
        latest = next(iter(store.history(device.name, limit=1)), None)
        if latest is None:
            store.add(device.name, text, now)
            return Saved(device.name, True, [])
        changes = list(compare(parse(latest.text), device.config))
        if changes:
            store.add(device.name, text, now)
        else:
            store.seen(latest, now)
        return Saved(device.name, False, changes)
```

**We only store what's new.** With 200 devices and a year of nights, that's the difference between 73,000 copies and a few hundred. When nothing has changed, we only note that the device was seen.

The text is parsed first. Half a configuration raises `ConfigError` before the database is touched.

### Two programs at once

You run `flintcheck save` by hand, and at the same moment the nightly job does. Both read the latest copy, both see a change, and both store it.

What prevents that is one word:

```python
@contextmanager
def transaction(self) -> Iterator[None]:
    """All of it or none of it. Takes the write lock at the start, so what we read stays true."""
    try:
        self.db.execute("BEGIN IMMEDIATE")
    except sqlite3.OperationalError as e:
        raise StoreError(f"can't write to the database: {e}") from e
    try:
        yield
    except BaseException:
        self.db.execute("ROLLBACK")
        raise
    self.db.execute("COMMIT")
```

A plain `BEGIN` takes the lock when you first **write**. By then you've already read, and what you read may be out of date. `BEGIN IMMEDIATE` takes it before you read. The second program waits, up to ten seconds, and then sees what the first one stored.

`except BaseException` is normally a bad idea. Here it's right: whatever happens, even Ctrl+C, the transaction must end. And `raise` passes it on.

## Step 4: changing the database later

The first version of this table had no `seen_at`. It was added later, when databases with real data already existed. You can't tell people to delete their history.

```python
# One entry for each version of the database. Add to the end; never change an entry that was released.
MIGRATIONS = [
    """
    CREATE TABLE snapshot (
        id         INTEGER PRIMARY KEY,
        device     TEXT NOT NULL,
        taken_at   TEXT NOT NULL,
        text       TEXT NOT NULL
    ) STRICT;
    CREATE INDEX snapshot_by_device ON snapshot (device, id);
    """,
    "ALTER TABLE snapshot ADD COLUMN seen_at TEXT;",
]
```

SQLite has a number in every file that's free for programs to use: `user_version`. We store how many entries of the list have been run. When a file is opened, the missing ones run:

```python
def _migrate(self) -> None:
    with self.transaction():
        version = self.db.execute("PRAGMA user_version").fetchone()[0]
        if version > len(MIGRATIONS):
            raise StoreError(f"the database has version {version}; this program knows {len(MIGRATIONS)}")
        for number, script in enumerate(MIGRATIONS[version:], version + 1):
            for statement in filter(str.strip, script.split(";")):
                self.db.execute(statement)
            self.db.execute(f"PRAGMA user_version = {number}")
```

- **Never edit an entry that was released.** Somebody's database has already run the old one. Add a new entry instead.
- It all happens in one transaction. If the second step fails, the first is undone too.
- A database with a **higher** number was made by a newer flintcheck. An old one could damage it, so it refuses.

You can test this for real, by making an old database:

```python
def test_an_old_database_is_brought_up_to_date(path, monkeypatch):
    monkeypatch.setattr(store_module, "MIGRATIONS", MIGRATIONS[:1])
    with Store(path) as store:
        store.db.execute("INSERT INTO snapshot (device, taken_at, text) VALUES (?, ?, ?)",
                         ("r1", MONDAY.isoformat(), A))
    monkeypatch.undo()
    with Store(path) as store:
        assert store.history("r1")[0].seen_at == MONDAY
```

> [!PITFALL]
> Splitting the script at `;` works here because no text in it contains one. `executescript` would be the tool for the job, but it commits first, and then there's no "all or nothing" any more.

## Step 5: hiding secrets

```python
SECRET = re.compile(r"\b(password|secret|key|community)( \d)? \S+")
```

```python
def hide_secrets(line: str) -> str:
    return SECRET.sub(lambda m: f"{m[1]}{m[2] or ''} (hidden)", line)
```

The **stored** text keeps the secrets, because a backup without them can't be restored. That's why the file is private. Everything that's **shown** goes through `hide_secrets`. You still see that a password has changed, as one line that went and one that came.

## Step 6: clean up while you can

`main` has grown an `if` for each command, and there are four now. That was right for two commands. It won't be right for six.

This is the moment to change it, because 44 tests will tell you if you break something. Each command becomes a function, and `set_defaults` ties it to its name:

```python
    command = commands.add_parser("log", help="every change to a device, the newest first")
    command.add_argument("device")
    command.add_argument("--db", type=Path, default=Path("flintcheck.db"))
    command.set_defaults(run=run_log)

    args = parser.parse_args(argv)
    try:
        return int(args.run(args))
    except (OSError, PolicyError, StoreError) as e:
        print(f"flintcheck: {e}", file=sys.stderr)
        return BROKEN
```

What every command did with files (go on after a broken one, remember that there was one) moves into the small class `Texts`.

> [!TIP]
> Do it in two commits. First change the shape, with the old tests green and no new feature. Then add the feature. If something breaks, you know which of the two it was.

## Practice

**1.** `save` reads the latest copy inside the transaction. What could go wrong if it read it just before?

:::answer
Another program could store a new copy between the reading and the `BEGIN`. We'd then compare with one that isn't the latest any more, and store the same change twice, or report a change that somebody else has already seen.
:::

**2.** "What did it look like last Tuesday?" Write a function that returns the copy a device had at a certain time.

:::hint
`history` returns the newest first. The one you want is the first that was already there at the time.
:::

:::solution
```python
def at(store: Store, device: str, when: datetime) -> Snapshot | None:
    """The configuration the device had at that time, as far as we know."""
    for snapshot in store.history(device):      # the newest first
        if snapshot.taken_at <= when:
            return snapshot
    return None
```

`None` means that we didn't know the device yet. Between two copies there's a gap: the change happened some time after `seen_at` of the old one and before `taken_at` of the new one. If you print the answer, print that too.
:::

**3.** Change the first migration so that `seen_at` is there from the start, delete the second, and run the tests. What happens, and what would happen to a user?

:::answer
All tests pass, and every user's database is broken. The list has one entry now, so the newest version is 1. An old database already says 1, so nothing runs, and the first query fails with "no such column: seen_at".

`test_an_old_database_is_brought_up_to_date` doesn't notice, because it makes its "old" database from the first entry of the list, which is the one you've just changed. For a program that others use, put a database file from every release into the tests. Nobody can edit that by accident.
:::

## The files

:::solution src/flintcheck/diff.py
```python
"""What changed between two configurations, line by line, with the section each line is in."""
import re
from collections.abc import Iterator
from dataclasses import dataclass
from difflib import SequenceMatcher

from .config import Section

ORDERED = ("banner ", "ip access-list ")         # sections in which the order of the lines matters
SECRET = re.compile(r"\b(password|secret|key|community)( \d)? \S+")


@dataclass(frozen=True, slots=True)
class Change:
    sign: str                       # "+" added, "-" removed, "~" the same lines in another order
    path: tuple[str, ...]           # the sections around it, outermost first
    line: str


def compare(old: Section, new: Section, path: tuple[str, ...] = ()) -> Iterator[Change]:
    if old.line.startswith(ORDERED):
        yield from compare_in_order(old, new, path)
        return
    before = {child.line: child for child in old.children}
    after = {child.line: child for child in new.children}
    for line, child in before.items():
        if line not in after:
            yield from whole("-", child, path)
    for line, child in after.items():
        if line in before:
            yield from compare(before[line], child, (*path, line))
        else:
            yield from whole("+", child, path)
    for name in numbered_lists(before) & numbered_lists(after):
        start = f"access-list {name} "
        first = [line for line in before if line.startswith(start)]
        second = [line for line in after if line.startswith(start)]
        if first != second and sorted(first) == sorted(second):
            yield Change("~", path, f"access-list {name}: the same lines in another order")


def compare_in_order(old: Section, new: Section, path: tuple[str, ...]) -> Iterator[Change]:
    a, b = [c.line for c in old.children], [c.line for c in new.children]
    for what, a1, a2, b1, b2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if what != "equal":
            yield from (Change("-", path, line) for line in a[a1:a2])
            yield from (Change("+", path, line) for line in b[b1:b2])


def whole(sign: str, section: Section, path: tuple[str, ...]) -> Iterator[Change]:
    """A line that came or went, with everything below it."""
    yield Change(sign, path, section.line)
    for child in section.children:
        yield from whole(sign, child, (*path, section.line))


def numbered_lists(lines: dict[str, Section]) -> set[str]:
    return {line.split()[1] for line in lines if line.startswith("access-list ")}


def hide_secrets(line: str) -> str:
    return SECRET.sub(lambda m: f"{m[1]}{m[2] or ''} (hidden)", line)
```
:::

:::solution src/flintcheck/store.py
```python
"""Every version of every configuration, in one SQLite file."""
import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from types import TracebackType
from typing import Self

# One entry for each version of the database. Add to the end; never change an entry that was released.
MIGRATIONS = [
    """
    CREATE TABLE snapshot (
        id         INTEGER PRIMARY KEY,
        device     TEXT NOT NULL,
        taken_at   TEXT NOT NULL,
        text       TEXT NOT NULL
    ) STRICT;
    CREATE INDEX snapshot_by_device ON snapshot (device, id);
    """,
    "ALTER TABLE snapshot ADD COLUMN seen_at TEXT;",
]


class StoreError(RuntimeError):
    """The database can't be used."""


@dataclass(frozen=True, slots=True)
class Snapshot:
    id: int
    device: str
    taken_at: datetime
    seen_at: datetime               # the last time the device still had this configuration
    text: str


class Store:
    def __init__(self, path: Path):
        # Configurations hold password hashes: nobody else on this computer may read them.
        os.close(os.open(path, os.O_CREAT | os.O_RDWR, 0o600))
        self.db = sqlite3.connect(path, isolation_level=None, timeout=10)
        try:
            self._migrate()
        except sqlite3.DatabaseError as e:
            self.db.close()
            raise StoreError(f"{path}: {e}") from e
        except StoreError:
            self.db.close()
            raise

    def __enter__(self) -> Self:
        return self

    def __exit__(self, kind: type[BaseException] | None, e: BaseException | None, tb: TracebackType | None) -> None:
        self.db.close()

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """All of it or none of it. Takes the write lock at the start, so what we read stays true."""
        try:
            self.db.execute("BEGIN IMMEDIATE")
        except sqlite3.OperationalError as e:
            raise StoreError(f"can't write to the database: {e}") from e
        try:
            yield
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        self.db.execute("COMMIT")

    def _migrate(self) -> None:
        with self.transaction():
            version = self.db.execute("PRAGMA user_version").fetchone()[0]
            if version > len(MIGRATIONS):
                raise StoreError(f"the database has version {version}; this program knows {len(MIGRATIONS)}")
            for number, script in enumerate(MIGRATIONS[version:], version + 1):
                for statement in filter(str.strip, script.split(";")):
                    self.db.execute(statement)
                self.db.execute(f"PRAGMA user_version = {number}")

    def add(self, device: str, text: str, now: datetime) -> None:
        self.db.execute("INSERT INTO snapshot (device, taken_at, seen_at, text) VALUES (?, ?, ?, ?)",
                        (device, now.isoformat(), now.isoformat(), text))

    def seen(self, snapshot: Snapshot, now: datetime) -> None:
        self.db.execute("UPDATE snapshot SET seen_at = ? WHERE id = ?", (now.isoformat(), snapshot.id))

    def history(self, device: str, limit: int = -1) -> list[Snapshot]:
        """The newest first."""
        rows = self.db.execute(
            "SELECT id, device, taken_at, coalesce(seen_at, taken_at), text FROM snapshot"
            " WHERE device = ? ORDER BY id DESC LIMIT ?", (device, limit))
        return [Snapshot(id, name, datetime.fromisoformat(taken), datetime.fromisoformat(seen), text)
                for id, name, taken, seen, text in rows]
```
:::

:::solution src/flintcheck/history.py
```python
"""Remember a configuration, if there's anything new in it."""
from dataclasses import dataclass
from datetime import datetime

from .config import parse
from .device import read_device
from .diff import Change, compare
from .store import Store


@dataclass(frozen=True, slots=True)
class Saved:
    device: str
    first: bool
    changes: list[Change]


def save(store: Store, text: str, now: datetime) -> Saved:
    device = read_device(parse(text))       # refuses half a configuration before we touch the database
    with store.transaction():
        latest = next(iter(store.history(device.name, limit=1)), None)
        if latest is None:
            store.add(device.name, text, now)
            return Saved(device.name, True, [])
        changes = list(compare(parse(latest.text), device.config))
        if changes:
            store.add(device.name, text, now)
        else:
            store.seen(latest, now)
        return Saved(device.name, False, changes)
```
:::

:::solution src/flintcheck/cli.py
```python
"""The command line: the only module that reads arguments and prints."""
import argparse
import sys
from collections.abc import Iterable, Iterator
from datetime import UTC, date, datetime
from itertools import groupby
from pathlib import Path

from .audit import Finding, audit
from .config import ConfigError, parse
from .device import Device, read_device
from .diff import Change, compare, hide_secrets
from .history import Saved, save
from .policy import PolicyError, Severity, read_policy
from .rules import RULES
from .store import Store, StoreError

OK, FOUND, BROKEN = 0, 1, 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="flintcheck", description="Check router and switch configurations.")
    commands = parser.add_subparsers(required=True)

    command = commands.add_parser("show", help="what's in a configuration")
    command.add_argument("files", type=Path, nargs="+")
    command.set_defaults(run=run_show)

    command = commands.add_parser("check", help="compare configurations with your policy")
    command.add_argument("files", type=Path, nargs="+")
    command.add_argument("--policy", type=Path, default=Path("policy.toml"))
    command.add_argument("--fail-on", choices=[s.name.lower() for s in Severity], default="medium")
    command.set_defaults(run=run_check)

    command = commands.add_parser("save", help="remember configurations, and show what changed")
    command.add_argument("files", type=Path, nargs="+")
    command.add_argument("--db", type=Path, default=Path("flintcheck.db"))
    command.set_defaults(run=run_save)

    command = commands.add_parser("log", help="every change to a device, the newest first")
    command.add_argument("device")
    command.add_argument("--db", type=Path, default=Path("flintcheck.db"))
    command.set_defaults(run=run_log)

    args = parser.parse_args(argv)
    try:
        return int(args.run(args))
    except (OSError, PolicyError, StoreError) as e:
        print(f"flintcheck: {e}", file=sys.stderr)
        return BROKEN


def run_show(args: argparse.Namespace) -> int:
    texts = Texts(args.files)
    for device in texts.devices():
        print(f"{device.name}, version {device.version}")
        for i in device.interfaces:
            state = "off" if i.shut else "on"
            address = "switchport" if i.switchport else i.address or "-"
            print(f"  {i.name:<22} {state:<4} {address!s:<18} {i.description}".rstrip())
    return BROKEN if texts.broken else OK


def run_check(args: argparse.Namespace) -> int:
    policy = read_policy(args.policy.read_text(encoding="utf-8"), set(RULES))
    fail_on = Severity[args.fail_on.upper()]
    texts, found = Texts(args.files), False
    for device in texts.devices():
        findings = audit(device, policy, date.today())
        print(f"{device.name}: {count(len(findings), 'finding')}" if findings else f"{device.name}: ok")
        for finding in findings:
            show_finding(finding)
        found |= any(f.severity >= fail_on and not f.accepted for f in findings)
    return BROKEN if texts.broken else FOUND if found else OK


def run_save(args: argparse.Namespace) -> int:
    texts = Texts(args.files)
    with Store(args.db) as store:
        for path, text in texts:
            try:
                saved = save(store, text, datetime.now(UTC))
            except ConfigError as e:
                texts.problem(path, e)
                continue
            show_saved(saved)
    return BROKEN if texts.broken else OK


def run_log(args: argparse.Namespace) -> int:
    if not args.db.exists():
        raise StoreError(f"there's no database {args.db}")
    with Store(args.db) as store:
        history = store.history(args.device)
    if not history:
        print(f"nothing is known about {args.device}", file=sys.stderr)
        return BROKEN
    for new, old in zip(history, [*history[1:], None], strict=True):
        print(f"{new.taken_at.astimezone():%Y-%m-%d %H:%M}, last seen {new.seen_at.astimezone():%Y-%m-%d %H:%M}")
        if old:
            show_changes(compare(parse(old.text), parse(new.text)))
        else:
            print("  first copy")
    return OK


class Texts:
    """The files on the command line. One that can't be read is reported, and the rest go on."""
    def __init__(self, paths: list[Path]):
        self.paths = paths
        self.broken = False

    def problem(self, path: Path, e: Exception) -> None:
        print(f"{path}: {e}", file=sys.stderr)
        self.broken = True

    def __iter__(self) -> Iterator[tuple[Path, str]]:
        for path in self.paths:
            try:
                yield path, path.read_text(encoding="utf-8", errors="replace")
            except OSError as e:
                self.problem(path, e)

    def devices(self) -> Iterator[Device]:
        for path, text in self:
            try:
                yield read_device(parse(text))
            except ConfigError as e:
                self.problem(path, e)


def count(number: int, word: str) -> str:
    return f"{number} {word}{'' if number == 1 else 's'}"


def show_finding(f: Finding) -> None:
    place = f"line {f.line}" if f.line else "missing"
    print(f"  {f.severity.name:<7} {f.rule:<20} {place:<9} {f.problem}")
    if f.accepted and f.waiver:
        print(f"{'':10}accepted until {f.waiver.until}: {f.waiver.reason}")
    elif f.waiver:
        print(f"{'':10}was accepted until {f.waiver.until}, and that's over")


def show_saved(saved: Saved) -> None:
    what = "first copy" if saved.first else count(len(saved.changes), "change") if saved.changes else "no change"
    print(f"{saved.device}: {what}")
    show_changes(saved.changes)


def show_changes(changes: Iterable[Change]) -> None:
    shown: tuple[str, ...] = ()
    for path, group in groupby(changes, key=lambda c: c.path):
        if path and path != shown:          # a new section has just been printed itself
            print("    " + " > ".join(path))
        for change in group:
            print(f"  {change.sign} {'  ' * len(path)}{hide_secrets(change.line)}")
            shown = (*path, change.line)
```
:::

:::solution tests/test_diff.py
```python
import pytest

from flintcheck.config import parse
from flintcheck.diff import compare, hide_secrets


def diff(old: str, new: str) -> list[tuple[str, str]]:
    changes = compare(parse(old + "\nend\n"), parse(new + "\nend\n"))
    return [(c.sign, " > ".join([*c.path, c.line])) for c in changes]


def test_a_change_knows_which_section_it_is_in():
    old = "interface Gi1\n description lab\ninterface Gi2\n description lab"
    new = "interface Gi1\n description lab\ninterface Gi2\n description lab\n shutdown"
    assert diff(old, new) == [("+", "interface Gi2 > shutdown")]


def test_a_new_section_comes_with_its_lines():
    assert diff("", "interface Gi1\n shutdown") == [("+", "interface Gi1"), ("+", "interface Gi1 > shutdown")]


def test_comments_and_the_order_of_sections_are_no_change():
    old = "! Last configuration change at 09:14\nntp server 192.0.2.1\ninterface Gi1\n shutdown"
    new = "! Last configuration change at 16:02\ninterface Gi1\n shutdown\nntp server 192.0.2.1"
    assert diff(old, new) == []


def test_the_order_inside_an_access_list_is_a_change():
    head = "ip access-list extended WEB\n "
    changes = diff(head + "deny ip any any\n permit tcp any any", head + "permit tcp any any\n deny ip any any")
    assert {sign for sign, _ in changes} == {"+", "-"}
    one, two = "access-list 5 deny any", "access-list 5 permit any"
    changes = diff(f"{one}\n{two}", f"{two}\n{one}")
    assert changes == [("~", "access-list 5: the same lines in another order")]


def test_a_banner_with_the_same_line_twice():
    assert diff("banner motd #\n**\nhello\n**\n#", "banner motd #\n**\nhello\n#") == [("-", "banner motd # > **")]


@pytest.mark.parametrize("line, shown", [
    ("enable secret 9 $9$abc", "enable secret 9 (hidden)"),
    ("username ada privilege 15 password 0 abc", "username ada privilege 15 password 0 (hidden)"),
    ("snmp-server community abc RO", "snmp-server community (hidden) RO"),
    ("tacacs-server host 10.0.0.1 key 7 abc", "tacacs-server host 10.0.0.1 key 7 (hidden)"),
    ("service password-encryption", "service password-encryption"),
])
def test_secrets_are_hidden(line, shown):
    assert hide_secrets(line) == shown
```
:::

:::solution tests/test_store.py
```python
import stat
from datetime import UTC, datetime, timedelta

import pytest

from flintcheck import store as store_module
from flintcheck.config import ConfigError
from flintcheck.history import save
from flintcheck.store import MIGRATIONS, Store, StoreError

MONDAY = datetime(2026, 12, 7, 6, 0, tzinfo=UTC)
A = "hostname r1\nip ssh version 2\nend\n"
B = "hostname r1\nip ssh version 1\nend\n"


@pytest.fixture
def path(tmp_path):
    return tmp_path / "test.db"


def test_only_changes_are_stored(path):
    with Store(path) as store:
        results = [save(store, text, MONDAY + timedelta(days=n)) for n, text in enumerate([A, A, B, A])]
        assert [(r.first, len(r.changes)) for r in results] == [(True, 0), (False, 0), (False, 2), (False, 2)]
        history = store.history("r1")
    assert [s.taken_at.day for s in history] == [10, 9, 7]
    assert history[-1].seen_at == MONDAY + timedelta(days=1)


def test_half_a_configuration_is_not_stored(path):
    with Store(path) as store:
        save(store, A, MONDAY)
        with pytest.raises(ConfigError):
            save(store, A[:20], MONDAY)
        assert len(store.history("r1")) == 1


def test_a_transaction_is_all_or_nothing(path):
    with Store(path) as store:
        with pytest.raises(KeyboardInterrupt), store.transaction():
            store.add("r1", A, MONDAY)
            raise KeyboardInterrupt
        assert store.history("r1") == []


def test_only_the_owner_can_read_the_database(path):
    with Store(path):
        assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_an_old_database_is_brought_up_to_date(path, monkeypatch):
    monkeypatch.setattr(store_module, "MIGRATIONS", MIGRATIONS[:1])
    with Store(path) as store:
        store.db.execute("INSERT INTO snapshot (device, taken_at, text) VALUES (?, ?, ?)",
                         ("r1", MONDAY.isoformat(), A))
    monkeypatch.undo()
    with Store(path) as store:
        assert store.history("r1")[0].seen_at == MONDAY


def test_a_database_from_the_future_is_refused(path):
    with Store(path) as store:
        store.db.execute("PRAGMA user_version = 99")
    with pytest.raises(StoreError, match="version 99"):
        Store(path)


def test_a_file_that_is_no_database(path):
    path.write_text("hello " * 100)
    with pytest.raises(StoreError, match="not a database"):
        Store(path)


def test_two_programs_at_once_take_turns(path):
    with Store(path) as one, Store(path) as two:
        two.db.execute("PRAGMA busy_timeout = 50")
        with one.transaction(), pytest.raises(StoreError, match="locked"):
            save(two, A, MONDAY)
        save(two, A, MONDAY)
        assert len(one.history("r1")) == 1
```
:::

:::solution later/core-sw1.cfg
```text
!
! Last configuration change at 08:41:37 UTC Tue Dec 8 2026 by tlam
!
version 17.9
service password-encryption
!
hostname core-sw1
!
enable secret 9 $9$8example$t4exampleexampleexampleexampleexample
username netops privilege 15 secret 9 $9$5example$r2exampleexampleexampleexampleexample
!
ip ssh version 2
!
interface GigabitEthernet1/0/1
 description To edge-r1
 switchport mode trunk
!
interface GigabitEthernet1/0/2
 description Printer, telnet was removed 2026-10
 switchport access vlan 30
 switchport mode access
!
interface GigabitEthernet1/0/3
 shutdown
!
interface Vlan20
 description Management
 ip address 10.20.0.2 255.255.255.0
!
ip http server
ip http secure-server
!
ip access-list standard MGMT
 10 permit 10.20.0.0 0.0.0.255
!
line con 0
line vty 0 4
 access-class MGMT in
 transport input ssh
line vty 5 15
 access-class MGMT in
 transport input ssh
!
ntp server 10.20.0.10
end
```
:::

## Self-check

> [!CHECK]
> - What does the path in a `Change` do for the person who reads it?
> - Name a section where order matters, and one where it doesn't.
> - What does `BEGIN IMMEDIATE` do that `BEGIN` doesn't?
> - Why may you never edit a migration that others have already run?

## Checkpoint

flintcheck remembers. You still have to bring it the files. Next: [F1.4: Ask the whole network at once](/tracks/python-full-scale/f1-4-collect) goes and gets them.
