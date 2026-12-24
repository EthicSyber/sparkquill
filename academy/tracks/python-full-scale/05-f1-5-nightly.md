---
title: "F1.5: Every night, without you"
group: "Level 1: Solid (flintcheck)"
summary: Put fetching, remembering and checking into one nightly job, write a report people will read, and add tests that guard the program's shape.
decks: [python]
labs: [python-security-toolkit]
tags: [python, device-management, hardening]
---
## What you'll build

```text
$ flintcheck nightly --html report.html --json report.json
4 devices: 8 open findings, 1 changed, 2 not reached
$ echo $?
2
```

And `report.html`, with the worst device at the top:

```text
branch-r2
  Not reached: ssh: connect to host 127.0.0.1 port 2203: Connection refused. What follows is from 2026-12-24 08:57.
  high     27       line vty 0 4 accepts logins from any address                      access-class <list> in
  high     27       line vty 0 4 accepts telnet, which sends passwords as plain text  transport input ssh
  ...
core-sw1
  Changes
  - snmp-server community (hidden) RO
  + line vty 5 15 > access-class MGMT in
  ...
edge-r1
  Nothing to report.
lab-r9
  Not reached: ssh: connect to host 127.0.0.1 port 2299: Connection refused. There's no earlier copy.
```

## What you'll learn

- Joining parts that don't know each other
- Honest reports: what do you say about something you couldn't check?
- Safe HTML, and files that are never half written
- **Approved output**: testing a whole page without writing a hundred asserts
- A test that guards the architecture
- Shipping: a package, CI, and a job for every night

## Step 1: one function that joins it all

You have `collect`, `save` and `audit`. None of them knows the others. `nightly.py` brings them together, and it's short:

```python
def nightly(store: Store, targets: Sequence[Target], answers: Iterable[Fetched | Failed], policy: Policy,
            now: datetime) -> Report:
    failures: dict[str, str] = {}
    changes: dict[str, list[Change]] = {}
    for answer in answers:
        name = answer.target.name
        if isinstance(answer, Failed):
            failures[name] = answer.reason
            continue
        try:
            changes[name] = save(store, answer.text, now, expected=name).changes
        except ConfigError as e:
            failures[name] = str(e)
    return Report(now, [review(store, t.name, failures.get(t.name), changes.get(t.name, []), policy, now)
                        for t in targets])


def review(store: Store, name: str, failure: str | None, changes: list[Change], policy: Policy,
           now: datetime) -> DeviceReport:
    """Check our newest copy. If the device wasn't reached tonight, that's an older one."""
    latest = next(iter(store.history(name, limit=1)), None)
    if latest is None:
        return DeviceReport(name, None, failure, [], [])
    findings = audit(read_device(parse(latest.text)), policy, now.date())
    return DeviceReport(name, latest.seen_at, failure, changes, findings)
```

Look at what goes **into** `nightly`: the answers, the policy, the time. It doesn't start any SSH, and it doesn't read a file. So a test can play two whole nights in a few milliseconds.

The most interesting part is `review`. What do you write about a device that didn't answer? There are three possibilities:

| | What the reader sees | What the reader thinks |
|---|---|---|
| leave it out | 3 devices, all fine | all is well (wrong) |
| only show the error | "not reached" | what was wrong there again? |
| show the error, and check the newest copy | "not reached, this is from yesterday" plus findings | what's true |

The third is a little more work, and it's the only one that never misleads. That's why `DeviceReport` has both `failure` and `seen_at`.

> [!NOTE]
> This is the same thought as in F1.1, where we refused half a configuration. A program that checks things must be able to say "I don't know". If it can't, its "all is well" means nothing.

## Step 2: a report is data first

```python
@dataclass(frozen=True, slots=True)
class DeviceReport:
    name: str
    seen_at: datetime | None            # how old our copy is; None if we never had one
    failure: str | None                 # why the device couldn't be reached this time
    changes: Sequence[Change]
    findings: Sequence[Finding]

    def open(self, at_least: Severity = Severity.LOW) -> list[Finding]:
        return [f for f in self.findings if not f.accepted and f.severity >= at_least]


@dataclass(frozen=True, slots=True)
class Report:
    made_at: datetime
    devices: Sequence[DeviceReport]

    def summary(self) -> str:
        findings = sum(len(d.open()) for d in self.devices)
        changed = sum(bool(d.changes) for d in self.devices)
        failed = sum(d.failure is not None for d in self.devices)
        return f"{len(self.devices)} devices: {findings} open findings, {changed} changed, {failed} not reached"
```

