---
title: "F4.6: Real machines"
group: "Level 4: Expert (hearthring)"
summary: Put the simulated servers on a real network, kill and freeze them at random - and plant eleven bugs to find out what your tests are worth.
decks: [python]
labs: [python-data-drills]
tags: [python]
---
## What you'll build

Five processes that hold together:

```text
$ hearthring init cluster.toml
$ hearthring serve cluster.toml 1 &     (and 2, 3, 4, 5)
$ hearthring put cluster.toml door locked
$ hearthring cas cluster.toml door locked open
done
$ hearthring cas cluster.toml door locked open
it has changed in the meantime
$ hearthring status cluster.toml
1  role follower  term 1  leader 4  commit 4  entries 4  keys 1
2  role follower  term 1  leader 4  commit 4  entries 4  keys 1
3  role follower  term 1  leader 4  commit 4  entries 4  keys 1
4  role leader  term 1  leader 4  commit 4  entries 4  keys 1
5  role follower  term 1  leader 4  commit 4  entries 4  keys 1
```

And a command that does everything to tear them apart, while ten clients go on working:

```text
$ hearthring chaos 15
11172 operations, 0 without an answer, 6 kills, 3 pauses, longest wait 0.8 s
linearizable
```

## What you'll learn

- A thin shell around a pure core
- One disk write for many clients, and 4 times the speed
- Showing that you know a key without sending it
- Killing and freezing real processes, with the same judge
- Planting bugs to test your tests
- What's still missing, and when to use etcd instead

## Step 1: the shell

`node.py` doesn't change by a single line. Everything that the simulation did, a small server now does for real: the clock, the network and the disk. One task alone touches the node:

```python
async def _think(self) -> None:
    """The only place that touches the node. Take what has come in, save once for all of it, then speak."""
    while True:
        events: list[Event] = []
        try:
            async with asyncio.timeout(max(0.0, self.node.deadline - time.monotonic())):
                events.append(await self._events.get())
        except TimeoutError:
            pass
        while len(events) < 500 and not self._events.empty():
            events.append(self._events.get_nowait())
        events.append(Node.tick)  # each time, or a busy leader would forget its heartbeats
        all_effects = [event(self.node, time.monotonic()) for event in events]
        saves = [effects.save for effects in all_effects if effects.save]
        if saves:
            await asyncio.to_thread(self._store.save, *saves)
        for effects in all_effects:
            for to, message in effects.sends:
                self._send(to, message)
            for reply in effects.replies:
                self._answer(reply)
```

It waits for something to happen, or until the node's deadline is over. Then it takes **everything** that has come in meanwhile, asks the node about each event, saves once, and only then sends. That's the order from F4.3: first the disk, then the mouth.

`fsync` waits for the disk, and that would stop all of asyncio. So it runs in a thread. Meanwhile, new events gather in the queue.

`events.append(Node.tick)` at the end looks strange. An earlier version called `tick` only when nothing else was going on. Under a heavy load, there's always something going on. So the leader forgot its heartbeats, and was voted out exactly when it was needed most.

## Step 2: one disk write for many

What does the batch bring? Five servers on one computer, measured from the clients' side:

| | One event per save | All that are waiting |
|---|---:|---:|
| 1 client, `put` | 450 per second | 653 per second |
| 100 clients, `put` | 1,795 per second | 8,113 per second |
| 100 clients, `get` | 5,953 per second | 6,910 per second |

With one client, there's little to gather. With a hundred, one `fsync` serves many of them. The more there is to do, the larger the batches get, all by themselves. You saw the same in F3.7, where one transaction for many rows was so much faster than one for each.

Five processes, a hundred clients and the measuring all share one machine here, and there's no real network in between. Your numbers will be different. The ratio is what counts.

And when the leader is killed? Until the next `put` worked, it took 0.37, 0.33, 0.87, 0.42 and 0.40 seconds.

## Step 3: messages may be lost

Each server has a connection to each other one, only for what it says itself. If the other side is too slow, the queue fills up. What then?

```python
def _send(self, to: int, message: Message) -> None:
    """If the other side is too slow, the message is lost. That's allowed, and waiting for it isn't."""
    queue = self._out[to]
    if queue.full():
        queue.get_nowait()
    queue.put_nowait(encode(message))
```

