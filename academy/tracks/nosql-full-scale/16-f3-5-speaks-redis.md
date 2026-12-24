---
title: "F3.5: Speaking Redis"
group: "Level 3: Engine (peatbed)"
summary: Put your store on the network in the language of Redis, ask both the same 50,000 questions and compare every answer, and let fifty clients share one sync.
decks: [nosql]
labs: [linux-networking]
tags: [nosql, redis, python]
---
## What you'll build

Hundreds of programs and libraries speak to Redis. If peatbed speaks the same language, all of them can use it. Here's the usual library for Python, and it has no idea who's answering:

```text
$ python -m lab.hello
True on call 3600
[1, ['on call', None]]
```

"It works with one library" isn't much of a proof. So `lab/twins.py` sends the same random commands to a real Redis and to peatbed, sensible ones and silly ones, and compares the answers byte by byte:

```text
$ python -m lab.twins
38,481 answers and 11,519 errors compared, 0 are different
$ python -m lab.twins 2
38,285 answers and 11,715 errors compared, 0 are different
```

And because this lab showed so many differences at first, there's a lot to learn from it.

## What you'll learn

- To read a protocol from bytes that come in pieces
- To compare with a **reference**, and what that finds
- To hold back an answer until it's true
- To measure yourself against the original, honestly

You need Docker again, for the real Redis: `docker compose up -d --wait`.

## Step 1: the language

`SET a 1` looks like this on the line:

```text
*3\r\n $3\r\n SET\r\n $1\r\n a\r\n $1\r\n 1\r\n
```

