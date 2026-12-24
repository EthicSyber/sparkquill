---
title: "F4.1: A world in a box"
group: "Level 4: Expert (hearthring)"
summary: Build a computer network that you can crash, cut in two and replay exactly - and watch the obvious plan for a safe copy lose 48 writes.
decks: [python]
labs: [python-data-drills]
tags: [python]
---
## What you'll build

One server is easy, until it dies. So you want five, each with a copy of everything. If one dies, the others go on. How hard can it be?

This level is about that question. The program is called **hearthring**. In the end, five servers will agree with each other while you kill them at random. But first comes the tool that shows when they don't:

```text
$ hearthring simulate 100
seed 0: 48 of 200 writes are lost on server 1. The first one is c3-5, confirmed at 1.025
```

A client was told "it's saved", and it wasn't. Now ask what happened just before:

```text
$ hearthring replay 0
   1.000  the network splits: [1] and [2, 3, 4, 5]
   1.467  server 4 crashes
   ...
```

At 1.000 s the network broke, and 25 ms later the first write was lost. No server was started for this, and no cable was pulled. The whole network is a Python object, and seed 0 always tells the same story.

## What you'll learn

- Why the usual kind of test can't find these bugs
- Splitting a program into a pure core and a world around it
- Time that jumps, so that a minute takes a fraction of a second
- Randomness that repeats exactly
- Why "the first one that's alive is in charge" loses data

## Step 1: what's so hard about it

On one computer, a thing is either running or not. Between computers, there's a third state: **no answer**. If server 2 hasn't heard from server 1 for a while, there are three possible reasons:

- Server 1 has crashed.
- Server 1 is fine, but the network between them is down.
- Server 1 is only slow, and its answer comes in a second.

Server 2 can't tell which one it is. **Nobody can.** All the trouble of this level comes from that one sentence.

The bugs that follow from it need bad luck: this message late, that server dead, both within 20 ms. On your desk that happens once a month, and then you can't repeat it. You'd need a world where bad luck happens all the time, and where you can say "the same again, please".

## Step 2: a server without a computer

A program can be repeated if it always does the same with the same input. A server normally has inputs that you don't control: the clock, the network, the disk, the order in which threads run.

So take them out. Our server is a class that does nothing by itself. Three things can happen to it:

| Call | Meaning |
|---|---|
| `tick(now)` | time has passed |
| `receive(now, sender, message)` | a message has arrived |
| `request(now, command)` | a client wants something |

And it doesn't **do** anything either. It returns what it would like to be done:

```python
@dataclass
class Effects:
    sends: list[tuple[int, Message]] = field(default_factory=list)
    replies: list[Reply] = field(default_factory=list)
```

You know this idea from F1.1, where the rules never touched a file. Here it's stricter. Even the current time comes in as an argument, and so does the random generator.

The messages are plain frozen dataclasses with a way to turn them into bytes:

```python
@dataclass(frozen=True, slots=True)
class Command:
    """What a client wants. The pair of client and seq is the same if the client asks again."""

    client: str
    seq: int
    op: str  # get, put, or cas: put, but only if the value is what I expect
    key: str
    value: str | None = None
    expected: str | None = None
```

## Step 3: the plan that everybody has first

The server with the lowest number is the main server. It answers the clients, and it sends a copy of everything to the others. All servers say `Alive` to each other every 50 ms. Who has been silent for 300 ms is taken for dead, and then the next one takes over:

```python
def main(self, now: float) -> int:
    """The main server is the first one that's alive, as far as we know."""
    return min([self.id, *(id for id, heard in self._heard.items() if now - heard < PATIENCE)])
```

The plan isn't stupid. It thinks of a server that was away and has missed something. Each change makes the `version` go up. Who hears an `Alive` with an old version sends a copy, and a copy with an older version than your own is ignored:

```python
def receive(self, now: float, sender: int, message: Message) -> Effects:
    self._heard[sender] = now
    match message:
        case Copy() if message.version > self.saved.version:
            self.saved.version, self.saved.data = message.version, dict(message.data)
        case Alive() if message.version < self.saved.version:  # it was away, and has missed something
            return Effects([(sender, Copy(self.saved.version, dict(self.saved.data)))])
    return Effects()
```

Many real systems were built like this, and some still are.

## Step 4: time that jumps

Now the world. Its heart is a list of things that will happen, sorted by time. A **heap** always gives you the earliest one:

```python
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
```

There's no `sleep` anywhere. The clock is a number, and it jumps to the next event. Nothing happens between two events, so nothing is left out. A message that takes 12 ms is an event 12 ms from now.

`_count` looks unnecessary, but it has two jobs. If two events have the same time, the first one planned comes first, and so the order is always the same. And without it, Python would try to compare two functions to sort them, and that's an error.

## Step 5: everything that can go wrong

Messages are lost, arrive twice, or arrive late, and so they also overtake each other:

```python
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
```

Look at `encode`: each message really becomes bytes and is read again on the other side. If two servers shared a list by accident, the simulation would be friendlier than the real world. This way they can't.

And about once a second, there's a disaster:

```python
def _disaster(self) -> None:
    if not self.trouble.every:
        return  # it has become calm since this one was planned
    ids = list(self.hosts)
    main = next((i for i, h in self.hosts.items() if h.node), self.rng.choice(ids))
    match self.rng.randrange(6):
        case 0:
            self.crash(main)
        case 1:
            for id in self.rng.sample(ids, self.rng.randrange(1, len(ids) + 1)):
                self.crash(id)
        case 2:
            self.split({main})
        case 3:
            self.split(set(self.rng.sample(ids, len(ids) // 2)))
        case 4:  # it can send, but it hears nothing
            self.cut = {(other, main) for other in ids if other != main}
            self.note(f"server {main} hears nothing")
        case _:
            self.heal()
```

The fifth one is nasty. A server that can send but not hear looks alive to everybody else, and thinks that everybody else is dead. A bad cable or a wrong firewall rule does exactly this.

`act` connects the two halves. It lets something happen to a server, and then it carries out the effects:

```python
def act(self, id: int, what: Callable[[Node], Effects]) -> None:
    """Let something happen to a server, and carry out what it wants."""
    host = self.hosts[id]
    node = host.node
    if node is None:
        return
    deadline = node.deadline
    effects = what(node)
    for to, message in effects.sends:
        self.send(id, to, message)
    for reply in effects.replies:
        self.after(self._delay(), lambda reply=reply: self._clients[reply.client].hear(reply))  # type: ignore[misc]
    if node.deadline != deadline:
        self._wake(id)
```

## Step 6: what do we promise?

The simulation needs to know what counts as broken. We begin with one simple promise: **what a client got a yes for is there in the end, on every server.** Each client writes one new key after the other. If there's no answer, it asks again, maybe somebody else. Then the trouble stops, everybody gets time to recover, and we look:

```python
def play(seed: int, seconds: float = 30, clients: int = 5, operations: int = 40) -> World:
    """One world from its beginning to its end. Raises Broken if anything isn't as promised."""
    world = World(seed)
    world.add_clients(clients, operations)
    world.run(seconds, world.finished)
    world.calm_down()
    if not world.run(60, world.finished):
        raise Broken("60 seconds after the last disaster, there are still questions without an answer")
    world.run(10)  # time enough for the copies
    for id, host in world.hosts.items():
        lost = {key: time for key, time in world.confirmed.items() if key not in host.saved.data}
        if lost:
            key, time = next(iter(lost.items()))
            raise Broken(f"{len(lost)} of {len(world.confirmed)} writes are lost on server {id}. "
                         f"The first one is {key}, confirmed at {time:.3f}")  # fmt: skip
    return world
```

## Break it: 100 of 100

First without any trouble. The plan works, and there's a test for it:

```python
def test_the_first_plan_is_fine_if_nothing_fails():
    world = World(1, trouble=CALM)
    world.add_clients(5, 50)
    assert world.run(60, world.finished)
    world.run(1)
    assert len(world.confirmed) == 250
    assert all(len(host.saved.data) == 250 for host in world.hosts.values())
```

If you had only this test, you'd ship it. And now with trouble: **of 100 worlds, 100 lose writes.** One world takes about 0.15 seconds, so that took 15 seconds. In simulated time, it was more than an hour of continuous disaster.

Here's what happens at 1.000 in the world with seed 0:

```text
  server 1   |   servers 2 to 5
             |
 the others  |   server 1 is
 are dead.   |   dead. Number 2
 I'm in      |   is in charge
 charge      |
```

Both sides do what the plan says, and both answer their clients with yes. That's called **split brain**. When the network is whole again, there are two histories. The one with the higher version wins, and the other one is thrown away, with all the yeses in it.

