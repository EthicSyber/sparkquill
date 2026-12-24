---
title: "F2.2: Time is an input"
group: "Level 2: Running (beaconwatch)"
summary: Check on a steady beat that never drifts, only raise the alarm when it's real, and test a whole day of the program in one second.
decks: [python]
labs: [python-functions]
tags: [python]
---
## What you'll build

```text
$ beaconwatch lab/quick.toml
09:16:53 shop is down after 0:00:03: status 503
09:16:58 shop is up after 0:00:05: status 200
```

Two lines for one outage, although there were many checks. No line for a single failure. And a test that plays a full day, with bad luck and a real outage in it, in about a second.

## What you'll learn

- A schedule that stays on its grid, whatever happens
- Spreading work out, in a way that's the same after every restart
- A **state machine** as a pure function
- An event loop with its own clock, for testing code that sleeps

## Break it: the obvious loop

```python
while True:
    result = await check(target)
    if not result.ok:
        alarm(result)
    await asyncio.sleep(30)
```

Let it run for a day with 20 targets. Each check takes 1.7 seconds, and 1 in 100 fails for no reason, as happens on any real network:

```text
2726 checks for each target instead of 2880
582 alarms, and nothing was ever wrong
20 checks in the first second
```

There are three faults in six lines:

- **It drifts.** 30 seconds of sleep plus 1.7 seconds of checking makes 31.7. Over a day, 154 checks are missing. "Every 30 seconds" was never true.
- **It cries wolf.** After 582 false alarms, nobody will look at the 583rd, which is real.
- **It stampedes.** All targets are checked in the same moment, followed by 30 seconds of nothing.

## Step 1: a grid instead of a pause

```python
def first_delay(target: Target) -> float:
    """Somewhere in the first interval. It depends on the name only, so it's the same after every restart."""
    return zlib.crc32(target.name.encode()) / 2**32 * target.every


async def watch(target: Target, check: Check, handle: Handle) -> None:
    """Check for ever, on a fixed grid of times."""
    loop = asyncio.get_running_loop()
    due = loop.time() + first_delay(target)
    while True:
        await asyncio.sleep(due - loop.time())
        await handle(await check(target))
        late = loop.time() - due
        due += target.every * max(1, math.ceil(late / target.every))       # leave out what we've missed


async def watch_all(targets: list[Target], check: Check, handle: Handle) -> None:
    async with asyncio.TaskGroup() as group:
        for target in targets:
            group.create_task(watch(target, check, handle), name=f"watch {target.name}")
```

`due` is when the check **should** begin. It's worked out from the last `due`, not from the current time. So a check that takes longer only makes the next sleep shorter, and the error can't add up.

What if a check takes 70 seconds, and the interval is 30? Two turns have been missed. Doing them now, quickly, one after the other, helps nobody. `math.ceil` finds the next place on the grid that lies in the future.

`first_delay` gives each target its own place in the first interval. It could be a random number. But then every restart would shuffle the whole schedule, and two runs would never be alike. The number is worked out from the name, so it's always the same.

> [!PITFALL]
> Python has a function `hash`. For strings it gives **different numbers in each process**, on purpose, to protect dictionaries from attackers. For anything that must be the same tomorrow, use something fixed like `zlib.crc32` or `hashlib`.

Each target has a task of its own, and they all live in one task group. If our own code has a bug, the group ends all of them, and the program stops with an error. That sounds harsh. The alternative is a monitor that quietly watches 19 of 20 targets.

## Step 2: when is it really down?

