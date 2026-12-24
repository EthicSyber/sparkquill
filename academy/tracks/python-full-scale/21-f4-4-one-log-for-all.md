---
title: "F4.4: One log for all"
group: "Level 4: Expert (hearthring)"
summary: Five servers write the same list in the same order, a yes that survives the leader's death, and reads that are never out of date.
decks: [python]
labs: [python-data-drills]
tags: [python]
---
## What you'll build

The store itself. The strict judge from F4.2 looks at 60,000 operations, in worlds with thousands of crashes:

```text
$ hearthring simulate 300 --first 700
...
300 worlds, 60000 operations, 4888 crashes, no promise broken (9 s)
```

The plan from F4.1 broke in every world. This one breaks in none that we've found.

## What you'll learn

- Why servers should agree on a list, and not on data
- One small check that keeps five logs the same
- When a yes is safe, and the exception that everybody forgets
- Who may become the leader, and who mustn't
- Doing a repeated command only once
- Why even a **read** has to ask the others

## Step 1: agree on a list

Copying data around has a problem: it doesn't say what came first. So the servers agree on something simpler, a **log**: a numbered list of commands. Entry 1, entry 2, and so on.

If all servers have the same list, and each one carries out the commands from the top, they all end up with the same data. The data itself never has to be compared:

```python
"""What the log is for: a dictionary. Every server applies the same commands in the same order."""

from hearthring.messages import Command


class Machine:
    def __init__(self) -> None:
        self.data: dict[str, str | None] = {}
        # The last command of each client, and its result. So a command that comes twice isn't done twice.
        self._last: dict[str, tuple[int, str | None]] = {}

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
```

