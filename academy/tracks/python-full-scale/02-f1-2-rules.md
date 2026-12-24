---
title: "F1.2: Rules that explain themselves"
group: "Level 1: Solid (flintcheck)"
summary: Add nine security rules without one big function, let a policy file decide what matters in your network, and accept exceptions that run out by themselves.
decks: [python]
labs: [python-functions]
tags: [python, device-management, hardening]
---
## What you'll build

```text
$ flintcheck check configs/core-sw1.cfg configs/edge-r1.cfg
core-sw1: 4 findings
  HIGH    snmp-community       line 35   whoever knows an SNMP community can read everything, and it's sent as plain text
          was accepted until 2026-11-30, and that's over
  HIGH    vty-access           line 41   line vty 5 15 accepts logins from any address
  MEDIUM  http-server          line 29   the web interface runs without encryption
          accepted until 2027-03-31: The old wireless controller only speaks HTTP. It goes in March.
  MEDIUM  open-port            line 23   GigabitEthernet1/0/3 is on, and nothing says what it's for
edge-r1: ok
$ echo $?
1
```

Each finding says how bad it is, where, and what's wrong in words that a tired person understands.

## What you'll learn

- A **registry**: adding a rule means adding a function, and nothing else changes
- Settings in TOML that are checked before anything uses them
- Exceptions to a rule, with a reason and a last day
- Testing a check: showing that it stays quiet isn't enough

## Step 1: what does a rule look like?

The obvious start is one function, `check_device`, with an `if` for each problem. With three problems that's fine. With thirty, it's 400 lines that everyone has to edit and nobody dares to touch.

Look for what all rules have in common. Each has a name, a severity, and advice on how to fix it. And each can look at a device and say what's wrong. So the last part is a function, and the rest is data:

```python
type Problem = tuple[int, str]          # line number (0 = something is missing), and what's wrong
type Check = Callable[[Device, Policy], Iterator[Problem]]


@dataclass(frozen=True, slots=True)
class Rule:
    id: str
    severity: Severity
    fix: str
    check: Check


RULES: dict[str, Rule] = {}


def rule(id: str, severity: Severity, fix: str) -> Callable[[Check], Check]:
    """Put the function below into RULES."""
    def register(check: Check) -> Check:
        if id in RULES:
            raise RuntimeError(f"two rules are called {id}")
        RULES[id] = Rule(id, severity, fix, check)
        return check
    return register
```

`rule` is a decorator with arguments. `@rule("http-server", ...)` first calls `rule`, which returns `register`, and Python then calls `register` with the function below it. `register` puts it into the dictionary and gives it back unchanged.

A whole rule now looks like this:

```python
@rule("http-server", Severity.MEDIUM, "no ip http server")
def http_server(device: Device, policy: Policy) -> Iterator[Problem]:
    for section in device.config.find("ip http server"):
        yield section.number, "the web interface runs without encryption"
```

It **yields** its problems. A rule can find none, one or ten, and never has to build a list. Thanks to the tree from F1.1, the rule is one loop. `no ip http server` doesn't start with the words `ip http server`, so it isn't found, and neither is the banner.

> [!NOTE]
> A rule returns a line number and a sentence. It knows nothing about severities, exceptions or colours. Those can change without touching the rules, and that's a sign of a good cut: things that change for different reasons live in different places.

## Step 2: rules that need to know something

"Telnet is switched on" is wrong in every network. "Lets in the wrong addresses" depends on yours. So each rule also gets the **policy**, the settings of your network:

```python
@rule("vty-access", Severity.HIGH, "access-class <list> in")
def vty_access(device: Device, policy: Policy) -> Iterator[Problem]:
    for line in device.config.find("line vty"):
        name = (line.get("access-class") or "").split(" ")[0]
        if not name:
            yield line.number, f"{line.line} accepts logins from any address"
            continue
        entries = list(access_list(device.config, name))
        if not entries:
            yield line.number, f"{line.line} uses access list {name}, which doesn't exist"
        for entry, network in entries:
            if policy.management and not any(network.subnet_of(m) for m in policy.management):
                yield entry.number, f"access list {name} lets in {network}, outside the management networks"
```