```python
@dataclass(frozen=True, slots=True)
class Health:
    state: State = "unknown"
    since: datetime | None = None           # when the state began
    streak: int = 0                         # results in a row that speak against the state
    streak_began: datetime | None = None


@dataclass(frozen=True, slots=True)
class Event:
    target: str
    state: State
    at: datetime                            # the first result of the streak, not the one that settled it
    detail: str
    lasted: float | None                    # how many seconds the state before this one had lasted


def observe(health: Health, result: Result) -> tuple[Health, Event | None]:
    speaks_for: State = "up" if result.ok else "down"
    if speaks_for == health.state:
        return (health if health.streak == 0 else replace(health, streak=0, streak_began=None)), None
    streak = health.streak + 1
    began = health.streak_began or result.at
    if health.state == "unknown" and result.ok:
        return Health("up", result.at), None            # nobody wants a message for this
    if streak < (UP_AFTER if result.ok else DOWN_AFTER):
        return replace(health, streak=streak, streak_began=began), None
    lasted = (began - health.since).total_seconds() if health.since else None
    return Health(speaks_for, began), Event(result.target, speaks_for, began, result.detail, lasted)
```

A target is `unknown`, `up` or `down`, and only certain steps lead from one to another:

```text
              good                    3 bad in a row
  unknown ------------> up  ---------------------------> down
      |                  ^                                 ^ |
      |                  +---------- 2 good in a row ------|-+
      +--------------------- 3 bad in a row ---------------+
```

Such a thing is called a **state machine**, and nearly every program has some, often hidden in five `if`s in different files. Here it's one function without side effects. The old health and a result go in. The new health comes out, and an event if something happened.

- **3 failures in a row**, not one. If 1 in 100 fails by chance, three in a row is one in a million.
- **2 good ones** before we believe that it's back. A service that's starting up often answers once and falls over again.
- The event has the time of the **first** failure in the row, since that's when the trouble began. We only became sure a minute later.

It costs something: you hear about a real outage 60 to 90 seconds later. That's a decision, and it belongs in a constant at the top of the file, where people can see it.

Since `observe` is pure, its tests can be read like a table:

```python
@pytest.mark.parametrize("pattern, expected", [
    ("......", []),
    ("..x..xx..x", []),                             # never three in a row
    ("..xxx", [("down", 2)]),
    ("..xxxxxxxx", [("down", 2)]),                  # one message, not one for each check
    ("..xxx.xxx.x", [("down", 2)]),                 # a single good answer doesn't make it well
    ("..xxx..", [("down", 2), ("up", 5)]),
    ("xxx..", [("down", 0), ("up", 3)]),            # already down when we started
    ("..xx.xxx", [("down", 5)]),
])
def test_when_to_speak_up(pattern, expected):
    assert [(e.state, (e.at - START).seconds // 30) for e in events(pattern)] == expected
```

## Step 3: test a day in one second

How do you test that nothing drifts over a day? You can't wait for a day. You could replace `asyncio.sleep` in the test, but then you'd test something that's no longer your program.

There's a better place to step in. When all tasks are asleep, the loop asks the operating system: "wake me when there's news from the network, or after 28.3 seconds." This call is `select(timeout)`. We give the loop a selector that doesn't wait. It **moves the clock**:

```python
"""An event loop whose clock jumps. When everybody is asleep, it's at once time for the first to wake up."""
import asyncio
import selectors


class JumpingSelector:
    """Stands between the loop and the real selector. The loop calls select(timeout) when it has nothing to do."""
    def __init__(self) -> None:
        self.real = selectors.DefaultSelector()
        self.now = 0.0

    def select(self, timeout: float | None):
        ready = self.real.select(0)
        if ready:
            return ready
        if timeout is None:
            raise RuntimeError("everybody waits, and nobody will ever wake them")
        self.now += timeout
        return []

    def __getattr__(self, name: str):
        return getattr(self.real, name)


class FastLoop(asyncio.SelectorEventLoop):
    def __init__(self) -> None:
        self.jumping = JumpingSelector()
        super().__init__(self.jumping)

    def time(self) -> float:
        return self.jumping.now


def run_fast(main):
    """Like asyncio.run, but a week takes a moment. Only for code that sleeps: no threads and no network."""
    with asyncio.Runner(loop_factory=FastLoop) as runner:
        return runner.run(main)
```

For the program, nothing is different. It sleeps for 30 seconds, and afterwards the clock says that 30 seconds have passed. The order in which tasks wake up is exact, and it's the same every time.

It also finds a mistake for you. If all tasks wait and nobody has set an alarm, the timeout is `None`. In real life that program would hang for ever. Here it raises an error.