The oldest one is thrown away. That sounds careless, but the simulation has lost messages all the time, and it was no problem. What wouldn't be allowed is **waiting** for a slow server, because then one sick follower would stop the whole ring. This is the reward for a protocol that expects the worst: the code around it can be simple.

## Step 4: who's there?

Anybody who can connect could say "I'm server 2, here's a new leader". So all servers and clients share a secret key. But it must not be sent, because somebody could be listening. The one who is called sends a random number, and the caller answers with a fingerprint of the number **and** the key:

```python
def proof(key: bytes, challenge: bytes, id: int) -> str:
    return hmac.new(key, challenge + str(id).encode(), hashlib.sha256).hexdigest()
```

```python
async def welcome(reader: asyncio.StreamReader, writer: asyncio.StreamWriter, key: bytes) -> int:
    """The number of the server that has connected, or CLIENT. The challenge is new each time, so an old answer
    that somebody has recorded is worthless."""
    challenge = secrets.token_bytes(32)
    write_frame(writer, challenge)
    answer = json.loads(await read_frame(reader, 1000))
    id = answer["id"]
    if not isinstance(id, int) or not hmac.compare_digest(str(answer["proof"]), proof(key, challenge, id)):
        raise Stranger("wrong key")
    return id
```

The random number is new each time. So a recorded answer is worthless tomorrow. `compare_digest` takes equally long for every wrong answer. With `==`, the time would tell how many characters were right.

> [!WARNING]
> This only checks who's there at the beginning. What follows isn't encrypted, and somebody who sits in the middle of the line can read and change it. So `init` uses `127.0.0.1`. Between real machines, put it into WireGuard, or use TLS with certificates on both sides (`ssl` in the standard library).

## Step 5: chaos

The simulation runs the real node, the real log and the real store. But `server.py`, `wire.py` and `client.py` are new, and no simulation has seen them. For these, there's the rough method. Start five processes, kill them without a warning, and judge what the clients have seen:

```python
async def kill(self, id: int, pause: float) -> None:
    self._running[id].kill()
    self._running[id].wait()
    await asyncio.sleep(pause)
    self._running[id] = self._start(id)

async def freeze(self, id: int, pause: float) -> None:
    """The process stands still, and doesn't know it. When it wakes up, it may still think that it's the leader."""
    self._running[id].send_signal(signal.SIGSTOP)
    try:
        await asyncio.sleep(pause)
    finally:
        self._running[id].send_signal(signal.SIGCONT)
```

`freeze` is the more interesting one. A process that's stopped for a second doesn't notice it. It wakes up, thinks it's still the leader, and goes on in the middle of a line. This also happens without us: a virtual machine is moved, or a laptop is closed.

And the judge is the one from F4.2. It doesn't care whether the history comes from a simulation or from real processes.

Chaos finds other bugs than the simulation. But it can't repeat them, and it's slow: 15 seconds for 11,000 operations. The simulation does 100,000 in about the same time, and always tells you the seed.

## Break it: eleven planted bugs

All tests are green. What does that prove? You know how to find out. Plant bugs on purpose, one at a time, and count how many worlds the simulation needs for each. All worlds up to now had the same mixture of trouble:

| The bug | Found after |
|---|---:|
| late messages cut off the log | 1 world |
| half of the servers count as a majority | 1 |
| a repeated command is done twice | 1 |
| votes for a log that's behind | 3 |
| a new leader reads too early | 29 |
| the snapshot forgets who has asked what | 55 |
| reads without asking the others | 58 |
| a follower commits more than it has agreed on | not in 260 |
| sends first, saves later | not in 250 |
| entries of older terms are counted | not in 262 |
| the vote isn't saved | not in 261 |

**Four of eleven would have slipped through**, and they're bad ones. "Sends first, saves later" is the most important rule of the whole level!

Should we just run more worlds? There's something better. In F4.3, the bug appeared as soon as the servers came back quickly. Each bug needs its own kind of weather, and we don't know which. So let the seed choose that, too. Some worlds lose a fifth of all messages, some none. In some, servers crash all the time, and in others a snapshot is made after every 5 entries:

```python
@classmethod
def random(cls, rng: random.Random) -> "Trouble":
    """Worlds that are bad in different ways find more than a thousand worlds that are bad on average."""
    return cls(
        drop=rng.choice([0, 0.02, 0.2]),
        twice=rng.choice([0, 0.1]),
        slow=rng.choice([0, 0.05, 0.3]),
        crash=rng.choice([0, 0.002, 0.05]),
        back=rng.choice([0.01, 0.3, 3]),
        every=rng.choice([0.2, 0.5, 2]),
        compact=rng.choice([5, 40, 10_000]),
        batch=rng.choice([1, 3, 100]),
```