The `vty` lines are the device's doors for remote logins. An `access-class` names a list of addresses that may knock. There are three ways to get it wrong, and the rule tells them apart: no list, a list that doesn't exist, and a list that lets in too much.

Here the types from F1.1 pay off. `network.subnet_of(m)` is a question you wouldn't want to answer with strings. Try it: is `10.20.0.128/25` inside `10.20.0.0/24`?

Reading the list itself uses `match`, since the same thing can be written in many ways:

```python
def access_list(config: Section, name: str) -> Iterator[tuple[Section, IPv4Network]]:
    """The networks that a standard access list permits, in both ways of writing one."""
    entries = [e for acl in config.find(f"ip access-list standard {name}") for e in acl.children]
    for entry in [*entries, *config.find(f"access-list {name}")]:
        words = entry.line.removeprefix(f"access-list {name} ").split()
        if words[0].isdigit():
            words = words[1:]           # the sequence number
        if words[0] != "permit":
            continue
        match words[1:]:
            case ["any", *_]:
                yield entry, IPv4Network("0.0.0.0/0")
            case ["host", address, *_] | [address] | [address, "log"]:
                yield entry, IPv4Network(address)
            case [address, wildcard, *_]:
                yield entry, IPv4Network(f"{address}/{wildcard}", strict=False)
```

The device writes `10.20.0.0 0.0.0.255`, where the second number is a mask turned inside out. `ipaddress` understands that notation.

The other rules are short. You'll find all nine in [the files](#the-files).

> [!PITFALL]
> `weak-secret` says "user admin has a password that can be read or decoded". It doesn't show the line, because the password is in it. Reports get mailed, printed and pasted into tickets. A test at the end of this lesson makes sure that no rule repeats a secret.

## Step 3: the policy is input, too

```toml
management = ["10.20.0.0/24"]
ntp_servers = ["10.20.0.10"]

[severity]
open-port = "medium"

[[waiver]]
device = "core-sw1"
rule = "http-server"
reason = "The old wireless controller only speaks HTTP. It goes in March."
until = 2027-03-31

[[waiver]]
device = "core-sw1"
rule = "snmp-community"
reason = "Monitoring moves to SNMPv3 this autumn"
until = 2026-11-30
```

It's your own file, so can't you trust it? Think about what a typing mistake does here. With `[severity]` and `htpp-server = "high"`, a trusting program finds no rule of that name, shrugs, and goes on. You believe the web server is now a high finding. Nobody ever tells you it isn't.

So everything unknown is an error:

```python
def read_policy(text: str, rule_ids: set[str]) -> Policy:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as e:
        raise PolicyError(f"not a TOML file: {e}") from e
    allow_only(data, {"management", "ntp_servers", "severity", "waiver"}, "the policy")
    severity = {}
    for rule, name in data.get("severity", {}).items():
        known(rule, rule_ids)
        try:
            severity[rule] = Severity[str(name).upper()]
        except KeyError:
            raise PolicyError(f"severity of {rule}: use low, medium or high, not {name!r}") from None
    try:
        management = tuple(IPv4Network(text) for text in data.get("management", []))
    except ValueError as e:
        raise PolicyError(f"management: {e}") from e
    waivers = tuple(read_waiver(w, rule_ids) for w in data.get("waiver", []))
    return Policy(management, tuple(data.get("ntp_servers", [])), severity, waivers)
```

```text
$ flintcheck check configs/edge-r1.cfg --policy wrong.toml
wrong.toml: there's no rule 'htpp-server'; the rules are http-server, ntp, open-port, ...
```

The result is a frozen dataclass. After this function, nobody can change it, and nobody has to check it again. That's "parse, don't validate" once more.

## Step 4: exceptions that run out

Every real network has something that breaks a rule for a good reason. If there's no proper way to say so, people switch off the whole rule. Then it's off for all devices, for ever.

A **waiver** is for one rule on one device. It needs a reason, and it needs a last day:

