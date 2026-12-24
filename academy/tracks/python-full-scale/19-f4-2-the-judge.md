---
title: "F4.2: The judge"
group: "Level 4: Expert (hearthring)"
summary: Say exactly what "correct" means for many users at once, and write the program that decides it from nothing but questions and answers.
decks: [python]
labs: [python-data-drills]
tags: [python]
---
## What you'll build

A judge. It sees only what the clients saw: who asked what, when, and what the answer was. Then it says whether that's possible:

```text
$ hearthring simulate 1 --first 8
seed 8: nobody could have seen this on a single machine:
   0.323    0.344  c1     put y = c1-2
   1.167    1.245  c5     put y = c5-5
   1.351    1.448  c2     get y = c1-2
```

Client c1 wrote, then c5 wrote. Then c2 read, and got the value of c1. The new value was gone again. The judge found this among 200 operations, and it left out everything that isn't needed to see it.

## What you'll learn

- What **linearizable** means, in one sentence
- Why operations have a beginning and an end
- What to do with questions that were never answered
- A search with memory, and how it can still explode
- Shrinking a failure to the few lines that matter
- Testing a clever program with a stupid one

## Step 1: what does correct mean?

In F4.1, each key was written once, and nobody read anything. Real users read and overwrite. So let clients do three things:

- `get`: read a key
- `put`: write it
- `cas`: **compare and set**. Write it, but only if the value is still the one I expect. The answer is yes or no.

`cas` is the important one. "Sell seat 14, if it's still free" is a `cas`. With it, you can build locks and counters.

What may the answers be? The best promise is this one: **it looks as if there were only one machine that does one thing after the other.** Users can forget that there are five.

With one more condition: the order has to fit the clock. If my `put` was finished before your `get` began, your `get` has to see it. This promise is called **linearizable**.

## Step 2: beginning and end

An operation isn't a moment. It has a start, when the client asked, and an end, when it got the answer. Somewhere in between, it really happened, and the client doesn't know when:

```text
put y=1   |=================|
get y          |--|  |--|
             nothing   1
```

Both answers are fine: the `put` happened between the two `get`. But first `1` and then nothing would be wrong. There's no moment for the `put` that explains both.

```python
@dataclass(frozen=True, slots=True)
class Operation:
    """One thing that a client has done, as the client saw it."""

    client: str
    op: str  # get, put, cas
    key: str
    value: str | None  # for put and cas: the new one
    expected: str | None  # for cas
    start: float
    end: float = INFINITY  # there was no answer: it may have happened at any time since, or never
    answer: str | None = None
```

And if there was no answer? Then the end is **infinity**. Maybe the command was lost on its way. Maybe it was done, and the answer was lost. Maybe it's still on its way, and will be done in a minute. All of this is allowed, and the judge has to consider it.

> [!WARNING]
> "Timeout" doesn't mean "failed". It means "unknown". Programs that treat it as a no, and simply book again, are the reason why people pay twice.

## Step 3: one step on one machine

What a single machine would do fits into one function. Given the value of a key, could this operation have given this answer, and what's the value afterwards?

```python
def step(op: Operation, value: str | None) -> tuple[bool, str | None]:
    """If the key has this value, can the operation have given its answer? And what's the value afterwards?"""
    known = op.end != INFINITY
    match op.op:
        case "get":
            return not known or op.answer == value, value
        case "put":
            return True, op.value
        case _:
            same = value == op.expected
            return not known or op.answer == ("yes" if same else "no"), op.value if same else value
```

This is the whole **specification** of the store. If you ever add an operation, you add it here first.

Different keys have nothing to do with each other. So the judge takes each key by itself, which makes the problem much smaller. (This is a proven property of linearizability, not just a shortcut.)

## Step 4: look for an order

Now find an order that explains all answers. Which operation can be the first? Any one that began before the first one **ended**. Try each of them, and go on with the rest in the same way.

The straightforward version tries all orders, and that explodes. Here are n clients that write at the same time, and then a read of a value that nobody has written:

| Writes at once | Steps, all orders | Time |
|---:|---:|---:|
| 6 | 1,957 | 0.003 s |
| 8 | 109,601 | 0.17 s |
| 9 | 986,410 | 1.6 s |
| 10 | 9,864,101 | 17 s |

