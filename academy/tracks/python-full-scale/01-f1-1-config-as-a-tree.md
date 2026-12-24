---
title: "F1.1: A configuration is a tree"
group: "Level 1: Solid (flintcheck)"
summary: Start the network auditor - read a router's configuration into a tree, give the program a core that touches nothing outside itself, and refuse half a file.
decks: [python]
labs: [python-functions]
tags: [python, device-management]
---
## What you'll build

Routers and switches are configured with text. A network with 200 of them has 200 of those texts, and nobody reads them all. **flintcheck** will. By the end of level 1 it fetches them every night, checks them against your rules, and tells you what somebody changed.

Today it learns to read:

```text
$ flintcheck show configs/*.cfg
branch-r2, version 15.7
  GigabitEthernet0/0     on   198.51.100.6/30    To head office
  GigabitEthernet0/1     on   10.40.0.1/24       Branch network
  GigabitEthernet0/2     off  -
core-sw1, version 17.9
  GigabitEthernet1/0/1   on   switchport         To edge-r1
  GigabitEthernet1/0/2   on   switchport         Printer, telnet was removed 2026-10
  GigabitEthernet1/0/3   on   -
  Vlan20                 on   10.20.0.2/24       Management
edge-r1, version 17.12
  GigabitEthernet0/0/0   on   203.0.113.2/30     To the internet provider
  GigabitEthernet0/0/1   on   10.20.0.1/24       To core-sw1
  GigabitEthernet0/0/2   off  -
```

You don't need to know networking. Everything the program has to know about routers is explained when it comes up.

## What you'll learn

- Splitting a program into a **core** that decides and an **edge** that reads and prints
- Parsing indented text with a stack
- Turning text into proper types as early as possible
- Refusing bad input with an error that says where the problem is

## Step 1: the project

```bash
uv init --package flintcheck && cd flintcheck
uv add --dev pytest mypy ruff
mkdir configs tests
```

