"""Questions made on the fly: subnetting, wildcard masks, number bases and routing.

Mirrors ``web/assets/js/core/generate.js``. ``tests/fixtures/generate.json`` (written by
``scripts/make_fixtures.py``) is checked by both test suites, so the same id gives the
same question in the terminal and the browser.

A generated question is known by its id, ``<kind>-<style>-<seed>`` such as
``network-t-9f3a21c0``: what it asks, whether it is typed (``t``) or chosen (``c``), and
the 32-bit seed its numbers come from. :func:`build_question` makes the question again
from the id alone. That makes every kind permanent: changing how an existing kind draws
its numbers would change questions people have flagged, so add a new kind instead.
"""
from __future__ import annotations

import math
import re
import secrets
from dataclasses import dataclass
from typing import Any, Callable

from .errors import ErrorCode, InvalidArgumentError, QuizStateError
from .models import Deck, Question
from .schema import DIFFICULTIES, LIMITS, validate_question

#: How answers are given: a mix, all typed, or all multiple choice.
STYLES = ("mixed", "typed", "choice")


@dataclass(frozen=True)
class Topic:
    id: str
    title: str
    about: str


TOPICS = (
    Topic("subnetting", "Endless subnetting", "Masks, network and broadcast addresses, host ranges, sizing and summary routes."),
    Topic("wildcard", "Endless wildcard masks", "Wildcard masks and the ACL and OSPF lines that use them."),
    Topic("numbers", "Endless binary and hex", "Binary, decimal and hexadecimal, both ways, and powers of two."),
    Topic("routing", "Endless route selection", "Administrative distance, longest match, OSPF cost and the EIGRP metric."),
)


# --- random numbers -----------------------------------------------------------

class Rng:
    """mulberry32, the generator of ``web/assets/js/core/random.js``."""

    def __init__(self, seed: int):
        self._a = seed & 0xFFFFFFFF

    def random(self) -> float:
        self._a = (self._a + 0x6D2B79F5) & 0xFFFFFFFF
        t = self._a
        t = ((t ^ (t >> 15)) * (t | 1)) & 0xFFFFFFFF
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & 0xFFFFFFFF)) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296

    def int(self, low: int, high: int) -> int:
        """A whole number from ``low`` to ``high``, both included."""
        return low + math.floor(self.random() * (high - low + 1))

    def pick(self, items):
        return items[self.int(0, len(items) - 1)]

    def shuffled(self, items) -> list:
        out = list(items)
        for i in range(len(out) - 1, 0, -1):
            j = self.int(0, i)
            out[i], out[j] = out[j], out[i]
        return out


# --- addresses ----------------------------------------------------------------

ORDINAL = ("", "first", "second", "third", "fourth")