Note that `0` is among the choices. What **doesn't** happen matters as well. If messages are never lost, more elections succeed, and there are more leaders to make a mistake.

| The bug | Same mixture | Random mixture |
|---|---:|---:|
| a follower commits more than it has agreed on | not in 260 | 4 |
| sends first, saves later | not in 250 | 4 |
| entries of older terms are counted | not in 262 | 109 |
| a new leader reads too early | 29 | 4 |
| the snapshot forgets who has asked what | 55 | 13 |
| reads without asking the others | 58 | 568 |
| the vote isn't saved | not in 261 | not in 889 |

This is known as **swarm testing**. It isn't better in every row: stale reads now take longer, because fewer worlds have the right mixture for them. And the last bug still isn't found. For that one, there's the special world from F4.3, which finds it after 5 when there are only elections. Here, with a store and clients, the same special world took 312.

So the answer to "are the tests good?" isn't yes or no. It's a table like this one. It tells you what they'd find, how fast, and where they're blind.

> [!TIP]
> You can do this with any program. Change a `<` to `<=`, delete a line, and run the tests. If they stay green, you've found a missing test. Tools such as `mutmut` do it automatically.

## What's still missing

- **Adding and removing servers** while it runs. The dangerous part is the moment when old and new servers count different majorities. Raft has a solution, and it's in the paper.
- **Encryption**, as above.
- **Large amounts of data.** Everything is in memory, and a snapshot is sent in one piece.
- **Many groups.** One leader does all the writing, so more servers don't make it faster. Large databases divide their keys into thousands of groups, and each one is a ring like ours.

If you need something like this at work, use etcd, Consul, ZooKeeper, or a database with replication. They've had years of real disasters. But now you know what they do, what they promise, and which questions to ask.

## Practice

**1.** Start five servers, and stop three of them. What do `get` and `status` say? What happens when one comes back?

:::answer
`status` works, since each server answers for itself. Three have no answer, and the other two are in the role `trial`, without a leader. `get` tries for 10 seconds, and then it says that there was no answer. It would be easy to return the value from memory, but nobody can say whether it's still true. When a third server comes back, it takes less than a second, and everything works again, with all data.
:::

**2.** Plant a twelfth bug: `_on_vote` counts a vote without looking at its term. The simulation of this lesson doesn't find it in 1,100 worlds. What kind of world would? Think of what has to happen, then build it with `Trouble`, in the stage of F4.3.

:::answer
A vote has to be late. It must arrive when the same server is already a candidate again, in a later term, and nobody else has won in between. So most messages have to be slow, and there have to be many elections. `Trouble(slow=0.8, twice=0.5, every=0.3)` finds it after 322 worlds: servers 1 and 4 both lead in term 4. With `Trouble(slow=0.5)`, it wasn't found in 617.
:::

**3.** You want to build "only one worker does the nightly backup" with this store. The worker writes its name with `cas`, if nobody else is in there. What's still wrong?

:::answer
If the worker dies, its name stays, and nobody makes a backup ever again. So you add a time limit. But then a worker can be frozen, wake up after the limit, and go on, while another one has already begun. The store alone can't prevent that. The way out is a number that goes up with each new owner. The worker sends it along with everything it writes, and the backup storage refuses a number that's lower than one it has seen. That's called a **fencing token**, and it's the same idea as the terms from F4.3.
:::

## The files