Put the `pyproject.toml` from [the files](#the-files) in place, and the three configurations in `configs/`. This is a part of one:

```text
hostname edge-r1
!
interface GigabitEthernet0/0/1
 description To core-sw1
 ip address 10.20.0.1 255.255.255.0
!
interface GigabitEthernet0/0/2
 no ip address
 shutdown
!
no ip http server
```

Lines that start with `!` are comments. A line that's indented belongs to the line above that isn't. `no` in front switches something off.

## Break it: the short way

The question "who still runs the web server or telnet?" looks like five lines of work:

```python
import sys
from pathlib import Path

for name in sys.argv[1:]:
    text = Path(name).read_text()
    if "ip http server" in text:
        print(name, "has a web server")
    if "telnet" in text:
        print(name, "allows telnet")
```

```text
$ python naive.py configs/*.cfg
configs/branch-r2.cfg has a web server
configs/branch-r2.cfg allows telnet
configs/core-sw1.cfg has a web server
configs/core-sw1.cfg allows telnet
configs/edge-r1.cfg has a web server
```

Five answers, and three are wrong:

- `branch-r2` has the line `no ip http server`. The text is in there, and it says the opposite.
- `core-sw1` has a port with the description "Printer, telnet was removed 2026-10".
- `edge-r1` has the same `no`, and also a welcome message that mentions the web server.

You could fix each of these with one more `if`. The next network will have others. The mistake lies deeper: the program treats something with a **structure** as if it were a heap of letters. So first we rebuild the structure, and then every question becomes easy to ask.

## Step 2: decide what goes where

Before the first line of code, the most important decision of the whole level. flintcheck gets two kinds of modules:

```text
the edge:  cli.py       reads files, prints, returns an exit code
              |
              v  text goes in, objects come out
the core:  config.py    text -> tree
           device.py    tree -> what we want to know about a device
```

**The core never opens a file, prints, or looks at the clock.** It gets values and returns values. That brings three things:

1. A test for it is one line, with a string in it. No files, no setup.
2. When the configurations come over the network in F1.4, the core won't change at all.
3. When there's a bug, you know where to look: either a wrong value went in, or the core made a mistake with a right one.

The arrows go in one direction only. `cli.py` imports `config.py`, and `config.py` doesn't know that a command line exists. In F1.5 a test will make sure that it stays so.

## Step 3: the tree

One class is enough. A section is a line, and the lines that belong to it:

```python
@dataclass(slots=True)
class Section:
    """One line of the configuration, with the lines that belong to it."""
    line: str
    number: int
    children: list["Section"] = field(default_factory=list)

    def find(self, start: str) -> Iterator["Section"]:
        """The lines directly below this one that start with these words."""
        words = start.split()
        for child in self.children:
            if child.line.split()[:len(words)] == words:
                yield child

    def get(self, start: str) -> str | None:
        """What follows these words on the first line that starts with them."""
        for child in self.find(start):
            return " ".join(child.line.split()[len(start.split()):])
        return None

    def has(self, start: str) -> bool:
        return self.get(start) is not None
```

`find` compares **whole words**. `line.startswith("ip http server")` would also be true for a command called `ip http server-extras`. Splitting both into words costs nothing and closes that hole for every rule we'll ever write.

And it looks only **one level down**. When you ask the whole configuration for `shutdown`, a `shutdown` inside an interface isn't found. That's right, because it only switches off that interface.

> [!NOTE]
> Why does every section carry its line number? Because one day somebody will read "line 27: accepts telnet" and be glad. Positions are nearly free to collect while you read, and impossible to add afterwards.

## Step 4: the parser

How do you know which line a line belongs to? Keep a list of the sections that are open at the moment, with how far each is indented:

```text
line                             open sections afterwards
hostname edge-r1                 top, hostname
interface Gi0/0/1                top, interface            hostname is closed
 description To core-sw1         top, interface, description
 ip address 10.20.0.1 ...        top, interface, ip address
no ip http server                top, no ip http server    both are closed
```

For every new line: close everything that's indented as far as this line or further. What's left at the end of the list is the parent. This list is called a **stack**, and nearly every parser has one somewhere.

```python
def parse(text: str) -> Section:
    """Turn `show running-config` output into a tree. Refuses half a configuration."""
    top = Section("", 0)
    open_sections = [(-1, top)]             # (how far it's indented, the section)
    banner: Section | None = None
    mark = ""
    for number, raw in enumerate(text.splitlines(), 1):
        if banner is not None:              # inside a banner, everything is just text
            if mark in raw:
                banner = None
            else:
                banner.children.append(Section(raw.strip() or "(empty line)", number))
            continue
        line = raw.strip()
        if line.startswith("% "):
            raise ConfigError(f"line {number}: the device answered with an error: {line}")
        if not line or line.startswith(("!", *PREAMBLE)):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        while open_sections[-1][0] >= indent:
            open_sections.pop()
        section = Section(line, number)
        open_sections[-1][1].children.append(section)
        open_sections.append((indent, section))
        if match := BANNER.match(line):
            mark = match["mark"]
            banner = None if mark in match["rest"] else section
        if line == "end" and indent == 0:
            return top
    raise ConfigError("the last line isn't 'end', so a part is missing")
```

Three details come from real devices:

**Banners.** `banner motd ^C` starts a welcome message, and everything up to the next `^C` is text, even if it looks like a command. The parser has to know this, since there's no indentation to show it. The lines become children of the banner, so they're kept, and `find` on the top level never sees them.

**What's around it.** `show running-config` prints "Building configuration..." first and a prompt afterwards. The parser skips the first and stops at `end`.

**The end.** A connection can break in the middle. What you have then looks like a perfectly good configuration, only shorter. Every check for something bad would pass, because the bad line is in the part that's missing. So a text without `end` is refused:

```text
$ head -30 configs/edge-r1.cfg > half.cfg
$ flintcheck show half.cfg
half.cfg: the last line isn't 'end', so a part is missing
```

> [!PITFALL]
> A parser that accepts everything seems friendly. In a program that checks others, it's dangerous: "I found nothing wrong" and "I couldn't read it" must never look the same.

## Step 5: from text to types

The rules shouldn't have to deal with `"10.20.0.1 255.255.255.0"`. `device.py` turns the tree into objects with real types:

```python
@dataclass(frozen=True, slots=True)
class Interface:
    name: str
    number: int                                         # the line in the configuration
    description: str
    address: IPv4Interface | Literal["dhcp"] | None
    shut: bool
    switchport: bool


@dataclass(frozen=True, slots=True)
class Device:
    name: str
    version: str
    interfaces: tuple[Interface, ...]
    config: Section
```

`IPv4Interface` is from the standard library. It checks the address, and it can answer questions such as "is this in that network?" which we'll need in F1.2.

Look at the type of `address`: `IPv4Interface | Literal["dhcp"] | None`. An interface has a fixed address, or it gets one by itself, or it has none. Three cases, and all three are in the type. mypy now complains about any code that forgets one.

```python
def read_address(section: Section) -> IPv4Interface | Literal["dhcp"] | None:
    text = section.get("ip address")
    if text is None:
        return None
    if text.startswith("dhcp"):
        return "dhcp"
    try:
        address, mask = text.split()[:2]
        return IPv4Interface(f"{address}/{mask}")
    except ValueError as e:           # also covers the errors of ipaddress
        raise ConfigError(f"line {section.number}: can't read the address {text!r}") from e
```

This is called **parse, don't validate**. Instead of checking a string and passing the string on, you turn it into something that can't be wrong. Everything after this point never has to check again.

`ConfigError` is our own exception, and `from e` keeps the original one attached. The edge only has to catch one kind of error from the core.

## Step 6: the edge

```python
def load(path: Path) -> Device:
    return read_device(parse(path.read_text(encoding="utf-8", errors="replace")))


def show(device: Device) -> None:
    print(f"{device.name}, version {device.version}")
    for i in device.interfaces:
        state = "off" if i.shut else "on"
        address = "switchport" if i.switchport else i.address or "-"
        print(f"  {i.name:<22} {state:<4} {address!s:<18} {i.description}".rstrip())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="flintcheck", description="Check router and switch configurations.")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("show", help="what's in a configuration")
    command.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args(argv)

    failed = False
    for path in args.files:
        try:
            show(load(path))
        except (OSError, ConfigError) as e:
            print(f"{path}: {e}", file=sys.stderr)
            failed = True
    return 2 if failed else 0
```

- One file that can't be read doesn't stop the others. The program says what's wrong, goes on, and returns `2` at the end.
- Errors go to `stderr`, so that `flintcheck show ... > list.txt` puts only the list into the file.
- `main` takes the arguments as a parameter and **returns** the exit code. A test can call it like any function.

## Step 7: tests

Because the core takes strings, a test shows the case and nothing else:

```python
def test_a_banner_is_text_and_not_configuration():
    top = parse("banner motd ^C\nip http server\nend\n^C\nhostname r1\nend\n")
    assert not top.has("ip http server")
    assert top.get("hostname") == "r1"
```

And the ways to be broken fit in a table:

```python
@pytest.mark.parametrize("text, message", [
    ("", "a part is missing"),
    ("hostname r1\ninterface Gi1\n ip addr", "a part is missing"),
    ("banner motd ^C\nhello\nend\n", "a part is missing"),
    ("show runing-config\n    ^\n% Invalid input detected at '^' marker.\n", "line 3: the device answered"),
])
def test_half_a_configuration_is_refused(text, message):
    with pytest.raises(ConfigError, match=message):
        parse(text)
```

```text
$ uv run pytest -q
............                                                             [100%]
12 passed in 0.02s
$ uv run mypy
Success: no issues found in 4 source files
```

Run `mypy` and `ruff check` together with the tests from the first day. Fixing three complaints is easy, and fixing three hundred never happens.

## Practice

**1.** Why does `parse` return as soon as it sees `end`, instead of reading the rest and checking that it's empty?

:::answer
After `end`, the device prints its prompt, and sometimes messages that arrived at that moment. None of that is configuration. The rest being empty would tell us nothing, and would refuse texts that are fine.
:::

**2.** An interface can have several IPv6 addresses, in lines such as `ipv6 address 2001:db8::1/64`. Write a function that returns them all.

:::hint
`find` gives you every line, where `get` only gives the first. `ipaddress` has an `IPv6Interface`.
:::

:::solution
```python
def read_ipv6(section: Section) -> tuple[IPv6Interface, ...]:
    addresses = []
    for line in section.find("ipv6 address"):
        text = line.line.split()[2]
        try:
            addresses.append(IPv6Interface(text))
        except ValueError as e:
            raise ConfigError(f"line {line.number}: can't read the address {text!r}") from e
    return tuple(addresses)
```

A line can end in `link-local`, so only the third word is used. The result is a tuple, since "none" is simply an empty one. No `None` needed.
:::

**3.** Two devices with the same address is a mistake that costs people whole afternoons. Write `used_twice(devices)`, which finds them.

:::solution
```python
def used_twice(devices: list[Device]) -> dict[IPv4Address, list[str]]:
    places: dict[IPv4Address, list[str]] = defaultdict(list)
    for device in devices:
        for i in device.interfaces:
            if isinstance(i.address, IPv4Interface) and not i.shut:
                places[i.address.ip].append(f"{device.name} {i.name}")
    return {address: where for address, where in places.items() if len(where) > 1}
```

```text
{IPv4Address('10.0.0.1'): ['a G1', 'b G2']}
```

`i.address.ip` leaves out the mask, so `10.0.0.1/24` and `10.0.0.1/30` are the same address. Interfaces that are shut down don't count.
:::

## The files

:::solution pyproject.toml
```toml
[project]
name = "flintcheck"
version = "0.1.0"
description = "Checks router and switch configurations against your own rules, and remembers what changed"
readme = "README.md"
requires-python = ">=3.12"
dependencies = []

[project.scripts]
flintcheck = "flintcheck.cli:main"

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

[tool.ruff.lint]
select = ["E", "F", "W", "I", "B", "UP", "SIM", "RUF"]
```
:::

:::solution src/flintcheck/config.py
```python
"""A device's configuration as a tree. No files, no network, no printing."""
import re
from collections.abc import Iterator
from dataclasses import dataclass, field

PREAMBLE = ("Building configuration", "Current configuration", "Using ")
BANNER = re.compile(r"banner \S+ (?P<mark>\^C|\S)(?P<rest>.*)")


class ConfigError(ValueError):
    """The text isn't a whole configuration."""


@dataclass(slots=True)
class Section:
    """One line of the configuration, with the lines that belong to it."""
    line: str
    number: int
    children: list["Section"] = field(default_factory=list)

    def find(self, start: str) -> Iterator["Section"]:
        """The lines directly below this one that start with these words."""
        words = start.split()
        for child in self.children:
            if child.line.split()[:len(words)] == words:
                yield child

    def get(self, start: str) -> str | None:
        """What follows these words on the first line that starts with them."""
        for child in self.find(start):
            return " ".join(child.line.split()[len(start.split()):])
        return None

    def has(self, start: str) -> bool:
        return self.get(start) is not None


def parse(text: str) -> Section:
    """Turn `show running-config` output into a tree. Refuses half a configuration."""
    top = Section("", 0)
    open_sections = [(-1, top)]             # (how far it's indented, the section)
    banner: Section | None = None
    mark = ""
    for number, raw in enumerate(text.splitlines(), 1):
        if banner is not None:              # inside a banner, everything is just text
            if mark in raw:
                banner = None
            else:
                banner.children.append(Section(raw.strip() or "(empty line)", number))
            continue
        line = raw.strip()
        if line.startswith("% "):
            raise ConfigError(f"line {number}: the device answered with an error: {line}")
        if not line or line.startswith(("!", *PREAMBLE)):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        while open_sections[-1][0] >= indent:
            open_sections.pop()
        section = Section(line, number)
        open_sections[-1][1].children.append(section)
        open_sections.append((indent, section))
        if match := BANNER.match(line):
            mark = match["mark"]
            banner = None if mark in match["rest"] else section
        if line == "end" and indent == 0:
            return top
    raise ConfigError("the last line isn't 'end', so a part is missing")
```
:::

:::solution src/flintcheck/device.py
```python
"""What we want to know about a device, read from its configuration."""
from dataclasses import dataclass
from ipaddress import IPv4Interface
from typing import Literal

from .config import ConfigError, Section


@dataclass(frozen=True, slots=True)
class Interface:
    name: str
    number: int                                         # the line in the configuration
    description: str
    address: IPv4Interface | Literal["dhcp"] | None
    shut: bool
    switchport: bool


@dataclass(frozen=True, slots=True)
class Device:
    name: str
    version: str
    interfaces: tuple[Interface, ...]
    config: Section


def read_address(section: Section) -> IPv4Interface | Literal["dhcp"] | None:
    text = section.get("ip address")
    if text is None:
        return None
    if text.startswith("dhcp"):
        return "dhcp"
    try:
        address, mask = text.split()[:2]
        return IPv4Interface(f"{address}/{mask}")
    except ValueError as e:           # also covers the errors of ipaddress
        raise ConfigError(f"line {section.number}: can't read the address {text!r}") from e


def read_device(config: Section) -> Device:
    name = config.get("hostname")
    if not name:
        raise ConfigError("there's no hostname, so we can't tell which device this is")
    interfaces = tuple(
        Interface(
            name=section.line.removeprefix("interface "),
            number=section.number,
            description=section.get("description") or "",
            address=read_address(section),
            shut=section.has("shutdown"),
            switchport=section.has("switchport"),
        )
        for section in config.find("interface")
    )
    return Device(name, config.get("version") or "unknown", interfaces, config)
```
:::

:::solution src/flintcheck/cli.py
```python
"""The command line: the only module that reads arguments and prints."""
import argparse
import sys
from pathlib import Path

from .config import ConfigError, parse
from .device import Device, read_device


def load(path: Path) -> Device:
    return read_device(parse(path.read_text(encoding="utf-8", errors="replace")))


def show(device: Device) -> None:
    print(f"{device.name}, version {device.version}")
    for i in device.interfaces:
        state = "off" if i.shut else "on"
        address = "switchport" if i.switchport else i.address or "-"
        print(f"  {i.name:<22} {state:<4} {address!s:<18} {i.description}".rstrip())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="flintcheck", description="Check router and switch configurations.")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("show", help="what's in a configuration")
    command.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args(argv)

    failed = False
    for path in args.files:
        try:
            show(load(path))
        except (OSError, ConfigError) as e:
            print(f"{path}: {e}", file=sys.stderr)
            failed = True
    return 2 if failed else 0
```
:::

:::solution tests/test_config.py
```python
from ipaddress import IPv4Interface
from pathlib import Path

import pytest

from flintcheck.config import ConfigError, parse
from flintcheck.device import read_device

CONFIGS = Path(__file__).parent.parent / "configs"


def test_indented_lines_belong_to_the_line_above():
    top = parse("interface Gi1\n description To the lab\n shutdown\nip ssh version 2\nend\n")
    assert [s.line for s in top.children] == ["interface Gi1", "ip ssh version 2", "end"]
    interface = next(top.find("interface"))
    assert interface.get("description") == "To the lab"
    assert interface.has("shutdown") and not top.has("shutdown")


def test_find_compares_whole_words():
    top = parse("ip http server-extras on\nno ip http server\nend\n")
    assert not top.has("ip http server")


def test_a_banner_is_text_and_not_configuration():
    top = parse("banner motd ^C\nip http server\nend\n^C\nhostname r1\nend\n")
    assert not top.has("ip http server")
    assert top.get("hostname") == "r1"


def test_a_banner_on_one_line():
    assert parse("banner login #Keep out#\nhostname r1\nend\n").get("hostname") == "r1"


def test_what_the_device_adds_around_the_configuration_is_left_out():
    top = parse("Building configuration...\n\nCurrent configuration : 90 bytes\n!\nhostname r1\nend\nr1#exit\n")
    assert [s.line for s in top.children] == ["hostname r1", "end"]


@pytest.mark.parametrize("text, message", [
    ("", "a part is missing"),
    ("hostname r1\ninterface Gi1\n ip addr", "a part is missing"),
    ("banner motd ^C\nhello\nend\n", "a part is missing"),
    ("show runing-config\n    ^\n% Invalid input detected at '^' marker.\n", "line 3: the device answered"),
])
def test_half_a_configuration_is_refused(text, message):
    with pytest.raises(ConfigError, match=message):
        parse(text)


def test_reading_a_device():
    device = read_device(parse((CONFIGS / "edge-r1.cfg").read_text()))
    assert (device.name, device.version, len(device.interfaces)) == ("edge-r1", "17.12", 3)
    first, _, last = device.interfaces
    assert first.address == IPv4Interface("203.0.113.2/30") and not first.shut
    assert last.address is None and last.shut


@pytest.mark.parametrize("line, message", [
    ("ip address 10.0.0.300 255.255.255.0", "can't read the address"),
    ("ip address 10.0.0.3", "can't read the address"),
])
def test_an_address_that_makes_no_sense(line, message):
    with pytest.raises(ConfigError, match=message):
        read_device(parse(f"hostname r1\ninterface Gi1\n {line}\nend\n"))
```
:::

`src/flintcheck/__init__.py` only has a docstring. The three configurations are invented, and all addresses are from ranges that are reserved for documentation or for private networks:

:::solution configs/edge-r1.cfg
```text
Building configuration...

Current configuration : 2214 bytes
!
! Last configuration change at 09:14:52 UTC Mon Dec 7 2026 by mreyes
!
version 17.12
service timestamps log datetime msec
service password-encryption
!
hostname edge-r1
!
enable secret 9 $9$2kVHnXq0example$Zc0Qexampleexampleexampleexampleexample
!
username netops privilege 15 secret 9 $9$9sLrexample$h1exampleexampleexampleexampleexample
!
ip domain name example.net
ip ssh version 2
!
interface GigabitEthernet0/0/0
 description To the internet provider
 ip address 203.0.113.2 255.255.255.252
 ip access-group FROM-INTERNET in
!
interface GigabitEthernet0/0/1
 description To core-sw1
 ip address 10.20.0.1 255.255.255.0
!
interface GigabitEthernet0/0/2
 no ip address
 shutdown
!
no ip http server
no ip http secure-server
ip route 0.0.0.0 0.0.0.0 203.0.113.1
!
ip access-list extended FROM-INTERNET
 10 deny ip 10.0.0.0 0.255.255.255 any
 20 permit tcp any host 203.0.113.2 established
 30 deny ip any any log
ip access-list standard MGMT
 10 permit 10.20.0.0 0.0.0.255
!
banner motd ^C
Authorised staff only.
ip http server is off on purpose. Ask netops.
^C
!
line con 0
 logging synchronous
line vty 0 4
 access-class MGMT in
 transport input ssh
line vty 5 15
 access-class MGMT in
 transport input ssh
!
ntp server 10.20.0.10
end
```
:::

:::solution configs/core-sw1.cfg
```text
!
! Last configuration change at 16:02:10 UTC Fri Dec 4 2026 by tlam
!
version 17.9
service password-encryption
!
hostname core-sw1
!
enable secret 9 $9$7example$q0exampleexampleexampleexampleexample
username netops privilege 15 secret 9 $9$5example$r2exampleexampleexampleexampleexample
!
ip ssh version 2
!
interface GigabitEthernet1/0/1
 description To edge-r1
 switchport mode trunk
!
interface GigabitEthernet1/0/2
 description Printer, telnet was removed 2026-10
 switchport access vlan 30
 switchport mode access
!
interface GigabitEthernet1/0/3
!
interface Vlan20
 description Management
 ip address 10.20.0.2 255.255.255.0
!
ip http server
ip http secure-server
!
ip access-list standard MGMT
 10 permit 10.20.0.0 0.0.0.255
!
snmp-server community public RO
!
line con 0
line vty 0 4
 access-class MGMT in
 transport input ssh
line vty 5 15
 transport input ssh
!
ntp server 10.20.0.10
end
```
:::

:::solution configs/branch-r2.cfg
```text
!
version 15.7
no service password-encryption
!
hostname branch-r2
!
enable password letmein-example
!
username admin privilege 15 password 0 changeme-example
!
interface GigabitEthernet0/0
 description To head office
 ip address 198.51.100.6 255.255.255.252
!
interface GigabitEthernet0/1
 description Branch network
 ip address 10.40.0.1 255.255.255.0
!
interface GigabitEthernet0/2
 no ip address
 shutdown
!
no ip http server
ip route 0.0.0.0 0.0.0.0 198.51.100.5
!
line con 0
line vty 0 4
 password branch-example
 login
 transport input telnet ssh
!
end
```
:::

## Self-check

> [!CHECK]
> - What may a module in the core not do, and what do you gain by it?
> - How does the parser find out which section a line belongs to?
> - Why is a configuration without `end` refused instead of read as far as it goes?
> - What does "parse, don't validate" mean for the type of an address?

## Checkpoint

You have a parser, a model with real types, and a program in two halves. Next: [F1.2: Rules that explain themselves](/tracks/python-full-scale/f1-2-rules) finds out what's wrong with these three devices. There's more than you'd think.