First comes an object that has everything. Then there are two small functions, `to_json` and `to_html`, that turn it into text. If somebody wants a mail or a chat message tomorrow, that's a third function, and `nightly` doesn't change.

The JSON has a `format` with a version in it. Other programs will read it, and one day you'll want to change it.

In the HTML, one rule is more important than looks:

```python
for d in sorted(report.devices, key=lambda d: (-sum(f.severity for f in d.open()), d.name)):
    yield f"<h2>{escape(d.name)}</h2>"
    if d.failure:
        copy = f"What follows is from {d.seen_at:%Y-%m-%d %H:%M}." if d.seen_at else "There's no earlier copy."
        yield f'<p class="failure">Not reached: {escape(d.failure)}. {copy}</p>'
    if d.changes:
        lines = "\n".join(escape(f"{c.sign} {' > '.join([*c.path, hide_secrets(c.line)])}") for c in d.changes)
        yield f"<h3>Changes</h3>\n<pre>{lines}</pre>"
```

**Everything that comes from outside goes through `escape`.** A description on an interface is text that somebody typed into a router. If it's `<script>...</script>`, and you put it into a page as it is, that somebody runs a program in your browser. A configuration doesn't look like an attacker's input, and that's exactly why it works as one.

```python
def test_text_from_a_device_cannot_become_html(tmp_path):
    config = "hostname r1\ninterface <script>alert(1)</script>\nend\n"
    with Store(tmp_path / "t.db") as store:
        target = Target("r1", "192.0.2.1", "ada")
        page = to_html(nightly(store, [target], [Fetched(target, config)], Policy(), NIGHT))
    assert "&lt;script&gt;" in page and "<script" not in page
```

## Step 3: write files whole

```python
def write_private(path: Path, text: str) -> None:
    """The whole file or the old one, never half. Only the owner may read it (mkstemp sees to that)."""
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with open(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(temporary, path)
    except BaseException:
        os.unlink(temporary)
        raise
```

If the program is stopped while writing, or the disk is full, a plain `write_text` leaves half a report. Here the text goes into a temporary file first. `os.replace` then puts it in place in a single step: whoever opens `report.html` gets the old one or the new one. The temporary file is in the **same folder**, since the trick only works within one disk.

## Step 4: approved output

How do you test a web page? You could write asserts for the title, the table, the third line. It's boring to write, and it misses everything you didn't think of.

Instead, play the two nights, look at the result **once**, with your own eyes, and keep it:

```python
@pytest.mark.parametrize("write, name", [(to_html, "report.html"), (to_json, "report.json")])
def test_the_report_is_the_one_we_approved(tmp_path, write, name):
    with Store(tmp_path / "t.db") as store:
        text = write(two_nights(store))
    if os.environ.get("ACCEPT"):
        (EXPECTED / name).write_text(text, encoding="utf-8")
    assert text == (EXPECTED / name).read_text(encoding="utf-8")
```

```bash
ACCEPT=1 uv run pytest          # write the files in tests/expected
git diff tests/expected         # and now read what changed!
```

From now on, any change in the output makes the test fail, and `git diff` shows you exactly which. If you wanted it, accept it.

This only works when the same input always gives the same output. No clock, no random numbers, no order that depends on which thread was faster. That's why `nightly` lists the devices in the order of the inventory, and not in the order in which they answered.

> [!PITFALL]
> The test is only as good as your reading. If you run `ACCEPT=1` whenever something is red, you have a test that can't fail.

## Break it: the shape rots

In F1.1 you decided that the core never touches the outside world. Imagine it's half a year later and late in the evening. A rule needs a list of bad passwords, and the quickest way is to open a file inside `rules.py`. It works. All 90 tests pass. The next person sees it and does the same.