:::solution src/hearthring/wire.py
```python
"""Messages on a real network: a length, then that many bytes. And a way to find out who's there."""

import asyncio
import hashlib
import hmac
import json
import secrets
import struct
import tomllib
from dataclasses import dataclass
from pathlib import Path

LONGEST = 64 * 1024 * 1024
CLIENT = 0  # servers have numbers from 1

type Pipe = tuple[asyncio.StreamReader, asyncio.StreamWriter]


class Stranger(Exception):
    """Whoever is on the other side doesn't know the key, or doesn't speak our language."""


@dataclass(frozen=True)
class Cluster:
    key: bytes
    servers: dict[int, tuple[str, int]]

    @classmethod
    def load(cls, path: Path) -> "Cluster":
        config = tomllib.loads(path.read_text())
        servers = {}
        for id, address in config["servers"].items():
            host, _, port = address.rpartition(":")
            servers[int(id)] = host, int(port)
        return cls(bytes.fromhex(config["key"]), servers)

    @staticmethod
    def create(path: Path, servers: int, port: int) -> None:
        lines = [f'key = "{secrets.token_hex(32)}"', "", "[servers]"]
        lines += [f'{i} = "127.0.0.1:{port + i}"' for i in range(1, servers + 1)]
        path.touch(0o600, exist_ok=False)  # whoever can read the key can be a server
        path.write_text("\n".join(lines) + "\n")


def write_frame(writer: asyncio.StreamWriter, data: bytes) -> None:
    writer.write(struct.pack(">I", len(data)) + data)


async def read_frame(reader: asyncio.StreamReader, longest: int = LONGEST) -> bytes:
    (size,) = struct.unpack(">I", await reader.readexactly(4))
    if size > longest:
        raise Stranger(f"a message of {size} bytes")
    return await reader.readexactly(size)


def proof(key: bytes, challenge: bytes, id: int) -> str:
    return hmac.new(key, challenge + str(id).encode(), hashlib.sha256).hexdigest()


async def call(address: tuple[str, int], key: bytes, id: int) -> Pipe:
    """Connect, and prove that we know the key without sending it."""
    reader, writer = await asyncio.open_connection(*address)
    try:
        challenge = await read_frame(reader, 100)
        write_frame(writer, json.dumps({"id": id, "proof": proof(key, challenge, id)}).encode())
        await writer.drain()
    except BaseException:
        writer.close()
        raise
    return reader, writer


async def welcome(reader: asyncio.StreamReader, writer: asyncio.StreamWriter, key: bytes) -> int:
    """The number of the server that has connected, or CLIENT. The challenge is new each time, so an old answer
    that somebody has recorded is worthless."""
    challenge = secrets.token_bytes(32)
    write_frame(writer, challenge)
    answer = json.loads(await read_frame(reader, 1000))
    id = answer["id"]
    if not isinstance(id, int) or not hmac.compare_digest(str(answer["proof"]), proof(key, challenge, id)):
        raise Stranger("wrong key")
    return id
```
:::