The idea that saves us: it doesn't matter **in which order** we've placed some operations. It only matters **which ones** are placed, and what the value is now. If we've been in that situation before, and it led nowhere, it will lead nowhere again.

```python
def linearizable(ops: list[Operation]) -> bool:
    """Try to put them in a row, one after the other. `ops` are sorted by their start.

    The next one in the row has to have started before any of the others has ended. A state is the set of those
    that are placed, and the value. If we've been in a state before, there's no need to go on from it again.
    """
    must = sum(1 << i for i, op in enumerate(ops) if op.end != INFINITY)
    twins = twins_before(ops)
    seen: set[tuple[int, str | None]] = set()
    stack: list[tuple[int, str | None]] = [(0, None)]
    while stack:
        state = stack.pop()
        if state in seen:
            continue
        seen.add(state)
        placed, value = state
        if placed & must == must:
            return True
        first_end = INFINITY
        first = (~placed & (placed + 1)).bit_length() - 1  # everything before is placed already
        for i in range(first, len(ops)):
            op = ops[i]
            if op.start > first_end:
                break
            if placed >> i & 1 or twins[i] & ~placed:
                continue
            first_end = min(first_end, op.end)
            fits, after = step(op, value)
            if fits:
                stack.append((placed | 1 << i, after))
    return False
```

The set of placed operations is a single integer, one bit for each. That's small, fast to compare, and works in a `set`. With this, the 10 writes take 11 ms and not 17 seconds.

`must` holds the operations that have an answer. When all of those are placed, we're done. The ones without an answer may be left over: then they never happened.

The idea goes back to Wing and Gong in 1993. Tools such as Knossos and Porcupine, which are used to test real databases, work in this way.

## Step 5: a short proof

"200 operations, and something is wrong" helps nobody. So take away half of them. Is it still wrong? Then keep it like this. If not, take away another half. Then quarters, and so on, down to single lines:

```python
def smallest(ops: list[Operation]) -> list[Operation]:
    """Leave out what isn't needed to see the problem. A value that somebody has seen has to come from somewhere."""
    size = max(1, len(ops) // 2)
    while size:
        start = 0
        while start < len(ops):
            shorter = ops[:start] + ops[start + size :]
            written = {op.value for op in shorter if op.op != "get"} | {None}
            seen = {op.answer for op in shorter if op.op == "get"}
            seen |= {op.expected for op in shorter if op.answer == "yes"}
            if seen <= written and not linearizable(shorter):
                ops = shorter
            else:
                start += size
        size //= 2
    return ops
```

The first version of this had a flaw. It once left only this line:

```text
c3     cas x: c3-8 to c3-9? yes
```

That's impossible, of course: nobody has ever written `c3-8`. But it was impossible only because the shrinking had thrown out the `put` that did. So now a value that somebody has seen has to come from somewhere.

## Break it: the unanswered ones

The judge has a weak spot. Take n writes **without an answer**, and one read that can't be explained:

| Without an answer | Time |
|---:|---:|
| 10 | 0.01 s |
| 14 | 0.36 s |
| 16 | 2.0 s |
| 18 | 11 s |
| 20 | 56 s |

Each one may have happened or not. With 20 of them, that's a million combinations, and the memory of visited states doesn't help, because they're all different. This isn't a rare case. When servers crash all the time, unanswered questions are the normal thing.

Look closer at them. If nobody has ever **read** the value of a write, and nobody expected it in a `cas`, then nobody can tell two such writes apart. They're twins. If one of them is needed somewhere, take the older one. There's no need to try the other:

```python
def twins_before(ops: list[Operation]) -> list[int]:
    """Changes without an answer are the hard part: each one may have happened or not, and that's 2 to the power of n.

    But if nobody has ever seen the new values of two of them, it makes no difference which one happened. So they
    only have to be tried in one order. For each operation, this gives the ones that it has to wait for.
    """
    seen = {op.answer for op in ops if op.op == "get"} | {op.expected for op in ops}
    before: dict[tuple[str, str | None], int] = defaultdict(int)
    result = []
    for i, op in enumerate(ops):
        if op.end == INFINITY and op.value not in seen:
            result.append(before[op.op, op.expected])
            before[op.op, op.expected] |= 1 << i
        else:
            result.append(0)
    return result
```