No single step is a disaster. After ten of them the core can't be tested without files, and nobody remembers when that happened. A rule that's only written in a document gets broken. So write it as a test:

```python
"""The core decides and never touches the outside world. This test keeps it that way."""
import ast
from pathlib import Path

import pytest

import flintcheck

FOLDER = Path(flintcheck.__file__).parent
CORE = ["config", "device", "policy", "rules", "audit", "diff", "inventory", "report"]
OUTSIDE = {"os", "sys", "pathlib", "sqlite3", "subprocess", "tempfile", "time", "socket", "argparse",
           "store", "collect", "history", "nightly", "cli"}


@pytest.mark.parametrize("module", CORE)
def test_the_core_does_not_import_the_outside_world(module):
    tree = ast.parse((FOLDER / f"{module}.py").read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {name.name.split(".")[0] for name in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add((node.module or "").split(".")[0])
    assert not imported & OUTSIDE


def test_every_module_is_on_one_side():
    assert {p.stem for p in FOLDER.glob("*.py")} - set(CORE) - OUTSIDE == {"__init__"}
```

`ast` is Python's own parser. The test reads each module of the core as a tree, just as flintcheck does with a router, and looks at its imports. Try it: put `import os` at the top of `rules.py`.

```text
FAILED tests/test_architecture.py::test_the_core_does_not_import_the_outside_world[rules]
```

The second test makes you decide for every new module on which side it belongs. The list of bad passwords belongs in the policy, by the way. The edge reads it, and the rule gets it as a value.

## Step 5: ship it

`uv build` makes the package. The matrix in CI runs everything on each version of Python that you promise to support:

```yaml
name: CI
on: [push, pull_request]
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python: ["3.12", "3.13", "3.14"]
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@v10.4.2
      - run: uv run --python ${{ matrix.python }} ruff check
      - run: uv run --python ${{ matrix.python }} mypy
      - run: uv run --python ${{ matrix.python }} pytest
      - run: uv build
```

And the job itself, in the crontab of an account that can do nothing else:

```text
15 2 * * *  cd /srv/flintcheck && flintcheck nightly --html report.html --json report.json || ./tell-somebody.sh $?
```

The exit code decides whether anybody is told: 0 is silence, 1 means that something was found, and 2 means that something couldn't be checked. [Scheduling a script](/python-reference/how-to-schedule-a-script) has more on cron and its traps.

> [!TIP]
> Who notices when the job itself stops running? A job that never starts sends no error. Let something else check that `report.json` is younger than a day. In level 2 you'll write the program that does.

## What you have now

About 1,000 lines in 13 modules, and 90 tests that run in half a second. Look at what each change would cost:

| You want | You touch |
|---|---|
| a new rule | `rules.py`, one example |
| another way to fetch | one new class with `fetch` |
| a report for a chat | one function in `report.py` |
| another database | `store.py` |

That's what structure is for. It doesn't make the program shorter. It makes the next change small.

## Practice

**1.** `nightly` returns 2 when a device wasn't reached, even if there are also findings. Why not 1?

:::answer
1 says "I checked everything, and this is what I found". That isn't true. With 2, the person who's told knows that the picture has a hole. The findings are in the report in either case.
:::

**2.** People enjoy good news. Write `solved(before, after)`, which lists the findings that are gone since the last report.

:::hint
How do you know that two findings are the same one? The line number isn't enough: it changes as soon as somebody adds a line further up.
:::

:::solution
```python
def solved(before: Sequence[Finding], after: Sequence[Finding]) -> list[Finding]:
    """What was wrong before and isn't any more."""
    still = {(f.device, f.rule, f.problem) for f in after}
    return [f for f in before if (f.device, f.rule, f.problem) not in still]
```

For the switch, between the two nights:

```text
whoever knows an SNMP community can read everything, and it's sent as plain text
line vty 5 15 accepts logins from any address
GigabitEthernet1/0/3 is on, and nothing says what it's for
```
:::

**3.** Take flintcheck further, on your own. Choose one, and decide on the shape before you write any code:

- a second kind of device, whose configuration looks different. Which modules would you need twice, and which not at all?
- a small web page that shows the history of each device, with [FastAPI](/python-reference/fastapi)
- `flintcheck fix`, which **prints** the commands that would solve the findings. Would you let it run them as well?

