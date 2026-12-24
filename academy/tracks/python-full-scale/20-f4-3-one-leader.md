---
title: "F4.3: One leader"
group: "Level 4: Expert (hearthring)"
summary: Let five servers elect one of them, so that there are never two in charge - with terms, votes, random patience and a trial before each election.
decks: [python]
labs: [python-data-drills]
tags: [python]
---
## What you'll build

Servers that choose their own leader. When it dies, they choose another one, in less than half a second. And there are never two:

```text
$ hearthring simulate 1000
...
1000 worlds, 13728 elections, 15929 crashes, no promise broken (19 s)
```

There's no store in this lesson. The leader can't do anything yet, except lead. That's on purpose: this part is hard enough by itself.

## What you'll learn

- Why three out of five is a magic number
- Terms: a clock that counts elections, and not seconds
- What has to be on the disk before a server says anything
- Why patience should be random, with numbers
- A trial election, so that a server that comes back disturbs nobody
- Why 1,100 worlds didn't find a serious bug

## Step 1: more than half

In F4.1, each side of the broken network had its own main server. The way out is one simple rule: **whoever wants to be in charge needs the votes of more than half of all servers.** Not of all that are alive. Of all that exist.

There are five servers, so it takes three. If the network breaks into 1 and 4, or into 2 and 3, only one side can have three. And any two groups of three out of five have **at least one server in common**. This one member is the witness that prevents contradictions. All the rest of this level stands on it.

The price: if three of five are gone, nobody can be elected, and everything stops. That's the choice we make. Better no answer than a wrong one.

And it's the reason for odd numbers. Four servers need three votes, and so they survive only one loss, exactly as three servers do.

The rules in this lesson and the next ones are those of **Raft**, by Ongaro and Ousterhout, from 2014. It's what etcd uses, and so it's in every Kubernetes cluster. The paper is called "In Search of an Understandable Consensus Algorithm", and after this level, you can read it.

## Step 2: terms

A leader that was cut off doesn't know that there's a new one. How can the others tell its old orders from new ones? The wall clock is no help, because every computer's clock is a bit wrong.

So the servers count elections. Each one starts a new **term**, and every message carries the number of its sender's term. There are only two rules:

- If you see a higher term than yours, you're behind. Take it over, and be a follower.
- If a message has a lower term than yours, its sender is behind. Don't obey it.

```python
def receive(self, now: float, sender: int, message: Message) -> Effects:
    self._now = now
    if isinstance(message, (Command, Reply)):
        raise TypeError(f"{message} isn't for servers")
    match message:
        case AskVote(trial=True) | Vote(trial=True, granted=True):
            pass  # its term is only a plan
        case _ if message.term > self.term:
            self._follow(message.term)
```

