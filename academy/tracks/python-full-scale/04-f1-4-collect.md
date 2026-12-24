---
title: "F1.4: Ask the whole network at once"
group: "Level 1: Solid (flintcheck)"
summary: Fetch configurations over SSH from many devices at the same time, with timeouts, careful second tries, and failures that never stop the rest.
decks: [python]
labs: [python-functions]
tags: [python, device-management]
---
## What you'll build

```text
$ flintcheck collect --inventory lab/run/inventory.toml --ssh-option=-Flab/run/ssh_config
branch-r2: no change
edge-r1: no change
core-sw1: 5 changes
  - enable secret 9 (hidden)
  - snmp-server community (hidden) RO
  + enable secret 9 (hidden)
    interface GigabitEthernet1/0/3
  +   shutdown
    line vty 5 15
  +   access-class MGMT in
lab-r9: FAILED, ssh: connect to host 127.0.0.1 port 2299: Connection refused
3 of 4 devices answered
```

You don't need any routers. A script starts three real SSH servers on your computer, and each answers with one of our configurations.

## What you'll learn

- Threads, for work that is mostly waiting
- What a timeout is really for
- Which failures deserve a second try, and which don't
- `Protocol`: saying what you need, and not who provides it
- Failures as values instead of exceptions

## Step 1: somebody has to do the talking

There are Python packages for SSH. We'll use the `ssh` program that's already on your computer. Your keys, your known hosts and your `~/.ssh/config` then work as they always do, and security updates arrive with the system.

```python
@dataclass(frozen=True, slots=True)
class SshSource:
    """Runs the ssh program, so your keys, known hosts and ~/.ssh/config work as they always do."""
    timeout: float = 60
    options: tuple[str, ...] = ()
    command: str = "show running-config"

    def fetch(self, target: Target) -> str:
        arguments = ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=10",
                     *self.options, "-p", str(target.port), "-l", target.user, "--", target.host, self.command]
        try:
            done = subprocess.run(arguments, stdin=subprocess.DEVNULL, capture_output=True, timeout=self.timeout,
                                  encoding="utf-8", errors="replace", check=False)
        except subprocess.TimeoutExpired:
            raise FetchError(f"no answer after {self.timeout:g} seconds", again=False) from None
        if done.returncode == 255:      # ssh itself failed, not the command on the device
            reason = (done.stderr.strip().splitlines() or ["ssh failed"])[-1]
            refused = "Permission denied" in reason or "Host key verification failed" in reason
            raise FetchError(reason, again=not refused)
        return done.stdout
```

Every option has a reason:

- `BatchMode=yes`: never ask for a password. At three in the morning nobody is there to type one, and the program would hang.
- `StrictHostKeyChecking=yes`: if the device's key is unknown or different, stop. Something that pretends to be your router would otherwise get a login from you.
- `--` ends the options. Whatever comes next is an address, even if it starts with `-`.
- The arguments are a **list**. No shell sees them, so nothing in them can be taken as a command.

> [!PITFALL]
> An address such as `-oProxyCommand=reboot` in the list of devices would make `ssh` run a program. `--` protects us from that, and `inventory.py` refuses such names as well. When text from a file becomes part of a command, always ask what the worst text would do.

## Step 2: say what you need

The rest of the program shouldn't care that it's SSH. It needs *something that can fetch a configuration*:

```python
class Source(Protocol):
    """Anything that can get the configuration of a device."""
    def fetch(self, target: Target) -> str: ...
```

A `Protocol` describes a shape. `SshSource` never mentions `Source`. It has a method `fetch` that fits, and mypy checks that it does. In the tests, a class of six lines fits just as well:

```python
class FakeSource:
    """Answers from a dict. An exception in a list of answers is raised."""
    def __init__(self, answers: dict[str, list[str | FetchError]]):
        self.answers = answers

    def fetch(self, target: Target) -> str:
        answer = self.answers[target.name].pop(0)
        if isinstance(answer, FetchError):
            raise answer
        return answer
```

This is why the program has an edge. In the tests, the network is a dictionary. We can let a device fail on the first try and work on the second, which is hard to arrange with a real one.

## Break it: one after the other

A loop over all devices is correct, and it's slow. `bench.py`, in [the files](#the-files), has 40 devices that answer in 0.3 seconds, and 3 that don't answer for 5 seconds:

```text
  1 at once:  27.0 s
  4 at once:   6.8 s
 16 at once:   5.0 s
 43 at once:   5.0 s
```