```python
def read_waiver(data: dict[str, Any], rule_ids: set[str]) -> Waiver:
    names = {"device", "rule", "reason", "until"}
    allow_only(data, names, "a waiver")
    if missing := names - data.keys():
        raise PolicyError(f"a waiver has no {', '.join(sorted(missing))}")
    known(data["rule"], rule_ids)
    if type(data["until"]) is not date:
        raise PolicyError(f"until must be a day such as 2027-03-31, not {data['until']!r}")
    if not str(data["reason"]).strip():
        raise PolicyError(f"the waiver for {data['rule']} on {data['device']} needs a reason")
    return Waiver(data["device"], data["rule"], data["reason"], data["until"])
```

```python
def audit(device: Device, policy: Policy, today: date, rules: Iterable[Rule] = RULES.values()) -> list[Finding]:
    """Everything that's wrong, worst first."""
    waivers = {(w.device, w.rule): w for w in policy.waivers}
    findings = []
    for rule in rules:
        waiver = waivers.get((device.name, rule.id))
        for line, problem in rule.check(device, policy):
            findings.append(Finding(
                device=device.name,
                rule=rule.id,
                severity=policy.severity.get(rule.id, rule.severity),
                line=line,
                problem=problem,
                fix=rule.fix,
                waiver=waiver,
                accepted=waiver is not None and today <= waiver.until,
            ))
    return sorted(findings, key=lambda f: (-f.severity, f.rule, f.line))
```

Two decisions are hidden in there:

- **An accepted finding is still shown.** It just doesn't make the check fail. Hidden problems get forgotten.
- **A waiver that has run out makes the finding count again, and says so.** The SNMP finding above came back on 1 December, without anybody having to remember.

And `today` is a parameter. The core doesn't look at the clock. That's why this can be tested at all:

```python
def test_a_waiver_holds_up_to_and_including_its_last_day():
    assert web(WAIVER, date(2027, 3, 31)).accepted
    late = web(WAIVER, date(2027, 4, 1))
    assert not late.accepted and late.waiver
```

If `audit` called `date.today()` itself, this test would go wrong one day in 2027, on a morning when you have other things to do.

## Step 5: exit codes are for programs

`flintcheck check` returns 0 when all is well, 1 when something was found, and 2 when it couldn't do its job. A script or a CI system only sees that number. `grep` and `diff` use the same three.

2 beats 1. If one file couldn't be read, you don't know what's in it, and "I'm not sure" is worse than "I found something".

## Break it: a rule that never fires

Most people test a checker by running it on something good and seeing that it stays quiet. Make a typing mistake in the telnet rule:

```python
for line in device.config.find("lines vty"):        # "lines", not "line"
```

Now run the program:

```text
$ flintcheck check configs/branch-r2.cfg | grep -c vty-telnet
0
```

No error. The device accepts telnet, and the rule says nothing, today and for the next five years. **A check that's broken looks exactly like a network that's fine.**

So every rule needs an example that it must catch, next to one that it must accept:

```python
# rule, a configuration that's fine, one that isn't, and the lines to blame
EXAMPLES = [
    ("vty-telnet", "line vty 0 4\n transport input ssh", "line vty 0 4\n transport input telnet ssh", [2]),
    ("vty-telnet", "line vty 0 4\n transport input none", "line vty 0 4\n login\nline vty 5 15\n login", [2, 4]),
    ("http-server", "no ip http server", "ip http server", [2]),
    # ... 18 in all
]
```

```python
@pytest.mark.parametrize("rule, good, bad, blamed", EXAMPLES)
def test_examples(rule, good, bad, blamed):
    assert lines(rule, good) == []
    assert lines(rule, bad) == blamed


def test_every_rule_has_an_example():
    assert {rule for rule, *_ in EXAMPLES} == set(RULES)
```

With these, the typing mistake makes three tests fail. And look at the last test. It makes sure that nobody, including you in half a year, adds a rule without examples. It checks a habit, and habits need it most.

## Practice

**1.** Why is a policy with an unknown name refused, while a configuration with an unknown command is fine?

:::answer
The policy is our format, and we know every name in it. An unknown one is a mistake. The device's language has thousands of commands, and we only care about a few. If we refused unknown ones, the program would work on no device at all.
:::

**2.** `exec-timeout 0 0` on a line means that nobody is ever logged out. Write a rule for that, which also complains about more than 15 minutes.