Can we mend it? People have tried for decades:

- **Wait longer** before taking over. Then it happens less often. The network can always be down for longer than that.
- **Wait until all copies are made** before saying yes. Then one dead server stops everything, and you'd be better off with a single one.
- **Merge both histories.** Fine for a shopping list. But if the last seat was sold on both sides, what do you merge?

The way out is a different idea, and it comes in F4.3. First, the promise itself needs work.

## Practice

**1.** Somebody writes `for server in set(names)` in the simulation, where the names are strings. Two runs with the same seed now give different stories. Why?

:::answer
Python mixes a new random number into the hashes of strings at each start, and the order of a set depends on the hashes. It's a protection against attackers who choose bad keys. In a simulation, sort first, or use a dictionary, which keeps the order in which things were added. A set of small integers happens to be stable, but don't rely on it.
:::

**2.** Which other lines would destroy the repeatability? Look for three things that a server might want to do.

:::answer
`time.time()` instead of `now`, `random.random()` instead of the given generator, and anything with threads or real network connections. `id()` of an object is another one, for example as a tie-breaker. The next lesson adds a test that reads the imports of `node.py`, and it's in this stage already: `test_the_node_knows_nothing_of_the_world_outside`.
:::

**3.** Change `CALM` in the test so that servers crash, but the network is never cut. Does the plan hold then? Think first, then try it.

:::answer
No. The main server answers yes first, and its copies are still on their way. If it crashes in that moment, or if the copies are lost, the next server takes over without this write. It goes on with its own changes, and soon its version is higher. With a `_disaster` that only ever crashes the main server, 19 of 40 worlds still lose something.
:::

## The files

:::solution pyproject.toml
```toml
[project]
name = "hearthring"
version = "0.1.0"
description = "A small key-value store on several machines that agrees with itself, whatever fails"
requires-python = ">=3.12"
dependencies = []

[project.scripts]
hearthring = "hearthring.cli:main"

[dependency-groups]
dev = ["pytest>=9", "mypy>=1.19", "ruff>=0.14"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.pytest.ini_options]
testpaths = ["tests"]

[tool.mypy]
strict = true
files = ["src"]

[tool.ruff]
line-length = 120
extend-exclude = ["p"]

[tool.ruff.lint]
select = ["E", "F", "W", "I", "B", "UP", "SIM", "RUF"]
```
:::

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
class Alive:
    """Every server says this to every other one, all the time."""

    version: int


@dataclass(frozen=True, slots=True)
class Copy:
    """Everything that the main server has."""

    version: int
    data: dict[str, str | None]


type Message = Alive | Copy | Command | Reply

KINDS = {kind.__name__: kind for kind in (Alive, Copy, Command, Reply)}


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

This is the plan that everybody has first: one main server, and the others keep a copy. If the main server is
gone, the next one takes over. It's here to be broken.
"""

import random
from collections.abc import Sequence
from dataclasses import dataclass, field

from hearthring.messages import Alive, Command, Copy, Message, Reply

HEARTBEAT = 0.05
PATIENCE = 0.3  # who has been silent for so long is taken for dead


@dataclass
class Saved:
    """What a server has on its disk. For now, the disk never fails."""

    version: int = 0  # goes up with each change
    data: dict[str, str | None] = field(default_factory=dict)


@dataclass
class Effects:
    sends: list[tuple[int, Message]] = field(default_factory=list)
    replies: list[Reply] = field(default_factory=list)


class Node:
    def __init__(self, id: int, servers: Sequence[int], saved: Saved, rng: random.Random, now: float) -> None:
        self.id = id
        self.others = [s for s in servers if s != id]
        self.saved = saved
        self.deadline = now
        self._heard = dict.fromkeys(self.others, now)

    def main(self, now: float) -> int:
        """The main server is the first one that's alive, as far as we know."""
        return min([self.id, *(id for id, heard in self._heard.items() if now - heard < PATIENCE)])

    def tick(self, now: float) -> Effects:
        self.deadline = now + HEARTBEAT
        return Effects([(other, Alive(self.saved.version)) for other in self.others])

    def request(self, now: float, command: Command) -> Effects:
        if self.main(now) != self.id:
            return Effects(replies=[Reply(command.client, command.seq, False, leader=self.main(now))])
        value = self._apply(command)
        copy = Copy(self.saved.version, dict(self.saved.data))
        sends: list[tuple[int, Message]] = [(other, copy) for other in self.others] if command.op != "get" else []
        return Effects(sends, [Reply(command.client, command.seq, True, value)])

    def receive(self, now: float, sender: int, message: Message) -> Effects:
        self._heard[sender] = now
        match message:
            case Copy() if message.version > self.saved.version:
                self.saved.version, self.saved.data = message.version, dict(message.data)
            case Alive() if message.version < self.saved.version:  # it was away, and has missed something
                return Effects([(sender, Copy(self.saved.version, dict(self.saved.data)))])
        return Effects()

    def _apply(self, command: Command) -> str | None:
        data, old = self.saved.data, self.saved.data.get(command.key)
        if command.op == "get":
            return old
        if command.op == "cas" and old != command.expected:
            return "no"
        data[command.key] = command.value
        self.saved.version += 1
        return "yes" if command.op == "cas" else None