More than half of the 27 seconds went into three devices that never answered. That's typical: in a loop, **the broken ones decide how long it takes**.

The program does almost nothing in that time. It waits. While one thread waits for the network, Python lets another one run, and so threads are a good fit. For work that keeps the processor busy, they'd bring nearly nothing.

16 at once is as good as 43, because then the slowest device is all that's left. Every connection costs something, on your side and on theirs. Take the smallest number that's good enough.

## Step 3: many at once, and nobody falls

```python
def collect(source: Source, targets: Sequence[Target], workers: int = 16, attempts: int = 2,
            sleep: Callable[[float], None] = time.sleep) -> Iterator[Fetched | Failed]:
    """The answers in the order in which they arrive."""
    pool = ThreadPoolExecutor(max_workers=workers)
    try:
        jobs = [pool.submit(fetch_one, source, target, attempts, sleep) for target in targets]
        for job in as_completed(jobs):
            yield job.result()
    finally:
        pool.shutdown(cancel_futures=True)      # after Ctrl+C, don't start on the rest
```

`as_completed` gives you each answer as soon as it's there, in whatever order. And since `collect` is a generator, the program can store and show the first answers while others are still on their way.

The `finally` is for Ctrl+C, and for errors in the code that uses the answers. Devices that haven't been asked yet are left alone.

Now, what happens when one device fails? If the thread raised an exception, `job.result()` would raise it again, right in the middle of the loop. The loop would be over, and with it the other 199 devices. So a failure isn't an exception here. It's an **answer**:

```python
@dataclass(frozen=True, slots=True)
class Fetched:
    target: Target
    text: str


@dataclass(frozen=True, slots=True)
class Failed:
    target: Target
    reason: str


def fetch_one(source: Source, target: Target, attempts: int, sleep: Callable[[float], None]) -> Fetched | Failed:
    for attempt in range(1, attempts + 1):
        try:
            return Fetched(target, source.fetch(target))
        except FetchError as e:
            if not e.again or attempt == attempts:
                return Failed(target, str(e))
            sleep(2 ** attempt)
    raise ValueError("attempts must be at least 1")
```

`collect` returns `Fetched | Failed`, and whoever uses it has to look at which one it is. mypy insists: a `Failed` has no `text`.

> [!TIP]
> When to raise and when to return? Raise when the caller can't go on. Return a value when failure is one of the normal outcomes. With 200 devices, one that's switched off is an ordinary night.

## Step 4: try again, but not always

Look at `again` in `FetchError`. A connection that was refused may work in two seconds, when the device has finished restarting. A wrong key won't be right in two seconds.

Trying again has a price that's easy to forget. Many devices lock an account after a few failed logins. A program that stubbornly repeats "Permission denied" on 200 devices **locks you out of your own network**. So: only when it could help, only a few times, and with a pause that grows.

The pause is `sleep(2 ** attempt)`, and `sleep` is a parameter. The test passes in a list's `append`. It takes no time, and at the end the list shows how long the program would have waited:

```python
def outcome(answers: list[str | FetchError]) -> tuple[Fetched | Failed, list[float]]:
    waited: list[float] = []
    [result] = collect(FakeSource({"r1": answers}), [target("r1")], sleep=waited.append)
    return result, waited


def test_one_dead_device_does_not_stop_the_others():
    source = FakeSource({"r1": ["one"], "r2": [FetchError("no route", again=False)], "r3": ["three"]})
    results = {r.target.name: r for r in collect(source, [target(n) for n in ("r1", "r2", "r3")])}
    assert results["r1"].text == "one" and results["r3"].text == "three"
    assert results["r2"] == Failed(target("r2"), "no route")


def test_a_second_try_only_when_it_could_help():
    assert outcome([FetchError("reset", again=True), "text"]) == (Fetched(target("r1"), "text"), [2])
    assert outcome([FetchError("denied", again=False), "text"]) == (Failed(target("r1"), "denied"), [])
    assert outcome([FetchError("reset", again=True)] * 2) == (Failed(target("r1"), "reset"), [2])
```

And there's a timeout for everything. `ConnectTimeout` covers a device that isn't there. The `timeout` of `subprocess.run` covers one that connects, starts to talk, and stops in the middle. Without the second one, a single sick device could hold up the job for ever.

## Step 5: only one thread touches the database

The threads fetch, and nothing else. All the saving happens in the main program:

```python
def run_collect(args: argparse.Namespace) -> int:
    targets = read_inventory(args.inventory.read_text(encoding="utf-8"))
    source = SshSource(timeout=args.timeout, options=tuple(args.ssh_option))
    failed = 0
    with Store(args.db) as store:
        for answer in collect(source, targets):
            if isinstance(answer, Failed):
                reason = answer.reason
            else:
                try:
                    show_saved(save(store, answer.text, datetime.now(UTC), expected=answer.target.name))
                    continue
                except ConfigError as e:
                    reason = str(e)
            print(f"{answer.target.name}: FAILED, {reason}", file=sys.stderr)
            failed += 1
    print(f"{len(targets) - failed} of {len(targets)} devices answered")
    return BROKEN if failed else OK
```

If you tried to save inside the threads, `sqlite3` would stop you:

```text
sqlite3.ProgrammingError: SQLite objects created in a thread can only be used in that same thread.
```

You can switch that check off. Don't. This division, where **many fetch and one writes**, makes most of the difficult questions about threads go away. `FetchError`, `Fetched` and `Failed` can't be changed after they're made, so nothing is shared that two threads could spoil.

There's one more check, in `save`:

```python
    if expected is not None and device.name != expected:
        raise WrongDevice(f"asked {expected}, and {device.name} answered")
```

Addresses get reused. If `edge-r1` is replaced and its old address now belongs to `core-sw2`, we'd store the wrong configuration under the wrong name, and report 300 changes. Ask who's answering.

## Step 6: a network on your computer