(The spaces aren't there.) Three parts are coming, the first has three bytes, here they are, and so on. The language is called **RESP**. Because each part says how long it is, a value can hold anything, line breaks too.

A network knows nothing about commands. It delivers bytes, in pieces of any size. One command can come in five pieces, or five commands in one. So the parser collects, and gives out what's complete:

```python
def command(self) -> list[bytes] | None:
    begin = self.at
    count = self.number(b"*", 1 << 20)
    args = []
    while count is not None and len(args) < count:
        size = self.number(b"$", LARGEST)
        if size is None or len(self.data) < self.at + size + 2:
            count = None
        else:
            args.append(bytes(self.data[self.at : self.at + size]))
            self.at += size + 2
    if count is None:  # the rest is still on its way
        self.at = begin
        return None
    return args
```

If the end isn't there yet, it goes back to where it began, and waits. The test sends 300 commands in pieces of random size.

It also has limits. `$99999999999` would mean "here come a hundred gigabytes", and an honest program would begin to wait and collect. Whoever writes a server reads what strangers send.

## Step 2: commands

```python
def command(function: Callable) -> Callable:
    """Its name is the name of the command, and its arguments say how many the client has to send."""
    _, *args = inspect.signature(function).parameters.values()
    least = sum(arg.default is arg.empty and arg.kind is not arg.VAR_POSITIONAL for arg in args)
    most = float("inf") if any(arg.kind is arg.VAR_POSITIONAL for arg in args) else len(args)
    COMMANDS[function.__name__.strip("_")] = (function, least, most)
    return function
```

`@command` puts a function into a list, under its own name. How many arguments a command needs is also taken from the function itself. So a new command is a few lines, and nothing else has to be changed:

```python
def append(attempt: Attempt, key: bytes, more: bytes):
    value, ends = load(attempt, key)
    value = (value or b"") + more
    save(attempt, key, value, ends)
    return len(value)
```

Each command gets an `Attempt` from F3.4. For `MULTI` and `EXEC`, all of them get the same one, and at the end, everything goes into the log as **one** record. So a transaction is there completely after a power cut, or not at all.

In front of each value, there are eight bytes with the time when it ends. Something that's over counts as gone at once, even if it's still in the files. A sweeper goes round and removes it later. Redis does both, too.


## Break it: a line break too many

The first time the twins ran, everything was wrong from the twelfth answer on, tens of thousands of times. This was the reason:

```text
$ sed -i 's/str(answer).replace("\\r", " ").replace("\\n", " ")/str(answer)/' peatbed/resp.py
```
```text
$ python -m lab.twins 2>/dev/null | head -9
11: ['nonsense', '\r\n']
  Redis:   -ERR unknown command 'nonsense', with args beginning with: '  '
  peatbed: -ERR unknown command 'nonsense', with args beginning with: '
12: ['MSET', '\r\n', '-9223372036854775808', 'counter', '-9223372036854775808']
  Redis:   +OK
  peatbed: '
13: ['INCRBY', 'c', '+3']
  Redis:   -ERR value is not an integer or out of range
  peatbed: +OK
```

An error is one line, and it repeats what the client sent: `unknown command 'nonsense', with args beginning with:` and so on. One of the arguments had a line break in it. So the answer had two lines, and the client took the second one for the answer to its **next** command. From then on, this client gets each answer one question too late. (Put the line back, and start the server again.)

That's not just ugly. If a program passes on something that a stranger has typed, then the stranger can write **answers**: `x\r\n+OK`. The same trick exists for web servers, where it's called response splitting. The cure is short, and you only have to think of it:

```python
case Oops():
    return b"-%s\r\n" % str(answer).replace("\r", " ").replace("\n", " ").encode()
```

The twins found four more, and nobody had thought of any of them:

- `DBSIZE` inside of `MULTI` counted without the changes of its own transaction.
- `SET a 1 EX 0 more` has two mistakes, and Redis tells you about the other one.
- `EXEC more` ends the transaction, although it's an error.
- `MULTI more` was accepted.

Would you have written a test for these? Comparing with the original costs you nothing but the list of commands. This is called **differential testing**. It works whenever somebody else has solved your problem already, even if they were slow: an old version of your own program will do.

## Step 3: fifty clients, one sync

All commands run in one thread, one after the other. So each of them is alone, as in Redis. But if this thread waited for the disk after each `SET`, you'd be at a few thousand a second for everybody.

So `write` from F3.1 is now two halves. `add` puts the change into the file and into memory. `settle` waits for the disk:

```python
def send(self, client: Client, data: bytes, last: bool = False) -> None:
    """An answer has to wait until everything that it's based on is safe."""
    self.waiting.append((client, data, last))
    if not self.settling:
        if self.store.synced < self.store.written:
            self.settling = True
            self.start(self.settle())
        else:
            self.deliver(self.waiting)

async def settle(self) -> None:
    """While the disk is busy, more answers pile up. The next sync is for all of them."""
    while self.store.synced < self.store.written:
        ready, self.waiting = self.waiting, []
        await asyncio.to_thread(self.store.settle)
        self.deliver(ready)
    self.deliver(self.waiting)
    self.settling = False
```

While the disk is busy, in another thread, commands go on running, and their answers pile up. When the disk is ready, everything goes out that was there **before** the sync began, and the next sync takes the rest.

Look at which answers wait: **all** of them, even those that only read. Say Ada writes a value, and Ben reads it before it's safe. If Ben gets his answer and the power goes, then he has seen something that never was. So he waits for the same sync as Ada. That was the open question from F3.1.

```python
def test_no_answer_before_the_disk_has_it(self):
    """Many clients, and the power goes. Whatever was answered has to be there."""
    dice, answered = random.Random(1), {}

    def work(who: int) -> None:
        client = Client(self.port)
        self.addCleanup(client.close)
        try:
            for n in range(10_000):
                client.ask("SET", f"{who}/{n}", "x")
                answered[b"%d/%d" % (who, n)] = True
        except (OSError, ValueError, AttributeError):
            pass

    crowd = [threading.Thread(target=work, args=[who]) for who in range(8)]
    [thread.start() for thread in crowd]
    time.sleep(0.3)
    before = dict(answered)
    found = Store(self.disk.crash(dice)).everything()
    self.assertGreater(len(before), 100)
    self.assertEqual(before.keys() - found.keys(), set())
```

Eight clients write, and then the pretend disk loses its power in full swing. Everything that was answered has to be there.

And if the disk is broken? Then the server hangs up on everybody and ends. An error for one client would leave the others in the belief that all is well.

## Step 4: how fast is it?

Both get the same task: fifty clients, 100 bytes each, and nothing may be lost. For that, Redis runs with `appendfsync always`:

```text
$ python -m lab.race
                 SET       GET   a second, with 50 clients
Redis         35,782    82,573
peatbed       11,812    27,875
```

Redis is about three times as fast. For a few hundred lines of Python, that's a good number, and it's worth asking why it isn't thirty times. When writing, both wait for the same disk, and both share one sync among many. When reading, the program that asks is written in Python as well, and it's slower than Redis is. So the second number may say as much about our client as about Redis.

> [!NOTE]
> When you publish a comparison, say what you compared. With `appendfsync everysec`, as most people run it, Redis would write much faster, and it could lose a second. A comparison where only one of the two waits for the disk is worth nothing. You'll find many of those.

```text
$ python -m unittest 2>&1 | tail -3
Ran 26 tests in 3.346s

OK
```

## Practice

**1.** Add `GETDEL key`, which returns a value and deletes it.

:::solution
```python
@command
def getdel(attempt: Attempt, key: bytes):
    value, _ = load(attempt, key)
    if value is not None:
        attempt.delete(key)
    return value
```

That's all. Now add `"GETDEL"` to `WORDS` in `lab/twins.py`, and let Redis tell you whether it's right.
:::

**2.** Why doesn't the sweeper look at all keys at once?

:::answer
It runs in the same thread as all commands. A million keys would take seconds, and everybody would wait. It looks at a thousand, remembers its place, and goes on a tenth of a second later. That's the general rule for a server with one thread: no job may be long, and what's long is cut into pieces.
:::

**3.** `add` sometimes has to write a whole table, because the memory is full. What do clients notice, and what would you do about it?

:::answer
All of them wait for some hundredths of a second, once for every megabyte. You see it in the slowest answers, not in the average. Better: when the memory is full, put it aside, begin a new memory with a new log at once, and let another thread write the old one. Then there are two memories to read from for a while, and the old log stays until the table is finished. That's how RocksDB does it.
:::

## The files

`lab/hello.py` needs `pip install redis`. peatbed itself still needs nothing.

:::solution compose.yml
```yaml
services: # the real one, to compare with
  redis:
    image: redis:8
    command: redis-server --port 6471 --appendonly yes --appendfsync always
    ports: ["127.0.0.1:6471:6471"]
    healthcheck: { test: redis-cli -p 6471 ping, interval: 1s, retries: 30 }
```
:::

:::solution peatbed/__main__.py
```python
"""python -m peatbed FOLDER COMMAND

put KEY VALUE    get KEY    delete KEY    count    scan [PREFIX]
serve [PORT]     speak the language of Redis
"""

import asyncio
import sys

from .disk import Disk
from .server import serve
from .store import Store
from .view import after


def main(folder: str = "", command: str = "", *args: str) -> None:
    if not command:
        sys.exit(__doc__)
    store = Store(Disk(folder))
    match command, *(arg.encode() for arg in args):
        case ["put", key, value]:
            store.put(key, value)
        case ["get", key]:
            value = store.get(key)
            print("(nothing)" if value is None else value.decode(errors="replace"))
        case ["delete", key]:
            store.delete(key)
        case ["scan", *prefix]:
            start = prefix[0] if prefix else b""
            for key, value in store.scan(start, after(start)):
                print(key.decode(errors="replace"), value.decode(errors="replace"))
        case ["serve", *port]:
            at = int(port[0]) if port else 6470
            print(f"listening on 127.0.0.1:{at}", flush=True)
            asyncio.run(serve(store, at))
        case ["count"]:
            print(sum(1 for _ in store.scan()))
        case _:
            sys.exit(__doc__)


try:
    main(*sys.argv[1:])
except KeyboardInterrupt:
    pass
```
:::

:::solution peatbed/commands.py
```python
"""What a client can ask for. Each command gets an attempt to read and write with, and returns its answer."""

import inspect
import time
from collections.abc import Callable
from struct import Struct

from .resp import Oops
from .store import Attempt

ENDS = Struct(">Q")  # in front of each value: when it ends, in milliseconds. 0 is never.
SMALLEST, LARGEST = -(1 << 63), (1 << 63) - 1
NO_NUMBER = "ERR value is not an integer or out of range"

COMMANDS: dict[str, tuple[Callable, int, float]] = {}


def command(function: Callable) -> Callable:
    """Its name is the name of the command, and its arguments say how many the client has to send."""
    _, *args = inspect.signature(function).parameters.values()
    least = sum(arg.default is arg.empty and arg.kind is not arg.VAR_POSITIONAL for arg in args)
    most = float("inf") if any(arg.kind is arg.VAR_POSITIONAL for arg in args) else len(args)
    COMMANDS[function.__name__.strip("_")] = (function, least, most)
    return function


def now() -> int:
    return time.time_ns() // 1_000_000


def is_over(stored: bytes) -> bool:
    return 0 < ENDS.unpack_from(stored)[0] <= now()


def load(attempt: Attempt, key: bytes) -> tuple[bytes, int] | tuple[None, int]:
    """The value, and when it ends. What's over isn't there, even if nobody has removed it yet."""
    stored = attempt.get(key)
    if stored is None or is_over(stored):
        return None, 0
    return stored[ENDS.size :], ENDS.unpack_from(stored)[0]


def save(attempt: Attempt, key: bytes, value: bytes, ends: int = 0) -> None:
    attempt.put(key, ENDS.pack(ends) + value)


def number(text: bytes) -> int:
    """Redis takes 12 and -3, but not +3, 007 or " 5"."""
    try:
        found = int(text)
    except ValueError:
        raise Oops(NO_NUMBER) from None
    if b"%d" % found != text or not SMALLEST <= found <= LARGEST:
        raise Oops(NO_NUMBER)
    return found


def find(name: bytes, args: list[bytes]) -> Callable:
    word = name.decode(errors="replace")
    if word.lower() not in COMMANDS:
        shown = "".join(f"'{arg.decode(errors='replace')}' " for arg in args)
        raise Oops(f"ERR unknown command '{word}'" + (f", with args beginning with: {shown}" if args else ""))
    function, least, most = COMMANDS[word.lower()]
    if not least <= len(args) <= most:
        raise Oops(f"ERR wrong number of arguments for '{word.lower()}' command")
    return function


@command
def ping(_, text: bytes | None = None):
    return "PONG" if text is None else text


@command
def echo(_, text: bytes):
    return text


@command
def get(attempt: Attempt, key: bytes):
    return load(attempt, key)[0]


@command
def set(attempt: Attempt, key: bytes, value: bytes, *options: bytes):
    only, lasts, words = b"", None, list(options)
    while words:
        word = words.pop(0).upper()
        if word in (b"NX", b"XX") and only in (b"", word):
            only = word
        elif word in (b"EX", b"PX") and words and not lasts:
            lasts = word, words.pop(0)
        else:
            raise Oops("ERR syntax error")
    ends = 0
    if lasts:
        ends = number(lasts[1]) * (1000 if lasts[0] == b"EX" else 1)
        if not 0 < ends <= LARGEST - now():
            raise Oops("ERR invalid expire time in 'set' command")
        ends += now()
    there = load(attempt, key)[0] is not None
    if only == b"NX" and there or only == b"XX" and not there:
        return None
    save(attempt, key, value, ends)
    return "OK"


@command
def del_(attempt: Attempt, first: bytes, *more: bytes):
    count = 0
    for key in (first, *more):
        if load(attempt, key)[0] is not None:
            attempt.delete(key)
            count += 1
    return count


@command
def exists(attempt: Attempt, first: bytes, *more: bytes):
    return sum(load(attempt, key)[0] is not None for key in (first, *more))


@command
def strlen(attempt: Attempt, key: bytes):
    return len(load(attempt, key)[0] or b"")


@command
def append(attempt: Attempt, key: bytes, more: bytes):
    value, ends = load(attempt, key)
    value = (value or b"") + more
    save(attempt, key, value, ends)
    return len(value)


@command
def incrby(attempt: Attempt, key: bytes, by: bytes):
    step = number(by)
    value, ends = load(attempt, key)
    total = number(b"0" if value is None else value) + step
    if not SMALLEST <= total <= LARGEST:
        raise Oops("ERR increment or decrement would overflow")
    save(attempt, key, b"%d" % total, ends)
    return total


@command
def incr(attempt: Attempt, key: bytes):
    return incrby(attempt, key, b"1")


@command
def decr(attempt: Attempt, key: bytes):
    return incrby(attempt, key, b"-1")


@command
def mget(attempt: Attempt, first: bytes, *more: bytes):
    return [load(attempt, key)[0] for key in (first, *more)]


@command
def mset(attempt: Attempt, key: bytes, value: bytes, *more: bytes):
    if len(more) % 2:
        raise Oops("ERR wrong number of arguments for 'mset' command")
    pairs = (key, value, *more)
    for n in range(0, len(pairs), 2):
        save(attempt, pairs[n], pairs[n + 1])
    return "OK"


@command
def expire(attempt: Attempt, key: bytes, seconds: bytes, *options: bytes):
    if options:
        raise Oops(f"ERR Unsupported option {options[0].decode(errors='replace')}")
    after, (value, _) = number(seconds), load(attempt, key)
    if abs(after) > LARGEST // 1000 - now():
        raise Oops("ERR invalid expire time in 'expire' command")
    if value is None:
        return 0
    if after <= 0:
        attempt.delete(key)
    else:
        save(attempt, key, value, now() + after * 1000)
    return 1


@command
def persist(attempt: Attempt, key: bytes):
    value, ends = load(attempt, key)
    if value is None or not ends:
        return 0
    save(attempt, key, value)
    return 1


@command
def ttl(attempt: Attempt, key: bytes):
    value, ends = load(attempt, key)
    if value is None:
        return -2
    return (ends - now() + 500) // 1000 if ends else -1


@command
def dbsize(attempt: Attempt):
    return sum(not is_over(stored) for _, stored in attempt.scan())
```
:::

:::solution peatbed/resp.py
```python
"""The language that Redis speaks: https://redis.io/docs/latest/develop/reference/protocol-spec/"""

from collections.abc import Iterator

LARGEST = 1 << 26  # bytes in one argument


class Rude(Exception):
    """Whoever is at the other end doesn't speak this language."""


class Parser:
    """Bytes come in pieces of any size. Commands come out when they're complete."""

    def __init__(self):
        self.data, self.at = bytearray(), 0

    def feed(self, data: bytes) -> Iterator[list[bytes]]:
        self.data += data
        while (command := self.command()) is not None:
            yield command
        del self.data[: self.at]
        self.at = 0

    def command(self) -> list[bytes] | None:
        begin = self.at
        count = self.number(b"*", 1 << 20)
        args = []
        while count is not None and len(args) < count:
            size = self.number(b"$", LARGEST)
            if size is None or len(self.data) < self.at + size + 2:
                count = None
            else:
                args.append(bytes(self.data[self.at : self.at + size]))
                self.at += size + 2
        if count is None:  # the rest is still on its way
            self.at = begin
            return None
        return args

    def number(self, kind: bytes, most: int) -> int | None:
        """A line such as *3 or $5."""
        end = self.data.find(b"\r\n", self.at, self.at + 32)
        if end < 0:
            if len(self.data) - self.at >= 32:
                raise Rude("a line that doesn't end")
            return None
        line = bytes(self.data[self.at : end])
        if line[:1] != kind or not line[1:].isdigit() or int(line[1:]) > most:
            raise Rude(f"expected {kind.decode()} and a number")
        self.at = end + 2
        return int(line[1:])


class Oops(Exception):
    """An answer that says what the client did wrong."""


def encode(answer, version: int) -> bytes:
    """Text is a short status, bytes are data."""
    match answer:
        case None:
            return b"_\r\n" if version == 3 else b"$-1\r\n"
        case int():
            return b":%d\r\n" % answer
        case str():
            return b"+%s\r\n" % answer.encode()
        case bytes():
            return b"$%d\r\n%s\r\n" % (len(answer), answer)
        case Oops():
            return b"-%s\r\n" % str(answer).replace("\r", " ").replace("\n", " ").encode()
        case list():
            return b"*%d\r\n" % len(answer) + b"".join(encode(one, version) for one in answer)
        case dict():
            flat = b"".join(encode(key, version) + encode(value, version) for key, value in answer.items())
            return (b"%%%d\r\n" % len(answer) if version == 3 else b"*%d\r\n" % (2 * len(answer))) + flat
    raise TypeError(answer)
```
:::

:::solution peatbed/server.py
```python
"""peatbed on the network. One thread runs all commands, so each of them is alone."""

import asyncio
from collections.abc import Coroutine

from .commands import find, is_over
from .resp import Oops, Parser, Rude, encode
from .store import Attempt, Broken, Store

SWEEP = 1000  # keys that are looked at in each round, to remove those that are over


class Client(asyncio.Protocol):
    def __init__(self, server: "Server"):
        self.server, self.parser, self.version = server, Parser(), 2
        self.queue: list[list[bytes]] | None = None  # between MULTI and EXEC
        self.failed = False

    def connection_made(self, transport: asyncio.Transport) -> None:
        self.transport = transport
        self.server.clients.add(self)

    def connection_lost(self, _) -> None:
        self.server.clients.discard(self)

    def data_received(self, data: bytes) -> None:
        answers = []
        try:
            for command in self.parser.feed(data):
                if command:
                    answers.append(encode(self.answer(command), self.version))
        except Rude as error:
            answers.append(encode(Oops(f"ERR Protocol error: {error}"), 2))
            self.server.send(self, b"".join(answers), last=True)
        except Broken as error:
            self.server.fail(error)
        else:
            self.server.send(self, b"".join(answers))

    def answer(self, command: list[bytes]):
        name, args = command[0].upper(), command[1:]
        if name in (b"MULTI", b"EXEC", b"DISCARD") and args:
            why = f"wrong number of arguments for '{name.decode().lower()}' command"
            if name == b"EXEC":  # whoever says this means to end it
                self.queue = None
                return Oops(f"EXECABORT Transaction discarded because of: {why}")
            self.failed = True
            return Oops(f"ERR {why}")
        if name == b"HELLO":
            if args and args[0] not in (b"2", b"3"):
                return Oops("NOPROTO unsupported protocol version")
            self.version = int(args[0]) if args else self.version
            return {b"server": b"peatbed", b"version": b"1.0", b"proto": self.version}
        if name == b"MULTI":
            if self.queue is not None:
                return Oops("ERR MULTI calls can not be nested")
            self.queue, self.failed = [], False
            return "OK"
        if name in (b"EXEC", b"DISCARD"):
            if self.queue is None:
                return Oops(f"ERR {name.decode()} without MULTI")
            queue, self.queue = self.queue, None
            if name == b"DISCARD":
                return "OK"
            if self.failed:
                return Oops("EXECABORT Transaction discarded because of previous errors.")
            return self.server.run(queue)
        if self.queue is not None:
            try:
                find(command[0], args)
            except Oops as error:
                self.failed = True
                return error
            self.queue.append(command)
            return "QUEUED"
        return self.server.run([command])[0]


class Server:
    def __init__(self, store: Store, end: asyncio.Future):
        self.store, self.end = store, end
        self.waiting: list[tuple[Client, bytes, bool]] = []
        self.settling = self.tidying = False
        self.place = b""  # where the sweeper is
        self.tasks: set[asyncio.Task] = set()
        self.clients: set[Client] = set()

    def run(self, commands: list[list[bytes]]) -> list:
        """All of them see the same moment, and their changes are written together."""
        attempt, answers = Attempt(self.store.view()), []
        for name, *args in commands:
            before = dict(attempt.changes)
            try:
                answers.append(find(name, args)(attempt, *args))
            except Oops as error:
                attempt.changes = before
                answers.append(error)
        if attempt.changes:
            self.store.add(list(attempt.changes.items()))
        return answers

    def send(self, client: Client, data: bytes, last: bool = False) -> None:
        """An answer has to wait until everything that it's based on is safe."""
        self.waiting.append((client, data, last))
        if not self.settling:
            if self.store.synced < self.store.written:
                self.settling = True
                self.start(self.settle())
            else:
                self.deliver(self.waiting)

    async def settle(self) -> None:
        """While the disk is busy, more answers pile up. The next sync is for all of them."""
        while self.store.synced < self.store.written:
            ready, self.waiting = self.waiting, []
            await asyncio.to_thread(self.store.settle)
            self.deliver(ready)
        self.deliver(self.waiting)
        self.settling = False
        if self.store.untidy and not self.tidying:
            self.tidying = True
            self.start(self.tidy())

    @staticmethod
    def deliver(ready: list[tuple[Client, bytes, bool]]) -> None:
        for client, data, last in ready:
            client.transport.write(data)
            if last:
                client.transport.close()
        ready.clear()

    async def tidy(self) -> None:
        while await asyncio.to_thread(self.store.tidy):
            pass
        self.tidying = False

    async def sweep(self) -> None:
        """Remove what's over. A few keys at a time, so that nobody has to wait."""
        while True:
            await asyncio.sleep(0.1)
            view, over, start = self.store.view(), [], self.place
            self.place = b""
            for n, (key, stored) in enumerate(view.scan(start)):
                if n == SWEEP:
                    self.place = key
                    break
                if is_over(stored):
                    over.append((key, None))
            if over:
                self.store.add(over)

    def start(self, work: Coroutine) -> None:
        task = asyncio.get_running_loop().create_task(work)
        self.tasks.add(task)
        task.add_done_callback(self.ended)

    def ended(self, task: asyncio.Task) -> None:
        self.tasks.discard(task)
        if not task.cancelled() and (error := task.exception()):
            self.fail(error)

    def fail(self, error: BaseException) -> None:
        """The disk is broken, or we have made a mistake. Nobody gets an answer that may be wrong: hang up."""
        if not self.end.done():
            self.end.set_exception(error)
        for client in self.clients:
            client.transport.abort()


async def serve(store: Store, port: int) -> None:
    loop = asyncio.get_running_loop()
    server = Server(store, loop.create_future())
    async with await loop.create_server(lambda: Client(server), "127.0.0.1", port):
        server.start(server.sweep())
        await server.end
```
:::

:::solution peatbed/store.py
```python
"""Keys and values that survive a power cut. The newest are in memory, all others in sorted files.

Level 0 has the tables as they came from memory. They overlap, so all of them may have to be asked. On each level
below, every key can only be in one table, and each level is ten times larger than the one above.
"""

import threading
from collections.abc import Callable, Iterator

from .disk import Disk
from .log import Change, frame, frames, pack, unpack
from .memory import Memory
from .merge import merge, pieces
from .state import load
from .table import Table, write_table
from .view import View

ROOM = 1 << 20  # bytes of changes in memory, before they become a table
CROWD = 4  # tables on level 0, before they're merged into level 1


class Broken(Exception):
    """The disk has failed. What's in memory may be more than what's on the disk, so nothing goes on from here."""


class Attempt:
    """Reads from a view, and remembers what it has seen. Writes nothing yet."""

    def __init__(self, view: View):
        self.view, self.seen, self.changes = view, {}, {}

    def get(self, key: bytes) -> bytes | None:
        if key in self.changes:
            return self.changes[key]
        value = self.seen[key] = self.view.get(key)
        return value

    def scan(self, start: bytes = b"", end: bytes | None = None) -> Iterator[tuple[bytes, bytes]]:
        """The view, with our own changes. What others add to this range meanwhile isn't noticed."""
        ours = sorted(change for change in self.changes.items() if change[0] >= start and (not end or change[0] < end))
        return ((key, value) for key, value in merge([ours, self.view.scan(start, end)]) if value is not None)

    def put(self, key: bytes, value: bytes) -> None:
        self.changes[key] = value

    def delete(self, key: bytes) -> None:
        self.changes[key] = None


class Store:
    def __init__(self, disk: Disk, room: int = ROOM):
        self.disk, self.room = disk, room
        self.writing, self.syncing = threading.Lock(), threading.Lock()
        self.written = self.synced = 0  # how many changes are in the file, and how many of them are safe
        self.broken = self.untidy = False
        self.state = load(disk)
        self.levels = [[Table(disk, name) for name in level] for level in self.state.levels]
        self.tidying, self.turn = threading.Lock(), {}
        self.memory = Memory()
        self.recover()

    def recover(self) -> None:
        """Read the log from the beginning. If the end is torn, cut it off: nobody was told that it's there."""
        name, whole = self.state.log, 0
        if name in self.disk.names():
            data = self.disk.read(name)
            for body, whole in frames(data):
                self.written = self.synced = self.written + 1
                self.memory.add(self.written, list(unpack(body)))
            if whole < len(data):
                self.disk.cut(name, whole)
        self.file = self.disk.append(name)
        self.file.sync()
        self.disk.sync()

    def view(self) -> View:
        with self.writing:
            return View(self.written, self.memory, self.levels)

    def get(self, key: bytes) -> bytes | None:
        return self.view().get(key)

    def scan(self, start: bytes = b"", end: bytes | None = None) -> Iterator[tuple[bytes, bytes]]:
        return self.view().scan(start, end)

    def put(self, key: bytes, value: bytes) -> None:
        self.write([(key, value)])

    def delete(self, key: bytes) -> None:
        self.write([(key, None)])

    def write(self, changes: list[Change], expected: dict[bytes, bytes | None] | None = None) -> bool:
        """All of them or none. When this comes back, they're safe.

        With `expected`, nothing is written unless these keys still have these values. Then the answer is False."""
        if not self.add(changes, expected):
            return False
        self.settle()
        while self.untidy and self.tidy():  # whoever fills the memory tidies up. The others go on.
            pass
        return True

    def add(self, changes: list[Change], expected: dict[bytes, bytes | None] | None = None) -> bool:
        """The first half of a write. Everybody can see the changes, but a power cut can still take them back."""
        record = frame(pack(changes))
        with self.writing:
            self.check()
            now = View(self.written, self.memory, self.levels)
            if expected and any(now.get(key) != value for key, value in expected.items()):
                return False
            self.tried(self.file.write, record)
            self.memory.add(self.written + 1, changes)
            self.written += 1
            if self.memory.size > self.room:
                with self.syncing:
                    self.tried(self.flush)
                    self.untidy = True
        return True

    def settle(self) -> None:
        """The second half. When this comes back, everything is safe that was added before."""
        added = self.written
        with self.syncing:
            if self.synced < added:  # else somebody's sync has taken ours along
                self.check()
                upto = self.written
                self.tried(self.file.sync)
                self.synced = upto

    def flush(self) -> None:
        """Memory becomes a table, and a new log begins. Until the state is saved, nothing has happened."""
        old, table = self.state.log, self.state.new_name("table")
        write_table(self.disk, table, self.memory.scan())
        self.state.log = self.state.new_name("log")
        file = self.disk.append(self.state.log)
        self.state.levels[0].insert(0, table)
        self.state.save(self.disk)
        self.levels = [[Table(self.disk, table), *self.levels[0]], *self.levels[1:]]
        self.memory = Memory()
        self.file.close()
        self.file, self.synced = file, self.written
        self.disk.remove(old)

    def job(self) -> tuple[int, list[Table], list[Table]] | None:
        """What to merge next: tables from one level, and those on the next one that have some of the same keys."""
        for n, level in enumerate(self.levels):
            if n == 0:
                chosen = level if len(level) >= CROWD else []
            elif sum(table.file.size for table in level) > CROWD * self.room * 10 ** (n - 1):
                turn = self.turn.get(n, 0) % len(level)  # one after the other, so that every key has its turn
                chosen, self.turn[n] = [level[turn]], turn + 1
            else:
                chosen = []
            if chosen:
                first, last = min(table.first for table in chosen), max(table.last for table in chosen)
                below = self.levels[n + 1] if n + 1 < len(self.levels) else []
                return n, chosen, [table for table in below if table.first <= last and first <= table.last]
        return None

    def tidy(self) -> bool:
        """Do one merge. Reading and writing go on meanwhile. False if there's nothing to do."""
        with self.tidying:
            self.untidy = False
            job = self.job()
            if not job:
                return False
            self.untidy = True
            self.check()
            self.tried(self.merge_into_next, *job)
            return True

    def merge_into_next(self, n: int, chosen: list[Table], below: list[Table]) -> None:
        old = [*chosen, *below]
        deepest = n + 2 >= len(self.levels)  # nothing older is left below, so a deletion has done its work
        made = []
        for piece in pieces(merge(old), 2 * self.room, keep_deleted=not deepest):
            with self.writing:
                name = self.state.new_name("table")
            write_table(self.disk, name, piece)
            made.append(Table(self.disk, name))
        with self.writing:
            levels = [[table for table in level if table not in old] for level in self.levels]
            if n + 1 == len(levels):
                levels.append([])
            levels[n + 1] = sorted([*levels[n + 1], *made], key=lambda table: table.first)
            self.state.levels = [[table.name for table in level] for level in levels]
            self.state.save(self.disk)
            self.levels = levels
        for table in old:
            self.disk.remove(table.name)

    def tried(self, action, *args) -> None:
        try:
            action(*args)
        except OSError as error:
            self.broken = True
            raise Broken(str(error)) from error

    def check(self) -> None:
        if self.broken:
            raise Broken("open the store again")

    def together[T](self, work: Callable[[Attempt], T]) -> T:
        """Read, think and write as if nobody else were there. `work` may run more than once."""
        while True:
            attempt = Attempt(self.view())
            result = work(attempt)
            if not attempt.changes or self.write(list(attempt.changes.items()), attempt.seen):
                return result

    def everything(self) -> dict[bytes, bytes]:
        return dict(self.scan())

    def close(self) -> None:
        self.file.close()
```
:::

:::solution tests/test_server.py
```python
import asyncio
import random
import threading
import time
import unittest

from lab.client import Client, line
from peatbed.pretend import Pretend
from peatbed.resp import Parser, Rude
from peatbed.server import serve
from peatbed.store import Broken, Store


class OnTheNetwork(unittest.TestCase):
    def setUp(self):
        self.disk = Pretend()
        self.store = Store(self.disk, room=5000)
        self.port = random.randrange(20_000, 30_000)
        self.end = None

        def work() -> None:
            try:
                asyncio.run(serve(self.store, self.port))
            except Broken as error:
                self.end = error

        self.server = threading.Thread(target=work, daemon=True)
        self.server.start()
        for _ in range(100):
            try:
                self.client = Client(self.port)
                break
            except ConnectionRefusedError:
                time.sleep(0.02)
        self.addCleanup(self.client.close)

    def test_the_commands(self):
        ask = self.client.ask
        self.assertEqual(ask("SET", "a", "1"), "+OK")
        self.assertEqual((ask("GET", "a"), ask("get", "nothing"), ask("INCR", "a")), (b"1", "$-1", ":2"))
        self.assertEqual((ask("SET", "a", "9", "NX"), ask("SET", "a", "9", "XX", "EX", "100")), ("$-1", "+OK"))
        self.assertEqual((ask("TTL", "a"), ask("PERSIST", "a"), ask("TTL", "a")), (":100", ":1", ":-1"))
        self.assertEqual(ask("INCR", "a", "b"), "-ERR wrong number of arguments for 'incr' command")

    def test_an_error_stays_on_its_line(self):
        self.assertTrue(self.client.ask("x\r\n+OK").startswith("-ERR unknown command 'x  +OK'"))
        self.assertEqual(self.client.ask("PING"), "+PONG")

    def test_a_transaction_is_one_write(self):
        ask = self.client.ask
        before = self.store.written
        self.assertEqual(
            [ask("MULTI"), ask("SET", "a", "x"), ask("INCR", "a"), ask("SET", "b", "2")][1:], ["+QUEUED"] * 3
        )
        self.assertEqual(self.store.written, before)
        self.assertEqual(ask("EXEC"), ["+OK", "-ERR value is not an integer or out of range", "+OK"])
        self.assertEqual((self.store.written, ask("MGET", "a", "b")), (before + 1, [b"x", b"2"]))
        self.assertEqual([ask("MULTI"), ask("NONSENSE")][1][:4], "-ERR")
        self.assertEqual(ask("EXEC"), "-EXECABORT Transaction discarded because of previous errors.")

    def test_what_is_over_goes_away(self):
        self.client.ask("SET", "a", "1", "PX", "30")
        self.assertEqual(self.client.ask("GET", "a"), b"1")
        time.sleep(0.05)
        self.assertEqual((self.client.ask("GET", "a"), self.client.ask("DBSIZE")), ("$-1", ":0"))
        time.sleep(0.3)
        self.assertEqual(self.store.everything(), {})

    def test_no_answer_before_the_disk_has_it(self):
        """Many clients, and the power goes. Whatever was answered has to be there."""
        dice, answered = random.Random(1), {}

        def work(who: int) -> None:
            client = Client(self.port)
            self.addCleanup(client.close)
            try:
                for n in range(10_000):
                    client.ask("SET", f"{who}/{n}", "x")
                    answered[b"%d/%d" % (who, n)] = True
            except (OSError, ValueError, AttributeError):
                pass

        crowd = [threading.Thread(target=work, args=[who]) for who in range(8)]
        [thread.start() for thread in crowd]
        time.sleep(0.3)
        before = dict(answered)
        found = Store(self.disk.crash(dice)).everything()
        self.assertGreater(len(before), 100)
        self.assertEqual(before.keys() - found.keys(), set())
        self.store.broken = True  # ends the server
        [thread.join() for thread in crowd]

    def test_a_broken_disk_ends_the_server(self):
        self.store.file.sync = lambda: (_ for _ in ()).throw(OSError(5, "Input/output error"))
        self.client.socket.sendall(line("SET", "a", "1"))
        self.assertEqual(self.client.file.read(), b"")
        self.server.join(2)
        self.assertIsInstance(self.end, Broken)


class Parsing(unittest.TestCase):
    def test_in_pieces_of_any_size(self):
        dice = random.Random(1)
        commands = [[dice.randbytes(dice.randrange(50)) for _ in range(dice.randrange(1, 5))] for _ in range(300)]
        data, parser, found = b"".join(line(*command) for command in commands), Parser(), []
        while data:
            size = dice.randrange(1, 200)
            found += parser.feed(data[:size])
            data = data[size:]
        self.assertEqual(found, commands)

    def test_rude_ones(self):
        for data in (b"GET / HTTP/1.1\r\n", b"*1\r\n+3\r\n", b"*-1\r\n", b"*1\r\n$99999999999\r\n", b"*" + b"1" * 40):
            with self.assertRaises(Rude):
                list(Parser().feed(data))
```
:::

:::solution lab/client.py
```python
"""Just enough of a client to talk to both."""

import socket


def line(*args: str | bytes) -> bytes:
    parts = [arg.encode() if isinstance(arg, str) else arg for arg in args]
    return b"*%d\r\n" % len(parts) + b"".join(b"$%d\r\n%s\r\n" % (len(part), part) for part in parts)


class Client:
    def __init__(self, port: int):
        self.socket = socket.create_connection(("127.0.0.1", port))
        self.file = self.socket.makefile("rb")

    def close(self) -> None:
        self.file.close()
        self.socket.close()

    def ask(self, *args: str | bytes):
        self.socket.sendall(line(*args))
        return self.read()

    def read(self):
        """The answer as it is, without making it nicer."""
        first = self.file.readline().rstrip(b"\r\n")
        kind, rest = first[:1], first[1:]
        if kind == b"$" and rest != b"-1":
            return self.file.read(int(rest) + 2)[:-2]
        if kind == b"*":
            return [self.read() for _ in range(int(rest))]
        return first.decode()
```
:::

:::solution lab/hello.py
```python
"""The usual Redis library for Python doesn't notice who it's talking to.  pip install redis; python -m lab.hello"""

import redis

server = redis.Redis(port=6470, decode_responses=True)
print(server.set("team/ada", "on call", ex=3600), server.get("team/ada"), server.ttl("team/ada"))
with server.pipeline() as pipe:  # MULTI and EXEC
    print(pipe.incr("visits").mget("team/ada", "team/zoe").execute())
server.delete("team/ada", "visits")
```
:::

:::solution lab/race.py
```python
"""How fast are the two, if nothing may get lost?  python -m lab.race"""

import multiprocessing
import selectors
import time

from .client import Client, line

CLIENTS, SECONDS = 50, 3


def crowd(port: int, word: str, seconds: float, total) -> None:
    """Fifty clients in one process. Each sends its next command when it has its answer."""
    waiting = selectors.DefaultSelector()
    commands = {"SET": [line("SET", f"key/{n}", "v" * 100) for n in range(1000)]}
    commands["GET"] = [line("GET", f"key/{n}") for n in range(1000)]
    clients = [Client(port) for _ in range(CLIENTS)]
    for client in clients:
        waiting.register(client.socket, selectors.EVENT_READ)
        client.socket.sendall(commands[word][0])
    count, end = 0, time.monotonic() + seconds
    while time.monotonic() < end:
        for key, _ in waiting.select(0.1):
            key.fileobj.recv(4096)
            count += 1
            key.fileobj.sendall(commands[word][count % 1000])
    total.value = count


if __name__ == "__main__":
    print(f"{'':<10}{'SET':>10}{'GET':>10}   a second, with {CLIENTS} clients")
    for name, port in (("Redis", 6471), ("peatbed", 6470)):
        row = f"{name:<10}"
        for word in ("SET", "GET"):
            total = multiprocessing.Value("q")
            process = multiprocessing.Process(target=crowd, args=[port, word, SECONDS, total])
            process.start()
            process.join()
            row += f"{total.value / SECONDS:>10,.0f}"
        print(row, flush=True)
```
:::

:::solution lab/twins.py
```python
"""The same random commands for Redis and for peatbed. Every answer has to be the same.  python -m lab.twins [SEED]"""

import random
import sys
from collections import Counter

from .client import Client

KEYS = ["a", "b", "c", "counter", "", "\r\n"]
VALUES = ["", "0", "7", "-3", "+3", "007", " 5", "9223372036854775807", "-9223372036854775808", "text", "\x00\r\n"]
WORDS = [
    "GET",
    "SET",
    "DEL",
    "EXISTS",
    "STRLEN",
    "APPEND",
    "INCRBY",
    "INCR",
    "DECR",
    "MGET",
    "MSET",
    "EXPIRE",
    "PERSIST",
]
WORDS += ["TTL", "DBSIZE", "ECHO", "PING", "MULTI", "EXEC", "DISCARD", "nonsense"]


def sensible(dice: random.Random) -> list[str]:
    word, key, value = dice.choice(WORDS), dice.choice(KEYS), dice.choice(VALUES)
    match word:
        case "SET":
            options = [
                [],
                [],
                ["NX"],
                ["XX"],
                ["EX", "1000"],
                ["PX", "500000", "nx"],
                ["EX", "0"],
                ["EX"],
                ["NX", "XX"],
            ]
            return [word, key, value, *dice.choice(options)]
        case "APPEND" | "INCRBY":
            return [word, key, value]
        case "EXPIRE":
            return [word, key, dice.choice(["1000", "0", "-1", "x", "99999999999999999"])]
        case "MSET":
            return [word, key, value, dice.choice(KEYS), dice.choice(VALUES)]
        case "MGET" | "DEL" | "EXISTS":
            return [word, key, *dice.sample(KEYS, dice.randrange(3))]
        case "DBSIZE" | "PING" | "MULTI" | "EXEC" | "DISCARD":
            return [word]
    return [word, key]


def main(seed: str = "1") -> None:
    dice, twins, kinds, different = random.Random(int(seed)), [Client(6471), Client(6470)], Counter(), 0
    for twin in twins:
        twin.ask("DEL", *KEYS)
        if twin.ask("DBSIZE") != ":0":
            sys.exit("Both have to be empty at the beginning.")
    for n in range(50_000):
        command = sensible(dice)
        if dice.random() < 0.05:  # one argument too many, or one missing
            command = dice.choice([command[:-1] or ["PING"], [*command, "more"]])
        redis, ours = (twin.ask(*command) for twin in twins)
        kinds["error" if str(redis).startswith("-") else "answer"] += 1
        if redis != ours:
            different += 1
            if different <= 10:
                print(f"{n}: {command}\n  Redis:   {redis}\n  peatbed: {ours}")
    print(f"{kinds['answer']:,} answers and {kinds['error']:,} errors compared, {different} are different")


main(*sys.argv[1:])
```
:::

Not needed any more: `lab/bank.py`.

## Self-check

> [!CHECK]
> - Why can't a parser assume that one piece is one command?
> - What's dangerous about repeating somebody's words in an error?
> - Why does an answer to `GET` have to wait for the disk?
> - What does a comparison with the original find that your own tests don't?

## Checkpoint

peatbed is a server that others can use. In F3.6 it gets documents and indexes, as you know them from MongoDB. And then it lives two thousand lives, and in one of them it turned out that everything you've built so far had a hole.