```
:::

:::solution src/hearthring/sim.py
```python
"""A world in which everything goes wrong, and which can be repeated exactly. The seed decides about all of it."""

import heapq
import random
from collections.abc import Callable
from dataclasses import dataclass, field

from hearthring.messages import Command, Message, Reply, decode, encode
from hearthring.node import Effects, Node, Saved


class Broken(AssertionError):
    """A promise wasn't kept."""


@dataclass
class Trouble:
    """How bad this world is."""

    drop: float = 0.05
    twice: float = 0.05
    slow: float = 0.05  # these messages take up to a second
    back: float = 3.0  # a crashed server is back after this time at the latest
    every: float = 1.0  # seconds between two disasters


CALM = Trouble(drop=0, twice=0, slow=0, every=0)


@dataclass
class Host:
    """A machine. What was saved stays when the node is gone."""

    saved: Saved = field(default_factory=Saved)
    node: Node | None = None
    lives: int = 0


class World:
    def __init__(self, seed: int, servers: int = 5, trouble: Trouble | None = None) -> None:
        self.rng = random.Random(seed)
        self.now = 0.0
        self.trouble = trouble or Trouble()
        self.confirmed: dict[str, float] = {}  # what a server has said yes to, and when
        self.log: list[str] = []
        self.sent = self.crashes = 0
        self.cut: set[tuple[int, int]] = set()  # from, to: these messages don't arrive
        self.hosts = {i: Host() for i in range(1, servers + 1)}
        self._events: list[tuple[float, int, Callable[[], None]]] = []
        self._count = 0
        self._clients: dict[str, Client] = {}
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
        """Let something happen to a server, and carry out what it wants."""
        host = self.hosts[id]
        node = host.node
        if node is None:
            return
        deadline = node.deadline
        effects = what(node)
        for to, message in effects.sends:
            self.send(id, to, message)
        for reply in effects.replies:
            self.after(self._delay(), lambda reply=reply: self._clients[reply.client].hear(reply))  # type: ignore[misc]
        if node.deadline != deadline:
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
        main = next((i for i, h in self.hosts.items() if h.node), self.rng.choice(ids))
        match self.rng.randrange(6):
            case 0:
                self.crash(main)
            case 1:
                for id in self.rng.sample(ids, self.rng.randrange(1, len(ids) + 1)):
                    self.crash(id)
            case 2:
                self.split({main})
            case 3:
                self.split(set(self.rng.sample(ids, len(ids) // 2)))
            case 4:  # it can send, but it hears nothing
                self.cut = {(other, main) for other in ids if other != main}
                self.note(f"server {main} hears nothing")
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

    # Clients

    def add_clients(self, n: int, operations: int) -> None:
        for i in range(1, n + 1):
            Client(self, f"c{i}", operations)

    def finished(self) -> bool:
        return all(client.left == 0 and client.asking is None for client in self._clients.values())


class Client:
    """Writes one new key after the other, and asks again until there's an answer."""

    def __init__(self, world: World, name: str, operations: int) -> None:
        self.world, self.name, self.left = world, name, operations
        self.seq = self.tries = 0
        self.asking: Command | None = None
        world._clients[name] = self
        world.after(world.rng.random(), self.next)

    def next(self) -> None:
        if self.left == 0:
            return
        self.left -= 1
        self.seq += 1
        self.asking = Command(self.name, self.seq, "put", f"{self.name}-{self.seq}", "written")
        self.ask(self.world.rng.choice(list(self.world.hosts)))

    def ask(self, server: int) -> None:
        world, command = self.world, self.asking
        assert command
        self.tries += 1
        attempt = self.tries
        if world.rng.random() >= world.trouble.drop:
            world.after(world._delay(), lambda: world.act(server, lambda node: node.request(world.now, command)))
        world.after(0.5, lambda: self.again(attempt, None))

    def again(self, attempt: int, main: int | None) -> None:
        if self.asking and self.tries == attempt:  # otherwise there was an answer, or it has asked again already
            self.ask(main or self.world.rng.choice(list(self.world.hosts)))

    def hear(self, reply: Reply) -> None:
        if self.asking is None or reply.seq != self.asking.seq:
            return  # an answer to an older question
        if reply.ok:
            self.world.confirmed[self.asking.key] = self.world.now
            self.asking = None
            self.world.after(self.world.rng.uniform(0, 0.1), self.next)
        else:
            attempt = self.tries
            self.world.after(0.05, lambda: self.again(attempt, reply.leader))


def play(seed: int, seconds: float = 30, clients: int = 5, operations: int = 40) -> World:
    """One world from its beginning to its end. Raises Broken if anything isn't as promised."""
    world = World(seed)
    world.add_clients(clients, operations)
    world.run(seconds, world.finished)
    world.calm_down()
    if not world.run(60, world.finished):
        raise Broken("60 seconds after the last disaster, there are still questions without an answer")
    world.run(10)  # time enough for the copies
    for id, host in world.hosts.items():
        lost = {key: time for key, time in world.confirmed.items() if key not in host.saved.data}
        if lost:
            key, time = next(iter(lost.items()))
            raise Broken(f"{len(lost)} of {len(world.confirmed)} writes are lost on server {id}. "
                         f"The first one is {key}, confirmed at {time:.3f}")  # fmt: skip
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
        return len(world.confirmed), world.crashes, None
    except AssertionError as e:
        return 0, 0, f"seed {seed}: {e}"


def simulate(first: int, worlds: int) -> int:
    start, writes, crashes = time.perf_counter(), 0, 0
    with ProcessPoolExecutor() as pool:
        for n, (done, crashed, problem) in enumerate(pool.map(one_world, range(first, first + worlds), chunksize=4), 1):
            if problem:
                print(problem)
                pool.shutdown(cancel_futures=True)
                return 1
            writes, crashes = writes + done, crashes + crashed
            if n % 100 == 0 or n == worlds:
                print(f"{n} worlds, {writes} writes, {crashes} crashes, no promise broken "
                      f"({time.perf_counter() - start:.0f} s)")  # fmt: skip
    return 0


def replay(seed: int) -> int:
    """The end of the story of one world, for the detective."""
    world = World(seed)
    world.add_clients(5, 40)
    world.run(30, world.finished)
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
from hearthring.sim import CALM, Broken, World, play


def test_the_first_plan_breaks():
    """This goes as soon as there's a better plan."""
    with pytest.raises(Broken, match="writes are lost"):
        for seed in range(20):
            play(seed)


def test_the_first_plan_is_fine_if_nothing_fails():
    world = World(1, trouble=CALM)
    world.add_clients(5, 50)
    assert world.run(60, world.finished)
    world.run(1)
    assert len(world.confirmed) == 250
    assert all(len(host.saved.data) == 250 for host in world.hosts.values())


def story(seed: int) -> World:
    world = World(seed)
    world.add_clients(5, 40)
    world.run(30)
    return world


def test_the_same_seed_gives_the_same_world():
    a, b = story(3), story(3)
    assert (a.log, a.confirmed, a.sent) == (b.log, b.confirmed, b.sent)
    assert story(4).log != a.log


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

`src/hearthring/__init__.py` has only its docstring, and `__main__.py` calls `main` from `cli.py`, as in the levels before:

```python
from hearthring.cli import main

main()
```

## Self-check

> [!CHECK]
> - Which three reasons can there be for "no answer", and why does it matter?
> - Why does the server return effects, and doesn't send anything itself?
> - How can a minute pass in a fraction of a second, without skipping anything?
> - What is split brain?

## Checkpoint

You have a world that breaks things, and a plan that breaks in it. But our promise is too weak. It says nothing about reading, and nothing about two people who change the same thing. Next: [F4.2: The judge](/tracks/python-full-scale/f4-2-the-judge).