`lab/network.sh`, in [the files](#the-files), starts three SSH servers that only your computer can reach. Each one runs a single command when somebody logs in, which prints a configuration. You need the OpenSSH server. macOS has it, and on Ubuntu or WSL it's `sudo apt install openssh-server`.

```bash
bash lab/network.sh start
flintcheck collect --inventory lab/run/inventory.toml --ssh-option=-Flab/run/ssh_config
cp later/core-sw1.cfg lab/run/          # somebody works on the switch
flintcheck collect --inventory lab/run/inventory.toml --ssh-option=-Flab/run/ssh_config
bash lab/network.sh stop
```

Add a fourth device to `lab/run/inventory.toml` with a port where nobody listens, such as 2299. That gives you the failure from the top of this page.

The script was tested on Linux. On real devices, use an account that may only read, and a key that's for this program alone.

## Practice

**1.** Why does `SshSource` treat a timeout as "don't try again", although the device might only be slow?

:::answer
The timeout is 60 seconds. A second try could cost another 60, and it holds one of the 16 places all that time. The job runs again tomorrow night, or in five minutes if you start it by hand. For a program with only a few devices you might decide differently, and that's fine, as long as it's a decision.
:::

**2.** How does `test_devices_are_asked_at_the_same_time` prove what its name says, without measuring time?

:::hint
Read what a [`threading.Barrier`](https://docs.python.org/3/library/threading.html#barrier-objects) does, or run the test with `workers=4`.
:::

:::answer
A `Barrier(5)` lets nobody through until five threads are waiting at it. If the devices were asked one after the other, the first would wait there for the other four, who never come, and after 5 seconds the test fails. Tests that measure time fail on slow computers. This one can't.
:::

**3.** Another program already saves your configurations into a folder. Write a source that takes them from there.

:::solution
```python
@dataclass(frozen=True, slots=True)
class FolderSource:
    """Configurations that another program already saved, one file for each device."""
    folder: Path

    def fetch(self, target: Target) -> str:
        try:
            return (self.folder / f"{target.name}.cfg").read_text(encoding="utf-8", errors="replace")
        except OSError as e:
            raise FetchError(f"{e.filename}: {e.strerror}", again=False) from e
```

Nothing else changes: `collect(FolderSource(Path("configs")), targets)`. That's what the `Protocol` was for.
:::

## The files

:::solution src/flintcheck/collect.py
```python
"""Fetch the configuration of many devices at the same time. One that fails never stops the others."""
import subprocess
import time
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Protocol

from .inventory import Target


class FetchError(RuntimeError):
    def __init__(self, message: str, again: bool):
        super().__init__(message)
        self.again = again              # could it work if we tried once more?


class Source(Protocol):
    """Anything that can get the configuration of a device."""
    def fetch(self, target: Target) -> str: ...


@dataclass(frozen=True, slots=True)
class SshSource:
    """Runs the ssh program, so your keys, known hosts and ~/.ssh/config work as they always do."""
    timeout: float = 60
    options: tuple[str, ...] = ()
    command: str = "show running-config"

    def fetch(self, target: Target) -> str:
        arguments = ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=10",
                     *self.options, "-p", str(target.port), "-l", target.user, "--", target.host, self.command]
        try:
            done = subprocess.run(arguments, stdin=subprocess.DEVNULL, capture_output=True, timeout=self.timeout,
                                  encoding="utf-8", errors="replace", check=False)
        except subprocess.TimeoutExpired:
            raise FetchError(f"no answer after {self.timeout:g} seconds", again=False) from None
        if done.returncode == 255:      # ssh itself failed, not the command on the device
            reason = (done.stderr.strip().splitlines() or ["ssh failed"])[-1]
            refused = "Permission denied" in reason or "Host key verification failed" in reason
            raise FetchError(reason, again=not refused)
        return done.stdout


@dataclass(frozen=True, slots=True)
class Fetched:
    target: Target
    text: str


@dataclass(frozen=True, slots=True)
class Failed:
    target: Target
    reason: str


def fetch_one(source: Source, target: Target, attempts: int, sleep: Callable[[float], None]) -> Fetched | Failed:
    for attempt in range(1, attempts + 1):
        try:
            return Fetched(target, source.fetch(target))
        except FetchError as e:
            if not e.again or attempt == attempts:
                return Failed(target, str(e))
            sleep(2 ** attempt)
    raise ValueError("attempts must be at least 1")


def collect(source: Source, targets: Sequence[Target], workers: int = 16, attempts: int = 2,
            sleep: Callable[[float], None] = time.sleep) -> Iterator[Fetched | Failed]:
    """The answers in the order in which they arrive."""
    pool = ThreadPoolExecutor(max_workers=workers)
    try:
        jobs = [pool.submit(fetch_one, source, target, attempts, sleep) for target in targets]
        for job in as_completed(jobs):
            yield job.result()
    finally:
        pool.shutdown(cancel_futures=True)      # after Ctrl+C, don't start on the rest
```
:::

:::solution src/flintcheck/inventory.py
```python
"""Which devices there are, and how to reach them."""
import re
import tomllib
from dataclasses import dataclass

NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]*")        # can't start with "-", which ssh would take as an option


class InventoryError(ValueError):
    """The list of devices has a mistake in it."""


@dataclass(frozen=True, slots=True)
class Target:
    name: str
    host: str
    user: str
    port: int = 22


def read_inventory(text: str) -> list[Target]:
    try:
        data = tomllib.loads(text)
        user, rows = data["user"], data["device"]
        targets = [Target(row["name"], row["host"], row.get("user", user), row.get("port", 22)) for row in rows]
    except tomllib.TOMLDecodeError as e:
        raise InventoryError(f"not a TOML file: {e}") from e
    except KeyError as e:
        raise InventoryError(f"{e} is missing") from e
    for target in targets:
        for word in (target.name, target.host, target.user):
            if not isinstance(word, str) or not NAME.fullmatch(word):
                raise InventoryError(f"{target.name}: {word!r} can't be a name or an address")
        if type(target.port) is not int or not 0 < target.port < 65536:
            raise InventoryError(f"{target.name}: {target.port!r} isn't a port")
    names = [target.name for target in targets]
    if twice := {name for name in names if names.count(name) > 1}:
        raise InventoryError(f"listed twice: {', '.join(sorted(twice))}")
    return targets
```
:::

:::solution src/flintcheck/history.py
```python
"""Remember a configuration, if there's anything new in it."""
from dataclasses import dataclass
from datetime import datetime

from .config import ConfigError, parse
from .device import read_device
from .diff import Change, compare
from .store import Store


class WrongDevice(ConfigError):
    """The configuration belongs to a different device than the one we asked."""


@dataclass(frozen=True, slots=True)
class Saved:
    device: str
    first: bool
    changes: list[Change]


def save(store: Store, text: str, now: datetime, expected: str | None = None) -> Saved:
    device = read_device(parse(text))       # refuses half a configuration before we touch the database
    if expected is not None and device.name != expected:
        raise WrongDevice(f"asked {expected}, and {device.name} answered")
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
from .collect import Failed, SshSource, collect
from .config import ConfigError, parse
from .device import Device, read_device
from .diff import Change, compare, hide_secrets
from .history import Saved, save
from .inventory import InventoryError, read_inventory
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

    command = commands.add_parser("collect", help="fetch configurations over SSH, and show what changed")
    command.add_argument("--inventory", type=Path, default=Path("inventory.toml"))
    command.add_argument("--db", type=Path, default=Path("flintcheck.db"))
    command.add_argument("--timeout", type=float, default=60, help="seconds for each device")
    command.add_argument("--ssh-option", action="append", default=[], help="passed on to ssh, such as -Fmy_config")
    command.set_defaults(run=run_collect)

    command = commands.add_parser("log", help="every change to a device, the newest first")
    command.add_argument("device")
    command.add_argument("--db", type=Path, default=Path("flintcheck.db"))
    command.set_defaults(run=run_log)

    args = parser.parse_args(argv)
    try:
        return int(args.run(args))
    except (OSError, PolicyError, InventoryError, StoreError) as e:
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


def run_collect(args: argparse.Namespace) -> int:
    targets = read_inventory(args.inventory.read_text(encoding="utf-8"))
    source = SshSource(timeout=args.timeout, options=tuple(args.ssh_option))
    failed = 0
    with Store(args.db) as store:
        for answer in collect(source, targets):
            if isinstance(answer, Failed):
                reason = answer.reason
            else:
                try:
                    show_saved(save(store, answer.text, datetime.now(UTC), expected=answer.target.name))
                    continue
                except ConfigError as e:
                    reason = str(e)
            print(f"{answer.target.name}: FAILED, {reason}", file=sys.stderr)
            failed += 1
    print(f"{len(targets) - failed} of {len(targets)} devices answered")
    return BROKEN if failed else OK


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

:::solution lab/network.sh
```bash
#!/bin/bash
# Three SSH servers on this computer that answer like routers. Usage: network.sh start | stop
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
run="$here/run"

if [ "${1:-}" = stop ]; then
    for file in "$run"/*.pid; do kill "$(cat "$file")"; done
    exit
fi
[ "${1:-}" = start ] || { echo "usage: network.sh start | stop" >&2; exit 2; }

mkdir -p "$run"
[ -f "$run/id" ] || ssh-keygen -q -t ed25519 -N '' -f "$run/id"
[ -f "$run/host" ] || ssh-keygen -q -t ed25519 -N '' -f "$run/host"
printf 'user = "%s"\n' "$(id -un)" > "$run/inventory.toml"
: > "$run/known_hosts"
port=2201
for name in edge-r1 core-sw1 branch-r2; do
    cp "$here/../configs/$name.cfg" "$run/"
    cat > "$run/$name.conf" <<END
Port $port
ListenAddress 127.0.0.1
HostKey $run/host
AuthorizedKeysFile $run/id.pub
StrictModes no
PasswordAuthentication no
KbdInteractiveAuthentication no
PidFile $run/$name.pid
ForceCommand cat "$run/$name.cfg"
END
    "$(command -v sshd || echo /usr/sbin/sshd)" -f "$run/$name.conf"
    echo "[127.0.0.1]:$port $(cut -d' ' -f1,2 "$run/host.pub")" >> "$run/known_hosts"
    printf '\n[[device]]\nname = "%s"\nhost = "127.0.0.1"\nport = %s\n' "$name" "$port" >> "$run/inventory.toml"
    port=$((port + 1))
done
cat > "$run/ssh_config" <<END
IdentityFile "$run/id"
UserKnownHostsFile "$run/known_hosts"
LogLevel ERROR
END
echo "three devices are listening; the inventory is $run/inventory.toml"
```
:::

:::solution tests/test_collect.py
```python
import threading
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flintcheck.collect import Failed, Fetched, FetchError, SshSource, collect
from flintcheck.config import ConfigError
from flintcheck.history import save
from flintcheck.inventory import InventoryError, Target, read_inventory
from flintcheck.store import Store


def target(name: str) -> Target:
    return Target(name, f"{name}.example.net", "ada")


class FakeSource:
    """Answers from a dict. An exception in a list of answers is raised."""
    def __init__(self, answers: dict[str, list[str | FetchError]]):
        self.answers = answers

    def fetch(self, target: Target) -> str:
        answer = self.answers[target.name].pop(0)
        if isinstance(answer, FetchError):
            raise answer
        return answer


def outcome(answers: list[str | FetchError]) -> tuple[Fetched | Failed, list[float]]:
    waited: list[float] = []
    [result] = collect(FakeSource({"r1": answers}), [target("r1")], sleep=waited.append)
    return result, waited


def test_one_dead_device_does_not_stop_the_others():
    source = FakeSource({"r1": ["one"], "r2": [FetchError("no route", again=False)], "r3": ["three"]})
    results = {r.target.name: r for r in collect(source, [target(n) for n in ("r1", "r2", "r3")])}
    assert results["r1"].text == "one" and results["r3"].text == "three"
    assert results["r2"] == Failed(target("r2"), "no route")


def test_a_second_try_only_when_it_could_help():
    assert outcome([FetchError("reset", again=True), "text"]) == (Fetched(target("r1"), "text"), [2])
    assert outcome([FetchError("denied", again=False), "text"]) == (Failed(target("r1"), "denied"), [])
    assert outcome([FetchError("reset", again=True)] * 2) == (Failed(target("r1"), "reset"), [2])


def test_devices_are_asked_at_the_same_time():
    everyone_is_here = threading.Barrier(5, timeout=5)

    class Meeting:
        def fetch(self, target: Target) -> str:
            everyone_is_here.wait()         # only goes on when five threads wait at once
            return ""
    assert len(list(collect(Meeting(), [target(f"r{n}") for n in range(5)], workers=5))) == 5


def fake_ssh(folder: Path, monkeypatch: pytest.MonkeyPatch, script: str) -> None:
    program = folder / "ssh"
    program.write_text(f"#!/bin/sh\n{script}\n")
    program.chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}:/usr/bin:/bin")


def test_what_we_ask_ssh_to_do(tmp_path, monkeypatch):
    fake_ssh(tmp_path, monkeypatch, 'printf "%s\\n" "$@"')
    words = SshSource().fetch(Target("r1", "192.0.2.1", "ada", 2222)).split("\n")
    assert words[-7:] == ["2222", "-l", "ada", "--", "192.0.2.1", "show running-config", ""]
    assert "StrictHostKeyChecking=yes" in words


@pytest.mark.parametrize("script, message, again", [
    ("echo 'connect to host: Connection refused' >&2; exit 255", "Connection refused", True),
    ("echo 'ada@r1: Permission denied (publickey).' >&2; exit 255", "Permission denied", False),
    ("echo 'Host key verification failed.' >&2; exit 255", "Host key", False),
    ("exec sleep 5", "no answer after 0.2 seconds", False),
])
def test_how_ssh_fails(tmp_path, monkeypatch, script, message, again):
    fake_ssh(tmp_path, monkeypatch, script)
    with pytest.raises(FetchError, match=message) as caught:
        SshSource(timeout=0.2 if "sleep" in script else 10).fetch(target("r1"))
    assert caught.value.again is again


def test_the_wrong_device_is_not_stored(tmp_path):
    with Store(tmp_path / "t.db") as store:
        with pytest.raises(ConfigError, match="asked r1, and r2 answered"):
            save(store, "hostname r2\nend\n", datetime.now(UTC), expected="r1")
        assert store.history("r2") == []


@pytest.mark.parametrize("text, message", [
    ('user = "ada"\n[[device]]\nname = "r1"\nhost = "-oProxyCommand=reboot"', "can't be a name or an address"),
    ('user = "ada"\n[[device]]\nname = "r1"', "'host' is missing"),
    ('user = "ada"\n[[device]]\nname = "r1"\nhost = "h"\nport = 99999', "isn't a port"),
    ('user = "ada"\ndevice = [{name = "r1", host = "a"}, {name = "r1", host = "b"}]', "listed twice: r1"),
])
def test_mistakes_in_the_inventory(text, message):
    with pytest.raises(InventoryError, match=message):
        read_inventory(text)
```
:::

:::solution bench.py
```python
"""40 devices that answer in 0.3 s, and 3 that never do."""
import sys, time
from flintcheck.collect import FetchError, collect
from flintcheck.inventory import Target
class Slow:
    def fetch(self, target):
        if target.port < 4:
            time.sleep(5); raise FetchError("no answer", again=False)
        time.sleep(0.3); return ""
targets = [Target(f"r{n}", "h", "u", n) for n in range(1, 44)]
for workers in (1, 4, 16, 43):
    start = time.perf_counter(); n = len(list(collect(Slow(), targets, workers=workers)))
    print(f"{workers:3} at once: {time.perf_counter() - start:5.1f} s")
```
:::

## Self-check

> [!CHECK]
> - Why do threads help here, and when wouldn't they?
> - Why is a failed device a value and not an exception?
> - Which failures get a second try, and what could go wrong if all of them did?
> - Which thread writes to the database?

## Checkpoint

The network comes to you now. The last step is to need you no longer. Next: [F1.5: Every night, without you](/tracks/python-full-scale/f1-5-nightly).