:::solution src/hearthring/server.py
```python
"""The node from the simulation, with a real clock, a real disk and a real network around it."""

import asyncio
import json
import random
import time
from collections.abc import Callable
from pathlib import Path

from hearthring.messages import Command, Message, Reply, decode, encode
from hearthring.node import Effects, Node
from hearthring.store import RealFile, Store
from hearthring.wire import CLIENT, Cluster, Stranger, call, read_frame, welcome, write_frame

type Event = Callable[[Node, float], Effects]
BAD_FRAME = (OSError, asyncio.IncompleteReadError, Stranger, ValueError, KeyError, TypeError)


class Server:
    def __init__(self, id: int, cluster: Cluster, path: Path) -> None:
        self.id, self.cluster = id, cluster
        self._store = Store(RealFile(path))
        self.node = Node(id, list(cluster.servers), self._store.load(), random.Random(), time.monotonic())
        self._events: asyncio.Queue[Event] = asyncio.Queue(10_000)
        self._out = {other: asyncio.Queue[bytes](1000) for other in self.node.others}
        self._clients: dict[str, asyncio.StreamWriter] = {}

    async def run(self) -> None:
        server = await asyncio.start_server(self._accept, *self.cluster.servers[self.id])
        async with server, asyncio.TaskGroup() as group:
            group.create_task(self._think())
            for other in self._out:
                group.create_task(self._talk_to(other))

    async def _think(self) -> None:
        """The only place that touches the node. Take what has come in, save once for all of it, then speak."""
        while True:
            events: list[Event] = []
            try:
                async with asyncio.timeout(max(0.0, self.node.deadline - time.monotonic())):
                    events.append(await self._events.get())
            except TimeoutError:
                pass
            while len(events) < 500 and not self._events.empty():
                events.append(self._events.get_nowait())
            events.append(Node.tick)  # each time, or a busy leader would forget its heartbeats
            all_effects = [event(self.node, time.monotonic()) for event in events]
            saves = [effects.save for effects in all_effects if effects.save]
            if saves:
                await asyncio.to_thread(self._store.save, *saves)
            for effects in all_effects:
                for to, message in effects.sends:
                    self._send(to, message)
                for reply in effects.replies:
                    self._answer(reply)

    def _send(self, to: int, message: Message) -> None:
        """If the other side is too slow, the message is lost. That's allowed, and waiting for it isn't."""
        queue = self._out[to]
        if queue.full():
            queue.get_nowait()
        queue.put_nowait(encode(message))

    def _answer(self, reply: Reply) -> None:
        writer = self._clients.get(reply.client)
        if writer and writer.transport.get_write_buffer_size() < 1_000_000:
            write_frame(writer, encode(reply))

    async def _talk_to(self, other: int) -> None:
        """One connection to each other server, only for what we say. Try again for as long as it takes."""
        queue = self._out[other]
        while True:
            try:
                async with asyncio.timeout(1):
                    _, writer = await call(self.cluster.servers[other], self.cluster.key, self.id)
                try:
                    while True:
                        write_frame(writer, await queue.get())
                        async with asyncio.timeout(1):
                            await writer.drain()
                finally:
                    writer.close()
            except (OSError, asyncio.IncompleteReadError, Stranger):  # TimeoutError is an OSError
                await asyncio.sleep(random.uniform(0.05, 0.2))

    async def _accept(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            async with asyncio.timeout(1):
                sender = await welcome(reader, writer, self.cluster.key)
            if sender != CLIENT and sender not in self._out:
                raise Stranger(f"there's no server {sender}")
            while True:
                message = decode(await read_frame(reader))
                if sender == CLIENT:
                    await self._listen_to_client(message, writer)
                else:
                    await self._events.put(lambda node, now, m=message: node.receive(now, sender, m))  # type: ignore[misc]
        except BAD_FRAME:
            pass  # they're gone, or they talk nonsense. In both cases, it's over
        finally:
            for client in [c for c, w in self._clients.items() if w is writer]:
                del self._clients[client]
            writer.close()

    async def _listen_to_client(self, command: Message, writer: asyncio.StreamWriter) -> None:
        if not isinstance(command, Command):
            raise Stranger("clients can only send commands")
        self._clients[command.client] = writer
        if command.op == "status":
            self._answer(Reply(command.client, command.seq, True, json.dumps(self.status()), self.node.leader))
        else:
            await self._events.put(lambda node, now: node.request(now, command))

    def status(self) -> dict[str, object]:
        node = self.node
        return {"role": node.role, "term": node.term, "leader": node.leader, "commit": node.commit,
                "entries": node.log.last - node.log.start, "keys": len(node.machine.data)}  # fmt: skip
```
:::

:::solution src/hearthring/client.py
```python
"""For programs that want to store something, and don't want to know which server is alive."""

import asyncio
import json
import random
import secrets
from typing import Any

from hearthring.messages import Command, Reply, decode, encode
from hearthring.wire import CLIENT, Cluster, Pipe, Stranger, call, read_frame, write_frame


class Unknown(Exception):
    """There was no answer in time. The change may have been made, or not, or may still be made."""


class Client:
    def __init__(self, cluster: Cluster, patience: float = 10.0) -> None:
        self.name = secrets.token_hex(8)
        self._cluster = cluster
        self._patience = patience
        self._seq = 0
        self._server = random.choice(list(cluster.servers))
        self._pipe: Pipe | None = None

    async def get(self, key: str) -> str | None:
        return await self.do("get", key)

    async def put(self, key: str, value: str | None) -> None:
        await self.do("put", key, value)

    async def cas(self, key: str, expected: str | None, value: str | None) -> bool:
        """Change it only if it's still what I expect. None stands for a key that isn't there."""
        return await self.do("cas", key, value, expected) == "yes"

    async def do(self, op: str, key: str, value: str | None = None, expected: str | None = None) -> str | None:
        """Ask until there's an answer. The number stays the same, so nothing happens twice."""
        self._seq += 1
        command = Command(self.name, self._seq, op, key, value, expected)
        try:
            async with asyncio.timeout(self._patience):
                while True:
                    reply = await self._ask(self._server, command)
                    if reply and reply.ok:
                        return reply.value
                    others = [s for s in self._cluster.servers if s != self._server]
                    leader = reply.leader if reply else None
                    if leader != self._server:
                        await self._hang_up()
                        self._server = leader or random.choice(others or [self._server])
                    await asyncio.sleep(random.uniform(0.01, 0.05))
        except TimeoutError:
            await self._hang_up()
            raise Unknown(f"no answer for {op} {key} in {self._patience:.0f} seconds") from None

    async def _ask(self, server: int, command: Command) -> Reply | None:
        try:
            async with asyncio.timeout(1):
                if self._pipe is None:
                    self._pipe = await call(self._cluster.servers[server], self._cluster.key, CLIENT)
                reader, writer = self._pipe
                write_frame(writer, encode(command))
                await writer.drain()
                while True:
                    reply = decode(await read_frame(reader))
                    if isinstance(reply, Reply) and reply.seq == command.seq:
                        return reply
        except (OSError, asyncio.IncompleteReadError, Stranger):
            await self._hang_up()
            return None

    async def _hang_up(self) -> None:
        if self._pipe:
            self._pipe[1].close()
            self._pipe = None

    async def close(self) -> None:
        await self._hang_up()

    async def status(self, server: int) -> dict[str, Any] | None:
        await self._hang_up()
        self._seq += 1
        reply = await self._ask(server, Command(self.name, self._seq, "status", ""))
        await self._hang_up()
        status: dict[str, Any] | None = json.loads(reply.value or "null") if reply else None
        return status
```
:::