```python
def test_a_day_has_2880_checks_and_they_do_not_drift():
    world = World(takes=lambda name: 1.7)
    world.run([target("shop")], DAY)
    starts = world.starts["shop"]
    assert len(starts) == 2880
    assert all(abs(start - (starts[0] + 30 * n)) < 1e-6 for n, start in enumerate(starts))
```

2,880 checks, each within a millionth of a second of where it should be, tested in 0.07 seconds.

And now everything together. 20 targets, a full day, 1% bad luck, and one outage that's real:

```python
def test_a_day_with_bad_luck_and_one_real_outage():
    """20 targets, 1 in 100 checks fails for no reason, and the shop is really down for 10 minutes."""
    luck = random.Random(1)

    def ok(name: str, now: float) -> bool:
        return luck.random() > 0.01 and not (name == "t7" and 40_000 <= now < 40_600)
    world = World(ok=ok)
    world.run([target(f"t{n}") for n in range(20)], DAY)
    healths: dict[str, Health] = {}
    found = []
    for result in world.results:
        healths[result.target], event = observe(healths.get(result.target, Health()), result)
        found += [event] if event else []
    assert [(e.target, e.state) for e in found] == [("t7", "down"), ("t7", "up")]
    assert abs(found[1].lasted - 600) <= 30
```

57,600 checks, about 580 of them failures by chance, and exactly two events. The naive version had 582 alarms.

> [!NOTE]
> The random numbers have a **seed**, so the test plays the same day every time. A test that fails once a week teaches people to press "run again".

This trick has a limit: it's only for code that sleeps. Threads and real networks don't know about our clock. That's one more reason to keep the parts with the interesting logic free of both.

## Step 4: put it together

```python
async def forever(targets: list[Target]) -> None:
    healths: dict[str, Health] = {}

    async def handle(result: Result) -> None:
        healths[result.target], event = observe(healths.get(result.target, Health()), result)
        if event:
            show(event)

    async with new_session() as session:
        await watch_all(targets, Checker(session), handle)
```

`healths` is a dictionary that many tasks change, and there's no lock. Look for an `await` between reading the old health and storing the new one. There's none, so nobody can get in between.

Try it with the world from F2.1:

```bash
beaconwatch lab/quick.toml
curl -X POST localhost:8900/switch/shop/off     # in another terminal
curl -X POST localhost:8900/switch/shop/on
```

## Practice

**1.** In `watch`, someone replaces the last line with `due = loop.time() + target.every`. Which test fails, and why?

:::answer
`test_a_day_has_2880_checks_and_they_do_not_drift`. The next check is now counted from the end of the last one, so each turn adds the 1.7 seconds that the check took. The drift is back.
:::

**2.** After the first failure we wait for the next turn, and with an interval of 5 minutes that's a long time to be unsure. Change `watch` so that it looks again after 5 seconds while there are doubts, and goes back to its grid afterwards.

:::hint
`handle` knows about the health. It could return whether there are doubts.
:::

:::solution
```python
async def watch(target: Target, check: Check, handle: Callable[[Result], Awaitable[bool]]) -> None:
    """`handle` says whether it has doubts. Then the next check comes soon, and the grid stays as it was."""
    loop = asyncio.get_running_loop()
    due = loop.time() + first_delay(target)
    while True:
        await asyncio.sleep(due - loop.time())
        doubts = await handle(await check(target))
        while doubts and loop.time() + SOON < due + target.every:
            await asyncio.sleep(SOON)
            doubts = await handle(await check(target))
        late = loop.time() - due
        due += target.every * max(1, math.ceil(late / target.every))
```

With a service that fails between second 100 and 118, the checks start at 0, 30, 60, 90, **95.1, 100.2**, 120 and 150. The grid hasn't moved.

In `handle`, return `health.streak > 0`. Run the day with bad luck again, too. Checks that follow each other quickly are more likely to fail together, so perhaps you'll want 4 failures in a row now.
:::

**3.** Your own network connection drops for five minutes. What does beaconwatch say?