:::hint
The two numbers are minutes and seconds, and the second one can be missing. `find("line")` gives you the console and the vty lines.
:::

:::solution
```python
@rule("idle-login", Severity.MEDIUM, "exec-timeout 10 0")
def idle_login(device: Device, policy: Policy) -> Iterator[Problem]:
    for line in device.config.find("line"):
        text = line.get("exec-timeout")
        if text is None:
            continue                    # the default is 10 minutes
        minutes, seconds = [*map(int, text.split()), 0][:2]
        if minutes == seconds == 0:
            yield line.number, f"{line.line} never logs anyone out"
        elif minutes * 60 + seconds > 15 * 60:
            yield line.number, f"{line.line} waits {minutes} minutes before it logs you out"
```

Now run the tests. `test_every_rule_has_an_example` fails until you add one:

```python
    ("idle-login", "line con 0\n exec-timeout 5 0", "line con 0\n exec-timeout 0 0", [2]),
    ("idle-login", "line con 0\n login", "line con 0\n exec-timeout 30", [2]),
```
:::

**3.** After a problem is fixed, its waiver stays in the file. If the problem comes back a month later, it's accepted straight away. Find waivers that nothing needs.

:::solution
```python
def unused_waivers(policy: Policy, findings: Iterable[Finding]) -> list[Waiver]:
    used = {(f.device, f.rule) for f in findings}
    return [w for w in policy.waivers if (w.device, w.rule) not in used]
```

This only makes sense when you've checked all devices. On a single one, the waivers of all the others would look unused.
:::

## The files

:::solution src/flintcheck/policy.py
```python
"""Your rules of the house, read from a TOML file and checked before anything uses them."""
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from enum import IntEnum
from ipaddress import IPv4Network
from typing import Any


class PolicyError(ValueError):
    """The policy file has a mistake in it."""


class Severity(IntEnum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3


@dataclass(frozen=True, slots=True)
class Waiver:
    """This finding on this device is known and accepted, up to and including a day."""
    device: str
    rule: str
    reason: str
    until: date


@dataclass(frozen=True, slots=True)
class Policy:
    management: tuple[IPv4Network, ...] = ()
    ntp_servers: tuple[str, ...] = ()
    severity: Mapping[str, Severity] = field(default_factory=dict)
    waivers: tuple[Waiver, ...] = ()


def read_policy(text: str, rule_ids: set[str]) -> Policy:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as e:
        raise PolicyError(f"not a TOML file: {e}") from e
    allow_only(data, {"management", "ntp_servers", "severity", "waiver"}, "the policy")
    severity = {}
    for rule, name in data.get("severity", {}).items():
        known(rule, rule_ids)
        try:
            severity[rule] = Severity[str(name).upper()]
        except KeyError:
            raise PolicyError(f"severity of {rule}: use low, medium or high, not {name!r}") from None
    try:
        management = tuple(IPv4Network(text) for text in data.get("management", []))
    except ValueError as e:
        raise PolicyError(f"management: {e}") from e
    waivers = tuple(read_waiver(w, rule_ids) for w in data.get("waiver", []))
    return Policy(management, tuple(data.get("ntp_servers", [])), severity, waivers)


def read_waiver(data: dict[str, Any], rule_ids: set[str]) -> Waiver:
    names = {"device", "rule", "reason", "until"}
    allow_only(data, names, "a waiver")
    if missing := names - data.keys():
        raise PolicyError(f"a waiver has no {', '.join(sorted(missing))}")
    known(data["rule"], rule_ids)
    if type(data["until"]) is not date:
        raise PolicyError(f"until must be a day such as 2027-03-31, not {data['until']!r}")
    if not str(data["reason"]).strip():
        raise PolicyError(f"the waiver for {data['rule']} on {data['device']} needs a reason")
    return Waiver(data["device"], data["rule"], data["reason"], data["until"])


def allow_only(data: Mapping[str, Any], names: set[str], where: str) -> None:
    if extra := data.keys() - names:
        raise PolicyError(f"{where} has unknown names: {', '.join(sorted(extra))}")


def known(rule: str, rule_ids: set[str]) -> None:
    if rule not in rule_ids:
        raise PolicyError(f"there's no rule {rule!r}; the rules are {', '.join(sorted(rule_ids))}")
```
:::