:::solution src/hearthring/chaos.py
```python
"""Real processes, real files, a real network, and somebody who keeps killing them. The judge is the same."""

import asyncio
import random
import signal
import subprocess
import sys
import time
from dataclasses import dataclass, field, replace
from pathlib import Path

from hearthring.check import Operation, explain
from hearthring.client import Client, Unknown
from hearthring.wire import Cluster


@dataclass
class Outcome:
    history: list[Operation] = field(default_factory=list)
    kills: int = 0
    pauses: int = 0
    longest: float = 0.0  # the longest time that a client had to wait
    problem: str | None = None


class Processes:
    """We only ever stop what we've started."""

    def __init__(self, config: Path, folder: Path, servers: int) -> None:
        self._config, self._folder = config, folder
        self._running = {id: self._start(id) for id in range(1, servers + 1)}

    def _start(self, id: int) -> subprocess.Popen[bytes]:
        command = [sys.executable, "-m", "hearthring", "serve", str(self._config), str(id), "--data", str(self._folder)]
        return subprocess.Popen(command)

    async def kill(self, id: int, pause: float) -> None:
        self._running[id].kill()
        self._running[id].wait()
        await asyncio.sleep(pause)
        self._running[id] = self._start(id)

    async def freeze(self, id: int, pause: float) -> None:
        """The process stands still, and doesn't know it. When it wakes up, it may still think that it's the leader."""
        self._running[id].send_signal(signal.SIGSTOP)
        try:
            await asyncio.sleep(pause)
        finally:
            self._running[id].send_signal(signal.SIGCONT)

    def stop(self) -> None:
        for process in self._running.values():
            process.kill()
            process.wait()


async def work(cluster: Cluster, outcome: Outcome, until: float, rng: random.Random) -> None:
    client, name = Client(cluster, patience=5), f"c{rng.randrange(10**6)}"
    n, known = 0, dict[str, str | None]()
    while time.monotonic() < until:
        n += 1
        key, op = rng.choice("vwxyz"), rng.choice(["get", "get", "put", "cas"])
        value = f"{name}-{n}" if op != "get" else None
        operation = Operation(name, op, key, value, known.get(key) if op == "cas" else None, time.monotonic())
        try:
            answer = await client.do(op, key, value, operation.expected)
            operation = replace(operation, end=time.monotonic(), answer=answer)
            outcome.longest = max(outcome.longest, operation.end - operation.start)
            if op != "cas":
                known[key] = answer if op == "get" else value
        except Unknown:
            pass
        outcome.history.append(operation)
        await asyncio.sleep(rng.uniform(0, 0.02))
    await client.close()


async def disturb(processes: Processes, servers: int, outcome: Outcome, rng: random.Random) -> None:
    while True:
        await asyncio.sleep(rng.uniform(0.3, 1.5))
        id = rng.randrange(1, servers + 1)
        if rng.random() < 0.6:
            outcome.kills += 1
            await processes.kill(id, rng.uniform(0, 1))
        else:
            outcome.pauses += 1
            await processes.freeze(id, rng.uniform(0.2, 2))


async def chaos(folder: Path, seconds: float, servers: int = 5, clients: int = 10, port: int = 7200) -> Outcome:
    config = folder / "cluster.toml"
    Cluster.create(config, servers, port)
    cluster, outcome, rng = Cluster.load(config), Outcome(), random.Random()
    processes = Processes(config, folder, servers)
    try:
        await Client(cluster, patience=20).put("ready", "yes")
        trouble = asyncio.create_task(disturb(processes, servers, outcome, rng))
        until = time.monotonic() + seconds
        await asyncio.gather(*(work(cluster, outcome, until, rng) for _ in range(clients)))
        trouble.cancel()
        await asyncio.gather(trouble, return_exceptions=True)
    finally:
        processes.stop()
    outcome.problem = explain(outcome.history)
    return outcome
```
:::