:::solution
That everything is down, with one message for each target. It's looking in the wrong direction. Before you raise the alarm, ask whether it's you:

```python
def probably_us(healths: Iterable[Health]) -> bool:
    """When nearly everything fails at the same moment, look at your own network first."""
    known = [h for h in healths if h.state != "unknown"]
    failing = sum(h.state == "down" or (h.state == "up" and h.streak > 0) for h in known)
    return len(known) >= 5 and failing > 0.8 * len(known)
```

What to do with the answer is your choice. You could hold the events back for a while and send a single one that says "we can't reach anything".
:::

## The files

:::solution src/beaconwatch/health.py
```python
"""Is it up or down? A pure function: the health so far and one result go in, the new health comes out."""
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Literal

from .checks import Result

type State = Literal["unknown", "up", "down"]
DOWN_AFTER = 3          # this many failures in a row, because one can be bad luck
UP_AFTER = 2


@dataclass(frozen=True, slots=True)
class Health:
    state: State = "unknown"
    since: datetime | None = None           # when the state began
    streak: int = 0                         # results in a row that speak against the state
    streak_began: datetime | None = None


@dataclass(frozen=True, slots=True)
class Event:
    target: str
    state: State
    at: datetime                            # the first result of the streak, not the one that settled it
    detail: str
    lasted: float | None                    # how many seconds the state before this one had lasted


def observe(health: Health, result: Result) -> tuple[Health, Event | None]:
    speaks_for: State = "up" if result.ok else "down"
    if speaks_for == health.state:
        return (health if health.streak == 0 else replace(health, streak=0, streak_began=None)), None
    streak = health.streak + 1
    began = health.streak_began or result.at
    if health.state == "unknown" and result.ok:
        return Health("up", result.at), None            # nobody wants a message for this
    if streak < (UP_AFTER if result.ok else DOWN_AFTER):
        return replace(health, streak=streak, streak_began=began), None
    lasted = (began - health.since).total_seconds() if health.since else None
    return Health(speaks_for, began), Event(result.target, speaks_for, began, result.detail, lasted)
```
:::

:::solution src/beaconwatch/schedule.py
```python
"""When to check. Each target has a task of its own, so a slow one never holds up the others."""
import asyncio
import math
import zlib
from collections.abc import Awaitable, Callable

from .checks import Check, Result
from .targets import Target

type Handle = Callable[[Result], Awaitable[None]]


def first_delay(target: Target) -> float:
    """Somewhere in the first interval. It depends on the name only, so it's the same after every restart."""
    return zlib.crc32(target.name.encode()) / 2**32 * target.every


async def watch(target: Target, check: Check, handle: Handle) -> None:
    """Check for ever, on a fixed grid of times."""
    loop = asyncio.get_running_loop()
    due = loop.time() + first_delay(target)
    while True:
        await asyncio.sleep(due - loop.time())
        await handle(await check(target))
        late = loop.time() - due
        due += target.every * max(1, math.ceil(late / target.every))       # leave out what we've missed


async def watch_all(targets: list[Target], check: Check, handle: Handle) -> None:
    async with asyncio.TaskGroup() as group:
        for target in targets:
            group.create_task(watch(target, check, handle), name=f"watch {target.name}")
```
:::