:::solution src/flintcheck/rules.py
```python
"""The rules. Each one is a small function that yields what's wrong."""
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from ipaddress import IPv4Network

from .config import Section
from .device import Device
from .policy import Policy, Severity

type Problem = tuple[int, str]          # line number (0 = something is missing), and what's wrong
type Check = Callable[[Device, Policy], Iterator[Problem]]


@dataclass(frozen=True, slots=True)
class Rule:
    id: str
    severity: Severity
    fix: str
    check: Check


RULES: dict[str, Rule] = {}


def rule(id: str, severity: Severity, fix: str) -> Callable[[Check], Check]:
    """Put the function below into RULES."""
    def register(check: Check) -> Check:
        if id in RULES:
            raise RuntimeError(f"two rules are called {id}")
        RULES[id] = Rule(id, severity, fix, check)
        return check
    return register


@rule("vty-telnet", Severity.HIGH, "transport input ssh")
def vty_telnet(device: Device, policy: Policy) -> Iterator[Problem]:
    for line in device.config.find("line vty"):
        allowed = line.get("transport input")
        if allowed is None:
            yield line.number, f"{line.line} doesn't say which protocols may log in"
        elif {"telnet", "all"} & set(allowed.split()):
            yield line.number, f"{line.line} accepts telnet, which sends passwords as plain text"


@rule("vty-access", Severity.HIGH, "access-class <list> in")
def vty_access(device: Device, policy: Policy) -> Iterator[Problem]:
    for line in device.config.find("line vty"):
        name = (line.get("access-class") or "").split(" ")[0]
        if not name:
            yield line.number, f"{line.line} accepts logins from any address"
            continue
        entries = list(access_list(device.config, name))
        if not entries:
            yield line.number, f"{line.line} uses access list {name}, which doesn't exist"
        for entry, network in entries:
            if policy.management and not any(network.subnet_of(m) for m in policy.management):
                yield entry.number, f"access list {name} lets in {network}, outside the management networks"


def access_list(config: Section, name: str) -> Iterator[tuple[Section, IPv4Network]]:
    """The networks that a standard access list permits, in both ways of writing one."""
    entries = [e for acl in config.find(f"ip access-list standard {name}") for e in acl.children]
    for entry in [*entries, *config.find(f"access-list {name}")]:
        words = entry.line.removeprefix(f"access-list {name} ").split()
        if words[0].isdigit():
            words = words[1:]           # the sequence number
        if words[0] != "permit":
            continue
        match words[1:]:
            case ["any", *_]:
                yield entry, IPv4Network("0.0.0.0/0")
            case ["host", address, *_] | [address] | [address, "log"]:
                yield entry, IPv4Network(address)
            case [address, wildcard, *_]:
                yield entry, IPv4Network(f"{address}/{wildcard}", strict=False)


@rule("weak-secret", Severity.HIGH, "use 'secret' with type 9 (scrypt)")
def weak_secret(device: Device, policy: Policy) -> Iterator[Problem]:
    places = [("enable", s) for s in device.config.find("enable")]
    places += [(f"user {s.line.split()[1]}", s) for s in device.config.find("username")]
    places += [(line.line, s) for line in device.config.find("line") for s in line.find("password")]
    for who, section in places:
        words = section.line.split()
        if "password" in words:
            yield section.number, f"{who} has a password that can be read or decoded"
        elif "secret" in words and words[words.index("secret") + 1] not in ("8", "9"):
            yield section.number, f"{who} has a secret with an old, fast hash"


@rule("password-encryption", Severity.LOW, "service password-encryption")
def password_encryption(device: Device, policy: Policy) -> Iterator[Problem]:
    if not device.config.has("service password-encryption"):
        yield 0, "passwords are shown as plain text in the configuration"


@rule("snmp-community", Severity.HIGH, "use SNMPv3 with authPriv")
def snmp_community(device: Device, policy: Policy) -> Iterator[Problem]:
    for section in device.config.find("snmp-server community"):
        writes = "RW" in section.line.split()[3:]
        what = "can change the device" if writes else "can read everything"
        yield section.number, f"whoever knows an SNMP community {what}, and it's sent as plain text"


@rule("http-server", Severity.MEDIUM, "no ip http server")
def http_server(device: Device, policy: Policy) -> Iterator[Problem]:
    for section in device.config.find("ip http server"):
        yield section.number, "the web interface runs without encryption"


@rule("ssh-version", Severity.MEDIUM, "ip ssh version 2")
def ssh_version(device: Device, policy: Policy) -> Iterator[Problem]:
    if device.config.get("ip ssh version") != "2":
        yield 0, "SSH isn't limited to version 2"


@rule("ntp", Severity.MEDIUM, "ntp server <address>")
def ntp(device: Device, policy: Policy) -> Iterator[Problem]:
    configured = {word for s in device.config.find("ntp server") for word in s.line.split()}
    for server in policy.ntp_servers:
        if server not in configured:
            yield 0, f"doesn't take its time from {server}"


@rule("open-port", Severity.LOW, "shutdown, or add a description")
def open_port(device: Device, policy: Policy) -> Iterator[Problem]:
    for i in device.interfaces:
        if not i.shut and not i.description and i.address is None:
            yield i.number, f"{i.name} is on, and nothing says what it's for"
```
:::