:::solution src/hearthring/cli.py
```python
"""hearthring init, serve, put, get, status, simulate and chaos"""

import argparse
import asyncio
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from hearthring.chaos import chaos
from hearthring.client import Client, Unknown
from hearthring.server import Server
from hearthring.sim import World, play
from hearthring.wire import Cluster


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


async def ask(cluster: Cluster, args: argparse.Namespace) -> int:
    client = Client(cluster)
    match args.command:
        case "get":
            value = await client.get(args.key)
            print("(nothing)" if value is None else value)
        case "put":
            await client.put(args.key, args.value)
        case "cas":
            done = await client.cas(args.key, args.expected, args.value)
            print("done" if done else "it has changed in the meantime")
            return 0 if done else 1
        case _:
            for id in cluster.servers:
                status = await client.status(id)
                print(f"{id}  " + ("  ".join(f"{k} {v}" for k, v in status.items()) if status else "no answer"))
    await client.close()
    return 0


def run_chaos(seconds: float) -> int:
    with tempfile.TemporaryDirectory() as folder:
        outcome = asyncio.run(chaos(Path(folder), seconds))
    lost = sum(op.end == float("inf") for op in outcome.history)
    print(f"{len(outcome.history)} operations, {lost} without an answer, "
          f"{outcome.kills} kills, {outcome.pauses} pauses, longest wait {outcome.longest:.1f} s")  # fmt: skip
    print(outcome.problem or "linearizable")
    return 1 if outcome.problem else 0


def main() -> None:
    parser = argparse.ArgumentParser(prog="hearthring")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("init", help="write the configuration for servers on this computer")
    p.add_argument("cluster", type=Path)
    p.add_argument("--servers", type=int, default=5)
    p.add_argument("--port", type=int, default=7100)
    p = sub.add_parser("serve", help="run one server")
    p.add_argument("cluster", type=Path)
    p.add_argument("id", type=int)
    p.add_argument("--data", type=Path, default=Path("data"))
    for name, arguments in {"get": ["key"], "put": ["key", "value"], "cas": ["key", "expected", "value"],
                            "status": []}.items():  # fmt: skip
        p = sub.add_parser(name)
        p.add_argument("cluster", type=Path)
        for argument in arguments:
            p.add_argument(argument)
    p = sub.add_parser("simulate", help="play many worlds")
    p.add_argument("worlds", type=int)
    p.add_argument("--first", type=int, default=0)
    p = sub.add_parser("replay", help="tell the story of one world")
    p.add_argument("seed", type=int)
    p = sub.add_parser("chaos", help="kill real processes, and check the answers")
    p.add_argument("seconds", type=float)
    args = parser.parse_args()
    try:
        match args.command:
            case "init":
                Cluster.create(args.cluster, args.servers, args.port)
            case "serve":
                server = Server(args.id, Cluster.load(args.cluster), args.data / f"{args.id}.log")
                asyncio.run(server.run())
            case "simulate":
                sys.exit(simulate(args.first, args.worlds))
            case "replay":
                sys.exit(replay(args.seed))
            case "chaos":
                sys.exit(run_chaos(args.seconds))
            case _:
                sys.exit(asyncio.run(ask(Cluster.load(args.cluster), args)))
    except (Unknown, OSError) as e:
        sys.exit(f"hearthring: {e}")
    except KeyboardInterrupt:
        sys.exit(130)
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

    @classmethod
    def random(cls, rng: random.Random) -> "Trouble":
        """Worlds that are bad in different ways find more than a thousand worlds that are bad on average."""
        return cls(
            drop=rng.choice([0, 0.02, 0.2]),
            twice=rng.choice([0, 0.1]),
            slow=rng.choice([0, 0.05, 0.3]),
            crash=rng.choice([0, 0.002, 0.05]),
            back=rng.choice([0.01, 0.3, 3]),
            every=rng.choice([0.2, 0.5, 2]),
            compact=rng.choice([5, 40, 10_000]),
            batch=rng.choice([1, 3, 100]),
        )


CALM = Trouble(drop=0, twice=0, slow=0, crash=0, every=0)


@dataclass
class Host:
    """A machine. The file stays when the node is gone."""

    file: SimFile = field(default_factory=SimFile)
    node: Node | None = None
    lives: int = 0


class World:
    def __init__(self, seed: int, servers: int | None = None, trouble: Trouble | None = None) -> None:
        self.rng = random.Random(seed)
        self.now = 0.0
        self.trouble = trouble or Trouble.random(self.rng)
        self.history: list[Operation] = []
        self.log: list[str] = []
        self.sent = self.crashes = 0
        self.cut: set[tuple[int, int]] = set()  # from, to: these messages don't arrive
        self.hosts = {i: Host() for i in range(1, (servers or self.rng.choice([3, 5])) + 1)}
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

:::solution tests/test_real.py
```python
import asyncio
import stat
from pathlib import Path