def _ip(value: int) -> str:
    return ".".join(str(value // 256 ** n % 256) for n in (3, 2, 1, 0))


def _size(prefix: int) -> int:
    return 2 ** (32 - prefix)


def _mask(prefix: int) -> str:
    return _ip(2 ** 32 - _size(prefix))


def _wild(prefix: int) -> str:
    return _ip(_size(prefix) - 1)


def _network(rng: Rng, prefix: int) -> int:
    """The address of a random private network."""
    first, low, high = rng.pick(((10, 0, 255), (172, 16, 31), (192, 168, 168)))
    value = first * 2 ** 24 + rng.int(low, high) * 2 ** 16 + rng.int(0, 255) * 256 + rng.int(0, 255)
    return value // _size(prefix) * _size(prefix)


def _host(rng: Rng, network: int, prefix: int) -> int:
    return network + rng.int(1, _size(prefix) - 2)


def _steps(prefix: int, address: int) -> str:
    """How to find the subnet of ``address``: the block size and where it falls."""
    octet = (prefix + 7) // 8
    step = 2 ** (8 * octet - prefix)
    value = address // 256 ** (4 - octet) % 256
    start = value // step * step
    return (f"A /{prefix} mask is {_mask(prefix)}. 256 - {256 - step} = {step}, so subnets go up in steps of {step} "
            f"in the {ORDINAL[octet]} octet. {value} falls in the block from {start} to {start + step - 1}.")


def _subnet(rng: Rng, low: int, high: int) -> tuple[int, int, int]:
    """(prefix, network, host) with a prefix that doesn't end on an octet."""
    prefix = rng.pick([p for p in range(low, high + 1) if p % 8])
    network = _network(rng, prefix)
    return prefix, network, _host(rng, network, prefix)


def _count(n: int) -> list[str]:
    """A number as people type it: 4094 or 4,094."""
    return [str(n), f"{n:,}"] if n >= 1000 else [str(n)]


# --- kinds --------------------------------------------------------------------
# Each returns prompt, right, wrong (common mistakes) and why, and optionally
# accept (other ways to type the answer), code, more (used when wrong is too short).

Made = dict[str, Any]


def _mask_of(rng: Rng) -> Made:
    p = rng.int(8, 30)
    full, rest = p // 8, p % 8
    fill = f"/{p} means {p} one bits: {full} full octet{'' if full == 1 else 's'} of 255"
    why = (f"{fill}, and {rest} more bit{'' if rest == 1 else 's'} in the {ORDINAL[full + 1]}: "
           f"{'1' * rest + '0' * (8 - rest)} is {256 - 2 ** (8 - rest)}.") if rest else f"{fill}."
    return dict(prompt=f"What is the subnet mask of a /{p} prefix?", right=_mask(p),
                wrong=[_mask(p - 1), _mask(p + 1), _mask(p + 2), _wild(p)], why=why)


def _prefix_of(rng: Rng) -> Made:
    p = rng.int(8, 30)
    full, rest = p // 8, p % 8
    fill = f"{full} full octet{'' if full == 1 else 's'} of 255 {'is' if full == 1 else 'are'} {full * 8} bits"
    why = (f"{fill}. {256 - 2 ** (8 - rest)} is {'1' * rest + '0' * (8 - rest)}, {rest} more. "
           f"{full * 8} + {rest} = {p}.") if rest else f"{fill}."
    return dict(prompt=f"Write the subnet mask {_mask(p)} as a prefix length.", right=f"/{p}", accept=[f"/{p}", str(p)],
                wrong=[f"/{p - 2}", f"/{p - 1}", f"/{p + 1}", f"/{p + 2}"], why=why)


def _hosts(rng: Rng) -> Made:
    p = rng.int(20, 30)
    h = 32 - p
    n = 2 ** h - 2
    return dict(prompt=f"How many usable host addresses does a /{p} subnet have?", right=str(n), accept=_count(n),
                wrong=[str(2 ** h), str(2 ** (h - 1)), str(2 ** (h + 1) - 2), str(2 ** (h + 1))],
                why=f"32 - {p} = {h} host bits. 2^{h} = {2 ** h}, minus the network and the broadcast address is {n}.")


def _network_of(low: int, high: int) -> Callable[[Rng], Made]:
    def make(rng: Rng) -> Made:
        p, net, host = _subnet(rng, low, high)
        rest = " and the octets after it are 0" if p < 24 else ""
        return dict(prompt=f"What is the network address of {_ip(host)}/{p}?", right=_ip(net), accept=[_ip(net), f"{_ip(net)}/{p}"],
                    wrong=[_ip(net + _size(p)), _ip(net - _size(p)), _ip(net + _size(p) - 1), _ip(net + _size(p) // 2)],
                    why=f"{_steps(p, host)} The network address is the start of the block{rest}: {_ip(net)}.")
    return make


def _broadcast_of(low: int, high: int) -> Callable[[Rng], Made]:
    def make(rng: Rng) -> Made:
        p, net, host = _subnet(rng, low, high)
        last = net + _size(p) - 1
        rest = " and the octets after it are 255" if p < 24 else ""
        return dict(prompt=f"What is the broadcast address of the subnet that holds {_ip(host)}/{p}?", right=_ip(last),
                    wrong=[_ip(last + _size(p)), _ip(last - _size(p)), _ip(last - 1), _ip(net + _size(p) // 2 - 1), _ip(last + 1)],
                    why=f"{_steps(p, host)} The broadcast address is the end of the block{rest}: {_ip(last)}.")
    return make


def _first_host(rng: Rng) -> Made:
    p, net, host = _subnet(rng, 20, 29)
    return dict(prompt=f"What is the first usable host address in the subnet of {_ip(host)}/{p}?", right=_ip(net + 1),
                wrong=[_ip(net), _ip(net + 2), _ip(net + _size(p) + 1), _ip(net - _size(p) + 1)],
                why=f"{_steps(p, host)} The network address is {_ip(net)}, and the first host comes right after it.")


def _last_host(rng: Rng) -> Made:
    p, net, host = _subnet(rng, 20, 29)
    last = net + _size(p) - 1
    return dict(prompt=f"What is the last usable host address in the subnet of {_ip(host)}/{p}?", right=_ip(last - 1),
                wrong=[_ip(last), _ip(last - 2), _ip(last + 1), _ip(last + _size(p) - 1)],
                why=f"{_steps(p, host)} The broadcast address is {_ip(last)}, and the last host comes right before it.")


def _next_subnet(rng: Rng) -> Made:
    p, net, _ = _subnet(rng, 18, 29)
    size = _size(p)
    octet = (p + 7) // 8
    return dict(prompt=f"What is the network address of the /{p} subnet that comes right after {_ip(net)}/{p}?",
                right=_ip(net + size), accept=[_ip(net + size), f"{_ip(net + size)}/{p}"],
                wrong=[_ip(net + size - 1), _ip(net + 2 * size), _ip(net + size // 2), _ip(net + size + 1)],
                why=f"A /{p} mask is {_mask(p)}, so subnets go up in steps of {2 ** (8 * octet - p)} in the {ORDINAL[octet]} octet. "
                    f"After {_ip(net)} comes {_ip(net + size)}.")


def _fit_hosts(rng: Rng) -> Made:
    h = rng.int(3, 11)
    n = rng.int(2 ** (h - 1) - 1, 2 ** h - 2)
    p = 32 - h
    return dict(prompt=f"A subnet needs room for {n} hosts. What is the longest prefix (the smallest subnet) that fits them?",
                right=f"/{p}", accept=[f"/{p}", str(p), _mask(p)], wrong=[f"/{p - 2}", f"/{p - 1}", f"/{p + 1}", f"/{p + 2}"],
                why=f"{h} host bits give 2^{h} - 2 = {2 ** h - 2} hosts, and {h - 1} would give only {2 ** (h - 1) - 2}. "
                    f"32 - {h} = {p}.")


def _subnets_in(rng: Rng) -> Made:
    big = rng.int(16, 24)
    d = rng.int(1, 6)
    net = _network(rng, big)
    n = 2 ** d
    return dict(prompt=f"How many /{big + d} subnets fit in {_ip(net)}/{big}?", right=str(n),
                wrong=[str(n * 2), str(n * 4), str(d), str(2 ** (32 - big - d) - 2), str(n * 8)],
                why=f"{big + d} - {big} = {d} borrowed bit{'' if d == 1 else 's'}, and 2^{d} = {n}.")


def _same_subnet(rng: Rng) -> Made:
    p, net, host = _subnet(rng, 20, 28)
    size = _size(p)
    other = net + 1 + (host - net - 1 + rng.int(1, size - 3)) % (size - 2)
    return dict(prompt=f"Which address is in the same subnet as {_ip(host)}/{p}?", right=_ip(other),
                wrong=[_ip(_host(rng, net + k * size, p)) for k in (-2, -1, 1, 2)],
                why=f"{_steps(p, host)} The subnet runs from {_ip(net)} to {_ip(net + size - 1)}.")


def _summary(rng: Rng) -> Made:
    k = rng.int(1, 3)
    p = 24 - k
    net = _network(rng, p)
    count = 2 ** k
    lines = [f"{_ip(net + i * 256)}/24" for i in range(count)]
    third = net // 256 % 256
    return dict(prompt=f"Which single summary route covers exactly these {count} networks?", code="\n".join(lines),
                right=f"{_ip(net)}/{p}", accept=[f"{_ip(net)}/{p}", f"{_ip(net)} /{p}", f"{_ip(net)} {_mask(p)}"],
                wrong=[f"{_ip(net)}/{p + 1}", f"{_ip(net // _size(p - 1) * _size(p - 1))}/{p - 1}", f"{_ip(net)}/{p + 2}",
                       f"{_ip(net + _size(p) - 256)}/{p}"],
                why=f"{count} networks in a row need {k} fewer prefix bit{'' if k == 1 else 's'}: 24 - {k} = {p}. "
                    f"A /{p} is {count} wide in the third octet, and {third} is a multiple of {count}, so it starts at {_ip(net)}.")


def _wildcard_prefix(rng: Rng) -> Made:
    p = rng.int(8, 30)
    return dict(prompt=f"What is the wildcard mask of a /{p} network?", right=_wild(p),
                wrong=[_mask(p), _wild(p - 1), _wild(p + 1), _wild(p + 2)],
                why=f"The mask is {_mask(p)}. A wildcard mask is 255 minus each octet of the mask: {_wild(p)}.")


def _wildcard_mask(rng: Rng) -> Made:
    p = rng.pick([p for p in range(9, 31) if p % 8])
    last = 256 - 2 ** (8 - p % 8)
    return dict(prompt=f"What is the wildcard mask for the subnet mask {_mask(p)}?", right=_wild(p),
                wrong=[_wild(p - 1), _wild(p + 1), _ip(_size(p)), _wild(p + 2)],
                why=f"Take each octet of the mask from 255. The {ORDINAL[(p + 7) // 8]} octet gives 255 - {last} = {255 - last}: {_wild(p)}.")


def _mask_wildcard(rng: Rng) -> Made:
    p = rng.pick([p for p in range(9, 31) if p % 8])
    return dict(prompt=f"Which subnet mask matches the wildcard mask {_wild(p)}?", right=_mask(p),
                wrong=[_mask(p - 1), _mask(p + 1), _mask(p + 2), _mask(p - p % 8)],
                why=f"Take each octet of the wildcard from 255: {_mask(p)}, which is /{p}.")


def _acl_entry(rng: Rng) -> Made:
    p, net, host = _subnet(rng, 20, 30)
    n = rng.int(1, 99)
    return dict(prompt=f"access-list {n} permit must match exactly the subnet that holds {_ip(host)}/{p}. "
                       "Give the network address and the wildcard mask that follow it.",
                right=f"{_ip(net)} {_wild(p)}",
                wrong=[f"{_ip(net)} {_mask(p)}", f"{_ip(net)} {_wild(p - 1)}", f"{_ip(net)} {_wild(p + 1)}",
                       f"{_ip(net + _size(p))} {_wild(p)}"],
                why=f"{_steps(p, host)} The network is {_ip(net)}, and the wildcard of {_mask(p)} is {_wild(p)}.")


def _acl_last(rng: Rng) -> Made:
    p, net, _ = _subnet(rng, 18, 30)
    size = _size(p)
    n = rng.int(1, 99)
    return dict(prompt="What is the last address that this entry matches?", code=f"access-list {n} permit {_ip(net)} {_wild(p)}",
                right=_ip(net + size - 1), wrong=[_ip(net + size - 2), _ip(net + size), _ip(net + 2 * size - 1), _ip(net + size // 2 - 1)],
                why=f"Add the wildcard to the address, octet by octet: {_ip(net)} + {_wild(p)} = {_ip(net + size - 1)}.")


def _ospf_network(rng: Rng) -> Made:
    p, net, host = _subnet(rng, 20, 30)
    area = rng.pick((0, 0, 1, 2, 10, 20))
    line = f"network {_ip(net)} {{}} area {area}"
    return dict(prompt=f"An interface has the address {_ip(host)} {_mask(p)}. Under router ospf 1, which line enables OSPF "
                       f"on its whole subnet in area {area}? Use the network address.",
                right=line.format(_wild(p)), match="abbrev", language="cisco-ios", shell="R1(config-router)#",
                wrong=[line.format(_mask(p)), line.format(_wild(p - 1)), line.format(_wild(p + 1)),
                       f"network {_ip(net + _size(p))} {_wild(p)} area {area}"],
                why=f"{_steps(p, host)} OSPF takes the network address with a wildcard mask, {_wild(p)}, not a subnet mask.")


def _wildcard_match(rng: Rng) -> Made:
    p, net, host = _subnet(rng, 18, 29)
    size = _size(p)
    n = rng.int(1, 99)
    return dict(prompt="Which source address does this entry match?", code=f"access-list {n} permit {_ip(net)} {_wild(p)}",
                right=_ip(host), wrong=[_ip(_host(rng, net + k * size, p)) for k in (-2, -1, 1, 2)],
                why=f"The entry matches {_ip(net)} to {_ip(net + size - 1)}: the address plus anything up to the wildcard {_wild(p)}.")


def _bits(value: int) -> str:
    return format(value, "08b")


def _hex(value: int) -> str:
    return format(value, "02X")


def _sum(value: int) -> str:
    return " + ".join(str(2 ** b) for b in range(7, -1, -1) if value // 2 ** b % 2)


def _bin_accept(value: int) -> list[str]:
    full = _bits(value)
    forms = [full, f"{full[:4]} {full[4:]}", format(value, "b"), f"0b{full}"]
    return list(dict.fromkeys(forms))


def _hex_accept(value: int) -> list[str]:
    return list(dict.fromkeys([_hex(value), format(value, "X"), f"0x{_hex(value)}", f"0x{format(value, 'X')}"]))


def _flips(value: int) -> list[int]:
    """Values one wrong bit away."""
    return [value ^ bit for bit in (1, 2, 4, 8, 16, 32, 64, 128)]


def _bin_dec(rng: Rng) -> Made:
    v = rng.int(3, 254)
    return dict(prompt=f"Convert binary {_bits(v)} to decimal.", right=str(v), wrong=[str(x) for x in _flips(v)],
                why=f"The bits are worth 128, 64, 32, 16, 8, 4, 2 and 1. Add the ones that are set: {_sum(v)} = {v}.")


def _dec_bin(rng: Rng) -> Made:
    v = rng.int(3, 254)
    return dict(prompt=f"Convert decimal {v} to binary (8 bits).", right=_bits(v), accept=_bin_accept(v),
                wrong=[_bits(x) for x in _flips(v)],
                why=f"Take away the largest powers of two that fit: {v} = {_sum(v)}. Set those bits: {_bits(v)}.")


def _digits(value: int) -> tuple[int, int]:
    return value // 16, value % 16


def _named(digit: int) -> str:
    return f"{digit} ({format(digit, 'X')})" if digit > 9 else str(digit)


def _hex_dec(rng: Rng) -> Made:
    v = rng.int(16, 254)
    a, b = _digits(v)
    return dict(prompt=f"Convert hexadecimal {_hex(v)} to decimal.", right=str(v),
                wrong=[str(v + 16), str(v - 16), str(v + 1), str(v - 1), str(a + b)], why=f"{_hex(v)} is {a} × 16 + {b} = {v}.")


def _dec_hex(rng: Rng) -> Made:
    v = rng.int(16, 254)
    a, b = _digits(v)
    return dict(prompt=f"Convert decimal {v} to hexadecimal.", right=_hex(v), accept=_hex_accept(v),
                wrong=[_hex(x) for x in _flips(v)], why=f"{v} ÷ 16 = {_named(a)}, remainder {_named(b)}. Write the digits in that order: {_hex(v)}.")


def _hex_bin(rng: Rng) -> Made:
    v = rng.int(16, 254)
    a, b = _hex(v)
    bits = _bits(v)
    return dict(prompt=f"Convert hexadecimal {_hex(v)} to binary (8 bits).", right=bits, accept=_bin_accept(v),
                wrong=[_bits(x) for x in _flips(v)], why=f"Each hex digit is four bits: {a} is {bits[:4]} and {b} is {bits[4:]}.")


def _bin_hex(rng: Rng) -> Made:
    v = rng.int(16, 254)
    a, b = _hex(v)
    bits = _bits(v)
    return dict(prompt=f"Convert binary {bits} to hexadecimal.", right=_hex(v), accept=_hex_accept(v),
                wrong=[_hex(x) for x in _flips(v)], why=f"Split it into groups of four bits: {bits[:4]} is {a} and {bits[4:]} is {b}.")


def _hex3_dec(rng: Rng) -> Made:
    v = rng.int(256, 4095)
    a, (b, c) = v // 256, _digits(v % 256)
    return dict(prompt=f"Convert hexadecimal {_hex(v)} to decimal.", right=str(v), accept=_count(v),
                wrong=[str(v + 256), str(v + 16), str(v - 16), str(a * 100 + b * 10 + c)],
                more=[str(v + 1), str(v - 1)],
                why=f"{_hex(v)} is {a} × 256 + {b} × 16 + {c} = {a * 256} + {b * 16} + {c} = {v}.")


def _power(rng: Rng) -> Made:
    n = rng.int(3, 16)
    v = 2 ** n
    return dict(prompt=f"What is 2 to the power of {n}?", right=str(v), accept=_count(v),
                wrong=[str(v * 2), str(v // 2), str(v * 4), str(v - 2)],
                why=f"Start from one you know and double: 2^{n - 1} = {v // 2}, so 2^{n} = {v}.")


#: Default administrative distances on Cisco IOS.
DISTANCES = (("a connected interface", 0), ("a static route", 1), ("external BGP (eBGP)", 20), ("internal EIGRP", 90),
             ("OSPF", 110), ("IS-IS", 115), ("RIP", 120), ("external EIGRP", 170), ("internal BGP (iBGP)", 200))
ROUTE_CODES = (("a connected network", "C"), ("the router's own interface address (local)", "L"), ("a static route", "S"),
               ("RIP", "R"), ("EIGRP", "D"), ("OSPF", "O"), ("BGP", "B"), ("IS-IS", "i"))


def _upper(text: str) -> str:
    return text[0].upper() + text[1:]


def _distance(rng: Rng) -> Made:
    name, ad = rng.pick(DISTANCES)
    return dict(prompt=f"What is the default administrative distance of {name} on Cisco IOS?", right=str(ad),
                wrong=[str(x) for _, x in DISTANCES], why=f"{_upper(name)} has {ad}. Lower is trusted more.")


def _distance_source(rng: Rng) -> Made:
    name, ad = rng.pick(DISTANCES)
    return dict(prompt=f"Which source of routes has a default administrative distance of {ad} on Cisco IOS?", right=_upper(name),
                wrong=[_upper(x) for x, _ in DISTANCES], why=f"{_upper(name)} has {ad}. Lower is trusted more.")


def _route_code(rng: Rng) -> Made:
    name, code = rng.pick(ROUTE_CODES)
    return dict(prompt=f"Which code marks {name} in the output of show ip route?", right=code, wrong=[x for _, x in ROUTE_CODES],
                why=f"{code} marks {name}. The legend at the top of show ip route lists every code.")


def _best_source(rng: Rng) -> Made:
    p = rng.int(16, 28)
    net = _network(rng, p)
    offers = rng.shuffled(DISTANCES[1:])[:4]
    best = min(offers, key=lambda o: o[1])
    lines = [f"{_upper(name)}, metric {0 if ad == 1 else rng.int(2, 120)}" for name, ad in offers]
    return dict(prompt=f"A router learns {_ip(net)}/{p} from all of these, with default settings. Which one goes in the routing table?",
                code="\n".join(lines), right=_upper(best[0]), wrong=[_upper(name) for name, _ in offers],
                why=f"For the same prefix, the lowest administrative distance wins: {_upper(best[0])} has {best[1]}. "
                    "Metrics are only compared between routes from the same source.")


def _longest_match(rng: Rng) -> Made:
    a, b = rng.int(1, 254), rng.int(1, 253)
    base = 10 * 2 ** 24 + a * 2 ** 16
    inside = rng.int(0, 1)
    host = base + b * 256 + rng.int(33, 254)
    small = 27
    block = host // 32 * 32 if inside else base + b * 256
    third = b if rng.int(0, 1) else b + 1
    routes = [(0, 0), (10 * 2 ** 24, 8), (base, 16), (base + third * 256, 24), (block, small)]
    hops = rng.shuffled([f"192.0.2.{n}" for n in (1, 5, 9, 13, 17)])
    lines = [f"S{'*' if p == 0 else ' '}    {_ip(net)}/{p} [1/0] via {hop}" for (net, p), hop in zip(routes, hops)]
    best = max(i for i, (net, p) in enumerate(routes) if net <= host < net + _size(p))
    net, p = routes[best]
    return dict(prompt=f"To which next hop does this router send a packet for {_ip(host)}?", code="\n".join(lines),
                right=hops[best], wrong=hops,
                why=f"The longest prefix that contains the address wins. {_ip(net)}/{p} runs from {_ip(net)} to {_ip(net + _size(p) - 1)}, "
                    f"and no longer prefix here contains {_ip(host)}.")


SPEEDS = (("10 Mbps", 10_000), ("100 Mbps", 100_000), ("1 Gbps", 1_000_000), ("10 Gbps", 10_000_000), ("T1 (1.544 Mbps)", 1_544))


def _ospf_cost(rng: Rng) -> Made:
    ref = rng.pick((100, 1_000, 10_000, 100_000))
    name, kbps = rng.pick(SPEEDS)
    cost = max(1, ref * 1000 // kbps)
    how = ("less than 1, and the lowest cost is 1" if ref * 1000 < kbps else
           f"{cost}" if ref * 1000 % kbps == 0 else f"{cost} and a bit, and the fraction is dropped")
    return dict(prompt=f"OSPF runs with a reference bandwidth of {ref} Mbps. What is the cost of a {name} interface?",
                right=str(cost), accept=_count(cost), wrong=[str(cost * 10), str(cost * 100), str(max(1, cost // 10)), str(cost + 1)],
                more=[str(cost * 1000)],
                why=f"Cost is the reference bandwidth divided by the interface bandwidth: {ref * 1000} ÷ {kbps} Kbps is {how}.")


def _ospf_path(rng: Rng) -> Made:
    links = [rng.pick(SPEEDS[1:4]) for _ in range(4)]
    costs = [10_000_000 // kbps for _, kbps in links]
    ends = ("R1 to R2", "R2 to R3", "R3 to R4", "R4 to its LAN")
    total = sum(costs)
    return dict(prompt="Every router uses a reference bandwidth of 10000 Mbps. What is R1's OSPF cost to the LAN behind R4?",
                code="\n".join(f"{end}: {name}" for end, (name, _) in zip(ends, links)), right=str(total),
                wrong=[str(total - costs[3]), str(total - costs[0]), str(total + costs[3]), str(max(costs))],
                more=[str(total + 1), str(total + 10), str(total + 100)],
                why=f"Add the cost of each outgoing interface on the way, the LAN's included: {' + '.join(map(str, costs))} = {total}.")


def _floating_static(rng: Rng) -> Made:
    name, ad = rng.pick(DISTANCES[2:])
    return dict(prompt=f"A static route must stay out of the routing table while {name} offers the same prefix. "
                       "What is the lowest administrative distance that makes it a backup?",
                right=str(ad + 1), wrong=[str(ad), str(ad - 1), "1", "255"],
                why=f"{_upper(name)} has {ad}. A floating static route needs a higher number, so {ad + 1} or more.")


LINKS = (("Serial", 1_544, 20_000), ("Ethernet", 10_000, 1_000), ("FastEthernet", 100_000, 100), ("GigabitEthernet", 1_000_000, 10))


def _eigrp_metric(rng: Rng) -> Made:
    path = [rng.pick(LINKS) for _ in range(3)]
    slow = min(kbps for _, kbps, _ in path)
    delay = sum(d for _, _, d in path)
    bandwidth = 10_000_000 // slow
    metric = 256 * (bandwidth + delay // 10)
    lines = [f"{name}: BW {kbps} Kbit/sec, DLY {d} usec" for name, kbps, d in path]
    return dict(prompt="These are the outgoing interfaces on an EIGRP path. What is its classic metric, with the default K values?",
                code="\n".join(lines), right=str(metric), accept=_count(metric),
                wrong=[str(bandwidth + delay // 10), str(256 * (bandwidth + delay)), str(256 * bandwidth), str(256 * (delay // 10))],
                why=f"256 × (10^7 ÷ the lowest bandwidth + the total delay in tens of microseconds). 10^7 ÷ {slow} is {bandwidth}, "
                    f"fraction dropped, and {delay} ÷ 10 is {delay // 10}. 256 × {bandwidth + delay // 10} = {metric}.")


@dataclass(frozen=True)
class Kind:
    topic: str
    category: str
    difficulty: str
    make: Callable[[Rng], Made]
    typed: bool = True  # False: only makes sense with choices


KINDS: dict[str, Kind] = {
    "mask": Kind("subnetting", "Masks and prefixes", "entry", _mask_of),
    "prefix": Kind("subnetting", "Masks and prefixes", "entry", _prefix_of),
    "hosts": Kind("subnetting", "Sizing subnets", "entry", _hosts),
    "network": Kind("subnetting", "Network and broadcast", "intermediate", _network_of(25, 30)),
    "broadcast": Kind("subnetting", "Network and broadcast", "intermediate", _broadcast_of(25, 30)),
    "first-host": Kind("subnetting", "Host ranges", "intermediate", _first_host),
    "last-host": Kind("subnetting", "Host ranges", "intermediate", _last_host),
    "network-wide": Kind("subnetting", "Network and broadcast", "advanced", _network_of(17, 23)),
    "broadcast-wide": Kind("subnetting", "Network and broadcast", "advanced", _broadcast_of(17, 23)),
    "same-subnet": Kind("subnetting", "Host ranges", "advanced", _same_subnet, typed=False),
    "next-subnet": Kind("subnetting", "Sizing subnets", "advanced", _next_subnet),
    "fit-hosts": Kind("subnetting", "Sizing subnets", "advanced", _fit_hosts),
    "subnets-in": Kind("subnetting", "Sizing subnets", "advanced", _subnets_in),
    "summary": Kind("subnetting", "Summary routes", "expert", _summary),
    "wildcard-prefix": Kind("wildcard", "Wildcard masks", "entry", _wildcard_prefix),
    "wildcard-mask": Kind("wildcard", "Wildcard masks", "entry", _wildcard_mask),
    "mask-wildcard": Kind("wildcard", "Wildcard masks", "entry", _mask_wildcard),
    "acl-entry": Kind("wildcard", "Access lists", "intermediate", _acl_entry),
    "acl-last": Kind("wildcard", "Access lists", "intermediate", _acl_last),
    "wildcard-match": Kind("wildcard", "Access lists", "advanced", _wildcard_match, typed=False),
    "ospf-network": Kind("wildcard", "OSPF network lines", "advanced", _ospf_network),
    "power": Kind("numbers", "Powers of two", "entry", _power),
    "bin-dec": Kind("numbers", "Binary and decimal", "entry", _bin_dec),
    "dec-bin": Kind("numbers", "Binary and decimal", "entry", _dec_bin),
    "hex-bin": Kind("numbers", "Hexadecimal", "entry", _hex_bin),
    "bin-hex": Kind("numbers", "Hexadecimal", "entry", _bin_hex),
    "hex-dec": Kind("numbers", "Hexadecimal", "intermediate", _hex_dec),
    "dec-hex": Kind("numbers", "Hexadecimal", "intermediate", _dec_hex),
    "hex3-dec": Kind("numbers", "Hexadecimal", "advanced", _hex3_dec),
    "distance": Kind("routing", "Administrative distance", "entry", _distance),
    "distance-source": Kind("routing", "Administrative distance", "entry", _distance_source, typed=False),
    "route-code": Kind("routing", "Reading the routing table", "entry", _route_code),
    "best-source": Kind("routing", "Administrative distance", "intermediate", _best_source, typed=False),
    "ospf-cost": Kind("routing", "OSPF cost", "intermediate", _ospf_cost),
    "floating-static": Kind("routing", "Administrative distance", "intermediate", _floating_static),
    "longest-match": Kind("routing", "Reading the routing table", "advanced", _longest_match),
    "ospf-path": Kind("routing", "OSPF cost", "advanced", _ospf_path),
    "eigrp-metric": Kind("routing", "EIGRP metric", "expert", _eigrp_metric),
}

_ID = re.compile(r"^([a-z0-9-]+)-([tc])-([0-9a-f]{8})$")


def _topic(topic: str) -> Topic:
    for t in TOPICS:
        if t.id == topic:
            return t
    raise InvalidArgumentError(f'There is no generated topic called "{topic}".',
                               hint=f"Use one of: {', '.join(t.id for t in TOPICS)}.")


def build_question(question_id: str) -> dict[str, Any]:
    """The question with this id, always the same one. Raises :class:`InvalidArgumentError` for an unknown id."""
    m = _ID.match(question_id) if isinstance(question_id, str) else None
    kind = KINDS.get(m.group(1)) if m else None
    if m is None or kind is None or (m.group(2) == "t" and not kind.typed):
        raise InvalidArgumentError(f'"{question_id}" is not the id of a generated question.')
    rng = Rng(int(m.group(3), 16))
    made = kind.make(rng)
    question: dict[str, Any] = {"id": question_id, "type": "multiple-choice", "prompt": made["prompt"]}
    if m.group(2) == "t":
        question.update(type="command", accept=made.get("accept", [made["right"]]), shell=made.get("shell", "answer>"))
        for key in ("match", "language"):
            if key in made:
                question[key] = made[key]
    else:
        wrong = [w for w in dict.fromkeys(rng.shuffled(made["wrong"]) + made.get("more", [])) if w != made["right"]][:3]
        texts = rng.shuffled([made["right"], *wrong])
        question["choices"] = [{"id": "ABCD"[i], "text": text} for i, text in enumerate(texts)]
        question["answer"] = "ABCD"[texts.index(made["right"])]
    if "code" in made:
        question["code"] = made["code"]
    question.update(category=kind.category, difficulty=kind.difficulty, explanation=made["why"])
    return validate_question(question)


def generate_questions(topic: str, count: int = 20, *, difficulty: str | None = None, category: str | None = None,
                       style: str = "mixed", seed: int | None = None) -> list[dict[str, Any]]:
    """``count`` new questions on a topic. The same arguments and seed give the same questions.

    Kinds take turns, and a question comes twice only when the settings leave too few different ones.
    """
    _topic(topic)
    if not isinstance(count, int) or isinstance(count, bool) or not 1 <= count <= LIMITS["maxQuestions"]:
        raise InvalidArgumentError(f"The number of questions must be a whole number from 1 to {LIMITS['maxQuestions']}.")
    if style not in STYLES:
        raise InvalidArgumentError(f'Unknown answer style "{style}".', hint=f"Use one of: {', '.join(STYLES)}.")
    if difficulty and difficulty not in DIFFICULTIES:
        raise InvalidArgumentError(f'Unknown difficulty "{difficulty}".')
    pool = [k for k, v in KINDS.items() if v.topic == topic and (not difficulty or v.difficulty == difficulty)
            and (not category or v.category == category) and (style != "typed" or v.typed)]
    if not pool:
        raise QuizStateError("No questions match those settings.", code=ErrorCode.QUIZ_EMPTY,
                             hint="Try a different difficulty or category.")
    rng = Rng(secrets.randbits(32) if seed is None else seed)
    out: list[dict[str, Any]] = []
    ids: set[str] = set()
    seen: set[tuple[str, str]] = set()
    turns: list[str] = []
    spare = count * 10  # repeats to skip before they are allowed
    while len(out) < count:
        turns = turns or rng.shuffled(pool)
        kind = turns.pop()
        typed = KINDS[kind].typed and (style == "typed" or (style == "mixed" and rng.int(0, 1) == 1))
        question_id = f"{kind}-{'t' if typed else 'c'}-{rng.int(0, 2 ** 32 - 1):08x}"
        question = build_question(question_id)
        what = (question["prompt"], question.get("code", ""))
        if question_id in ids or (what in seen and spare > 0):
            spare -= 1
            continue
        ids.add(question_id)
        seen.add(what)
        out.append(question)
    return out


def generate_deck(topic: str, count: int = 20, **options: Any) -> Deck:
    """A deck of new questions (the options of :func:`generate_questions`), ready to play or save."""
    about = _topic(topic)
    questions = tuple(Question._from_valid(q) for q in generate_questions(topic, count, **options))
    return Deck(id=f"generated-{about.id}", title=about.title, description=about.about, tags=("generated", "networking"),
                questions=questions)