(The first `case` is for trials. We'll come to them in step 5.)

And each server has **one vote per term**. With this, it can be proved in one line: two leaders in the same term would need two majorities, these have a server in common, and it would have voted twice.

The simulation checks exactly this after every event:

```python
def _check(self, id: int, node: Node) -> None:
    if node.role == LEADER and self._leaders.setdefault(node.term, id) != id:
        raise Broken(f"servers {self._leaders[node.term]} and {id} both lead in term {node.term}")
```

## Step 3: an election

A server is in one of these states:

```text
follower --silence--> trial
   ^                    |
   |                majority
   |                    v
   +--higher term-- candidate
   |                    |
   |                majority
   |                    v
   +--higher term--- leader
```

A candidate starts a new term, votes for itself, and asks the others:

```python
def _campaign(self, role: str) -> None:
    """First a trial, which changes nothing. Only with a majority behind us, a real election in a new term."""
    self.role, self.leader = role, None
    if role == CANDIDATE:
        self.term, self.vote = self.term + 1, self.id
    self._votes = {self.id}
    self._wait_for_leader()
    term = self.term + (role == TRIAL)
    for other in self.others:
        self._send(other, AskVote(term, role == TRIAL))
    self._count_votes()
```

And who is asked, thinks about it like this:

```python
def _on_ask_vote(self, sender: int, ask: AskVote) -> None:
    if ask.trial:
        leader_is_fine = self.role == LEADER or self._now - self._heard < PATIENCE
        granted = ask.term > self.term and not leader_is_fine
        self._send(sender, Vote(ask.term if granted else self.term, granted, trial=True))
        return
    granted = ask.term == self.term and self.vote in (None, sender)
    if granted:
        self.vote = sender
        self._wait_for_leader()
    self._send(sender, Vote(self.term, granted))
```

`self.vote in (None, sender)` allows voting for the **same** server twice. Messages arrive twice, and the second one deserves the same answer.

## Step 4: first the disk, then the mouth

A server votes for number 2, crashes, comes back after 5 ms, and is asked by number 4 in the same term. If it has forgotten its vote, it votes again, and there are two leaders.

So the vote and the term have to be on the disk **before** the answer leaves. The node says so in its effects:

```python
@dataclass
class Effects:
    save: Save | None = None  # first save this, and wait until it's safe
    sends: list[tuple[int, Message]] = field(default_factory=list)
    replies: list[Reply] = field(default_factory=list)
```

And `_finish` fills in `save` whenever one of the two has changed. The world keeps to the order, and it may crash a server right before the saving or right after it:

```python
if effects.save:
    if self.rng.random() < self.trouble.crash:
        self.crash(id)
        return
    keep(host.saved, effects.save)
```

## Step 5: patience and trials

If all followers wait equally long, they all lose their patience at the same time. Everybody votes for themselves, nobody has three, and it starts again. The remedy is luck: each one waits a **random** time, between 0.3 and 0.6 seconds.

How much does it help? In 200 calm worlds, we switch the leader off, and measure the time until there's a new one:

| Patience | Half of the time | 99% of the time | Worst |
|---|---:|---:|---:|
| always 0.45 s | 0.49 s | 4.2 s | 6.1 s |
| 0.435 to 0.465 s | 0.47 s | 1.9 s | 2.3 s |
| 0.3 to 0.6 s | 0.37 s | 0.8 s | 1.2 s |

The usual case hardly changes. It's the bad cases that get much better, and these are the ones that wake you up at night.

Now the trial. Imagine a server that was cut off for 30 seconds. It hears nobody, so it starts one election after the other, and its term goes up each time. When the network is whole again, it arrives with term 67. By rule one, the good leader has to step down at once, for nobody's benefit.

So before a real election, a server asks: **if** I started one, would you vote for me? Nothing changes by asking, and the term stays the same. And who has heard from a leader a moment ago says no. Measured, with 30 seconds of absence:

| | Term afterwards | Elections after the return |
|---|---:|---:|
| without a trial | 67, then 68 | 1 |
| with a trial | 1 | 0 |

## Step 6: a leader that gives up

There's still the leader that was cut off. It can't do harm, because it can't reach a majority. But it doesn't know that it's alone, and its clients wait for nothing. So each leader looks at when it has last heard from the others. If it hasn't heard from a majority for 0.6 seconds, it steps down by itself:

```python
def _keep_leading(self) -> None:
    self.deadline = self._now + HEARTBEAT
    heard = sum(self._now - peer.heard < 2 * PATIENCE for peer in self._peers.values())
    if heard + 1 < self.majority:
        self._follow(self.term)  # we're cut off, and somebody else may be leading by now
        return
    self._broadcast()
```

## Break it: forget the vote

How good is our simulation? Plant a bug and see. In the constructor of `Node`:

```python
self.term, self.vote = saved.term, None  # forgets who it has voted for
```

This is the bug from step 4, and it leads to two leaders. So we run it in the usual worlds: 1,100 of them, thousands of elections, thousands of crashes. **No promise broken.** The tests are green, and the program is wrong.

Why? For this bug, a server has to vote, crash, **and be back within the same election**. An election takes about 20 ms. But in our worlds, a crashed server comes back after up to 3 seconds, and there's one crash per second. The bug isn't impossible, only very unlikely.

So build a world where it's likely. Servers crash at every 20th saving, and are back after 10 ms at the latest:

```text
play(seed, trouble=Trouble(crash=0.05, back=0.01, every=0.3))

seed 4: servers 1 and 4 both lead in term 16
```

Found after 5 worlds, in less than a second.

> [!TIP]
> A simulation only finds what its world makes likely. "A million runs without a problem" says nothing if they're a million runs of the same kind of day.

This world is now a test of its own, with 20 seeds:

```python
@pytest.mark.parametrize("seed", range(20))
def test_servers_that_crash_all_the_time_and_are_back_at_once(seed):
    play(seed, trouble=Trouble(crash=0.05, back=0.01, every=0.3))
```

And the simulation itself had a bug, too. After `calm_down`, there was always one more disaster, because it was planned already. In the lessons before, that was invisible. But here the test says "and in the end, all follow the same leader", and then the network broke once more. Now `_disaster` checks whether it's still wanted.

## Practice

**1.** You have servers in two buildings. How do you spread five of them, and what happens if one building burns down?

:::answer
With 3 and 2, you survive the loss of the smaller side only. If the building with 3 burns down, the 2 that are left can't elect anybody. However you spread them over two places, one place always has the majority, and losing that one stops everything. You need a **third** place, even if it's only one small server there: 2, 2 and 1.
:::

**2.** A heartbeat every 50 ms, a patience of at least 300 ms. What happens with a patience of 60 ms? And with 30 seconds?

:::answer
With 60 ms, one lost or slow message is enough for an election, and with 5% loss that happens all the time. The store would be busy with itself. With 30 seconds, nothing works for half a minute after each crash of a leader. The patience should be several heartbeats, and much more than the time that a message normally takes. Between continents, you'd take larger numbers for both.
:::

**3.** Why does `_on_ask_vote` start to wait anew (`_wait_for_leader`) after it has voted, but not if it refused?

:::answer
Who has voted should give the winner time to report. But if a refusal also started the waiting anew, a server that can't win could keep the others from trying by asking them again and again. In the next lesson, there really are servers that can't win.
:::

## The files

:::solution src/hearthring/messages.py
```python
"""Everything that is said between clients and servers. Plain values that don't know how they travel."""

import json
from dataclasses import asdict, dataclass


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
class AskVote:
    term: int
    trial: bool = False  # only asking whether an election would make sense


@dataclass(frozen=True, slots=True)
class Vote:
    term: int
    granted: bool
    trial: bool = False


@dataclass(frozen=True, slots=True)
class Append:
    """The sign that the leader is alive. In the next lesson, it brings something along."""

    term: int


@dataclass(frozen=True, slots=True)
class Appended:
    """The answer to Append."""

    term: int


type Message = AskVote | Vote | Append | Appended | Command | Reply

KINDS = {kind.__name__: kind for kind in (AskVote, Vote, Append, Appended, Command, Reply)}


def encode(message: Message) -> bytes:
    return json.dumps({"kind": type(message).__name__, **asdict(message)}, separators=(",", ":")).encode()


def decode(data: bytes) -> Message:
    fields = json.loads(data)
    kind = fields.pop("kind")
    message: Message = KINDS[kind](**fields)
    return message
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

from hearthring.messages import (
    Append,
    Appended,
    AskVote,
    Command,
    Message,
    Reply,
    Vote,
)  # fmt: skip

HEARTBEAT = 0.05
PATIENCE = 0.3  # a follower waits this long for its leader, up to twice as long
FOLLOWER, TRIAL, CANDIDATE, LEADER = "follower", "trial", "candidate", "leader"


@dataclass(frozen=True)
class Save:
    term: int
    vote: int | None


@dataclass
class Saved:
    """What a server knows when it starts."""

    term: int = 0
    vote: int | None = None


@dataclass
class Effects:
    save: Save | None = None  # first save this, and wait until it's safe
    sends: list[tuple[int, Message]] = field(default_factory=list)
    replies: list[Reply] = field(default_factory=list)


@dataclass
class Peer:
    """What a leader knows about another server."""

    heard: float


class Node:
    def __init__(
        self,
        id: int,
        servers: Sequence[int],
        saved: Saved,
        rng: random.Random,
        now: float,
    ) -> None:
        self.id = id
        self.others = [s for s in servers if s != id]
        self.majority = len(servers) // 2 + 1
        self.term, self.vote = saved.term, saved.vote
        self.role = FOLLOWER
        self.leader: int | None = None
        self._rng = rng
        self._now = now
        self._votes: set[int] = set()
        self._peers: dict[int, Peer] = {}
        self._heard = -PATIENCE  # when we last heard from a leader
        self._effects = Effects()
        self._was = (self.term, self.vote)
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
        self._refuse(command)  # there's nothing to answer with yet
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

    def _campaign(self, role: str) -> None:
        """First a trial, which changes nothing. Only with a majority behind us, a real election in a new term."""
        self.role, self.leader = role, None
        if role == CANDIDATE:
            self.term, self.vote = self.term + 1, self.id
        self._votes = {self.id}
        self._wait_for_leader()
        term = self.term + (role == TRIAL)
        for other in self.others:
            self._send(other, AskVote(term, role == TRIAL))
        self._count_votes()

    def _on_ask_vote(self, sender: int, ask: AskVote) -> None:
        if ask.trial:
            leader_is_fine = self.role == LEADER or self._now - self._heard < PATIENCE
            granted = ask.term > self.term and not leader_is_fine
            self._send(sender, Vote(ask.term if granted else self.term, granted, trial=True))
            return
        granted = ask.term == self.term and self.vote in (None, sender)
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
        self._peers = {other: Peer(self._now) for other in self.others}
        self.deadline = self._now + HEARTBEAT
        self._broadcast()

    def _keep_leading(self) -> None:
        self.deadline = self._now + HEARTBEAT
        heard = sum(self._now - peer.heard < 2 * PATIENCE for peer in self._peers.values())
        if heard + 1 < self.majority:
            self._follow(self.term)  # we're cut off, and somebody else may be leading by now
            return
        self._broadcast()

    def _broadcast(self) -> None:
        for other in self.others:
            self._send(other, Append(self.term))

    def _on_appended(self, sender: int, answer: Appended) -> None:
        if self.role == LEADER and answer.term == self.term:
            self._peers[sender].heard = self._now

    # Following

    def _on_news(self, sender: int, news: Append) -> None:
        if news.term == self.term:
            self._follow(self.term, leader=sender)
            self._heard = self._now
            self._wait_for_leader()
        self._send(sender, Appended(self.term))

    # Both

    def _send(self, to: int, message: Message) -> None:
        self._effects.sends.append((to, message))

    def _refuse(self, command: Command) -> None:
        self._effects.replies.append(Reply(command.client, command.seq, False, leader=self.leader))

    def _finish(self) -> Effects:
        effects, self._effects = self._effects, Effects()
        if self._was != (self.term, self.vote):
            effects.save = Save(self.term, self.vote)
        self._was = self.term, self.vote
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

from hearthring.check import Operation
from hearthring.messages import Command, Message, Reply, decode, encode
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
        self._events: list[tuple[float, int, Callable[[], None]]] = []
        self._count = 0
        self._clients: dict[str, Client] = {}
        self._leaders: dict[int, int] = {}  # who has led in each term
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
        host.node = Node(id, list(self.hosts), host.saved, self.rng, self.now)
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

    def agreed(self) -> bool:
        """Do all servers follow the same leader, in the same term?"""
        nodes = [host.node for host in self.hosts.values() if host.node]
        return (
            len(nodes) == len(self.hosts)
            and sum(node.role == LEADER for node in nodes) == 1
            and len({(node.term, node.leader) for node in nodes}) == 1
        )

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


def play(seed: int, seconds: float = 30, trouble: Trouble | None = None) -> World:
    """Only elections, this time. Raises Broken if anything isn't as promised."""
    world = World(seed, trouble=trouble)
    world.run(seconds)
    world.calm_down()
    world.run(10)
    if not world.agreed():
        raise Broken("10 seconds after the last disaster, there's still no leader that everybody follows")
    leaders = len(world._leaders)
    world.run(10)
    if len(world._leaders) != leaders:
        raise Broken("nothing was wrong, and still there was an election")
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
        return len(world._leaders), world.crashes, None
    except AssertionError as e:
        return 0, 0, f"seed {seed}: {e}"


def simulate(first: int, worlds: int) -> int:
    start, elections, crashes = time.perf_counter(), 0, 0
    with ProcessPoolExecutor() as pool:
        for n, (done, crashed, problem) in enumerate(pool.map(one_world, range(first, first + worlds), chunksize=4), 1):
            if problem:
                print(problem)
                pool.shutdown(cancel_futures=True)
                return 1
            elections, crashes = elections + done, crashes + crashed
            if n % 100 == 0 or n == worlds:
                print(f"{n} worlds, {elections} elections, {crashes} crashes, no promise broken "
                      f"({time.perf_counter() - start:.0f} s)")  # fmt: skip
    return 0


def replay(seed: int) -> int:
    """The end of the story of one world, for the detective."""
    world = World(seed)
    try:
        world.run(30)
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
def test_never_two_leaders_and_always_one_in_the_end(seed):
    play(seed)


@pytest.mark.parametrize("seed", range(20))
def test_servers_that_crash_all_the_time_and_are_back_at_once(seed):
    play(seed, trouble=Trouble(crash=0.05, back=0.01, every=0.3))


def test_the_same_seed_gives_the_same_world():
    a, b = play(3), play(3)
    assert (a.log, a.sent) == (b.log, b.sent)
    assert play(4).log != a.log


def test_a_calm_world_has_one_election():
    world = World(1, 5, CALM)
    world.run(60)
    assert world.agreed()
    assert len([line for line in world.log if "leads" in line]) == 1


def test_a_minority_cannot_do_anything_and_a_majority_can():
    world = World(1, 5, CALM)
    world.run(2)
    leader = next(id for id, host in world.hosts.items() if host.node and host.node.role == LEADER)
    world.split({leader, leader % 5 + 1})
    world.run(3)
    leaders = {id: host.node.term for id, host in world.hosts.items() if host.node and host.node.role == LEADER}
    assert len(leaders) == 1  # the old one has noticed that it's alone
    assert leader not in leaders


def test_who_comes_back_does_not_disturb():
    """Its trials fail while everybody else hears the leader, and so its term doesn't grow."""
    world = World(1, 5, CALM)
    world.run(2)
    away = next(id for id, host in world.hosts.items() if host.node and host.node.role != LEADER)
    world.split({away})
    world.run(30)
    world.heal()
    world.run(5)
    assert world.agreed()
    assert len([line for line in world.log if "leads" in line]) == 1


def test_the_node_knows_nothing_of_the_world_outside():
    """No clock, no network, no disk. Otherwise the simulation wouldn't show what really happens."""
    allowed = {"node": {"random"}, "messages": {"json"}}
    harmless = {"collections.abc", "dataclasses", "typing", "random"}
    for name, special in allowed.items():
        tree = ast.parse(Path(sim.__file__).with_name(f"{name}.py").read_text())
        imports = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
        imports |= {alias.name for n in ast.walk(tree) if isinstance(n, ast.Import) for alias in n.names}
        assert {i for i in imports if not i.startswith("hearthring.")} <= harmless | special
```
:::

The judge and its test stay as they are. They have nothing to do in this lesson, because nobody can store anything.

## Self-check

> [!CHECK]
> - Why do two majorities always have a server in common?
> - What does a server do when it sees a higher term?
> - Which two things have to be on the disk before an answer leaves, and why?
> - What does the random patience improve, and what does the trial prevent?

## Checkpoint

There's one leader, or none, but never two in the same term. Now give it something to do. Next: [F4.4: One log for all](/tracks/python-full-scale/f4-4-one-log-for-all).