:::solution src/flintcheck/audit.py
```python
"""Ask every rule about a device, and apply the policy to the answers."""
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from .device import Device
from .policy import Policy, Severity, Waiver
from .rules import RULES, Rule


@dataclass(frozen=True, slots=True)
class Finding:
    device: str
    rule: str
    severity: Severity
    line: int
    problem: str
    fix: str
    waiver: Waiver | None = None        # also set when the waiver has run out
    accepted: bool = False


def audit(device: Device, policy: Policy, today: date, rules: Iterable[Rule] = RULES.values()) -> list[Finding]:
    """Everything that's wrong, worst first."""
    waivers = {(w.device, w.rule): w for w in policy.waivers}
    findings = []
    for rule in rules:
        waiver = waivers.get((device.name, rule.id))
        for line, problem in rule.check(device, policy):
            findings.append(Finding(
                device=device.name,
                rule=rule.id,
                severity=policy.severity.get(rule.id, rule.severity),
                line=line,
                problem=problem,
                fix=rule.fix,
                waiver=waiver,
                accepted=waiver is not None and today <= waiver.until,
            ))
    return sorted(findings, key=lambda f: (-f.severity, f.rule, f.line))
```
:::

:::solution src/flintcheck/cli.py
```python
"""The command line: the only module that reads arguments and prints."""
import argparse
import sys
from datetime import date
from pathlib import Path

from .audit import Finding, audit
from .config import ConfigError, parse
from .device import Device, read_device
from .policy import Policy, PolicyError, Severity, read_policy
from .rules import RULES


def load(path: Path) -> Device:
    return read_device(parse(path.read_text(encoding="utf-8", errors="replace")))


def show(device: Device) -> None:
    print(f"{device.name}, version {device.version}")
    for i in device.interfaces:
        state = "off" if i.shut else "on"
        address = "switchport" if i.switchport else i.address or "-"
        print(f"  {i.name:<22} {state:<4} {address!s:<18} {i.description}".rstrip())


def count(number: int, word: str) -> str:
    return f"{number} {word}{'' if number == 1 else 's'}"


def show_finding(f: Finding) -> None:
    place = f"line {f.line}" if f.line else "missing"
    print(f"  {f.severity.name:<7} {f.rule:<20} {place:<9} {f.problem}")
    if f.accepted and f.waiver:
        print(f"{'':10}accepted until {f.waiver.until}: {f.waiver.reason}")
    elif f.waiver:
        print(f"{'':10}was accepted until {f.waiver.until}, and that's over")


def check(device: Device, policy: Policy, fail_on: Severity) -> bool:
    """Print what's wrong. True if any of it is bad enough to fail."""
    findings = audit(device, policy, date.today())
    print(f"{device.name}: {count(len(findings), 'finding')}" if findings else f"{device.name}: ok")
    for finding in findings:
        show_finding(finding)
    return any(f.severity >= fail_on and not f.accepted for f in findings)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="flintcheck", description="Check router and switch configurations.")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("show", help="what's in a configuration")
    command.add_argument("files", type=Path, nargs="+")
    command = commands.add_parser("check", help="compare configurations with your policy")
    command.add_argument("files", type=Path, nargs="+")
    command.add_argument("--policy", type=Path, default=Path("policy.toml"))
    command.add_argument("--fail-on", choices=[s.name.lower() for s in Severity], default="medium")
    args = parser.parse_args(argv)

    try:
        if args.command == "check":
            policy = read_policy(args.policy.read_text(encoding="utf-8"), set(RULES))
    except (OSError, PolicyError) as e:
        print(f"{args.policy}: {e}", file=sys.stderr)
        return 2

    found = broken = False
    for path in args.files:
        try:
            device = load(path)
        except (OSError, ConfigError) as e:
            print(f"{path}: {e}", file=sys.stderr)
            broken = True
            continue
        if args.command == "show":
            show(device)
        else:
            found |= check(device, policy, Severity[args.fail_on.upper()])
    return 2 if broken else 1 if found else 0
```
:::