:::solution src/beaconwatch/cli.py
```python
import argparse
import asyncio
import contextlib
import sys
from datetime import timedelta
from pathlib import Path

from .checks import Checker, Result, check_all, new_session
from .health import Event, Health, observe
from .schedule import watch_all
from .targets import Target, TargetError, read_targets


async def once(targets: list[Target]) -> list[Result]:
    async with new_session() as session:
        return await check_all(targets, Checker(session))


async def forever(targets: list[Target]) -> None:
    healths: dict[str, Health] = {}

    async def handle(result: Result) -> None:
        healths[result.target], event = observe(healths.get(result.target, Health()), result)
        if event:
            show(event)

    async with new_session() as session:
        await watch_all(targets, Checker(session), handle)


def show(e: Event) -> None:
    after = f" after {timedelta(seconds=round(e.lasted))}" if e.lasted is not None else ""
    print(f"{e.at.astimezone():%H:%M:%S} {e.target} is {e.state}{after}: {e.detail}", flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="beaconwatch", description="Watch services day and night.")
    parser.add_argument("targets", type=Path, help="a TOML file")
    parser.add_argument("--once", action="store_true", help="check everything once, and stop")
    args = parser.parse_args(argv)
    try:
        targets = read_targets(args.targets.read_text(encoding="utf-8"))
    except (OSError, TargetError) as e:
        print(f"{args.targets}: {e}", file=sys.stderr)
        return 2
    if not args.once:
        with contextlib.suppress(KeyboardInterrupt):
            asyncio.run(forever(targets))
        return 0
    results = asyncio.run(once(targets))
    for r in results:
        print(f"{'ok  ' if r.ok else 'DOWN'} {r.target:<14} {r.ms:7.0f} ms  {r.detail}")
    return 0 if all(r.ok for r in results) else 1
```
:::

:::solution tests/test_schedule.py
```python
import asyncio
import random
from datetime import UTC, datetime, timedelta

import pytest
from fastclock import run_fast

from beaconwatch.checks import Result
from beaconwatch.health import Event, Health, observe
from beaconwatch.schedule import first_delay, watch, watch_all
from beaconwatch.targets import Target

START = datetime(2026, 12, 7, tzinfo=UTC)
DAY = 86400


def target(name: str, every: float = 30) -> Target:
    return Target(name, "tcp", "a:1", every, 10, "", 14)


class World:
    """Answers checks in simulated time. `takes` is how long a check needs, `ok` decides how it ends."""
    def __init__(self, takes=lambda name: 0.1, ok=lambda name, now: True):
        self.takes, self.ok = takes, ok
        self.starts: dict[str, list[float]] = {}
        self.results: list[Result] = []

    async def check(self, target: Target) -> Result:
        now = asyncio.get_running_loop().time()
        self.starts.setdefault(target.name, []).append(now)
        await asyncio.sleep(self.takes(target.name))
        return Result(target.name, START + timedelta(seconds=now), self.ok(target.name, now), 1, "")

    async def handle(self, result: Result) -> None:
        self.results.append(result)

    def run(self, targets: list[Target], seconds: float) -> None:
        async def main() -> None:
            with pytest.raises(TimeoutError):
                async with asyncio.timeout(seconds):
                    await watch_all(targets, self.check, self.handle)
        run_fast(main())


def test_a_day_has_2880_checks_and_they_do_not_drift():
    world = World(takes=lambda name: 1.7)
    world.run([target("shop")], DAY)
    starts = world.starts["shop"]
    assert len(starts) == 2880
    assert all(abs(start - (starts[0] + 30 * n)) < 1e-6 for n, start in enumerate(starts))


def test_a_slow_check_leaves_out_turns_and_stays_on_the_grid():
    world = World(takes=lambda name: 70)
    world.run([target("shop")], 600)
    starts = world.starts["shop"]
    assert [round(start - starts[0]) for start in starts] == [0, 90, 180, 270, 360, 450, 540]


def test_a_slow_target_does_not_hold_up_the_others():
    world = World(takes=lambda name: 25 if name == "slow" else 0.1)
    world.run([target("slow"), target("shop")], 3600)
    assert len(world.starts["shop"]) == len(world.starts["slow"]) == 120


def test_checks_are_spread_over_the_interval():
    delays = [first_delay(target(f"t{n}")) for n in range(3000)]
    seconds = [sum(second <= d < second + 1 for d in delays) for second in range(30)]
    assert min(seconds) > 60 and max(seconds) < 140


def test_an_error_in_our_own_code_ends_everything():
    async def broken(result: Result) -> None:
        raise KeyError("a bug")
    with pytest.raises(ExceptionGroup) as caught:
        run_fast(watch_all([target("a"), target("b")], World().check, broken))
    assert caught.group_contains(KeyError)


def results(pattern: str) -> list[Result]:
    """'..x' is good, good, bad, 30 seconds apart."""
    return [Result("shop", START + timedelta(seconds=30 * n), c == ".", 1, "") for n, c in enumerate(pattern)]


def events(pattern: str) -> list[Event]:
    health, found = Health(), []
    for result in results(pattern):
        health, event = observe(health, result)
        found += [event] if event else []
    return found


@pytest.mark.parametrize("pattern, expected", [
    ("......", []),
    ("..x..xx..x", []),                             # never three in a row
    ("..xxx", [("down", 2)]),
    ("..xxxxxxxx", [("down", 2)]),                  # one message, not one for each check
    ("..xxx.xxx.x", [("down", 2)]),                 # a single good answer doesn't make it well
    ("..xxx..", [("down", 2), ("up", 5)]),
    ("xxx..", [("down", 0), ("up", 3)]),            # already down when we started
    ("..xx.xxx", [("down", 5)]),
])
def test_when_to_speak_up(pattern, expected):
    assert [(e.state, (e.at - START).seconds // 30) for e in events(pattern)] == expected


def test_an_outage_has_a_length():
    assert events("..xxxx..")[1].lasted == 120


def test_a_day_with_bad_luck_and_one_real_outage():
    """20 targets, 1 in 100 checks fails for no reason, and the shop is really down for 10 minutes."""
    luck = random.Random(1)

    def ok(name: str, now: float) -> bool:
        return luck.random() > 0.01 and not (name == "t7" and 40_000 <= now < 40_600)
    world = World(ok=ok)
    world.run([target(f"t{n}") for n in range(20)], DAY)
    healths: dict[str, Health] = {}
    found = []
    for result in world.results:
        healths[result.target], event = observe(healths.get(result.target, Health()), result)
        found += [event] if event else []
    assert [(e.target, e.state) for e in found] == [("t7", "down"), ("t7", "up")]
    assert abs(found[1].lasted - 600) <= 30


def test_watch_waits_for_its_turn():
    async def main() -> float:
        async def stop(result: Result) -> None:
            raise StopAsyncIteration
        try:
            await watch(target("shop"), World().check, stop)
        except StopAsyncIteration:
            return asyncio.get_running_loop().time()
    assert run_fast(main()) == pytest.approx(first_delay(target("shop")) + 0.1)
```
:::