This machine must be predictable. No clock, no random numbers, nothing that could differ from server to server. (We'll come to `_last` in step 5.)

You've met this idea in F3.3. There, a log helped one database to survive a power cut. Now the same log keeps five machines together. Many large systems are, at their heart, a log.

## Step 2: how the logs stay the same

Only the leader adds entries. It sends new ones to the others in an `Append`, along with **the number and the term of the entry right before them**. The follower looks into its own log. If it has the same entry there, it takes the new ones. If not, it says no:

```python
def _take(self, news: Append) -> tuple[bool, int]:
    prev, entries = news.prev_index, news.entries
    if self.log.term(prev) != news.prev_term:
        return False, self._where_it_split(prev)
    for i, entry in enumerate(entries, prev + 1):
        if self.log.term(i) != entry.term:  # from here on it's different. If nothing is, nothing is cut off
            self._replace_log(i - 1, entries[i - prev - 1 :])
            break
    index = prev + len(entries)
    if min(news.commit, index) > self.commit:
        self.commit = min(news.commit, index)
        self._apply()
    return True, index
```

This little check does a lot. If the entry before matches, then so does the one before that, because it was checked in the same way when it came in. So **if two logs have the same term at the same number, everything before it is the same too.**

After a no, the leader goes back and tries earlier entries, until the two logs fit. From there on, the follower's log is overwritten:

```text
number     1  2  3  4  5  6
leader     1  1  2  4  4  4   terms
follower   1  1  2  3  3
                    ^ from here on
```

The follower had two entries from a leader of term 3, which died before anybody else had them. Nobody ever got a yes for these. So they may go.

Look at the loop once more: the log is cut **only where an entry really differs.** An old message that arrives late might bring entries 1 to 3 again. Who cuts the log after the last entry of each message then throws away 4 to 6, for which a client may have a yes. We plant this bug at the end of the level. It's the easiest one to write.

## Step 3: when is it safe?

An entry is safe, or **committed**, when a majority has it on their disks. Only then does the leader carry it out and say yes. The followers learn about it with the next `Append`.

```python
def _advance(self) -> None:
    """An entry is safe when a majority has it, and when it's from our own term."""
    matches = sorted([self.log.last, *(peer.match for peer in self._peers.values())], reverse=True)
    safe = matches[self.majority - 1]
    if safe > self.commit and self.log.term(safe) == self.term:
        self.commit = safe
        self._apply()
```

`matches` holds how far each log is known to be the same. Sorted from high to low, the third of five is what at least three have.

Then there's the second condition: `self.log.term(safe) == self.term`. It says that a leader only counts entries **of its own term**. Why? Follow this story of five servers. Each row is a log, and each number a term:

```text
      then     later    and then
S1    1 2      1 2 4    1 3
S2    1 2      1 2      1 3
S3    1        1 2      1 3
S4    1        1        1 3
S5    1        1 3      1 3
```

S1 led in term 2, and S2 got its entry. S1 crashed, S5 led in term 3 and wrote an entry that nobody else got. Then S1 leads again, in term 4, and sends the old entry to S3. Now three of five have it. Is it safe?

**No.** If S1 crashes now, S5 can win an election. Its last entry is from term 3, and that beats the 2 of the others. And then it overwrites them all. If S1 had said yes for the old entry, that would have been a lie.

But if an entry of S1's **own** term 4 has a majority, S5 can't win any more. Everything before that entry is then safe as well. That's why each new leader begins with an empty entry of its own: it doesn't have to wait for the next client.

## Step 4: who may lead?

A new leader overwrites the logs of the others. So it must have every committed entry itself. This is done with one more condition for a vote. A server votes only for somebody whose log goes at least as far as its own:

```python
def _on_ask_vote(self, sender: int, ask: AskVote) -> None:
    up_to_date = (ask.last_term, ask.last_index) >= (self.log.last_term, self.log.last)
```

First the term of the last entry counts, and then the length. Python compares tuples in just this way.

And it's enough. A committed entry is on three servers. A winner needs three votes. So at least one of its voters has the entry, and that one only votes for a log that has it too. The witness again.

## Step 5: yes, but only once

A client sends a `put`, and the leader crashes after the entry was committed, but before the answer. The client asks the new leader again. Now the command is in the log **twice**.

For a `put` that seems harmless, but it isn't: somebody else may have written in between. And a `cas` that worked the first time says no the second time.

So each command carries the client's name and a number. It stays the same when the client asks again. The machine remembers the last number of each client, and its result. If the number comes again, it gives the old answer and does nothing. That's `_last` in the code above.

Notice **where** this happens: in the machine, and not in the leader. All servers have to agree on what was done, even if there's a new leader every second.

## Step 6: a read isn't free

The leader has all data in memory. So it can answer a `get` at once, can't it? Here's one calm world, step by step:

```text
   0.431  server 4 leads in term 1
   2.035  put door = open: yes
   2.200  the network splits: [4] and [1, 2, 3, 5]
   2.561  server 5 leads in term 2
   2.619  put door = locked: yes, says server 5
   2.627  get door: open, says server 4
```

Server 4 was cut off. It'll notice soon, but it hasn't noticed yet. For a moment, there are two leaders in **different** terms. The old one can't change anything, because it can't get a majority. But it can still tell old stories.

So before it answers, a leader has to know that it's still the leader. Every message to the others has a number, the **round**. For a read, it sends a new round and waits until a majority has answered that one:

```python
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
```

```python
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
```

With this, server 4 gets no answers, gives up, and says at 2.795: "ask somebody else". Nothing is written to a disk for a read, and one round is enough for all reads that are waiting.

There's a second trap in the line with `self._first`. A new leader has all committed entries, but it doesn't know yet **which** of them are committed. If it answers too early, something is missing. So it waits for the first entry of its own term. Without that, seed 12 finds this:

```text
  12.323   12.519  c5     put y = c5-22
  12.527   15.995  c1     get y = None
```

## Step 7: only one at a time

If a follower is slow, the leader shouldn't send it the same entries again and again. So there's at most one unanswered `Append` for each follower, and when the answer comes, the next one goes out with everything that has gathered. After 50 ms without an answer, it's taken for lost.

In an early version of this program, a network that doubles messages caused a storm. Each doubled answer made the leader send another message, which was doubled again. Now only the answer to the **latest** message counts:

```python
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
```

## Break it: ask for less

"Asking a majority for each read is slow. We've never seen a problem without it." So plant that bug: the leader answers reads without waiting for the round.

The simulation needs 35 worlds, and the story it finds is 9 lines long. The bug in step 3, where entries of older terms are counted, **isn't found in 260 worlds.** You know the reason from F4.3. It needs three elections in the right order, with the right crashes in between.

Remember these two. In F4.6, we'll do something about it.

## Practice

**1.** A leader has written an entry, and two of four followers have it on their disks. Then the leader dies, before it could say yes. Is the entry lost?

:::answer
No, it survives. Three of five have it, and so every possible new leader has it. The client got no answer, and it's done all the same. That's exactly the "unknown" from F4.2. The client asks again with the same number, and gets the answer of the first time.
:::

**2.** Add an operation `add` that counts, for example visitors. What do you have to do so that nobody is counted twice?

:::solution One case more
In `Machine.apply`, before `case _`:

```python
case "add":
    value = str(int(self.data.get(command.key) or 0) + int(command.value or 1))
    self.data[command.key] = value
```

Nothing else is needed. The numbers of the clients take care of the rest. Sent with the numbers 1, 2, 2, 2 and 3, it gives the answers 1, 2, 2, 2 and 3. For the judge, `step` needs the same case, and then the clients of the simulation can use it.
:::

**3.** Why can't the machine use `time.time()` to delete old keys?

:::answer
Each server carries out the entry at a different time, and after a restart once more. One server would delete a key, and another wouldn't. If you need time, the leader writes the time **into the entry**. Then all servers use the same one.
:::

## The files

:::solution src/hearthring/log.py
```python
"""The log of one server. The first entry has index 1."""

from collections.abc import Sequence

from hearthring.messages import Entry


class Log:
    def __init__(self, entries: Sequence[Entry] = ()) -> None:
        self._entries = list(entries)

    @property
    def last(self) -> int:
        return len(self._entries)

    @property
    def last_term(self) -> int:
        return self._entries[-1].term if self._entries else 0

    def term(self, index: int) -> int | None:
        """0 in front of the first entry, and None behind the last."""
        if index == 0:
            return 0
        return self._entries[index - 1].term if index <= self.last else None

    def entry(self, index: int) -> Entry:
        assert index > 0
        return self._entries[index - 1]

    def after(self, index: int, most: int | None = None) -> tuple[Entry, ...]:
        return tuple(self._entries[index : None if most is None else index + most])

    def replace_after(self, index: int, entries: Sequence[Entry]) -> None:
        """Everything behind `index` goes, and `entries` take its place."""
        self._entries[index:] = entries
```
:::

:::solution src/hearthring/messages.py
```python
"""Everything that is said between clients and servers. Plain values that don't know how they travel."""

import json
from dataclasses import asdict, dataclass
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
class Appended:
    """The answer to Append."""

    term: int
    ok: bool
    index: int  # ok: we agree up to here. Not ok: try again from here
    round: int


type Message = AskVote | Vote | Append | Appended | Command | Reply

KINDS = {kind.__name__: kind for kind in (AskVote, Vote, Append, Appended, Command, Reply)}


def encode(message: Message) -> bytes:
    return json.dumps({"kind": type(message).__name__, **asdict(message)}, separators=(",", ":")).encode()


def decode(data: bytes) -> Message:
    fields = json.loads(data)
    kind = fields.pop("kind")
    if kind == "Append":
        fields["entries"] = tuple(entry_from(e) for e in fields["entries"])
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
    Message,
    Reply,
    Vote,
)  # fmt: skip

HEARTBEAT = 0.05
PATIENCE = 0.3  # a follower waits this long for its leader, up to twice as long
FOLLOWER, TRIAL, CANDIDATE, LEADER = "follower", "trial", "candidate", "leader"


@dataclass(frozen=True)
class Save:
    """What has changed: the term and the vote, and the log behind `after`."""

    term: int
    vote: int | None
    after: int
    entries: tuple[Entry, ...]


@dataclass
class Saved:
    """What a server knows when it starts."""

    term: int = 0
    vote: int | None = None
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
        batch: int = 100,  # the most entries in one message
    ) -> None:
        self.id = id
        self.others = [s for s in servers if s != id]
        self.majority = len(servers) // 2 + 1
        self.term, self.vote = saved.term, saved.vote
        self.log = Log(saved.entries)
        self.machine = Machine()
        self.commit = self.applied = 0
        self.role = FOLLOWER
        self.leader: int | None = None
        self._rng = rng
        self._now = now
        self._batch = batch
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
            case Append():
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
        assert before is not None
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

    def _on_news(self, sender: int, news: Append) -> None:
        if news.term < self.term:
            self._send(sender, Appended(self.term, False, 0, news.round))
            return
        self._follow(self.term, leader=sender)
        self._heard = self._now
        self._wait_for_leader()
        ok, index = self._take(news)
        self._send(sender, Appended(self.term, ok, index, news.round))

    def _take(self, news: Append) -> tuple[bool, int]:
        prev, entries = news.prev_index, news.entries
        if self.log.term(prev) != news.prev_term:
            return False, self._where_it_split(prev)
        for i, entry in enumerate(entries, prev + 1):
            if self.log.term(i) != entry.term:  # from here on it's different. If nothing is, nothing is cut off
                self._replace_log(i - 1, entries[i - prev - 1 :])
                break
        index = prev + len(entries)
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

    def _send(self, to: int, message: Message) -> None:
        self._effects.sends.append((to, message))

    def _reply(self, command: Command, value: str | None) -> None:
        self._effects.replies.append(Reply(command.client, command.seq, True, value, self.id))

    def _refuse(self, command: Command) -> None:
        self._effects.replies.append(Reply(command.client, command.seq, False, leader=self.leader))

    def _finish(self) -> Effects:
        effects, self._effects = self._effects, Effects()
        after = self._changed_after
        if after is not None or self._was != (self.term, self.vote):
            after = self.log.last if after is None else after
            effects.save = Save(self.term, self.vote, after, self.log.after(after))
        self._was, self._changed_after = (self.term, self.vote), None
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
from hearthring.node import LEADER, Effects, Node, Save, Saved


class Broken(AssertionError):
    """A promise wasn't kept."""


@dataclass
class Trouble:
    """How bad this world is."""

    drop: float = 0.05
    twice: float = 0.05
    slow: float = 0.05  # these messages take up to a second
    crash: float = 0.0005  # at each save, right before it or right after it
    back: float = 3.0  # a crashed server is back after this time at the latest
    every: float = 1.0  # seconds between two disasters
    batch: int = 100  # entries in a message


CALM = Trouble(drop=0, twice=0, slow=0, crash=0, every=0)


@dataclass
class Host:
    """A machine. What was saved stays when the node is gone."""

    saved: Saved = field(default_factory=Saved)
    node: Node | None = None
    lives: int = 0


def keep(saved: Saved, save: Save) -> None:
    """The disk, for now: it never fails, and never keeps half of anything."""
    saved.term, saved.vote = save.term, save.vote
    saved.entries[save.after :] = save.entries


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
        self._batch = self.trouble.batch
        self._events: list[tuple[float, int, Callable[[], None]]] = []
        self._count = 0
        self._clients: dict[str, Client] = {}
        self._leaders: dict[int, int] = {}  # who has led in each term
        self._truth: dict[int, Entry] = {}  # what was committed, as the first server saw it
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
        host.node = Node(id, list(self.hosts), host.saved, self.rng, self.now, self._batch)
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
                self.crash(id)
                return
            keep(host.saved, effects.save)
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
        for index in range(self._checked[life] + 1, node.commit + 1):
            entry = node.log.entry(index)
            if self._truth.setdefault(index, entry) != entry:
                raise Broken(f"entry {index} is {self._truth[index]}, but server {id} has {entry}")
        self._checked[life] = node.commit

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

:::solution src/hearthring/cli.py
```python
"""hearthring simulate and replay"""

import argparse
import sys
import time
from concurrent.futures import ProcessPoolExecutor

from hearthring.sim import World, play


def one_world(seed: int) -> tuple[int, int, str | None]:
    try:
        world = play(seed)
        return len(world.history), world.crashes, None
    except AssertionError as e:
        return 0, 0, f"seed {seed}: {e}"


def simulate(first: int, worlds: int) -> int:
    start, operations, crashes = time.perf_counter(), 0, 0
    with ProcessPoolExecutor() as pool:
        for n, (done, crashed, problem) in enumerate(pool.map(one_world, range(first, first + worlds), chunksize=4), 1):
            if problem:
                print(problem)
                pool.shutdown(cancel_futures=True)
                return 1
            operations, crashes = operations + done, crashes + crashed
            if n % 100 == 0 or n == worlds:
                print(f"{n} worlds, {operations} operations, {crashes} crashes, no promise broken "
                      f"({time.perf_counter() - start:.0f} s)")  # fmt: skip
    return 0


def replay(seed: int) -> int:
    """The end of the story of one world, for the detective."""
    world = World(seed)
    world.add_clients(5, 40)
    try:
        world.run(30, world.finished)
    except AssertionError as e:
        print("\n".join(world.log[-25:]))
        print(e)
        return 1
    print("\n".join(world.log[-25:]))
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(prog="hearthring")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("simulate", help="play many worlds")
    p.add_argument("worlds", type=int)
    p.add_argument("--first", type=int, default=0)
    p = sub.add_parser("replay", help="tell the story of one world")
    p.add_argument("seed", type=int)
    args = parser.parse_args()
    sys.exit(simulate(args.first, args.worlds) if args.command == "simulate" else replay(args.seed))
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


def test_who_was_away_catches_up():
    world = World(1, 3, CALM)
    world.run(2)
    away = next(id for id, host in world.hosts.items() if host.node and host.node.role != LEADER)
    world.split({away})
    world.add_clients(3, 40)
    assert world.run(60, world.finished)
    world.heal()
    world.run(2)
    states = [host.node.machine.data for host in world.hosts.values() if host.node]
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

`machine.py` is in step 1. The judge hasn't changed.

## Self-check

> [!CHECK]
> - What does the follower check before it takes new entries?
> - Why does a leader count only entries of its own term?
> - Why has a new leader every committed entry?
> - Where are repeated commands noticed, and why there?
> - What can an old leader do wrong, although it can't write?

## Checkpoint

It works in a world where the disk is perfect and never full. Next: [F4.5: Nothing forgotten](/tracks/python-full-scale/f4-5-nothing-forgotten).