:::solution tests/test_rules.py
```python
"""Every rule has an example that it must accept and one that it must catch."""
from ipaddress import IPv4Network

import pytest

from flintcheck.config import parse
from flintcheck.device import read_device
from flintcheck.policy import Policy
from flintcheck.rules import RULES

POLICY = Policy(management=(IPv4Network("10.20.0.0/24"),), ntp_servers=("10.20.0.10",))
MGMT = "ip access-list standard MGMT\n 10 permit 10.20.0.0 0.0.0.255\n"

# rule, a configuration that's fine, one that isn't, and the lines to blame
EXAMPLES = [
    ("vty-telnet", "line vty 0 4\n transport input ssh", "line vty 0 4\n transport input telnet ssh", [2]),
    ("vty-telnet", "line vty 0 4\n transport input none", "line vty 0 4\n login\nline vty 5 15\n login", [2, 4]),
    ("vty-telnet", "line con 0", "line vty 0 4\n transport input all", [2]),
    ("vty-access", MGMT + "line vty 0 4\n access-class MGMT in", "line vty 0 4\n login", [2]),
    ("vty-access", "access-list 5 permit host 10.20.0.9\nline vty 0 4\n access-class 5 in",
     "access-list 5 permit any\nline vty 0 4\n access-class 5 in", [2]),
    ("vty-access", "access-list 5 permit 10.20.0.9\nline vty 0 4\n access-class 5 in",
     "line vty 0 4\n access-class 5 in", [2]),
    ("vty-access", "access-list 5 deny any\naccess-list 5 permit 10.20.0.9 log\nline vty 0 4\n access-class 5 in",
     "access-list 5 permit 10.0.0.0 0.255.255.255\nline vty 0 4\n access-class 5 in", [2]),
    ("weak-secret", "enable secret 9 xyz", "enable password xyz", [2]),
    ("weak-secret", "username ada secret 8 xyz", "username ada password 7 xyz", [2]),
    ("weak-secret", "line vty 0 4\n login local", "line vty 0 4\n password xyz", [3]),
    ("weak-secret", "username ada privilege 15 secret 9 xyz", "username ada privilege 15 secret 5 xyz", [2]),
    ("password-encryption", "service password-encryption", "no service password-encryption", [0]),
    ("snmp-community", "snmp-server location lab", "snmp-server community xyz RW", [2]),
    ("http-server", "no ip http server", "ip http server", [2]),
    ("ssh-version", "ip ssh version 2", "ip ssh version 1", [0]),
    ("ntp", "ntp server vrf MGMT 10.20.0.10 prefer", "ntp server 192.0.2.1", [0]),
    ("open-port", "interface Gi1\n shutdown", "interface Gi1", [2]),
    ("open-port", "interface Gi1\n description lab", "interface Gi1\n no ip address", [2]),
]


def lines(rule: str, config: str) -> list[int]:
    device = read_device(parse(f"hostname r1\n{config}\nend\n"))
    return [line for line, _ in RULES[rule].check(device, POLICY)]


@pytest.mark.parametrize("rule, good, bad, blamed", EXAMPLES)
def test_examples(rule, good, bad, blamed):
    assert lines(rule, good) == []
    assert lines(rule, bad) == blamed


def test_every_rule_has_an_example():
    assert {rule for rule, *_ in EXAMPLES} == set(RULES)


def test_no_problem_repeats_a_secret():
    secret = "Tr0ub4dor"
    device = read_device(parse(
        f"hostname r1\nenable password {secret}\nusername ada password 0 {secret}\n"
        f"snmp-server community {secret} RW\nline vty 0 4\n password {secret}\nend\n"))
    problems = [text for rule in RULES.values() for _, text in rule.check(device, POLICY)]
    assert len(problems) >= 6
    assert not any(secret in text for text in problems)
```
:::

