---
title: "F4.5: Nothing forgotten"
group: "Level 4: Expert (hearthring)"
summary: Put the promises on a disk that may stop in the middle of a line, and keep the log from growing forever with snapshots.
decks: [python]
labs: [python-data-drills]
tags: [python]
---
## What you'll build

A file for each server that survives a crash at any byte, and that you can read with your own eyes:

```text
9c624ee7 {"term":1,"vote":4,"after":0,"entries":[],"snapshot":null}
04014991 {"term":1,"vote":4,"after":0,"entries":[{"term":1,"command":null}],"snapshot":null}
a4f8da71 {"term":1,"vote":4,"after":1,"entries":[{"term":1,"command":{"client":"06c1...
```

And it stays small. After 100,000 writes to 100 keys:

| | File | Time to start |
|---|---:|---:|
| without snapshots | 17 MB | 0.64 s |
| with a snapshot every 1,000 entries | 1.7 KB | 0.01 s |

## What you'll learn

- A file format that needs no repair tool
- How to replace a file so that there's no moment in between
- Snapshots: forgetting the log without forgetting the data
- What to send to a server that was away for too long
- Simulating a disk that stops in the middle of a write

## Step 1: only add, never change

A server has to remember four things: its term, its vote, its log, and soon a snapshot. The easy way is to write all of it into a JSON file after each change. Two things are wrong with that. It gets slower the longer the log is. And a crash during the writing leaves half a file.

So we write only **what has changed**, as a new line at the end. The node says already what that is:

```python
@dataclass(frozen=True)
class Save:
    """What has changed: the term and the vote, and the log behind `after`. With a snapshot, it's all new."""

    term: int
    vote: int | None
    after: int
    entries: tuple[Entry, ...]
    snapshot: Snapshot | None = None
```

`after` is the trick for the log. "Everything behind entry `after` is now this" covers both cases: adding new entries, and overwriting old ones from a dead leader.

Each line begins with a checksum. When the server starts, it plays the lines back, one after the other, and stops at the first one that isn't whole:

```python
def line(record: dict[str, Any]) -> bytes:
    data = json.dumps(record, separators=(",", ":")).encode()
    return b"%08x %s\n" % (zlib.crc32(data), data)


class Store:
    def __init__(self, file: File) -> None:
        self._file = file

    def load(self) -> Saved:
        """Play back the file. A line that isn't whole can only be the last one: the crash came while it was written."""
        saved = Saved()
        data = self._file.read()
        good = 0
        for raw in data.splitlines(keepends=True):
            checksum, _, record = raw.partition(b" ")
            if not raw.endswith(b"\n") or checksum != b"%08x" % zlib.crc32(record[:-1]):
                break
            apply_to(saved, json.loads(record))
            good += len(raw)
        if good < len(data):
            self._file.replace(data[:good])
        return saved
```

A broken line can only be the last one, because the crash came while it was written. And nobody has ever relied on it: the server speaks only after the saving is done.

Why is the broken end cut off right away? Because the next line would be added behind it. Then the next start would stop there, and lose everything that came later.

This is the write-ahead log from F3.3 again. There it was binary, with pages of 4096 bytes. Here JSON is fast enough, and you can look into it with `less`.

## Step 2: replacing a whole file

Sometimes the file has to be new, for example after a snapshot. This has to be done in the right order:

```python
def replace(self, data: bytes) -> None:
    """Write a new file next to the old one, and then give it the old one's name. There's no moment in between."""
    new = self._path.with_suffix(".new")
    file = os.open(new, os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND, 0o600)
    write_all(file, data)
    os.fsync(file)
    os.replace(new, self._path)
    self._sync_directory()
    os.close(self._file)
    self._file = file
```

Write a second file, wait until it's really on the disk, and then give it the name of the old one. The operating system does the renaming in one step. After a crash, there's either the old file or the new one, and both are whole.

The last `fsync` is for the **directory**. The new name is a change in the directory, and that has to reach the disk too.

## Step 3: snapshots

A log grows forever. But who needs to know that `door` was changed 100,000 times? Only the last value counts. So from time to time, a server writes down the **state**, and throws away the entries that led to it:

```python
def _apply(self) -> None:
    while self.applied < self.commit:
        self.applied += 1
        command = self.log.entry(self.applied).command
        value = self.machine.apply(command) if command else None
        waiting = self._waiting.pop(self.applied, None)
        if waiting:
            self._reply(waiting, value)
    if self.applied - self.log.start >= self._compact:
        term = self.log.term(self.applied)
        assert term is not None
        self.snapshot, self._new_snapshot = Snapshot(self.applied, term, self.machine.state()), True
        self.log.compact(self.applied, term)
```

Each server does this for itself, whenever it likes. Nobody has to agree, because the state after entry 1,000 is the same everywhere. The simulation checks that this is true: for each number, all snapshots have to be equal.

The machine's state has two parts, and the second one is easily forgotten:

```python
def state(self) -> dict[str, Any]:
    return {"data": dict(self.data), "last": {c: list(v) for c, v in self._last.items()}}
```

Without `last`, a server that starts from a snapshot no longer knows which commands were done already. If a client then asks again, the command is done twice. It's a bug that shows up only if a crash, a snapshot and a repeated question come together.

After this, numbers and list positions aren't the same any more. The log might begin at entry 1,001. That belongs into one class, so that nobody else has to think about it:

```python
class Log:
    def __init__(self, start: int = 0, start_term: int = 0, entries: Sequence[Entry] = ()) -> None:
        self.start = start  # the last index that's in the snapshot
        self.start_term = start_term
        self._entries = list(entries)

    @property
    def last(self) -> int:
        return self.start + len(self._entries)

    @property
    def last_term(self) -> int:
        return self._entries[-1].term if self._entries else self.start_term

    def term(self, index: int) -> int | None:
        """None if the entry isn't here: not yet, or not any more."""
        if index == self.start:
            return self.start_term
        if self.start < index <= self.last:
            return self._entries[index - self.start - 1].term
        return None
```

## Step 4: a server that was away for too long

A server comes back after an hour and needs entry 500. But the leader's log begins at 1,001. The entries in between don't exist any more, on any server. So the leader sends its snapshot instead, in a new message called `Install`:

```python
def _update(self, other: int, peer: Peer) -> None:
    """Send what this server is missing. If that's nothing, it's a sign of life."""
    self._round += 1
    peer.waiting, peer.round_sent = True, self._round
    before = self.log.term(peer.next - 1)
    if before is None:  # these entries are only in the snapshot now
        self._send(other, Install(self.term, self.snapshot, self._round))
        return
    entries = self.log.after(peer.next - 1, self._batch)
    self._send(other, Append(self.term, peer.next - 1, before, entries, self.commit, self._round))
```

It isn't only the way out, it's also much faster. A server was away while the others did about 1,000 writes:

| | Messages | Bytes | Time |
|---|---:|---:|---:|
| with snapshots | 2 | 1,144 | 0.07 s |
| only with the log | 15 | 153,977 | 0.30 s |

The follower takes a snapshot only if it goes further than what it has already. A late one from an hour ago would throw it back.

## Step 5: a disk for the simulation

The node doesn't know about files, but the store does. So the simulation needs a disk, one that can fail. It has the same three methods as the real one, which is what the `File` protocol is for:

```python
class SimFile:
    """A file in memory. If the crash comes during a write, only a part of it has arrived."""

    def __init__(self) -> None:
        self.data = b""
        self.crash_at: float | None = None  # how much of the next write arrives

    def read(self) -> bytes:
        return self.data

    def append(self, data: bytes) -> None:
        if self.crash_at is not None:
            self.data += data[: int(len(data) * self.crash_at)]
            raise Crash
        self.data += data

    def replace(self, data: bytes) -> None:
        if self.crash_at is not None:
            if self.crash_at > 0.5:  # the new name was there already, or not yet
                self.data = data
```

If a crash comes during `append`, only a part of the bytes arrives. During `replace`, it's the old file or the new one. And now the real `Store` runs in the simulated world, with every line of its code:

```python
if effects.save:
    if self.rng.random() < self.trouble.crash:
        host.file.crash_at = self.rng.random()
    try:
        Store(host.file).save(effects.save)
    except Crash:
        self.crash(id)
        return
```

There's also a test that doesn't leave anything to chance. It cuts the file after **every single byte**, and each time the state from before must come back:

```python
def test_a_crash_at_any_byte_leaves_the_state_before():
    file = SimFile()
    for (first, _), (save, expected) in zip([(None, None), *STEPS], STEPS, strict=False):
        del first
        before, state = file.data, Store(file).load()
        Store(file).save(save)
        after = file.data
        if after.startswith(before):
            for cut in range(len(before), len(after)):
                file.data = after[:cut]
                assert Store(file).load() == state
                assert file.data == before  # and the broken end is gone, so that the next line starts well
        file.data = after
        assert Store(file).load() == expected
```

## Break it: the easy way

Now the easy way from step 1, one JSON file that is written anew each time. Opening it for writing first makes it empty. The simulation, world 0:

```text
seed 0 JSONDecodeError Unterminated string starting at: line 1 column 351 (char 350)
```

The server doesn't start any more. It has lost its votes and its log, and somebody has to repair it by hand.

And our own format, but without looking at the checksum? World 0 as well:

```text
seed 0 JSONDecodeError Expecting ':' delimiter: line 1 column 27 (char 26)
```

At least it's loud. Without the checksum, the really bad case is a line that's broken but still valid JSON. Then the server starts, and believes something that nobody has said.

What would you do with a server whose disk is gone? Start it again with an empty one, under the same number? **Never.** It has forgotten its votes, and it no longer has the entries that others count on. It would be a witness who has lost their memory, but still testifies. It has to join as a new server, with a new number.

## Practice

**1.** A bit flips in the middle of the file, years after it was written. What does our `load` do, and is that good?

:::answer
It takes the line for the broken end and cuts off everything after it. That's **not** good: those lines were promised to others. A better program would notice that there are whole lines behind the broken one, and refuse to start. But careful. If several lines were written at once, the disk may have finished the second before the first, and then this is an ordinary crash. A clean solution writes the length of each batch, and a mark when it's done, as in F3.3.
:::

**2.** Why does `save` take several `Save` at once, and why does it start with the last one that has a snapshot?

:::answer
One `fsync` for many changes costs as much as one for a single change. That's what makes the server fast in the next lesson. And a snapshot contains everything that came before it, so earlier lines would be read and thrown away at the next start.
:::

**3.** When is a snapshot after every 10 entries a bad idea?

:::answer
If there's a lot of data. The snapshot contains all of it, so each one writes everything anew. With 1 GB of data, that would be 1 GB for every ten changes. A good rule is to make one when the log has become about as large as the data.
:::

## The files

:::solution src/hearthring/store.py
```python
"""What a server has promised, in a file that only grows, until a snapshot starts a new one."""

import json
import os
import zlib
from dataclasses import asdict
from pathlib import Path
from typing import Any, Protocol

from hearthring.messages import Snapshot, entry_from
from hearthring.node import Save, Saved


class File(Protocol):
    def read(self) -> bytes: ...
    def append(self, data: bytes) -> None: ...
    def replace(self, data: bytes) -> None: ...


class RealFile:
    """When append or replace returns, the data is on the disk."""

    def __init__(self, path: Path) -> None:
        self._path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self._file = os.open(path, os.O_RDWR | os.O_CREAT | os.O_APPEND, 0o600)
        self._sync_directory()

    def _sync_directory(self) -> None:
        directory = os.open(self._path.parent, os.O_RDONLY)
        os.fsync(directory)
        os.close(directory)

    def read(self) -> bytes:
        return self._path.read_bytes()

    def append(self, data: bytes) -> None:
        write_all(self._file, data)
        os.fsync(self._file)

    def replace(self, data: bytes) -> None:
        """Write a new file next to the old one, and then give it the old one's name. There's no moment in between."""
        new = self._path.with_suffix(".new")
        file = os.open(new, os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND, 0o600)
        write_all(file, data)
        os.fsync(file)
        os.replace(new, self._path)
        self._sync_directory()
        os.close(self._file)
        self._file = file


def write_all(file: int, data: bytes) -> None:
    rest = memoryview(data)
    while rest:
        rest = rest[os.write(file, rest) :]


def line(record: dict[str, Any]) -> bytes:
    data = json.dumps(record, separators=(",", ":")).encode()
    return b"%08x %s\n" % (zlib.crc32(data), data)


class Store:
    def __init__(self, file: File) -> None:
        self._file = file

    def load(self) -> Saved:
        """Play back the file. A line that isn't whole can only be the last one: the crash came while it was written."""
        saved = Saved()
        data = self._file.read()
        good = 0
        for raw in data.splitlines(keepends=True):
            checksum, _, record = raw.partition(b" ")
            if not raw.endswith(b"\n") or checksum != b"%08x" % zlib.crc32(record[:-1]):
                break
            apply_to(saved, json.loads(record))
            good += len(raw)
        if good < len(data):
            self._file.replace(data[:good])
        return saved

    def save(self, *saves: Save) -> None:
        """Several at once cost no more than one. A snapshot makes everything before it superfluous."""
        last = max((i for i, save in enumerate(saves) if save.snapshot), default=0)
        data = b"".join(line(asdict(save)) for save in saves[last:])
        if saves[last].snapshot:
            self._file.replace(data)
        else:
            self._file.append(data)


def apply_to(saved: Saved, record: dict[str, Any]) -> None:
    saved.term, saved.vote = record["term"], record["vote"]
    if record["snapshot"]:
        saved.snapshot, saved.entries = Snapshot(**record["snapshot"]), []
    saved.entries[record["after"] - saved.snapshot.index :] = map(entry_from, record["entries"])
```
:::