:::solution lab/quick.toml
```toml
[defaults]
every = 1
timeout = 0.5

[[target]]
name = "shop"
http = "http://127.0.0.1:8900/switch/shop"

[[target]]
name = "search"
http = "http://127.0.0.1:8900/ok/search"
```
:::

:::solution The naive day: naive.py
```python
"""A simulated day of the obvious loop: sleep 30 seconds after each check, and shout at each failure."""
import asyncio
import random
import sys

sys.path.insert(0, "tests")
from fastclock import run_fast

luck = random.Random(1)
starts: list[float] = []
alarms = 0


async def naive_watch() -> None:
    global alarms
    while True:
        starts.append(asyncio.get_running_loop().time())
        await asyncio.sleep(1.7)                            # the check
        if luck.random() < 0.01:                            # 1 in 100 fails for no reason
            alarms += 1
        await asyncio.sleep(30)


async def day() -> None:
    try:
        async with asyncio.timeout(86400), asyncio.TaskGroup() as group:
            for _ in range(20):
                group.create_task(naive_watch())
    except TimeoutError:
        pass

run_fast(day())
print(f"{len(starts) // 20} checks for each target instead of 2880")
print(f"{alarms} alarms, and nothing was ever wrong")
print(f"{sum(s < 1 for s in starts)} checks in the first second")
```
:::

## Self-check

> [!CHECK]
> - Why does the obvious loop drift, and what does `due` do differently?
> - What does a pure state machine make easy?
> - What does our selector do instead of waiting?
> - Why is there no lock around `healths`?

## Checkpoint

beaconwatch keeps time and keeps calm. But everything it knows is in memory. Next: [F2.3: Nothing gets lost](/tracks/python-full-scale/f2-3-storage).