So 2 to the power of 20 combinations become 21. The same case with 20 takes 0.15 ms.

This is worth remembering for any search: before you make it faster, ask which cases are **the same**.

## Step 6: who judges the judge?

If the judge says "fine", is it? A bug here would hide all other bugs. So there's a second judge, which is the definition word by word. It tries every order, and leaves out any combination of the unanswered ones. It's hopelessly slow, and so simple that you can check it by reading:

```python
def by_hand(ops: list[Operation]) -> bool:
    """The definition, word by word: try every order, and leave out any of those without an answer."""
    sure = [o for o in ops if o.end != INFINITY]
    maybe = [o for o in ops if o.end == INFINITY]
    for n in range(len(maybe) + 1):
        for some in itertools.combinations(maybe, n):
            for row in itertools.permutations([*sure, *some]):
                if any(b.end < a.start for a, b in itertools.combinations(row, 2)):
                    continue  # b was over before a began, so it can't come later
                value, fits = None, True
                for o in row:
                    ok, value = step(o, value)
                    fits = fits and ok
                if fits:
                    return True
    return False
```

Then 3,000 random little histories go to both, and they have to agree. Look at the last line of that test: `assert 500 < sum(answers) < 2500`. If all of the histories were fine, or all of them wrong, the test would prove nothing. This is how you notice.

## Step 7: new clients

The clients in the simulation now do all three things, on only three keys, so that they get in each other's way. If one asks 30 times without an answer, it gives up. Then the operation stays open forever.

And each value is unique: `c5-7` is the seventh thing that c5 has done. If two clients wrote the same value, a read couldn't show whose it was, and some bugs would stay invisible.

## Practice

**1.** Is this history linearizable? The value was `a` before.

```text
c1  cas a to b  |======|       yes
c2  cas a to c     |=======|   yes
c3  get                      a
```

:::answer
No, and for two reasons. Both `cas` expected `a`. After the first one, the value isn't `a` any more, so the second has to answer no. And after a `cas` that succeeded, `get` can't return `a`.
:::

**2.** c1 writes `1` and gets no answer. c2 reads and gets nothing. An hour later, c2 reads again and gets `1`. Can that be correct?

:::answer
Yes. The command was on its way for an hour. A write without an answer may happen at any later time. If your program can't live with that, it has to make sure that the late write can't do any harm, for example by using `cas` and not `put`.
:::

**3.** Many large stores promise less: "eventually, all copies are the same". Which of the three operations becomes useless then?

:::answer
`cas`. "Only if it's still free" needs to know what the value is **now**, and not what some copy believes. That's why stores like this either don't have it, or run an agreement like ours for just this operation.
:::

## The files