:::solution src/hearthring/log.py
```python
"""The log of one server. The first entry has index 1. What's in the snapshot isn't here any more."""

from collections.abc import Sequence

from hearthring.messages import Entry


class Log:
    def __init__(self, start: int = 0, start_term: int = 0, entries: Sequence[Entry] = ()) -> None:
        self.start = start  # the last index that's in the snapshot
        self.start_term = start_term
        self._entries = list(entries)

    @property
    def last(self) -> int:
        return self.start + len(self._entries)

    @property
    def last_term(self) -> int:
        return self._entries[-1].term if self._entries else self.start_term

    def term(self, index: int) -> int | None:
        """None if the entry isn't here: not yet, or not any more."""
        if index == self.start:
            return self.start_term
        if self.start < index <= self.last:
            return self._entries[index - self.start - 1].term
        return None

    def entry(self, index: int) -> Entry:
        assert index > self.start
        return self._entries[index - self.start - 1]

    def after(self, index: int, most: int | None = None) -> tuple[Entry, ...]:
        assert index >= self.start
        first = index - self.start
        return tuple(self._entries[first : None if most is None else first + most])

    def replace_after(self, index: int, entries: Sequence[Entry]) -> None:
        """Everything behind `index` goes, and `entries` take its place."""
        assert index >= self.start
        self._entries[index - self.start :] = entries

    def compact(self, index: int, term: int) -> None:
        """Forget everything up to `index`. If we have the entry at `index`, what comes behind it stays."""
        self._entries = list(self.after(index)) if self.term(index) == term else []
        self.start, self.start_term = index, term
```
:::

:::solution src/hearthring/machine.py
```python
"""What the log is for: a dictionary. Every server applies the same commands in the same order."""

from typing import Any

from hearthring.messages import Command


class Machine:
    def __init__(self, state: dict[str, Any] | None = None) -> None:
        state = state or {"data": {}, "last": {}}
        self.data: dict[str, str | None] = dict(state["data"])
        # The last command of each client, and its result. So a command that comes twice isn't done twice.
        self._last: dict[str, tuple[int, str | None]] = {c: (seq, value) for c, (seq, value) in state["last"].items()}

    def apply(self, command: Command) -> str | None:
        seq, value = self._last.get(command.client, (0, None))
        if command.seq <= seq:
            return value
        match command.op:
            case "put":
                self.data[command.key] = command.value
                value = None
            case "cas":
                same = self.data.get(command.key) == command.expected
                if same:
                    self.data[command.key] = command.value
                value = "yes" if same else "no"
            case _:
                value = self.data.get(command.key)
        self._last[command.client] = command.seq, value
        return value

    def state(self) -> dict[str, Any]:
        return {"data": dict(self.data), "last": {c: list(v) for c, v in self._last.items()}}
```
:::

:::solution src/hearthring/messages.py
```python
"""Everything that is said between clients and servers. Plain values that don't know how they travel."""

import json
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class Command:
    """What a client wants. The pair of client and seq is the same if the client asks again."""

    client: str
    seq: int
    op: str  # get, put, or cas: put, but only if the value is what I expect
    key: str
    value: str | None = None
    expected: str | None = None


@dataclass(frozen=True, slots=True)
class Reply:
    client: str
    seq: int
    ok: bool  # False: ask somebody else, `leader` if it's known
    value: str | None = None  # for get: the value. For cas: "yes" or "no"
    leader: int | None = None


@dataclass(frozen=True, slots=True)
class Entry:
    """A line in the log. The term says which leader wrote it. A new leader begins with one that has no command."""

    term: int
    command: Command | None = None


@dataclass(frozen=True, slots=True)
class Snapshot:
    """The state after all entries up to `index`, so that they can be thrown away."""

    index: int = 0
    term: int = 0
    data: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class AskVote:
    term: int
    last_index: int
    last_term: int
    trial: bool = False  # only asking whether an election would make sense


@dataclass(frozen=True, slots=True)
class Vote:
    term: int
    granted: bool
    trial: bool = False


@dataclass(frozen=True, slots=True)
class Append:
    """New entries, and also the sign that the leader is alive."""

    term: int
    prev_index: int  # what comes right before the new entries
    prev_term: int
    entries: tuple[Entry, ...]
    commit: int
    round: int


@dataclass(frozen=True, slots=True)
class Install:
    term: int
    snapshot: Snapshot
    round: int


@dataclass(frozen=True, slots=True)
class Appended:
    """The answer to Append and Install."""

    term: int
    ok: bool
    index: int  # ok: we agree up to here. Not ok: try again from here
    round: int


type Message = AskVote | Vote | Append | Install | Appended | Command | Reply

KINDS = {kind.__name__: kind for kind in (AskVote, Vote, Append, Install, Appended, Command, Reply)}


def encode(message: Message) -> bytes:
    return json.dumps({"kind": type(message).__name__, **asdict(message)}, separators=(",", ":")).encode()


def decode(data: bytes) -> Message:
    fields = json.loads(data)
    kind = fields.pop("kind")
    if kind == "Append":
        fields["entries"] = tuple(entry_from(e) for e in fields["entries"])
    elif kind == "Install":
        fields["snapshot"] = Snapshot(**fields["snapshot"])
    message: Message = KINDS[kind](**fields)
    return message


def entry_from(fields: dict[str, Any]) -> Entry:
    command = fields["command"]
    return Entry(fields["term"], Command(**command) if command else None)
```
:::