## The files

:::solution src/flintcheck/report.py
```python
"""One report about every device, as data, as JSON and as a web page. No files here, only text."""
import json
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import datetime
from html import escape

from .audit import Finding
from .diff import Change, hide_secrets
from .policy import Severity


@dataclass(frozen=True, slots=True)
class DeviceReport:
    name: str
    seen_at: datetime | None            # how old our copy is; None if we never had one
    failure: str | None                 # why the device couldn't be reached this time
    changes: Sequence[Change]
    findings: Sequence[Finding]

    def open(self, at_least: Severity = Severity.LOW) -> list[Finding]:
        return [f for f in self.findings if not f.accepted and f.severity >= at_least]


@dataclass(frozen=True, slots=True)
class Report:
    made_at: datetime
    devices: Sequence[DeviceReport]

    def summary(self) -> str:
        findings = sum(len(d.open()) for d in self.devices)
        changed = sum(bool(d.changes) for d in self.devices)
        failed = sum(d.failure is not None for d in self.devices)
        return f"{len(self.devices)} devices: {findings} open findings, {changed} changed, {failed} not reached"


def to_json(report: Report) -> str:
    return json.dumps({
        "format": "flintcheck.report/1",
        "made_at": report.made_at.isoformat(),
        "devices": [{
            "name": d.name,
            "seen_at": d.seen_at.isoformat() if d.seen_at else None,
            "failure": d.failure,
            "changes": [{"sign": c.sign, "path": c.path, "line": hide_secrets(c.line)} for c in d.changes],
            "findings": [{
                "rule": f.rule, "severity": f.severity.name.lower(), "line": f.line, "problem": f.problem,
                "fix": f.fix, "accepted_until": f.waiver.until.isoformat() if f.accepted and f.waiver else None,
            } for f in d.findings],
        } for d in report.devices],
    }, indent=2, ensure_ascii=False) + "\n"


STYLE = """
body { font: 16px/1.5 system-ui, sans-serif; max-width: 60rem; margin: 2rem auto; padding: 0 1rem; }
table { border-collapse: collapse; width: 100%; }
td, th { text-align: left; padding: .3rem .8rem .3rem 0; border-bottom: 1px solid #ccc; vertical-align: top; }
pre { background: #f3f3f3; padding: .8rem; overflow-x: auto; }
.high { color: #a40000; font-weight: bold; } .medium { color: #7a4b00; } .failure { color: #a40000; }
"""


def to_html(report: Report) -> str:
    return "\n".join(html_lines(report)) + "\n"


def html_lines(report: Report) -> Iterator[str]:
    """Every value that comes from a device or a file goes through escape()."""
    yield '<!doctype html>\n<html lang="en">\n<meta charset="utf-8">'
    yield '<meta name="viewport" content="width=device-width">'
    yield f"<title>Network check</title>\n<style>{STYLE}</style>"
    yield f"<h1>Network check, {report.made_at:%Y-%m-%d %H:%M %Z}</h1>\n<p>{escape(report.summary())}</p>"
    for d in sorted(report.devices, key=lambda d: (-sum(f.severity for f in d.open()), d.name)):
        yield f"<h2>{escape(d.name)}</h2>"
        if d.failure:
            copy = f"What follows is from {d.seen_at:%Y-%m-%d %H:%M}." if d.seen_at else "There's no earlier copy."
            yield f'<p class="failure">Not reached: {escape(d.failure)}. {copy}</p>'
        if d.changes:
            lines = "\n".join(escape(f"{c.sign} {' > '.join([*c.path, hide_secrets(c.line)])}") for c in d.changes)
            yield f"<h3>Changes</h3>\n<pre>{lines}</pre>"
        if d.findings:
            yield "<table>\n<tr><th>Severity<th>Line<th>Problem<th>What to do"
            for f in d.findings:
                level = "accepted" if f.accepted else f.severity.name.lower()
                fix = f"accepted until {f.waiver.until}: {f.waiver.reason}" if f.accepted and f.waiver else f.fix
                yield (f'<tr><td class="{level}">{level}<td>{f.line or "missing"}'
                       f"<td>{escape(f.problem)}<td>{escape(fix)}")
            yield "</table>"
        elif d.seen_at:
            yield "<p>Nothing to report.</p>"
```
:::