import pytest

from hearthring.chaos import chaos
from hearthring.client import Client, Unknown
from hearthring.server import Server
from hearthring.wire import Cluster


async def start(tmp_path: Path, port: int, servers: int = 3) -> tuple[Cluster, list[asyncio.Task[None]]]:
    Cluster.create(tmp_path / "cluster.toml", servers, port)
    cluster = Cluster.load(tmp_path / "cluster.toml")
    return cluster, [asyncio.create_task(Server(i, cluster, tmp_path / f"{i}.log").run()) for i in cluster.servers]


async def stop(tasks: list[asyncio.Task[None]]) -> None:
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)


def test_put_get_cas_and_a_restart(tmp_path):
    async def run() -> None:
        cluster, tasks = await start(tmp_path, 7300)
        client = Client(cluster)
        assert await client.get("x") is None
        await client.put("x", "1")
        assert await client.cas("x", "1", "2")
        assert not await client.cas("x", "1", "3")
        await client.close()
        await stop(tasks)
        tasks = [asyncio.create_task(Server(i, cluster, tmp_path / f"{i}.log").run()) for i in cluster.servers]
        assert await client.get("x") == "2"
        status = [await client.status(i) for i in cluster.servers]
        assert sum(s is not None and s["role"] == "leader" for s in status) == 1
        await client.close()
        await stop(tasks)

    asyncio.run(run())


def test_who_does_not_know_the_key_gets_nothing(tmp_path):
    async def run() -> None:
        cluster, tasks = await start(tmp_path, 7310)
        good, bad = Client(cluster), Client(Cluster(b"guess", cluster.servers), patience=1)
        await good.put("x", "1")
        with pytest.raises(Unknown):
            await bad.get("x")
        await good.close()
        await stop(tasks)

    asyncio.run(run())


def test_the_key_is_only_for_the_owner(tmp_path):
    Cluster.create(tmp_path / "c.toml", 3, 7100)
    assert stat.S_IMODE((tmp_path / "c.toml").stat().st_mode) == 0o600
    with pytest.raises(FileExistsError):
        Cluster.create(tmp_path / "c.toml", 3, 7100)


def test_chaos_with_real_processes(tmp_path):
    outcome = asyncio.run(chaos(tmp_path, 6, clients=5, port=7320))
    assert outcome.problem is None
    assert outcome.kills + outcome.pauses > 0
    assert len(outcome.history) > 200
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
> - Why could `node.py` stay as it is?
> - Why may the server throw away messages, but not wait for a slow one?
> - What does the challenge protect against, and what doesn't it protect against?
> - What does swarm testing change, and why does a `0` belong among the choices?
> - How do you find out what your tests are worth?

## Checkpoint

That was the last level. In F1.1 you began with a tree of configuration lines. Since then, you've built a tool with approved output, a service that runs for weeks, a database with its own file format, and now a store that keeps its promises while its servers are dying.

The things that came back each time are worth more than the programs. Keep the rules apart from the outside world. Say exactly what you promise. Let a second, simpler program check the first. Break it on purpose before somebody else does. And measure, because the feeling is so often wrong.

There's no F5. Build something of your own, and break it.