:::solution src/hearthring/node.py
```python
"""One server, as a function of what happens to it. No network, no disk, no clock, no threads.

Three things can happen: time passes (tick), a message arrives (receive), or a client wants something (request).
Each returns Effects: what to save, and what to send afterwards. The order matters: a server may only say
what it will still know after a crash.
"""

import random
from collections.abc import Sequence
from dataclasses import dataclass, field

from hearthring.log import Log
from hearthring.machine import Machine
from hearthring.messages import (
    Append,
    Appended,
    AskVote,
    Command,
    Entry,
    Install,
    Message,
    Reply,
    Snapshot,
    Vote,
)  # fmt: skip

HEARTBEAT = 0.05
PATIENCE = 0.3  # a follower waits this long for its leader, up to twice as long
FOLLOWER, TRIAL, CANDIDATE, LEADER = "follower", "trial", "candidate", "leader"


@dataclass(frozen=True)
class Save:
    """What has changed: the term and the vote, and the log behind `after`. With a snapshot, it's all new."""

    term: int
    vote: int | None
    after: int
    entries: tuple[Entry, ...]
    snapshot: Snapshot | None = None


@dataclass
class Saved:
    """What a server knows when it starts."""

    term: int = 0
    vote: int | None = None
    snapshot: Snapshot = field(default_factory=Snapshot)
    entries: list[Entry] = field(default_factory=list)


@dataclass
class Effects:
    save: Save | None = None  # first save this, and wait until it's safe
    sends: list[tuple[int, Message]] = field(default_factory=list)
    replies: list[Reply] = field(default_factory=list)


@dataclass
class Peer:
    """What a leader knows about another server."""

    next: int  # the entry to send next
    match: int = 0  # up to here, its log is the same as ours
    waiting: bool = False  # for an answer
    round_sent: int = 0  # each message has a higher number than the one before
    round: int = 0  # the highest one that was answered
    heard: float = 0.0


class Node:
    def __init__(
        self,
        id: int,
        servers: Sequence[int],
        saved: Saved,
        rng: random.Random,
        now: float,
        compact: int = 1000,  # so many entries may gather before there's a snapshot
        batch: int = 100,  # the most entries in one message
    ) -> None:
        self.id = id
        self.others = [s for s in servers if s != id]
        self.majority = len(servers) // 2 + 1
        self.term, self.vote = saved.term, saved.vote
        self.log = Log(saved.snapshot.index, saved.snapshot.term, saved.entries)
        self.snapshot = saved.snapshot
        self.machine = Machine(saved.snapshot.data or None)
        self.commit = self.applied = saved.snapshot.index
        self.role = FOLLOWER
        self.leader: int | None = None
        self._rng = rng
        self._now = now
        self._compact, self._batch = compact, batch
        self._votes: set[int] = set()
        self._peers: dict[int, Peer] = {}
        self._round = 0
        self._first = 0  # the first entry of our own term, when we're the leader
        self._waiting: dict[int, Command] = {}  # the clients that wait for an entry
        self._reads: list[tuple[int, int, Command]] = []  # they need an answer to this round, and this entry
        self._heard = -PATIENCE  # when we last heard from a leader
        self._effects = Effects()
        self._was = (self.term, self.vote)
        self._changed_after: int | None = None
        self._new_snapshot = False
        self._wait_for_leader()

    # What can happen

    def tick(self, now: float) -> Effects:
        self._now = now
        if now >= self.deadline:
            if self.role == LEADER:
                self._keep_leading()
            else:
                self._campaign(TRIAL)
        return self._finish()

    def request(self, now: float, command: Command) -> Effects:
        self._now = now
        if self.role != LEADER:
            self._refuse(command)
        elif command.op == "get":
            # We may have lost our place without knowing it. So first ask the others if we're still the leader.
            self._reads.append((self._round + 1, max(self.commit, self._first), command))
            self._broadcast()
        else:
            self._append(Entry(self.term, command))
            self._waiting[self.log.last] = command
        return self._finish()

    def receive(self, now: float, sender: int, message: Message) -> Effects:
        self._now = now
        if isinstance(message, (Command, Reply)):
            raise TypeError(f"{message} isn't for servers")
        match message:
            case AskVote(trial=True) | Vote(trial=True, granted=True):
                pass  # its term is only a plan
            case _ if message.term > self.term:
                self._follow(message.term)
        match message:
            case AskVote():
                self._on_ask_vote(sender, message)
            case Vote():
                self._on_vote(sender, message)
            case Append() | Install():
                self._on_news(sender, message)
            case Appended():
                self._on_appended(sender, message)
        return self._finish()

    # Elections

    def _wait_for_leader(self) -> None:
        self.deadline = self._now + PATIENCE * self._rng.uniform(1, 2)

    def _follow(self, term: int, leader: int | None = None) -> None:
        if self.role == LEADER:
            self._wait_for_leader()
        if term > self.term:
            self.term, self.vote = term, None
        self.role, self.leader = FOLLOWER, leader
        for command in [*self._waiting.values(), *(command for _, _, command in self._reads)]:
            self._refuse(command)  # it may still happen. The client asks again, with the same number
        self._waiting.clear()
        self._reads.clear()

    def _campaign(self, role: str) -> None:
        """First a trial, which changes nothing. Only with a majority behind us, a real election in a new term."""
        self.role, self.leader = role, None
        if role == CANDIDATE:
            self.term, self.vote = self.term + 1, self.id
        self._votes = {self.id}
        self._wait_for_leader()
        term = self.term + (role == TRIAL)
        for other in self.others:
            self._send(other, AskVote(term, self.log.last, self.log.last_term, role == TRIAL))
        self._count_votes()

    def _on_ask_vote(self, sender: int, ask: AskVote) -> None:
        up_to_date = (ask.last_term, ask.last_index) >= (self.log.last_term, self.log.last)
        if ask.trial:
            leader_is_fine = self.role == LEADER or self._now - self._heard < PATIENCE
            granted = ask.term > self.term and up_to_date and not leader_is_fine
            self._send(sender, Vote(ask.term if granted else self.term, granted, trial=True))
            return
        granted = ask.term == self.term and self.vote in (None, sender) and up_to_date
        if granted:
            self.vote = sender
            self._wait_for_leader()
        self._send(sender, Vote(self.term, granted))

    def _on_vote(self, sender: int, vote: Vote) -> None:
        wanted = (TRIAL, self.term + 1) if vote.trial else (CANDIDATE, self.term)
        if vote.granted and (self.role, vote.term) == wanted:
            self._votes.add(sender)
            self._count_votes()

    def _count_votes(self) -> None:
        if len(self._votes) >= self.majority:
            if self.role == TRIAL:
                self._campaign(CANDIDATE)
            else:
                self._lead()

    # Leading

    def _lead(self) -> None:
        self.role, self.leader = LEADER, self.id
        self._peers = {other: Peer(self.log.last + 1, heard=self._now) for other in self.others}
        self._append(Entry(self.term))
        self._first = self.log.last
        self.deadline = self._now + HEARTBEAT

    def _keep_leading(self) -> None:
        self.deadline = self._now + HEARTBEAT
        heard = sum(self._now - peer.heard < 2 * PATIENCE for peer in self._peers.values())
        if heard + 1 < self.majority:
            self._follow(self.term)  # we're cut off, and somebody else may be leading by now
            return
        for peer in self._peers.values():
            peer.waiting = False  # whatever was on its way is taken for lost
        self._broadcast()

    def _append(self, entry: Entry) -> None:
        self._replace_log(self.log.last, [entry])
        for other, peer in self._peers.items():
            if not peer.waiting:
                self._update(other, peer)
        self._advance()

    def _broadcast(self) -> None:
        for other, peer in self._peers.items():
            self._update(other, peer)
        self._answer_reads()

    def _update(self, other: int, peer: Peer) -> None:
        """Send what this server is missing. If that's nothing, it's a sign of life."""
        self._round += 1
        peer.waiting, peer.round_sent = True, self._round
        before = self.log.term(peer.next - 1)
        if before is None:  # these entries are only in the snapshot now
            self._send(other, Install(self.term, self.snapshot, self._round))
            return
        entries = self.log.after(peer.next - 1, self._batch)
        self._send(other, Append(self.term, peer.next - 1, before, entries, self.commit, self._round))

    def _on_appended(self, sender: int, answer: Appended) -> None:
        if self.role != LEADER or answer.term != self.term:
            return
        peer = self._peers[sender]
        peer.heard = self._now
        peer.round = max(peer.round, answer.round)
        if answer.ok:
            peer.match = max(peer.match, answer.index)  # answers can overtake each other
            peer.next = max(peer.next, peer.match + 1)
            self._advance()
        else:
            peer.next = max(peer.match + 1, min(peer.next - 1, answer.index))
        if answer.round == peer.round_sent:  # and not an older one, or the same again: each double would breed more
            peer.waiting = False
            if peer.next <= self.log.last:
                self._update(sender, peer)
        self._answer_reads()

    def _advance(self) -> None:
        """An entry is safe when a majority has it, and when it's from our own term."""
        matches = sorted([self.log.last, *(peer.match for peer in self._peers.values())], reverse=True)
        safe = matches[self.majority - 1]
        if safe > self.commit and self.log.term(safe) == self.term:
            self.commit = safe
            self._apply()

    def _answer_reads(self) -> None:
        if not self._reads:
            return
        rounds = sorted([self._round, *(peer.round for peer in self._peers.values())], reverse=True)
        confirmed = rounds[self.majority - 1]
        for read in list(self._reads):
            round, index, command = read
            if round <= confirmed and index <= self.applied:
                self._reads.remove(read)
                self._reply(command, self.machine.data.get(command.key))

    # Following

    def _on_news(self, sender: int, news: Append | Install) -> None:
        if news.term < self.term:
            self._send(sender, Appended(self.term, False, 0, news.round))
            return
        self._follow(self.term, leader=sender)
        self._heard = self._now
        self._wait_for_leader()
        if isinstance(news, Install):
            if news.snapshot.index > self.commit:
                self._install(news.snapshot)
            ok, index = True, news.snapshot.index
        else:
            ok, index = self._take(news)
        self._send(sender, Appended(self.term, ok, index, news.round))

    def _take(self, news: Append) -> tuple[bool, int]:
        prev, entries = news.prev_index, news.entries
        if prev < self.log.start:  # we have the first ones in our snapshot
            entries = entries[self.log.start - prev :]
            prev = self.log.start
        elif self.log.term(prev) != news.prev_term:
            return False, self._where_it_split(prev)
        for i, entry in enumerate(entries, prev + 1):
            if self.log.term(i) != entry.term:  # from here on it's different. If nothing is, nothing is cut off
                self._replace_log(i - 1, entries[i - prev - 1 :])
                break
        index = news.prev_index + len(news.entries)
        if min(news.commit, index) > self.commit:
            self.commit = min(news.commit, index)
            self._apply()
        return True, index

    def _where_it_split(self, prev: int) -> int:
        """The leader's entry before the new ones isn't in our log. Go back one term, and not one entry."""
        if prev > self.log.last:
            return self.log.last + 1
        term = self.log.term(prev)
        while prev > self.commit + 1 and self.log.term(prev - 1) == term:
            prev -= 1
        return prev

    def _install(self, snapshot: Snapshot) -> None:
        self.log.compact(snapshot.index, snapshot.term)
        self.machine = Machine(snapshot.data)
        self.commit = self.applied = snapshot.index
        self.snapshot, self._new_snapshot = snapshot, True

    # Both

    def _replace_log(self, after: int, entries: Sequence[Entry]) -> None:
        assert after >= self.commit, "what is committed never changes"
        self.log.replace_after(after, entries)
        self._changed_after = after if self._changed_after is None else min(after, self._changed_after)

    def _apply(self) -> None:
        while self.applied < self.commit:
            self.applied += 1
            command = self.log.entry(self.applied).command
            value = self.machine.apply(command) if command else None
            waiting = self._waiting.pop(self.applied, None)
            if waiting:
                self._reply(waiting, value)
        if self.applied - self.log.start >= self._compact:
            term = self.log.term(self.applied)
            assert term is not None
            self.snapshot, self._new_snapshot = Snapshot(self.applied, term, self.machine.state()), True
            self.log.compact(self.applied, term)

    def _send(self, to: int, message: Message) -> None:
        self._effects.sends.append((to, message))

    def _reply(self, command: Command, value: str | None) -> None:
        self._effects.replies.append(Reply(command.client, command.seq, True, value, self.id))

    def _refuse(self, command: Command) -> None:
        self._effects.replies.append(Reply(command.client, command.seq, False, leader=self.leader))

    def _finish(self) -> Effects:
        effects, self._effects = self._effects, Effects()
        after = self._changed_after
        if self._new_snapshot or after is not None or self._was != (self.term, self.vote):
            if self._new_snapshot:
                after = self.log.start
            elif after is None:
                after = self.log.last
            snapshot = self.snapshot if self._new_snapshot else None
            effects.save = Save(self.term, self.vote, after, self.log.after(after), snapshot)
        self._was, self._changed_after, self._new_snapshot = (self.term, self.vote), None, False
        return effects
```
:::