:::solution src/flintcheck/nightly.py
```python
"""The whole job: fetch, remember, check, and put it all in one report."""
from collections.abc import Iterable, Sequence
from datetime import datetime

from .audit import audit
from .collect import Failed, Fetched
from .config import ConfigError, parse
from .device import read_device
from .diff import Change
from .history import save
from .inventory import Target
from .policy import Policy
from .report import DeviceReport, Report
from .store import Store


def nightly(store: Store, targets: Sequence[Target], answers: Iterable[Fetched | Failed], policy: Policy,
            now: datetime) -> Report:
    failures: dict[str, str] = {}
    changes: dict[str, list[Change]] = {}
    for answer in answers:
        name = answer.target.name
        if isinstance(answer, Failed):
            failures[name] = answer.reason
            continue
        try:
            changes[name] = save(store, answer.text, now, expected=name).changes
        except ConfigError as e:
            failures[name] = str(e)
    return Report(now, [review(store, t.name, failures.get(t.name), changes.get(t.name, []), policy, now)
                        for t in targets])


def review(store: Store, name: str, failure: str | None, changes: list[Change], policy: Policy,
           now: datetime) -> DeviceReport:
    """Check our newest copy. If the device wasn't reached tonight, that's an older one."""
    latest = next(iter(store.history(name, limit=1)), None)
    if latest is None:
        return DeviceReport(name, None, failure, [], [])
    findings = audit(read_device(parse(latest.text)), policy, now.date())
    return DeviceReport(name, latest.seen_at, failure, changes, findings)
```
:::

:::solution src/flintcheck/cli.py
```python
"""The command line: the only module that reads arguments and prints."""
import argparse
import os
import sys
import tempfile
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
from .nightly import nightly
from .policy import PolicyError, Severity, read_policy
from .report import to_html, to_json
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

    command = commands.add_parser("nightly", help="fetch, remember and check every device, and write a report")
    command.add_argument("--inventory", type=Path, default=Path("inventory.toml"))
    command.add_argument("--policy", type=Path, default=Path("policy.toml"))
    command.add_argument("--db", type=Path, default=Path("flintcheck.db"))
    command.add_argument("--timeout", type=float, default=60, help="seconds for each device")
    command.add_argument("--ssh-option", action="append", default=[], help="passed on to ssh, such as -Fmy_config")
    command.add_argument("--html", type=Path, help="write a web page")
    command.add_argument("--json", type=Path, help="write the same for programs")
    command.add_argument("--fail-on", choices=[s.name.lower() for s in Severity], default="medium")
    command.set_defaults(run=run_nightly)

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


def run_nightly(args: argparse.Namespace) -> int:
    policy = read_policy(args.policy.read_text(encoding="utf-8"), set(RULES))
    targets = read_inventory(args.inventory.read_text(encoding="utf-8"))
    source = SshSource(timeout=args.timeout, options=tuple(args.ssh_option))
    with Store(args.db) as store:
        report = nightly(store, targets, collect(source, targets), policy, datetime.now(UTC))
    if args.html:
        write_private(args.html, to_html(report))
    if args.json:
        write_private(args.json, to_json(report))
    print(report.summary())
    if any(d.failure for d in report.devices):
        return BROKEN
    return FOUND if any(d.open(Severity[args.fail_on.upper()]) for d in report.devices) else OK


def write_private(path: Path, text: str) -> None:
    """The whole file or the old one, never half. Only the owner may read it (mkstemp sees to that)."""
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with open(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(temporary, path)
    except BaseException:
        os.unlink(temporary)
        raise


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

:::solution tests/test_nightly.py
```python
"""The whole job, from answers to report, with everything real except the network and the clock."""
import json
import os
import stat
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from flintcheck.cli import write_private
from flintcheck.collect import Failed, Fetched
from flintcheck.inventory import Target
from flintcheck.nightly import nightly
from flintcheck.policy import Policy, read_policy
from flintcheck.report import to_html, to_json
from flintcheck.rules import RULES
from flintcheck.store import Store

