"""The running configuration of a Cisco IOS lab.

A lab with ``config`` starts from that text, and every configuration command a player types changes
it, so ``show running-config`` prints what the router would. Mirrors
``web/assets/js/core/iosconf.js``. The commands it knows are in :data:`GRAMMAR`; the web app gets the
same table from ``scripts/make_fixtures.py`` (``iosgrammar.js``, generated: don't edit it).

How a line of the grammar reads
-------------------------------
``ip ospf cost|<num>``
    Words may be shortened. ``<num>`` and friends are values (see :func:`_value`). What stands before
    ``|`` is the setting: a new value replaces the old one. A second ``|`` adds the end to the setting
    (``neighbor <ip> route-map|<word>|in``). Without ``|`` the whole line is the setting, so
    ``ip route`` and ``network`` lines add up.
``interface <if> > interface``
    Opens a section, whose own commands are ``GRAMMAR["interface"]``.
``ip domain-name <word> = ip domain name <word>``
    Another way to write a command: IOS stores the second form.

Lines come out in the order of the table, as IOS prints them in its own order and not in yours.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable

#: Section kind -> the commands it takes, in the order ``show running-config`` prints them.
GRAMMAR: dict[str, list[str]] = {
    "global": [
        "version|<word>",
        "service timestamps debug|<line>",
        "service timestamps log|<line>",
        "service password-encryption",
        "no service password-encryption",
        "hostname|<word>",
        "boot system <word>",
        "logging buffered|<num>",
        "enable secret|<secret>",
        "enable password|<word>",
        "aaa new-model",
        "no aaa new-model",
        "aaa authentication login <word>|<line>",
        "aaa authorization exec <word>|<line>",
        "aaa accounting exec <word>|<line>",
        "errdisable recovery cause <word>",
        "errdisable recovery interval|<num>",
        "ip routing",
        "ip dhcp excluded-address <ip> <ip>",
        "ip dhcp excluded-address <ip>",
        "ip dhcp pool <word> > dhcp",
        "ip dhcp snooping vlan|<word>",
        "no ip dhcp snooping information option",
        "ip dhcp snooping",
        "ip arp inspection vlan|<word>",
        "no ip domain lookup",
        "no ip domain-lookup = no ip domain lookup",
        "ip domain name|<word>",
        "ip domain-name <word> = ip domain name <word>",
        "ip name-server <ip>",
        "ip cef",
        "ipv6 unicast-routing",
        "ipv6 cef",
        "username <word> privilege <num> secret|<secret>",
        "username <word> secret|<secret>",
        "username <word> password|<word>",
        "vtp domain|<word>",
        "vtp mode|(transparent|server|client|off)",
        "spanning-tree mode|(pvst|rapid-pvst|mst)",
        "spanning-tree portfast default",
        "spanning-tree portfast bpduguard default",
        "spanning-tree extend system-id",
        "spanning-tree vlan <word> priority|<num>",
        "spanning-tree vlan <word> root primary = spanning-tree vlan <word> priority 24576",
        "spanning-tree vlan <word> root secondary = spanning-tree vlan <word> priority 28672",
        "lldp run",
        "vlan <vlans> > vlan",
        "interface range <ifs> > interface",
        "interface <if> > interface",
        "router eigrp <num> > eigrp",
        "router ospf <num> > ospf",
        "router rip > rip",
        "router bgp <num> > bgp",
        "ip forward-protocol nd",
        "no ip http server",
        "ip http server",
        "no ip http secure-server",
        "ip http secure-server",
        "ip nat pool <word>|<ip> <ip> netmask <ip>",
        "ip nat pool <word>|<ip> <ip> prefix-length <num>",
        "ip nat inside source list <word>|interface <if> overload",
        "ip nat inside source list <word>|pool <word> overload",
        "ip nat inside source list <word>|pool <word>",
        "ip nat inside source static (tcp|udp) <ip> <num> interface <if> <num>",
        "ip nat inside source static (tcp|udp) <ip> <num> <ip> <num>",
        "ip nat inside source static <ip> <ip>",
        "ip route <ip> <ip> <if> <ip>",
        "ip route <ip> <ip> <ip> <num>",
        "ip route <ip> <ip> <ip>",
        "ip route <ip> <ip> <if> <num>",
        "ip route <ip> <ip> <if>",
        "ip ssh version|<num>",
        "ip ssh time-out|<num>",
        "ip ssh authentication-retries|<num>",
        "ip scp server enable",
        "ip as-path access-list <num> (permit|deny) <line>",
        "ip community-list standard <word> (permit|deny) <line>",
        "ip access-list standard <word> > acl",
        "ip access-list extended <word> > acl",
        "ip prefix-list <word> seq <num>|(permit|deny) <line>",
        "ip prefix-list <word> (permit|deny) <line>",
        "logging host <ip>",
        "logging trap|<word>",
        "ipv6 route <v6> <if> <v6>",
        "ipv6 route <v6> <v6>",
        "ipv6 route <v6> <v6> <num>",
        "ipv6 route <v6> <if>",
        "ipv6 router ospf <num> > ospf6",
        "ipv6 router eigrp <num> > eigrp6",
        "route-map <word> (permit|deny) <num> > route-map",
        "route-map <word> (permit|deny) = route-map <word> (permit|deny) 10",
        "route-map <word> = route-map <word> permit 10",
        "access-list <num> remark <line>",
        "access-list <num> (permit|deny) <line>",
        "snmp-server community <word> (ro|rw)",
        "snmp-server location|<line>",
        "snmp-server contact|<line>",
        "snmp-server enable traps|<line>",
        "snmp-server host <ip> version 2c <word>",
        "tacacs server <word> > tacacs",
        "banner motd|<banner>",
        "line (con|vty|aux) <num> <num> > line",
        "line (con|vty|aux) <num> > line",
        "line console <num> = line con <num>",
        "ntp server <ip>",
    ],
    "interface": [
        "description|<line>",
        "no switchport",
        "encapsulation dot1Q|<num> native",
        "encapsulation dot1Q|<num>",
        "ip address|<ip> <ip>",
        "ip address|dhcp",
        "ip address <ip> <ip> secondary",
        "no ip address",
        "ip access-group|<word>|in",
        "ip access-group|<word>|out",
        "ip helper-address <ip>",
        "no ip redirects",
        "no ip proxy-arp",
        "ip nat inside",
        "ip nat outside",
        "ip hello-interval eigrp <num>|<num>",
        "ip hold-time eigrp <num>|<num>",
        "ip summary-address eigrp <num> <ip> <ip>",
        "ip ospf network|(point-to-point|broadcast|non-broadcast|point-to-multipoint)",
        "ip ospf priority|<num>",
        "ip ospf hello-interval|<num>",
        "ip ospf dead-interval|<num>",
        "ip ospf <num> area|<area>",
        "ip ospf cost|<num>",
        "standby version|<num>",
        "standby <num> ip|<ip>",
        "standby <num> timers|<num> <num>",
        "standby <num> priority|<num>",
        "standby <num> preempt",
        "standby <num> track <num> decrement <num>",
        "vrrp <num> ip|<ip>",
        "vrrp <num> priority|<num>",
        "switchport access vlan|<num>",
        "switchport trunk encapsulation|dot1q",
        "switchport trunk native vlan|<num>",
        "switchport trunk allowed vlan|<line>",
        "switchport mode|(access|trunk)",
        "switchport mode|dynamic (auto|desirable)",
        "switchport nonegotiate",
        "switchport voice vlan|<num>",
        "switchport port-security maximum|<num>",
        "switchport port-security violation|(protect|restrict|shutdown)",
        "switchport port-security mac-address sticky",
        "switchport port-security mac-address <mac>",
        "switchport port-security aging time|<num>",
        "switchport port-security",
        "ip arp inspection trust",
        "shutdown",
        "bandwidth|<num>",
        "delay|<num>",
        "duplex|(auto|full|half)",
        "speed|(auto|10|100|1000)",
        "ipv6 address <v6> link-local",
        "ipv6 address <v6> eui-64",
        "ipv6 address <v6>",
        "ipv6 enable",
        "ipv6 nd other-config-flag",
        "ipv6 eigrp <num>",
        "ipv6 ospf network|(point-to-point|broadcast)",
        "ipv6 ospf cost|<num>",
        "ipv6 ospf <num> area|<area>",
        "negotiation auto",
        "clock rate|<num>",
        "channel-group|<num> mode (active|passive|on|desirable|auto)",
        "no cdp enable",
        "spanning-tree portfast",
        "spanning-tree bpduguard|(enable|disable)",
        "spanning-tree guard|(root|loop)",
        "ip dhcp snooping limit rate|<num>",
        "ip dhcp snooping trust",
    ],
    "eigrp": [
        "variance|<num>",
        "maximum-paths|<num>",
        "distribute-list <line>",
        "default-metric|<line>",
        "network <ip> <ip>",
        "network <ip>",
        "redistribute (ospf|bgp|eigrp) <num>|<rest>",
        "redistribute (static|connected|rip)|<rest>",
        "passive-interface default",
        "no passive-interface <if>",
        "passive-interface <if>",
        "eigrp router-id|<ip>",
        "eigrp stub|<rest>",
        "auto-summary",
    ],
    "ospf": [
        "router-id|<ip>",
        "auto-cost reference-bandwidth|<num>",
        "area <area> stub no-summary",
        "area <area> stub",
        "area <area> nssa",
        "area <area> range <ip> <ip>",
        "summary-address <ip> <ip>",
        "redistribute (eigrp|bgp|ospf) <num>|<rest>",
        "redistribute (static|connected|rip)|<rest>",
        "passive-interface default",
        "no passive-interface <if>",
        "passive-interface <if>",
        "network <ip> <ip> area|<area>",
        "default-information originate|<rest>",
        "default-metric|<num>",
        "distance|<line>",
        "maximum-paths|<num>",
    ],
    "rip": ["version|<num>", "passive-interface <if>", "network <ip>", "no auto-summary", "default-information originate"],
    "bgp": [
        "bgp router-id|<ip>",
        "bgp log-neighbor-changes",
        "bgp always-compare-med",
        "bgp default local-preference|<num>",
        "network <ip> mask <ip>",
        "network <ip>",
        "aggregate-address <ip> <ip>|<rest>",
        "redistribute (eigrp|ospf) <num>|<rest>",
        "redistribute (static|connected|rip)|<rest>",
        "neighbor <ip> remote-as|<num>",
        "neighbor <ip> description|<line>",
        "neighbor <ip> ebgp-multihop|<num>",
        "neighbor <ip> update-source|<if>",
        "neighbor <ip> next-hop-self",
        "neighbor <ip> send-community",
        "neighbor <ip> weight|<num>",
        "neighbor <ip> soft-reconfiguration inbound",
        "neighbor <ip> prefix-list|<word>|in",
        "neighbor <ip> prefix-list|<word>|out",
        "neighbor <ip> route-map|<word>|in",
        "neighbor <ip> route-map|<word>|out",
        "maximum-paths|<num>",
    ],
    "ospf6": [
        "router-id|<ip>",
        "auto-cost reference-bandwidth|<num>",
        "area <area> stub no-summary",
        "area <area> stub",
        "area <area> range <v6>",
        "redistribute (static|connected)|<rest>",
        "passive-interface default",
        "no passive-interface <if>",
        "passive-interface <if>",
        "default-information originate|<rest>",
    ],
    "tacacs": ["address ipv4|<ip>", "key|<word>"],
    "eigrp6": ["passive-interface <if>", "eigrp router-id|<ip>", "no shutdown"],
    "vlan": ["name|<word>"],
    "dhcp": [
        "network|<ip> <ip>",
        "default-router|<ip>",
        "dns-server|<line>",
        "domain-name|<word>",
        "lease|<line>",
    ],
    "acl": ["remark <line>", "<num> (permit|deny) <line>", "(permit|deny) <line>"],
    "route-map": [
        "description|<line>",
        "match as-path <num>",
        "match community <word>",
        "match ip address prefix-list <word>",
        "match ip address <word>",
        "match tag <num>",
        "match interface <if>",
        "set as-path prepend|<line>",
        "set community|<line>",
        "set ip next-hop|<ip>",
        "set local-preference|<num>",
        "set metric|<line>",
        "set metric-type|<word>",
        "set origin|(igp|incomplete)",
        "set tag|<num>",
        "set weight|<num>",
    ],
    "line": [
        "access-class|<word>|in",
        "exec-timeout|<num> <num>",
        "exec-timeout <num> = exec-timeout <num> 0",
        "password|<word>",
        "logging synchronous",
        "login local",
        "login",
        "transport input|(ssh|telnet|all|none)",
        "transport input|telnet ssh",
        "transport input|ssh telnet",
    ],
}

#: Settings IOS leaves out of ``show running-config`` because they are the default.
DEFAULTS = (
    "switchport mode dynamic auto", "switchport access vlan 1", "switchport trunk native vlan 1",
    "switchport port-security maximum 1", "switchport port-security violation shutdown",
    "exec-timeout 10 0", "ip ospf network broadcast", "ip ospf priority 1", "standby version 1", "duplex auto", "speed auto",
    "bgp default local-preference 100", "ip domain lookup",
)
#: Two settings of which only one can hold, although they start differently.
INSTEAD = {"login": "login local", "login local": "login", "ip nat inside": "ip nat outside", "ip nat outside": "ip nat inside"}
#: Interface names, in the order IOS lists them. The shortest form a player may type is two letters (one for g, f, s and t).
INTERFACES = ("Loopback", "Tunnel", "Port-channel", "FastEthernet", "GigabitEthernet", "TenGigabitEthernet", "Ethernet",
              "Serial", "Vlan", "Null")
#: Interfaces a player can create. The others must be in the lab's ``config``: they are hardware.
LOGICAL = ("Loopback", "Tunnel", "Port-channel", "Vlan")
MAX_CONFIG = 20000

_IP = re.compile(r"(?:(?:25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9]?[0-9])\.){3}(?:25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9]?[0-9])", re.ASCII)
_V6 = re.compile(r"(?=[0-9A-Fa-f:]*:[0-9A-Fa-f:]*:)[0-9A-Fa-f:]{2,39}(?:/[0-9]{1,3})?", re.ASCII)
_MAC = re.compile(r"[0-9A-Fa-f]{4}\.[0-9A-Fa-f]{4}\.[0-9A-Fa-f]{4}", re.ASCII)
_NUM = re.compile(r"[0-9]{1,10}", re.ASCII)
_IF_NAME = re.compile(r"([A-Za-z-]+)([0-9]+(?:/[0-9]+)*(?:\.[0-9]+)?)", re.ASCII)
_IF_NUMBER = re.compile(r"[0-9]+(?:/[0-9]+)*(?:\.[0-9]+)?", re.ASCII)
_VLANS = re.compile(r"[0-9]+(?:-[0-9]+)?(?:,[0-9]+(?:-[0-9]+)?)*", re.ASCII)
_REFUSED = re.compile(r"% (?:Invalid|Incomplete|Ambiguous|Bad)|rejected|overlaps", re.IGNORECASE)


def interface_name(name: str, number: str) -> str | None:
    """The full name of an interface: ``g`` and ``0/1`` give ``GigabitEthernet0/1``."""
    low = name.lower()
    if low in ("l", "p", "v", "n", "e") or not low:
        return None
    full = next((i for i in INTERFACES if i.lower().startswith(low)), None)
    return f"{full}{number}" if full else None


def _word_ok(typed: str, word: str) -> bool:
    return word.lower().startswith(typed.lower()) and len(typed) >= min(2, len(word))


def _interfaces(tokens: list[str], i: int) -> tuple[str, int] | None:
    """One interface from ``tokens[i]``, written as one word or as two (``g 0/1``)."""
    m = _IF_NAME.fullmatch(tokens[i])
    if m:
        name = interface_name(m[1], m[2])
        return (name, i + 1) if name else None
    if i + 1 < len(tokens) and tokens[i].replace("-", "").isalpha() and _IF_NUMBER.fullmatch(tokens[i + 1]):
        name = interface_name(tokens[i], tokens[i + 1])
        return (name, i + 2) if name else None
    if "null".startswith(tokens[i].lower()) and len(tokens[i]) >= 2:
        return "Null0", i + 1
    return None


def _range(text: str) -> str | None:
    """``f0/1 - 3 , g0/1`` as ``FastEthernet0/1,FastEthernet0/2,…``."""
    out: list[str] = []
    for part in re.sub(r"[ \t]*([,-])[ \t]*", r"\1", text).split(","):
        m = re.fullmatch(r"([A-Za-z]+(?:-channel)?)[ \t]*((?:[0-9]+/)*)([0-9]+)(?:-([0-9]+))?", part, re.ASCII)
        name = interface_name(m[1], "") if m else None
        if not m or not name:
            return None
        first, last = int(m[3]), int(m[4] or m[3])
        if last < first or last - first > 63:
            return None
        out += [f"{name}{m[2]}{n}" for n in range(first, last + 1)]
    return ",".join(out) if len(out) <= 64 else None


def _value(kind: str, tokens: list[str], i: int) -> tuple[str, int] | None:
    """Read one value at ``tokens[i]``. Returns ``(as IOS stores it, next position)``."""
    end = len(tokens)
    if kind == "rest":
        return " ".join(tokens[i:]), end
    if i >= end:
        return None
    t = tokens[i]
    if kind == "line":
        return " ".join(tokens[i:]), end
    if kind == "if":
        return _interfaces(tokens, i)
    if kind == "ifs":
        found = _range(" ".join(tokens[i:]))
        return (found, end) if found else None
    if kind == "secret":  # IOS stores a hash; the simulator does not make one up
        if t in ("5", "8", "9") and i + 1 < end:
            i += 1
        elif t == "0" and i + 1 < end:
            i += 1
        return "9 <removed>", i + 1
    if kind == "banner":
        text = " ".join(tokens[i:])
        if len(text) < 3 or text[-1] != text[0]:
            return None
        return f"^C{text[1:-1]}^C", end
    ok = {"word": lambda: True, "num": lambda: _NUM.fullmatch(t), "ip": lambda: _IP.fullmatch(t),
          "area": lambda: _NUM.fullmatch(t) or _IP.fullmatch(t), "v6": lambda: _V6.fullmatch(t),
          "mac": lambda: _MAC.fullmatch(t), "vlans": lambda: _VLANS.fullmatch(t)}[kind]()
    if not ok:
        return None
    return (t.upper() if kind == "v6" else t.lower() if kind == "mac" else t), i + 1


@dataclass(frozen=True)
class _Template:
    order: int
    words: tuple[str, ...]          # literals, <values> and (a|b) choices, without the | marks
    marks: tuple[int, ...]          # where the | marks stand
    opens: str                      # the section kind it opens, or ""
    alias: tuple[str, ...]          # the form IOS stores, or ()


def _compile(rows: list[str]) -> list[_Template]:
    out = []
    for order, row in enumerate(rows):
        row, _, alias = row.partition(" = ")
        row, _, opens = row.partition(" > ")
        words: list[str] = []
        marks: list[int] = []
        for word in re.sub(r"\|(?![^(]*\))", " | ", row).split():
            if word == "|":
                marks.append(len(words))
            else:
                words.append(word)
        out.append(_Template(order, tuple(words), tuple(marks), opens, tuple(alias.split())))
    return out


_TEMPLATES = {kind: _compile(rows) for kind, rows in GRAMMAR.items()}


@dataclass
class Setting:
    """A configuration line IOS understood: its full text, which setting it is, and where it goes."""
    text: str
    key: str
    order: int
    opens: str = ""


def _fit(template: _Template, tokens: list[str], whole: bool = True) -> tuple[list[str], int] | None:
    """The full words of ``tokens`` under ``template`` and how many were typed in full, or ``None``.

    With ``whole=False`` the line may stop early (``no neighbor 192.0.2.1``).
    """
    out: list[str] = []
    exact = 0
    i = 0
    for word in template.words:
        if i >= len(tokens) and word != "<rest>":
            return (out, exact) if not whole and out else None
        if word[0] == "<":
            found = _value(word[1:-1], tokens, i)
            if found is None:
                return None
            out.append(found[0])
            i = found[1]
            continue
        choices = word[1:-1].split("|") if word[0] == "(" else [word]
        typed = tokens[i]
        hit = next((c for c in choices if c.lower() == typed.lower()), None)
        if hit:
            exact += 1
        else:
            hit = next((c for c in choices if _word_ok(typed, c)), None)
            if hit is None:
                return None
        out.append(hit)
        i += 1
    return (out, exact) if i >= len(tokens) else None


def _key(template: _Template, words: list[str]) -> str:
    if template.marks:
        words = words[:template.marks[0]] + (words[template.marks[1]:] if len(template.marks) > 1 else [])
    elif words[0] == "no":
        words = words[1:]
    return " ".join(words)


def understand(kind: str, line: str) -> Setting | None:
    """Read a configuration line in a section of ``kind`` (``"global"`` outside of one). ``None`` when IOS would refuse it."""
    tokens = line.split()
    if not tokens or kind not in _TEMPLATES:
        return None
    best: tuple[int, _Template, list[str]] | None = None
    for template in _TEMPLATES[kind]:
        found = _fit(template, tokens)
        if found and (best is None or found[1] > best[0]):
            best = (found[1], template, found[0])
    if best is None:
        return None
    _, template, words = best
    if template.alias:
        values = iter([w for w, t in zip(words, template.words) if t[0] in "<("])
        return understand(kind, " ".join(next(values) if t[0] in "<(" else t for t in template.alias))
    return Setting(" ".join(w for w in words if w), _key(template, words), template.order, template.opens)


def _beginning(kind: str, tokens: list[str]) -> str | None:
    """The full words of the start of a line, for ``no neighbor 192.0.2.1``. ``None`` when no command starts so."""
    best: tuple[int, list[str]] | None = None
    for template in _TEMPLATES[kind]:
        found = _fit(template, tokens, whole=False)
        if found and not template.alias and (best is None or found[1] > best[0]):
            best = (found[1], found[0])
    return " ".join(best[1]) if best else None


@dataclass
class Section:
    head: Setting
    kind: str
    lines: list[Setting] = field(default_factory=list)


class IosConfig:
    """A configuration that commands can change. ``text`` is the lab's ``config`` or a saved :meth:`text`."""

    def __init__(self, text: str = ""):
        self.lines: list[Setting] = []
        self.sections: list[Section] = []
        #: Lines of ``text`` that are not in the grammar: ``(line number, line)``.
        self.unknown: list[tuple[int, str]] = []
        current: list[Section] = []
        for number, raw in enumerate(text.split("\n"), 1):
            line = raw.strip()
            if not line or line == "!" or line == "end":
                continue
            if raw[0] == " ":
                found = understand(current[0].kind, line) if current else None
                if found and not found.opens:
                    self._put(current[0].lines, found)
                    continue
            else:
                current = []
                found = understand("global", line)
                if found and found.opens:
                    current = [self._section(h) for h in self._heads(found)]
                    continue
                if found:
                    self._put(self.lines, found)
                    continue
            self.unknown.append((number, line))

    # -- changing it -----------------------------------------------------------
    def apply(self, typed: str, heads: list[str]) -> tuple[bool, list[str], bool] | None:
        """Type one configuration command in the sections ``heads`` (none: global configuration).

        Returns ``(opened, heads, is_global)``: whether it opened a section, the sections the next line
        goes to, and whether it was a global command. ``None`` when IOS would refuse the line.
        """
        here = [s for s in self.sections if s.head.text in heads]
        if here:
            if self._change(here[0].kind, typed, [s.lines for s in here]):
                self._follow(here, typed)
                return False, heads, False
        found = understand("global", typed)
        if found and found.opens:
            names = self._heads(found)
            if any(self._is_missing_hardware(n) for n in names):
                return None
            return True, [self._section(n, fresh=True).head.text for n in names], True
        if self._change("global", typed, [self.lines]):
            return False, [], True
        return None

    def _change(self, kind: str, typed: str, places: list[list[Setting]]) -> bool:
        found = understand(kind, typed)
        words = typed.split()
        if found and not found.opens:
            for lines in places:
                self._set(kind, lines, found)
            return True
        if words[0].lower() != "no" or len(words) < 2:
            opposite = understand(kind, f"no {typed}")  # "ip domain lookup" takes "no ip domain lookup" away
            if not opposite or not opposite.text.startswith("no "):
                return False
            for lines in places:
                lines[:] = [s for s in lines if s.text != opposite.text]
            return True
        whole = understand(kind, " ".join(words[1:]))
        gone = whole.text if whole else _beginning(kind, words[1:])
        if gone is None:
            return False
        for lines in places:
            had_address = any(s.key == "ip address" for s in lines)
            lines[:] = [s for s in lines if s.text != gone and not (
                s.text.startswith(f"{gone} ") if whole is None else whole.text == whole.key == s.key)]
            if kind == "interface" and had_address and not any(s.key == "ip address" for s in lines):
                self._put(lines, understand("interface", "no ip address"))
        if kind == "global":
            self.sections = [s for s in self.sections if s.head.text != gone or self._is_hardware(s.head.text)]
        return True

    def _set(self, kind: str, lines: list[Setting], new: Setting) -> None:
        if new.text.startswith("no passive-interface "):
            plain = new.text[3:]
            if any(s.text == plain for s in lines) or not any(s.text == "passive-interface default" for s in lines):
                lines[:] = [s for s in lines if s.text != plain]
                return
        if kind == "global" and new.text.startswith("ip prefix-list ") and " seq " not in new.text:
            words = new.text.split(" ")
            used = [int(s.text.split(" ")[4]) for s in lines if s.text.startswith(f"ip prefix-list {words[2]} seq ")]
            number = (max(used, default=0) // 5 + 1) * 5
            new = understand(kind, " ".join([*words[:3], "seq", str(number), *words[3:]])) or new
        other = INSTEAD.get(new.text)
        if other:
            lines[:] = [s for s in lines if s.text != other]
        self._put(lines, new)

    @staticmethod
    def _put(lines: list[Setting], new: Setting) -> None:
        for i, old in enumerate(lines):
            if old.key == new.key:
                if new.text in DEFAULTS:
                    del lines[i]
                else:
                    lines[i] = new
                return
        if new.text not in DEFAULTS:
            lines.append(new)

    def _follow(self, here: list[Section], typed: str) -> None:
        """What IOS does by itself: a channel group makes its port channel, whose switchport lines go to the members."""
        for section in here:
            group = next((s.text.split(" ")[1] for s in section.lines if s.key == "channel-group"), None)
            if group and typed.split()[0].lower()[:2] == "ch":
                self._section(understand("global", f"interface Port-channel{group}"))
            m = re.fullmatch(r"interface Port-channel([0-9]+)", section.head.text)
            if m and _word_ok(typed.split()[typed.lower().startswith("no ")], "switchport"):
                members = [s.lines for s in self.sections if any(x.text.startswith(f"channel-group {m[1]} ") for x in s.lines)]
                self._change("interface", typed, members)

    def _heads(self, found: Setting) -> list[Setting]:
        """The sections a line opens: one, or several for a range of interfaces, VLANs or terminal lines."""
        text = found.text
        if text.startswith("interface range "):
            return [understand("global", f"interface {name}") for name in text[16:].split(",")]
        if text.startswith("vlan "):
            numbers: list[int] = []
            for part in text[5:].split(","):
                first, _, last = part.partition("-")
                numbers += range(int(first), min(int(last or first), int(first) + 63) + 1)
            return [understand("global", f"vlan {n}") for n in numbers]
        m = re.fullmatch(r"line vty ([0-9]+)(?: ([0-9]+))?", text)
        if m:
            first, last = int(m[1]), int(m[2] or m[1])
            out, top = [], first
            for s in self.sections:
                v = re.fullmatch(r"line vty ([0-9]+) ([0-9]+)", s.head.text)
                if v and int(v[1]) <= last and int(v[2]) >= first:
                    out.append(s.head)
                    top = max(top, int(v[2]) + 1)
            if not out:
                return [found]
            if top <= last:
                out.append(understand("global", f"line vty {top} {last}"))
            return out
        return [found]

    def _section(self, head: Setting, fresh: bool = False) -> Section:
        for s in self.sections:
            if s.head.text == head.text:
                return s
        new = Section(head, head.opens)
        if fresh and head.opens == "interface":
            new.lines.append(understand("interface", "no ip address"))
        if fresh and head.opens == "bgp":
            new.lines.append(understand("bgp", "bgp log-neighbor-changes"))
        self.sections.append(new)
        return new

    @staticmethod
    def _is_hardware(head: str) -> bool:
        return head.startswith("interface ") and "." not in head and not head[10:].startswith(LOGICAL)

    def _is_missing_hardware(self, head: Setting) -> bool:
        name = head.text.split(".")[0]
        return self._is_hardware(name) and not any(s.head.text == name for s in self.sections)

    # -- printing it -----------------------------------------------------------
    def text(self, everything: bool = False) -> str:
        """The configuration as IOS prints it, from the first ``!`` to ``end``.

        ``everything`` also lists the VLANs a VTP server keeps to itself, for saving a session.
        """
        blocks: list[tuple[tuple, list[str]]] = []
        for n, s in enumerate(self.lines):
            blocks.append(((s.order, 0, [], n), [s.text]))
        hidden = not everything and not any(s.text in ("vtp mode transparent", "vtp mode off") for s in self.lines)
        for n, sec in enumerate(self.sections):
            if sec.kind == "vlan" and hidden:
                continue  # a VTP server keeps its VLANs in vlan.dat
            rank, numbers = 0, [int(x) for x in re.findall(r"[0-9]+", sec.head.text)]
            order = sec.head.order
            if sec.kind == "interface":
                name = sec.head.text[10:]
                rank = next(i for i, x in enumerate(INTERFACES) if name.startswith(x))
            elif sec.kind == "line":  # con, aux, vty, without a ! in between
                order = next(t.order for t in _TEMPLATES["global"] if t.opens == "line")
                rank = ("con", "aux", "vty").index(sec.head.text.split(" ")[1])
            elif sec.kind != "vlan":
                numbers = []
            blocks.append(((order, rank, numbers, n), [sec.head.text, *(" " + t for t in self._ordered(sec))]))
        blocks.sort(key=lambda b: b[0])
        out = ["!"]
        last = ""
        for _, lines in blocks:
            words = lines[0].split(" ")
            group = " ".join(words[:2]) if words[0] in ("ip", "ipv6") else words[0]
            is_section = group != "line" and any(s.head.text == lines[0] for s in self.sections)
            if out[-1] != "!" and (is_section or group != last):
                out.append("!")
            out += lines
            if is_section:
                out.append("!")
            last = group
        if out[-1] != "!":
            out.append("!")
        return "\n".join([*out, "end"])

    @staticmethod
    def _ordered(section: Section) -> list[str]:
        """A section's lines in IOS's order. BGP keeps the lines of one neighbor together.

        Access lists keep your order, or go by number when every line has one.
        """
        if section.kind == "acl":
            texts = [s.text for s in section.lines]
            numbered = all(_NUM.fullmatch(t.split(" ")[0]) for t in texts)
            return sorted(texts, key=lambda t: int(t.split(" ")[0])) if numbered else texts
        first: dict[str, int] = {}
        keyed = []
        for n, s in enumerate(section.lines):
            order, peer = s.order, 0
            if s.text.startswith("neighbor "):
                peer = first.setdefault(s.text.split(" ")[1], len(first) + 1)
                order = next(t.order for t in _TEMPLATES[section.kind] if t.words[0] == "neighbor")
            keyed.append((order, peer, s.order, n, s.text))
        return [k[4] for k in sorted(keyed)]

    def show(self, typed: str) -> str | None:
        """The output of ``show running-config`` and its forms (``| section``, ``interface g0/1``), else ``None``."""
        head, bar, tail = typed.partition("|")
        words = head.split()
        if len(words) < 2 or not _word_ok(words[0], "show") or not _word_ok(words[1], "running-config"):
            return None
        body = self.text()
        if len(words) > 2:
            if not _word_ok(words[2], "interface"):
                return None
            found = understand("global", " ".join(words[2:]))
            section = next((s for s in self.sections if found and s.head.text == found.text), None)
            if section is None or section.kind != "interface":
                return None
            body = "\n".join(["!", section.head.text, *(" " + t for t in self._ordered(section)), "end"])
        if not bar:
            return f"Building configuration...\n\nCurrent configuration : {len(body) + 1} bytes\n{body}"
        return filtered(body, tail)


def filtered(body: str, tail: str) -> str | None:
    """``show ... | section WORD`` and ``include``, ``exclude``, ``begin``. ``WORD`` is text, with ``^``, ``$`` and ``|``."""
    words = tail.strip().split(None, 1)
    if len(words) != 2:
        return None
    mode = next((m for m in ("section", "include", "exclude", "begin") if m.startswith(words[0].lower())), None)
    if mode is None:
        return None
    wanted: list[Callable[[str], bool]] = []
    for part in words[1].split("|"):
        start, end = part.startswith("^"), part.endswith("$")
        text = part[start:len(part) - end]
        wanted.append(lambda s, t=text, a=start, z=end: (s == t if a and z else s.startswith(t) if a else s.endswith(t) if z else t in s))
    lines = body.split("\n")
    hits = [any(w(line) for w in wanted) for line in lines]
    if mode == "begin":
        return "\n".join(lines[hits.index(True):]) if True in hits else ""
    if mode == "section":
        inside = False
        for i, line in enumerate(lines):
            if hits[i]:
                inside = line[:1] != " "
            elif inside and line[:1] == " ":
                hits[i] = True
            else:
                inside = False
    return "\n".join(line for line, hit in zip(lines, hits) if hit != (mode == "exclude"))


def refused(output: str) -> bool:
    """Whether a lab's own reply to a configuration command is an error, so the command changes nothing."""
    return bool(_REFUSED.search(output))


def section_heads(text: str) -> list[str]:
    """The sections a line such as ``interface range f0/1 - 4`` opens, in full. Empty when it opens none."""
    found = understand("global", text)
    return [h.text for h in IosConfig()._heads(found)] if found and found.opens else []


def saved_reply(typed: str) -> str | None:
    """The output of ``copy running-config startup-config`` or ``write memory``, else ``None``."""
    words = typed.split()
    if len(words) == 3 and all(_word_ok(w, full) for w, full in zip(words, ("copy", "running-config", "startup-config"))):
        return "Destination filename [startup-config]? \nBuilding configuration...\n[OK]"
    if words and len(words) <= 2 and all(_word_ok(w, full) for w, full in zip(words, ("write", "memory"))):
        return "Building configuration...\n[OK]"
    return None


def is_show_startup(typed: str) -> bool:
    """Whether the line is ``show startup-config``."""
    words = typed.split()
    return len(words) == 2 and _word_ok(words[0], "show") and _word_ok(words[1], "startup-config")


def check_config(raw: Any, add: Callable[[str, str], None]) -> str:
    """Validate a lab's ``config``. Problems go to ``add(path, message)``; returns the text as IOS would print it."""
    if not isinstance(raw, str) or not raw.strip():
        add("config", "must be a non-empty string")
        return ""
    if len(raw) > MAX_CONFIG:
        add("config", f"at most {MAX_CONFIG} characters")
        return ""
    config = IosConfig(raw)
    for number, line in config.unknown[:10]:
        add("config", f'line {number} is not an IOS command this simulator knows: "{line}"')
    return config.text(everything=True)