:::solution src/hearthring/sim.py
```python
"""A world in which everything goes wrong, and which can be repeated exactly. The seed decides about all of it."""

import heapq
import random
from collections.abc import Callable
from dataclasses import dataclass, field, replace

from hearthring.check import Operation, explain
from hearthring.messages import Command, Entry, Message, Reply, decode, encode
from hearthring.node import LEADER, Effects, Node
from hearthring.store import Store


class Broken(AssertionError):
    """A promise wasn't kept."""


class SimFile:
    """A file in memory. If the crash comes during a write, only a part of it has arrived."""

    def __init__(self) -> None:
        self.data = b""
        self.crash_at: float | None = None  # how much of the next write arrives

    def read(self) -> bytes:
        return self.data

    def append(self, data: bytes) -> None:
        if self.crash_at is not None:
            self.data += data[: int(len(data) * self.crash_at)]
            raise Crash
        self.data += data

    def replace(self, data: bytes) -> None:
        if self.crash_at is not None:
            if self.crash_at > 0.5:  # the new name was there already, or not yet
                self.data = data
            raise Crash
        self.data = data


class Crash(Exception):
    pass


@dataclass
class Trouble:
    """How bad this world is."""

    drop: float = 0.05
    twice: float = 0.05
    slow: float = 0.05  # these messages take up to a second
    crash: float = 0.0005  # at each save, during it or right after it
    back: float = 3.0  # a crashed server is back after this time at the latest
    every: float = 1.0  # seconds between two disasters
    compact: int = 40  # entries before a snapshot
    batch: int = 100  # entries in a message


CALM = Trouble(drop=0, twice=0, slow=0, crash=0, every=0)


@dataclass
class Host:
    """A machine. The file stays when the node is gone."""

    file: SimFile = field(default_factory=SimFile)
    node: Node | None = None
    lives: int = 0


class World:
    def __init__(self, seed: int, servers: int = 5, trouble: Trouble | None = None) -> None:
        self.rng = random.Random(seed)
        self.now = 0.0
        self.trouble = trouble or Trouble()
        self.history: list[Operation] = []
        self.log: list[str] = []
        self.sent = self.crashes = 0
        self.cut: set[tuple[int, int]] = set()  # from, to: these messages don't arrive
        self.hosts = {i: Host() for i in range(1, servers + 1)}
        self._sizes = self.trouble.compact, self.trouble.batch
        self._events: list[tuple[float, int, Callable[[], None]]] = []
        self._count = 0
        self._clients: dict[str, Client] = {}
        self._leaders: dict[int, int] = {}  # who has led in each term
        self._truth: dict[int, Entry] = {}  # what was committed, as the first server saw it
        self._states: dict[int, object] = {}  # and the state in each snapshot
        self._checked: dict[tuple[int, int], int] = {}
        for id in self.hosts:
            self.start(id)
        if self.trouble.every:
            self.after(self.trouble.every, self._disaster)

    # Time

    def after(self, delay: float, what: Callable[[], None]) -> None:
        self._count += 1
        heapq.heappush(self._events, (self.now + delay, self._count, what))

    def run(self, seconds: float, until: Callable[[], bool] = lambda: False) -> bool:
        """Play. Time jumps from one event to the next, so an hour takes as long as there are things to do."""
        end = self.now + seconds
        while self._events and self._events[0][0] <= end:
            self.now, _, what = heapq.heappop(self._events)
            what()
            if until():
                return True
        self.now = end
        return until()

    def note(self, text: str) -> None:
        self.log.append(f"{self.now:8.3f}  {text}")

    # Servers

    def start(self, id: int) -> None:
        host = self.hosts[id]
        host.lives += 1
        host.file.crash_at = None
        saved = Store(host.file).load()
        host.node = Node(id, list(self.hosts), saved, self.rng, self.now, *self._sizes)
        self._checked[id, host.lives] = host.node.applied
        self._wake(id)

    def crash(self, id: int) -> None:
        if self.hosts[id].node:
            self.crashes += 1
            self.hosts[id].node = None
            self.note(f"server {id} crashes")
            self.after(self.rng.uniform(0, self.trouble.back), lambda: self._restart(id))

    def _restart(self, id: int) -> None:
        self.note(f"server {id} is back")
        self.start(id)

    def _wake(self, id: int) -> None:
        host = self.hosts[id]
        node, life = host.node, host.lives
        assert node
        deadline = node.deadline

        def ring() -> None:
            if host.lives == life and host.node and host.node.deadline == deadline:
                self.act(id, lambda node: node.tick(self.now))

        self.after(max(0.0, deadline - self.now), ring)

    def act(self, id: int, what: Callable[[Node], Effects]) -> None:
        """Let something happen to a server. First save, then send, as the real server does it."""
        host = self.hosts[id]
        node = host.node
        if node is None:
            return
        deadline, was_leader = node.deadline, node.role == LEADER
        effects = what(node)
        if effects.save:
            if self.rng.random() < self.trouble.crash:
                host.file.crash_at = self.rng.random()
            try:
                Store(host.file).save(effects.save)
            except Crash:
                self.crash(id)
                return
        if node.role == LEADER and not was_leader:
            self.note(f"server {id} leads in term {node.term}")
        self._check(id, node)
        for to, message in effects.sends:
            self.send(id, to, message)
        for reply in effects.replies:
            self.after(self._delay(), lambda reply=reply: self._clients[reply.client].hear(reply))  # type: ignore[misc]
        if effects.save and self.rng.random() < self.trouble.crash:
            self.crash(id)
        elif node.deadline != deadline:
            self._wake(id)

    # The network

    def _delay(self) -> float:
        if self.rng.random() < self.trouble.slow:
            return self.rng.uniform(0, 1)
        return self.rng.uniform(0.001, 0.02)

    def send(self, sender: int, to: int, message: Message) -> None:
        self.sent += 1
        data = encode(message)
        if (sender, to) in self.cut or self.rng.random() < self.trouble.drop:
            return
        for _ in range(1 + (self.rng.random() < self.trouble.twice)):
            self.after(self._delay(), lambda: self._arrive(sender, to, data))

    def _arrive(self, sender: int, to: int, data: bytes) -> None:
        if (sender, to) not in self.cut:
            self.act(to, lambda node: node.receive(self.now, sender, decode(data)))

    # Disasters

    def _disaster(self) -> None:
        if not self.trouble.every:
            return  # it has become calm since this one was planned
        ids = list(self.hosts)
        leader = next((i for i, h in self.hosts.items() if h.node and h.node.role == LEADER), self.rng.choice(ids))
        match self.rng.randrange(6):
            case 0:
                self.crash(leader)
            case 1:
                for id in self.rng.sample(ids, self.rng.randrange(1, len(ids) + 1)):
                    self.crash(id)
            case 2:
                self.split({leader})
            case 3:
                self.split(set(self.rng.sample(ids, len(ids) // 2)))
            case 4:  # it can send, but it hears nothing
                self.cut = {(other, leader) for other in ids if other != leader}
                self.note(f"server {leader} hears nothing")
            case _:
                self.heal()
        self.after(self.trouble.every * self.rng.uniform(0.2, 2), self._disaster)

    def split(self, some: set[int]) -> None:
        self.cut = {(a, b) for a in self.hosts for b in self.hosts if (a in some) != (b in some)}
        self.note(f"the network splits: {sorted(some)} and {sorted(set(self.hosts) - some)}")

    def heal(self) -> None:
        if self.cut:
            self.cut = set()
            self.note("the network is whole")

    def calm_down(self) -> None:
        """No more trouble from here on."""
        self.heal()
        self.trouble = CALM

    # Promises that have to hold at every moment

    def _check(self, id: int, node: Node) -> None:
        if node.role == LEADER and self._leaders.setdefault(node.term, id) != id:
            raise Broken(f"servers {self._leaders[node.term]} and {id} both lead in term {node.term}")
        life = id, self.hosts[id].lives
        for index in range(max(self._checked[life], node.log.start) + 1, node.commit + 1):
            entry = node.log.entry(index)
            if self._truth.setdefault(index, entry) != entry:
                raise Broken(f"entry {index} is {self._truth[index]}, but server {id} has {entry}")
        self._checked[life] = node.commit
        if self._states.setdefault(node.snapshot.index, node.snapshot.data) != node.snapshot.data:
            raise Broken(f"server {id} has another state after entry {node.snapshot.index}")

    # Clients

    def add_clients(self, n: int, operations: int, keys: str = "xyz") -> None:
        for i in range(1, n + 1):
            Client(self, f"c{i}", operations, keys)

    def finished(self) -> bool:
        return all(client.left == 0 and client.asking is None for client in self._clients.values())


class Client:
    """Does one thing after the other, and asks again until there's an answer. Sometimes it gives up."""

    def __init__(self, world: World, name: str, operations: int, keys: str) -> None:
        self.world, self.name, self.left, self.keys = world, name, operations, keys
        self.seq = 0
        self.asking: Command | None = None
        self.operation: Operation | None = None
        self.tries = 0
        self.known: dict[str, str | None] = {}
        world._clients[name] = self
        world.after(world.rng.random(), self.next)

    def next(self) -> None:
        rng = self.world.rng
        if self.left == 0:
            return
        self.left -= 1
        self.seq += 1
        self.tries = 0
        key, op = rng.choice(self.keys), rng.choice(["get", "get", "put", "cas"])
        value = f"{self.name}-{self.seq}" if op != "get" else None
        expected = self.known.get(key) if op == "cas" else None
        self.asking = Command(self.name, self.seq, op, key, value, expected)
        self.operation = Operation(self.name, op, key, value, expected, self.world.now)
        self.ask(rng.choice(list(self.world.hosts)))

    def ask(self, server: int) -> None:
        world, command, attempt = self.world, self.asking, self.tries
        assert command
        self.tries += 1
        if world.rng.random() >= world.trouble.drop:
            world.after(world._delay(), lambda: world.act(server, lambda node: node.request(world.now, command)))

        def give_up_or_ask_again() -> None:
            if self.asking is command and self.tries == attempt + 1:
                self.again(None)

        world.after(0.5, give_up_or_ask_again)

    def again(self, leader: int | None) -> None:
        if self.tries > 30 and self.world.trouble.every:
            self.done(None)  # nobody will ever know if it has happened
        else:
            self.ask(leader or self.world.rng.choice(list(self.world.hosts)))

    def hear(self, reply: Reply) -> None:
        if self.asking is None or reply.seq != self.asking.seq:
            return  # an answer to an older question
        if reply.ok:
            self.done(reply)
        else:
            attempt, command = self.tries, self.asking

            def later() -> None:
                if self.asking is command and self.tries == attempt:
                    self.again(reply.leader)

            self.world.after(0.05, later)

    def done(self, reply: Reply | None) -> None:
        assert self.operation
        op = self.operation
        if reply:
            op = replace(op, end=self.world.now, answer=reply.value)
            if op.op == "get":
                self.known[op.key] = reply.value
            elif op.op == "put":
                self.known[op.key] = op.value
        self.world.history.append(op)
        self.asking = self.operation = None
        self.world.after(self.world.rng.uniform(0, 0.1), self.next)


def play(seed: int, seconds: float = 30, clients: int = 5, operations: int = 40, **options: object) -> World:
    """One world from its beginning to its end. Raises Broken if anything isn't as promised."""
    world = World(seed, **options)  # type: ignore[arg-type]
    world.add_clients(clients, operations)
    world.run(seconds, world.finished)
    world.calm_down()
    if not world.run(60, world.finished):
        raise Broken("60 seconds after the last disaster, there are still questions without an answer")
    problem = explain(world.history)
    if problem:
        raise Broken(f"nobody could have seen this on a single machine:\n{problem}")
    return world
```
:::