:::solution src/hearthring/check.py
```python
"""The judge. Is there an order of events in which all of these answers are right?"""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

INFINITY = float("inf")


@dataclass(frozen=True, slots=True)
class Operation:
    """One thing that a client has done, as the client saw it."""

    client: str
    op: str  # get, put, cas
    key: str
    value: str | None  # for put and cas: the new one
    expected: str | None  # for cas
    start: float
    end: float = INFINITY  # there was no answer: it may have happened at any time since, or never
    answer: str | None = None

    def __str__(self) -> str:
        what = {
            "get": f"get {self.key} = {self.answer}",
            "put": f"put {self.key} = {self.value}",
            "cas": f"cas {self.key}: {self.expected} to {self.value}? {self.answer}",
        }[self.op]
        end = "    ?   " if self.end == INFINITY else f"{self.end:8.3f}"
        return f"{self.start:8.3f} {end}  {self.client:6} {what}{'  (no answer)' if self.end == INFINITY else ''}"


def step(op: Operation, value: str | None) -> tuple[bool, str | None]:
    """If the key has this value, can the operation have given its answer? And what's the value afterwards?"""
    known = op.end != INFINITY
    match op.op:
        case "get":
            return not known or op.answer == value, value
        case "put":
            return True, op.value
        case _:
            same = value == op.expected
            return not known or op.answer == ("yes" if same else "no"), op.value if same else value


def explain(history: Iterable[Operation]) -> str | None:
    """None if the history is linearizable. Otherwise, the operations of one key that don't fit together."""
    keys: dict[str, list[Operation]] = defaultdict(list)
    for op in history:
        if op.op != "get" or op.end != INFINITY:  # a get without an answer proves nothing
            keys[op.key].append(op)
    for ops in keys.values():
        ops.sort(key=lambda op: op.start)
        if not linearizable(ops):
            return "\n".join(map(str, smallest(ops)))
    return None


def linearizable(ops: list[Operation]) -> bool:
    """Try to put them in a row, one after the other. `ops` are sorted by their start.

    The next one in the row has to have started before any of the others has ended. A state is the set of those
    that are placed, and the value. If we've been in a state before, there's no need to go on from it again.
    """
    must = sum(1 << i for i, op in enumerate(ops) if op.end != INFINITY)
    twins = twins_before(ops)
    seen: set[tuple[int, str | None]] = set()
    stack: list[tuple[int, str | None]] = [(0, None)]
    while stack:
        state = stack.pop()
        if state in seen:
            continue
        seen.add(state)
        placed, value = state
        if placed & must == must:
            return True
        first_end = INFINITY
        first = (~placed & (placed + 1)).bit_length() - 1  # everything before is placed already
        for i in range(first, len(ops)):
            op = ops[i]
            if op.start > first_end:
                break
            if placed >> i & 1 or twins[i] & ~placed:
                continue
            first_end = min(first_end, op.end)
            fits, after = step(op, value)
            if fits:
                stack.append((placed | 1 << i, after))
    return False


def twins_before(ops: list[Operation]) -> list[int]:
    """Changes without an answer are the hard part: each one may have happened or not, and that's 2 to the power of n.

    But if nobody has ever seen the new values of two of them, it makes no difference which one happened. So they
    only have to be tried in one order. For each operation, this gives the ones that it has to wait for.
    """
    seen = {op.answer for op in ops if op.op == "get"} | {op.expected for op in ops}
    before: dict[tuple[str, str | None], int] = defaultdict(int)
    result = []
    for i, op in enumerate(ops):
        if op.end == INFINITY and op.value not in seen:
            result.append(before[op.op, op.expected])
            before[op.op, op.expected] |= 1 << i
        else:
            result.append(0)
    return result


def smallest(ops: list[Operation]) -> list[Operation]:
    """Leave out what isn't needed to see the problem. A value that somebody has seen has to come from somewhere."""
    size = max(1, len(ops) // 2)
    while size:
        start = 0
        while start < len(ops):
            shorter = ops[:start] + ops[start + size :]
            written = {op.value for op in shorter if op.op != "get"} | {None}
            seen = {op.answer for op in shorter if op.op == "get"}
            seen |= {op.expected for op in shorter if op.answer == "yes"}
            if seen <= written and not linearizable(shorter):
                ops = shorter
            else:
                start += size
        size //= 2
    return ops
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
        self.history: list[Operation] = []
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


def play(seed: int, seconds: float = 30, clients: int = 5, operations: int = 40) -> World:
    """One world from its beginning to its end. Raises Broken if anything isn't as promised."""
    world = World(seed)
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

:::solution tests/test_check.py
```python
import itertools
import random

from hearthring.check import INFINITY, Operation, explain, linearizable, step


def op(client: str, what: str, value: str | None, start: float, end: float = INFINITY, answer: str | None = None):
    return Operation(client, what, "x", value, None, start, end, answer)


def test_a_read_may_see_either_side_of_a_write_that_is_still_going_on():
    write = op("a", "put", "1", 0, 10)
    assert explain([write, op("b", "get", None, 1, 2, None), op("b", "get", None, 3, 4, "1")]) is None
    problem = explain([write, op("b", "get", None, 1, 2, "1"), op("b", "get", None, 3, 4, None)])
    assert problem and "get x = 1" in problem and "get x = None" in problem  # first new, then old again