ROOT = Path(__file__).parent.parent
EXPECTED = Path(__file__).parent / "expected"
TARGETS = [Target(name, "192.0.2.1", "ada") for name in ("edge-r1", "core-sw1", "branch-r2", "lab-r9")]
NIGHT = datetime(2026, 12, 8, 2, 0, tzinfo=UTC)


def two_nights(store: Store):
    policy = read_policy((ROOT / "policy.toml").read_text(), set(RULES))
    text = {t.name: (ROOT / f"configs/{t.name}.cfg").read_text() for t in TARGETS[:3]}
    first = [Fetched(t, text[t.name]) for t in TARGETS[:3]] + [Failed(TARGETS[3], "Connection refused")]
    nightly(store, TARGETS, first, policy, NIGHT)
    second = [Fetched(TARGETS[0], text["edge-r1"]), Fetched(TARGETS[1], (ROOT / "later/core-sw1.cfg").read_text()),
              Failed(TARGETS[2], "no answer after 60 seconds"), Failed(TARGETS[3], "Connection refused")]
    return nightly(store, TARGETS, second, policy, NIGHT + timedelta(days=1))


@pytest.mark.parametrize("write, name", [(to_html, "report.html"), (to_json, "report.json")])
def test_the_report_is_the_one_we_approved(tmp_path, write, name):
    with Store(tmp_path / "t.db") as store:
        text = write(two_nights(store))
    if os.environ.get("ACCEPT"):
        (EXPECTED / name).write_text(text, encoding="utf-8")
    assert text == (EXPECTED / name).read_text(encoding="utf-8")


def test_a_device_that_was_not_reached_is_still_checked(tmp_path):
    with Store(tmp_path / "t.db") as store:
        report = two_nights(store)
    branch, lab = report.devices[2:]
    assert branch.failure and branch.seen_at == NIGHT and len(branch.findings) == 8
    assert lab.failure and lab.seen_at is None
    assert report.summary() == "4 devices: 8 open findings, 1 changed, 2 not reached"


def test_text_from_a_device_cannot_become_html(tmp_path):
    config = "hostname r1\ninterface <script>alert(1)</script>\nend\n"
    with Store(tmp_path / "t.db") as store:
        target = Target("r1", "192.0.2.1", "ada")
        page = to_html(nightly(store, [target], [Fetched(target, config)], Policy(), NIGHT))
    assert "&lt;script&gt;" in page and "<script" not in page


def test_no_secret_reaches_a_report(tmp_path):
    before, after = ("hostname r1\nenable secret 9 Tr0ub4dor\nend\n", "hostname r1\nenable secret 9 hunter2\nend\n")
    target = Target("r1", "192.0.2.1", "ada")
    with Store(tmp_path / "t.db") as store:
        nightly(store, [target], [Fetched(target, before)], Policy(), NIGHT)
        report = nightly(store, [target], [Fetched(target, after)], Policy(), NIGHT)
    for text in (to_html(report), to_json(report)):
        assert "(hidden)" in text and "hunter2" not in text and "Tr0ub4dor" not in text
    assert json.loads(to_json(report))["devices"][0]["changes"]


def test_a_report_is_written_whole_and_private(tmp_path):
    path = tmp_path / "report.html"
    path.write_text("old")
    with pytest.raises(UnicodeEncodeError):
        write_private(path, "half of it \ud800")
    assert path.read_text() == "old" and os.listdir(tmp_path) == ["report.html"]
    write_private(path, "new")
    assert path.read_text() == "new" and stat.S_IMODE(path.stat().st_mode) == 0o600
```
:::

## Self-check

> [!CHECK]
> - Why is a device that wasn't reached still checked, and what must the report say then?
> - What has to be true about a function before you can test it with approved output?
> - Why does a description from a router go through `escape`?
> - What does the architecture test look at, and which decision does it protect?

## Checkpoint

Level 1 is done. You've built an application that has a shape, and the shape is protected. Commit it, tag it `v1.0`, and use it on something real.

flintcheck runs, finishes and goes away. The program of level 2 never does. It has to stay healthy for weeks, with hundreds of things going on at once, and that's a different kind of difficulty.