:::solution tests/test_store.py
```python
from pathlib import Path

from hearthring.messages import Append, Command, Entry, Install, Snapshot, decode, encode
from hearthring.node import Save, Saved
from hearthring.sim import SimFile
from hearthring.store import RealFile, Store

A, B, C = (Entry(1, Command("c", i, "put", "x", f"line\n{i}")) for i in range(1, 4))
STEPS = [
    (Save(1, 2, 0, ()), Saved(1, 2)),
    (Save(1, 2, 0, (A, B)), Saved(1, 2, entries=[A, B])),
    (Save(2, None, 1, (C,)), Saved(2, None, entries=[A, C])),  # B was replaced
    (Save(2, 1, 2, (B,), Snapshot(2, 2, {"data": {}})), Saved(2, 1, Snapshot(2, 2, {"data": {}}), [B])),
    (Save(3, None, 3, (C,)), Saved(3, None, Snapshot(2, 2, {"data": {}}), [B, C])),
]


def test_what_was_saved_comes_back(tmp_path: Path):
    for save, expected in STEPS:
        Store(RealFile(tmp_path / "1.log")).save(save)
        assert Store(RealFile(tmp_path / "1.log")).load() == expected


def test_several_at_once_are_the_same_as_one_by_one():
    file = SimFile()
    Store(file).save(*[save for save, _ in STEPS])
    assert Store(file).load() == STEPS[-1][1]


def test_a_crash_at_any_byte_leaves_the_state_before():
    file = SimFile()
    for (first, _), (save, expected) in zip([(None, None), *STEPS], STEPS, strict=False):
        del first
        before, state = file.data, Store(file).load()
        Store(file).save(save)
        after = file.data
        if after.startswith(before):
            for cut in range(len(before), len(after)):
                file.data = after[:cut]
                assert Store(file).load() == state
                assert file.data == before  # and the broken end is gone, so that the next line starts well
        file.data = after
        assert Store(file).load() == expected


def test_messages_survive_the_trip():
    for message in [Append(3, 7, 2, (A, Entry(3)), 6, 12), Install(3, Snapshot(5, 2, {"data": {"x": None}}), 1)]:
        assert decode(encode(message)) == message
```
:::