:::solution tests/test_audit.py
```python
from datetime import date

import pytest

from flintcheck.audit import audit
from flintcheck.cli import main
from flintcheck.config import parse
from flintcheck.device import read_device
from flintcheck.policy import PolicyError, Severity, read_policy
from flintcheck.rules import RULES

DEVICE = read_device(parse("hostname r1\nip http server\nend\n"))
WAIVER = '[[waiver]]\ndevice = "r1"\nrule = "http-server"\nreason = "old controller"\nuntil = 2027-03-31\n'


def web(policy_text: str, today: date):
    policy = read_policy(policy_text, set(RULES))
    return audit(DEVICE, policy, today, [RULES["http-server"]])[0]


def test_a_waiver_holds_up_to_and_including_its_last_day():
    assert web(WAIVER, date(2027, 3, 31)).accepted
    late = web(WAIVER, date(2027, 4, 1))
    assert not late.accepted and late.waiver


def test_a_waiver_is_for_one_device():
    assert web(WAIVER.replace("r1", "r2"), date(2027, 1, 1)).waiver is None


def test_the_policy_can_change_a_severity():
    assert web("", date(2027, 1, 1)).severity is Severity.MEDIUM
    assert web('[severity]\nhttp-server = "high"', date(2027, 1, 1)).severity is Severity.HIGH


@pytest.mark.parametrize("text, message", [
    ("managment = []", "unknown names: managment"),
    ('[severity]\nhtpp-server = "low"', "no rule 'htpp-server'"),
    ('[severity]\nntp = "urgent"', "use low, medium or high"),
    ('management = ["10.20.0.1/24"]', "has host bits set"),
    ("ntp_servers = [", "not a TOML file"),
    (WAIVER.replace('reason = "old controller"\n', ""), "has no reason"),
    (WAIVER.replace("old controller", " "), "needs a reason"),
    (WAIVER.replace("2027-03-31", '"next year"'), "until must be a day"),
])
def test_mistakes_in_the_policy_are_refused(text, message):
    with pytest.raises(PolicyError, match=message):
        read_policy(text, set(RULES))


def test_exit_codes(tmp_path, capsys):
    policy, good, bad, half = (tmp_path / n for n in ("policy.toml", "good", "bad", "half"))
    policy.write_text("")
    good.write_text("hostname r1\nservice password-encryption\nip ssh version 2\nend\n")
    bad.write_text("hostname r2\nservice password-encryption\nip ssh version 2\nip http server\nend\n")
    half.write_text("hostname r3\n")

    def run(*args):
        return main(["check", "--policy", str(policy), *map(str, args)])
    assert run(good) == 0
    assert run(good, bad) == 1
    assert run(bad, "--fail-on", "high") == 0
    assert run(half, bad) == 2
    assert "r2: 1 finding\n" in capsys.readouterr().out      # the broken file didn't stop the other one
```
:::

## Self-check

> [!CHECK]
> - What does somebody have to change to add a rule? What don't they have to touch?
> - Why does `audit` get `today` as a parameter?
> - What happens on the day after a waiver has run out?
> - Why is an example that a rule must catch worth more than one it must accept?

## Checkpoint

flintcheck has an opinion, and you can add to it in ten lines. But it only sees today. Next: [F1.3: What changed, and when](/tracks/python-full-scale/f1-3-history) gives it a memory.