def test_a_lost_write():
    assert explain([op("a", "put", "1", 0, 1), op("b", "get", None, 2, 3, None)])


def test_a_write_without_an_answer_may_happen_late_or_never():
    write = op("a", "put", "1", 0)
    assert explain([write, op("b", "get", None, 5, 6, None)]) is None
    assert explain([write, op("b", "get", None, 5, 6, None), op("b", "get", None, 7, 8, "1")]) is None
    assert explain([write, op("b", "get", None, 5, 6, "1"), op("b", "get", None, 7, 8, None)])


def test_two_cas_from_the_same_value_cannot_both_win():
    a = Operation("a", "cas", "x", "1", None, 0, 5, "yes")
    b = Operation("b", "cas", "x", "2", None, 0, 5, "yes")
    assert explain([a, b])


def by_hand(ops: list[Operation]) -> bool:
    """The definition, word by word: try every order, and leave out any of those without an answer."""
    sure = [o for o in ops if o.end != INFINITY]
    maybe = [o for o in ops if o.end == INFINITY]
    for n in range(len(maybe) + 1):
        for some in itertools.combinations(maybe, n):
            for row in itertools.permutations([*sure, *some]):
                if any(b.end < a.start for a, b in itertools.combinations(row, 2)):
                    continue  # b was over before a began, so it can't come later
                value, fits = None, True
                for o in row:
                    ok, value = step(o, value)
                    fits = fits and ok
                if fits:
                    return True
    return False


def test_the_judge_agrees_with_the_definition():
    rng = random.Random(1)
    answers = []
    for _ in range(3000):
        ops = []
        for i in range(rng.randrange(1, 6)):
            what, start = rng.choice(["get", "put", "cas"]), rng.uniform(0, 5)
            end = INFINITY if rng.random() < 0.4 else start + rng.uniform(0, 3)
            answer = {"get": rng.choice([None, "0", "1"]), "put": None, "cas": rng.choice(["yes", "no"])}[what]
            value = str(rng.randrange(4)) if what != "get" else None
            ops.append(Operation(f"c{i}", what, "x", value, rng.choice([None, "0"]), start, end, answer))
        ops.sort(key=lambda o: o.start)
        answers.append(by_hand(ops))
        assert linearizable(ops) == answers[-1], "\n".join(map(str, ops))
    assert 500 < sum(answers) < 2500


def test_many_questions_without_an_answer_are_no_problem():
    ops = [op(f"c{i}", "put", f"{i}", i / 100) for i in range(60)]
    ops += [op("r", "get", None, 10 + i, 10.5 + i, None) for i in range(5)] + [op("r", "get", None, 20, 21, "1")]
    assert linearizable(ops)
    assert not linearizable([*ops, op("r", "get", None, 22, 23, None)])
```
:::

:::solution tests/test_sim.py
```python
import ast
from pathlib import Path

import pytest

from hearthring import sim
from hearthring.check import explain
from hearthring.sim import CALM, Broken, World, play


def test_the_first_plan_breaks():
    """This goes as soon as there's a better plan."""
    with pytest.raises(Broken, match="nobody could have seen"):
        for seed in range(20):
            play(seed)


def test_the_first_plan_is_fine_if_nothing_fails():
    world = World(1, trouble=CALM)
    world.add_clients(5, 50)
    assert world.run(60, world.finished)
    assert explain(world.history) is None


def story(seed: int) -> World:
    world = World(seed)
    world.add_clients(5, 40)
    world.run(30)
    return world


def test_the_same_seed_gives_the_same_world():
    a, b = story(3), story(3)
    assert (a.log, a.history, a.sent) == (b.log, b.history, b.sent)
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

`node.py` and `messages.py` are the same as in F4.1.

## Self-check

> [!CHECK]
> - Say in one sentence what linearizable means.
> - Why does an operation without an answer end at infinity?
> - What is in one state of the search, and why is that enough?
> - What are twins, and what do they save?

## Checkpoint

The first plan now fails before a strict judge, and that's what we want. Everything from here on has to pass this one. Next: [F4.3: One leader](/tracks/python-full-scale/f4-3-one-leader).