:::solution tests/test_sim.py
```python
import ast
from pathlib import Path

import pytest

from hearthring import sim
from hearthring.node import LEADER
from hearthring.sim import CALM, Trouble, World, play


@pytest.mark.parametrize("seed", range(80))
def test_no_promise_is_broken(seed):
    world = play(seed)
    assert len(world.history) == 200
    assert sum(op.answer is not None or op.op == "put" for op in world.history) > 50


@pytest.mark.parametrize("seed", range(20))
def test_servers_that_crash_all_the_time_and_are_back_at_once(seed):
    play(seed, trouble=Trouble(crash=0.05, back=0.01, every=0.3))


def test_the_same_seed_gives_the_same_world():
    a, b = play(3), play(3)
    assert (a.log, a.history, a.sent) == (b.log, b.history, b.sent)
    assert play(4).log != a.log


def test_a_calm_world_has_one_election_and_quick_answers():
    world = World(1, 5, CALM)
    world.add_clients(5, 50)
    assert world.run(60, world.finished)
    assert len([line for line in world.log if "leads" in line]) == 1
    after_the_election = sorted(op.end - op.start for op in world.history if op.start > 2)
    assert after_the_election[len(after_the_election) // 2] < 0.2


def test_a_minority_cannot_do_anything_and_a_majority_can():
    world = World(1, 5, CALM)
    world.run(2)
    leader = next(id for id, host in world.hosts.items() if host.node and host.node.role == LEADER)
    world.split({leader, leader % 5 + 1})
    world.run(3)
    leaders = {id: host.node.term for id, host in world.hosts.items() if host.node and host.node.role == LEADER}
    assert len(leaders) == 1  # the old one has noticed that it's alone
    assert leader not in leaders


def test_who_was_away_gets_a_snapshot():
    world = World(1, 3, CALM)
    world.trouble.compact = 20
    world._sizes = 20, 100
    world.run(2)
    away = next(id for id, host in world.hosts.items() if host.node and host.node.role != LEADER)
    world.split({away})
    world.add_clients(3, 40)
    assert world.run(60, world.finished)
    world.heal()
    world.run(2)
    states = [host.node.machine.state() for host in world.hosts.values() if host.node]
    assert states[0] == states[1] == states[2]


def test_the_node_knows_nothing_of_the_world_outside():
    """No clock, no network, no disk. Otherwise the simulation wouldn't show what really happens."""
    allowed = {"node": {"random"}, "log": set(), "machine": set(), "messages": {"json"}}
    harmless = {"collections.abc", "dataclasses", "typing", "random"}
    for name, special in allowed.items():
        tree = ast.parse(Path(sim.__file__).with_name(f"{name}.py").read_text())
        imports = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
        imports |= {alias.name for n in ast.walk(tree) if isinstance(n, ast.Import) for alias in n.names}
        assert {i for i in imports if not i.startswith("hearthring.")} <= harmless | special
```
:::

## Self-check

> [!CHECK]
> - Why can a broken line only be the last one, and why does nobody miss it?
> - In which order do you replace a file safely?
> - What belongs in a snapshot besides the data?
> - Why must a server with an empty disk not come back under its old number?

## Checkpoint

The node, the log and the store are done, and they've never seen a real network. Next: [F4.6: Real machines](/tracks/python-full-scale/f4-6-real-machines).
