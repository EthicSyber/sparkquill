"""Questions made on the fly: subnetting, wildcard masks, number bases, routing and math.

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
from typing import Any, Callable, Iterable

from .errors import ErrorCode, InvalidArgumentError, QuizStateError
from .mathkit.networks import Net
from .mathkit.networks import bridges as net_bridges
from .mathkit.networks import colors as net_colors
from .mathkit.networks import components as net_components
from .mathkit.networks import hops as net_hops
from .mathkit.networks import matching as net_matching
from .mathkit.networks import maxflow as net_flow
from .mathkit.networks import route as net_route
from .mathkit.networks import spantree as net_spantree
from .mathkit.networks import walks as net_walks
from .models import Deck, Question
from .schema import DIFFICULTIES, LIMITS, validate_question

#: How answers are given: a mix, all typed, or all multiple choice.
STYLES = ("mixed", "typed", "choice")


@dataclass(frozen=True)
class Topic:
    id: str
    title: str
    about: str
    tag: str = "networking"


TOPICS = (
    Topic("subnetting", "Endless subnetting", "Masks, network and broadcast addresses, host ranges, sizing and summary routes."),
    Topic("wildcard", "Endless wildcard masks", "Wildcard masks and the ACL and OSPF lines that use them."),
    Topic("numbers", "Endless binary and hex", "Binary, decimal and hexadecimal, both ways, and powers of two."),
    Topic("routing", "Endless route selection", "Administrative distance, longest match, OSPF cost and the EIGRP metric."),
    Topic("four-operations", "Endless four operations", "Whole numbers from the ground up: places, rounding, adding, subtracting, multiplying, dividing, what comes first, and questions from real life.", "math"),
    Topic("fractions", "Endless fractions", "Fractions from the ground up: what they are, shortening, comparing, adding, subtracting, multiplying, dividing, and questions from real life.", "math"),
    Topic("decimals", "Endless decimals", "Decimals from the ground up: places, comparing, rounding, fractions and decimals, all four operations, units, and questions about prices and speed.", "math"),
    Topic("negative-numbers", "Endless negative numbers", "Numbers below zero: comparing, distances, all four operations, powers, long calculations, and questions about cold nights and bank accounts.", "math"),
    Topic("ratios-and-percentages", "Endless ratios and percentages", "Ratios, sharing, prices for one, maps, percentages of all kinds, discounts, tips, interest, and what the news make of them.", "math"),
    Topic("arithmetic", "Endless arithmetic", "Order of operations, negative numbers, percentages, fractions and powers.", "math"),
    Topic("equations", "Endless equations", "Linear equations from one step to letters on both sides, inequalities and pairs of equations.", "math"),
    Topic("quadratics", "Endless factoring and quadratics", "Multiplying out, factoring, and solving quadratic equations.", "math"),
    Topic("angles", "Endless angles", "Pairs of angles, lines that cross, parallel lines, and the angles of a triangle.", "math"),
    Topic("right-triangles", "Endless right triangles", "Pythagoras, distances, the altitude, special triangles, and sine, cosine and tangent.", "math"),
    Topic("circles", "Endless circles", "Chords, tangents, arcs, inscribed angles, and lengths around a circle.", "math"),
    Topic("area", "Endless area and volume", "Triangles, trapezoids, circles, and the surface and volume of solids.", "math"),
    Topic("coordinates", "Endless coordinates", "Midpoints, slopes and circles on a grid, and points that slide, flip, turn and grow.", "math"),
    Topic("functions", "Endless functions", "Values, domain and range, graphs that move, one function after another, and the way back.", "math"),
    Topic("complex", "Endless complex numbers", "Add, multiply and divide with i, powers of i, equations, sizes and turns.", "math"),
    Topic("rational", "Endless zeros and fractions", "Zeros, inequalities, fractions with letters, asymptotes and equations with roots.", "math"),
    Topic("logarithms", "Endless logarithms", "Logarithms and their rules, growth, domains, and equations with x in the exponent.", "math"),
    Topic("sequences", "Endless sequences", "Rules for rows of numbers, sums with and without an end, and Pascal's triangle.", "math"),
    Topic("unit-circle", "Endless unit circle", "Turns, radians, arcs, and exact values in all four quadrants.", "math"),
    Topic("waves", "Endless waves", "Amplitude, midline, period, shift, and formulas from pictures.", "math"),
    Topic("identities", "Endless identities", "Short forms, sums of angles, double angles, squares, products and beats.", "math"),
    Topic("trig-equations", "Endless trigonometric equations", "Inverse functions, all solutions, one turn, identities, stretches and tides.", "math"),
    Topic("triangles", "Endless triangles", "Laws of sines and cosines, two triangles or none, areas, circles and courses.", "math"),
    Topic("vectors", "Endless vectors", "Arrows and their lengths, the dot product, polar coordinates, and powers and roots of complex numbers.", "math"),
    Topic("conics", "Endless conic sections", "Centers, foci and asymptotes, dishes and orbits, and which curve an equation draws.", "math"),
    Topic("space", "Endless curves and space", "Points with a clock, wheels and throws, spheres, cross products and planes.", "math"),
    Topic("matrices", "Endless matrices", "Systems with three letters, products, moves, determinants, inverses and partial fractions.", "math"),
    Topic("limits", "Endless limits", "Limits at a place, from one side and far out, gaps, slopes, tangents, derivatives and areas.", "math"),
    Topic("derivatives", "Endless derivatives", "Powers, products, quotients, chains, waves, circles, inverse functions and second derivatives.", "math"),
    Topic("extremes", "Endless hills and valleys", "Climbing and falling, bends, largest values, best shapes, related speeds, estimates and Newton's method.", "math"),
    Topic("integrals", "Endless integrals", "Antiderivatives, areas, limits, substitution, averages and rates that add up.", "math"),
    Topic("integration", "Endless integration", "By parts, waves, fractions, areas without end, volumes, lengths, work and balance.", "math"),
    Topic("series", "Endless series", "Endless sums, tests for convergence, power series, Taylor polynomials, errors, and e with an imaginary exponent.", "math"),
    Topic("differential-equations", "Endless differential equations", "Slope fields, growth, places of rest, separating letters, the helpful factor, springs and pushes from outside.", "math"),
    Topic("surfaces-and-slopes", "Endless surfaces and slopes", "Functions of two letters: cuts and level curves, partial derivatives, tangent planes, the gradient, slopes in every direction, and the chain rule.", "math"),
    Topic("peaks-and-valleys", "Endless peaks and valleys", "Level places and what they are, the best line, the closest point, the best value in a region and on a curve, Lagrange multipliers, and gradient descent.", "math"),
    Topic("double-and-triple-integrals", "Endless double and triple integrals", "Volumes from slices, regions with any border, both orders, averages and balance points, round coordinates, solids, and the Jacobian.", "math"),
    Topic("curves-and-vector-fields", "Endless curves and vector fields", "Velocity and speed in space, lengths and bends, integrals along a wire and through a field, potentials, energy, divergence and curl.", "math"),
    Topic("flux-and-the-big-theorems", "Endless flux and the big theorems", "Flux across curves and through surfaces, areas from an edge, normals, the size and weight of surfaces, and the theorems of Green, Stokes and Gauss.", "math"),
    Topic("rounding-and-errors", "Endless rounding and errors", "Absolute and relative errors, digits that count, base 2, the numbers in a computer, a machine with few digits, cancellation, condition and order.", "math"),
    Topic("solving-step-by-step", "Endless solving step by step", "Brackets and bisection, tangents and secants, the order of a method, fixed points, polynomials without a zero, pivots, and systems solved round by round.", "math"),
    Topic("curves-through-points", "Endless curves through points", "Lines between two points, polynomials through many and their errors, broken lines, splines, Bézier curves, and the right degree for noisy data.", "math"),
    Topic("data", "Endless data", "Shares, means, medians, quartiles, outliers, spread, samples and z-scores.", "math"),
    Topic("chance", "Endless chance", "Dice, bags, trees, what you already know, counting, expected values and spread.", "math"),
    Topic("distributions", "Endless distributions", "Hits and misses, waiting, rare events, chances as areas, bell curves and sums of them.", "math"),
    Topic("samples", "Endless samples", "Estimates from samples, standard errors, confidence intervals, two groups, small numbers and hidden sizes.", "math"),
    Topic("tests", "Endless tests", "Chances under pure luck, lines and errors, z-scores of tests, degrees of freedom, chi-squared and the size of an effect.", "math"),
    Topic("connections", "Endless connections", "Lines that predict, covariance, correlation, the best line, what it explains, and how sure it is.", "math"),
    Topic("vector-combinations", "Endless vector combinations", "Mixing vectors, finding the weights, spans, lengths and angles in many dimensions, and points in between.", "math"),
    Topic("matrix-machines", "Endless matrix machines", "What a matrix does with vectors: turns, shadows, chains, ways back, determinants, perspective, networks and factories.", "math"),
    Topic("spaces-and-bases", "Endless spaces and bases", "What a matrix loses and reaches, bases, dimensions, your own directions, polynomials as vectors, magic squares and codes.", "math"),
    Topic("lengths-and-right-angles", "Endless lengths and right angles", "Nearest points and shadows, straight bases, machines that keep lengths, least squares, projections, mirrors, waves and pictures.", "math"),
    Topic("eigenvalues", "Endless eigenvalues", "Directions that a matrix only stretches, powers and sequences, steady states, turns and springs, bowls and saddles, singular values and the widest direction.", "math"),
    Topic("logic", "Endless logic", "Truth tables, statements that mean the same, knights and knaves, valid arguments, for all and there is, proofs, induction, and things that never change.", "math"),
    Topic("sets", "Endless sets and relations", "Members and subsets, unions and Venn diagrams, counting without doubles, kinds of functions, equivalence, orders, shortcuts, and sets that never end.", "math"),
    Topic("counting", "Endless counting", "Codes and orders, teams and ways through a city, stars and bars, pigeonholes, wrong hats, groups, rules that go one step back, coins, and brackets that match.", "math"),
    Topic("networks", "Endless networks", "Dots and lines with a drawing: degrees, steps, bridges, drawing in one stroke, trees, cheapest nets, shortest ways, colors, pairs, flows, and faces without crossings.", "math"),
    Topic("whole-numbers", "Endless whole numbers", "Rests, bases, gcd and lcm, whole solutions, primes and divisors, check digits, inverses, two clocks at once, huge powers, Fermat and Euler.", "math"),
    Topic("encryption", "Endless encryption math", "Secret writing, XOR, prime tests, orders and logarithms, Diffie–Hellman, RSA, signatures, squares, splitting numbers, groups, curves and shared secrets.", "math"),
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


# --- math ---------------------------------------------------------------------
# Prompts and explanations hold formulas ($`...`$), typed answers are read as math.

DOT, PM, ROOT, OVER, PI, Y, FRAC = "\\cdot", "\\pm", "\\sqrt", "\\div", "\\pi", "y", "\\frac"


def _f(tex: str) -> str:
    """A formula in a sentence."""
    return f"$`{tex}`$"


def _poly(*coefs: int, letter: str = "x") -> str:
    """``3x^2 - x + 5`` from 3, -1, 5."""
    out = ""
    for i, c in enumerate(coefs):
        power = len(coefs) - 1 - i
        if c == 0:
            continue
        x = "" if power == 0 else letter if power == 1 else f"{letter}^{power}"
        size = "" if abs(c) == 1 and x else str(abs(c))
        sign = (" - " if c < 0 else " + ") if out else "-" if c < 0 else ""
        out += sign + size + x
    return out or "0"


def _nonzero(rng: Rng, low: int, high: int) -> int:
    """A whole number from ``low`` to ``high`` that isn't 0."""
    n = rng.int(low, high - 1)
    return n if n < 0 else n + 1


def _lowest(top: int, bottom: int) -> tuple[int, int]:
    d = math.gcd(top, bottom) * (-1 if bottom < 0 else 1)
    return top // d, bottom // d


def _frac(top: int, bottom: int) -> str:
    """A fraction in lowest terms, as TeX."""
    n, d = _lowest(top, bottom)
    if d == 1:
        return str(n)
    return f"{'-' if n < 0 else ''}\\frac{{{abs(n)}}}{{{d}}}"


def _slash(top: int, bottom: int) -> str:
    n, d = _lowest(top, bottom)
    return str(n) if d == 1 else f"{n}/{d}"


def _undo(b: int) -> str:
    """How to move ``b`` to the other side."""
    return f"Subtract {_f(str(b))} from" if b > 0 else f"Add {_f(str(-b))} to"


def _math(ask: str, tex: str, right: str, accept: str, wrong: list[str], why: str, form: str = "") -> Made:
    """A math question: an instruction, a formula in the middle, and formulas to choose from."""
    made = {"prompt": f"{ask}\n\n{_f(tex)}", "right": _f(right), "accept": [accept], "match": "math", "wrong": [_f(w) for w in wrong], "why": why}
    return {**made, "form": form} if form else made


def _whole(ask: str, tex: str, right: int, wrong: list[int], why: str) -> Made:
    """The same for an answer that is a whole number."""
    return _math(ask, tex, str(right), str(right), [str(w) for w in [*wrong, right + 1, right - 1, right + 10]], why)


def _x_is(ask: str, tex: str, n: int, d: int, wrong: list[tuple[int, int]], why: str) -> Made:
    """An equation with the solution n/d."""
    near = [*wrong, (n + d, d), (n - d, d), (n + 2 * d, d)]
    return _math(ask, tex, f"x = {_frac(n, d)}", f"x = {_slash(n, d)}", [f"x = {_frac(*w)}" for w in near], why)


def _order_ops(rng: Rng) -> Made:
    a, b, c, d = rng.int(2, 12), rng.int(2, 9), rng.int(2, 9), rng.int(1, 12)
    if rng.int(0, 1):
        return _whole("Work this out.", f"{a} + {b} {DOT} {c} - {d}", a + b * c - d, [(a + b) * c - d, a + b * (c - d)],
                      f"Multiplication comes before addition and subtraction: {_f(f'{b} {DOT} {c} = {b * c}')}. "
                      f"Then go from left to right: {_f(f'{a} + {b * c} - {d} = {a + b * c - d}')}.")
    return _whole("Work this out.", f"({a} + {b}) {DOT} {c} - {d}", (a + b) * c - d, [a + b * c - d, (a + b) * (c - d)],
                  f"Parentheses come first: {_f(f'{a} + {b} = {a + b}')}. Then multiply, {_f(f'{a + b} {DOT} {c} = {(a + b) * c}')}, "
                  f"and subtract last: {_f(f'{(a + b) * c} - {d} = {(a + b) * c - d}')}.")


def _negatives(rng: Rng) -> Made:
    a, b, c = _nonzero(rng, -12, 12), rng.int(2, 12), rng.int(2, 12)
    if rng.int(0, 1):
        return _whole("Work this out.", f"{a} - (-{b}) - {c}", a + b - c, [a - b - c, a + b + c, -a + b - c],
                      f"Subtracting a negative number is adding: {_f(f'{a} - (-{b}) = {a} + {b} = {a + b}')}. "
                      f"Then {_f(f'{a + b} - {c} = {a + b - c}')}.")
    return _whole("Work this out.", f"{a} + {b} {DOT} (-{c})", a - b * c, [a + b * c, (a + b) * -c, -a - b * c],
                  f"A positive times a negative number is negative: {_f(f'{b} {DOT} (-{c}) = -{b * c}')}. "
                  f"Then {_f(f'{a} - {b * c} = {a - b * c}')}.")


def _percent_of(rng: Rng) -> Made:
    p, n = rng.pick((5, 10, 15, 20, 25, 30, 40, 60, 75, 80)), 20 * rng.int(2, 30)
    right = p * n // 100
    return _whole(f"What is {p} percent of {n}?", f"{p}\\% {DOT} {n}", right, [n - right, right * 10, n + right],
                  f"Percent means out of a hundred: {_f(f'{_over(p, 100)} {DOT} {n} = {right}')}.")


def _percent_change(rng: Rng) -> Made:
    p, old = rng.pick((5, 10, 15, 20, 25, 30, 40, 50)), 20 * rng.int(2, 30)
    part = p * old // 100
    if rng.int(0, 1):
        return _whole(f"A price of {old} dollars goes up by {p} percent. What is the new price, in dollars?", f"{old} + {p}\\% {DOT} {old}",
                      old + part, [old + p, part, old - part],
                      f"{p} percent of {old} is {_f(str(part))}, and {_f(f'{old} + {part} = {old + part}')}. "
                      f"In one step: {_f(f'{old} {DOT} {_over(100 + p, 100)}')}.")
    return _whole(f"A price of {old} dollars goes down by {p} percent. What is the new price, in dollars?", f"{old} - {p}\\% {DOT} {old}",
                  old - part, [old - p, part, old + part],
                  f"{p} percent of {old} is {_f(str(part))}, and {_f(f'{old} - {part} = {old - part}')}. "
                  f"In one step: {_f(f'{old} {DOT} {_over(100 - p, 100)}')}.")


def _proper(rng: Rng) -> tuple[int, int]:
    """A fraction between 0 and 1 in lowest terms."""
    d = rng.int(2, 9)
    n = rng.int(1, d - 1)
    return _lowest(n, d)


def _fraction_answer(ask: str, tex: str, n: int, d: int, wrong: list[tuple[int, int]], why: str) -> Made:
    near = [*wrong, (n + 1, d), (n + 2, d), (n + 3, d), (n + 4, d)]
    return _math(ask, tex, _frac(n, d), _slash(n, d), [_frac(*w) for w in near if w[1]], why, "simplest")


def _fraction_add(rng: Rng) -> Made:
    (a, b), (c, d) = _proper(rng), _proper(rng)
    minus = rng.int(0, 1) == 1
    common = b * d // math.gcd(b, d)
    left, other = a * common // b, c * common // d
    top = left - other if minus else left + other
    sign = "-" if minus else "+"
    why = (f"Give both the same bottom, {_f(str(common))}: "
           f"{_f(f'{_over(left, common)} {sign} {_over(other, common)} = {_over(top, common)}')}.")
    if _lowest(top, common)[1] != common:
        why += f" In simplest form that is {_f(_frac(top, common))}."
    return _fraction_answer("Work this out. Give a fraction in simplest form.", f"{_frac(a, b)} {sign} {_frac(c, d)}", top, common,
                            [(a - c if minus else a + c, b + d), (a - c if minus else a + c, common), (a * c, b * d)], why)


def _over(top: int, bottom: int | str) -> str:
    """The fraction as it is, not in lowest terms."""
    return f"{'-' if top < 0 else ''}\\frac{{{abs(top)}}}{{{bottom}}}"


def _fraction_times(rng: Rng) -> Made:
    (a, b), (c, d) = _proper(rng), _proper(rng)
    ask = "Work this out. Give a fraction in simplest form."
    if rng.int(0, 1):
        why = f"Multiply the tops and the bottoms: {_f(_over(a * c, b * d))}."
        if _lowest(a * c, b * d)[1] != b * d:
            why += f" In simplest form that is {_f(_frac(a * c, b * d))}."
        return _fraction_answer(ask, f"{_frac(a, b)} {DOT} {_frac(c, d)}", a * c, b * d, [(a * d, b * c), (a + c, b + d), (a * c, b + d)], why)
    why = f"Dividing by a fraction is multiplying by it upside down: {_f(f'{_frac(a, b)} {DOT} {_over(d, c)} = {_over(a * d, b * c)}')}."
    if _lowest(a * d, b * c)[1] != b * c:
        why += f" In simplest form that is {_f(_frac(a * d, b * c))}."
    return _fraction_answer(ask, f"{_frac(a, b)} \\div {_frac(c, d)}", a * d, b * c, [(a * c, b * d), (b * c, a * d), (a + d, b + c)], why)


def _signed_power(rng: Rng) -> Made:
    base, power = rng.int(2, 5), rng.int(2, 4)
    value = base ** power
    if rng.int(0, 1):
        right = value if power % 2 == 0 else -value
        return _whole("Work this out.", f"(-{base})^{power}", right, [-right, -base * power, base * power],
                      f"The minus sign is inside the parentheses, so it is multiplied {power} times too. "
                      f"An {'even' if power % 2 == 0 else 'odd'} number of minus signs gives a {'positive' if power % 2 == 0 else 'negative'} number: "
                      f"{_f(str(right))}.")
    return _whole("Work this out.", f"-{base}^{power}", -value, [value, -base * power, base * power],
                  f"Without parentheses the power belongs to {_f(str(base))} alone: {_f(f'{base}^{power} = {value}')}. The minus sign comes after that: "
                  f"{_f(str(-value))}.")


def _power_rules(rng: Rng) -> Made:
    a, b = rng.int(2, 9), rng.int(2, 6)
    ask = "Write this as one power of x."
    if rng.int(0, 1):
        c = rng.int(2, a + b - 2)
        n = a + b - c
        return _math(ask, f"\\frac{{x^{a} {DOT} x^{b}}}{{x^{c}}}", f"x^{{{n}}}", f"x^{n}",
                     [f"x^{{{k}}}" for k in (a * b - c, a + b + c, a * b, n + 1, n + 2, n + 3) if k > 1],
                     f"Multiplying powers of the same number adds the exponents, and dividing subtracts them: {_f(f'{a} + {b} - {c} = {n}')}.", "simplest")
    return _math(ask, f"(x^{a})^{b}", f"x^{{{a * b}}}", f"x^{a * b}", [f"x^{{{k}}}" for k in (a + b, a ** b if a ** b < 100 else a * b + a, a * b + b, a * b + 1, a * b + 3)],
                 f"A power of a power multiplies the exponents: {_f(f'{a} {DOT} {b} = {a * b}')}.", "simplest")


SOLVE = "Solve for x."


def _eq_one(rng: Rng) -> Made:
    if rng.int(0, 1):
        x, b = _nonzero(rng, -15, 15), _nonzero(rng, -15, 15)
        return _x_is(SOLVE, f"{_poly(1, b)} = {x + b}", x, 1, [(x + 2 * b, 1), (-x, 1)],
                     f"{_undo(b)} both sides: {_f(f'x = {x}')}.")
    x, a = _nonzero(rng, -12, 12), rng.int(2, 9)
    return _x_is(SOLVE, f"{_poly(a, 0)} = {a * x}", x, 1, [(a * x - a, 1), (-x, 1), (a * x + a, 1)],
                 f"Divide both sides by {_f(str(a))}: {_f(f'x = {x}')}.")


def _eq_two(rng: Rng) -> Made:
    a, b, x = _nonzero(rng, -9, 9), _nonzero(rng, -15, 15), _nonzero(rng, -12, 12)
    a = 2 if a in (1, -1) else a
    c = a * x + b
    return _x_is(SOLVE, f"{_poly(a, b)} = {c}", x, 1, [(c + b, a), (-x, 1), (c - b - a, 1)],
                 f"{_undo(b)} both sides: {_f(f'{_poly(a, 0)} = {c - b}')}. Then divide both sides by {_f(str(a))}: {_f(f'x = {x}')}.")


def _eq_paren(rng: Rng) -> Made:
    a, b, x = rng.int(2, 9), _nonzero(rng, -9, 9), _nonzero(rng, -12, 12)
    c = a * (x + b)
    return _x_is(SOLVE, f"{a}({_poly(1, b)}) = {c}", x, 1, [(c - b, a), (x + 2 * b, 1), (-x, 1)],
                 f"Divide both sides by {_f(str(a))}: {_f(f'{_poly(1, b)} = {x + b}')}. {_undo(b)} both sides: {_f(f'x = {x}')}. "
                 f"Multiplying out first, {_f(f'{_poly(a, a * b)} = {c}')}, works too.")


def _two_sides(a: int, b: int, c: int, d: int) -> str:
    """The steps for ax + b = cx + d."""
    move = f"Subtract {_f(_poly(c, 0))} from" if c > 0 else f"Add {_f(_poly(-c, 0))} to"
    divide = f" Divide both sides by {_f(str(a - c))}: {_f(f'x = {_frac(d - b, a - c)}')}." if a - c != 1 else ""
    return (f"{move} both sides: {_f(f'{_poly(a - c, b)} = {d}')}. "
            f"{_undo(b)} both sides: {_f(f'{_poly(a - c, 0)} = {d - b}')}.{divide}")


def _eq_both(rng: Rng) -> Made:
    c, more, b, x = _nonzero(rng, -6, 6), rng.int(1, 7), _nonzero(rng, -12, 12), _nonzero(rng, -9, 9)
    a = c + more if c + more else c + more + 1
    d = (a - c) * x + b
    return _x_is(SOLVE, f"{_poly(a, b)} = {_poly(c, d)}", x, 1, [(d + b, a - c), (-x, 1), (d - b, a + c or 1)], _two_sides(a, b, c, d))


def _eq_ratio(rng: Rng) -> Made:
    c, b, d = _nonzero(rng, -5, 5), _nonzero(rng, -12, 12), _nonzero(rng, -12, 12)
    a = c + rng.int(2, 9) or 7
    if (d - b) % (a - c) == 0:
        d += 1
    d = d or a - c + 1
    ask = "Solve for x. Give a fraction or an exact decimal."
    return _x_is(ask, f"{_poly(a, b)} = {_poly(c, d)}", d - b, a - c, [(a - c, d - b or 1), (b - d, a - c), (d + b, a - c)], _two_sides(a, b, c, d))


def _eq_fraction(rng: Rng) -> Made:
    a, b, q = rng.int(2, 9), _nonzero(rng, -9, 9), _nonzero(rng, -9, 9)
    c = q + b
    over = f"\\frac{{x}}{{{a}}}"
    return _x_is(SOLVE, f"{over} {_poly_next_number(b)} = {c}", a * q, 1, [(a * c - b, 1), (q, a), (a * (c + b), 1), (q, 1)],
                 f"{_undo(b)} both sides: {_f(f'{over} = {q}')}. Multiply both sides by {_f(str(a))}: {_f(f'x = {a * q}')}.")


SIGNS = ("<", ">", "<=", ">=")
SIGN_TEX = {"<": "<", ">": ">", "<=": "\\le", ">=": "\\ge"}
TURNED = {"<": ">", ">": "<", "<=": ">=", ">=": "<="}


def _inequality(rng: Rng) -> Made:
    a, b, x, sign = _nonzero(rng, -9, 9), _nonzero(rng, -12, 12), _nonzero(rng, -9, 9), rng.pick(SIGNS)
    a = -2 if a in (1, -1) else a
    c = a * x + b
    way = sign if a > 0 else TURNED[sign]
    strict = {"<": "<=", ">": ">=", "<=": "<", ">=": ">"}[way]
    turn = f"divide both sides by {_f(str(a))}, a negative number, so the sign turns around" if a < 0 else f"divide both sides by {_f(str(a))}"
    return _math("Solve the inequality.", f"{_poly(a, b)} {SIGN_TEX[sign]} {c}", f"x {SIGN_TEX[way]} {x}", f"x {way} {x}",
                 [f"x {SIGN_TEX[TURNED[way]]} {x}", f"x {SIGN_TEX[way]} {-x}", f"x {SIGN_TEX[strict]} {x}"],
                 f"{_undo(b)} both sides: {_f(f'{_poly(a, 0)} {SIGN_TEX[sign]} {c - b}')}. Then {turn}: {_f(f'x {SIGN_TEX[way]} {x}')}.")


def _two_letters(a: int, b: int) -> str:
    """``3x - y`` from 3, -1."""
    size = "" if abs(b) == 1 else str(abs(b))
    return f"{_poly(a, 0)} {'-' if b < 0 else '+'} {size}y"


def _system(rng: Rng) -> Made:
    x, y = _nonzero(rng, -9, 9), _nonzero(rng, -9, 9)
    a, c, b = rng.int(1, 5), rng.int(1, 5), rng.int(1, 5)
    e, f = a * x + b * y, c * x - b * y
    tex = f"\\begin{{cases}} {_two_letters(a, b)} = {e} \\\\ {_two_letters(c, -b)} = {f} \\end{{cases}}"
    share = f" Divide by {_f(str(a + c))}: {_f(f'x = {x}')}."
    near = [(y, x), (-x, y), (x, -y), (-x, -y), (x + 1, y), (x, y + 1), (x + 1, y + 1)]
    right = f"x = {x},\\ y = {y}"
    return _math("Solve for x and y. Type the answer like x = 1, y = 2.", tex, right, f"x = {x}, y = {y}", [f"x = {p},\\ y = {q}" for p, q in near],
                 f"Add the two equations, and y falls out: {_f(f'{_poly(a + c, 0)} = {e + f}')}.{share} "
                 f"Put it into the first equation: {_f(f'{a * x} + {_poly(b, 0, letter=Y)} = {e}')}, so {_f(f'y = {y}')}.")


def _pair_of(rng: Rng, low: int, high: int) -> tuple[int, int]:
    """Two different numbers, neither 0, that don't add up to 0."""
    a, b = _nonzero(rng, low, high), _nonzero(rng, low, high)
    while a == b or a == -b:
        b = b + 1 if b + 1 else 1
    return a, b


def _bracket(*coefs: int) -> str:
    return f"({_poly(*coefs)})"


def _expand_two(rng: Rng) -> Made:
    a, b = _pair_of(rng, -9, 9)
    right = _poly(1, a + b, a * b)
    return _math("Multiply out.", f"{_bracket(1, a)}{_bracket(1, b)}", right, right,
                 [_poly(1, 0, a * b), _poly(1, a * b, a + b), _poly(1, -a - b, a * b), _poly(1, a + b, -a * b)],
                 f"Multiply each part of one by each part of the other: {_f(f'{_poly(1, b, 0)} {_poly_next(a)} {_poly_next_number(a * b)}')}. "
                 f"The two middle parts add up to {_f(_poly(a + b, 0))}.", "expanded")


def _poly_next(a: int) -> str:
    """The x term that follows another term: ``+ 3x``."""
    return f"{'-' if a < 0 else '+'} {_poly(abs(a), 0)}"


def _poly_next_number(n: int) -> str:
    return f"{'-' if n < 0 else '+'} {abs(n)}"


def _factor_common(rng: Rng) -> Made:
    k, a, b = rng.int(2, 9), rng.int(1, 7), _nonzero(rng, -9, 9)
    d = math.gcd(a, b)
    a, b = a // d, b // d
    right = f"{k}{_bracket(a, b)}"
    return _math("Factor out the greatest common factor.", _poly(k * a, k * b), right, right,
                 [f"{k}{_bracket(a, k * b)}", f"{k}{_bracket(a, -b)}", f"{k}{_bracket(k * a, b)}", f"{k}{_bracket(a + 1, b)}", f"{k + 1}{_bracket(a, b)}"],
                 f"{_f(str(k))} is the largest number that goes into both {_f(str(k * a))} and {_f(str(abs(k * b)))}. "
                 f"Divide each part by it and write the rest in parentheses.", "factored")


def _find_pair(a: int, b: int) -> str:
    return (f"Look for two numbers with the product {_f(str(a * b))} and the sum {_f(str(a + b))}: "
            f"{_f(str(a))} and {_f(str(b))}.")


def _factor_quad(rng: Rng) -> Made:
    a, b = _pair_of(rng, -9, 9)
    right = _bracket(1, a) + _bracket(1, b)
    return _math("Factor.", _poly(1, a + b, a * b), right, right,
                 [_bracket(1, -a) + _bracket(1, -b), _bracket(1, a) + _bracket(1, -b), _bracket(1, -a) + _bracket(1, b)],
                 f"{_find_pair(a, b)} So it is {_f(right)}. Multiply it out to check.", "factored")


def _factor_squares(rng: Rng) -> Made:
    a, b = rng.pick((1, 1, 2, 2, 3, 5)), rng.int(1, 11)
    d = math.gcd(a, b)
    a, b = a // d, b // d
    right = _bracket(a, b) + _bracket(a, -b)
    return _math("Factor.", _poly(a * a, 0, -b * b), right, right,
                 [_bracket(a, -b) + "^2", _bracket(a, b) + "^2", _bracket(a * a, b) + _bracket(1, -b) if a > 1 else _bracket(1, b * b) + _bracket(1, -1),
                  _bracket(a, b + 1) + _bracket(a, -b - 1)],
                 f"A difference of two squares: {_f('A^2 - B^2 = (A + B)(A - B)')}. Here {_f(f'A = {_poly(a, 0)}')} and {_f(f'B = {b}')}.", "factored")


def _roots(ask: str, tex: str, first: tuple[int, int], second: tuple[int, int], wrong: list, why: str) -> Made:
    """An equation with two solutions, the smaller one first."""
    def show(pair, make, word) -> str:
        low, high = sorted(pair, key=lambda r: r[0] / r[1])
        return f"x = {make(*low)}{word}x = {make(*high)}"
    word = "\\text{ or }"
    return _math(ask, tex, show((first, second), _frac, word), show((first, second), _slash, " or "), [show(w, _frac, word) for w in wrong], why)


FIND_ALL = "Solve for x. Give every solution, like x = 1 or x = 2."


def _quad_factor(rng: Rng) -> Made:
    r, s = _pair_of(rng, -9, 9)
    return _roots(FIND_ALL, f"{_poly(1, -r - s, r * s)} = 0", (r, 1), (s, 1),
                  [((-r, 1), (-s, 1)), ((r, 1), (-s, 1)), ((-r, 1), (s, 1))],
                  f"{_find_pair(-r, -s)} So {_f(f'{_bracket(1, -r)}{_bracket(1, -s)} = 0')}, "
                  f"and a product is 0 when one of its parts is: {_f(f'x = {r}')} or {_f(f'x = {s}')}.")


def _quad_square(rng: Rng) -> Made:
    h, k = _nonzero(rng, -9, 9), rng.int(1, 9)
    return _roots(FIND_ALL, f"{_bracket(1, -h)}^2 = {k * k}", (h + k, 1), (h - k, 1),
                  [((-h + k, 1), (-h - k, 1)), ((h + k * k, 1), (h - k * k, 1)), ((k, 1), (-k, 1)), ((h + k + 1, 1), (h - k - 1, 1)),
                   ((h + k + 2, 1), (h - k - 2, 1))],
                  f"Take the root of both sides, with both signs: {_f(f'{_poly(1, -h)} = {PM} {k}')}. "
                  f"That gives {_f(f'x = {h + k}')} and {_f(f'x = {h - k}')}.")


def _quad_lead(rng: Rng) -> Made:
    a, r, b = rng.pick((2, 3, 5)), _nonzero(rng, -6, 6), _nonzero(rng, -9, 9)
    b = b + 1 if b % a == 0 else b
    b = b or 1
    # (ax - b)(x - r) = 0
    left, right = _bracket(a, -b), _bracket(1, -r)
    return _roots(FIND_ALL, f"{_poly(a, -a * r - b, b * r)} = 0", (b, a), (r, 1),
                  [((-b, a), (-r, 1)), ((b, 1), (r, 1)), ((-b, a), (r, 1)), ((b, a), (-r, 1))],
                  f"It factors into {_f(f'{left}{right} = 0')}. "
                  f"The first part is 0 at {_f(f'x = {_frac(b, a)}')}, the second at {_f(f'x = {r}')}. The quadratic formula gives the same.")


def _quad_formula(rng: Rng) -> Made:
    p, d = _nonzero(rng, -6, 6), rng.pick((2, 3, 5, 6, 7, 10, 11, 13))
    q = p * p - d

    def pair(m: int, n: int) -> str:
        return f"x = {m} - \\sqrt{{{n}}}\\text{{ or }}x = {m} + \\sqrt{{{n}}}"

    return _math("Solve for x. Give every solution, with exact roots such as sqrt(2).", f"{_poly(1, 2 * p, q)} = 0", pair(-p, d),
                 f"x = {-p} - sqrt({d}) or x = {-p} + sqrt({d})", [pair(p, d), pair(-2 * p, 4 * d), pair(-p, p * p + d), pair(-p, d + 1)],
                 f"Two whole numbers don't work here, so complete the square: {_f(f'{_bracket(1, p)}^2 = {d}')}. "
                 f"Then {_f(f'{_poly(1, p)} = {PM} {ROOT}{{{d}}}')}. The quadratic formula gives the same.")


def _degrees(ask: str, right: int, wrong: list[int], why: str) -> Made:
    """A question about the size of an angle. Typed with or without the degree sign."""
    return {"prompt": f"{ask} Answer in degrees.", "right": f"{right}°", "accept": [str(right), f"{right}°"], "match": "math",
            "wrong": [f"{w}°" for w in wrong], "more": [f"{w}°" for w in (right + 10, right + 5, right + 1)], "why": why}


def _angle_pair(rng: Rng) -> Made:
    if rng.int(0, 1):
        a = rng.int(11, 79)
        return _degrees(f"Two angles are complementary. One of them is {a}°. How large is the other one?", 90 - a, [180 - a, a, 100 - a],
                     f"Complementary angles make 90° together: {_f(f'90 - {a} = {90 - a}')}.")
    a = rng.int(21, 159)
    return _degrees(f"Two angles make a straight line. One of them is {a}°. How large is the other one?", 180 - a, [a, abs(90 - a) or 80, 190 - a],
                 f"On a straight line, two angles make 180° together: {_f(f'180 - {a} = {180 - a}')}.")


def _angle_around(rng: Rng) -> Made:
    a, b = rng.int(60, 150), rng.int(60, 150)
    c = 360 - a - b
    return _degrees(f"Three angles meet at a point and fill a full turn. Two of them are {a}° and {b}°. How large is the third?", c,
                 [abs(180 - a - b) or 20, a + b - 90, c + 20], f"A full turn is 360°: {_f(f'360 - {a} - {b} = {c}')}.")


def _angle_crossing(rng: Rng) -> Made:
    a, opposite = rng.int(21, 79) + 80 * rng.int(0, 1), rng.int(0, 1)
    ask = f"Two lines cross, and one of the four angles is {a}°. How large is an angle"
    if opposite:
        return _degrees(f"{ask.replace('an angle', 'the angle')} opposite it?", a, [180 - a, abs(90 - a) or 50, 2 * a],
                     "Opposite angles at a crossing are vertical angles, and those are always equal.")
    return _degrees(f"{ask} next to it?", 180 - a, [a, abs(90 - a) or 50, 360 - a],
                 f"Two angles next to each other make a straight line: {_f(f'180 - {a} = {180 - a}')}.")


def _angle_parallel(rng: Rng) -> Made:
    a, name = rng.int(31, 79) + 70 * rng.int(0, 1), rng.pick(("corresponding", "alternate interior", "same-side interior"))
    ask = f"A line crosses two parallel lines. Two {name} angles are marked, and one of them is {a}°. How large is the other one?"
    if name == "same-side interior":
        return _degrees(ask, 180 - a, [a, abs(90 - a) or 50, 360 - a],
                     f"Between parallel lines, same-side interior angles make 180° together: {_f(f'180 - {a} = {180 - a}')}.")
    return _degrees(ask, a, [180 - a, abs(90 - a) or 50, 2 * a], f"With parallel lines, {name} angles are equal.")


def _angle_triangle(rng: Rng) -> Made:
    a, b = rng.int(25, 85), rng.int(25, 85)
    c = 180 - a - b
    return _degrees(f"Two angles of a triangle are {a}° and {b}°. How large is the third?", c, [a + b, abs(90 - a) or 40, c + 10],
                 f"The angles of a triangle make 180° together: {_f(f'180 - {a} - {b} = {c}')}.")


def _angle_isosceles(rng: Rng) -> Made:
    base = rng.int(25, 80)
    top = 180 - 2 * base
    if rng.int(0, 1):
        return _degrees(f"A base angle of an isosceles triangle is {base}°. How large is the angle at the top?", top, [base, 180 - base, 90 - base // 2],
                        f"Both base angles are equal: {_f(f'180 - {base} - {base} = {top}')}.")
    return _degrees(f"The angle at the top of an isosceles triangle is {top}°. How large is a base angle?", base, [top, 180 - top, base + 15],
                    f"The base angles share the rest equally: {_f(f'180 - {top} = {2 * base}')}, and half of that is {base}°.")


def _angle_outside(rng: Rng) -> Made:
    a, b = rng.int(25, 85), rng.int(25, 85)
    if rng.int(0, 1):
        return _degrees(f"Two angles of a triangle are {a}° and {b}°. How large is the exterior angle at the third corner?", a + b,
                     [180 - a - b, 180 - a, 180 - b], f"An exterior angle is as large as the two far angles together: {_f(f'{a} + {b} = {a + b}')}.")
    return _degrees(f"An exterior angle of a triangle is {a + b}°. One of the two far angles is {a}°. How large is the other far angle?", b,
                 [180 - a - b, 180 - a, a], f"The two far angles make the exterior angle together: {_f(f'{a + b} - {a} = {b}')}.")


def _angle_polygon(rng: Rng) -> Made:
    sides = rng.pick((5, 6, 8, 9, 10, 12, 15, 18, 20))
    turn = 360 // sides
    if rng.int(0, 1):
        return _degrees(f"How large is each angle of a regular polygon with {sides} sides?", 180 - turn, [turn, 180 - turn // 2, 360 - 2 * turn],
                        f"Each exterior angle is {_f(f'360 {OVER} {sides} = {turn}')} degrees, and {_f(f'180 - {turn} = {180 - turn}')}.")
    return _degrees(f"How large is each exterior angle of a regular polygon with {sides} sides?", turn, [180 - turn, 2 * turn, turn + 6],
                    f"The exterior angles add up to 360°: {_f(f'360 {OVER} {sides} = {turn}')}.")


TRIPLES = ((3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29), (9, 40, 41))


def _length(ask: str, right: int, wrong: list[int], why: str) -> Made:
    """A question about a length that comes out even."""
    return {"prompt": ask, "right": _f(str(right)), "accept": [str(right)], "match": "math",
            "wrong": [_f(str(w)) for w in wrong], "more": [_f(str(w)) for w in (right + 1, right + 2, right + 3, right + 4)], "why": why}


def _triple(rng: Rng, largest: int) -> tuple[int, int, int]:
    """The legs in any order, and the hypotenuse."""
    a, b, c = rng.pick(TRIPLES)
    k = rng.int(1, max(1, largest // c))
    return (b * k, a * k, c * k) if rng.int(0, 1) else (a * k, b * k, c * k)


def _right_hypotenuse(rng: Rng) -> Made:
    a, b, c = _triple(rng, 60)
    return _length(f"The legs of a right triangle are {a} and {b} long. How long is the hypotenuse?", c, [a + b, max(a, b), c + 1],
                   f"Add the squares: {_f(f'{a}^2 + {b}^2 = {c * c}')}, and {_f(f'{ROOT}{{{c * c}}} = {c}')}.")


def _right_leg(rng: Rng) -> Made:
    a, b, c = _triple(rng, 60)
    return _length(f"The hypotenuse of a right triangle is {c} long, and one leg is {a} long. How long is the other leg?", b, [c - a, c + a, b + 1],
                   f"Subtract the squares: {_f(f'{c}^2 - {a}^2 = {b * b}')}, and {_f(f'{ROOT}{{{b * b}}} = {b}')}.")


def _right_distance(rng: Rng) -> Made:
    a, b, c = _triple(rng, 17)
    x, y = rng.int(-9, 9), rng.int(-9, 9)
    u, v = x + a * rng.pick((1, -1)), y + b * rng.pick((1, -1))
    return _length(f"How far is it from ({x}, {y}) to ({u}, {v})?", c, [a + b, abs(a - b), c + 1],
                   f"The points are {a} apart one way and {b} the other way. Those are the legs: {_f(f'{ROOT}{{{a}^2 + {b}^2}} = {c}')}.")


def _right_altitude(rng: Rng) -> Made:
    m, n = rng.pick(((1, 2), (1, 3), (2, 3), (1, 4), (3, 4), (2, 5)))
    k = rng.int(1, 4)
    p, q, h = m * m * k, n * n * k, m * n * k
    return _length(f"The altitude from the right angle cuts the hypotenuse of a right triangle into {p} and {q}. How long is the altitude?", h, [p + q, q - p, h + 1],
                   f"Its square is the product of the two pieces: {_f(f'{p} {DOT} {q} = {h * h}')}, and {_f(f'{ROOT}{{{h * h}}} = {h}')}.")


def _right_special(rng: Rng) -> Made:
    n = rng.int(3, 20)
    half = rng.int(0, 1)
    ask, root, other = (("A right triangle has two angles of 45°, and its legs are {n} long. How long is the hypotenuse?", 2, 3) if half else
                        ("A right triangle has the angles 30° and 60°, and its short leg is {n} long. How long is the other leg?", 3, 2))
    said = f"{'The hypotenuse' if half else 'The long leg'} is {_f(f'{ROOT}{{{root}}}')} times as long as {'a leg' if half else 'the short leg'}."
    return {"prompt": ask.format(n=n), "right": _f(f"{n}{ROOT}{{{root}}}"), "accept": [f"{n}sqrt({root})"], "match": "math", "why": said,
            "wrong": [_f(f"{n}{ROOT}{{{other}}}"), _f(str(2 * n)), _f(f"{2 * n}{ROOT}{{{root}}}")], "more": [_f(str(n)), _f(f"{n + 1}{ROOT}{{{root}}}")]}


def _right_ratio(rng: Rng) -> Made:
    a, b, c = _triple(rng, 1)
    name, over = rng.pick((("sine", (a, c)), ("cosine", (b, c)), ("tangent", (a, b))))
    rule = {"sine": "opposite over hypotenuse", "cosine": "adjacent over hypotenuse", "tangent": "opposite over adjacent"}[name]
    return {"prompt": f"A right triangle has the legs {a} and {b}, and the hypotenuse is {c} long. What is the {name} of the angle opposite the {a}?",
            "right": _f(_frac(*over)), "accept": [_slash(*over)], "match": "math",
            "wrong": [_f(_frac(*w)) for w in ((a, c), (b, c), (a, b), (b, a)) if w != over], "more": [_f(_frac(c, a))],
            "why": f"The {name} is {rule}."}


def _with_pi(ask: str, right: int, wrong: list[int], why: str) -> Made:
    """A question whose answer is a whole number times pi."""
    return {"prompt": f"{ask} Leave pi in your answer.", "right": _f(f"{right}{PI}"), "accept": [f"{right}pi"], "match": "math",
            "wrong": [_f(f"{w}{PI}") for w in wrong], "more": [_f(f"{right + w}{PI}") for w in (1, 3, 5, 7)], "why": why}


def _circle_chord(rng: Rng) -> Made:
    a, b, c = _triple(rng, 40)
    if rng.int(0, 1):
        return _length(f"A circle has a radius of {c}. A chord is {a} away from its center. How long is the chord?", 2 * b, [b, 2 * c, c - a],
                       f"Half the chord is {_f(f'{ROOT}{{{c}^2 - {a}^2}} = {b}')}, and the whole chord is twice as long.")
    return _length(f"A chord is {2 * b} long, and it is {a} away from the center of the circle. How long is the radius?", c, [2 * b + a, abs(2 * b - a), c + 1],
                   f"Half the chord is {b}, and {_f(f'{ROOT}{{{a}^2 + {b}^2}} = {c}')}.")


def _circle_tangent(rng: Rng) -> Made:
    a, b, c = _triple(rng, 40)
    return _length(f"A circle has a radius of {a}. A point is {c} away from its center. How long is a tangent from the point to the circle?", b, [c - a, c + a, b + 1],
                   f"The tangent and the radius make a right angle: {_f(f'{ROOT}{{{c}^2 - {a}^2}} = {b}')}.")


def _circle_inscribed(rng: Rng) -> Made:
    half = rng.int(15, 85)
    if rng.int(0, 1):
        return _degrees(f"An arc of a circle has {2 * half}°. How large is an inscribed angle that cuts it off?", half, [2 * half, 180 - half, 180 - 2 * half],
                        f"It's half as large as the arc: {_f(f'{2 * half} {OVER} 2 = {half}')}.")
    return _degrees(f"An inscribed angle is {half}°. How large is the central angle over the same arc?", 2 * half, [half, 180 - half, 180 - 2 * half],
                    f"It's twice as large: {_f(f'2 {DOT} {half} = {2 * half}')}.")


def _circle_four(rng: Rng) -> Made:
    a = rng.pick((rng.int(55, 85), rng.int(95, 125)))
    return _degrees(f"The corners of a quadrilateral lie on a circle. One of its angles is {a}°. How large is the angle opposite it?", 180 - a, [a, 360 - 2 * a, abs(90 - a)],
                    f"Opposite angles make 180° together: {_f(f'180 - {a} = {180 - a}')}.")


def _circle_cross(rng: Rng) -> Made:
    near = 2 * rng.int(10, 35)
    far = near + 2 * rng.int(15, 50)
    if rng.int(0, 1):
        return _degrees(f"Two chords cross inside a circle and cut off arcs of {far}° and {near}°. How large is the angle between them?", (far + near) // 2,
                        [(far - near) // 2, far + near, far // 2], f"It's half the sum: {_f(f'({far} + {near}) {OVER} 2 = {(far + near) // 2}')}.")
    return _degrees(f"Two secants from a point outside a circle cut off arcs of {far}° and {near}°. How large is the angle between them?", (far - near) // 2,
                    [(far + near) // 2, far - near, far // 2], f"It's half the difference: {_f(f'({far} - {near}) {OVER} 2 = {(far - near) // 2}')}.")


def _circle_products(rng: Rng) -> Made:
    a, b, k = rng.int(2, 9), rng.int(2, 9), rng.int(2, 4)
    c, d = a * k, b
    e = b * k
    return _length(f"Two chords of a circle cross. The pieces of the first are {c} and {d} long. One piece of the second is {a} long. How long is its other piece?",
                   e, [c + d - a, c * d, e + a], f"The products are equal: {_f(f'{c} {DOT} {d} = {c * d}')}, and {_f(f'{c * d} {OVER} {a} = {e}')}.")


def _circle_arc(rng: Rng) -> Made:
    part = rng.pick((2, 3, 4, 6, 8, 9))
    n = rng.int(1, 6)
    r, size = part * n, 360 // part  # the arc is 2n pi long
    said = "a half circle" if part == 2 else f"an arc of {size}°"
    return _with_pi(f"A circle has a radius of {r}. How long is {said}?", 2 * n, [2 * r, n, 4 * n],
                    f"The whole circle is {_f(f'2 {DOT} {r} {DOT} {PI} = {2 * r}{PI}')} long, and the arc is one part in {part} of it.")


def _area_triangle(rng: Rng) -> Made:
    b, h = 2 * rng.int(2, 15), rng.int(3, 20)
    if rng.int(0, 1):
        b, h = h, b
    return _length(f"A triangle has a base of {b} and a height of {h}. How large is its area?", b * h // 2, [b * h, b + h, 2 * (b + h)],
                   f"It's half of base times height: {_f(f'{b} {DOT} {h} {OVER} 2 = {b * h // 2}')}.")


def _area_trapezoid(rng: Rng) -> Made:
    a, h = rng.int(3, 15), rng.int(2, 12)
    b = a + 2 * rng.int(1, 6)
    return _length(f"A trapezoid has bases of {b} and {a} and a height of {h}. How large is its area?", (a + b) * h // 2, [(a + b) * h, a * h, b * h],
                   f"It's half the sum of the bases, times the height: {_f(f'({b} + {a}) {OVER} 2 {DOT} {h} = {(a + b) * h // 2}')}.")


def _area_diagonals(rng: Rng) -> Made:
    e, f = 2 * rng.int(2, 12), rng.int(3, 20)
    return _length(f"A {rng.pick(('kite', 'rhombus'))} has diagonals of {e} and {f}. How large is its area?", e * f // 2, [e * f, e + f, 2 * (e + f)],
                   f"It's half the product of the diagonals: {_f(f'{e} {DOT} {f} {OVER} 2 = {e * f // 2}')}.")


def _area_circle(rng: Rng) -> Made:
    r = rng.int(3, 15)
    given = f"diameter of {2 * r}" if rng.int(0, 1) else f"radius of {r}"
    return _with_pi(f"A circle has a {given}. How large is its area?", r * r, [2 * r, 4 * r * r, r], f"The radius is {r}, and {_f(f'{r}^2 = {r * r}')}.")


def _area_sector(rng: Rng) -> Made:
    part, n = rng.pick((2, 3, 4, 6, 8, 9)), rng.int(1, 3)
    r = part * n
    return _with_pi(f"A sector has an angle of {360 // part}° and a radius of {r}. How large is its area?", part * n * n, [r * r, 2 * n, 2 * part * n * n],
                    f"The whole circle has {_f(f'{r}^2 {PI} = {r * r}{PI}')}, and the sector is one part in {part} of it.")


def _solid_box(rng: Rng) -> Made:
    a, b, c = rng.int(2, 9), rng.int(2, 9), rng.int(2, 9)
    half, whole = a * b + a * c + b * c, a * b * c
    if rng.int(0, 1):
        return _length(f"A box is {a} by {b} by {c}. How large is its volume?", whole, [2 * half, a + b + c, 2 * whole], f"One layer, times the height: {_f(f'{a} {DOT} {b} {DOT} {c} = {whole}')}.")
    return _length(f"A box is {a} by {b} by {c}. How large is its surface?", 2 * half, [half, whole, 4 * (a + b + c)],
                   f"There are two of each face: {_f(f'2 {DOT} ({a * b} + {a * c} + {b * c}) = {2 * half}')}.")


def _solid_round(rng: Rng) -> Made:
    r, h = rng.int(2, 9), 3 * rng.int(1, 5)
    whole = r * r * h
    if rng.int(0, 1):
        return _with_pi(f"A cylinder has a radius of {r} and a height of {h}. How large is its volume?", whole, [2 * r * h, r * h, r * r + h],
                        f"Base times height: {_f(f'{r}^2 {PI} {DOT} {h} = {whole}{PI}')}.")
    return _with_pi(f"A cone has a radius of {r} and a height of {h}. How large is its volume?", whole // 3, [whole, r * h, 2 * r * h],
                    f"It's a third of base times height: {_f(f'{r}^2 {PI} {DOT} {h} {OVER} 3 = {whole // 3}{PI}')}.")


def _solid_sphere(rng: Rng) -> Made:
    r = 3 * rng.int(1, 5)
    surface = 4 * r * r
    if rng.int(0, 1):
        return _with_pi(f"A sphere has a radius of {r}. How large is its surface?", surface, [r * r, 2 * r * r, 4 * r], f"It's four of its largest circles: {_f(f'4 {DOT} {r}^2 {PI} = {surface}{PI}')}.")
    volume = surface * r // 3
    return _with_pi(f"A sphere has a radius of {r}. How large is its volume?", volume, [r ** 3, surface * r, r ** 3 // 3], f"It's {_f(f'{_frac(4, 3)} {PI} {DOT} {r}^3 = {volume}{PI}')}.")


def _point(ask: str, right: tuple[int, int], wrong: list[tuple[int, int]], why: str) -> Made:
    """A question whose answer is a point."""
    x, y = right
    tex = lambda p: _f(f"({p[0]}, {p[1]})")  # noqa: E731
    return {"prompt": f"{ask} Answer as (x, y).", "right": tex(right), "accept": [f"({x}, {y})"], "match": "math",
            "wrong": [tex(p) for p in wrong], "more": [tex(p) for p in ((x + 1, y), (x, y + 1), (x + 1, y + 1), (x + 2, y))], "why": why}


def _place(rng: Rng) -> tuple[int, int]:
    """A point with two different distances from the axes, and on neither of them."""
    a, b = rng.int(1, 5), rng.int(6, 9)
    if rng.int(0, 1):
        a, b = b, a
    return (a if rng.int(0, 1) else -a), (b if rng.int(0, 1) else -b)


def _grid_midpoint(rng: Rng) -> Made:
    (x, y), (p, q) = _place(rng), (rng.int(1, 6), rng.int(1, 6))
    return _point(f"What's the midpoint of {_f(f'({x - p}, {y - q})')} and {_f(f'({x + p}, {y + q})')}?", (x, y), [(2 * x, 2 * y), (p, q), (y, x)],
                  f"Add and halve: {_f(f'{2 * x} {OVER} 2 = {x}')} and {_f(f'{2 * y} {OVER} 2 = {y}')}.")


def _grid_slope(rng: Rng) -> Made:
    (x, y), right, m = _place(rng), rng.int(2, 5), rng.int(2, 6)
    if rng.int(0, 1):
        m = -m
    return _length(f"What's the slope of the line through {_f(f'({x}, {y})')} and {_f(f'({x + right}, {y + m * right})')}?", m, [-m, m * right, -m * right],
                   f"From the first point to the second, it's {right} to the right, and the height changes by {m * right}: {_f(f'{m * right} {OVER} {right} = {m}')}.")


def _grid_circle(rng: Rng) -> Made:
    (x, y), r = _place(rng), rng.int(2, 9)
    left, up = (f"({name} {'-' if v > 0 else '+'} {abs(v)})^2" for name, v in (("x", x), ("y", y)))
    return _point(f"Where is the center of the circle {_f(f'{left} + {up} = {r * r}')}?", (x, y), [(-x, -y), (x, -y), (-x, y)],
                  f"Each bracket has the coordinate with the other sign: {_f(f'({x}, {y})')}.")


def _move_slide(rng: Rng) -> Made:
    (x, y), a, b = _place(rng), rng.int(1, 8), rng.int(1, 8)
    side, way = rng.pick(("right", "left")), rng.pick(("up", "down"))
    p, q = (a if side == "right" else -a), (b if way == "up" else -b)
    return _point(f"The point {_f(f'({x}, {y})')} is moved {a} to the {side} and {b} {way}. Where does it land?", (x + p, y + q), [(x - p, y - q), (x + q, y + p), (x + p, y - q)],
                  f"The first number changes by {p}, and the second one by {q}.")


def _move_mirror(rng: Rng) -> Made:
    x, y = _place(rng)
    mirror, to, why = rng.pick((("the x-axis", (x, -y), "The height changes its sign."), ("the y-axis", (-x, y), "The first number changes its sign."),
                                (f"the line {_f('y = x')}", (y, x), "The two numbers change places.")))
    return _point(f"The point {_f(f'({x}, {y})')} is reflected over {mirror}. Where does it land?", to, [p for p in ((x, -y), (-x, y), (y, x), (-x, -y)) if p != to], why)


def _move_turn(rng: Rng) -> Made:
    x, y = _place(rng)
    turn, to, rule = rng.pick((("90° counterclockwise", (-y, x), "(-y, x)"), ("180°", (-x, -y), "(-x, -y)"), ("90° clockwise", (y, -x), "(y, -x)")))
    return _point(f"The point {_f(f'({x}, {y})')} is turned by {turn} around the origin. Where does it land?", to, [p for p in ((-y, x), (-x, -y), (y, -x), (y, x)) if p != to],
                  f"With this turn, {_f('(x, y)')} goes to {_f(rule)}.")


def _move_scale(rng: Rng) -> Made:
    (x, y), k = _place(rng), rng.int(2, 5)
    return _point(f"The point {_f(f'({x}, {y})')} is scaled from the origin with the factor {k}. Where does it land?", (k * x, k * y), [(x + k, y + k), (k * x, y), (x, k * y)],
                  f"Multiply both numbers by {k}.")


def _fn_value(rng: Rng) -> Made:
    a, b, c, x = _nonzero(rng, -3, 3), _nonzero(rng, -6, 6), _nonzero(rng, -9, 9), -rng.int(2, 5)
    right = a * x * x + b * x + c
    return _whole(f"What is {_f(f'f({x})')}?", f"f(x) = {_poly(a, b, c)}", right, [-a * x * x + b * x + c, a * x * x - b * x + c],
                  f"Put {x} in parentheses for every {_f('x')}: {_f(f'({x})^2 = {x * x}')}, so the terms are {a * x * x}, {b * x} and {c}. Together they make {_f(str(right))}.")


def _fn_solve(rng: Rng) -> Made:
    a, b, x = _nonzero(rng, -7, 7), _nonzero(rng, -12, 12), _nonzero(rng, -9, 9)
    a = 8 if abs(a) == 1 else a
    y = a * x + b
    return _x_is(f"For which {_f('x')} is {_f(f'f(x) = {y}')}?", f"f(x) = {_poly(a, b)}", x, 1, [(-x, 1), (a * y + b, 1)],
                 f"You know what comes out, so solve {_f(f'{_poly(a, b)} = {y}')}: {_f(f'{_poly(a, 0)} = {y - b}')}, and {_f(f'x = {x}')}.")


def _fn_domain(rng: Rng) -> Made:
    a, x = _nonzero(rng, -5, 5), _nonzero(rng, -9, 9)
    inside = _poly(a, -a * x)
    way, other = (">=", "<=") if a > 0 else ("<=", ">=")
    turn = " Dividing by a negative number turns the sign around." if a < 0 else ""
    bound = f"{inside} {SIGN_TEX['>=']} 0"
    tex = lambda sign, n: f"x {SIGN_TEX[sign]} {n}"  # noqa: E731
    return _math("What's the domain? Write it as an inequality.", f"f(x) = {ROOT}{{{inside}}}", tex(way, x), f"x {way} {x}", [tex(other, x), tex(way, -x), tex(other, -x)],
                 f"The part under the root has to be 0 or more: {_f(bound)}.{turn}")


def _fn_range(rng: Rng) -> Made:
    h, k, down = _nonzero(rng, -9, 9), _nonzero(rng, -9, 9), rng.int(0, 1)
    way, other = ("<=", ">=") if down else (">=", "<=")
    tex = lambda sign, n: f"y {SIGN_TEX[sign]} {n}"  # noqa: E731
    return _math(f"What's the range? Write it as an inequality with {_f('y')}.", f"f(x) = {'-' if down else ''}({_poly(1, -h)})^2 {'-' if k < 0 else '+'} {abs(k)}",
                 tex(way, k), f"y {way} {k}", [tex(other, k), tex(way, -k), tex(way, h if h != k else h + 1), tex(other, -k)],
                 f"The parabola opens {'downward' if down else 'upward'}, and its vertex is {_f(f'({h}, {k})')}. So {k} is the {'largest' if down else 'smallest'} result.")


def _fn_slide(rng: Rng) -> Made:
    shape = rng.pick(("({})^2", "|{}|", ROOT + "{{{}}}"))
    side, height = _nonzero(rng, -9, 9), _nonzero(rng, -9, 9)
    side = side + 1 if abs(side) == abs(height) and side > 0 else side - 1 if abs(side) == abs(height) else side
    tex = lambda s, k: f"y = {shape.format(_poly(1, -s))} {'-' if k < 0 else '+'} {abs(k)}"  # noqa: E731
    plain = tex(side, height).replace(ROOT + "{", "sqrt(").replace("}", ")")
    start = "x^2" if shape.startswith("(") else shape.format("x")
    return _math(f"The graph is moved {abs(side)} to the {'right' if side > 0 else 'left'} and {abs(height)} {'up' if height > 0 else 'down'}. What's the new equation? Write it as y = ...", f"y = {start}",
                 tex(side, height), plain, [tex(-side, height), tex(height, side), tex(side, -height)],
                 f"The move to the side goes inside, with the other sign: {_f(_poly(1, -side))}. The move up or down is added at the end.")


def _fn_chain(rng: Rng) -> Made:
    a, b, c, x = rng.int(2, 5), _nonzero(rng, -9, 9), _nonzero(rng, -5, 5), _nonzero(rng, -4, 4)
    inner = x + c
    first = inner * inner
    right = a * first + b
    return _whole(f"What is {_f(f'f(g({x}))')}?", f"f(x) = {_poly(a, b)}, \\quad g(x) = ({_poly(1, c)})^2", right, [(a * x + b + c) ** 2, (a * x + b) * first, a * inner + b],
                  f"From the inside to the outside: {_f(f'g({x}) = {first}')}, and {_f(f'f({first}) = {right}')}.")


def _fn_rate(rng: Rng) -> Made:
    a, c = rng.int(-4, 6), rng.int(1, 9)
    b = a + rng.int(2, 5)
    p, q = a * a + c, b * b + c
    return _length(f"What's the average rate of change of {_f(f'f(x) = x^2 + {c}')} from {a} to {b}?", a + b, [q - p, b - a, -a - b],
                   f"The height changes from {p} to {q}, so by {q - p}, and {_f('x')} changes by {b - a}: {_f(f'{q - p} {OVER} {b - a} = {a + b}')}.")


def _fn_inverse(rng: Rng) -> Made:
    a, b = rng.int(2, 9), _nonzero(rng, -12, 12)
    name = "f^{-1}(x)"
    top = _poly(1, -b)
    return _math("What's the inverse function?", f"f(x) = {_poly(a, b)}", f"{name} = \\frac{{{top}}}{{{a}}}", f"({top})/{a}",
                 [f"{name} = \\frac{{x}}{{{a}}} {'-' if b > 0 else '+'} {abs(b)}", f"{name} = \\frac{{{_poly(1, b)}}}{{{a}}}", f"{name} = \\frac{{1}}{{{_poly(a, b)}}}"],
                 f"Undo the last step first: {'subtract' if b > 0 else 'add'} {abs(b)}, then divide by {a}.")


def _z(a: int, b: int) -> str:
    """``3 - 2i`` from its two parts."""
    size = "i" if abs(b) == 1 else f"{abs(b)}i"
    if not b:
        return str(a)
    return f"{'-' if b < 0 else ''}{size}" if not a else f"{a} {'-' if b < 0 else '+'} {size}"


def _complex(ask: str, tex: str, a: int, b: int, wrong: list[tuple[int, int]], why: str) -> Made:
    """A question whose answer is a + bi."""
    near = [*wrong, (a + 1, b), (a, b + 1), (a - 1, b), (a, b - 1)]
    return _math(ask, tex, _z(a, b), _z(a, b), [_z(*w) for w in near], why)


def _cx_sum(rng: Rng) -> Made:
    a, b, c, d = (_nonzero(rng, -9, 9) for _ in range(4))
    if rng.int(0, 1):
        return _complex("Calculate.", f"({_z(a, b)}) + ({_z(c, d)})", a + c, b + d, [(a + c, b - d), (a - c, b + d), (a + d, b + c)],
                        f"Real parts and imaginary parts are added on their own: {_f(str(a + c))} and {_f(str(b + d))}.")
    return _complex("Calculate.", f"({_z(a, b)}) - ({_z(c, d)})", a - c, b - d, [(a - c, b + d), (a + c, b - d), (a - d, b - c)],
                    f"The minus sign goes to both parts, which leaves {_f(str(a - c))} and {_f(str(b - d))}.")


def _cx_product(rng: Rng) -> Made:
    a, b, c, d = (_nonzero(rng, -5, 5) for _ in range(4))
    real, imaginary = a * c - b * d, a * d + b * c
    return _complex("Calculate.", f"({_z(a, b)})({_z(c, d)})", real, imaginary, [(a * c + b * d, imaginary), (real, a * d - b * c), (a * c, b * d)],
                    f"The product of the two imaginary terms is {_f(f'{b * d}i^2 = {-b * d}')}, so it belongs to the real part. The terms with {_f('i')} are {_f(_z(0, a * d))} and {_f(_z(0, b * c))}.")


def _cx_power(rng: Rng) -> Made:
    n = rng.int(5, 99)
    powers = ["1", "i", "-1", "-i"]
    right = powers[n % 4]
    return _math("Calculate.", f"i^{{{n}}}", right, right, [p for p in powers if p != right], f"Divided by 4, {n} leaves the remainder {n % 4}, and {_f(f'i^{n % 4} = {right}')}.")


def _cx_over(rng: Rng) -> Made:
    a, b, c, d = _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), rng.int(1, 4), _nonzero(rng, -4, 4)
    top, size = _z(a * c - b * d, a * d + b * c), c * c + d * d
    return _complex("Calculate.", f"\\frac{{{top}}}{{{_z(c, d)}}}", a, b, [(a, -b), (-a, b), (b, a)],
                    f"Multiply above and below by {_f(_z(c, -d))}. The bottom is then {_f(str(size))} and the top {_f(_z(a * size, b * size))}.")


def _cx_solve(rng: Rng) -> Made:
    a, b = _nonzero(rng, -6, 6), rng.int(1, 6)
    show = lambda p, q: f"x = {_z(p, q)} \\text{{ or }} x = {_z(p, -q)}"  # noqa: E731
    return _math("Solve the equation. Write both solutions, as x = ... or x = ...", f"{_poly(1, -2 * a, a * a + b * b)} = 0", show(a, b), f"x = {_z(a, b)} or x = {_z(a, -b)}",
                 [show(-a, b), show(2 * a, 2 * b), show(a, b + 1), show(a + 1, b)],
                 f"{_f('b^2 - 4ac')} is {_f(str(-4 * b * b))}, and its root is {_f(_z(0, 2 * b))}. Half of {_f(f'{2 * a} {PM} {_z(0, 2 * b)}')} is {_f(f'{a} {PM} {_z(0, b)}')}.")


def _cx_size(rng: Rng) -> Made:
    a, b, c = rng.pick(TRIPLES)
    if rng.int(0, 1):
        a, b = b, a
    p, q = (a if rng.int(0, 1) else -a), (b if rng.int(0, 1) else -b)
    return _whole("How large is the absolute value?", f"|{_z(p, q)}|", c, [a + b, abs(a - b), c * c], f"{_f(f'{ROOT}{{{a}^2 + {b}^2}} = {ROOT}{{{c * c}}} = {c}')}, with no {_f('i')} under the root.")


def _cx_turn(rng: Rng) -> Made:
    a, b = _nonzero(rng, -9, 9), _nonzero(rng, -9, 9)
    b = b + 1 if abs(a) == abs(b) and b > 0 else b - 1 if abs(a) == abs(b) else b
    way, p, q, by = rng.pick((("counterclockwise", -b, a, "i"), ("clockwise", b, -a, "-i")))
    return _complex(f"This point of the complex plane is turned by 90° {way} around 0. Where does it land? Write it as a complex number.", _z(a, b), p, q, [(-p, -q), (-a, -b), (b, a)],
                    f"The turn is a multiplication by {_f(by)}.")


def _zf_remainder(rng: Rng) -> Made:
    a, p, q, r = _nonzero(rng, -3, 3), _nonzero(rng, -4, 4), _nonzero(rng, -6, 6), rng.int(-9, 9)
    row = [1, p + a, q + (p + a) * a, r + (q + (p + a) * a) * a]
    return _whole(f"What's the remainder when you divide this polynomial by {_f(_poly(1, -a))}?", _poly(1, p, q, r), row[3], [-a ** 3 + p * a * a - q * a + r, r, row[2]],
                  f"It's the value at {_f(str(a))}. The bottom row of the synthetic division is {', '.join(map(str, row))}.")


def _zf_others(rng: Rng) -> Made:
    a, b = _pair_of(rng, -6, 6)
    known = rng.pick([n for n in (1, 2, -1, -2, 3, -3) if n not in (a, b)])
    s, p = a + b, a * b
    return _roots(f"One zero of this polynomial is {_f(str(known))}. What are the other two? Write them like x = 1 or x = 2.", _poly(1, -s - known, p + s * known, -p * known), (a, 1), (b, 1),
                  [((-a, 1), (-b, 1)), ((a, 1), (-b, 1)), ((-a, 1), (b, 1)), ((known, 1), (b, 1))],
                  f"Divide by {_f(_poly(1, -known))}. That leaves {_f(f'{_poly(1, -s, p)} = {_bracket(1, -a)}{_bracket(1, -b)}')}.")


def _zf_sign(rng: Rng) -> Made:
    low = rng.int(-9, 6)
    high = low + rng.int(2, 9)
    inside, closed = rng.int(0, 1) == 1, rng.int(0, 1) == 1
    less, more = ("\\le", "\\ge") if closed else ("<", ">")

    def between(a: int, b: int) -> str:
        return f"{a} {less} x {less} {b}"

    def around(a: int, b: int) -> str:
        return f"x {less} {a} \\text{{ or }} x {more} {b}"

    show, other = (between, around) if inside else (around, between)
    plain = show(low, high).replace("\\le", "<=").replace("\\ge", ">=").replace("\\text{ or }", "or")
    return _math("Solve the inequality. Write it like 1 < x < 2 or like x < 1 or x > 2.", f"{_poly(1, -low - high, low * high)} {less if inside else more} 0", show(low, high), plain,
                 [other(low, high), show(-high, -low) if low + high else show(low, high + 1), f"x {less} {high}", show(low - 1, high)],
                 f"The zeros are {_f(str(low))} and {_f(str(high))}. The parabola opens upward, so it's below the axis between them, and above it on both sides.")


def _zf_add(rng: Rng) -> Made:
    a, b = _pair_of(rng, -6, 6)
    p, q = rng.int(1, 6), rng.int(1, 6)
    both = f"{_bracket(1, -a)}{_bracket(1, -b)}"

    def show(m: int, n: int) -> str:
        return f"\\frac{{{_poly(m, n)}}}{{{both}}}"

    def times(k: int, zero: int) -> str:
        return _poly(1, -zero) if k == 1 else f"{k}{_bracket(1, -zero)}"

    n = -p * b - q * a
    plain = f"({_poly(p + q, n)})/({both})"
    return _math("Write this as a single fraction.", f"\\frac{{{p}}}{{{_poly(1, -a)}}} + \\frac{{{q}}}{{{_poly(1, -b)}}}", show(p + q, n), plain,
                 [f"\\frac{{{p + q}}}{{{both}}}", show(p + q, -n) if n else show(p + q, p), show(p + q, n + 1), show(p + q, n - 1), show(p + q + 1, n)],
                 f"The numerators become {_f(times(p, b))} and {_f(times(q, a))}. Together that's {_f(_poly(p + q, n))}.", "simplest")


def _zf_solve(rng: Rng) -> Made:
    b, d = _pair_of(rng, -6, 6)
    x = rng.pick([n for n in range(-9, 10) if n not in (0, b, d)])
    k = rng.int(1, 3)
    p, q = k * (x - b), k * (x - d)
    return _x_is("Solve for x. Write your answer as x = ...", f"\\frac{{{p}}}{{{_poly(1, -b)}}} = \\frac{{{q}}}{{{_poly(1, -d)}}}", x, 1, [(-x, 1), (b, 1), (d, 1)],
                 f"Multiply crosswise: {_f(f'{p}{_bracket(1, -d)} = {q}{_bracket(1, -b)}')}. That gives {_f(f'{p - q}x = {p * d - q * b}')}, and {_f(str(x))} makes no denominator 0.")


def _zf_level(rng: Rng) -> Made:
    a, b, c, d = _nonzero(rng, -9, 9), _nonzero(rng, -9, 9), rng.int(1, 5), _nonzero(rng, -9, 9)
    if a * d == b * c:
        d += 1 if d + 1 else 2
    square = rng.int(0, 1) == 1
    top, low = (_poly(a, 0, b), _poly(c, d, 0)) if square else (_poly(a, b), _poly(c, d))
    near = [(c, a), (-a, c), (b, d), (a + c, c), (a + 2 * c, c), (a + 3 * c, c)]
    return _math("Which horizontal asymptote does the graph have? Write it as y = ...", f"y = \\frac{{{top}}}{{{low}}}", f"y = {_frac(a, c)}", f"y = {_slash(a, c)}", [f"y = {_frac(*w)}" for w in near],
                 f"The degrees are the same, so only the leading coefficients count: {_f(f'{a}')} over {_f(f'{c}')}.")


def _zf_break(rng: Rng) -> Made:
    a, b = _pair_of(rng, -8, 8)
    return _x_is("Which vertical asymptote does the graph have? Write it as x = ...", f"y = \\frac{{{_poly(1, -a)}}}{{{_poly(1, -a - b, a * b)}}}", b, 1, [(a, 1), (-b, 1), (-a, 1)],
                 f"The denominator is {_f(f'{_bracket(1, -a)}{_bracket(1, -b)}')}. The factor {_f(_poly(1, -a))} cancels, so there's only a hole at {_f(str(a))}.")


def _zf_root(rng: Rng) -> Made:
    m, b = rng.int(2, 7), _nonzero(rng, -5, 6)
    x = m + b
    other, a = b + 1 - m, m * m - x
    inside = _poly(1, a)
    return _x_is("Solve for x. Write your answer as x = ...", f"\\sqrt{{{inside}}} = {_poly(1, -b)}", x, 1, [(other, 1), (-x, 1), (x + m, 1)],
                 f"Square both sides: {_f(f'{inside} = {_bracket(1, -b)}^2')}. That gives {_f(str(x))} and {_f(str(other))}. For {_f(str(other))}, the right side is {_f(str(other - b))}, and a root is never negative.")


def _is_power(n: int, b: int) -> bool:
    while n % b == 0:
        n //= b
    return n == 1


def _lg_value(rng: Rng) -> Made:
    b = rng.pick([2, 3, 4, 5, 10])
    n = rng.pick([-3, -2, -1, 2, 3, 4] + ([5, 6, 7] if b == 2 else []))
    size = b ** abs(n)
    inside = str(size) if n > 0 else f"\\frac{{1}}{{{size}}}"
    return _whole("What is the value?", f"\\log_{{{b}}} {inside}", n, [-n, size // b, b], f"Which power of {_f(str(b))} is it? {_f(f'{b}^{{{n}}} = {inside}')}.")


def _lg_rule(rng: Rng) -> Made:
    if rng.int(0, 1):
        b, n = rng.pick([6, 10]), rng.int(2, 3)
        whole = b ** n
        u = rng.pick([d for d in range(2, whole // 2 + 1) if whole % d == 0 and not _is_power(d, b)])
        v, sign, rule = whole // u, "+", "A sum of logarithms is the logarithm of the product"
        inside = f"{u} \\cdot {v}"
    else:
        b = rng.pick([2, 3, 5, 10])
        n = rng.int(1, 5 if b == 2 else 3)
        v = rng.pick([d for d in range(2, 10) if not _is_power(d, b)])
        u, sign, rule = b ** n * v, "-", "A difference of logarithms is the logarithm of the quotient"
        inside = f"\\frac{{{u}}}{{{v}}}"
    return _whole("What is the value?", f"\\log_{{{b}}} {u} {sign} \\log_{{{b}}} {v}", n, [n + 2, b ** n, b], f"{rule}: {_f(f'{inside} = {b ** n} = {b}^{{{n}}}')}.")


def _lg_undo(rng: Rng) -> Made:
    b = rng.pick([2, 3, 4, 5, 10])
    n = rng.int(2, 6 if b == 2 else 3)
    c = _nonzero(rng, -9, 9)
    return _x_is("Solve for x. Write your answer as x = ...", f"\\log_{{{b}}} ({_poly(1, c)}) = {n}", b ** n - c, 1, [(b ** n + c, 1), (b * n - c, 1), (n ** b - c, 1)],
                 f"Raise {_f(str(b))} to both sides: {_f(f'{_poly(1, c)} = {b}^{{{n}}} = {b ** n}')}.")


def _lg_exponent(rng: Rng) -> Made:
    b = rng.pick([2, 3, 5, 10])
    m = rng.int(1, 6 if b == 2 else 4 if b == 3 else 3)
    a, c = rng.int(2, 6), _nonzero(rng, -4, 4)
    return _x_is("Solve for x. Write your answer as x = ...", f"{a} \\cdot {b}^{{{_poly(1, c)}}} = {a * b ** m}", m - c, 1, [(m, 1), (m + c, 1), (c - m, 1)],
                 f"Divide by {_f(str(a))}: {_f(f'{b}^{{{_poly(1, c)}}} = {b ** m} = {b}^{{{m}}}')}. The exponents are equal.")


def _lg_two(rng: Rng) -> Made:
    b = rng.pick([2, 3, 6, 10])
    n = rng.int(3, 5) if b == 2 else 3 if b == 3 else 2 if b == 10 else rng.int(1, 2)
    whole = b ** n
    p = rng.pick([d for d in range(1, whole) if whole % d == 0 and d * d < whole])
    q = whole // p
    return _x_is("Solve for x. Write your answer as x = ...", f"\\log_{{{b}}} x + \\log_{{{b}}} ({_poly(1, p - q)}) = {n}", q, 1, [(-p, 1), (p, 1), (whole, 1)],
                 f"Put them together: {_f(f'x({_poly(1, p - q)}) = {whole}')}. That gives {_f(str(q))} and {_f(str(-p))}, but {_f(str(-p))} has no logarithm.")


def _lg_domain(rng: Rng) -> Made:
    a, x = _nonzero(rng, -5, 5), _nonzero(rng, -9, 9)
    more, less = (">", "<") if a > 0 else ("<", ">")
    turn = " Dividing by a negative number turns the sign around." if a < 0 else ""
    name = rng.pick(["\\ln", "\\log", "\\log_2"])
    return _math("What's the domain? Write it like x > 1.", f"f(x) = {name} ({_poly(a, -a * x)})", f"x {more} {x}", f"x {more} {x}",
                 [f"x {less} {x}", f"x {more}= {x}".replace(">=", "\\ge").replace("<=", "\\le"), f"x {more} {-x}", f"x {less} {-x}"], f"The inside has to be above 0: {_f(f'{_poly(a, -a * x)} > 0')}.{turn}")


def _lg_level(rng: Rng) -> Made:
    b, a, c = rng.pick(["2", "3", "5", "0.5", "0.8", "e"]), _nonzero(rng, -7, 9), _nonzero(rng, -9, 9)
    front = "" if a == 1 else "-" if a == -1 else f"{a} \\cdot "
    side = "right" if b[0] == "0" else "left"
    return _math("Which horizontal asymptote does the graph have? Write it as y = ...", f"y = {front}{b}^x {_poly_next_number(c)}", f"y = {c}", f"y = {c}", [f"y = {v}" for v in (-c, a, a + c, 0, c + 1, c - 1)],
                 f"Far out to the {side}, {_f(f'{b}^x')} gets close to 0, and only {_f(str(c))} is left.")


def _lg_steps(rng: Rng) -> Made:
    time, n = rng.pick([3, 4, 5, 6, 8, 10, 12, 20]), rng.int(2, 5)
    if rng.int(0, 1):
        a = rng.pick([3, 5, 10, 25, 40, 100])
        base, right, word = "2", a * 2 ** n, "doubles"
        wrong = [a * 2 * n, a * 2 ** (n - 1), a * 2 ** (n + 1), a + 2 ** n]
    else:
        right = rng.pick([3, 5, 7, 10, 25])
        a = right * 2 ** n
        base, word = "0.5", "is cut in half"
        wrong = [right * 2, a // 2, right + n, right * 4]
    return _whole(f"What is the value of this formula for {_f(f't = {time * n}')}?", f"{a} \\cdot {base}^{{t/{time}}}", right, wrong,
                  f"The amount {word} every {time} steps of time, and {_f(str(time * n))} is {n} times {time}. So that happens {n} times.")


def _listed(values: list[int]) -> str:
    return ", ".join(map(str, values)) + ", \\dots"


def _added(values: list[int], last: int) -> str:
    """The first numbers of a sum, dots, and the last one."""
    return str(values[0]) + "".join(f" {_poly_next_number(v)}" for v in values[1:]) + f" + \\dots {_poly_next_number(last)}"


def _sq_next(rng: Rng) -> Made:
    kind, ask = rng.int(0, 2), "Which number comes next?"
    if kind == 0:
        a, d = rng.int(-9, 20), _nonzero(rng, -9, 9)
        vs = [a + d * i for i in range(5)]
        return _whole(ask, _listed(vs[:4]), vs[4], [vs[3] - d, vs[3] + 2 * d, vs[3] + a], f"Every step adds {_f(str(d))}.")
    if kind == 1:
        a, r = rng.int(1, 6), rng.pick([2, 3, 4, -2, -3])
        vs = [a * r ** i for i in range(5)]
        return _whole(ask, _listed(vs[:4]), vs[4], [2 * vs[3] - vs[2], -vs[4], vs[3] + r], f"Every step multiplies by {_f(str(r))}.")
    a, c = rng.int(1, 3), rng.int(-5, 9)
    vs = [a * n * n + c for n in range(1, 6)]
    return _whole(ask, _listed(vs[:4]), vs[4], [2 * vs[3] - vs[2], vs[4] + 2 * a, vs[3] + 2 * a],
                  f"The steps are {vs[1] - vs[0]}, {vs[2] - vs[1]} and {vs[3] - vs[2]}. They grow by {2 * a} each time, so the next one is {vs[4] - vs[3]}.")


def _sq_place(rng: Rng) -> Made:
    a, d, n = rng.int(-9, 20), _nonzero(rng, -9, 9), rng.int(11, 60)
    right = a + (n - 1) * d
    return _whole(f"The steps are always the same. Which number is at place {n}?", _listed([a + d * i for i in range(4)]), right, [right + d, n * d, right - d],
                  f"From place 1 to place {n} there are {n - 1} steps of {_f(str(d))}: {_f(f'{a} {_poly_next_number((n - 1) * d)} = {right}')}.")


def _sq_rule(rng: Rng) -> Made:
    a, d = rng.int(-9, 20), _nonzero(rng, -9, 9)
    right = _poly(d, a - d, letter="n")
    return _math("The steps are always the same. What's the rule for the place n?", _listed([a + d * i for i in range(4)]), right, right,
                 [_poly(d, a, letter="n"), _poly(d, a + d, letter="n"), _poly(-d, a + d, letter="n"), _poly(d, a - d + 1, letter="n"), _poly(d + 1 or 1, a - d, letter="n")],
                 f"Every step adds {_f(str(d))}, and one step back from {_f(str(a))} is {_f(str(a - d))}.")


def _sq_power(rng: Rng) -> Made:
    r = rng.pick([2, 3, 5, 10, -2, -3])
    a, n = rng.int(1, 6), rng.int(6, 10 if abs(r) == 2 else 7)
    right = a * r ** (n - 1)
    return _whole(f"The factor is always the same. Which number is at place {n}?", _listed([a * r ** i for i in range(4)]), right, [right * r, right // r, -right],
                  f"From place 1 to place {n} there are {n - 1} steps: {_f(f'{a} {DOT} {_signed(r)}^{{{n - 1}}} = {right}')}.")


def _signed(n: int) -> str:
    return f"({n})" if n < 0 else str(n)


def _sq_recursive(rng: Rng) -> Made:
    a, p, q = rng.int(1, 9), rng.pick([2, 3, -1, -2]), _nonzero(rng, -7, 9)
    vs = [a]
    while len(vs) < 5:
        vs.append(p * vs[-1] + q)
    front = "-" if p == -1 else str(p)
    return _whole(f"What is {_f('a_4')}?", f"a_1 = {a}, \\quad a_n = {front}a_{{n-1}} {_poly_next_number(q)}", vs[3], [vs[2], vs[4], p * vs[2], -vs[3]],
                  f"Put each term into the rule again: {_f(', '.join(map(str, vs[:4])))}.")


def _sq_sigma(rng: Rng) -> Made:
    a, b, n = rng.int(1, 5), _nonzero(rng, -6, 9), rng.int(3, 6)
    p = rng.int(1, 2)
    vs = [a * k ** p + b for k in range(1, n + 1)]
    inside = _poly(a, b, letter="k") if p == 1 else _poly(a, 0, b, letter="k")
    return _whole("Work out the sum.", f"\\sum_{{k=1}}^{{{n}}} ({inside})", sum(vs), [sum(vs) - vs[-1], sum(vs) - n * b + b, vs[-1]],
                  f"Put in 1 to {n} for {_f('k')} and add: {_f(str(vs[0]) + ''.join(f' {_poly_next_number(v)}' for v in vs[1:]))}.")


def _sq_ends(rng: Rng) -> Made:
    a, d, n = rng.int(1, 12), rng.int(1, 7), rng.int(10, 40)
    last = a + (n - 1) * d
    right = n * (a + last) // 2
    return _whole("Work out the sum.", _added([a, a + d, a + 2 * d], last), right, [right - last, n * (a + last), (n - 1) * (a + last) // 2],
                  f"There are {n} terms, and the first and the last make {a + last}: {_f(f'{FRAC}{{{n}}}{{2}} {DOT} {a + last} = {right}')}.")


def _sq_factor(rng: Rng) -> Made:
    a, r = rng.int(1, 6), rng.pick([2, 3])
    n = rng.int(6, 9) if r == 2 else rng.int(5, 7)
    last = a * r ** (n - 1)
    right = a * (r ** n - 1) // (r - 1)
    return _whole("Work out the sum.", _added([a, a * r, a * r * r], last), right, [right - last, a * r ** n, right + last * r],
                  f"The factor is {r}, and there are {n} terms: {_f(f'{a} {DOT} {FRAC}{{{r}^{{{n}}} - 1}}{{{r} - 1}} = {right}')}.")


def _sq_endless(rng: Rng) -> Made:
    p, q = rng.pick([(1, 2), (1, 3), (2, 3), (1, 4), (3, 4), (2, 5), (1, 10), (-1, 2), (-1, 3)])
    m = rng.int(1, 9)
    a = (q - p) * m
    r = f"{'-' if p < 0 else ''}\\frac{{{abs(p)}}}{{{q}}}"
    return _whole("Work out the sum without end.", f"\\sum_{{k=0}}^{{\\infty}} {a} {DOT} \\left({r}\\right)^k", q * m, [a, a * q, a + q],
                  f"The first term is {a}, and the factor lies between -1 and 1. So divide: {_f(f'{a} {OVER} {FRAC}{{{q - p}}}{{{q}}} = {q * m}')}.")


def _sq_choose(rng: Rng) -> Made:
    n = rng.int(5, 10)
    k = rng.int(2, n - 2)
    right = math.comb(n, k)
    return _whole("What is the value?", f"\\binom{{{n}}}{{{k}}}", right, [n * k, math.comb(n - 1, k), math.comb(n, k - 1), math.comb(n + 1, k)],
                  f"It's the number at place {k} in row {n} of Pascal's triangle, when both counts start at 0. So many ways are there to choose {k} of {n}.")


#: The sizes that a sine can have at the reference angles 0, 30, 45, 60 and 90 degrees, as TeX and as plain text.
SINES = (("0", "0"), ("\\frac{1}{2}", "1/2"), ("\\frac{\\sqrt{2}}{2}", "sqrt(2)/2"), ("\\frac{\\sqrt{3}}{2}", "sqrt(3)/2"), ("1", "1"))
TANGENTS = (("0", "0"), ("\\frac{\\sqrt{3}}{3}", "sqrt(3)/3"), ("1", "1"), ("\\sqrt{3}", "sqrt(3)"))
REFERENCES = (0, 30, 45, 60, 90)
SLANTED = (30, 45, 60, 120, 135, 150, 210, 225, 240, 300, 315, 330)
THETA = "\\theta"
PI_TEX = "\\pi"
ENDS = ("right end", "top", "left end", "bottom")
QUADRANTS = ("first", "second", "third", "fourth")


def _reference(d: int) -> int:
    d %= 180
    return min(d, 180 - d)


def _with_sign(size: tuple[str, str], minus: bool) -> tuple[str, str]:
    return (f"-{size[0]}", f"-{size[1]}") if minus and size[0] != "0" else size


def _sine_at(d: int) -> tuple[str, str]:
    return _with_sign(SINES[REFERENCES.index(_reference(d))], d % 360 > 180)


def _in_radians(d: int) -> str:
    """An angle in degrees as TeX in radians, such as 5 pi over 6."""
    return _of_pi(d, 180)


def _of_pi(top: int, bottom: int) -> str:
    """A fraction of pi in lowest terms, as TeX."""
    n, below = _lowest(top, bottom)
    if n == 0:
        return "0"
    top = "\\pi" if abs(n) == 1 else f"{abs(n)}\\pi"
    return ("-" if n < 0 else "") + (top if below == 1 else f"\\frac{{{top}}}{{{below}}}")


def _typed_radians(d: int) -> str:
    return _typed_pi(d, 180)


def _typed_pi(top: int, bottom: int) -> str:
    n, below = _lowest(top, bottom)
    return ("-" if n < 0 else "") + (str(abs(n)) if abs(n) != 1 else "") + "pi" + (f"/{below}" if below != 1 else "")


def _of_angle(rng: Rng, name: str, d: int) -> str:
    """The sine of an angle, say, with the angle in degrees or in radians."""
    angle = _in_radians(d) if rng.int(0, 1) else f"{d}^\\circ"
    return f"\\{name}({angle})" if d < 0 else f"\\{name} {angle}"


def _uc_value(rng: Rng) -> Made:
    d = rng.pick((0, 90, 180, 270, *SLANTED, *SLANTED))
    name, turn = rng.pick(("sin", "cos")), rng.pick((-360, 0, 0, 360))
    right, other = (_sine_at(d), _sine_at(d + 90)) if name == "sin" else (_sine_at(d + 90), _sine_at(d))
    why = f"The angle ends at {d}°. " if turn else ""
    if d % 90 == 0:
        why += f"The point is at the {ENDS[d // 90]} of the unit circle."
    else:
        where = ("below" if d > 180 else "above") + " the x-axis" if name == "sin" else ("left" if 90 < d < 270 else "right") + " of the y-axis"
        why += f"The reference angle is {_reference(d)}°, and the point is {where}."
    turned = [_with_sign(v, True)[0] if v[0][0] != "-" else v[0][1:] for v in (right, other)]
    made = _math("What is the exact value?", _of_angle(rng, name, d + turn), *right, [turned[0], other[0], turned[1]], why, "simplest")
    return {**made, "more": [_f(SINES[k][0]) for k in range(5)]}


def _uc_tangent(rng: Rng) -> Made:
    d = rng.pick((180, *SLANTED))
    size = TANGENTS[REFERENCES.index(_reference(d))]
    minus = d % 180 > 90
    right = _with_sign(size, minus)
    near = [_with_sign(size, not minus)[0], *(_with_sign(t, minus)[0] for t in TANGENTS)]
    why = "The line from the center to the point is level." if d == 180 else \
        f"The reference angle is {_reference(d)}°. In the {QUADRANTS[d // 90]} quadrant, sine and cosine have {'different signs' if minus else 'the same sign'}."
    return _math("What is the exact value?", _of_angle(rng, "tan", d), *right, near, why, "simplest")


def _uc_radians(rng: Rng) -> Made:
    d = 15 * rng.int(1, 24) * rng.pick((1, 1, -1))
    n, below = _lowest(d, 180)
    return _math("How large is this angle in radians? Give the exact value.", f"{d}^\\circ", _in_radians(d), _typed_radians(d), [_in_radians(2 * d), _in_radians(-d), _in_radians(d + 15), _in_radians(d - 30)],
                 f"Half a turn, 180°, is {_f(PI_TEX)}. So multiply by {_f(PI_TEX)} and divide by 180: {_f(f'{chr(92)}frac{{{d}}}{{180}} = {_frac(n, below)}')}.", "simplest")


def _uc_degrees(rng: Rng) -> Made:
    d = 15 * rng.int(1, 24) * rng.pick((1, 1, -1))
    n, below = _lowest(d, 180)
    return _degrees(f"How large is the angle {_f(_in_radians(d))}?", d, [2 * d, -d, d + 30], f"Put 180° in the place of {_f(PI_TEX)}: {_f(f'{_over(180 * n, below)} = {d}')}.")


def _uc_coterminal(rng: Rng) -> Made:
    d, turns = 5 * rng.int(1, 71), rng.pick((-3, -2, -1, 1, 2, 3))
    many = f"{abs(turns)} full turn{'s' if abs(turns) > 1 else ''}"
    return _degrees(f"Which angle between 0° and 360° ends at the same place as {d + 360 * turns}°?", d, [360 - d, (d + 180) % 360, (d + 90) % 360],
                    f"{'Take away' if turns > 0 else 'Add'} {many}, so {360 * abs(turns)}°.")


def _uc_reference(rng: Rng) -> Made:
    quarter, size = rng.int(1, 3), rng.int(5, 85)
    d = (180 - size, 180 + size, 360 - size)[quarter - 1]
    way = (f"180 - {d}", f"{d} - 180", f"360 - {d}")[quarter - 1]
    return _degrees(f"What is the reference angle of {d}°?", size, [90 - size, 180 - size, 360 - d if quarter == 2 else d - 90],
                    f"The angle ends in the {QUADRANTS[quarter]} quadrant, and you measure to the x-axis: {_f(f'{way} = {size}')}.")


def _uc_arc(rng: Rng) -> Made:
    below = rng.pick((2, 3, 4, 6))
    top = rng.pick(tuple(k for k in range(1, 2 * below) if math.gcd(k, below) == 1))
    times = rng.int(1, 5)
    r, arc = below * times, top * times
    angle = _in_radians(180 * top // below)
    return _math("How long is an arc with this radius and this angle? Give the exact value.", f"r = {r}, \\quad \\theta = {angle}", _in_radians(180 * arc), f"{arc}pi",
                 [_in_radians(360 * arc), _in_radians(90 * arc), _in_radians(180 * (arc + r)), _in_radians(180 * arc + 180)], f"The arc is the radius times the angle: {_f(f'{r} {DOT} {angle}')}.")


def _uc_sector(rng: Rng) -> Made:
    r, below = rng.pick(((4, 4), (6, 3), (6, 6), (8, 4), (12, 3), (12, 4), (12, 6)))
    top = rng.pick(tuple(k for k in range(1, 2 * below) if math.gcd(k, below) == 1))
    area = r * r * top // (2 * below)
    angle = _in_radians(180 * top // below)
    return _math("How large is the area of a sector with this radius and this angle? Give the exact value.", f"r = {r}, \\quad \\theta = {angle}", _in_radians(180 * area), f"{area}pi",
                 [_in_radians(360 * area), _in_radians(90 * area), _in_radians(180 * (area + r)), _in_radians(180 * area + 180)], f"{_f(f'{chr(92)}frac{{1}}{{2}} {DOT} {r}^2 {DOT} {angle}')}")


def _uc_other(rng: Rng) -> Made:
    (a, b, c), quarter, given_sine = rng.pick(TRIPLES), rng.int(0, 3), rng.int(0, 1) == 1
    if rng.int(0, 1):
        a, b = b, a
    below, left = quarter >= 2, quarter in (1, 2)
    given, asked = ("sin", "cos") if given_sine else ("cos", "sin")
    a, b = (-a if (below if given_sine else left) else a), (-b if (left if given_sine else below) else b)
    side = ("left of" if left else "right of") + " the y-axis" if given_sine else ("below" if below else "above") + " the x-axis"
    return _math(f"The angle ends in the {QUADRANTS[quarter]} quadrant. What is {_f(f'{chr(92)}{asked} {THETA}')}?", f"\\{given} {THETA} = {_frac(a, c)}", _frac(b, c), _slash(b, c),
                 [_frac(-b, c), _frac(a, c), _frac(-a, c), _frac(c, b)], f"{_f(f'{ROOT}{{{c}^2 - {abs(a)}^2}} = {abs(b)}')}, and the point is {side}.")


def _uc_back(rng: Rng) -> Made:
    if rng.int(0, 1):
        d, name, ends = rng.pick((120, 135, 150, 210, 225, 240)), "sine", (90, 270)
        value, where = _sine_at(d)[0], f"{'above' if d < 180 else 'below'} the x-axis"
    else:
        d, name, ends = rng.pick((30, 45, 60, 120, 135, 150)), "cosine", (0, 180)
        value, where = _sine_at(d + 90)[0], f"{'right' if d < 90 else 'left'} of the y-axis"
    ref = _reference(d)
    return _degrees(f"Which angle between {ends[0]}° and {ends[1]}° has the {name} {_f(value)}?", d, [180 - d if name == "cosine" else 360 - d, *(a for a in (120, 135, 150, 30, 45, 60) if a != d)],
                    f"The size belongs to the reference angle {ref}°, and the point is {where}.")


def _pi_answer(ask: str, tex: str, right: tuple[int, int], wrong: list[tuple[int, int]], why: str) -> Made:
    """A question whose answer is a fraction of pi."""
    n, d = right
    return _math(ask, tex, _of_pi(n, d), _typed_pi(n, d), [_of_pi(*w) for w in (*wrong, (2 * n, d), (n, 2 * d), (n + d, d), (3 * n, d))], why)


def _plus_end(k: int) -> str:
    return f" + {k}" if k > 0 else f" - {-k}" if k else ""


def _wave_name(rng: Rng) -> str:
    return rng.pick(("sin", "cos"))


def _wv_height(rng: Rng) -> Made:
    a, k, b = rng.int(2, 9), _nonzero(rng, -9, 9), rng.int(2, 6)
    minus, asked = rng.int(0, 2) == 0, rng.int(0, 2)
    values = (a, k + a, k - a)
    word = ("amplitude", "highest value", "lowest value")[asked]
    why = (f"It's the size of the number in front, {a}.", f"The midline is at {k}, and the wave goes {a} up from it.", f"The midline is at {k}, and the wave goes {a} down from it.")[asked]
    return _whole(f"What's the {word} of this function?", f"y = {'-' if minus else ''}{a}\\{_wave_name(rng)} {b}x{_plus_end(k)}", values[asked], [v for v in (*values, k, -a, 2 * a) if v != values[asked]], why)


def _wv_middle(rng: Rng) -> Made:
    a, k = rng.int(2, 12), _nonzero(rng, -12, 12)
    low, high, tall = k - a, k + a, rng.int(0, 1) == 1
    ask = f"A wave has these heights. What's its {'amplitude' if tall else 'midline? Give its height.'}{'?' if tall else ''}"
    below = f"({low})" if low < 0 else str(low)
    top = f"{high} {'-' if tall else '+'} {below}"
    return _whole(ask, f"{low} \\le y \\le {high}", a if tall else k, [2 * a, k, high] if tall else [2 * k, a, high],
                  f"{'Half of the difference' if tall else 'The average'}: {_f(f'{chr(92)}frac{{{top}}}{{2}} = {a if tall else k}')}.")


def _wv_period(rng: Rng) -> Made:
    kind, a, m, name = rng.int(0, 2), rng.int(2, 9), rng.int(2, 12), _wave_name(rng)
    ask = "What's the period of this function? Give the exact value."
    if kind == 0:
        return _pi_answer(ask, f"y = {a}\\{name} {m}x", (2, m), [(1, m), (2 * m, 1), (4, m)], f"Divide a full turn by the factor inside: {_f(f'2{PI_TEX} {chr(92)}div {m}')}.")
    if kind == 1:
        return _pi_answer(ask, f"y = {a}\\{name} \\frac{{x}}{{{m}}}", (2 * m, 1), [(2, m), (m, 1), (4 * m, 1)], f"Dividing by {_frac_text(1, m)} is the same as multiplying by {m}: {_f(f'2{PI_TEX} {DOT} {m}')}.")
    return _whole(ask, f"y = {a}\\{name} \\frac{{{PI_TEX} x}}{{{m}}}", 2 * m, [m, 4 * m, 2 * m + 2], f"The {_f(PI_TEX)} cancels: {_f(f'2{PI_TEX} {chr(92)}div {chr(92)}frac{{{PI_TEX}}}{{{m}}} = {2 * m}')}.")


def _frac_text(top: int, bottom: int) -> str:
    return _f(_frac(top, bottom))


def _wv_factor(rng: Rng) -> Made:
    p, name = rng.int(3, 24), _wave_name(rng)
    ask = f"A wave {_f(f'y = {chr(92)}{name}(bx)')} has this period. What's the positive {_f('b')}? Give the exact value."
    if rng.int(0, 1):
        return _pi_answer(ask, str(p), (2, p), [(1, p), (p, 2), (2 * p, 1)], f"The period times {_f('b')} is a full turn: {_f(f'{chr(92)}frac{{2{PI_TEX}}}{{{p}}}')}.")
    m = p // 2 + 1
    return _whole(ask, _of_pi(1, m), 2 * m, [m, 4 * m, m + 2], f"The period times {_f('b')} is a full turn: {_f(f'2{PI_TEX} {chr(92)}div {_of_pi(1, m)} = {2 * m}')}.")


def _wv_shift(rng: Rng) -> Made:
    b, h, right, name = rng.int(2, 6), rng.int(1, 9), rng.int(0, 1) == 1, _wave_name(rng)
    sign = "-" if right else "+"
    return _whole(f"How far to the {'right' if right else 'left'} is this wave moved, compared with {_f(f'y = {chr(92)}{name} {b}x')}?", f"y = \\{name}({b}x {sign} {b * h})", h, [b * h, b, 2 * h, h + b],
                  f"Take the {b} out: {_f(f'{b}x {sign} {b * h} = {b}(x {sign} {h})')}.")


def _wv_tangent(rng: Rng) -> Made:
    b, line = rng.int(2, 12), rng.int(0, 1) == 1
    if line:
        return _pi_answer(f"At which {_f('x')} is the first asymptote to the right of 0?", f"y = \\tan {b}x", (1, 2 * b), [(1, b), (2, b), (b, 2)], f"There, the inside is {_f(_of_pi(1, 2))}: {_f(f'{b}x = {_of_pi(1, 2)}')}.")
    return _pi_answer("What's the period of this function? Give the exact value.", f"y = \\tan {b}x", (1, b), [(2, b), (b, 1), (1, 2 * b)], f"The tangent repeats after half a turn, so divide {_f(PI_TEX)} by {b}.")


def _wv_value(rng: Rng) -> Made:
    m, a, k, sixth = rng.pick((3, 6, 12)), 2 * rng.int(1, 9), rng.int(10, 30), rng.int(1, 5)
    c = (2, 1, -1, -2, -1, 1)[sixth]
    t, right = sixth * m // 3, k + a * c // 2
    size = _frac(c, 2)
    shown = size if c > 0 else f"({size})"
    return _whole("How large is y at this time?", f"y = {a}\\cos \\frac{{{PI_TEX} t}}{{{m}}} + {k}, \\quad t = {t}", right, [v for v in (k - a * c // 2, k, k + a, k - a) if v != right],
                  f"The cosine of {_f(_of_pi(sixth, 3))} is {_f(size)}, so it's {_f(f'{a} {DOT} {shown} + {k}')}.")


def _wv_read(rng: Rng) -> Made:
    half, h, a, k = rng.int(2, 9), rng.int(1, 6), rng.int(2, 6), _nonzero(rng, -6, 6)

    def formula(size: int, below: int, start: int) -> str:
        return f"y = {size}\\cos\\left({_of_pi(1, below)}(x - {start})\\right){_plus_end(k)}"

    return _math("A wave has a highest place and then the next lowest place at these points. Which formula fits? Use a cosine.", f"({h}, {k + a}), \\quad ({h + half}, {k - a})", formula(a, half, h),
                 f"y = {a}*cos(pi/{half}*(x - {h})){_plus_end(k)}", [formula(a, 2 * half, h), formula(a, half, h + half), formula(2 * a, half, h)],
                 f"From top to bottom is half a period, so the period is {2 * half} and {_f(f'b = {_of_pi(1, half)}')}. The midline is at {k}, and the amplitude is {a}.")


def _wv_sum(rng: Rng) -> Made:
    a, step = rng.int(2, 9), rng.int(1, 6)
    b = a + step
    both = math.gcd(a, b)
    return _pi_answer("What's the period of this sum? Give the exact value.", f"y = \\sin {a}x + \\{_wave_name(rng)} {b}x", (2, both), [(2, a), (2, b), (2, a + b), (1, both)],
                      f"Into {_f(_of_pi(2, both))} fit {a // both} of the first wave and {b // both} of the second one, and no shorter stretch holds whole waves of both.")


def _wv_tone(rng: Rng) -> Made:
    hertz = 10 * rng.int(5, 90)
    return _whole("Which frequency does this tone have, in Hz? The time is in seconds.", f"y = \\sin({2 * hertz}{PI_TEX} t)", hertz, [2 * hertz, 4 * hertz, hertz // 2], f"One wave is {_f(f'2{PI_TEX}')}, so divide {_f(f'{2 * hertz}{PI_TEX}')} by {_f(f'2{PI_TEX}')}.")


def _in_front(k: int) -> str:
    return "" if k == 1 else str(k)


def _wave_of(k: int, name: str, inside: str) -> tuple[str, str]:
    """``3sin(2x)`` as TeX and as somebody types it."""
    return f"{_in_front(k)}\\{name} {inside}", f"{_in_front(k)}{name}({inside})"


def _id_shorten(rng: Rng) -> Made:
    k, n, which = rng.int(2, 9), rng.int(1, 5), rng.int(0, 6)
    x = f"{_in_front(n)}x"
    s, c, t, one = (*(_wave_of(k, name, x) for name in ("sin", "cos", "tan")), (str(k), str(k)))
    ss, cc = ((f"{k}\\{name}^2 {x}", f"{k}{name}({x})^2") for name in ("sin", "cos"))
    tex, right, near, why = (
        (f"{t[0]} \\cos {x}", s, (c, t, one), f"{_f(f'{chr(92)}tan {x}')} is the sine divided by the cosine, and the cosine cancels."),
        (f"\\frac{{{k} - {cc[0]}}}{{\\sin {x}}}", s, (c, ss, one), f"By Pythagoras, {_f(f'{k} - {cc[0]} = {ss[0]}')}."),
        (f"\\frac{{{s[0]}}}{{\\tan {x}}}", c, (s, t, one), "Dividing by the tangent is multiplying by the cosine over the sine."),
        (f"{s[0]} \\cot {x}", c, (s, t, one), "The cotangent is the cosine divided by the sine, and the sine cancels."),
        (f"{k}\\sec^2 {x} - {k}\\tan^2 {x}", one, (s, ss, cc), f"Pythagoras, divided by the square of the cosine, says {_f(f'{chr(92)}tan^2 {x} + 1 = {chr(92)}sec^2 {x}')}."),
        (f"{k} - {ss[0]}", cc, (c, ss, one), f"Factor out {k}. By Pythagoras, {_f(f'1 - {chr(92)}sin^2 {x} = {chr(92)}cos^2 {x}')}."),
        (f"{ss[0]} + {cc[0]}", one, (s, ss, (str(2 * k), str(2 * k))), f"Factor out {k}. Pythagoras makes a 1 of the rest."),
    )[which]
    return _math("Simplify this as far as you can.", tex, *right, [w[0] for w in near], why, "simplest")


def _two_products(first: str, second: str, a: str, b: str, sign: str) -> str:
    """``sin a cos b + cos a sin b`` for the names sin and cos."""
    others = {"sin": "cos", "cos": "sin"}
    return f"\\{first} {a} \\{second} {b} {sign} \\{others[first]} {a} \\{others[second]} {b}"


def _id_value(rng: Rng) -> Made:
    d, sine, plus = rng.pick((30, 45, 60, 90, 120, 135, 150)), rng.int(0, 1) == 1, rng.int(0, 1) == 1
    b = rng.int(3, 28)
    a = d - b if plus else d + b
    name, sign = ("sin", "+" if plus else "-") if sine else ("cos", "-" if plus else "+")
    right, other = (_sine_at(d), _sine_at(d + 90)) if sine else (_sine_at(d + 90), _sine_at(d))
    turned = [_with_sign(v, True)[0] if v[0][0] != "-" else v[0][1:] for v in (right, other)]
    made = _math("What is the exact value? You don't need a calculator.", _two_products(name, "cos", f"{a}^\\circ", f"{b}^\\circ", sign), *right, [other[0], turned[0], turned[1]],
                 f"That's {_f(f'{chr(92)}{name}({a}^{chr(92)}circ {chr(43) if plus else chr(45)} {b}^{chr(92)}circ) = {chr(92)}{name} {d}^{chr(92)}circ')}, taken apart.", "simplest")
    return {**made, "more": [_f(SINES[k][0]) for k in range(5)]}


def _id_join(rng: Rng) -> Made:
    a, b, sine, plus = rng.int(4, 9), rng.int(2, 3), rng.int(0, 1) == 1, rng.int(0, 1) == 1
    name, other = ("sin", "cos") if sine else ("cos", "sin")
    sign = "+" if plus == sine else "-"
    total, wrong = (a + b, a - b) if plus else (a - b, a + b)
    x = [f"{_in_front(n)}x" for n in (total, wrong, a * b)]
    return _math("Write this as one function.", _two_products(name, "cos", f"{a}x", f"{b}x", sign), *_wave_of(1, name, x[0]), [_wave_of(1, name, x[1])[0], _wave_of(1, other, x[0])[0], _wave_of(1, other, x[1])[0]],
                 f"It's the pattern of {_f(f'{chr(92)}{name}(a {chr(43) if plus else chr(45)} b)')}.", "joined")


def _id_double(rng: Rng) -> Made:
    c = rng.int(3, 9)
    a, sine = rng.int(1, c - 1), rng.int(0, 1) == 1
    a, c = _lowest(a, c)
    top = c * c - 2 * a * a if sine else 2 * a * a - c * c
    given = "sin" if sine else "cos"
    rule = f"1 - 2\\sin^2 {THETA}" if sine else f"2\\cos^2 {THETA} - 1"
    return _fraction_answer(f"What is {_f(f'{chr(92)}cos 2{THETA}')}?", f"\\{given} {THETA} = {_frac(a, c)}", top, c * c, [(-top, c * c), (2 * a, c), (c * c - a * a, c * c)], f"{_f(f'{chr(92)}cos 2{THETA} = {rule}')}, and that's {_f(_frac(top, c * c))}.")


def _id_double_sine(rng: Rng) -> Made:
    (a, b, c), quarter = rng.pick(TRIPLES), rng.int(0, 3)
    if rng.int(0, 1):
        a, b = b, a
    a, b = (-a if quarter >= 2 else a), (-b if quarter in (1, 2) else b)
    return _fraction_answer(f"The angle ends in the {QUADRANTS[quarter]} quadrant. What is {_f(f'{chr(92)}sin 2{THETA}')}?", f"\\sin {THETA} = {_frac(a, c)}", 2 * a * b, c * c, [(-2 * a * b, c * c), (2 * a, c), (a * b, c * c)],
                            f"There, {_f(f'{chr(92)}cos {THETA} = {_frac(b, c)}')}, and {_f(f'{chr(92)}sin 2{THETA} = 2{chr(92)}sin {THETA} {chr(92)}cos {THETA}')}.")


def _id_one(rng: Rng) -> Made:
    k, n, sine = rng.int(1, 6), rng.int(1, 6), rng.int(0, 1) == 1
    x, twice = f"{_in_front(n)}x", f"{2 * n}x"
    if sine:
        tex, name, why = f"{2 * k}\\sin {x} \\cos {x}", "sin", f"{_f(f'2{chr(92)}sin a {chr(92)}cos a = {chr(92)}sin 2a')}"
    else:
        tex, name, why = f"{_in_front(k)}\\cos^2 {x} - {_in_front(k)}\\sin^2 {x}", "cos", f"{_f(f'{chr(92)}cos^2 a - {chr(92)}sin^2 a = {chr(92)}cos 2a')}"
    near = [_wave_of(2 * k, name, x), _wave_of(2 * k, name, twice), _wave_of(k, "cos" if sine else "sin", twice)]
    return _math("Write this as one function.", tex, *_wave_of(k, name, twice), [w[0] for w in near], f"{why}, and the angle doubles.", "joined")


def _id_square(rng: Rng) -> Made:
    k, n, name = rng.int(1, 6), rng.int(1, 6), _wave_name(rng)
    x, twice = f"{_in_front(n)}x", f"{2 * n}x"
    sign, other = ("-", "+") if name == "sin" else ("+", "-")
    right, wrong, slow = f"{k} {sign} {_in_front(k)}\\cos {twice}", f"{k} {other} {_in_front(k)}\\cos {twice}", f"{k} {sign} {_in_front(k)}\\cos {x}"
    return _math("Write this without a square.", f"{2 * k}\\{name}^2 {x}", right, f"{k} {sign} {_in_front(k)}cos({twice})", [wrong, slow, f"{k} {sign} {_in_front(k)}\\sin {twice}"],
                 f"{_f(f'2{chr(92)}{name}^2 a = 1 {sign} {chr(92)}cos 2a')}, and the angle doubles.", "split")


def _id_product(rng: Rng) -> Made:
    a, b, which = rng.int(4, 9), rng.int(1, 3), rng.int(0, 2)
    y, low, high = f"{_in_front(b)}x", f"{_in_front(a - b)}x", f"{a + b}x"
    first, second, name, sign = (("sin", "cos", "sin", "+"), ("cos", "cos", "cos", "+"), ("sin", "sin", "cos", "-"))[which]

    def total(one: str, mark: str, left: str, right: str) -> str:
        return f"\\{one} {left} {mark} \\{one} {right}"

    return _math("Write this product as a sum or a difference.", f"2\\{first} {a}x \\{second} {y}", total(name, sign, low, high), f"{name}({low}) {sign} {name}({high})",
                 [total("cos" if name == "sin" else "sin", sign, low, high), total(name, "-" if sign == "+" else "+", low, high), total(name, sign, y, f"{a}x")],
                 f"Its two waves have the difference and the sum of the angles, {_f(low)} and {_f(high)}.", "split")


def _id_tangent(rng: Rng) -> Made:
    plus = rng.int(0, 1) == 1
    a, b = rng.pick(((2, 3), (2, 5), (3, 4), (3, 5), (4, 2), (4, 5), (5, 2), (5, 3), (6, 2), (6, 5), (7, 2), (7, 3)))
    top, below = (a + b, 1 - a * b) if plus else (a - b, 1 + a * b)
    sign, turned = ("+", "-") if plus else ("-", "+")
    return _fraction_answer(f"What is {_f(f'{chr(92)}tan(a {sign} b)')}?", f"\\tan a = {a}, \\quad \\tan b = {b}", top, below, [(top, 1), (-top, below), (top, 2 - below)], f"{_f(f'{chr(92)}frac{{{a} {sign} {b}}}{{1 {turned} {a} {DOT} {b}}}')}")


def _id_height(rng: Rng) -> Made:
    (a, b, c), k, asked = rng.pick(TRIPLES), _nonzero(rng, -9, 9), rng.int(0, 2)
    if rng.int(0, 1):
        a, b = b, a
    values = (c, k + c, k - c)
    word, sign = ("amplitude", "highest value", "lowest value")[asked], rng.pick(("+", "-"))
    return _whole(f"What's the {word} of this function?", f"y = {a}\\sin x {sign} {b}\\cos x{_plus_end(k)}", values[asked], [(a + b, k + a + b, k - a - b)[asked], *(v for v in (*values, k) if v != values[asked])],
                  f"The two make one wave with the amplitude {_f(f'{ROOT}{{{a}^2 + {b}^2}} = {c}')}" + (f", around the height {k}." if asked else "."))


def _id_beats(rng: Rng) -> Made:
    low, step = rng.int(110, 880), rng.int(2, 12)
    return _whole("Two tones with these frequencies sound together. How many beats do you hear per second?", f"{low} \\text{{ Hz}}, \\quad {low + step} \\text{{ Hz}}", step, [2 * step, 2 * low + step, step + 2],
                  f"The number of beats is the difference: {_f(f'{low + step} - {low} = {step}')}.")


TURN = "0 \\le x < 2\\pi"
OR = " \\text{ or } "
FOUND_BY = {"sin": "Equal heights are at an angle and at half a turn minus the angle.", "cos": "Equal cosines are at an angle and at the same angle with a minus.",
            "tan": "The tangent has the same value half a turn later."}


def _size_at(name: str, d: int) -> tuple[str, str]:
    """The sine, cosine or tangent of an angle in degrees, as TeX and as somebody types it."""
    if name == "tan":
        return _with_sign(TANGENTS[REFERENCES.index(_reference(d))], d % 180 > 90)
    return _sine_at(d if name == "sin" else d + 90)


def _both(name: str, d: int) -> list[int]:
    """The angles in one turn, in degrees, with the same value as this one."""
    return sorted({d % 360, {"sin": 180 - d, "cos": -d, "tan": d + 180}[name] % 360})


def _angle(d: int) -> tuple[str, str]:
    return (_in_radians(d), _typed_radians(d)) if d else ("0", "0")


def _angles_as_x(found: list[int]) -> tuple[str, str]:
    """``x = pi/6 or x = 5pi/6``, from angles in degrees."""
    rows = [_angle(d) for d in sorted(found)]
    return OR.join(f"x = {tex}" for tex, _ in rows), " or ".join(f"x = {line}" for _, line in rows)


def _in_one_turn(tex: str, found: list[int], wrong: list[list[int]], why: str) -> Made:
    ask = f"Solve this equation for {_f(TURN)}. Give all solutions, as x = ... or x = ..."
    return _math(ask, tex, *_angles_as_x(found), [_angles_as_x(w)[0] for w in wrong if sorted(set(w)) != sorted(found)], why)


def _others(name: str, found: list[int]) -> list[list[int]]:
    """Wrong answers: half of the solutions, the pairs that belong to another function, and all of them turned."""
    first = found[0] or 180
    return [_both({"sin": "cos", "cos": "tan", "tan": "sin"}[name], first), _both({"sin": "tan", "cos": "sin", "tan": "cos"}[name], first), found[:1], [(d + 180) % 360 for d in found], [(d + 90) % 360 for d in found]]


def _te_inverse(rng: Rng) -> Made:
    name = rng.pick(("sin", "cos", "tan"))
    d = rng.pick({"sin": (-90, -60, -45, -30, 30, 45, 60, 90), "cos": (30, 45, 60, 90, 120, 135, 150, 180), "tan": (-60, -45, -30, 30, 45, 60)}[name])
    ends = {"sin": (-90, 90), "cos": (0, 180), "tan": (-90, 90)}[name]
    why = f"It's the angle {'between' if name == 'tan' else 'from'} {_f(_angle(ends[0])[0])} {'and' if name == 'tan' else 'to'} {_f(_angle(ends[1])[0])} with this value."
    return _math("What is the exact value in radians?", f"\\{name}^{{-1}}\\left({_size_at(name, d)[0]}\\right)", *_angle(d), [_angle(w)[0] for w in (-d, 180 - d, 90 - d, d + 180, d + 90) if w != d], why, "simplest")


def _te_back(rng: Rng) -> Made:
    name = rng.pick(("sin", "cos", "tan"))
    d = 5 * rng.int(*{"sin": (20, 53), "cos": (37, 71), "tan": (19, 53)}[name])
    right = {"sin": 180 - d, "cos": 360 - d, "tan": d - 180}[name]
    ends = "0° to 180°" if name == "cos" else "-90° to 90°"
    return _degrees(f"What is {_f(f'{chr(92)}{name}^{{-1}}({chr(92)}{name} {d}^{chr(92)}circ)')}?", right, [w for w in (d, -right, d - 90, 90 - right, 360 - d) if w != right],
                    f"The answer has to be in the range from {ends}, and {right}° has the same {dict(sin='sine', cos='cosine', tan='tangent')[name]} as {d}°.")


def _te_triangle(rng: Rng) -> Made:
    (a, b, c), given, step = rng.pick(TRIPLES), rng.int(0, 2), rng.int(1, 2)
    if rng.int(0, 1):
        a, b = b, a
    names, sizes = ("sin", "cos", "tan"), ((a, c), (b, c), (a, b))
    asked = (given + step) % 3
    n, d = sizes[asked]
    rest = sizes[3 - given - asked]
    return _fraction_answer("What is the exact value?", f"\\{names[asked]}\\left(\\{names[given]}^{{-1}}{_frac(*sizes[given])}\\right)", n, d, [rest, sizes[given], (d, n), (b, a)],
                            f"Draw a right triangle with this {('sine', 'cosine', 'tangent')[given]}. Its sides are {min(a, b)}, {max(a, b)} and {c}.")


def _te_turn(rng: Rng) -> Made:
    name, d = rng.pick(("sin", "cos", "tan")), rng.pick(SLANTED)
    found = _both(name, d)
    return _in_one_turn(f"\\{name} x = {_size_at(name, d)[0]}", found, _others(name, found), FOUND_BY[name])


def _te_all(rng: Rng) -> Made:
    name = rng.pick(("sin", "cos", "tan"))
    d = rng.pick((-60, -45, -30, 30, 45, 60) if name != "cos" else (30, 45, 60, 120, 135, 150))
    full, half = f"2{PI_TEX} n", f"{PI_TEX} n"

    def lines(angles: tuple[int, ...], step: str) -> tuple[str, str]:
        rows = [_angle(a) for a in angles]
        return OR.join(f"x = {tex} + {step}" for tex, _ in rows), " or ".join(f"x = {line} + {'2pi*n' if step == full else 'pi*n'}" for _, line in rows)

    right = {"sin": ((d, 180 - d), full), "cos": ((d, -d), full), "tan": ((d,), half)}[name]
    near = [((d,), full), ((d, 180 - d), half), ((d, d + (90 if name == "tan" else 180)), full), ((d, -d) if name == "sin" else (d, 180 - d), full)]
    return _math(f"Give all solutions, with {_f('n')} for any whole number.", f"\\{name} x = {_size_at(name, d)[0]}", *lines(*right), [lines(*w)[0] for w in near if w != right],
                 f"{FOUND_BY[name]} {'Half' if name == 'tan' else 'Full'} turns lead to all the others.")


def _te_count(rng: Rng) -> Made:
    b, name, below = rng.int(1, 6), _wave_name(rng), rng.int(2, 7)
    top = rng.int(1, 2 * below) * rng.pick((1, -1))
    n, d = _lowest(top, below)
    each = 0 if abs(n) > d else 1 if abs(n) == d else 2
    why = ("No sine or cosine is that far from 0.", f"The wave has {b} period{'s' if b > 1 else ''} in this stretch, and it's there once in each.",
           f"The wave has {b} period{'s' if b > 1 else ''} in this stretch, and it's there twice in each.")[each]
    return _whole(f"How many solutions does this equation have for {_f(TURN)}?", f"\\{name} {_in_front(b)}x = {_frac(n, d)}", each * b, [v for v in (2 * b, b, 0, 2, 4 * b, 2 * b + 1) if v != each * b], why)


def _te_linear(rng: Rng) -> Made:
    name, m, k = rng.pick(("sin", "cos", "tan")), rng.int(1, 5), _nonzero(rng, -9, 9)
    d = rng.pick({"sin": (30, 210), "cos": (60, 120), "tan": (45, 135)}[name])
    a = m if name == "tan" else 2 * m
    size = _size_at(name, d)[0]
    end = k + (-m if size[0] == "-" else m)
    found = _both(name, d)
    return _in_one_turn(f"{_in_front(a)}\\{name} x{_plus_end(k)} = {end}", found, _others(name, found), f"Get the {dict(sin='sine', cos='cosine', tan='tangent')[name]} alone first: {_f(f'{chr(92)}{name} x = {size}')}. {FOUND_BY[name]}")


def _te_quadratic(rng: Rng) -> Made:
    name, s, t, k = _wave_name(rng), rng.pick((1, -1)), rng.pick((1, -1)), rng.int(1, 3)

    def roots(half: int, whole: int) -> list[int]:
        small, large = (30 if half > 0 else 210, 90 if whole > 0 else 270) if name == "sin" else (60 if half > 0 else 120, 0 if whole > 0 else 180)
        return sorted({*_both(name, small), *_both(name, large)})

    middle = -k * (2 * t + s)
    front = "" if abs(middle) == 1 else abs(middle)
    tex = f"{2 * k}\\{name}^2 x {'+' if middle > 0 else '-'} {front}\\{name} x{_plus_end(k * s * t)} = 0"
    first, second = _f(f"\\{name} x = {_frac(s, 2)}"), _f(f"\\{name} x = {t}")
    return _in_one_turn(tex, roots(s, t), [roots(-s, t), roots(s, -t), roots(-s, -t), roots(s, t)[:2]], f"It's a quadratic equation in {_f(f'{chr(92)}{name} x')}. Factor it, and you get {first} or {second}.")


def _te_tangent(rng: Rng) -> Made:
    d, k = rng.pick((30, 45, 60, 120, 135, 150)), rng.int(1, 9)
    left, right = (k, f"{_in_front(k)}\\sqrt{{3}}") if _reference(d) != 45 else (k, _in_front(k))
    first, second = f"{_in_front(left)}\\sin x", f"{right}\\cos x"
    if _reference(d) == 30:
        first, second = f"{right}\\sin x", f"{_in_front(left)}\\cos x"
    found, size = _both("tan", d), _size_at("tan", d)[0]
    return _in_one_turn(f"{first} = {'-' if d > 90 else ''}{second}", found, _others("tan", found), f"Divide by {_f(f'{chr(92)}cos x')}, which isn't 0 here: {_f(f'{chr(92)}tan x = {size}')}.")


def _te_double(rng: Rng) -> Made:
    name, d, k = _wave_name(rng), rng.pick((30, 45, 60)), rng.int(1, 4)
    minus = rng.int(0, 1) == 1
    other = "cos" if name == "sin" else "sin"
    angle = d if name == "sin" else 90 - d
    angle = (180 + angle if name == "sin" else 180 - angle) if minus else angle
    size = {30: _in_front(k), 45: f"{_in_front(k)}\\sqrt{{2}}", 60: f"{_in_front(k)}\\sqrt{{3}}"}[d]
    always = [90, 270] if name == "sin" else [0, 180]
    tex = f"{_in_front(k)}\\sin 2x = {'-' if minus else ''}{size}\\{other} x"
    found = sorted({*always, *_both(name, angle)})
    factor, second = _f(f"\\{other} x"), _f(f"\\{name} x = {_size_at(name, angle)[0]}")
    return _in_one_turn(tex, found, [_both(name, angle), sorted({*always, *_both(name, angle + 180)}), sorted({*always, *_both(other, angle)}), always],
                        f"{_f(f'{chr(92)}sin 2x = 2{chr(92)}sin x {chr(92)}cos x')}. Factor out {factor}: it's 0, or {second}.")


def _te_reach(rng: Rng) -> Made:
    (a, b, c), k, sign = rng.pick(TRIPLES), rng.int(1, 3), rng.pick(("+", "-"))
    if rng.int(0, 1):
        a, b = b, a
    a, b, c = a * k, b * k, c * k
    return _whole(f"What's the largest {_f('c')} for which this equation has a solution?", f"{a}\\sin x {sign} {b}\\cos x = c", c, [a + b, max(a, b), abs(a - b)], f"The left side is one wave, and its amplitude is {_f(f'{ROOT}{{{a}^2 + {b}^2}} = {c}')}.")


def _te_above(rng: Rng) -> Made:
    d, name, minus = rng.pick((30, 45, 60)), _wave_name(rng), rng.int(0, 1) == 1
    ends = {("sin", False): (d, 180 - d), ("sin", True): (180 + d, 360 - d), ("cos", False): (d, 360 - d), ("cos", True): (180 - d, 180 + d)}
    size = _size_at("sin", d)[0] if name == "sin" else _size_at("cos", d)[0]
    sign = ">" if name == "sin" and not minus else "<"

    def stretch(pair: tuple[int, int]) -> tuple[str, str]:
        (one, first), (two, second) = map(_angle, pair)
        return f"{one} < x < {two}", f"{first} < x < {second}"

    right = ends[name, minus]
    return _math(f"Solve this for {_f(TURN)}. Write it as ... < x < ...", f"\\{name} x {sign} {'-' if minus else ''}{size}", *stretch(right), [stretch(p)[0] for p in (*ends.values(), (0, d)) if p != right],
                 f"The two sides are equal at {_f(_angle(right[0])[0])} and {_f(_angle(right[1])[0])}. Between them, the wave is {'above' if sign == '>' else 'below'} the line.")


def _te_time(rng: Rng) -> Made:
    period, a, which = rng.pick((6, 12, 24)), 2 * rng.int(1, 4), rng.int(0, 2)
    middle = a + rng.int(1, 9)
    level, hours = middle + (a // 2, 0, -a // 2)[which], (period // 3, period // 2, 2 * period // 3)[which]
    return _whole(f"The water is d meters deep after t hours. For how many hours in a row is it deeper than {level} meters?", f"d = {a}\\cos\\left({_of_pi(2, period)}t\\right) + {middle}", hours,
                  [v for v in (period // 3, period // 2, 2 * period // 3, period // 6, period) if v != hours],
                  f"The cosine has to be larger than {_f(_frac((1, 0, -1)[which], 2) if which != 1 else '0')}. That's from {_f(_angle(-(60, 90, 120)[which])[0])} to {_f(_angle((60, 90, 120)[which])[0])}, so for {('a third', 'half', 'two thirds')[which]} of the period of {period} hours.")


def _at(p: tuple[int, int]) -> str:
    return _f(f"({p[0]}, {p[1]})")


def _without(values: Iterable, right) -> list:
    """The different values that aren't the right one."""
    return [w for w in dict.fromkeys(values) if w != right]


def _some_vector(rng: Rng, most: int) -> tuple[int, int]:
    """A vector that is on neither axis."""
    return _nonzero(rng, -most, most), _nonzero(rng, -most, most)


def _vec_between(rng: Rng) -> Made:
    (a, b), (c, d) = _some_vector(rng, 9), _some_vector(rng, 9)
    return _point(f"Which vector leads from {_at((a, b))} to {_at((c, d))}?", (c - a, d - b), [(a - c, b - d), (a + c, b + d), (d - b, c - a)], f"End minus start: {_f(f'{c} - {_signed(a)} = {c - a}')} and {_f(f'{d} - {_signed(b)} = {d - b}')}.")


def _vec_length(rng: Rng) -> Made:
    a, b, c = _triple(rng, 60)
    p, q = (a if rng.int(0, 1) else -a), (b if rng.int(0, 1) else -b)
    return _length(f"How long is the vector {_at((p, q))}?", c, _without((a + b, abs(a - b), c * c), c), f"By the theorem of Pythagoras, {_f(f'{ROOT}{{{a}^2 + {b}^2}} = {ROOT}{{{c * c}}} = {c}')}.")


def _vec_mix(rng: Rng) -> Made:
    (a, b), (c, d), k, m = _some_vector(rng, 6), _some_vector(rng, 6), rng.int(2, 4), rng.pick((1, -1, 2, -2, 3, -3))
    sign, times = "-" if m < 0 else "+", "" if abs(m) == 1 else f"{abs(m)} {DOT} "
    line = f"{k} {DOT} ({a}, {b}) {sign} {times}({c}, {d})"
    return _point(f"What is {_f(line)}?", (k * a + m * c, k * b + m * d), [(k * a - m * c, k * b - m * d), (k * a + m * c, b + d), (k * (a + c), k * (b + d))],
                  f"First stretch both: {_at((k * a, k * b))} and {_at((abs(m) * c, abs(m) * d))}. Then {'subtract' if m < 0 else 'add'} part by part.")


def _vec_dot(rng: Rng) -> Made:
    (a, b), (c, d) = _some_vector(rng, 9), _some_vector(rng, 9)
    return _whole("Work out the dot product.", f"({a}, {b}) {DOT} ({c}, {d})", a * c + b * d, [a * c - b * d, a * d + b * c, (a + b) * (c + d)],
                  f"First times first plus second times second: {_f(f'{a * c} {chr(43) if b * d > 0 else chr(45)} {abs(b * d)} = {a * c + b * d}')}.")


def _vec_right(rng: Rng) -> Made:
    (c, d), t = _some_vector(rng, 7), rng.int(1, 4)
    a, k = d * t, -c * t
    return _length(f"For which {_f('k')} are the vectors {_f(f'({a}, k)')} and {_at((c, d))} perpendicular?", k, _without((-k, a, -a, c), k),
                   f"The dot product has to be 0: {_f(f'{a * c} {chr(43) if d > 0 else chr(45)} {_in_front(abs(d))}k = 0')}.")


def _vec_angle(rng: Rng) -> Made:
    angle, half = rng.pick(((60, 1), (120, -1), (90, 0), (0, 2), (180, -2)))
    p, q = 2 * rng.int(1, 6), rng.int(2, 9)
    p, q = (q, p) if rng.int(0, 1) else (p, q)
    dot = p * q * half // 2
    value = f"\\cos {angle}^\\circ = {_frac(half, 2)}"
    if rng.int(0, 1):
        return _length(f"Two vectors have the lengths {p} and {q}, and the angle between them is {angle}°. What is their dot product?", dot, _without((p * q, -dot, p + q, 0, 2 * dot), dot),
                       f"Both lengths times the cosine of the angle, and {_f(value)}.")
    return _degrees(f"Two vectors have the lengths {p} and {q}, and their dot product is {dot}. How large is the angle between them?", angle, _without((60, 120, 90, 30, 150, 45), angle),
                    f"The cosine is {_f(f'{_over(dot, p * q)} = {_frac(half, 2)}')}, the dot product divided by both lengths.")


#: Twice the cosine and twice the sine of an angle: a sign, and the number below the root.
DIRECTIONS = {30: (3, 1), 45: (2, 2), 60: (1, 3), 120: (-1, 3), 135: (-2, 2), 150: (-3, 1), 210: (-3, -1), 225: (-2, -2), 240: (-1, -3), 300: (1, -3), 315: (2, -2), 330: (3, -1)}


def _rooted(k: int, r: int, *, typed: bool = False) -> str:
    """k times the root of the size of r, with the sign of r."""
    size = str(k) if abs(r) == 1 else f"{_in_front(k)}sqrt({abs(r)})" if typed else f"{_in_front(k)}{ROOT}{{{abs(r)}}}"
    return f"-{size}" if r < 0 else size


def _vec_parts(rng: Rng) -> Made:
    k, angle = rng.int(1, 6), rng.pick(tuple(DIRECTIONS))
    x, y = DIRECTIONS[angle]
    pair = lambda p, q, **how: f"({_rooted(k, p, **how)}, {_rooted(k, q, **how)})"  # noqa: E731
    near = dict.fromkeys(_f(pair(*w)) for w in ((y, x), (-x, y), (x, -y), (-x, -y), (-y, -x)))
    right = _f(pair(x, y))
    return {"prompt": f"What are the rectangular coordinates of the polar point {_f(f'({2 * k}, {angle}^{chr(92)}circ)')}? Give exact values, as (x, y).", "right": right, "accept": [pair(x, y, typed=True)], "match": "math", "form": "simplest",
            "wrong": _without(near, right), "why": f"Across, it's {_f(f'{2 * k}{chr(92)}cos {angle}^{chr(92)}circ')}, and up, it's {_f(f'{2 * k}{chr(92)}sin {angle}^{chr(92)}circ')}."}


def _vec_direction(rng: Rng) -> Made:
    k, angle = rng.int(1, 9), rng.pick(tuple(DIRECTIONS))
    x, y = DIRECTIONS[angle]
    x, y = (x // 2, y // 2) if abs(x) == 2 else (x, y)
    first = {1: 45, 3: 60, 0: 30}[abs(y) // abs(x)] * (1 if x * y > 0 else -1)
    said = f"The inverse tangent gives {first}°. "
    why = said + ("The point is to the left, so add 180°." if x < 0 else "A full turn more is the same direction." if y < 0 else "The point is to the right and up, so that's it.")
    return _degrees(f"Which direction does the vector {_f(f'({_rooted(k, x)}, {_rooted(k, y)})')} have, from 0° to 360°?", angle, _without(((angle + 180) % 360, 360 - angle, (540 - angle) % 360, (angle + 90) % 360), angle), why)


def _vec_names(rng: Rng) -> Made:
    r, angle = rng.int(2, 9), 10 * rng.int(1, 35)
    if rng.int(0, 1):
        right = (angle + 180) % 360
        return _degrees(f"The polar point {_f(f'(-{r}, {angle}^{chr(92)}circ)')} has another name with the distance {r}. Which angle from 0° up to 360° does it have?", right, _without((angle, 360 - angle, (540 - angle) % 360, (right + 90) % 360), right),
                        "A negative distance goes backwards, and that's half a turn more or less.")
    turns = rng.int(1, 3)
    far = angle + 360 * turns if rng.int(0, 1) else angle - 360 * turns
    return _degrees(f"The polar point {_f(f'({r}, {far}^{chr(92)}circ)')} has another name with the distance {r}. Which angle from 0° up to 360° does it have?", angle, _without((360 - angle, (angle + 180) % 360, (540 - angle) % 360, (angle + 90) % 360), angle),
                    "Add or take away full turns until the angle is in one turn.")


def _vec_curve(rng: Rng) -> Made:
    a, n, which, name = rng.int(2, 9), rng.int(2, 9), rng.int(0, 2), rng.pick(("sin", "cos"))
    if which == 0:
        count = n if n % 2 else 2 * n
        return _length(f"How many petals does the rose {_f(f'r = {a}{chr(92)}{name} {n}{chr(92)}theta')} have?", count, _without((n, 2 * n, a, n + 2), count),
                       f"{n} is odd, so every petal is drawn twice, and there are {n}." if n % 2 else f"{n} is even, so there are twice as many, {2 * n}.")
    if which == 1:
        return _length(f"What is the radius of the circle {_f(f'r = {2 * a}{chr(92)}{name} {chr(92)}theta')}?", a, [2 * a, 4 * a, a * a + 1], f"The curve goes through the origin, and {2 * a} is its diameter.")
    big = a + n
    return _length(f"What is the greatest distance of the curve {_f(f'r = {big} + {n}{chr(92)}{name} {chr(92)}theta')} from the center?", big + n, _without((a, big, n, big * n), big + n), f"The {'sine' if name == 'sin' else 'cosine'} is at most 1, so it's {_f(f'{big} + {n}')}.")


def _vec_turns(rng: Rng) -> Made:
    a, b, which = 5 * rng.int(2, 70), 5 * rng.int(2, 70), rng.int(0, 2)
    n = rng.int(3, 9)
    tex, full, why = (("zw", a + b, "When you multiply, the angles add up"), (f"{FRAC}{{z}}{{w}}", a - b, "When you divide, the angles are subtracted"), (f"z^{n}", n * a, f"Each of the {n} factors adds the angle once"))[which]
    given = f"{_f('z')} has the angle {a}°." if which == 2 else f"{_f('z')} has the angle {a}°, and {_f('w')} has the angle {b}°."
    right = full % 360
    return _degrees(f"{given} Which angle from 0° up to 360° does {_f(tex)} have?", right, _without(((a + b) % 360, (a - b) % 360, (full + 180) % 360, (360 - right) % 360, (full + 90) % 360), right),
                    f"{why}: {full}°." + ("" if full == right else f" That's the same direction as {right}°."))


def _vec_power(rng: Rng) -> Made:
    k, p, q, n = rng.int(1, 2), rng.pick((1, -1)), rng.pick((1, -1)), rng.int(3, 10)
    n = min(n, 6) if k == 2 else n
    a, b = k * p, k * q
    x, y = 1, 0
    for _ in range(n):
        x, y = x * a - y * b, x * b + y * a
    angle = {(1, 1): 45, (-1, 1): 135, (-1, -1): 225, (1, -1): 315}[(p, q)]
    size = f"{_in_front(k)}{ROOT}{{2}}"
    made = _complex("Work this out with the size and the angle. Answer as a + bi.", f"({_z(a, b)})^{{{n}}}", x, y, [(-x, -y), (y, x) if abs(x) != abs(y) else (x, -y), (a ** n, b ** n)],
                    f"The size is {_f(f'({size})^{{{n}}}')}, and the angle is {_f(f'{n} {DOT} {angle}^{chr(92)}circ')}, the same direction as {n * angle % 360}°.")
    return {**made, "form": "simplest"}


def _vec_roots(rng: Rng) -> Made:
    p, q = rng.int(1, 6), _nonzero(rng, -6, 6)
    if rng.int(0, 1):
        both = lambda a, b: f"z = {_z(a, b)} \\text{{ or }} z = {_z(-a, -b)}"  # noqa: E731
        return _math("Solve the equation. Write both solutions, as z = ... or z = ...", f"z^2 = {_z(p * p - q * q, 2 * p * q)}", both(p, q), f"z = {_z(p, q)} or z = {_z(-p, -q)}", [both(p, -q), *([both(q, p)] if abs(q) != p else []), both(p + 1, q), both(p, q + 1)],
                     f"{_f(f'({_z(p, q)})^2 = {_z(p * p - q * q, 2 * p * q)}')}, and the other solution lies on the opposite side of 0.")
    n, k = rng.int(3, 12), rng.int(2, 99)
    while 360 % n:
        n -= 1
    return _degrees(f"All solutions of {_f(f'z^{{{n}}} = {k}')} lie on a circle. By which angle are neighbors apart?", 360 // n, _without((180 // n, 720 // n, n, 90), 360 // n), f"There are {n} solutions, evenly spread: {_f(f'360 {OVER} {n} = {360 // n}')}.")


def _tail(k: int, what: str) -> str:
    """A term further along in a sum: ``+ 3x``, ``- x``, or nothing for 0."""
    return "" if k == 0 else f" {'-' if k < 0 else '+'} {_in_front(abs(k)) if what else abs(k)}{what}"


def _over_squares(under_x: int, under_y: int, minus: str = "") -> str:
    """The standard form around the origin. ``minus`` names the letter that is subtracted."""
    x, y = f"\\frac{{x^2}}{{{under_x}}}", f"\\frac{{y^2}}{{{under_y}}}"
    return {"": f"{x} + {y} = 1", "y": f"{x} - {y} = 1", "x": f"{y} - {x} = 1"}[minus]


def _conic_circle(rng: Rng) -> tuple[int, int, int, str]:
    """Center, radius and equation of a circle, multiplied out."""
    h, k, r = _nonzero(rng, -8, 8), _nonzero(rng, -8, 8), rng.int(2, 9)
    return h, k, r, f"x^2 + y^2{_tail(-2 * h, 'x')}{_tail(-2 * k, 'y')} = {r * r - h * h - k * k}"


def _conic_center(rng: Rng) -> Made:
    h, k, r, tex = _conic_circle(rng)
    squares = f"(x{_tail(-h, '')})^2 + (y{_tail(-k, '')})^2 = {r * r}"
    why = f"Complete both squares: {_f(squares)}."
    return _point(f"What is the center of the circle {_f(tex)}?", (h, k), [(-h, -k), (h, -k), (2 * h, 2 * k)], why)


def _conic_radius(rng: Rng) -> Made:
    h, k, r, tex = _conic_circle(rng)
    why = f"Complete both squares. The right side becomes {_f(f'{r * r - h * h - k * k} + {h * h} + {k * k} = {r * r}')}, and that's the square of the radius."
    return _whole("What is the radius of this circle?", tex, r, _without([r * r, 2 * r, abs(h) + abs(k)], r), why)


def _conic_focus(rng: Rng) -> Made:
    p, side = _nonzero(rng, -9, 9), rng.int(0, 1)
    tex = f"y^2 = {4 * p}x" if side else f"x^2 = {4 * p}y"
    where = ("to the left" if p < 0 else "to the right") if side else ("downward" if p < 0 else "upward")
    put = lambda n: (n, 0) if side else (0, n)  # noqa: E731
    why = f"{_f(f'4p = {4 * p}')}, so {_f(f'p = {p}')}, and the parabola opens {where}."
    return _point(f"What is the focus of the parabola {_f(tex)}?", put(p), [put(-p), put(4 * p), (0, p) if side else (p, 0)], why)


def _conic_directrix(rng: Rng) -> Made:
    h, k, p = _nonzero(rng, -7, 7), _nonzero(rng, -7, 7), _nonzero(rng, -6, 6)
    letter, other, along, across = ("x", "y", h, k) if rng.int(0, 1) else ("y", "x", k, h)
    tex = f"({other}{_tail(-across, '')})^2 = {4 * p}({letter}{_tail(-along, '')})"
    wrong = [f"{letter} = {along + p}", f"{letter} = {along}", f"{letter} = {across - p}", f"{letter} = {along - 4 * p}", f"{letter} = {-along - p}"]
    right = f"{letter} = {along - p}"
    why = f"The vertex has {_f(f'{letter} = {along}')}, and {_f(f'p = {p}')}. The directrix is on the other side of the vertex than the focus."
    return _math("What is the directrix of this parabola? Answer with an equation.", tex, right, right, _without(wrong, right), why)


def _conic_axis(rng: Rng) -> Made:
    a, b = rng.int(3, 15), rng.int(2, 14)
    if b >= a:
        b += 1
    long, short = max(a, b), min(a, b)
    why = f"The larger number is {_f(f'{long * long} = {long}^2')}. From the center to a vertex, it's {long}, and the axis is twice as long."
    return _whole("How long is the long axis of this ellipse?", _over_squares(a * a, b * b), 2 * long, _without([long, 2 * short, long * long], 2 * long), why)


def _conic_ellipse_focus(rng: Rng) -> Made:
    b, c, a = _triple(rng, 41)
    under = (b * b, a * a) if rng.int(0, 1) else (a * a, b * b)
    why = f"{_f(f'c^2 = {a * a} - {b * b} = {c * c}')}."
    return _whole("How far is each focus of this ellipse from the center?", _over_squares(*under), c, _without([b, a - b, a], c), why)


def _conic_flatness(rng: Rng) -> Made:
    b, c, a = _triple(rng, 41)
    under = (b * b, a * a) if rng.int(0, 1) else (a * a, b * b)
    why = f"{_f(f'a = {a}')} and {_f(f'c = {ROOT}{{{a * a} - {b * b}}} = {c}')}. The eccentricity is {_f(f'{FRAC}{{c}}{{a}}')}."
    return _fraction_answer("What is the eccentricity of this ellipse?", _over_squares(*under), c, a, [(b, a), (b, c), (a, c)], why)


def _conic_branch_focus(rng: Rng) -> Made:
    a, b, c = _triple(rng, 41)
    up = rng.int(0, 1)
    tex = _over_squares(b * b, a * a, "x") if up else _over_squares(a * a, b * b, "y")
    put = lambda n: (0, n) if up else (n, 0)  # noqa: E731
    letter, ways = ("y", "up and down") if up else ("x", "to the left and to the right")
    why = f"It opens {ways}, because {_f(f'{letter}^2')} has the plus. {_f(f'c^2 = {a * a} + {b * b} = {c * c}')}."
    return _point(f"What is the focus with positive {_f(letter)} of the hyperbola {_f(tex)}?", put(c), [(c, 0) if up else (0, c), put(a), put(a + b)], why)


def _conic_slope(rng: Rng) -> Made:
    a, b = rng.int(2, 12), rng.int(2, 11)
    if b >= a:
        b += 1
    tex = _over_squares(a * a, b * b, "x" if rng.int(0, 1) else "y")
    why = f"The asymptotes are the diagonals of the box that goes {a} to each side and {b} up and down."
    return _fraction_answer("What is the slope of the rising asymptote of this hyperbola?", tex, b, a, [(a, b), (b * b, a * a), (a * a, b * b)], why)


def _conic_kind(rng: Rng) -> Made:
    which = rng.int(0, 3)
    a, c, d, n = rng.int(2, 9), rng.int(2, 8), _nonzero(rng, -9, 9), rng.int(1, 60)
    if c >= a:
        c += 1
    across = _tail(d, "x")
    end = [f" - {a}y^2", f" - {c}y^2", f" + {c}y^2", f" + {c}y"][which]
    names = ["A circle", "An ellipse", "A hyperbola", "A parabola"]
    why = [
        "With all terms on one side, both squares have the same number in front.",
        "With all terms on one side, both squares have the same sign, but different numbers in front.",
        "With all terms on one side, the squares have opposite signs.",
        "Only one letter is squared.",
    ][which]
    return {"prompt": f"Which curve does this equation draw?\n\n{_f(f'{a}x^2{across} = {n}{end}')}", "right": names[which],
            "wrong": [name for name in names if name != names[which]], "why": why}


def _conic_dish(rng: Rng) -> Made:
    d, m = rng.int(2, 9), rng.int(2, 5)
    p, half = d * m * m, 2 * d * m
    why = f"The point {_f(f'({half}, {d})')} lies on {_f('x^2 = 4py')}: {_f(f'{half * half} = 4p {DOT} {d}')}."
    return _length(f"A dish is {2 * half} cm wide and {d} cm deep. How far from its vertex is its focus, in centimeters?", p, _without([4 * p, half, 2 * p, d], p), why)


def _conic_near(rng: Rng) -> Made:
    m, n, near = rng.int(2, 12), rng.int(1, 9), rng.int(0, 1)
    right = m * (10 - n) if near else m * (10 + n)
    way = "nearest" if near else "farthest"
    sign = "-" if near else "+"
    why = f"Half of the long axis is {10 * m}, and {_f(f'{10 * m} {DOT} (1 {sign} 0.{n}) = {right}')}."
    return _length(f"The long axis of an orbit is {20 * m} units long, and its eccentricity is 0.{n}. How far from the sun is its {way} point?", right,
                   _without([m * (10 + n) if near else m * (10 - n), 10 * m, 2 * right, m * n], right), why)


def _conic_meet(rng: Rng) -> Made:
    a, b, c = _triple(rng, 41)
    tex = f"y = x{_tail(b - a, '')}"
    why = f"Put the line into the circle. {_f(f'x = {a}')} and {_f(f'x = {-b}')} solve the equation, and the line gives {_f(f'y = {b}')} for the positive one."
    return _point(f"The line {_f(tex)} meets the circle {_f(f'x^2 + y^2 = {c * c}')} in two points. Which one has a positive {_f('x')}?", (a, b), [(b, a), (a, -b), (-b, -a)], why)


#: Whole numbers whose squares add up to a square: three parts of an arrow, and its length.
QUADS = ((1, 2, 2, 3), (2, 3, 6, 7), (1, 4, 8, 9), (4, 4, 7, 9), (2, 6, 9, 11), (6, 6, 7, 11), (3, 4, 12, 13), (2, 5, 14, 15))


def _spot(ask: str, right: tuple[int, int, int], wrong: list[tuple[int, int, int]], why: str) -> Made:
    """A question whose answer is a point or an arrow in space."""
    x, y, z = right
    tex = lambda p: _f(f"({p[0]}, {p[1]}, {p[2]})")  # noqa: E731
    return {"prompt": f"{ask} Answer as (x, y, z).", "right": tex(right), "accept": [f"({x}, {y}, {z})"], "match": "math",
            "wrong": [tex(p) for p in _without(wrong, right)], "more": [tex(p) for p in ((x + 1, y, z), (x, y + 1, z), (x, y, z + 1), (x + 1, y + 1, z))], "why": why}


def _at_random(rng: Rng, size: int) -> tuple[int, int, int]:
    return rng.int(-size, size), rng.int(-size, size), rng.int(-size, size)


def _quad(rng: Rng) -> tuple[tuple[int, int, int], int]:
    """An arrow with a whole length, in any order and with any signs."""
    a, b, c, length = rng.pick(QUADS)
    a, b, c = rng.pick(((a, b, c), (b, c, a), (c, a, b), (c, b, a)))
    return (a if rng.int(0, 1) else -a, b if rng.int(0, 1) else -b, c if rng.int(0, 1) else -c), length


def _spelled(p) -> str:
    return f"({', '.join(str(v) for v in p)})"


def _flat_sum(n: tuple[int, int, int]) -> str:
    """The left side of a plane, such as 2x - y + 3z. The first number isn't 0."""
    return f"{'-' if n[0] < 0 else ''}{_in_front(abs(n[0]))}x{_tail(n[1], 'y')}{_tail(n[2], 'z')}"


def _dot_of(a: tuple, b: tuple) -> int:
    return sum(p * q for p, q in zip(a, b))


def _space_where(rng: Rng) -> Made:
    a, b, c, t = _nonzero(rng, -9, 9), _nonzero(rng, -5, 5), _nonzero(rng, -9, 9), _nonzero(rng, -5, 5)
    x, y = a + b * t, t * t + c
    why = f"Put {_f(f't = {t}')} into both formulas."
    across, up = f"x = {a}{_tail(b, 't')}", f"y = t^2{_tail(c, '')}"
    return _point(f"A point moves with {_f(across)} and {_f(up)}. Where is it at {_f(f't = {t}')}?", (x, y), _without([(a + b, y), (y, x), (x, 2 * t + c), (x, c - t * t)], (x, y)), why)


def _space_clock(rng: Rng) -> Made:
    h, a, b = _nonzero(rng, -7, 7), rng.int(2, 9), _nonzero(rng, -9, 9)
    line = lambda m, c: f"y = {_in_front(m)}x{_tail(c, '')}"  # noqa: E731
    right = line(a, b - a * h)
    tex = f"x = t{_tail(h, '')} {chr(92)}qquad y = {a}t{_tail(b, '')}"
    alone = f"t = x{_tail(-h, '')}"
    why = f"{_f(alone)}, and that goes into the other formula."
    return _math("Get rid of the clock. Answer with an equation for y.", tex, right, right, _without([line(a, b), line(a, b + a * h), line(a, b - h), line(a, h + b)], right), why)


def _space_speed(rng: Rng) -> Made:
    a, b, c = _triple(rng, 41)
    a, b = a if rng.int(0, 1) else -a, b if rng.int(0, 1) else -b
    p, q = _nonzero(rng, -9, 9), _nonzero(rng, -9, 9)
    tex = f"x = {p}{_tail(a, 't')} {chr(92)}qquad y = {q}{_tail(b, 't')}"
    why = f"The speed is the length of the arrow {_f(_spelled((a, b)))}: {_f(f'{ROOT}{{{a * a} + {b * b}}} = {c}')}."
    return _whole("How fast does this point move, in units per unit of time?", tex, c, _without([abs(a) + abs(b), abs(abs(a) - abs(b)), abs(p) + abs(q)], c), why)


def _space_wheel(rng: Rng) -> Made:
    k, low = rng.pick((2, 3, 5, 6)), rng.int(1, 5)
    r = 2 * rng.int(4, 20)
    angle, twice = rng.pick(((60, 1), (90, 0), (120, -1), (180, -2)))
    middle, t = r + low, angle // k
    right = middle - r * twice // 2
    cosine = {1: f"{FRAC}{{1}}{{2}}", 0: "0", -1: f"-{FRAC}{{1}}{{2}}", -2: "-1"}[twice]
    ask = f"In a Ferris wheel, your height after {_f('t')} seconds is {_f(f'y = {middle} - {r}{chr(92)}cos({k}^{chr(92)}circ t)')} meters. How many meters high are you after {t} seconds?"
    why = f"The angle is {_f(f'{k}^{chr(92)}circ {DOT} {t} = {angle}^{chr(92)}circ')}, and its cosine is {_f(cosine)}."
    return _length(ask, right, _without([middle + r * twice // 2, middle, middle + r, low], right), why)


def _space_throw(rng: Rng) -> Made:
    m, v, which = rng.int(1, 5), rng.int(6, 25), rng.int(0, 2)
    ask = ("After how many seconds does it land?", "How many meters away does it land?", "How many meters high does it get?")[which]
    right = (2 * m, 2 * m * v, 5 * m * m)[which]
    lands = f"{_f(f'5t({2 * m} - t) = 0')}, so it lands after {2 * m} seconds"
    why = (f"{lands}.", f"{lands}, and {_f(f'{v} {DOT} {2 * m} = {right}')}.", f"{lands}. It's highest halfway in time, after {m}.")[which]
    wrong = _without([(m, 10 * m, 5 * m), (m * v, 10 * m, v), (10 * m, 10 * m * m, 2 * m)][which], right)
    return _length(f"A ball moves with {_f(f'x = {v}t')} and {_f(f'y = {10 * m}t - 5t^2')}, in meters and seconds. {ask}", right, wrong, why)


def _space_far(rng: Rng) -> Made:
    way, length = _quad(rng)
    a = _at_random(rng, 9)
    b = tuple(p + q for p, q in zip(a, way))
    x, y, z = way
    why = f"{_f(f'{ROOT}{{{x * x} + {y * y} + {z * z}}} = {length}')}"
    return _length(f"How far is it from {_f(_spelled(a))} to {_f(_spelled(b))}?", length, _without([abs(x) + abs(y) + abs(z), length * length, abs(x + y + z)], length), f"Subtract, square, add, take the root: {why}.")


def _space_sphere(rng: Rng) -> tuple[tuple[int, int, int], int, str]:
    """Center, radius and equation of a sphere, multiplied out."""
    c, r = (_nonzero(rng, -7, 7), _nonzero(rng, -7, 7), _nonzero(rng, -7, 7)), rng.int(2, 9)
    return c, r, f"x^2 + y^2 + z^2{_tail(-2 * c[0], 'x')}{_tail(-2 * c[1], 'y')}{_tail(-2 * c[2], 'z')} = {r * r - _dot_of(c, c)}"


def _space_center(rng: Rng) -> Made:
    c, _, tex = _space_sphere(rng)
    why = "Complete the three squares. Half of the number in front of each letter, with the other sign, is a coordinate of the center."
    return _spot(f"What is the center of the sphere {_f(tex)}?", c, [tuple(-v for v in c), tuple(2 * v for v in c), (c[0], -c[1], c[2])], why)


def _space_radius(rng: Rng) -> Made:
    c, r, tex = _space_sphere(rng)
    x, y, z = c
    right = f"{r * r - _dot_of(c, c)} + {x * x} + {y * y} + {z * z} = {r * r}"
    return _whole("What is the radius of this sphere?", tex, r, _without([r * r, 2 * r, abs(x) + abs(y) + abs(z)], r), f"Complete the three squares. The right side becomes {_f(right)}, and that's the square of the radius.")


def _space_dot(rng: Rng) -> Made:
    a, b = _at_random(rng, 7), _at_random(rng, 7)
    parts = [p * q for p, q in zip(a, b)]
    right = sum(parts)
    why = f"{_f(f'{parts[0]} + {_signed(parts[1])} + {_signed(parts[2])} = {right}')}."
    return _whole("Work out this dot product.", f"{_spelled(a)} {DOT} {_spelled(b)}", right, _without([-right, sum(a) * sum(b), parts[0] + parts[1] - parts[2], sum(map(abs, parts))], right), why)


def _space_right(rng: Rng) -> Made:
    p, k, u, v = _nonzero(rng, -6, 6), _nonzero(rng, -9, 9), _nonzero(rng, -6, 6), _nonzero(rng, -9, 9)
    # p*k + u*v + w has to be 0
    w = -p * k - u * v
    zero = f"{'-' if p < 0 else ''}{_in_front(abs(p))}k{_tail(u * v + w, '')} = 0"
    why = f"The dot product has to be 0: {_f(zero)}."
    return _length(f"For which number {_f('k')} are {_f(f'(k, {u}, 1)')} and {_f(_spelled((p, v, w)))} perpendicular?", k, _without([-k, -p * k, p, k * 2], k), why)


def _space_cross(rng: Rng) -> Made:
    while True:
        a, b = _at_random(rng, 5), _at_random(rng, 5)
        out = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
        if sum(1 for v in out if v) > 1:
            break
    x, y, z = out
    why = f"Each part leaves out its own letter: {_f(f'{_signed(a[1])} {DOT} {_signed(b[2])} - {_signed(a[2])} {DOT} {_signed(b[1])} = {x}')}, and so on. Check it with two dot products that have to be 0."
    return _spot(f"What is {_f(f'{_spelled(a)} {chr(92)}times {_spelled(b)}')}?", out, [(-x, -y, -z), (x, -y, z), (a[0] * b[0], a[1] * b[1], a[2] * b[2])], why)


def _space_plane(rng: Rng) -> Made:
    n, p = (_nonzero(rng, -6, 6), _nonzero(rng, -6, 6), _nonzero(rng, -6, 6)), _at_random(rng, 6)
    d = _dot_of(n, p)
    left = _flat_sum(n)
    right = f"{left} = {d}"
    wrong = [f"{left} = {-d}", f"{left} = {sum(p)}", f"{left} = {d + n[0]}", f"{left} = 0", f"{left} = {d - 1}", f"{left} = {d + 2}"]
    why = f"The normal gives the left side. Put the point in for the right side: {_f(f'{n[0] * p[0]} + {_signed(n[1] * p[1])} + {_signed(n[2] * p[2])} = {d}')}."
    return _math("Which plane goes through this point P and is perpendicular to the arrow n? Answer with an equation.", f"P = {_spelled(p)} {chr(92)}qquad {chr(92)}vec{{n}} = {_spelled(n)}", right, right, _without(wrong, right), why)


def _space_gap(rng: Rng) -> Made:
    n, length = _quad(rng)
    p, far = _at_random(rng, 5), rng.int(1, 6)
    inside = _dot_of(n, p)
    off = far * length if rng.int(0, 1) else -far * length
    why = f"Put the point in and subtract the right side: {_f(f'{inside} - {_signed(inside - off)} = {off}')}. Then divide by the length of the normal, {length}."
    return _length(f"How far is {_f(_spelled(p))} from the plane {_f(f'{_flat_sum(n)} = {inside - off}')}?", far, _without([far * length, abs(inside), length, 2 * far], far), why)


def _space_hit(rng: Rng) -> Made:
    while True:
        a, v, t = _at_random(rng, 6), (_nonzero(rng, -4, 4), _nonzero(rng, -4, 4), _nonzero(rng, -4, 4)), _nonzero(rng, -3, 3)
        n = _nonzero(rng, -3, 3), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3)
        if _dot_of(n, v):
            break
    out = tuple(p + t * q for p, q in zip(a, v))
    line = ", ".join(_f(f"{name} = {p}{_tail(q, 't')}" if p else f"{name} = {'-' if q < 0 else ''}{_in_front(abs(q))}t") for name, p, q in zip("xyz", a, v))
    why = f"Put the line into the plane. That gives {_f(f't = {t}')}, and the line says where that is."
    return _spot(f"Where does the line {line} meet the plane {_f(f'{_flat_sum(n)} = {_dot_of(n, out)}')}?", out, [tuple(p - t * q for p, q in zip(a, v)), tuple(p + q for p, q in zip(a, v)), tuple(p + (t + 1) * q for p, q in zip(a, v)), tuple(p + (t + 2) * q for p, q in zip(a, v))], why)


def _grid_tex(m, kind: str = "b") -> str:
    """A matrix in TeX."""
    rows = f" {chr(92) * 2} ".join(" & ".join(str(v) for v in r) for r in m)
    return f"{chr(92)}begin{{{kind}matrix}}{rows}{chr(92)}end{{{kind}matrix}}"


def _grid_text(m) -> str:
    return "[" + ", ".join("[" + ", ".join(str(v) for v in r) + "]" for r in m) + "]"


def _tables(ask: str, right: list, wrong: list, why: str) -> Made:
    """A question whose answer is a matrix with 2 rows and 2 columns."""
    (a, b), (c, d) = right
    more = [[[a + 1, b], [c, d]], [[a, b], [c, d + 1]], [[a, b + 1], [c, d]], [[a, b], [c + 1, d]]]
    others = [m for i, m in enumerate(wrong) if m != right and m not in wrong[:i]]
    return {"prompt": f"{ask} Answer with [[a, b], [c, d]], row by row.", "right": _f(_grid_tex(right)), "accept": [_grid_text(right)], "match": "math",
            "wrong": [_f(_grid_tex(m)) for m in others], "more": [_f(_grid_tex(m)) for m in more if m not in others], "why": why}


def _grid(rng: Rng, size: int) -> list[list[int]]:
    return [[rng.int(-size, size), rng.int(-size, size)], [rng.int(-size, size), rng.int(-size, size)]]


def _grid_times(a, b) -> list[list[int]]:
    return [[r[0] * b[0][j] + r[1] * b[1][j] for j in (0, 1)] for r in a]


def _det_of(m) -> int:
    return m[0][0] * m[1][1] - m[0][1] * m[1][0]


def _left_side(row, names: str) -> str:
    """The left side of an equation. The first number isn't 0."""
    first, *rest = zip(row, names)
    return f"{'-' if first[0] < 0 else ''}{_in_front(abs(first[0]))}{first[1]}" + "".join(_tail(k, n) for k, n in rest)


def _mat_stairs(rng: Rng) -> Made:
    x, y, z = _at_random(rng, 6)
    a, b, c, d, e = _nonzero(rng, -4, 4), _nonzero(rng, -4, 4), rng.int(2, 5), _nonzero(rng, -4, 4), rng.int(1, 3)
    rows = [[1, a, b, chr(92) + "mid", x + a * y + b * z], [0, e, d, chr(92) + "mid", e * y + d * z], [0, 0, c, chr(92) + "mid", c * z]]
    why = f"From the bottom up: {_f(f'z = {z}')}, then {_f(f'y = {y}')} and {_f(f'x = {x}')}."
    return _spot(f"What is the solution of {_f(_grid_tex(rows))}?", (x, y, z), [(z, y, x), (x + a * y + b * z, e * y + d * z, c * z), (-x, y, z), (x, -y, z)], why)


def _mat_three(rng: Rng) -> Made:
    x, y, z = _at_random(rng, 5)
    a, b, c = _nonzero(rng, -3, 3), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3)
    # the second and the third equation are the first one with steps added, so the answer is the only one
    rows = [(1, 1, 1), (1, 1 + a, 1), (b, b, b + c)]
    first, second, third = (_f(f"{_left_side(r, 'xyz')} = {_dot_of(r, (x, y, z))}") for r in rows)
    why = f"Subtract the first equation from the second one, and {_f(f'y = {y}')}. Subtract {_f(b)} times the first one from the third one, and {_f(f'z = {z}')}."
    return _spot(f"Solve {first}, {second}, {third}.", (x, y, z), [(z, y, x), (y, x, z), (-x, -y, -z), (x, z, y)], why)


def _mat_free(rng: Rng) -> Made:
    a, b, k, c = rng.int(1, 6), _nonzero(rng, -7, 7), rng.int(2, 6), _nonzero(rng, -9, 9)
    right = k * b
    first, second = _f(f"{_in_front(a)}x{_tail(b, 'y')} = {c}"), _f(f"{k * a}x + ky = {k * c}")
    return _length(f"For which number {_f('k')} do {first} and {second} have endlessly many solutions?", right, _without([b, -right, k, b + k], right),
                   f"The second equation has to be {k} times the first one: {_f(f'{k} {DOT} {_signed(b)} = {right}')}.")


def _mat_add(rng: Rng) -> Made:
    a, b, k = _grid(rng, 9), _grid(rng, 9), rng.int(2, 4)
    right = [[k * p + q for p, q in zip(r, s)] for r, s in zip(a, b)]
    wrong = [[[p + q for p, q in zip(r, s)] for r, s in zip(a, b)], [[k * (p + q) for p, q in zip(r, s)] for r, s in zip(a, b)], [[k * p - q for p, q in zip(r, s)] for r, s in zip(a, b)]]
    return _tables(f"What is {_f(f'{k}{_grid_tex(a)} + {_grid_tex(b)}')}?", right, wrong, f"Multiply every entry of the first matrix by {k}, and then add place by place.")


def _mat_times(rng: Rng) -> Made:
    a, b = _grid(rng, 5), _grid(rng, 5)
    right = _grid_times(a, b)
    (p, q), (r, s) = a[0], (b[0][0], b[1][0])
    why = f"Rows times columns. The first entry is {_f(f'{_signed(p)} {DOT} {_signed(r)} + {_signed(q)} {DOT} {_signed(s)} = {right[0][0]}')}."
    return _tables(f"What is {_f(_grid_tex(a) + _grid_tex(b))}?", right, [_grid_times(b, a), [[v * w for v, w in zip(m, n)] for m, n in zip(a, b)], [[right[0][0], right[1][0]], [right[0][1], right[1][1]]]], why)


def _mat_move(rng: Rng) -> Made:
    m, x, y = _grid(rng, 5), _nonzero(rng, -6, 6), _nonzero(rng, -6, 6)
    (a, b), (c, d) = m
    right = (a * x + b * y, c * x + d * y)
    wrong = [p for p in ((a * x + c * y, b * x + d * y), (right[1], right[0]), (a * x, d * y)) if p != right]
    why = f"The first row gives {_f(f'{_signed(a)} {DOT} {_signed(x)} + {_signed(b)} {DOT} {_signed(y)} = {right[0]}')}, and the second row the other coordinate."
    return _point(f"Where does {_f(_grid_tex(m))} send the point {_f(f'({x}, {y})')}?", right, [p for i, p in enumerate(wrong) if p not in wrong[:i]], why)


#: Moves of a picture, in words and as a matrix.
MOVES = (("Mirror a picture in the x-axis.", ((1, 0), (0, -1))), ("Mirror a picture in the y-axis.", ((-1, 0), (0, 1))), ("Mirror a picture in the line y = x.", ((0, 1), (1, 0))),
         ("Turn a picture by 90° counterclockwise.", ((0, -1), (1, 0))), ("Turn a picture by 90° clockwise.", ((0, 1), (-1, 0))), ("Turn a picture by 180°.", ((-1, 0), (0, -1))))


def _mat_build(rng: Rng) -> Made:
    words, base = rng.pick(MOVES)
    k = rng.int(2, 9)
    right = [[k * v for v in r] for r in base]
    wrong = [[[k * v for v in r] for r in m] for w, m in MOVES if w != words]
    (a, b), (c, d) = right
    why = f"The columns are the places where {_f('(1, 0)')} and {_f('(0, 1)')} go: {_f(f'({a}, {c})')} and {_f(f'({b}, {d})')}."
    return _tables(f"{words} Then stretch it by {k} in all directions. Which matrix does both?", right, wrong, why)


def _mat_det(rng: Rng) -> Made:
    m = _grid(rng, 9)
    (a, b), (c, d) = m
    right = _det_of(m)
    why = f"{_f(f'{_signed(a)} {DOT} {_signed(d)} - {_signed(b)} {DOT} {_signed(c)} = {right}')}."
    return _whole("What is this determinant?", _grid_tex(m, "v"), right, _without([a * d + b * c, -right, a * c - b * d, a + d - b - c], right), why)


def _mat_det_three(rng: Rng) -> Made:
    m = [list(_at_random(rng, 4)) for _ in range(3)]
    (a, b, c), (d, e, g), (h, i, j) = m
    p, q, r = e * j - g * i, d * j - g * h, d * i - e * h
    right = a * p - b * q + c * r
    why = f"Go along the first row, with plus, minus, plus: {_f(f'{_signed(a)} {DOT} {_signed(p)} - {_signed(b)} {DOT} {_signed(q)} + {_signed(c)} {DOT} {_signed(r)} = {right}')}."
    return _whole("What is this determinant?", _grid_tex(m, "v"), right, _without([a * p + b * q + c * r, -right, a * e * j, a * p - b * q - c * r], right), why)


def _mat_area(rng: Rng) -> Made:
    a, b, d, area = rng.int(2, 6), rng.int(1, 4), rng.int(2, 6), rng.int(2, 12)
    c = rng.int(1, 3)
    size = abs(a * d - b * c)
    if not size:
        d, size = d + 1, a
    right = size * area
    why = f"The determinant is {_f(f'{a} {DOT} {d} - {b} {DOT} {c} = {a * d - b * c}')}, and every area gets {size} times as large."
    return _length(f"A shape has the area {area}. How large is its area after the matrix {_f(_grid_tex(((a, b), (c, d))))} moved it?", right, _without([(a * d + b * c) * area, size + area, area, size], right), why)


def _mat_inverse(rng: Rng) -> Made:
    # row moves on the identity keep the determinant 1, so the inverse has whole numbers
    p, q, r = _nonzero(rng, -3, 3), _nonzero(rng, -3, 3), rng.int(-2, 2)
    a, b, c, d = 1 + p * q, p, q, 1
    a, b = a + r * c, b + r * d
    right = [[d, -b], [-c, a]]
    why = f"The determinant is {_f(f'{_signed(a)} {DOT} {_signed(d)} - {_signed(b)} {DOT} {_signed(c)} = 1')}. So swap the two numbers on the diagonal, and change the sign of the other two."
    return _tables(f"What is the inverse of {_f(_grid_tex(((a, b), (c, d))))}?", right, [[[a, -b], [-c, d]], [[-d, b], [c, -a]], [[d, b], [c, a]], [[d, -c], [-b, a]]], why)


def _mat_steady(rng: Rng) -> Made:
    leave, come = rng.int(1, 9) * 5, rng.int(1, 9) * 5
    ask = (f"After a sunny day, it rains with a chance of {leave}%. After a rainy day, the sun comes back with a chance of {come}%. "
           "What share of days is sunny in the long run?")
    low = f"{leave}s = {come}r"
    return _fraction_answer(ask, "", come, leave + come, [(leave, leave + come), (come, 100), (100 - leave, 100), (1, 2)], f"In the steady state, as many sunny days end as begin: {_f(low)}, and {_f('s + r = 1')}.")


def _mat_apart(rng: Rng) -> Made:
    p = rng.int(-6, 5)
    q = rng.int(p + 1, 7)
    a, b = _nonzero(rng, -6, 6), _nonzero(rng, -6, 6)
    over = lambda k, z: f"{FRAC}{{{abs(k)}}}{{x{_tail(-z, '')}}}"  # noqa: E731
    text = lambda k, z: f"{abs(k)}/(x{_tail(-z, '')})"  # noqa: E731
    both = lambda m, n, one: f"{'-' if m < 0 else ''}{one(m, p)} {'-' if n < 0 else '+'} {one(n, q)}"  # noqa: E731
    last = -a * q - b * p
    top = f"{'-' if a + b < 0 else ''}{_in_front(abs(a + b))}x{_tail(last, '')}" if a + b else str(last)
    bottom = lambda z: f"(x{_tail(-z, '')})" if z else "x"  # noqa: E731
    first, second = sorted((p, q), key=lambda z: z != 0)
    why = f"Put in {_f(f'x = {p}')} and {_f(f'x = {q}')} after multiplying by the bottom. Each time, only one number is left: {a} and {b}."
    return _math("Take this fraction apart.", f"{FRAC}{{{top}}}{{{bottom(first)}{bottom(second)}}}", both(a, b, over), both(a, b, text), _without([both(b, a, over), both(-a, -b, over), both(a, -b, over), both(-a, b, over)], both(a, b, over)), why, "split")


def _lim(to: str, tex: str, letter: str = "x") -> str:
    """A limit in TeX."""
    return f"\\lim_{{{letter} \\to {to}}} {tex}"


def _tall(top: str, bottom: str) -> str:
    return f"\\frac{{{top}}}{{{bottom}}}"


def _lim_value(rng: Rng) -> Made:
    a, b, c, p = _nonzero(rng, -3, 3), rng.int(-6, 6), _nonzero(rng, -9, 9), _nonzero(rng, -4, 4)
    right = a * p * p + b * p + c
    why = f"A polynomial has no gaps, so put in {_f(str(p))}: {_f(f'{_signed(a)} {DOT} {p * p} {_poly_next_number(b * p)} {_poly_next_number(c)} = {right}')}."
    return _whole("What is this limit?", _lim(str(p), _bracket(a, b, c)), right, _without([a * p * p - b * p + c, -a * p * p + b * p + c, a * p + b * p + c, c], right), why)


def _lim_cancel(rng: Rng) -> Made:
    p, q = _nonzero(rng, -9, 9), _nonzero(rng, -9, 9)
    right = p + q
    top = _poly(1, q - p, -p * q)
    why = f"It says {_f(_tall('0', '0'))} at {_f(str(p))}, so factor: {_f(f'{top} = {_bracket(1, -p)}{_bracket(1, q)}')}. After canceling, {_f(_poly(1, q))} is left."
    return _whole("What is this limit?", _lim(str(p), _tall(top, _poly(1, -p))), right, _without([q - p, p - q, 0, -right, q], right), why)


def _lim_cancel_two(rng: Rng) -> Made:
    p = _nonzero(rng, -6, 6)
    q = _nonzero(rng, -8, 8)
    r = _nonzero(rng, -8, 8)
    while p + r == 0 or r == q or p + q == 0:
        q, r = _nonzero(rng, -8, 8), _nonzero(rng, -8, 8)
    top, bottom = _poly(1, q - p, -p * q), _poly(1, r - p, -p * r)
    why = f"Cancel {_f(_poly(1, -p))} above and below. {_f(_tall(_poly(1, q), _poly(1, r)))} is left, so put in {_f(str(p))}."
    return _fraction_answer("What is this limit?", _lim(str(p), _tall(top, bottom)), p + q, p + r, [(p + r, p + q), (q, r), (q - p, r - p), (1, 1)], why)


def _lim_root(rng: Rng) -> Made:
    c, k = rng.int(2, 9), rng.int(1, 6)
    root = f"\\sqrt{{{_poly(k, c * c)}}}"
    why = f"Multiply above and below by {_f(f'{root} + {c}')}. Then the {_f('x')} cancels, and {_f(_tall(str(k), f'{root} + {c}'))} is left."
    return _fraction_answer("What is this limit?", _lim("0", _tall(f"{root} - {c}", "x")), k, 2 * c, [(k, c), (1, 2 * c + k), (k, c * c), (2 * c, k)], why)


def _lim_side(rng: Rng) -> Made:
    p, power, side = _nonzero(rng, -7, 7), rng.int(1, 3), rng.pick([-1, 1])
    a = _nonzero(rng, -7, 7)
    if a + p == 0:
        a += 1 if a > 0 else -1
    # the top goes to p + a, which isn't 0
    up = (p + a > 0) == (side > 0 or power == 2)
    bottom = _poly(1, -p) if power == 1 else f"{_bracket(1, -p)}^{power}"
    end, other = ("\\infty", "-\\infty") if up else ("-\\infty", "\\infty")
    sign = "positive" if side > 0 or power == 2 else "negative"
    why = f"The top goes to {_f(str(p + a))}, and the bottom is a tiny {sign} number there."
    arrow = f"{p}^{'+' if side > 0 else '-'}"
    ask = "What is this limit? Type a number, inf or -inf."
    return _math(ask, _lim(arrow, _tall(_poly(1, a), bottom)), end, "inf" if up else "-inf", [other, "0", str(p + a)], why)


def _lim_far(rng: Rng) -> Made:
    a, d = _nonzero(rng, -9, 9), rng.int(2, 9)
    b, c = _nonzero(rng, -9, 9), _nonzero(rng, -9, 9)
    e, low = _nonzero(rng, -9, 9), rng.int(0, 2)  # with low = 0, the top has the lower power
    to = rng.pick(["\\infty", "-\\infty"])
    if low == 0:
        why = f"The bottom has the higher power. Divided by {_f('x^2')}, the top goes to 0 and the bottom to {_f(str(d))}."
        return _fraction_answer("What is this limit?", _lim(to, _tall(_poly(b, c), _poly(d, 0, e))), 0, 1, [(b, d), (c, e), (b, e)], why)
    why = f"Divide everything by {_f('x^2')}. All the fractions with {_f('x')} below go to 0, and {_f(_over(a, d))} is left."
    return _fraction_answer("What is this limit?", _lim(to, _tall(_poly(a, b, c), _poly(d, 0, e))), a, d, [(0, 1), (c, e), (a + b, d), (d, a)], why)


def _lim_far_root(rng: Rng) -> Made:
    a, b, c, side = rng.int(2, 9), rng.int(1, 9), rng.int(1, 6), rng.pick([-1, 1])
    root = f"\\sqrt{{{_poly(a * a, 0, b)}}}"
    size = f"{a}|x|"
    why = f"Far out, the root is about {_f(size)}. That's {_f(_poly(side * a, 0))}, because {_f('x')} is {'positive' if side > 0 else 'negative'}."
    to = "\\infty" if side > 0 else "-\\infty"
    return _fraction_answer("What is this limit?", _lim(to, _tall(root, _poly(c, 0))), side * a, c, [(-side * a, c), (side * a * a, c), (0, 1)], why)


def _lim_sine(rng: Rng) -> Made:
    a, b, both = rng.int(2, 9), rng.int(2, 9), rng.int(0, 1)
    if a == b:
        b += 1
    top = f"\\sin {a}x"
    bottom = f"\\sin {b}x" if both else f"{b}x"
    low = _tall(f"\\sin {b}x", f"{b}x")
    why = f"{_f(_tall(top, f'{a}x'))}{f' and {_f(low)} both go' if both else ' goes'} to 1, so {_f(_tall(f'{a}x', f'{b}x'))} decides."
    return _fraction_answer("What is this limit?", _lim("0", _tall(top, bottom)), a, b, [(b, a), (1, 1), (0, 1), (1, a * b)], why)


def _lim_meet(rng: Rng) -> Made:
    p, a, b = rng.int(1, 5), _nonzero(rng, -5, 5), rng.int(-9, 9)
    left = a * p + b
    right = left - p * p
    why = f"At {_f(str(p))}, the first piece is {_f(str(left))} and the second one {_f(f'{p * p} + k')}. They have to be equal."
    return _length(f"A function is {_f(_poly(a, b))} up to {_f(f'x = {p}')}, and {_f('x^2 + k')} after that. For which {_f('k')} is it continuous?", right,
                   _without([left, left + p * p, -right, b], right), why)


def _lim_quotient(rng: Rng) -> Made:
    a, b, c = rng.int(1, 6), rng.int(-9, 9), _nonzero(rng, -9, 9)
    rule = _poly(a, b, c)
    out = lambda x, h, n: f"{_in_front(x)}x + {_in_front(h)}h{_tail(n, '')}"  # noqa: E731
    right = out(2 * a, a, b)
    why = f"The top comes to {_f(f'{_in_front(2 * a)}xh + {_in_front(a)}h^2{_tail(b, chr(104))}')}. Every term has a factor {_f('h')}, so it cancels."
    ask = f"Work out {_f(_tall('f(x + h) - f(x)', 'h'))} for this function, and cancel the {_f('h')}."
    return _math(ask, f"f(x) = {rule}", right, right, _without([out(a, a, b), out(2 * a, 1, b), out(2 * a, 2 * a, b), out(2 * a, a, b + c), out(a, 2 * a, b)], right), why, "simplest")


def _lim_rate(rng: Rng) -> Made:
    a, b, t = rng.int(1, 6), rng.int(0, 9), rng.int(1, 8)
    right = 2 * a * t + b
    rule = _f(f"s(t) = {_poly(a, b, 0, letter='t')}")
    why = f"From {t} to {_f(f'{t} + h')} seconds, the average speed is {_f(f'{right} + {_in_front(a)}h')}. Let {_f('h')} go to 0."
    return _length(f"After {_f('t')} seconds, a car has gone {rule} meters. How fast is it after exactly {t} second{'' if t == 1 else 's'}, in meters per second?", right,
                   _without([a * t * t + b * t, a * t + b, 2 * a * t, 2 * a * t + 2 * b], right), why)


def _lim_tangent(rng: Rng) -> Made:
    b, c, p = rng.int(-6, 6), rng.int(-9, 9), rng.int(-5, 5)
    y, m = p * p + b * p + c, 2 * p + b
    if m == 0:
        p, y, m = p + 1, y + 1, 2
    line = lambda k, n: f"y = {_poly(k, n) or 0}"  # noqa: E731
    right = line(m, y - m * p)
    why = f"The slope there is {_f(str(m))}, and the point is {_f(f'({p}, {y})')}. So it's {_f(f'y = {_poly(m, 0)[:-1]}{_bracket(1, -p) if p else chr(120)} {_poly_next_number(y)}')}."
    ask = f"What is the tangent to this curve at {_f(f'x = {p}')}? Answer with an equation."
    return _math(ask, f"y = {_poly(1, b, c)}", right, right, _without([line(m, y), line(m, y + m * p), line(-m, y + m * p), line(m, -y - 1), line(m + 1, y - m * p)], right), why)


def _lim_area(rng: Rng) -> Made:
    a, b, n, at_left = rng.int(1, 5), rng.int(0, 6), rng.int(3, 6), rng.int(0, 1) == 1
    heights = [a * k * k + b for k in range(n + 1)]
    left, right = sum(heights[:-1]), sum(heights[1:])
    out, other = (left, right) if at_left else (right, left)
    shown = heights[:-1] if at_left else heights[1:]
    ask = f"The stretch from 0 to {n} is cut into {n} equal strips. What is the area of the rectangles under this curve, with the heights at the {'left' if at_left else 'right'} ends?"
    return _whole(ask, f"y = {_poly(a, 0, b)}", out, _without([other, heights[-1], n * heights[-1], left + right], out), f"Each strip is 1 wide, so add the heights: {_f(f'{_sum_of(shown)} = {out}')}.")


def _sum_of(values: list[int]) -> str:
    return " + ".join(map(str, values))


def _lim_derivative(rng: Rng) -> Made:
    a, b, c, d = rng.int(0, 5), _nonzero(rng, -7, 7), rng.int(-9, 9), _nonzero(rng, -9, 9)
    right = _poly(3 * a, 2 * b, c)
    wrong = [_poly(3 * a, 2 * b, c + d), _poly(a, b, c), _poly(3 * a, b, c), _poly(3 * a, 2 * b, c, 0), _poly(3 * a, 2 * b, c + 1)]
    why = f"The exponent comes to the front, and then it gets 1 smaller. The {_f(str(d))} at the end only moves the graph, so it changes no slope."
    return _math("What is the derivative of this function?", f"f(x) = {_poly(a, b, c, d)}", right, right, _without(wrong, right), why)


DERIVATIVE = "What is the derivative of this function?"


def _lead(k: int) -> str:
    """The number in front of a letter: nothing for 1, and only the sign for -1."""
    return {1: "", -1: "-"}.get(k, str(k))


def _term(k: int, n: int) -> str:
    """``-3x^4`` from -3 and 4."""
    return str(k) if n == 0 else f"{_lead(k)}x" + (f"^{n}" if n > 1 else "")


def _over_power(k: int, n: int) -> str:
    """``-3/x^4`` in TeX, from -3 and 4."""
    return _over(k, "x" if n == 1 else f"x^{n}")


def _der_power(rng: Rng) -> Made:
    a, n, below = _nonzero(rng, -9, 9), rng.int(2, 8), rng.int(0, 1)
    if below == 0:
        why = f"The {n} comes to the front, and the exponent gets 1 smaller: {_f(f'{_signed(a)} {DOT} {n}{_term(1, n - 1)}')}."
        right = _term(a * n, n - 1)
        return _math(DERIVATIVE, f"y = {_term(a, n)}", right, right, _without([_term(a * n, n), _term(a, n - 1), _term(a * n, n + 1), _term(a * (n - 1), n - 1)], right), why)
    why = f"It's {_f(f'{_lead(a)}x^{{-{n}}}')}. The {_f(f'-{n}')} comes to the front, and the exponent gets 1 smaller: {_f(f'-{n + 1}')}."
    right = _over_power(-a * n, n + 1)
    wrong = [_over_power(-a * n, n - 1), _over_power(a * n, n + 1), _over_power(-a * n, n), _over_power(a, n + 1)]
    return _math(DERIVATIVE, f"y = {_over_power(a, n)}", right, f"{-a * n}/x^{n + 1}", _without(wrong, right), why)


def _der_slope(rng: Rng) -> Made:
    a, b, c, d, p = rng.int(0, 2), _nonzero(rng, -4, 4), rng.int(-9, 9), _nonzero(rng, -9, 9), _nonzero(rng, -3, 3)
    right = 3 * a * p * p + 2 * b * p + c
    why = f"The derivative is {_f(_poly(3 * a, 2 * b, c))}. Put {_f(str(p))} into it."
    return _whole(f"How steep is this curve at {_f(f'x = {p}')}?", f"y = {_poly(a, b, c, d)}", right,
                  _without([a * p ** 3 + b * p * p + c * p + d, right + d, a * p * p + b * p + c, -right], right), why)


def _der_level(rng: Rng) -> Made:
    a, p, c = _nonzero(rng, -5, 5), _nonzero(rng, -9, 9), rng.int(-9, 9)
    why = f"Level means that the slope is 0: {_f(f'{_poly(2 * a, -2 * a * p)} = 0')}."
    return _whole(f"At which {_f('x')} is this curve level?", f"y = {_poly(a, -2 * a * p, c)}", p, _without([-p, 2 * p, -2 * a * p, 0], p), why)


def _der_root(rng: Rng) -> Made:
    a, r = rng.int(1, 9), rng.int(2, 9)
    why = f"The derivative of the root is {_f(_tall('1', '2' + chr(92) + 'sqrt{x}'))}. At {_f(str(r * r))}, the root is {r}, so it's {_f(_over(a, 2 * r))}."
    return _fraction_answer(f"How steep is this curve at {_f(f'x = {r * r}')}?", f"y = {_lead(a)}\\sqrt{{x}}", a, 2 * r, [(a, r), (a * r, 1), (a, 2 * r * r), (2 * r, a)], why)


def _der_numbers(rng: Rng) -> Made:
    u, du, dv, divide = _nonzero(rng, -6, 6), _nonzero(rng, -6, 6), _nonzero(rng, -6, 6), rng.int(0, 1)
    v = rng.int(2, 5) if divide else _nonzero(rng, -6, 6)
    first, second = du * v, u * dv
    given = f"u = {u}, \\quad u' = {du}, \\quad v = {v}, \\quad v' = {dv}"
    ask = f"These are the values and slopes of two functions at one place. What is the slope of {_f(_tall('u', 'v') if divide else f'u {DOT} v')} there?"
    if divide:
        why = f"The quotient rule: {_f(_tall(f'{_signed(du)} {DOT} {v} - {_signed(u)} {DOT} {_signed(dv)}', f'{v}^2'))}."
        return _fraction_answer(ask, given, first - second, v * v, [(second - first, v * v), (first + second, v * v), (du, dv), (first - second, v)], why)
    why = f"The product rule: {_f(f'{_signed(du)} {DOT} {_signed(v)} + {_signed(u)} {DOT} {_signed(dv)}')}."
    return _fraction_answer(ask, given, first + second, 1, [(du * dv, 1), (first - second, 1), (du + dv, 1), (u * v, 1)], why)


#: A function, its derivative without the sign, and the sign.
SLOPES = {
    "sin": ("\\sin", "\\cos", 1),
    "cos": ("\\cos", "\\sin", -1),
}


def _der_product(rng: Rng) -> Made:
    n, name = rng.int(2, 6), rng.pick(["sin", "cos", "e", "ln"])
    tex, plain = {"e": ("e^x", "e^x"), "ln": ("\\ln x", "ln(x)")}.get(name, (f"\\{name} x", f"{name}(x)"))
    other, typed = {"e": ("e^x", "e^x"), "cos": ("\\sin x", "sin(x)"), "sin": ("\\cos x", "cos(x)")}.get(name, ("", "1"))
    sign, flipped = ("-", "+") if name == "cos" else ("+", "-")
    high, low = _term(1, n), _term(1, n - 1)
    last = f"{low if name == 'ln' else high}{f' {other}' if other else ''}"
    first = f"{n}{low} {tex}"
    right = f"{first} {sign} {last}"
    accept = f"{n}{low}*{plain} {sign} {low if name == 'ln' else high}*{typed}"
    why = f"The product rule: first {_f(high)} changes, and then {_f(tex)}." + (f" {_f(f'{high} {DOT} {_tall(chr(49), chr(120))}')} is {_f(low)}." if name == "ln" else "")
    return _math(DERIVATIVE, f"y = {high} {tex}", right, accept, [first, f"{first} {flipped} {last}", f"{low} {tex} {sign} {last}"], why)


def _der_quotient(rng: Rng) -> Made:
    a, b, c, d = _nonzero(rng, -6, 6), _nonzero(rng, -9, 9), rng.int(1, 5), _nonzero(rng, -9, 9)
    if a * d == b * c:
        b += 1 if b > 0 else -1
    k = a * d - b * c
    bottom = f"{_bracket(c, d)}^2"
    right = _over(k, bottom)
    top = f"{_signed(a)}{_bracket(c, d)} - {c}{_bracket(a, b)}"
    wrong = [_over(-k, bottom), _over(k, _poly(c, d)), _over(a * d + b * c, bottom), _frac(a, c)]
    return _math(DERIVATIVE, f"y = {_tall(_poly(a, b), _poly(c, d))}", right, f"{k}/{bottom}", _without(wrong, right), f"The top of the quotient rule is {_f(f'{top} = {k}')}.")


def _der_bracket(rng: Rng) -> Made:
    a, b, n = _nonzero(rng, -7, 7), _nonzero(rng, -9, 9), rng.int(3, 7)
    if abs(a) == 1:
        a *= 8
    power = lambda k, m: f"{_lead(k)}{_bracket(a, b)}{f'^{m}' if m > 1 else ''}"  # noqa: E731
    right = power(a * n, n - 1)
    why = f"The outside gives {_f(power(n, n - 1))}, and the inside gives a factor {_f(str(a))}."
    return _math(DERIVATIVE, f"y = {power(1, n)}", right, right, _without([power(n, n - 1), power(a * n, n), power(-a * n, n - 1), power(a, n - 1)], right), why)


def _der_chain(rng: Rng) -> Made:
    a, b, square, name = rng.int(2, 9), _nonzero(rng, -9, 9), rng.int(0, 1), rng.pick(["sin", "cos", "e", "ln"])
    inside, gear = (_poly(1, 0, b), "2x") if square else (_poly(a, b), str(a))
    if name == "ln":
        tex, right, accept = f"\\ln({inside})", _tall(gear, inside), f"{gear}/({inside})"
        wrong = [_tall("1", inside), f"-{right}", _tall("1", gear)]
    elif name == "e":
        tex, right, accept = f"e^{{{inside}}}", f"{gear}e^{{{inside}}}", f"{gear}*e^({inside})"
        wrong = [tex, f"-{right}", f"e^{{{gear}}}"]
    else:
        same, slope, sign = SLOPES[name]
        minus, plus = ("-", "") if sign < 0 else ("", "-")
        tex, right, accept = f"{same}({inside})", f"{minus}{gear}{slope}({inside})", f"{minus}{gear}*{slope[1:]}({inside})"
        wrong = [f"{minus}{slope}({inside})", f"{plus}{gear}{slope}({inside})", f"{minus}{slope}({gear})"]
    return _math(DERIVATIVE, f"y = {tex}", right, accept, wrong, f"Chain rule: take the derivative of the outside, leave the inside, and multiply by the derivative of the inside, {_f(gear)}.")


def _der_gears(rng: Rng) -> Made:
    p, q, m, k, n = rng.int(1, 5), rng.int(6, 9), _nonzero(rng, -7, 7), _nonzero(rng, -7, 7), _nonzero(rng, -7, 7)
    given = f"g({p}) = {q}, \\quad g'({p}) = {n}, \\quad f'({p}) = {k}, \\quad f'({q}) = {m}"
    product = f"f'({q}) {DOT} g'({p}) = {_signed(m)} {DOT} {_signed(n)}"
    why = f"The inside is {q} there, so it's {_f(product)}."
    return _whole(f"What is the slope of {_f('f(g(x))')} at {_f(f'x = {p}')}?", given, m * n, _without([k * n, m + n, m, m * q], m * n), why)


def _der_wave(rng: Rng) -> Made:
    a, b = _nonzero(rng, -9, 9), _nonzero(rng, -9, 9)
    out = lambda s, c: f"{_lead(c)}\\cos x{_tail(s, f'{chr(92)}sin x')}"  # noqa: E731
    right = out(-b, a)
    why = f"The sine becomes {_f(f'{chr(92)}cos x')}, and the cosine becomes {_f(f'-{chr(92)}sin x')}."
    minus = "-" if b > 0 else "+"
    accept = f"{_lead(a)}cos(x) {minus} {_in_front(abs(b))}sin(x)"
    return _math(DERIVATIVE, f"y = {_lead(a)}\\sin x{_tail(b, f'{chr(92)}cos x')}", right, accept, _without([out(b, a), out(-b, -a), out(b, -a)], right), why)


def _der_circle(rng: Rng) -> Made:
    a, b, r = _triple(rng, 26)
    x, y = a * rng.pick([-1, 1]), b * rng.pick([-1, 1])
    why = f"{_f(f'2x + 2y {DOT} y{chr(39)} = 0')}, so {_f(f'y{chr(39)} = -{_tall(chr(120), chr(121))}')}. The radius has the slope {_f(_frac(y, x))}, and the curve is perpendicular to it."
    return _fraction_answer(f"How steep is this circle at the point {_f(f'({x}, {y})')}?", f"x^2 + y^2 = {r * r}", -x, y, [(x, y), (-y, x), (y, x)], why)


def _der_inverse(rng: Rng) -> Made:
    a, b, p = rng.int(1, 9), _nonzero(rng, -9, 9), _nonzero(rng, -3, 3)
    q, m = p ** 3 + a * p + b, 3 * p * p + a
    why = f"{_f(f'f({p}) = {q}')}, and {_f(f'f{chr(39)}({p}) = {m}')}. The mirror turns this slope upside down."
    return _fraction_answer(f"How steep is the inverse of this function at {_f(f'x = {q}')}?", f"f(x) = {_poly(1, 0, a, b)}", 1, m, [(m, 1), (-1, m), (1, 3 * q * q + a), (1, p * p + a)], why)


def _der_second(rng: Rng) -> Made:
    a, b, c, d = rng.int(0, 3), _nonzero(rng, -5, 5), rng.int(-7, 7), rng.int(-9, 9)
    first, right = _poly(4 * a, 3 * b, 2 * c, d), _poly(12 * a, 6 * b, 2 * c)
    wrong = _without([first, _poly(12 * a, 6 * b, 2 * c + d + 1), _poly(4 * a, 3 * b, 2 * c), _poly(24 * a, 6 * b), _poly(12 * a, 6 * b, c + 1)], right)
    return _math("What is the second derivative of this function?", f"f(x) = {_poly(a, b, c, d, 0)}", right, right, wrong, f"The first derivative is {_f(first)}. Take the derivative of that once more.")


def _der_stop(rng: Rng) -> Made:
    t, b = rng.int(2, 9), rng.int(1, 5)
    v = 2 * b * t
    rule = _f(f"s(t) = {v}t - {_in_front(b)}t^2")
    why = f"The speed is {_f(f'{v} - {2 * b}t')}, and it's 0 at {_f(f't = {t}')}."
    return _length(f"A car brakes. After {_f('t')} seconds, it has gone {rule} meters. After how many seconds does it stop?", t, _without([2 * t, v, b * t * t, t + 1], t), why)


def _ext_slope(rng: Rng) -> Made:
    p = rng.int(-6, 4)
    q = p + rng.int(2, 6)
    rising = rng.int(0, 1)
    k = 2 if rising else -2
    curve = _poly(k, -3 * k // 2 * (p + q), 3 * k * p * q, 0)
    right = f"{p} < x < {q}"
    wrong = [f"x < {p}", f"x > {q}", f"{-q} < x < {-p}", f"{p - 1} < x < {q + 1}", f"{p} < x < {q + 2}"]
    word, signs = ("fall", "below") if rising else ("climb", "above")
    why = f"The derivative is {_f(f'{3 * k}{_bracket(1, -p)}{_bracket(1, -q)}' if p and q else _poly(3 * k, -3 * k * (p + q), 3 * k * p * q))}. It's {signs} 0 between {_f(str(p))} and {_f(str(q))}."
    return _math(f"Where does this function {word}?", f"f(x) = {curve}", right, right, _without(wrong, right), why)


def _ext_place(rng: Rng) -> Made:
    p = rng.int(-6, 4)
    q = p + 2 * rng.int(1, 3)
    hill, c = rng.int(0, 1), rng.int(-9, 9)
    right, other = (p, q) if hill else (q, p)
    word, turn = ("hill", "from + to -") if hill else ("valley", "from - to +")
    why = f"The derivative is 0 at {_f(str(p))} and {_f(str(q))}. At {_f(str(right))}, its sign changes {turn}."
    return _whole(f"At which {_f('x')} does this function have its {word}?", f"f(x) = {_poly(2, -3 * (p + q), 6 * p * q, c)}", right, _without([other, (p + q) // 2, -right, c], right), why)


def _ext_height(rng: Rng) -> Made:
    p, c, hill = rng.int(1, 4), rng.int(-9, 9), rng.int(0, 1)
    at, size = (-p, 2 * p ** 3) if hill else (p, -2 * p ** 3)
    word = "hill" if hill else "valley"
    why = f"The {word} is at {_f(f'x = {at}')}. Put that into {_f('f')}, not into {_f(f'f{chr(39)}')}."
    return _whole(f"What is the value of this function at its {word}?", f"f(x) = {_poly(1, 0, -3 * p * p, c)}", c + size, _without([c - size, at, 0, c], c + size), why)


def _ext_inflection(rng: Rng) -> Made:
    p, b, c = _nonzero(rng, -6, 6), rng.int(-9, 9), rng.int(-9, 9)
    why = f"The second derivative is {_f(_poly(6, -6 * p))}. It changes its sign at {_f(str(p))}."
    return _whole(f"At which {_f('x')} is the inflection point of this curve?", f"y = {_poly(1, -3 * p, b, c)}", p, _without([-p, 3 * p, 2 * p, 0], p), why)


def _ext_bend(rng: Rng) -> Made:
    p, up, c = rng.int(1, 5), rng.int(0, 1), rng.int(-9, 9)
    k = -1 if up else 1
    right = f"-{p} < x < {p}"
    wrong = [f"x > {p}", f"x < -{p}", f"-{2 * p} < x < {2 * p}", "x < 0"]
    why = f"The second derivative is {_f(_poly(12 * k, 0, -12 * k * p * p))}. It's {'above' if up else 'below'} 0 between {_f(str(-p))} and {_f(str(p))}."
    return _math(f"Where does this curve bend {'upward' if up else 'downward'}?", f"y = {_poly(k, 0, -6 * k * p * p, 0, c)}", right, right, wrong, why)


def _ext_ends(rng: Rng) -> Made:
    p, left, more, c, largest = _nonzero(rng, -4, 4), rng.int(1, 3), rng.int(1, 3), rng.int(-9, 9), rng.int(0, 1)
    a, b = p - left, p + left + more
    value = lambda x: x * x - 2 * p * x + c  # noqa: E731
    right = value(b) if largest else value(p)
    why = f"It's level at {_f(f'x = {p}')}. Compare: {_f(f'f({a}) = {value(a)}')}, {_f(f'f({p}) = {value(p)}')} and {_f(f'f({b}) = {value(b)}')}."
    ask = f"What is the {'largest' if largest else 'smallest'} value of this function from {_f(str(a))} to {_f(str(b))}?"
    return _whole(ask, f"f(x) = {_poly(1, -2 * p, c)}", right, _without([value(a), value(p) if largest else value(b), b if largest else p, c], right), why)


def _ext_mean(rng: Rng) -> Made:
    a, k, b = _nonzero(rng, -3, 3), rng.int(-5, 4), _nonzero(rng, -9, 9)
    end = k + rng.int(1, 6)
    slope = a * (k + end) + b
    why = f"The average slope is {_f(str(slope))}, and the slope is {_f(_poly(2 * a, b))}. For a parabola, the place is always in the middle."
    ask = f"At which {_f('x')} between {_f(str(k))} and {_f(str(end))} does this function have its average slope from {_f(str(k))} to {_f(str(end))}?"
    return _fraction_answer(ask, f"f(x) = {_poly(a, b, 0)}", k + end, 2, [(end - k, 2), (slope, 1), (k, 1), (end, 1)], why)


def _ext_product(rng: Rng) -> Made:
    k, river = rng.int(3, 20), rng.int(0, 1)
    if river:
        why = f"With the sides {_f('x')} and {_f(f'{4 * k} - 2x')}, the area is {_f(f'{4 * k}x - 2x^2')}. The best {_f('x')} is {k}."
        ask = f"You have {4 * k} m of fence for a rectangular field at a river. The river side needs no fence. How large can the field be, in m²?"
        return _length(ask, 2 * k * k, _without([k * k, 4 * k * k, 4 * k, k], 2 * k * k), why)
    why = f"The product is {_f(f'x({2 * k} - x)')}, and its derivative {_f(f'{2 * k} - 2x')} is 0 at {k}."
    return _length(f"Two numbers add up to {2 * k}. How large can their product be?", k * k, _without([2 * k, 2 * k * k, k * (k - 1), k * k - 4], k * k), why)


def _ext_box(rng: Rng) -> Made:
    k, volume = rng.int(1, 6), rng.int(0, 1)
    side = 6 * k
    start = f"You cut a square from each corner of a sheet of {side} cm by {side} cm and fold up the sides."
    why = f"The volume is {_f(f'V(x) = x({side} - 2x)^2')}, and {_f(f'V{chr(39)}(x) = ({side} - 2x)({side} - 6x)')}. So the best cut is {k} cm, a sixth of the side."
    if volume:
        return _length(f"{start} How much can the box hold at most, in cm³?", 16 * k ** 3, _without([k * side * side, 4 * k * k, 8 * k ** 3, 27 * k ** 3], 16 * k ** 3), why)
    return _length(f"{start} How large should the squares be so that the box holds as much as possible? Answer in cm.", k, _without([2 * k, 3 * k, 6 * k, 4 * k], k), why)


def _ext_price(rng: Rng) -> Made:
    b, p, income = rng.pick([5, 10, 20, 25, 50]), rng.int(2, 12), rng.int(0, 1)
    a = 2 * b * p
    why = f"The income is {_f(f'p({a} - {b}p)')}. Its derivative {_f(f'{a} - {2 * b}p')} is 0 at {p}."
    start = f"At a price of {_f('p')} dollars, a shop sells {_f(f'{a} - {b}p')} pieces."
    if income:
        return _length(f"{start} How much can it take in at most, in dollars?", b * p * p, _without([a * p, a, 2 * b * p * p, p], b * p * p), why)
    return _length(f"{start} Which price brings in the most, in dollars?", p, _without([2 * p, a, b * p, p + 1], p), why)


def _ext_grow(rng: Rng) -> Made:
    s, r, cube = rng.int(2, 9), rng.int(2, 5), rng.int(0, 1)
    thing, what, unit, right = ("cube", "volume", "cm³", 3 * s * s * r) if cube else ("square", "area", "cm²", 2 * s * r)
    rule = f"3s^2 {DOT} s' = 3 {DOT} {s}^2 {DOT} {r}" if cube else f"2s {DOT} s' = 2 {DOT} {s} {DOT} {r}"
    ask = f"The side of a {thing} grows by {r} cm per second. How fast does its {what} grow when the side is {s} cm, in {unit} per second?"
    return _length(ask, right, _without([right // r, s * s * r, s ** 3 if cube else s * s, right + r], right), f"Take the derivative by the time: {_f(rule)}.")


def _ext_ladder(rng: Rng) -> Made:
    a, b, c = _triple(rng, 26)
    r = rng.int(1, 3)
    ask = f"A ladder leans against a wall. Its foot {_f('x')} slides away from the wall by {r} m per second. What is {_f(f'y{chr(39)}')}, the speed of its top, when {_f(f'x = {a}')}?"
    speed = _tall(f"{a} {DOT} {r}", str(b))
    why = f"{_f(f'2x {DOT} x{chr(39)} + 2y {DOT} y{chr(39)} = 0')}, and at this moment {_f(f'y = {b}')}. So {_f(f'y{chr(39)} = -{speed}')}."
    return _fraction_answer(ask, f"x^2 + y^2 = {c * c}", -a * r, b, [(a * r, b), (-b * r, a), (-r, 1), (-a * r, c)], why)


def _ext_estimate(rng: Rng) -> Made:
    n, d = rng.int(2, 12), _nonzero(rng, -3, 3)
    sign = "-" if d < 0 else "+"
    why = f"The slope of the root at {_f(str(n * n))} is {_f(_over(1, 2 * n))}. So it's about {_f(f'{n} {sign} {_over(abs(d), 2 * n)}')}."
    return _fraction_answer(f"Use the tangent at {_f(f'x = {n * n}')}. About how large is this root? Answer with a fraction.", f"\\sqrt{{{n * n + d}}}", 2 * n * n + d, 2 * n,
                            [(2 * n * n - d, 2 * n), (n * n + d, n), (n + d, 1), (2 * n * n + d, 4 * n)], why)


def _ext_newton(rng: Rng) -> Made:
    s, d = rng.int(2, 6), _nonzero(rng, -3, 3)
    a = s * s + d
    step = _tall(f"{s}^2 - {a}", f"2 {DOT} {s}")
    why = f"{_f(f'{s} - {step}')}. The next guess is where the tangent meets the axis."
    return _fraction_answer(f"Start at {_f(f'x = {s}')} and take one step of Newton's method. Where do you land?", f"f(x) = x^2 - {a}", s * s + a, 2 * s,
                            [(3 * s * s - a, 2 * s), (s * s - a, 2 * s), (s * s + a, s), (a, 1)], why)


def _ext_fight(rng: Rng) -> Made:
    a, b, top, low = rng.int(1, 9), rng.int(2, 9), rng.int(0, 2), rng.int(0, 1)
    above = [f"\\sin({_in_front(a)}x)", f"e^{{{_in_front(a)}x}} - 1", f"\\ln(1 + {_in_front(a)}x)"][top]
    below = [f"{b}x", f"\\sin({b}x)"][low]
    why = f"Zero over zero, so the slopes at 0 decide: {a} above and {b} below."
    return _fraction_answer("What is this limit?", f"\\lim_{{x \\to 0}} {_tall(above, below)}", a, b, [(b, a), (0, 1), (1, 1), (a, 1), (a * b, 1)], why)


def _ext_marginal(rng: Rng) -> Made:
    fixed, a, b, x = 100 * rng.int(1, 9), rng.int(2, 20), rng.int(1, 5), rng.int(2, 20)
    right = a + 2 * b * x
    why = f"The derivative is {_f(_poly(2 * b, a))}. The {fixed} don't matter for one more piece."
    ask = f"Making {_f('x')} pieces costs this many dollars. About how much does one more piece cost when you already make {x}? Use the derivative."
    return _whole(ask, f"C(x) = {_poly(b, a, fixed)}", right, _without([a + b * x, right + fixed, 2 * b * x, fixed + a * x + b * x * x], right), why)


def _ext_profit(rng: Rng) -> Made:
    k, b, m, fixed = rng.int(5, 40), rng.int(2, 30), rng.int(1, 3), 10 * rng.int(1, 20)
    a = b + 2 * m * k
    given = f"R(x) = {_poly(-m, a, 0)}, \\qquad C(x) = {_poly(b, fixed)}"
    why = f"Marginal revenue equals marginal cost: {_f(f'{_poly(-2 * m, a)} = {b}')}."
    return _whole(f"This is what {_f('x')} pieces bring in, and what they cost. For how many pieces is the profit the largest?", given, k, _without([2 * k, a // (2 * m), b, fixed], k), why)


INTEGRAL = "What is this integral?"


def _family(tex: str, right: str, accept: str, wrong: list[str], why: str) -> Made:
    """An integral without limits. The answers need a + C, and any letter works for it."""
    return _math(INTEGRAL, f"\\int {tex} \\, dx", f"{right} + C", f"{accept} + C", [f"{w} + C" for w in _without(wrong, right)], why, "general")


def _between(a: int | str, b: int | str, tex: str, letter: str = "x") -> str:
    return f"\\int_{{{a}}}^{{{b}}} {tex} \\, d{letter}"


def _int_poly(rng: Rng) -> Made:
    a, b, c = _nonzero(rng, -4, 4), _nonzero(rng, -6, 6), _nonzero(rng, -9, 9)
    right = _poly(a, b, c, 0)
    why = f"Term by term: the exponent gets 1 bigger, and then you divide by it. For the first one: {_f(f'{_over(3 * a, 3)}x^3')}."
    wrong = [_poly(3 * a, 2 * b, c, 0), _poly(6 * a, 2 * b), _poly(a, b, c), _poly(a, 2 * b, c, 0)]
    return _family(f"({_poly(3 * a, 2 * b, c)})", right, right, wrong, why)


def _int_power(rng: Rng) -> Made:
    n, m = rng.int(2, 6), rng.int(1, 6)
    k = m * (n - 1)
    why = f"It's {_f(f'{_in_front(k)}x^{{-{n}}}')}. The exponent becomes {_f(str(1 - n))}, and you divide by that."
    wrong = [_over_power(m, n - 1), _over_power(-m, n + 1), _over_power(-k * n, n + 1), _over_power(-k, n - 1), _over_power(k, n + 1)]
    return _family(_over_power(k, n), _over_power(-m, n - 1), f"-{m}/{_term(1, n - 1)}", wrong, why)


def _int_known(rng: Rng) -> Made:
    a, b, kind = rng.int(1, 9), rng.int(2, 9), rng.int(0, 2)
    k = _in_front(a)
    if kind == 0:
        why = f"{_f(f'{chr(92)}sin x')} is the slope of {_f(f'-{chr(92)}cos x')}, and {_f(f'{chr(92)}cos x')} is the slope of {_f(f'{chr(92)}sin x')}."
        wrong = [f"{k}\\cos x + {b}\\sin x", f"{k}\\cos x - {b}\\sin x", f"-{k}\\cos x - {b}\\sin x"]
        return _family(f"({k}\\sin x + {b}\\cos x)", f"-{k}\\cos x + {b}\\sin x", f"-{k}cos(x) + {b}sin(x)", wrong, why)
    if kind == 1:
        why = f"{_f('e^x')} stays as it is, and {_f(f'{2 * b}x')} becomes {_f(f'{b}x^2')}."
        wrong = [f"{k}e^x + {2 * b}", f"{k}xe^x + {b}x^2", f"{k}e^x + {2 * b}x^2"]
        return _family(f"({k}e^x + {2 * b}x)", f"{k}e^x + {b}x^2", f"{k}e^x + {b}x^2", wrong, why)
    why = f"The slope of {_f(f'{chr(92)}ln|x|')} is {_f(_tall('1', 'x'))}, and a number {b} becomes {_f(f'{b}x')}."
    wrong = [f"-{_tall(str(a), 'x^2')} + {b}x", f"{k}\\ln|x| + {b}", f"{_tall(str(a), 'x^2')} + {b}x"]
    return _family(f"\\left({_tall(str(a), 'x')} + {b}\\right)", f"{k}\\ln|x| + {b}x", f"{k}ln(abs(x)) + {b}x", wrong, why)


def _int_start(rng: Rng) -> Made:
    a, b, p, v = _nonzero(rng, -4, 4), _nonzero(rng, -6, 6), rng.int(-3, 3), rng.int(-9, 9)
    c = v - a * p * p - b * p
    end = p + rng.int(1, 3)
    right = a * end * end + b * end + c
    family = f"F(x) = {_poly(a, b, 0)} + C"
    why = f"First the family, {_f(family)}. From {_f(f'F({p}) = {v}')} you get {_f(f'C = {c}')}. Then put in {_f(str(end))}."
    wrong = _without([right - c, right - c + v, 2 * a * end + b, v], right)
    return _whole(f"What is {_f(f'F({end})')}?", f"F'(x) = {_poly(2 * a, b)}, \\qquad F({p}) = {v}", right, wrong, why)


def _int_fall(rng: Rng) -> Made:
    s = rng.int(1, 4)
    t = s + rng.int(1, 4)
    speed, start = 5 * (t - s), 5 * t * s
    height = f"-5t^2 + {speed}t + {start}"
    why = f"The speed is {_f(f'-10t + {speed}')} and the height is {_f(f'{height} = -5(t - {t})(t + {s})')}."
    ask = f"A ball is thrown up from a height of {start} m, at {speed} m per second. Gravity makes its speed 10 m per second smaller every second. After how many seconds does it hit the ground?"
    return _length(ask, t, _without([s, t - s, 2 * t, t + s], t), why)


def _int_strips(rng: Rng) -> Made:
    n, c, left = rng.int(3, 6), rng.int(0, 5), rng.int(0, 1)
    heights = [k * k + c for k in range(n + 1)]
    used = heights[:-1] if left else heights[1:]
    side, other = ("left", sum(heights[1:])) if left else ("right", sum(heights[:-1]))
    why = f"Each strip is 1 wide, so add the heights: {_f(' + '.join(map(str, used)))}."
    ask = f"Cut the area under this curve from 0 to {n} into {n} strips. Each rectangle is as high as the curve at its {side} end. How large are they together?"
    return _whole(ask, f"y = {_poly(1, 0, c)}", sum(used), _without([other, sum(heights), sum(used) - c], sum(used)), why)


def _int_cut(rng: Rng) -> Made:
    a, first, both, flip = rng.int(-3, 3), _nonzero(rng, -9, 9), _nonzero(rng, -9, 9), rng.int(0, 1)
    b = a + rng.int(1, 4)
    c = b + rng.int(1, 4)
    right = first - both if flip else both - first
    given = f"{_between(a, b, 'f(x)')} = {first}, \\qquad {_between(a, c, 'f(x)')} = {both}"
    why = f"The parts from {_f(str(a))} to {_f(str(b))} and from {_f(str(b))} to {_f(str(c))} make the whole, so the second one is {_f(str(both - first))}." + (" Swapped limits change the sign." if flip else "")
    return _whole(f"What is {_f(_between(c, b, 'f(x)') if flip else _between(b, c, 'f(x)'))}?", given, right, _without([-right, first + both, -first - both], right), why)


def _int_multiple(rng: Rng) -> Made:
    a, width, m, k, c = rng.int(-4, 4), rng.int(2, 6), _nonzero(rng, -9, 9), rng.int(2, 5), rng.int(1, 9)
    b = a + width
    right = k * m + c * width
    why = f"The {k} waits outside, and the {c} makes a rectangle that is {width} wide: {_f(f'{k} {DOT} {_signed(m)} + {c} {DOT} {width}')}."
    ask = f"What is {_f(_between(a, b, f'({k}f(x) + {c})'))}?"
    return _whole(ask, f"{_between(a, b, 'f(x)')} = {m}", right, _without([k * m + c, k * m, k * (m + c), k * m + c * b], right), why)


def _int_mirror(rng: Rng) -> Made:
    a, p, q, c = rng.int(1, 9), _nonzero(rng, -9, 9), _nonzero(rng, -9, 9), _nonzero(rng, -9, 9)
    why = f"The odd powers cancel, because the limits are {_f(str(-a))} and {_f(str(a))}. What is left is a rectangle with the width {2 * a}: {_f(f'{2 * a} {DOT} {_signed(c)}')}."
    return _whole(INTEGRAL, _between(-a, a, f"({_poly(p, 0, q, c)})"), 2 * a * c, _without([0, a * c, -2 * a * c, c], 2 * a * c), why)


def _int_triangles(rng: Rng) -> Made:
    p, more, size = rng.int(1, 6), rng.int(1, 6), rng.int(0, 1)
    b = p + more
    left, right = p * p, more * more
    parts = f"{_frac(left, 2)} {'+' if size else '-'} {_frac(right, 2)}"
    inside = f"|{p} - x|" if size else f"({p} - x)"
    why = f"Two triangles, cut at {p}: {_f(parts)}." + (" With the absolute value, both count as positive." if size else " The one below the axis counts as negative.")
    top, other = (left + right, left - right) if size else (left - right, left + right)
    return _fraction_answer(INTEGRAL, _between(0, b, inside), top, 2, [(other, 2), (-top, 2), (top, 1), (b * b, 2)], why)


def _int_edge(rng: Rng) -> Made:
    a, n, flip, kind = rng.int(0, 5), rng.int(1, 4), rng.int(0, 1), rng.int(0, 3)
    tex = ["\\cos({})", "\\sin({})", "e^{{{}}}", "\\sqrt{{1 + {}}}"][kind]
    plain = ["cos({})", "sin({})", "e^({})", "sqrt(1 + {})"][kind]
    power = [2, 1, 2, 3][kind]
    inside, edge = ("t" if power == 1 else f"t^{power}"), _term(1, n)
    whole, sign, front = _term(1, n * power), "-" if flip else "", "" if n == 1 else _term(n, n - 1)
    given = _between(edge, a, tex.format(inside), "t") if flip else _between(a, edge, tex.format(inside), "t")
    right = f"{sign}{front}{tex.format(whole)}"
    accept = f"{sign}{front + '*' if front else ''}{plain.format(whole)}"
    why = f"The area grows as fast as the curve is high at its edge, {_f(edge)}."
    why += f" The chain rule adds the factor {_f(front)}." if front else ""
    why += f" {_f('x')} is at the bottom, so there is a minus sign." if flip else ""
    wrong = [f"{'' if flip else '-'}{front}{tex.format(whole)}", f"{sign}{tex.format(whole)}", f"{sign}{front}{tex.format('x' if power == 1 else f'x^{power}')}",
             f"{'' if flip else '-'}{tex.format(whole)}", f"{sign}{n + 1}{tex.format(whole)}", f"{sign}x{tex.format(whole)}"]
    return _math("What is this derivative?", f"\\frac{{d}}{{dx}} {given}", right, accept, _without(wrong, right), why)


def _int_value(rng: Rng) -> Made:
    a, b, c, low = rng.int(-3, 3), _nonzero(rng, -5, 5), rng.int(-9, 9), rng.int(-2, 2)
    high = low + rng.int(1, 3)
    value = lambda x: a * x ** 3 + b * x * x + c * x  # noqa: E731
    right = value(high) - value(low)
    why = f"{_f(f'F(x) = {_poly(a, b, c, 0)}')}, and {_f(f'F({high}) - F({low}) = {value(high)} - {_signed(value(low))}')}."
    slope = lambda x: 3 * a * x * x + 2 * b * x + c  # noqa: E731
    return _whole(INTEGRAL, _between(low, high, f"({_poly(3 * a, 2 * b, c)})"), right, _without([value(high) + value(low), -right, slope(high) - slope(low), value(high)], right), why)


def _int_log(rng: Rng) -> Made:
    m, a, k = rng.int(1, 6), rng.int(1, 6), rng.int(2, 7)
    front = _in_front(m)
    first = f"{front}\\ln {k * a} - {front}\\ln {a}"
    why = f"The antiderivative is {_f(f'{front}{chr(92)}ln|x|')}, and {_f(f'{first} = {front}{chr(92)}ln {_over(k * a, a)}')}."
    return _math(INTEGRAL, _between(a, k * a, _tall(str(m), "x")), f"{front}\\ln {k}", f"{front}ln({k})",
                 _without([f"{front}\\ln {k * a}", f"{front}\\ln {k * a - a}", f"{m + 1}\\ln {k}", f"-{front}\\ln {k}"], f"{front}\\ln {k}"), why)


def _int_inside(rng: Rng) -> Made:
    a, b, kind = rng.int(2, 9), rng.int(0, 9), rng.int(0, 2)
    inside = _poly(a, b)
    if kind == 2:
        given, up, down, accept = f"e^{{{inside}}}", f"e^{{{inside}}}", "", f"e^({inside})/{a}"
    else:
        given, up, down = (f"\\cos({inside})", f"\\sin({inside})", "") if kind == 0 else (f"\\sin({inside})", f"\\cos({inside})", "-")
        accept = f"{down}{'sin' if kind == 0 else 'cos'}({inside})/{a}"
    part = _tall("1", str(a))
    why = f"The slope of the inside, {_f(inside)}, is {a}. So divide by {a}."
    return _family(given, f"{down}{part}{up}", accept, [f"{down}{a}{up}", f"{down}{up}", f"{'' if down else '-'}{part}{up}"], why)


def _int_swap(rng: Rng) -> Made:
    p, c, n, m = rng.int(2, 4), _nonzero(rng, -9, 9), rng.int(2, 6), rng.int(1, 3)
    inside = _poly(1, *[0] * (p - 1), c)
    front = _term(p * m * (n + 1), p - 1)
    why = f"With {_f(f'u = {inside}')} and {_f(f'du = {_term(p, p - 1)}{chr(92)}, dx')}, it's {_f(f'{chr(92)}int {m * (n + 1)}u^{n} {chr(92)}, du = {_in_front(m)}u^{n + 1} + C')}."
    right = f"{_in_front(m)}({inside})^{n + 1}"
    wrong = [f"{m * (n + 1)}({inside})^{n + 1}", f"{_in_front(m)}({inside})^{n}", f"{_term(m, p)}({inside})^{n + 1}", f"{p * m}({inside})^{n + 1}"]
    return _family(f"{front}({inside})^{n}", right, right, wrong, why)


def _int_limits(rng: Rng) -> Made:
    b, c, k = rng.int(1, 4), rng.int(1, 9), rng.int(1, 3)
    low, high = c, b * b + c
    right = k * (high * high - low * low)
    swapped = f"{_between(low, high, f'{2 * k}u', 'u')} = {_in_front(k)}({high}^2 - {low}^2)"
    why = f"With {_f(f'u = x^2 + {c}')}, the limits become {low} and {high}: {_f(swapped)}."
    return _whole(INTEGRAL, _between(0, b, f"{4 * k}x(x^2 + {c})"), right, _without([k * b * b, 2 * right, k * high * high, k * (b * b - c * c)], right), why)


def _int_area(rng: Rng) -> Made:
    p, w = rng.int(-4, 3), rng.int(1, 6)
    q = p + w
    line = _poly(p + q, -p * q)
    height = "(-x^2)" if line == "0" else f"({line} - x^2)"
    why = f"They meet at {_f(str(p))} and {_f(str(q))}, and the line is above the parabola there: {_f(_between(p, q, height))}."
    return _fraction_answer("How large is the area between these two curves?", f"y = x^2, \\qquad y = {line}", w ** 3, 6, [(w ** 3, 3), (w ** 3, 2), (w * w, 6), (-w ** 3, 6)], why)


def _int_average(rng: Rng) -> Made:
    a, b, k = rng.int(1, 3), _nonzero(rng, -6, 6), rng.int(2, 5)
    whole = a * k ** 3 + b * k * k
    right = a * k * k + b * k
    why = f"The integral is {_f(str(whole))}. Divide it by the width, {k}."
    return _whole(f"What is the average value of this function from 0 to {k}?", f"f(x) = {_poly(3 * a, 2 * b, 0)}", right,
                  _without([whole, (3 * a * k * k + 2 * b * k) // 2, 3 * a * k + 2 * b, 6 * a * k + 2 * b], right), why)


def _int_tank(rng: Rng) -> Made:
    start, a, b, t = 10 * rng.int(1, 9), rng.int(2, 12), rng.int(1, 5), rng.int(2, 6)
    come = a * t + b * t * t
    rate = _poly(2 * b, a, letter="t")
    why = f"{_f(_between(0, t, f'({rate})', 't') + f' = {come}')} liters run in, and {start} were there before."
    ask = f"A tank holds {start} liters. Water runs in at this many liters per minute. How many liters are in it after {t} minutes?"
    return _whole(ask, f"r(t) = {rate}", start + come, _without([come, start + t * (a + 2 * b * t), start + a + 2 * b * t, start + a * t], start + come), why)


def _int_walk(rng: Rng) -> Made:
    p, more, far = rng.int(1, 5), rng.int(1, 5), rng.int(0, 1)
    end = p + more
    on, back = p * p, more * more
    start = f"You walk along a street with this velocity, in meters per second, from {_f('t = 0')} to {_f(f't = {end}')}."
    ask = "How many meters do you walk altogether?" if far else "How many meters from the start are you then? Behind the start counts as negative."
    why = f"Until {_f(f't = {p}')} you walk {on} m forward, and then {back} m back. " + ("Both count." if far else "The way back is subtracted.")
    right, other = (on + back, on - back) if far else (on - back, on + back)
    return _whole(f"{start} {ask}", f"v(t) = {2 * p} - 2t", right, _without([other, on, back, 2 * p - 2 * end], right), why)


ROUND_X = "The area between this curve and the x-axis, from {} to {}, spins around the {}-axis. How large is the volume?"


def _times_e(*coefs: int) -> tuple[str, str]:
    """``(2x - 3)e^x`` as TeX and as somebody types it."""
    p = _poly(*coefs)
    return (f"({p})e^x" if " " in p else f"{p}e^x"), f"({p})*e^x"


def _itg_exp(rng: Rng) -> Made:
    a, b = _nonzero(rng, -5, 5), _nonzero(rng, -9, 9)
    given, (right, accept) = _times_e(a, b)[0], _times_e(a, b - a)
    left = f"{given} - \\int {'-' if a == -1 else _in_front(a)}e^x \\, dx"
    why = f"By parts. {_f(_poly(a, b))} gets the derivative, and {_f('e^x')} stays as it is: {_f(left)}."
    return _family(given, right, accept, [_times_e(a, b + a)[0], given, _times_e(a, b - 2 * a)[0], _times_e(2 * a, b)[0], _times_e(a, b + 2 * a)[0]], why)


def _itg_wave(rng: Rng) -> Made:
    m, k, cosine = rng.int(1, 4), rng.int(1, 4), rng.int(0, 1)
    x, name, other, sign = f"{_in_front(k)}x", "cos" if cosine else "sin", "sin" if cosine else "cos", "" if cosine else "-"
    first, second = f"{_in_front(m * k)}x\\{other} {x}", f"{_in_front(m)}\\{name} {x}"
    why = f"By parts. The {_f('x')} gets the derivative and goes away, and {_f(chr(92) + name + ' ' + x)} is integrated twice."
    wrong = [f"{'-' if cosine else ''}{first} + {second}", f"{sign}{first} - {second}", f"{sign}{first}", f"{sign}{_in_front(m * k * k)}x\\{other} {x} + {second}"]
    accept = f"{sign}{m * k}x*{other}({x}) + {_in_front(m)}{name}({x})"
    return _family(f"{_in_front(m * k * k)}x\\{name} {x}", f"{sign}{first} + {second}", accept, wrong, why)


def _itg_ln(rng: Rng) -> Made:
    n, m = rng.int(0, 5), rng.int(1, 4)
    k = n + 1
    front = _in_front(m) if n == 0 else _term(m * k * k, n)
    first, last = _term(m * k, k), _term(m, k)
    why = f"By parts. {_f(chr(92) + 'ln x')} gets the derivative, and {_f(front or '1')} is integrated to {_f(first)}. That leaves {_f(f'{chr(92)}int {_term(m * k, n)} {chr(92)}, dx')}."
    wrong = [f"{first}\\ln x + {last}", f"{first}\\ln x", f"{first}\\ln x - {first}", f"{last}\\ln x - {last}", _term(m * k, n), f"{_term(m * k, k + 1)}\\ln x - {last}"]
    return _family(f"{front}\\ln x", f"{first}\\ln x - {last}", f"{first}*ln(x) - {last}", wrong, why)


def _itg_twice(rng: Rng) -> Made:
    a, b, c = rng.int(1, 3), _nonzero(rng, -6, 6), rng.int(-6, 6)
    given = _times_e(a, b, c)[0]
    right, accept = _times_e(a, b - 2 * a, c - b + 2 * a)
    signs = f"({_poly(a, b, c)}) - ({_poly(2 * a, b)}) + {2 * a}"
    why = f"By parts, twice. The derivatives of the polynomial get the signs plus, minus, plus: {_f(signs)}."
    wrong = [_times_e(a, b + 2 * a, c + b + 2 * a)[0], _times_e(a, b - 2 * a, c - b)[0], given, _times_e(a, b - 2 * a, c)[0], _times_e(a, b - a, c - b + a)[0]]
    return _family(given, right, accept, wrong, why)


def _itg_odd(rng: Rng) -> Made:
    m, n, cosine, cube = rng.int(1, 5), rng.int(2, 6), rng.int(0, 1), rng.int(0, 1)
    name, other = ("cos", "sin") if cosine else ("sin", "cos")
    k = _in_front(m)
    if cube:
        up, down = ("", "-") if cosine else ("-", "+")
        first, last = f"{up}{3 * m}\\{other} x", f"{k}\\{other}^3 x"
        wrong = [f"{first} {'+' if cosine else '-'} {last}", f"{'-' if cosine else ''}{3 * m}\\{other} x {'+' if cosine else '-'} {last}", f"{_in_front(3 * m)}\\{name}^4 x", f"{first} {down} {3 * m}\\{other}^3 x"]
        why = f"Split off one {'cosine' if cosine else 'sine'}, and turn the other two around: {_f(f'{chr(92)}{name}^2 x = 1 - {chr(92)}{other}^2 x')}. Then {_f(f'u = {chr(92)}{other} x')}."
        return _family(f"{3 * m}\\{name}^3 x", f"{first} {down} {last}", f"{up}{3 * m}{other}(x) {down} {_in_front(m)}{other}(x)^3", wrong, why)
    sign = "-" if cosine else ""
    why = f"With {_f(f'u = {chr(92)}{name} x')}, the {_f(f'{chr(92)}{other} x')} is {'minus ' if cosine else ''}its slope, so it's a power of u."
    wrong = [f"{'' if cosine else '-'}{k}\\{name}^{n + 1} x", f"{sign}{m * (n + 1)}\\{name}^{n + 1} x", f"{sign}{k}\\{other}^{n + 1} x", f"{sign}{k}\\{name}^{n} x"]
    return _family(f"{m * (n + 1)}\\{name}^{n} x \\{other} x", f"{sign}{k}\\{name}^{n + 1} x", f"{sign}{_in_front(m)}{name}(x)^{n + 1}", wrong, why)


def _itg_even(rng: Rng) -> Made:
    m, n, k, cosine = rng.int(1, 9), rng.int(1, 4), rng.int(1, 4), rng.int(0, 1)
    name, end = "cos" if cosine else "sin", _of_pi(k, 1)
    x = f"{_in_front(n)}x"
    why = f"The square of a wave is {_f(_frac(1, 2))} on average, and the square makes whole waves here. So it's {_f(f'{2 * m} {DOT} {_frac(1, 2)} {DOT} {end}')}."
    return _pi_answer(INTEGRAL, _between(0, end, f"{2 * m}\\{name}^2 {x}"), (m * k, 1), [(2 * m * k, 1), (m * k, 2), (m, 1), (m * k, n)], why)


def _itg_arc(rng: Rng) -> Made:
    a, m, root = rng.int(2, 9), rng.int(1, 9), rng.int(0, 1)
    k, part = _in_front(m), _tall("x", str(a))
    name, other = ("arcsin", "arctan") if root else ("arctan", "arcsin")
    given = _tall(str(m), f"\\sqrt{{{a * a} - x^2}}") if root else _tall(str(m * a), f"x^2 + {a * a}")
    swap = f"x = {a}\\{'sin' if root else 'tan'} w"
    left = "w" if m == 1 else f"{m}w"
    why = f"With {_f(swap)}, only {_f(f'{left} + C')} is left."
    wrong = [f"{k}\\{other} {part}", f"{k}\\{name} x", f"{m * a}\\{name} {part}", f"{_frac(m, a)}\\{name} {part}"]
    return _family(given, f"{k}\\{name} {part}", f"{_in_front(m)}{name}(x/{a})", wrong, why)


def _itg_circle(rng: Rng) -> Made:
    a, m, half = rng.int(2, 9), rng.int(1, 4), rng.int(0, 1)
    why = f"{_f(f'y = {ROOT}{{{a * a} - x^2}}')} is the upper half of a circle with the radius {a}. This is {'all of that half' if half else 'a quarter of the circle'}" + (f", {m} times." if m > 1 else ".")
    right = (m * a * a, 2 if half else 4)
    return _pi_answer(INTEGRAL, _between(-a if half else 0, a, f"{_in_front(m)}\\sqrt{{{a * a} - x^2}}"), right, [(m * a * a, 1), (m * a, 2), (m * a * a, 4 if half else 2), (m * a, 1)], why)


def _logs(a: int, p: int, b: int, q: int) -> tuple[str, str]:
    """``2ln|x - 3| - ln|x + 1|`` as TeX and as somebody types it."""
    first, last = _poly(1, -p), _poly(1, -q)
    k, sign, m = "-" if a == -1 else _in_front(a), "-" if b < 0 else "+", _in_front(abs(b))
    return f"{k}\\ln|{first}| {sign} {m}\\ln|{last}|", f"{k}ln(abs({first})) {sign} {m}ln(abs({last}))"


def _itg_apart(rng: Rng) -> Made:
    p, a, b = _nonzero(rng, -6, 6), _nonzero(rng, -5, 5), _nonzero(rng, -5, 5)
    q = p + rng.int(1, 5) or 7
    first, last = _poly(1, -p), _poly(1, -q)
    right, accept = _logs(a, p, b, q)
    parts = f"{_over(a, first)} {'-' if b < 0 else '+'} {_over(abs(b), last)}"
    wrong = [_logs(b, p, a, q)[0], _logs(-a, p, -b, q)[0], _logs(a, p, -b, q)[0], _logs(a, -p, b, -q)[0], _logs(a + b if a + b else a, p, 1, q)[0]]
    return _family(_tall(_poly(a + b, -a * q - b * p), f"({first})({last})"), right, accept, wrong, f"Take it apart: {_f(parts)}. Each piece becomes a logarithm.")


def _itg_trapezoid(rng: Rng) -> Made:
    n, w = rng.int(3, 5), 2 * rng.int(1, 3)
    heights = [rng.int(1, 12) for _ in range(n + 1)]
    ends, middle = heights[0] + heights[-1], sum(heights[1:-1])
    right = w * ends // 2 + w * middle
    why = f"The first and the last one count half: {_f(f'{w} {DOT} ({_frac(ends, 2)} + {middle})')}."
    ask = f"Somebody measures the speed of a boat every {w} seconds, in meters per second: {', '.join(map(str, heights))}. About how many meters did it travel? Use the trapezoid rule."
    return _length(ask, right, _without([w * (ends + middle), w * middle, right // w, w * (ends + 2 * middle)], right), why)


def _itg_simpson(rng: Rng) -> Made:
    w = rng.pick((3, 6))
    h = [rng.int(1, 12) for _ in range(5)]
    odd, ends = h[1] + h[3], h[0] + h[4]
    total = ends + 4 * odd + 2 * h[2]
    right = w * total // 3
    places = ", ".join(str(w * k) for k in range(5))
    ask = f"A curve has the heights {', '.join(map(str, h))} at x = {places}. About how large is the area under it? Use Simpson's rule."
    why = f"The heights count 1, 4, 2, 4 and 1 times, and all of it is multiplied by {_f(_over(w, 3))}: {_f(f'{w // 3} {DOT} {total}')}."
    return _length(ask, right, _without([w * total, w * (ends + 2 * odd + 4 * h[2]) // 3, w * (ends + odd + h[2]), w * (odd + h[2])], right), why)


def _itg_endless(rng: Rng) -> Made:
    p, n, k = rng.int(1, 6), rng.int(2, 4), rng.int(1, 9)
    m = n - 1
    why = f"The antiderivative {_f(_over(-k, _term(m, m)))} goes to 0 far out. So only its value at {p} is left, with the sign turned around."
    return _fraction_answer(INTEGRAL, _between(p, "\\infty", _over_power(k, n)), k, m * p ** m, [(k, p ** n), (-k, m * p ** m), (k * m, p ** m), (k, n * p ** m), (k, n * p ** n)], why)


def _itg_fade(rng: Rng) -> Made:
    a, b, more = rng.int(1, 12), rng.int(2, 9), rng.int(0, 1)
    right = a * b * b if more else a * b
    why = f"Integrating {_f(f'e^{{-x/{b}}}')} brings the factor {_f(str(-b))}, and far out everything goes to 0." + (f" By parts, that happens twice: {_f(f'{a} {DOT} {b}^2')}." if more else f" So it's {_f(f'{a} {DOT} {b}')}.")
    return _whole(INTEGRAL, _between(0, "\\infty", f"{_in_front(a)}{'x' if more else ''}e^{{-x/{b}}}"), right, _without([a, a * b if more else a * b * b, -right, a * b ** 3 if more else a + b], right), why)


def _itg_wall(rng: Rng) -> Made:
    c, a, k = rng.int(0, 9), rng.int(1, 6), rng.int(1, 9)
    inside, right = _poly(1, -c), 2 * k * a
    why = f"There's a wall at {c}, so come closer and closer to it. {_f(f'{2 * k}{ROOT}{{{inside}}}')} goes to 0 there, and it's {right} at the other end."
    return _whole(INTEGRAL, _between(c, c + a * a, _tall(str(k), f"\\sqrt{{{inside}}}")), right, _without([k * a, 4 * k * a, 2 * k * a * a, -right], right), why)


def _itg_slice(rng: Rng) -> Made:
    a, b, h = rng.int(1, 5), rng.int(1, 5), rng.int(2, 6)
    n = a * b * h ** 3
    ask = f"A solid reaches from {_f('x = 0')} to {_f(f'x = {h}')}. Its slice at x is a rectangle with these two sides. How large is the volume?"
    why = f"The slice has the area {_f(_term(a * b, 2))}. Add up all the slices: {_f(_between(0, h, _term(a * b, 2)))}."
    return _fraction_answer(ask, f"{_term(a, 1)}, \\qquad {_term(b, 1)}", n, 3, [(n, 1), (n, 2), (a * b * h * h, 2), ((a + b) * h * h, 1)], why)


def _itg_disc(rng: Rng) -> Made:
    a, b, power = rng.int(1, 5), rng.int(1, 4), rng.int(0, 2)
    given, square, right = ((f"\\sqrt{{{_term(a, 1)}}}", _term(a, 1), (a * b * b, 2)), (_term(a, 1), _term(a * a, 2), (a * a * b ** 3, 3)), (_term(a, 2), _term(a * a, 4), (a * a * b ** 5, 5)))[power]
    n, d = right
    why = f"Each slice is a disc. The square of its radius is {_f(square)}, so it's {_f(f'{PI}{_between(0, b, square)}')}."
    return _pi_answer(ROUND_X.format(0, b, "x"), f"y = {given}", right, [(n, 1), (2 * n, d), (n, d + 1), (n, 2 * d)], why)


def _itg_ring(rng: Rng) -> Made:
    k, c = rng.int(1, 4), rng.int(0, 5)
    n = 2 * k ** 5 + 5 * c * k ** 3
    line, curve = _poly(k, c), _poly(1, 0, c)
    whole = _between(0, k, f"\\left(({line})^2 - ({curve})^2\\right)")
    why = f"They meet at 0 and {k}. Each slice is a disc with a hole: {_f(PI + whole)}."
    return _pi_answer("The area between these two curves spins around the x-axis. How large is the volume?", f"y = {line}, \\qquad y = {curve}", (n, 15), [(k ** 5, 30), (n, 5), (n, 3), (2 * n, 15)], why)


def _itg_shell(rng: Rng) -> Made:
    a, n, b = rng.int(1, 5), rng.int(1, 3), rng.int(1, 4)
    top = a * b ** (n + 2)
    why = f"Cut it into shells. Each is {_f(f'2{PI} x')} around and {_f(_term(a, n))} high: {_f(f'2{PI}{_between(0, b, _term(a, n + 1))}')}."
    return _pi_answer(ROUND_X.format(0, b, "y"), f"y = {_term(a, n)}", (2 * top, n + 2), [(top, n + 2), (2 * top, n + 1), (2 * a * b ** (n + 1), n + 1), (a * a * b ** (2 * n + 1), 2 * n + 1)], why)


def _itg_long(rng: Rng) -> Made:
    c, p, more = rng.int(0, 9), rng.int(1, 4), rng.int(1, 4)
    q = p + more
    low, high, n = c + p * p - 1, c + q * q - 1, 2 * (q ** 3 - p ** 3)
    inside = "x" if c == 0 else f"({_poly(1, -c)})"
    why = f"The square of the slope is {_f(_poly(1, -c))}, so under the root is {_f(_poly(1, 1 - c))}: {_f(_between(low, high, f'{ROOT}{{{_poly(1, 1 - c)}}}'))}."
    return _fraction_answer(f"How long is this curve from {_f(f'x = {low}')} to {_f(f'x = {high}')}?", f"y = \\frac{{2}}{{3}}{inside}^{{3/2}}", n, 3, [(n, 2), (n, 1), (2 * q ** 3, 3), (high - low, 1), (n + 2 * p ** 3, 3)], why)


def _itg_spring(rng: Rng) -> Made:
    half, d, a, more = 5 * rng.int(1, 12), rng.int(1, 3), rng.int(0, 2), rng.int(1, 3)
    k, b = 2 * half, a + more
    right = half * (b * b - a * a)
    work = f"{_between(a, b, f'{k}x')} = {half}({b}^2 - {a}^2)"
    why = f"The force is {_f(f'{k}x')}, so the work is {_f(work)}."
    ask = f"It takes {k * d} newtons to hold a large spring that is stretched by {d} m. How many joules does it take to stretch it from {a} m to {b} m?"
    return _length(ask, right, _without([2 * right, half * more * more, k * more, half * d * (b * b - a * a)], right), why)


def _itg_rope(rng: Rng) -> Made:
    half, size, load = rng.int(1, 10), rng.int(3, 20), 10 * rng.int(0, 9)
    right = half * size * size + load * size
    start = f"A chain hangs down from a roof. It is {size} m long and weighs {2 * half} newtons per meter."
    why = f"A piece x meters down has x meters to go: {_f(_between(0, size, f'{2 * half}x') + f' = {half * size * size}')}." + (f" The bucket adds {_f(f'{load} {DOT} {size} = {load * size}')}." if load else "")
    ask = f"{start}{f' A bucket of {load} newtons hangs at its end.' if load else ''} How many joules does it take to pull it all up?"
    return _length(ask, right, _without([2 * half * size * size + load * size, half * size * size, half * size + load, 2 * half * size + load], right), why)


def _itg_balance(rng: Rng) -> Made:
    b, n, k = rng.int(1, 12), rng.int(1, 4), rng.int(1, 6)
    parts = _tall(_between(0, b, _term(k, n + 1)), _between(0, b, _term(k, n)))
    ask = f"Take the area between this curve and the x-axis from 0 to {b}. What is the x of its balance point?"
    return _fraction_answer(ask, f"y = {_term(k, n)}", b * (n + 1), n + 2, [(b, 2), (b * (n + 2), n + 3), (b, n + 2), (b * n, n + 1)], f"Every strip counts with its height, and then you divide by the area: {_f(parts)}.")


def _itg_polar(rng: Rng) -> Made:
    a, name, leaf = rng.int(1, 8), rng.pick(("sin", "cos")), rng.int(0, 1)
    if leaf:
        n = rng.int(2, 5)
        why = f"One leaf takes the angle {_f(_of_pi(1, n))}. Half of {_f('r^2')}, added up over it, is {_f(_over(a * a, 4))} times that angle."
        return _pi_answer("How large is one leaf of this rose?", f"r = {_in_front(a)}\\{name} {n}\\theta", (a * a, 4 * n), [(a * a, 2 * n), (a * a, 4), (a * a, n), (a, 4 * n)], why)
    b = rng.int(1, a)
    why = f"Add up {_f(_tall('r^2', '2'))} over a full turn. The wave alone cancels, and its square is {_f(_frac(1, 2))} on average: {_f(f'{PI}({a}^2 + {_over(b * b, 2)})')}."
    return _pi_answer("How large is the area inside this curve?", f"r = {a} + {_in_front(b)}\\{name} \\theta", (2 * a * a + b * b, 2), [(a * a, 1), (a * a + b * b, 1), (2 * a * a + b * b, 1), (2 * a * a + b * b, 4)], why)


WORTH = "What does this series add up to?"
SERIES_ENDS = ("It converges absolutely", "It converges, but only because of its signs", "It diverges, because its terms don't go to 0", "It diverges, even though its terms go to 0")


def _series(term: str, start: int = 1) -> str:
    return f"\\sum_{{k={start}}}^{{\\infty}} {term}"


def _ser_geometric(rng: Rng) -> Made:
    a, q, start, sign = rng.int(1, 9), rng.int(2, 6), rng.int(0, 2), rng.pick([1, 1, -1])
    p = rng.int(1, q - 1)
    while math.gcd(p, q) > 1:
        p -= 1
    r = _frac(sign * p, q)
    first = (a * (sign * p) ** start, q ** start)
    n, d = first[0] * q, first[1] * (q - sign * p)
    why = f"It's geometric with the factor {_f(r)}, and the first term is {_f(_frac(*first))}: {_f(f'{_frac(*first)} : (1 {_signed_end(-sign * p, q)}) = {_frac(n, d)}')}."
    return _fraction_answer(WORTH, _series(f"{_in_front(a)}\\left({r}\\right)^k", start), n, d, [(a * q, q - sign * p), (a * q, q + sign * p), (first[0], first[1]), (n * p, d * q)], why)


def _signed_end(n: int, d: int) -> str:
    return f"{'-' if n < 0 else '+'} {_frac(abs(n), d)}"


def _ser_telescope(rng: Rng) -> Made:
    c, gap, start = rng.int(1, 9), rng.int(1, 3), rng.int(1, 4)
    left = [start + j for j in range(gap)]
    d = math.prod(left) * gap
    n = c * sum(math.prod(left) // v for v in left)
    kept = " + ".join("1" if v == 1 else _over(1, v) for v in left)
    parts = _over(1, "k") + " - " + _over(1, f"k + {gap}")
    why = f"Up to the factor {_f(_frac(c, gap))}, each term is {_f(parts)}. Nearly everything cancels, and {_f(kept)} is left."
    return _fraction_answer(WORTH, _series(_over(c, f"k(k + {gap})"), start), n, d, [(n * gap, d), (c, gap), (c, start * (start + gap)), (n, d * 2)], why)


def _ser_partial(rng: Rng) -> Made:
    a, kind, n = rng.int(1, 6), rng.int(0, 2), rng.int(2, 4)
    term, values = ((_over(a, "k"), [(a, k) for k in range(1, n + 1)]), (_over(a, "2^k"), [(a, 2 ** k) for k in range(1, n + 1)]), (_over(a, "k^2"), [(a, k * k) for k in range(1, n + 1)]))[kind]
    d = math.prod(v for _, v in values)
    top = sum(a * d // v for _, v in values)
    why = f"Add the first {n} terms: {_f(' + '.join(str(n) if d == 1 else _over(n, d) for n, d in values))}."
    return _fraction_answer(f"What is the partial sum {_f(f's_{n}')} of this series?", _series(term), top, d, [values[-1], (top - a * d // values[-1][1], d), (top * 2, d), (a * n, values[-1][1])], why)


def _ser_sums(rng: Rng) -> Made:
    a, b, c, d = rng.int(1, 9), rng.int(0, 9), rng.int(1, 6), rng.int(1, 9)
    why = f"The value of a series is the limit of its partial sums. Far out, only {_f(_tall(_poly(a, 0, letter='n'), _poly(c, 0, letter='n')))} counts."
    if a * d == b * c:  # all the sums would be the same
        d += 1
    return _fraction_answer("These are the partial sums of a series. What does the series add up to?", f"s_n = {_tall(_poly(a, b, letter='n'), _poly(c, d, letter='n'))}", a, c, [(a + b, c + d), (b, d), (c, a), (0, 1)], why)


def _ser_like(rng: Rng) -> Made:
    m, a, b, c, d = rng.int(0, 3), rng.int(1, 6), rng.int(1, 9), rng.int(1, 6), rng.int(1, 9)
    p = rng.int(1, 4)
    n = m + p
    top = _poly(*([a] + [0] * (m - 1) + [b]), letter="k") if m else str(b)
    bottom = _poly(*([c] + [0] * (n - 1) + [d]), letter="k")
    says = "converges, because p is larger than 1" if p > 1 else "diverges, because p is not larger than 1"
    why = f"Only the highest powers count: {_f('k' if m == 1 else f'k^{m}') if m else 'a number'} above and {_f('k' if n == 1 else f'k^{n}')} below. So the series {says}."
    return _whole(f"Far out, these terms behave like a number times {_f(_over(1, 'k^p'))}. What is p?", _series(_tall(top, bottom)), p, _without([n, m, n + m, -p], p), why)


def _ser_ratio(rng: Rng) -> Made:
    a, b, m = rng.int(1, 9), rng.int(2, 9), rng.int(0, 5)
    if a == b:
        a += 1
    up = "" if m == 0 else "k" if m == 1 else f"k^{m}"
    top = up if a == 1 and up else f"{a}^k" if not up else f"{up} {DOT} {a}^k"
    top = "1" if a == 1 and not up else top
    n, d = _lowest(a, b)
    says = "less than 1, so the series converges" if n < d else "more than 1, so the series diverges"
    why = f"The powers with the exponent {_f('k')} leave {_f(_frac(a, b))}." + (f" The quotient from {_f(up)} goes to 1." if up else "") + f" That's {says}."
    return _fraction_answer(f"Where does the quotient of two terms in a row, {_f(_tall('a_{k+1}', 'a_k'))}, go?", _series(_tall(top, f"{b}^k")), a, b, [(b, a), (1, 1), (0, 1), (a * (m + 1), b), (1, b)], why)


def _ser_root(rng: Rng) -> Made:
    a, b, c, d = rng.int(1, 9), _nonzero(rng, -5, 5), rng.int(1, 9), rng.int(1, 9)
    if a == c:
        c += 1
    says = "less than 1, so the series converges" if a < c else "more than 1, so the series diverges"
    inside = _tall(_poly(a, b, letter="k"), _poly(c, d, letter="k"))
    why = f"The root takes the exponent away, and {_f(inside)} goes to {_f(_frac(a, c))}. That's {says}."
    return _fraction_answer(f"Where does the {_f('k')}th root of the terms go?", _series(f"\\left({inside}\\right)^k", 6), a, c, [(c, a), (b, d), (1, 1), (0, 1), (a + b, c + d)], why)


def _ser_error(rng: Rng) -> Made:
    a, b, power, n = rng.int(1, 5), rng.int(1, 4), rng.int(1, 2), rng.int(3, 12)
    if math.gcd(a, b) > 1:
        b = 1
    below = _poly(a, b, letter="k")
    out = lambda k: (a * k + b) ** power  # noqa: E731
    why = f"The signs take turns and the terms shrink, so the error is smaller than the first term you leave out. That's the one with {_f(f'k = {n}')}: {_f(_over(1, out(n)))}."
    given = _series(_tall("(-1)^k", f"({below})^{power}" if power > 1 else below), 0)
    return _fraction_answer(f"You stop this series after {n} terms. The error is smaller than which number? Give the best one you can be sure of.", given, 1, out(n), [(1, out(n - 1)), (1, out(n + 1)), (1, n), (1, 2 * out(n))], why)


def _ser_sure(rng: Rng) -> Made:
    kind, a, b, c = rng.int(0, 3), rng.int(1, 9), rng.int(2, 6), rng.int(1, 9)
    shape, turns = rng.int(0, 3), rng.int(0, 1)
    sign = "(-1)^k" if turns else ""
    if kind == 0:
        term, why = ((_over(a, f"k^{b}"), f"{_f(_over(1, f'k^{b}'))} is a p-series with p = {b}, and that's more than 1"), (_tall(f"{b}^k", "k!"), f"The quotient of two terms in a row is {_f(_tall(str(b), 'k + 1'))}, and that goes to 0"),
                     (_tall(f"k^{b}", f"{c + 1}^k"), f"The quotient of two terms in a row goes to {_f(_over(1, c + 1))}, and that's less than 1"),
                     (_tall(str(a), f"k^2 + {c}"), f"The terms behave like {_f(_over(a, 'k^2'))}, a p-series with p = 2"))[shape]
        why += ". The signs don't matter for that." if turns else "."
    elif kind == 1:
        sign = "(-1)^k"
        term, like = ((_over(a, _poly(b, c, letter="k")), _over(1, "k")), (_over(a, "\\sqrt{k}"), _over(1, "\\sqrt{k}")), (_tall("k", f"k^2 + {c}"), _over(1, "k")), (_over(a, "\\sqrt[3]{k}"), _over(1, "\\sqrt[3]{k}")))[shape]
        why = f"The signs take turns, and the sizes fall to 0. So it converges. But without the signs, the terms behave like {_f(like)}, and that diverges."
    elif kind == 2:
        term, to = ((_tall(_poly(a, b, letter="k"), _poly(b, c, letter="k")), f"go to {_f(_frac(a, b))}"), (f"\\left({_over(b + 1, b)}\\right)^k", "grow without end"), (_tall(f"{b}^k", f"k^{b}"), "grow without end"), (f"\\sqrt[k]{{{a + 1}}}", "go to 1"))[shape]
        why = f"The sizes of the terms {to}. They would have to go to 0."
    else:
        sign = ""
        term, like = ((_over(a, _poly(b, c, letter="k")), _over(1, "k")), (_over(a, "\\sqrt{k}"), _over(1, "\\sqrt{k}")), (_tall("k", f"{_poly(b, 0, c, letter='k')}"), _over(1, "k")), (_tall("\\sqrt{k}", f"k + {c}"), _over(1, "\\sqrt{k}")))[shape]
        why = f"The terms go to 0, but too slowly. They behave like {_f(like)}, a p-series in which p is not more than 1."
    given = f"{sign} {term}".strip() if not term.startswith("\\frac{1}") or not sign else term.replace("\\frac{1}", "\\frac{(-1)^k}", 1)
    return dict(prompt=f"What is true for this series?\n\n{_f(_series(given))}", right=SERIES_ENDS[kind], wrong=[s for s in SERIES_ENDS if s != SERIES_ENDS[kind]], why=why)


def _centered(c: int) -> str:
    return "x" if c == 0 else f"({_poly(1, -c)})"


def _to_the_k(base: str) -> str:
    return f"{base}^k"


def _ser_radius(rng: Rng) -> Made:
    c, r, m, up = rng.int(-6, 6), rng.int(2, 9), rng.int(-2, 2), rng.int(0, 1)
    power = _to_the_k(_centered(c))
    front, below = [f"{r}^k"] if up else [], [] if up else [f"{r}^k"]
    if m > 0:
        front = ["k" if m == 1 else f"k^{m}", *front]
    if m < 0:
        below = ["k" if m == -1 else f"k^{-m}", *below]
    top = f" {DOT} ".join([*front, power])
    given = _tall(top, f" {DOT} ".join(below)) if below else top
    n, d = (1, r) if up else (r, 1)
    size = "|x|" if c == 0 else f"|{_poly(1, -c)}|"
    far = f"{r}{size}" if up else _tall(size, str(r))
    why = f"The quotient of two terms in a row goes to {_f(far)}. It has to be less than 1." + (" The powers of k don't change that." if m else "")
    return _fraction_answer("What is the radius of convergence?", _series(given), n, d, [(d, n), (r + c, 1), (1, 1), (2 * n, d), (abs(c), 1)], why)


def _ser_interval(rng: Rng) -> Made:
    c, r, m, turns = rng.int(-6, 6), rng.int(1, 6), rng.int(0, 2), rng.int(0, 1)
    low, high = c - r, c + r
    below = f" {DOT} ".join([*({0: [], 1: ["k"], 2: ["k^2"]}[m]), *([f"{r}^k"] if r > 1 else [])])
    top = ("(-1)^k " if turns else "") + _to_the_k(_centered(c))
    left, right = {0: (0, 0), 1: (0, 1) if turns else (1, 0), 2: (1, 1)}[m]
    out = lambda a, p, q, b: f"{a} {'<=' if p else '<'} x {'<=' if q else '<'} {b}"  # noqa: E731
    shown = lambda *v: out(*v).replace("<=", "\\le")  # noqa: E731
    wrong = [shown(low, p, q, high) for p in (0, 1) for q in (0, 1)]
    ends = ("At both ends, the terms don't go to 0.", f"At {_f(str(high if turns else low))} the signs take turns, so that end belongs to it. At the other end, it's the harmonic series.", f"At both ends, the sizes are {_f(_over(1, 'k^2'))}, so both belong to it.")[m]
    why = f"The center is {_f(str(c))} and the radius is {r}. {ends}"
    return _math(f"For which {_f('x')} does this series converge?", _series(_tall(top, below) if below else top), shown(low, left, right, high), out(low, left, right, high), _without(wrong, shown(low, left, right, high)), why)


def _ser_function(rng: Rng) -> Made:
    c, square, turns, m = rng.int(1, 9), rng.int(1, 2), rng.int(0, 1), rng.int(0, 2)
    if c == 1 and m == 0:
        m = 1
    power = "" if c == 1 else f"{c}^k "
    up = f"x^{{{_poly(square, m, letter='k')}}}"
    top = {0: "1", 1: "x", 2: "x^2"}[m]
    inside = _term(c, square)
    right = lambda s, t, i: _tall(t, f"1 {s} {i}")  # noqa: E731
    sign, other = ("+", "-") if turns else ("-", "+")
    why = f"It's geometric. The first term is {_f(top)} and the factor is {_f(('-' if turns else '') + inside)}."
    wrong = [right(other, top, inside), right(sign, "1" if m else "x", inside), right(sign, top, _term(c + 1, square)), right(sign, top, _term(c, 3 - square))]
    return _math("Which function is this, close to 0?", _series(f"{'(-1)^k ' if turns else ''}{power}{up}", 0), right(sign, top, inside), f"{top}/(1 {sign} {inside})", wrong, why)


def _ser_known(rng: Rng) -> Made:
    kind, a = rng.int(0, 3), rng.int(2, 9)
    if kind == 0:
        a *= rng.pick([1, -1])
        given, right, accept, wrong = _tall(f"{a}^k" if a > 0 else f"({a})^k", "k!"), f"e^{{{a}}}", f"e^{a}" if a > 0 else f"e^({a})", [f"e^{{{-a}}}", f"{a}e", f"e^{{{a}}} - 1", f"\\ln {abs(a)}"]
        why = f"It's the series of {_f('e^x')}, with {_f(f'x = {a}')}."
        return _math(WORTH, _series(given, 0), right, accept, wrong, why)
    if kind == 3:
        given, right, accept = _over(1, f"k {DOT} {a}^k"), f"\\ln {_frac(a, a - 1)}", f"ln({a}/{a - 1})"
        why = f"It's the series of {_f(f'-{chr(92)}ln(1 - x)')}, with {_f(f'x = {_over(1, a)}')}."
        return _math(WORTH, _series(given), right, accept, [f"\\ln {a}", f"\\ln {_frac(a + 1, a)}", f"e^{{{_frac(1, a)}}}", f"-\\ln {_frac(a, a - 1)}"], why)
    name, other = ("cos", "sin") if kind == 1 else ("sin", "cos")
    up = "2k" if kind == 1 else "2k + 1"
    given = _tall(f"(-1)^k {DOT} {a}^{{{up}}}", f"({up})!")
    why = f"Only {'even' if kind == 1 else 'odd'} powers and factorials, with signs that take turns: it's the {'cosine' if kind == 1 else 'sine'} of {a}."
    return _math(WORTH, _series(given, 0), f"\\{name} {a}", f"{name}({a})", [f"\\{other} {a}", f"-\\{name} {a}", f"e^{{{-a}}}", f"\\{name} {a * a}"], why)


def _ser_weighted(rng: Rng) -> Made:
    a, q = rng.int(1, 9), rng.int(2, 7)
    p = rng.int(1, q - 1)
    while math.gcd(p, q) > 1:
        p -= 1
    n, d, rule = a * p * q, (q - p) ** 2, "\\sum k x^k = " + _tall("x", "(1 - x)^2")
    why = f"The derivative of the geometric series gives {_f(rule)}. Put in {_f(f'x = {_frac(p, q)}')}" + (f", and multiply by {a}." if a > 1 else ".")
    return _fraction_answer(WORTH, _series(f"{_in_front(a)}k \\left({_frac(p, q)}\\right)^k"), n, d, [(a * q, q - p), (a * p, q - p), (a * q * q, d), (a * p, d)], why)


def _ser_front(rng: Rng) -> Made:
    kind, a, n = rng.int(0, 4), rng.int(1, 5), rng.int(2, 5)
    if kind == 1:
        n = 2 * rng.int(1, 2) + 1
    if kind == 2:
        n = 2 * rng.int(1, 2)
    x = f"{_in_front(a)}x"
    fact = math.factorial(n)
    turn = -1 if n in (2, 3) else 1
    given, top, bottom, rule = ((f"e^{{{x}}}", a ** n, fact, "e^u = 1 + u + \\frac{u^2}{2!} + \\frac{u^3}{3!} + \\dots"), (f"\\sin {x}", turn * a ** n, fact, "\\sin u = u - \\frac{u^3}{3!} + \\frac{u^5}{5!} - \\dots"),
                                (f"\\cos {x}", turn * a ** n, fact, "\\cos u = 1 - \\frac{u^2}{2!} + \\frac{u^4}{4!} - \\dots"), (f"\\ln(1 + {x})", (-1) ** (n + 1) * a ** n, n, "\\ln(1 + u) = u - \\frac{u^2}{2} + \\frac{u^3}{3} - \\dots"),
                                (_over(1, f"1 + {x}"), (-1) ** n * a ** n, 1, "\\frac{1}{1 + u} = 1 - u + u^2 - u^3 + \\dots"))[kind]
    why = f"{_f(rule)}" + (f", with {_f(f'u = {x}')}." if a > 1 else ", with x for u.")
    return _fraction_answer(f"This function is written as a power series around 0. Which number stands in front of {_f(f'x^{n}')}?", given, top, bottom, [(-top, bottom), (top, bottom * n), (1, bottom), (a, bottom), (top, 1)], why)


def _ser_copy(rng: Rng) -> Made:
    kind, a = rng.int(0, 4), _nonzero(rng, -4, 4)
    x = _term(a, 1)
    given, second, first, zero = ((f"e^{{{x}}}", (a * a, 2), a, 1), (f"\\cos {_term(abs(a), 1)}", (-a * a, 2), 0, 1), (f"\\ln({_poly(a, 1)})", (-a * a, 2), a, 0), (_over(1, f"1 {'-' if a > 0 else '+'} {_term(abs(a), 1)}"), (a * a, 1), a, 1),
                                  (f"\\sqrt{{1 {'-' if a < 0 else '+'} {2 * abs(a)}x}}", (-a * a, 2), a, 1))[kind]
    out = lambda z, o, s: " ".join([*([str(z)] if z else []), *([_joined(o, "x", bool(z))] if o else []), _joined_over(s, bool(z or o))])  # noqa: E731
    wrong = [out(zero, first, (-second[0], second[1])), out(zero, first, (2 * second[0], second[1])), out(zero, -first or 1, second), out(1 - zero, first, second), out(zero, first, (second[0], 2 * second[1]))]
    right = out(zero, first, second)
    why = f"At 0, the function is {zero}, its slope is {first}, and its second derivative is {_frac(2 * second[0], second[1])}. The last one is divided by {_f('2!')}."
    return _math("What is the Taylor polynomial of degree 2 at 0?", given, right, re.sub(r"\\frac\{(.+)\}\{(.+)\}", r"\1/\2", right), wrong, why)


def _joined(k: int, what: str, more: bool) -> str:
    """A term for the end of a sum: ``- 3x``. Without anything before it, it's ``-3x``."""
    size = f"{_in_front(abs(k))}{what}"
    return f"{'-' if k < 0 else '+'} {size}" if more else f"{'-' if k < 0 else ''}{size}"


def _joined_over(q: tuple[int, int], more: bool) -> str:
    n, d = _lowest(*q)
    size = _term(abs(n), 2) if d == 1 else _tall(_term(abs(n), 2), str(d))
    return f"{'-' if n < 0 else '+'} {size}" if more else f"{'-' if n < 0 else ''}{size}"


def _ser_center(rng: Rng) -> Made:
    c, zero, first, half = _nonzero(rng, -5, 5), _nonzero(rng, -9, 9), _nonzero(rng, -9, 9), _nonzero(rng, -5, 5)
    base = f"({_poly(1, -c)})"
    out = lambda z, o, s, b: f"{z} {_joined(o, b, True)} {_joined(s, f'{b}^2', True)}"  # noqa: E731
    right = out(zero, first, half, base)
    given = f"f({c}) = {zero}, \\quad f'({c}) = {first}, \\quad f''({c}) = {2 * half}"
    why = f"Divide the second derivative by {_f('2!')}. The powers are powers of {_f(_poly(1, -c))}, the distance from the center."
    wrong = [out(zero, first, 2 * half, base), out(zero, first, half, "x"), out(zero, first, half, f"({_poly(1, c)})"), out(zero, first, -half, base)]
    return _math(f"What is the Taylor polynomial of degree 2 at {_f(str(c))}?", given, right, right.replace(")(", ")*("), wrong, why)


def _ser_back(rng: Rng) -> Made:
    cs = [_nonzero(rng, -9, 9) for _ in range(4)]
    n = rng.int(2, 3)
    right = cs[n] * math.factorial(n)
    given = f"f(x) = {cs[0]} {_joined(cs[1], 'x', True)} {_joined(cs[2], 'x^2', True)} {_joined(cs[3], 'x^3', True)} + \\dots"
    ask = f"This is how the power series of a function starts. What is {_f('f' + chr(39) * n + '(0)')}?"
    why = f"The number in front of {_f(f'x^{n}')} is the derivative divided by {_f(f'{n}!')}. So multiply: {_f(f'{cs[n]} {DOT} {math.factorial(n)} = {right}')}."
    return _whole(ask, given, right, _without([cs[n], cs[n] * n if n > 2 else cs[1], -right, cs[n] * math.factorial(n + 1)], right), why)


def _ser_near(rng: Rng) -> Made:
    kind, a = rng.int(0, 4), rng.int(1, 6)
    x = f"{_in_front(a)}x"
    given, n, d, left = ((_tall(f"e^{{{x}}} - 1 - {x}", "x^2"), a * a, 2, f"\\frac{{({x})^2}}{{2!}}"), (_tall(f"1 - \\cos {x}", "x^2"), a * a, 2, f"\\frac{{({x})^2}}{{2!}}"), (_tall(f"{x} - \\sin {x}", "x^3"), a ** 3, 6, f"\\frac{{({x})^3}}{{3!}}"),
                         (_tall(f"\\ln(1 + {x}) - {x}", "x^2"), -a * a, 2, f"-\\frac{{({x})^2}}{{2}}"), (_tall(f"{x} - \\arctan {x}", "x^3"), a ** 3, 3, f"\\frac{{({x})^3}}{{3}}"))[kind]
    given_left = left.replace("(x)", "x")
    why = f"Put in the series. The first term that doesn't cancel above is {_f(given_left)}, and close to 0 it decides."
    return _fraction_answer("What is this limit? Use a series.", _lim("0", given), n, d, [(-n, d), (a, d), (n, 1), (0, 1), (n, 2 * d)], why)


def _ser_bound(rng: Rng) -> Made:
    kind, n = rng.int(0, 2), rng.int(2, 10)
    given, power, below = (("\\sin x \\approx x", 3, 6), ("\\cos x \\approx 1 - \\frac{x^2}{2}", 4, 24), ("\\ln(1 + x) \\approx x - \\frac{x^2}{2}", 3, 3))[kind]
    right = below * n ** power
    why = f"The signs of the series take turns, so the error is smaller than the next term, {_f(_tall(f'x^{power}', '4!' if below == 24 else '3!' if below == 6 else '3'))}. Put in {_f(_over(1, n))}."
    return _fraction_answer(f"How large can the error be at {_f(f'x = {_over(1, n)}')}? Use the first term that is left out.", given, 1, right, [(1, below * n ** (power - 1)), (1, n ** power), (1, below * n), (1, 2 * right)], why)


def _ser_any(rng: Rng) -> Made:
    (p, q), a, n = rng.pick([(1, 2), (-1, 2), (1, 3), (-1, 1), (-2, 1), (3, 2), (-1, 3)]), rng.int(1, 4), rng.int(2, 3)
    top = p * (p - q) * (p - 2 * q if n == 3 else 1) * a ** n
    bottom = q ** n * math.factorial(n)
    inside = f"(1 + {_in_front(a)}x)"
    up = f"^{{{p}/{q}}}" if q > 1 else f"^{{{p}}}"
    parts = " ".join(f"{DOT} \\left({_frac(p - k * q, q)}\\right)" if p - k * q < 0 else f"{DOT} {_frac(p - k * q, q)}" for k in range(n)).removeprefix(f"{DOT} ")
    why = f"The binomial series: {_f(_tall(parts, f'{n}!'))}" + (f", times {_f(f'{a}^{n}')} from the {_f(f'{a}x')}." if a > 1 else ".")
    return _fraction_answer(f"This is written as a power series around 0. Which number stands in front of {_f(f'x^{n}')}?", f"{inside}{up}", top, bottom, [(-top, bottom), (top * math.factorial(n), bottom), (p * a ** n, q ** n), (top, bottom * n)], why)


def _ser_turn(rng: Rng) -> Made:
    size, eighths = rng.int(1, 9), rng.int(1, 7) * rng.pick([1, -1])
    half = eighths % 2 == 0
    r = size if half else size * 2
    x, y = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)][eighths % 8]
    n, d = _lowest(eighths, 4)
    top = f"{'-' if n < 0 else ''}{_in_front(abs(n))}i\\pi"
    front = _in_front(size) if half else f"{_in_front(size)}\\sqrt{{2}} \\, "
    a, b = size * x, size * y
    angle = f"{eighths * 45}^\\circ"
    why = f"{_f(chr(101) + '^{ix} = ' + chr(92) + 'cos x + i ' + chr(92) + 'sin x')} is on the unit circle, at the angle {_f(angle)}." + (" " if half else f" Its parts are {_f(_tall('1', f'{ROOT}{{2}}'))} in size. ") + ("Then stretch it." if r > 1 else "")
    return _complex("Write this without an exponent.", f"{front}e^{{{top if d == 1 else f'{top}/{d}'}}}", a, b, [(-a, -b), (b, a), (a, -b), (-a, b)], why.strip())


def _ser_bounce(rng: Rng) -> Made:
    h, q = rng.int(1, 12), rng.int(2, 6)
    p = rng.int(1, q - 1)
    while math.gcd(p, q) > 1:
        p -= 1
    n, d = h * (q + p), q - p
    whole = f"{h} + 2 {DOT} " + _tall(_frac(h * p, q), f"1 - {_frac(p, q)}")
    why = f"It falls {h} m once. All other heights come twice, up and down: {_f(whole)}."
    ask = f"A ball falls from a height of {h} m. After every bounce, it reaches {_f(_frac(p, q))} of the height before. How many meters does it travel in all?"
    near = [(h * q, d), (h * (q + p) + h * q, d), (2 * h * q, d), (h * p, d), (n + 1, d), (n + 2, d)]
    return dict(prompt=ask, right=_f(_frac(n, d)), accept=[_slash(n, d)], match="math", form="simplest", wrong=[_f(_frac(*w)) for w in near], why=why)


SOLVE_START = "Solve this. Find the function that fits the start."
DOORS = ("It swings back and forth forever", "It swings, and the swings get smaller and smaller", "It goes back as fast as possible without swinging", "It creeps back without swinging, slower than it could")


def _typing(tex: str) -> str:
    """The TeX of a solution as somebody types it."""
    group = lambda s: s if re.fullmatch(r"\d+|\w(\^\d)?", s) else f"({s})"  # noqa: E731
    tex = re.sub(r"\^\{([^{}]*)\}", lambda m: "^" + group(m[1]), tex)
    tex = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", lambda m: f"{group(m[1])}/{group(m[2])}", tex)
    return tex.replace("\\", "").replace("{", "(").replace("}", ")")


def _grown(a: int, k: int, letter: str = "x") -> str:
    """``-3e^{2x}`` from -3 and 2."""
    return f"{_lead(a)}e^{{{_lead(k)}{letter}}}"


def _start(equation: str, *facts: int) -> str:
    """An equation, and what the function and its slope are at 0."""
    return ", \\quad ".join([equation, *(f"y{chr(39) * i}(0) = {v}" for i, v in enumerate(facts))])


def _second(b: int, c: int, right: str = "0") -> str:
    """``y'' - 3y' + 2y = 0`` from -3 and 2."""
    parts = ["y''", *([_joined(b, "y'", True)] if b else []), *([_joined(c, "y", True)] if c else [])]
    return f"{' '.join(parts)} = {right}"


def _solution(ask: str, tex: str, right: str, wrong: list[str], why: str) -> Made:
    return _math(ask, tex, right, _typing(right), _without(wrong, right), why)


def _deq_slope(rng: Rng) -> Made:
    a, b, c, p, q = _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), _nonzero(rng, -9, 9), rng.int(-6, 6), rng.int(-6, 6)
    right = a * p + b * q + c
    given = f"y' = {_term(a, 1)} {_joined(b, 'y', True)} {_poly_next_number(c)}"
    why = f"Put in {_f(f'x = {p}')} and {_f(f'y = {q}')}. The right side is the slope there."
    return _whole(f"What slope does the solution through {_f(f'({p}, {q})')} have at this point?", given, right, _without([a * q + b * p + c, a * p + b * q, a * p - b * q + c, -right], right), why)


def _deq_fits(rng: Rng) -> Made:
    a, b, c = _nonzero(rng, -4, 4), _nonzero(rng, -6, 6), _nonzero(rng, -9, 9)
    if a + b == 0:
        b += 1 if b != -1 else 2
    why = f"The derivative of {_f(_typed_k(a))} is {_f(f'{_lead(a)}K e^{{{_term(a, 1)}}}')}. So the left side is {_f(f'{_lead(a + b)}K e^{{{_term(a, 1)}}}')}, and {_f(f'{_lead(a + b)}K = {c}')}."
    return _fraction_answer(f"For which number K does {_f(f'y = {_typed_k(a)}')} solve this?", f"y' {_joined(b, 'y', True)} = {_grown(c, a)}", c, a + b, [(c, a), (c, b), (c, a - b), (a + b, c), (c * (a + b), 1)], why)


def _typed_k(a: int) -> str:
    return f"K e^{{{_term(a, 1)}}}"


def _deq_euler(rng: Rng) -> Made:
    a, b, s = _nonzero(rng, -3, 3), _nonzero(rng, -4, 4), rng.int(1, 8)
    n = s * (2 + b) ** 2 + a
    half = _frac(1, 2)
    why = f"The first step goes to {_f(_frac(s * (2 + b), 2))}: the slope at the start is {_f(str(b * s))}, and the step is {_f(half)} wide. There, take the slope {_f(_frac(a + b * s * (2 + b), 2))} for the second step."
    return _fraction_answer("What does Euler's method with two steps give for " + _f("y(1)") + "?", _start(f"y' = {_term(a, 1)} {_joined(b, 'y', True)}", s), n, 4, [(s * (1 + b), 1), (s * (2 + b) ** 2, 4), (s * (2 + b), 2), (n + a, 4), (2 * n, 4)], why)


def _deq_double(rng: Rng) -> Made:
    a, m, d = 10 * rng.int(1, 9), rng.int(2, 5), rng.int(2, 12)
    why = f"There's {2 ** m} times as much, and {_f(f'{2 ** m} = 2^{m}')}. So it doubled {m} times in {m * d} hours: {_f(f'{m * d} : {m} = {d}')}."
    return _whole("Bacteria grow in proportion to how many there are. After how many hours have they doubled?", f"y(0) = {a}, \\quad y({m * d}) = {a * 2 ** m}", d, _without([m * d // 2, m * d, m, 2 * d], d), why)


def _deq_half(rng: Rng) -> Made:
    left, n, h = rng.int(1, 12), rng.int(2, 5), rng.int(2, 15)
    a = left * 2 ** n
    why = f"{n * h} days are {n} half-lives, so halve it {n} times: {_f(f'{a} : 2^{n} = {left}')}."
    return _whole(f"A substance has a half-life of {h} days. How many grams are left after {n * h} days?", f"y(0) = {a}", left, _without([left * 2, a // n, a // 2, 2 ** n], left), why)


def _deq_rest(rng: Rng) -> Made:
    a, b, down = rng.int(2, 9), rng.int(1, 30), rng.int(0, 1)
    given = f"y' = {b} - {a}y" if down else f"y' = {a}y - {b}"
    why = f"It rests where the slope is 0. {_f(f'{a}y = {b}')} gives {_f(f'y = {_frac(b, a)}')}." + (" It's stable, because the number in front of y is negative." if down else " It's unstable, because the number in front of y is positive.")
    return _fraction_answer("At which height does nothing change?", given, b, a, [(-b, a), (a, b), (b, 1), (0, 1), (b - a, 1)], why)


def _deq_stable(rng: Rng) -> Made:
    p, up = rng.int(-9, 7), rng.int(0, 1)
    q = p + rng.int(1, 8)
    left, right = (f"({_poly(1, -v, letter='y')})" if v else "y" for v in (p, q))
    given = f"y' = {left}{right}" if up else f"y' = -{left}{right}"
    best, other = (p, q) if up else (q, p)
    why = f"The slope is 0 at {_f(str(p))} and {_f(str(q))}, and it's {'negative' if up else 'positive'} in between. So everything between them moves to {_f(str(best))}, and so does everything on its other side."
    return _whole("Which place of rest is stable?", given, best, _without([other, -best, -other, p + q], best), why)


def _deq_gap(rng: Rng) -> Made:
    k, rest, gap, out = rng.int(1, 6), _nonzero(rng, -9, 9), _nonzero(rng, -9, 9), rng.int(0, 1)
    s = rest + gap
    given = f"y' = {_lead(-k)}({_poly(1, -rest, letter='y')})" if out else f"y' = {k * rest} - {_in_front(k)}y"
    put = lambda a, b, c: f"y = {a} {_joined(b, f'e^{{{_term(c, 1)}}}', True)}"  # noqa: E731
    why = f"It rests at {_f(str(rest))}. The gap at the start is {_f(f'{s} {_poly_next_number(-rest)} = {gap}')}, and it shrinks with {_f(f'e^{{{_term(-k, 1)}}}')}."
    return _solution(SOLVE_START, _start(given, s), put(rest, gap, -k), [put(rest, -gap, -k), put(rest, gap, k), put(gap, rest, -k), put(rest, s or 1, -k), put(-rest, gap, -k)], why)


def _deq_logistic(rng: Rng) -> Made:
    r, c, p = rng.int(1, 6), rng.int(2, 9), 5 * rng.int(1, 12)
    room = p * (c + 1)
    put = lambda k, c, r: f"P = {_tall(str(k), f'1 {_joined(c, _grown(1, r, chr(116)), True)}')}"  # noqa: E731
    right = put(room, c, -r)
    why = f"There are {room - p} free places for {p}, so C is {_f(f'{room - p} : {p} = {c}')}. The room is {_f(f'K = {room}')}."
    return _solution(SOLVE_START, f"P' = {_in_front(r)}P\\left(1 - {_tall('P', str(room))}\\right), \\quad P(0) = {p}", right, [put(room, c, r), put(room, c + 1, -r), put(p, c, -r), put(room, p, -r), put(room, -c, -r)], why)


def _deq_apart(rng: Rng) -> Made:
    n, m, c = rng.int(0, 3), _nonzero(rng, -5, 5), _nonzero(rng, -9, 9)
    a = m * (n + 1)
    put = lambda c, m, n: f"y = {_lead(c)}e^{{{_term(m, n)}}}"  # noqa: E731
    front = f"{_lead(a)}{'' if n == 0 else 'x' if n == 1 else f'x^{n}'}"
    why = f"Separate: {_f(_tall('1', 'y') + ' ' + chr(92) + ', dy = ' + _term(a, n) + ' ' + chr(92) + ', dx')}. Integrating gives {_f(chr(92) + 'ln|y| = ' + _term(m, n + 1) + ' + C')}, and the start gives the {_f(str(c))}."
    return _solution(SOLVE_START, _start(f"y' = {front}{' ' if n else ''}y", c), put(c, m, n + 1), [put(c, -m, n + 1), put(c, a if n else 2 * m, n + 1), put(c, m, n + 2), put(1 if c != 1 else 2, m, n + 1), put(-c, m, n + 1)], why)


def _deq_square(rng: Rng) -> Made:
    a, c = _nonzero(rng, -6, 6), rng.int(2, 9)
    why = f"Separate: {_f(_tall('1', 'y^2') + ' ' + chr(92) + ', dy = ' + _term(2 * a, 1) + ' ' + chr(92) + ', dx')}. Integrating gives {_f('-' + _tall('1', 'y') + ' = ' + _term(a, 2) + ' + C')}, and the start gives {_f(f'C = {-c}')}."
    return _solution(SOLVE_START, f"y' = {_term(2 * a, 1)} y^2, \\quad y(0) = {_over(1, c)}", _one_over(c, a), [_one_over(c, -a), _one_over(c, 2 * a), _one_over(c + 1, a), f"y = {_over(1, c)} {_joined(a, 'x^2', True)}", _one_over(c * c, a)], why)


def _one_over(c: int, a: int) -> str:
    end = _joined(-a, "x^2", True)
    return f"y = {_tall('1', f'{c} {end}')}"


def _deq_root(rng: Rng) -> Made:
    a, c = _nonzero(rng, -9, 9), rng.int(1, 9)
    top = _term(a, 1)
    put = lambda s, a, sign="": f"y = {sign}{ROOT}{{{s} {_joined(a, 'x^2', True)}}}"  # noqa: E731
    why = f"Separate: {_f(f'y {chr(92)}, dy = {top} {chr(92)}, dx')}. Integrating gives {_f(f'y^2 = {_term(a, 2)} + C')}, and the start gives {_f(f'C = {c * c}')}. It starts above 0, so take the positive root."
    return _solution(SOLVE_START, _start(f"y' = {'-' if a < 0 else ''}{_tall(top.removeprefix('-'), 'y')}", c), put(c * c, a), [put(c * c, -a), put(c * c, a, "-"), put(c, a) if c > 1 else put(2, a), put(c * c, 2 * a), f"y = {c} {_joined(a, 'x', True)}"], why)


def _deq_factor(rng: Rng) -> Made:
    n, m, right_side = rng.int(-1, 2), _nonzero(rng, -5, 5), rng.pick(["x", "x^2", "e^x", "1"])
    up = lambda m, n: f"e^{{{_term(m, n)}}}"  # noqa: E731
    if n < 0:
        over = _tall(str(abs(m)), "x")
        why = f"The integral of {_f(over if m > 0 else '-' + over)} is {_f(f'{_lead(m)}{chr(92)}ln x')}, and {_f(f'e^{{{_lead(m)}{chr(92)}ln x}} = x^{{{m}}}')}."
        given = f"y' {'-' if m < 0 else '+'} {over} \\, y = {right_side}"
        right, wrong = f"x^{{{m}}}", [f"x^{{{-m}}}", up(m, 1), f"{m}x" if abs(m) > 1 else f"{2 * m}x", f"x^{{{m + 1}}}" if m != -1 else "x^{-2}", f"{_lead(m)}\\ln x"]
    else:
        a = m * (n + 1)
        p = _term(a, n)
        why = f"The factor is e to the power of the integral of {_f(p)}. That integral is {_f(_term(m, n + 1))}."
        given = f"y' {_joined(a, ('' if n == 0 else 'x ' if n == 1 else f'x^{n} ') + 'y', True)} = {right_side}"
        right, wrong = up(m, n + 1), [up(-m, n + 1), up(a, n) if n else up(2 * m, 1), up(m, n + 2), _term(m, n + 1), up(2 * a, n + 1)]
    return _solution(f"Which factor turns the left side into one derivative? Take the simplest one, for {_f('x > 0')}.", given, right, wrong, why)


def _deq_linear(rng: Rng) -> Made:
    n, m, k, rest = rng.int(1, 3), rng.int(1, 3), rng.int(1, 5), _nonzero(rng, -6, 6)
    up = lambda n: "x" if n == 1 else f"x^{n}"  # noqa: E731
    put = lambda k, m, c, n: f"y = {_term(k, m)} {'-' if c < 0 else '+'} {_tall(str(abs(c)), up(n))}"  # noqa: E731
    divided = f"{_term(k * (m + n), m + n - 1)}"
    line = f"\\left({up(n)} y\\right)' = {divided}"
    why = f"Divide by x. The factor is {_f(up(n))}, and it gives {_f(line)}. Integrate, divide by {_f(up(n))}, and use the start."
    given = f"x y' + {_in_front(n)}y = {_term(k * (m + n), m)}, \\quad y(1) = {k + rest}"
    return _solution(SOLVE_START, given, put(k, m, rest, n), [put(k, m, -rest, n), put(k, m, rest, n + 1), put(k * (m + n), m, rest, n), put(k, m + 1, rest, n), put(k + 1, m, rest, n)], why)


def _deq_tank(rng: Rng) -> Made:
    r, share, c, j = rng.int(2, 8), rng.pick([10, 20, 25, 50]), rng.int(5, 30), rng.int(0, 60)
    right = r * c - j
    ask = f"A tank holds {r * share} liters. Salt water with {c} grams per liter flows in, {r} liters a minute. It mixes, and {r} liters a minute flow out. How fast does the salt change, in grams a minute, when Q grams are in the tank?"
    why = f"In: {_f(f'{r} {DOT} {c} = {r * c}')} grams a minute. Out: {r} of the {r * share} liters, so {_f(_tall('Q', str(share)))}, and that's {_f(str(j))}."
    return _whole(ask, f"Q = {share * j}", right, _without([r * c, -right, r * c + j, j, c - j], right), why)


def _deq_zeros(rng: Rng) -> Made:
    q = rng.int(-7, 5)
    p = q + rng.int(1, 8)
    b, c = -(p + q), p * q
    quadratic = " ".join(["r^2", *([_joined(b, "r", True)] if b else []), *([_poly_next_number(c)] if c else [])])
    ask = f"{_f('y = e^{rx}')} solves this for two numbers r. What is the larger one?"
    why = f"Put it in and divide by {_f('e^{rx}')}: {_f(f'{quadratic} = 0')}. The zeros are {_f(str(p))} and {_f(str(q))}."
    return _whole(ask, _second(b, c), p, _without([q, -q, -p, b], p), why)


def _deq_two(rng: Rng) -> Made:
    p, a, b = _nonzero(rng, -3, 4), _nonzero(rng, -5, 5), _nonzero(rng, -5, 5)
    q = p - rng.int(1, 4)
    if q == 0:
        q = -1
    put = lambda a, p, b, q: f"y = {_grown(a, p)} {_joined(b, _grown(1, q), True)}"  # noqa: E731
    slopes = f"{_lead(p)}A {_joined(q, 'B', True)} = {p * a + q * b}"
    why = f"The zeros of the quadratic are {_f(str(p))} and {_f(str(q))}. The start gives {_f(f'A + B = {a + b}')} and {_f(slopes)}."
    return _solution(SOLVE_START, _start(_second(-(p + q), p * q), a + b, p * a + q * b), put(a, p, b, q), [put(b, p, a, q), put(a, p + 1 or 1, b, q), put(a, p, -b, q), put(-a, p, b, q), put(a + 1 or 1, p, b, q), put(a, p, b + 1 or 1, q)], why)


def _deq_twin(rng: Rng) -> Made:
    r, a, b = _nonzero(rng, -5, 5), _nonzero(rng, -9, 9), _nonzero(rng, -9, 9)
    put = lambda a, b, r: f"y = ({a} {_joined(b, 'x', True)})e^{{{_term(r, 1)}}}"  # noqa: E731
    why = f"The quadratic is {_f(f'({_poly(1, -r, letter=chr(114))})^2 = 0')}, with only one zero. So it's {_f(f'(A + Bx)e^{{{_term(r, 1)}}}')}. The slope at 0 is {_f(f'{_lead(r)}A + B')}."
    return _solution(SOLVE_START, _start(_second(-2 * r, r * r), a, r * a + b), put(a, b, r), [put(a, r * a + b or 1, r), put(a, b, -r), put(b, a, r), put(a, -b, r), put(-a, b, r)], why)


def _deq_wave(rng: Rng) -> Made:
    w, a, b = rng.int(1, 7), _nonzero(rng, -9, 9), _nonzero(rng, -9, 9)
    put = lambda a, b, w: f"y = {_lead(a)}{_turned('cos', w)} {_joined(b, _turned('sin', w), True)}"  # noqa: E731
    why = f"The zeros of {_f(f'r^2 + {w * w} = 0')} are {_f(f'{_in_front(w)}i')} and {_f(f'-{_in_front(w)}i')}. The height at 0 is A, and the slope is {_f(f'{_in_front(w)}B')}."
    return _solution(SOLVE_START, _start(_second(0, w * w), a, b * w), put(a, b, w), [put(b, a, w), put(a, b * w if w > 1 else b + 1 or 2, w), put(a, b, w * w if w > 1 else 2), put(a, -b, w), put(-a, b, w)], why)


def _turned(name: str, w: int) -> str:
    return f"\\{name}({_in_front(w)}x)"


def _deq_fade(rng: Rng) -> Made:
    a, w = _nonzero(rng, -4, 4), rng.int(1, 6)
    put = lambda a, w: f"y = e^{{{_term(a, 1)}}}\\left(A {_turned('cos', w)} + B {_turned('sin', w)}\\right)"  # noqa: E731
    right = put(a, w)
    b, c = -2 * a, a * a + w * w
    wrong = [put(-a, w), put(a, w * w if w > 1 else 2), put(2 * a, w), f"y = {_typed_a(a)} + {_typed_b(w)}", put(a, w + 1)]
    why = f"The zeros of {_f(f'r^2 {_joined(b, chr(114), True)} + {c} = 0')} are {_f(f'{a} + {_in_front(w)}i')} and {_f(f'{a} - {_in_front(w)}i')}. The real part goes into the exponent, the imaginary part into the waves."
    return dict(prompt=f"What are all solutions?\n\n{_f(_second(b, c))}", right=_f(right), wrong=[_f(v) for v in _without(wrong, right)], why=why)


def _typed_a(k: int) -> str:
    return f"A e^{{{_term(k, 1)}}}"


def _typed_b(k: int) -> str:
    return f"B e^{{{_term(k, 1)}}}"


def _deq_door(rng: Rng) -> Made:
    kind, m, more = rng.int(0, 3), rng.int(1, 5), rng.int(1, 6)
    b, c = ((0, m * m + more), (2 * m, m * m + more), (2 * m, m * m), (2 * m + more, m * (m + more)))[kind]
    under = b * b - 4 * c
    why = f"Under the root stands {_f(f'{b}^2 - 4 {DOT} {c} = {under}')}. " + ("There's no friction, so the swings never get smaller.", "That's negative, so there are waves, and the friction makes them smaller.", "That's 0, the case between swinging and creeping.", "That's positive, so there are two real zeros and no waves.")[kind]
    return dict(prompt=f"A door closes by this equation. What does it do?\n\n{_f(_second(b, c))}", right=DOORS[kind], wrong=[d for d in DOORS if d != DOORS[kind]], why=why)


def _deq_push(rng: Rng) -> Made:
    b, c, m, k = rng.int(-4, 4), _nonzero(rng, -6, 6), _nonzero(rng, -3, 3), _nonzero(rng, -5, 5)
    if m * m + b * m + c == 0:
        c += 1 if c != -1 else 2
    size = m * m + b * m + c
    put = lambda k, m: f"y = {_grown(k, m)}"  # noqa: E731
    why = f"Try {_f(f'y = {_typed_k(m)}')}. The left side is {_f(f'{_lead(size)}K e^{{{_term(m, 1)}}}')}, so {_f(f'{_lead(size)}K = {k * size}')}."
    return _solution("Find one solution. It's a number times the function on the right side.", _second(b, c, _grown(k * size, m)), put(k, m), [put(k * size, m), put(-k, m), put(k, -m), put(k + 1 or 1, m), put(k - 1 or -1, m)], why)


def _deq_line(rng: Rng) -> Made:
    b, c, k, n = _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), rng.int(-6, 6)
    put = lambda k, n: f"y = {_poly(k, n)}"  # noqa: E731
    why = f"Try {_f('y = Kx + L')}. In front of x, {_f(f'{_lead(c)}K = {c * k}')}. Without x, {_f(f'{_lead(b)}K {_joined(c, chr(76), True)} = {b * k + c * n}')}."
    return _solution("Find the solution that is a straight line.", _second(b, c, _poly(c * k, b * k + c * n)), put(k, n), [put(k, b * k + c * n), put(k, -n if n else 1), put(c * k, n), put(-k, n), put(k, n + 1), put(k, n - 1)], why)


def _deq_rhythm(rng: Rng) -> Made:
    w, h = rng.int(1, 6), rng.int(1, 9)
    m = w + rng.int(1, 4) if rng.int(0, 1) or w == 1 else rng.int(1, w - 1)
    d = w * w - m * m
    why = f"Put it in: {_f(f'{chr(92)}left({w * w} - {m * m}{chr(92)}right)K = {h}')}. The closer the two rhythms are, the higher it swings."
    tried = "y = K " + _turned("cos", m)
    return _fraction_answer(f"One solution is {_f(tried)}. What is K?", _second(0, w * w, f"{_in_front(h)}{_turned('cos', m)}"), h, d, [(-h, d), (h, w * w + m * m), (h, w - m), (h, w * w), (h, m * m)], why)


SHAPES = ("Skewed to the right", "Skewed to the left", "About symmetric", "It has two peaks")
#: Distances from the mean that add up to 0. The variance of the whole group is a whole number, then its root is one, and then the variance of a sample is.
_EVEN = ((-3, -1, 1, 3), (-2, 0, 0, 2), (-4, -2, 2, 4), (-1, -1, 1, 1), (-5, -1, 1, 5), (-2, -1, 0, 1, 2), (-3, -3, 0, 0, 3, 3), (-2, -2, 1, 3, 0, 0))
_ROOTED = ((-3, -1, -1, -1, 0, 0, 2, 4), (-1, -1, -1, -1, 4), (-4, 1, 1, 1, 1), (-7, -1, 1, 7), (-1, -1, 1, 1), (-5, -5, 5, 5), (-2, -2, 2, 2))
_SAMPLES = ((-3, 0, 3), (-1, 0, 1), (-3, 0, 0, 3), (-2, -2, 1, 3), (-3, -1, 2, 2), (-2, -2, 0, 2, 2), (-1, -1, -1, -1, 4), (-4, 1, 1, 1, 1))
_SPEED_PAIRS = ((60, 40, 48), (30, 60, 40), (20, 30, 24), (10, 15, 12), (3, 6, 4), (12, 4, 6), (40, 10, 16), (90, 45, 60), (80, 20, 32), (100, 25, 40), (6, 2, 3), (15, 30, 20), (12, 6, 8), (70, 30, 42))


def _row(vs: Iterable[int]) -> str:
    return ", ".join(map(str, vs))


def _parts(n: int, bottom: int) -> str:
    """``n`` halves (or tenths) as a decimal."""
    whole, rest = divmod(abs(n), bottom)
    return f"{'-' if n < 0 else ''}{whole}{f'.{rest * 10 // bottom}' if rest else ''}"


def _in_parts(ask: str, tex: str, right: int, bottom: int, wrong: list[int], why: str) -> Made:
    """A question whose answer may end in .5, or in tenths. The numbers count halves or tenths."""
    near = _without([*wrong, right + bottom, right - 1, right + 1, right + 2 * bottom], right)
    return _math(ask, tex, _parts(right, bottom), _parts(right, bottom), [_parts(w, bottom) for w in near], why)


def _twice_middle(vs: list[int]) -> int:
    """Two times the median, which is always whole."""
    vs, n = sorted(vs), len(vs)
    return vs[(n - 1) // 2] + vs[n // 2]


def _some(rng: Rng, count: int, low: int, high: int) -> list[int]:
    return [rng.int(low, high) for _ in range(count)]


def _dat_mean(rng: Rng) -> Made:
    n = rng.int(4, 6)
    vs = _some(rng, n, 1, 20)
    vs[-1] += -sum(vs) % n
    total = sum(vs)
    m = total // n
    why = f"The total is {_f(str(total))}. Share it equally: {_f(f'{total} : {n} = {m}')}."
    return _whole("What's the mean?", _row(vs), m, _without([total // (n - 1), _twice_middle(vs) // 2, max(vs) - min(vs), total], m), why)


def _dat_missing(rng: Rng) -> Made:
    n, m = rng.int(4, 6), rng.int(16, 40)
    vs = [m + rng.int(-3, 3) for _ in range(n - 1)]
    x = n * m - sum(vs)
    why = f"All {n} together must be {_f(f'{n} {DOT} {m} = {n * m}')}. The others make {_f(str(sum(vs)))}, so {_f(f'{n * m} - {sum(vs)} = {x}')} is missing."
    return _whole(f"The mean of these numbers is {m}. What's x?", f"{_row(vs)}, x", x, _without([m, 2 * m - x, abs(sum(vs) - (n - 1) * m)], x), why)


def _dat_next(rng: Rng) -> Made:
    k, a, up = rng.int(3, 5), rng.int(60, 80), rng.int(1, 3)
    b = a + up
    x = (k + 1) * b - k * a
    why = f"You need {_f(f'{k + 1} {DOT} {b} = {(k + 1) * b}')} points in all, and you have {_f(f'{k} {DOT} {a} = {k * a}')}."
    return _whole(f"Your mean after {k} tests is {a}. How many points do you need in the next one for a mean of {b}?", f"\\bar{{x}} = {a} \\to {b}", x, _without([b, 2 * b - a, b + k, a + k], x), why)


def _dat_join(rng: Rng) -> Made:
    a, t, m = rng.int(1, 4), rng.pick([-5, -4, -3, -2, -1, 1, 2, 3, 4, 5]), rng.int(40, 70)
    b = a % 4 + 1
    p, q, u, v = 10 * a, 10 * b, m + b * t, m - a * t
    why = f"Go back to the totals: {_f(f'{p} {DOT} {u} + {q} {DOT} {v} = {p * u + q * v}')}. Divide that by all {p + q} people."
    return _whole(f"One group has {p} people with the first mean, and another has {q} people with the second. What's the mean of all together?", f"\\bar{{x}}_1 = {u}, \\quad \\bar{{x}}_2 = {v}", m, _without([(u + v) // 2, u, v, 2 * m - (u + v) // 2], m), why)


def _dat_median(rng: Rng) -> Made:
    n = rng.int(5, 8)
    vs = _some(rng, n, 1, 30)
    right = _twice_middle(vs)
    order = f"In order, it's {_f(_row(sorted(vs)))}."
    why = f"{order} The {'one' if n % 2 else 'two'} in the middle: {_f(_parts(right, 2))}{'' if n % 2 else ', halfway between them'}."
    return _in_parts("What's the median?", _row(vs), right, 2, [vs[(n - 1) // 2] + vs[n // 2], 2 * (sum(vs) // n), min(vs) + max(vs)], why)


def _dat_mode(rng: Rng) -> Made:
    v = rng.int(2, 20)
    w = v + rng.pick([-2, -1, 1, 2, 3])
    vs = rng.shuffled([v, v, v, w, w, v + 5, v + 7, w + 9])
    return _whole("What's the mode?", _row(vs), v, _without([3, w, max(vs), len(vs)], v), f"{_f(str(v))} comes three times, more often than any other value.")


def _dat_range(rng: Rng) -> Made:
    vs = _some(rng, rng.int(5, 7), -12, 25)
    if min(vs) == max(vs):
        vs[0] += 3
    low, high = min(vs), max(vs)
    size = high - low
    return _whole("What's the range?", _row(vs), size, _without([high, high + low, abs(vs[-1] - vs[0]), len(vs)], size), f"The highest value minus the lowest: {_f(f'{high} - {_signed(low)} = {size}')}.")


def _halves(vs: list[int]) -> tuple[int, int]:
    """Two times both quartiles of a list in order. The median of an odd list belongs to neither half."""
    half = len(vs) // 2
    return _twice_middle(vs[:half]), _twice_middle(vs[-half:])


def _dat_quartile(rng: Rng) -> Made:
    n, is_third = rng.int(6, 11), rng.int(0, 1)
    vs = sorted(_some(rng, n, 1, 40))
    low, high = _halves(vs)
    right, other = (high, low) if is_third else (low, high)
    half = vs[-(n // 2):] if is_third else vs[: n // 2]
    why = f"{'Leave the median out. ' if n % 2 else ''}The {'upper' if is_third else 'lower'} half is {_f(_row(half))}, and its middle is {_f(_parts(right, 2))}."
    return _in_parts(f"What's the {'third' if is_third else 'first'} quartile?", _row(vs), right, 2, [_twice_middle(vs), other, 2 * vs[-1 if is_third else 0]], why)


def _dat_iqr(rng: Rng) -> Made:
    vs = sorted(_some(rng, rng.int(6, 11), 1, 40))
    low, high = _halves(vs)
    why = f"{_f(f'Q_1 = {_parts(low, 2)}')} and {_f(f'Q_3 = {_parts(high, 2)}')}. The IQR is the distance between them."
    return _in_parts("What's the interquartile range?", _row(vs), high - low, 2, [2 * (vs[-1] - vs[0]), high + low, _twice_middle(vs)], why)


def _dat_fence(rng: Rng) -> Made:
    low, k, is_upper = rng.int(10, 60), rng.int(1, 10), rng.int(0, 1)
    high = low + 2 * k
    right = high + 3 * k if is_upper else low - 3 * k
    why = f"The box is {_f(str(2 * k))} long, and 1.5 times that is {_f(str(3 * k))}. Go that far {'up from the third' if is_upper else 'down from the first'} quartile."
    return _whole(f"Where is the {'upper' if is_upper else 'lower'} fence for outliers?", f"Q_1 = {low}, \\quad Q_3 = {high}", right, _without([high + 2 * k if is_upper else low - 2 * k, low + 3 * k if is_upper else high - 3 * k, 3 * k], right), why)


def _dat_stranger(rng: Rng) -> Made:
    b, s, far = rng.int(30, 60), rng.int(1, 3), rng.int(0, 1)
    vs = [b + s * d for d in (0, 1, 1, 2, 3, 3, 4)]
    x = b + s * rng.int(12, 18) if far else b - s * rng.int(8, 9)
    vs = [*vs, x] if far else [x, *vs]
    low, high = _halves(vs)
    gap = f"{3 * (high - low) / 4:g}"
    why = f"The box goes from {_f(_parts(low, 2))} to {_f(_parts(high, 2))}, so 1.5 box lengths are {_f(gap)}. {_f(str(x))} is further away than that."
    return _math("One of these values is an outlier. Which one?", _row(vs), str(x), str(x), [str(v) for v in (vs[0] if far else vs[-1], vs[-2] if far else vs[1], vs[3])], why)


def _dat_share(rng: Rng) -> Made:
    of = rng.pick([20, 25, 40, 50, 200, 500])
    p = 5 * rng.int(1, 19) if of in (20, 40) else 4 * rng.int(1, 24)
    n = of * p // 100
    return _whole(f"{n} of {of} people say yes. What percentage is that?", _tall(str(n), str(of)), p, _without([n, 100 - p, of // n, of - n], p), f"{_f(f'{_tall(str(n), str(of))} = {_tall(str(p), str(100))}')}")


def _dat_grow(rng: Rng) -> Made:
    a, r = rng.pick([20, 40, 50, 60]), rng.pick([10, 20, 30, 50])
    b = a + a * r // 100
    why = f"It goes up by {b - a} percentage points. Compared with the {_f(str(a))} before, that's {_f(f'{_tall(str(b - a), str(a))} = {_tall(str(r), str(100))}')}."
    return _whole("A share goes up like this, in percent. By how many percent does it grow?", f"{a} \\to {b}", r, _without([b - a, b, 100 - r], r), why)


def _dat_table(rng: Rng) -> Made:
    first = rng.int(0, 3)
    a, b = rng.int(2, 4), rng.int(2, 4)
    counts = [a, b, 10 - a - b]
    vs = [first, first + rng.int(1, 2), first + rng.int(3, 5)]
    total = sum(v * c for v, c in zip(vs, counts))
    parts = " + ".join(f"{v} {DOT} {c}" for v, c in zip(vs, counts))
    why = f"{_f(f'{parts} = {total}')}, for 10 people. So the mean is {_f(_parts(total, 10))}."
    ask = f"10 people count their pets. {counts[0]} of them say {vs[0]}, {counts[1]} say {vs[1]}, and {counts[2]} say {vs[2]}. What's the mean?"
    return _in_parts(ask, "\\bar{x} = \\; ?", total, 10, [10 * vs[1], 10 * sum(vs) // 3, 10 * total // 3], why)


def _spread_out(rng: Rng, patterns: tuple, most: int = 3) -> tuple[list[int], int]:
    """A list with distances from its mean out of a pattern, and the sum of their squares."""
    p, s = rng.pick(patterns), rng.int(1, most)
    m = rng.int(8 * s, 8 * s + 30)
    return rng.shuffled([m + s * d for d in p]), s * s * sum(d * d for d in p)


def _squares(vs: list[int], total: int) -> str:
    return f"The mean is {_f(str(sum(vs) // len(vs)))}, and the squared distances from it add up to {_f(str(total))}."


def _dat_variance(rng: Rng) -> Made:
    vs, total = _spread_out(rng, _EVEN, 2)
    n = len(vs)
    right = 2 * total // n
    return _in_parts("These are all the values there are. What's the variance?", _row(vs), right, 2, [2 * total, 2 * total // (n - 1), 2 * (max(vs) - min(vs))], f"{_squares(vs, total)} Divide by {n}: {_f(_parts(right, 2))}.")


def _dat_sd(rng: Rng) -> Made:
    vs, total = _spread_out(rng, _ROOTED)
    n = len(vs)
    v = total // n
    s = math.isqrt(v)
    return _whole("These are all the values there are. What's the standard deviation?", _row(vs), s, _without([v, max(vs) - min(vs), sum(vs) // n, total], s), f"{_squares(vs, total)} {_f(f'{total} : {n} = {v}')}, and the root is {_f(str(s))}.")


def _dat_sample(rng: Rng) -> Made:
    vs, total = _spread_out(rng, _SAMPLES)
    n = len(vs)
    v = total // (n - 1)
    return _whole("This is a sample. What's its variance?", _row(vs), v, _without([total // n, total, sum(vs) // n], v), f"{_squares(vs, total)} For a sample, divide by one less than {n}: {_f(f'{total} : {n - 1} = {v}')}.")


def _dat_move(rng: Rng) -> Made:
    m, s, a, b, is_mean = rng.int(5, 30), rng.int(2, 9), rng.pick([-3, -2, 2, 3, 4, 5]), _nonzero(rng, -9, 9), rng.int(0, 1)
    right = a * m + b if is_mean else abs(a) * s
    given = f"\\bar{{x}} = {m}, \\quad s = {s}, \\quad y = {_poly(a, b)}"
    why = "The mean moves along with the values: put it into the formula." if is_mean else f"The spread only gets stretched, by {_f(str(abs(a)))}. Adding a number doesn't change it."
    return _whole(f"Every value x becomes y. What's the new {'mean' if is_mean else 'standard deviation'}?", given, right, _without([a * m, m + b, a * m - b] if is_mean else [abs(a) * s + b, s, a * a * s], right), why)


def _dat_z(rng: Rng) -> Made:
    m, s, z = rng.int(20, 90), 2 * rng.int(1, 8), _nonzero(rng, -6, 6)
    x = m + z * s // 2
    why = f"{_f(str(x))} is {_f(str(abs(x - m)))} {'above' if z > 0 else 'below'} the mean, and one standard deviation is {_f(str(s))}."
    return _in_parts("What's the z-score of x?", f"\\mu = {m}, \\quad \\sigma = {s}, \\quad x = {x}", z, 2, [-z, 2 * (x - m), 2 * z], why)


def _dat_zback(rng: Rng) -> Made:
    m, s, z = rng.int(30, 90), 2 * rng.int(1, 8), _nonzero(rng, -6, 6)
    x = m + z * s // 2
    size = _parts(z, 2)
    front = f"({size})" if z < 0 else size
    why = f"{_f(f'x = {m} + {front} {DOT} {s} = {x}')}"
    return _whole("Which value has this z-score?", f"\\mu = {m}, \\quad \\sigma = {s}, \\quad z = {size}", x, _without([2 * m - x, m + s, m + z, s * z], x), why)


def _dat_geo(rng: Rng) -> Made:
    p, k = rng.int(1, 5), rng.int(1, 4)
    q = p + rng.int(1, 4)
    a, b, right = k * p * p, k * q * q, k * p * q
    if rng.int(0, 1):
        a, b = b, a
    why = f"Growth multiplies: {_f(f'{a} {DOT} {b} = {a * b}')}. The same factor twice gives that, so take the root."
    return _whole("Something grows by the first factor, and then by the second. What's the mean factor?", f"{a}, \\quad {b}", right, _without([(a + b) // 2, a * b, a + b, abs(a - b)], right), why)


def _dat_speed(rng: Rng) -> Made:
    a, b, right = rng.pick(_SPEED_PAIRS)
    way = a * b // math.gcd(a, b)
    hours = way // a + way // b
    why = f"Take a way of {way} kilometers. You need {_f(f'{way // a} + {way // b} = {hours}')} hours for {_f(str(2 * way))} kilometers there and back."
    return _whole("You go somewhere at the first speed and the same way back at the second, in kilometers per hour. What's your average speed?", f"{a}, \\quad {b}", right, _without([(a + b) // 2, min(a, b), abs(a - b)], right), why)


def _dat_shape(rng: Rng) -> Made:
    m, kind = rng.int(30, 90), rng.int(0, 2)
    gap = rng.int(8, 20)
    mean = m + (gap, -gap, 0)[kind]
    said = ("The mean is larger than the median. A long tail of large values pulls it to the right.", "The mean is smaller than the median. A long tail of small values pulls it to the left.", "Nothing pulls the mean to one side, so the two halves balance.")[kind]
    given = f"\\text{{mean}} = {mean}, \\quad \\text{{median}} = {m}"
    return {"prompt": f"A list has one peak, and you know these two numbers. What's its shape most likely?\n\n{_f(given)}", "right": SHAPES[kind], "wrong": [s for s in SHAPES if s != SHAPES[kind]], "why": said}


def _dat_change(rng: Rng) -> Made:
    n, k, is_mean = rng.pick([5, 7, 8, 10, 20]), rng.int(2, 9), rng.int(0, 1)
    d = n * k
    right = k if is_mean else 0
    why = f"The total grows by {d}, and {n} values share it: {_f(f'{d} : {n} = {k}')}." if is_mean else "The largest value stays the largest, so the middle of the list doesn't notice."
    return _whole(f"The largest of {n} different values gets {d} larger. By how much does the {'mean' if is_mean else 'median'} change?", f"n = {n}, \\quad +{d}", right, _without([d, 0 if is_mean else k, n], right), why)


#: Values m - k, m and m + k, where each end has the chance 1/n. The variance 2k²/n is whole.
_AROUND = ((2, 8), (4, 8), (6, 8), (2, 4), (4, 4), (3, 18), (3, 6), (6, 6), (3, 3), (6, 3), (5, 5), (5, 10), (10, 10))
_WORDS = ("LEVEL", "NOON", "BANANA", "COFFEE", "KAYAK", "EGG", "PEPPER", "TOMATO", "LETTER", "BOOK", "DAD", "COCOA", "ERROR", "TREE", "APPLE", "PUZZLE", "SEES", "MAMMA")
_SPREADS = ((3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17), (9, 12, 15), (7, 24, 25), (12, 16, 20), (20, 21, 29))


def _chance_is(ask: str, tex: str, n: int, d: int, wrong: list[tuple[int, int]], why: str) -> Made:
    """A question whose answer is a chance. The wrong answers lie between 0 and 1 too."""
    near = [*wrong, (n + 1, d), (n - 1, d), (n + 2, d), (n - 2, d), (1, 2), (1, 3), (2, 3), (1, 4), (3, 4)]
    return _math(ask, tex, _frac(n, d), _slash(n, d), _without([_frac(*w) for w in near if 0 < w[0] < w[1]], _frac(n, d)), why, "simplest")


def _said(*parts: str) -> str:
    """Formulas next to each other."""
    return ", \\quad ".join(parts)


def _of(count: int, name: str) -> str:
    return f"{count} \\text{{ {name}}}"


def _binom(n: int, k: int) -> str:
    return f"\\binom{{{n}}}{{{k}}}"


def _reduced(top: int, bottom: int) -> str:
    """The last step to the simplest form, if there is one."""
    return "" if _lowest(top, bottom)[1] == bottom else f" In simplest form that is {_f(_frac(top, bottom))}."


def _cha_sum(rng: Rng) -> Made:
    t = rng.int(2, 12)
    ways = 6 - abs(t - 7)
    why = f"{ways} of the 36 results {'has' if ways == 1 else 'have'} this total: {_f(_over(ways, 36))}."
    return _chance_is("You throw two dice. What's the chance of this total?", f"\\text{{total}} = {t}", ways, 36, [(1, 11), (ways, 12), (t, 36), (1, 6)], f"{why}{_reduced(ways, 36)}")


def _cha_bag(rng: Rng) -> Made:
    r, b, g = rng.int(2, 9), rng.int(2, 9), rng.int(1, 9)
    n, isnt = r + b + g, rng.int(0, 1) == 1
    good = n - r if isnt else r
    verb = "isn't" if isnt else "is"
    why = f"{good} of the {n} marbles are {'not red' if isnt else 'red'}: {_f(_over(good, n))}.{_reduced(good, n)}"
    return _chance_is(f"You draw one marble from this bag. What's the chance that it {verb} red?", _said(_of(r, "red"), _of(b, "blue"), _of(g, "green")), good, n,
                      [(n - good, n), (r, b + g), (1, 3), (b, n)], why)


def _cha_or(rng: Rng) -> Made:
    n, both, a, b = rng.pick([20, 24, 30, 40]), rng.int(1, 4), rng.int(2, 7), rng.int(2, 7)
    left, right = a + both, b + both
    total = left + right - both
    why = f"Add both chances, and take away what you counted twice: {_f(f'{_over(left, n)} + {_over(right, n)} - {_over(both, n)} = {_over(total, n)}')}.{_reduced(total, n)}"
    either = _f("P(A \\text{ or } B)")
    return _chance_is(f"What's the chance {either}?", _said(f"P(A) = {_over(left, n)}", f"P(B) = {_over(right, n)}", f"P(A \\text{{ and }} B) = {_over(both, n)}"), total, n,
                      [(left + right, n), (a + b, n), (left * right, n * n)], why)


def _cha_neither(rng: Rng) -> Made:
    both, a, b, none = rng.int(2, 8), rng.int(3, 12), rng.int(3, 12), rng.int(1, 9)
    n, left, right = both + a + b + none, a + both, b + both
    why = f"{_f(f'{left} + {right} - {both} = {a + b + both}')} do at least one of them, so {_f(f'{n} - {a + b + both} = {none}')} do neither."
    return _whole(f"In a class of {n}, this many play soccer, play chess, and do both. How many do neither?", _said(_of(left, "soccer"), _of(right, "chess"), _of(both, "both")), none,
                  _without([w for w in (none + both, abs(n - left - right), n - left, n - right) if w], none), why)


def _cha_both(rng: Rng) -> Made:
    (a, b), (c, d) = _proper(rng), _proper(rng)
    why = f"Neither one changes the other, so multiply: {_f(f'{_over(a, b)} {DOT} {_over(c, d)} = {_over(a * c, b * d)}')}.{_reduced(a * c, b * d)}"
    return _chance_is("A and B have nothing to do with each other. What's the chance that both happen?", _said(f"P(A) = {_over(a, b)}", f"P(B) = {_over(c, d)}"), a * c, b * d,
                      [(a * d + b * c, b * d), (a + c, b + d), (a * d + b * c - a * c, b * d), ((b - a) * (d - c), b * d)], why)


def _cha_once(rng: Rng) -> Made:
    d, n = rng.int(2, 5), rng.int(2, 4)
    p, q = _lowest(rng.int(1, d - 1), d)
    top, bottom = (q - p) ** n, q ** n
    never = _over(q - p, q)
    why = f"First the chance that it never happens: {_f(f'({never})^{n} = {_over(top, bottom)}')}. The rest is {_f(f'1 - {_over(top, bottom)} = {_over(bottom - top, bottom)}')}."
    return _chance_is(f"Something happens with this chance in each try. What's the chance that it happens at least once in {n} tries?", f"p = {_over(p, q)}", bottom - top, bottom,
                      [(top, bottom), (p ** n, bottom), (n * p, q), (bottom - p ** n, bottom)], why)


def _cha_pair(rng: Rng) -> Made:
    r, b, mixed = rng.int(2, 7), rng.int(2, 7), rng.int(0, 1) == 1
    n = r + b
    below = n * (n - 1)
    good = 2 * r * b if mixed else r * (r - 1)
    if mixed:
        why = f"Red and then blue, or blue and then red: {_f(f'2 {DOT} {_over(r, n)} {DOT} {_over(b, n - 1)} = {_over(good, below)}')}."
    else:
        why = f"After one red marble, {r - 1} of the {n - 1} that are left {'is' if r == 2 else 'are'} red: {_f(f'{_over(r, n)} {DOT} {_over(r - 1, n - 1)} = {_over(good, below)}')}."
    near = [(r * b, below), (2 * r * b, n * n), (r * b, n * n), (1, 2)] if mixed else [(r * r, n * n), (r * (r - 1), n * n), (r * r, below), (r, n)]
    ask = f"You draw two marbles from this bag without putting the first back. What's the chance {'of one in each color' if mixed else 'that both are red'}?"
    return _chance_is(ask, _said(_of(r, "red"), _of(b, "blue")), good, below, near, f"{why}{_reduced(good, below)}")


def _cha_given(rng: Rng) -> Made:
    n, both, a, b = rng.pick([20, 25, 40, 50]), rng.int(1, 7), rng.int(1, 5), rng.int(1, 5)
    left, right = a + both, b + both
    why = f"Only the {right} cases with B count now, and A is true in {both} of them: {_f(f'{_over(both, n)} : {_over(right, n)} = {_over(both, right)}')}.{_reduced(both, right)}"
    return _chance_is(f"You know that B happened. What's the chance {_f('P(A | B)')}?", _said(f"P(A) = {_over(left, n)}", f"P(B) = {_over(right, n)}", f"P(A \\text{{ and }} B) = {_over(both, n)}"), both, right,
                      [(both, left), (left, n), (both, n), (right, n)], why)


def _cha_turn(rng: Rng) -> Made:
    n = rng.int(4, 9)
    a = rng.int(1, n - 1)
    b = rng.pick([v for v in range(1, n + 1) if v != a])
    why = f"Both boxes are equally likely and hold {n} marbles, so each of the {a + b} red marbles is equally likely. {a} of them {'is' if a == 1 else 'are'} in box 1: {_f(_over(a, a + b))}.{_reduced(a, a + b)}"
    return _chance_is(f"Two boxes hold {n} marbles each. You pick a box with a coin, draw one marble, and it's red. What's the chance that it came from box 1?",
                      _said(f"\\text{{box 1: }} {_of(a, 'red')}", f"\\text{{box 2: }} {_of(b, 'red')}"), a, a + b, [(1, 2), (a, n), (b, a + b), (a, 2 * n)], why)


def _cha_orders(rng: Rng) -> Made:
    n = rng.int(3, 8)
    right = math.factorial(n)
    said = f" {DOT} ".join(str(v) for v in range(n, 0, -1))
    return _whole("In how many orders can this many people stand in a row?", _of(n, "people"), right, _without([n * n, n ** n, math.factorial(n - 1), 2 ** n], right), f"{n} choices for the first place, {n - 1} for the next, and so on: {_f(f'{said} = {right}')}.")


def _cha_places(rng: Rng) -> Made:
    n, k = rng.int(5, 12), rng.int(2, 3)
    right = math.perm(n, k)
    said = f" {DOT} ".join(str(n - i) for i in range(k))
    prizes = "first and second" if k == 2 else "first, second and third"
    return _whole(f"This many people run a race. In how many ways can the {prizes} place go?", _of(n, "people"), right, _without([math.comb(n, k), n ** k, n * k, math.perm(n, k + 1)], right),
                  f"Every place has one person fewer to choose from: {_f(f'{said} = {right}')}.")


def _cha_team(rng: Rng) -> Made:
    n, k = rng.int(5, 12), rng.int(2, 4)
    right = math.comb(n, k)
    return _whole(f"How many different teams of {k} can you make from this many people?", _of(n, "people"), right, _without([math.perm(n, k), n * k, n ** k, math.comb(n, k - 1)], right),
                  f"The order in a team doesn't matter: {_f(f'{_binom(n, k)} = {_over(math.perm(n, k), math.factorial(k))} = {right}')}.")


def _cha_letters(rng: Rng) -> Made:
    word = rng.pick(_WORDS)
    n = len(word)
    sizes = [k for k in (word.count(c) for c in dict.fromkeys(word)) if k > 1]
    below = math.prod(math.factorial(k) for k in sizes)
    right = math.factorial(n) // below
    shared = _tall(f"{n}!", f" {DOT} ".join(f"{k}!" for k in sizes))
    why = f"{n} letters have {_f(f'{n}! = {math.factorial(n)}')} orders, but swapping equal letters changes nothing: {_f(f'{shared} = {right}')}."
    return _whole("How many different words, with or without a meaning, can you make from all these letters?", f"\\text{{{word}}}", right, _without([math.factorial(n), math.factorial(len(set(word))), math.factorial(n) // 2, right * 2], right), why)


def _cha_heads(rng: Rng) -> Made:
    n = rng.int(3, 6)
    k = rng.int(1, n - 1)
    ways, below = math.comb(n, k), 2 ** n
    why = f"{_f(f'{_binom(n, k)} = {ways}')} of the {_f(f'2^{n} = {below}')} results have exactly {k}: {_f(_over(ways, below))}.{_reduced(ways, below)}"
    return _chance_is(f"You toss a coin {n} times. What's the chance of exactly this many heads?", _of(k, "head" if k == 1 else "heads"), ways, below, [(1, below), (k, n), (1, n + 1), (k, below), (1, 2)], why)


def _cha_draws(rng: Rng) -> Made:
    a, b, k = rng.int(2, 5), rng.int(2, 5), rng.int(2, 3)
    j = rng.int(max(0, k - b), min(k, a)) or 1
    ways, others, below = math.comb(a, j), math.comb(b, k - j), math.comb(a + b, k)
    good = ways * others
    why = f"{_f(f'{_binom(a, j)} {DOT} {_binom(b, k - j)} = {good}')} of the {_f(f'{_binom(a + b, k)} = {below}')} ways to take {k}: {_f(_over(good, below))}.{_reduced(good, below)}"
    return _chance_is(f"You take {k} pieces of fruit from this basket without looking. What's the chance of exactly {j} {'apple' if j == 1 else 'apples'}?", _said(_of(a, "apples"), _of(b, "pears")), good, below,
                      [(ways, below), (j, k), (a, a + b), (a ** j * b ** (k - j), (a + b) ** k), (1, below)], why)


def _cha_expect(rng: Rng) -> Made:
    p, q = rng.int(1, 4), rng.int(1, 4)
    a, b = rng.int(1, 5), rng.int(6, 12)
    rest = 10 - p - q
    right = a * p + b * q
    each = [f"P(0) = {_parts(rest, 10)}", f"P({a}) = {_parts(p, 10)}", f"P({b}) = {_parts(q, 10)}"]
    said = f"0 {DOT} {_parts(rest, 10)} + {a} {DOT} {_parts(p, 10)} + {b} {DOT} {_parts(q, 10)} = {_parts(right, 10)}"
    return _in_parts(f"X can be 0, {a} or {b}. What's its expected value?", _said(*each), right, 10, [(a + b) * 10 // 3, 5 * (a + b), b * q, a * q + b * p], f"Multiply each value by its chance, and add: {_f(said)}.")


def _cha_game(rng: Rng) -> Made:
    n, m = rng.pick([4, 5, 6, 8, 10, 20]), rng.int(3, 9)
    cost = m + rng.pick([-1, 1, 2, 3])
    right = m - cost
    why = f"On average you win {_f(f'{n * m} {DOT} {_over(1, n)} = {m}')} points for {cost} that you pay: {_f(f'{m} - {cost} = {right}')} per game."
    return _whole(f"A game costs {cost} points. You win {n * m} points with this chance, and nothing otherwise. How many points do you gain per game on average? A loss is negative.", f"P(\\text{{win}}) = {_over(1, n)}", right,
                  _without([-right, m, n * m - cost, -cost], right), why)


def _cha_often(rng: Rng) -> Made:
    a, b = _proper(rng)
    n = b * rng.int(3, 30)
    right = n // b * a
    return _whole(f"How often do you expect it to happen in {n} tries?", f"p = {_over(a, b)}", right, _without([n // b, n - right, n // 2, n // b * (a + 1)], right), f"The number of tries times the chance: {_f(f'{n} {DOT} {_over(a, b)} = {right}')}.")


def _cha_var(rng: Rng) -> Made:
    (k, n), m = rng.pick(_AROUND), rng.int(0, 9)
    m += k
    right = 2 * k * k // n
    each = [f"P({m - k}) = {_over(1, n)}", f"P({m}) = {_frac(n - 2, n)}", f"P({m + k}) = {_over(1, n)}"]
    why = f"The expected value is {_f(str(m))}, because both sides are alike. Two values are {k} away from it: {_f(f'2 {DOT} {k * k} {DOT} {_over(1, n)} = {right}')}."
    return _whole("What's the variance of X?", _said(*each), right, _without([k, k * k, m, 2 * k], right), why)


def _cha_spread(rng: Rng) -> Made:
    (a, b, c), k, swap = rng.pick(_SPREADS), rng.int(1, 3), rng.int(0, 1)
    a, b, c = a * k, b * k, c * k
    if swap:
        a, b = b, a
    sign = rng.pick(["+", "-"])
    why = f"Variances add, also for a difference: {_f(f'{a}^2 + {b}^2 = {c * c}')}. The root of that is {_f(str(c))}."
    return _whole(f"X and Y have nothing to do with each other. What's the standard deviation of {_f(f'X {sign} Y')}?", _said(f"\\sigma_X = {a}", f"\\sigma_Y = {b}"), c, _without([a + b, abs(a - b), c * c], c), why)


def _cha_average(rng: Rng) -> Made:
    root, m = rng.int(2, 10), rng.int(1, 9)
    n = root * root
    root_of = f"\\sqrt{{{n}}} = {root}"
    why = f"The mean of {n} values is {_f(root_of)} times steadier: {_f(f'{root * m} : {root} = {m}')}."
    return _whole(f"One value has this standard deviation. What's the standard deviation of the mean of {n} such values?", f"\\sigma = {root * m}", m, _without([root * m, root, root * m * root, 2 * m], m), why)


#: Tries and the chance p in tenths, where the standard deviation of the hits is whole.
_STEADY = ((16, 5), (36, 5), (64, 5), (100, 5), (144, 5), (196, 5), (400, 5), (25, 2), (100, 2), (225, 2), (400, 2), (25, 8), (100, 8), (225, 8), (400, 8), (100, 1), (400, 1), (900, 1), (100, 9), (400, 9), (900, 9))
#: How much of a bell lies to the left of z, in parts of 10000. The z counts tenths.
_LEFT_OF = ((5, 6915), (8, 7881), (10, 8413), (12, 8849), (15, 9332), (18, 9641), (20, 9772), (25, 9938))
#: z in hundredths, and how many percent are to the left of it.
_BORDERS = ((52, 70), (84, 80), (128, 90), (164, 95))


def _dis_rest(rng: Rng) -> Made:
    a, b, c, hidden = rng.int(1, 3), rng.int(1, 3), rng.int(1, 2), rng.int(0, 3)
    all_ = [a, b, c]
    rest = 10 - a - b - c
    values = [v for v in range(4) if v != hidden]
    each = [f"P({v}) = {_parts(p, 10)}" for v, p in zip(values, all_)]
    said = " - ".join(_parts(p, 10) for p in all_)
    return _in_parts(f"X can be 0, 1, 2 or 3. What's the chance that X is {hidden}?", _said(*each), rest, 10, [10 - rest, a, b + c, a + b], f"All four chances add up to 1: {_f(f'1 - {said} = {_parts(rest, 10)}')}.")


def _dis_most(rng: Rng) -> Made:
    a, b, c, k, least = rng.int(1, 3), rng.int(1, 3), rng.int(1, 3), rng.int(1, 2), rng.int(0, 1) == 1
    chances = [a, b, c, 10 - a - b - c]
    good = chances[k:] if least else chances[:k + 1]
    right = sum(good)
    each = [f"P({v}) = {_parts(p, 10)}" for v, p in enumerate(chances)]
    said = " + ".join(_parts(p, 10) for p in good)
    counted = [str(v) for v in (range(k, 4) if least else range(k + 1))]
    why = f"The values {', '.join(counted[:-1])} and {counted[-1]} count: {_f(f'{said} = {_parts(right, 10)}')}."
    return _in_parts(f"X can be 0, 1, 2 or 3. What's the chance that X is at {'least' if least else 'most'} {k}?", _said(*each), right, 10, [10 - right, chances[k], right - chances[k], 10 - right + chances[k]], why)


def _hundredths(n: int) -> str:
    """0.05, 0.3 or 1.25, from 5, 30 or 125."""
    whole, rest = divmod(abs(n), 100)
    digits = f"{rest:02}".rstrip("0")
    return f"{'-' if n < 0 else ''}{whole}{f'.{digits}' if digits else ''}"


def _exactly(ask: str, tex: str, right: int, wrong: list[int], why: str) -> Made:
    """A question whose answer is a chance, counted in hundredths."""
    near = _without([w for w in wrong if 0 < w < 100], right)
    return _math(ask, tex, _hundredths(right), _hundredths(right), [_hundredths(w) for w in near], why)


def _dis_between(rng: Rng) -> Made:
    a, more, low, wide = rng.int(5, 50), rng.int(10, 45), rng.int(2, 9), rng.int(2, 5)
    b, high = a + more, low + wide
    said = [_hundredths(b), _hundredths(a), _hundredths(more)]
    why = f"Take everything up to {high}, and remove everything up to {low}: {_f(f'{said[0]} - {said[1]} = {said[2]}')}."
    return _exactly(f"X is a whole number. What's the chance that X is from {low + 1} to {high}?", _said(f"P(X \\le {low}) = {said[1]}", f"P(X \\le {high}) = {said[0]}"), more, [a + b, 100 - more, 100 - b, 100 - a, more + 10, more - 5], why)


def _hit(rng: Rng) -> tuple[int, int]:
    """The chance of a hit."""
    return rng.pick([(1, 2), (1, 3), (2, 3), (1, 4), (3, 4), (1, 5), (2, 5), (3, 5), (4, 5)])


def _dis_exact(rng: Rng) -> Made:
    (a, b), n = _hit(rng), rng.int(3, 4)
    k = rng.int(1, n - 1)
    miss, ways, one, below = b - a, math.comb(n, k), a ** k * (b - a) ** (n - k), b ** n
    good = ways * one
    said = f"{_binom(n, k)} {DOT} ({_over(a, b)})^{k} {DOT} ({_over(miss, b)})^{n - k} = {ways} {DOT} {_over(one, below)} = {_over(good, below)}"
    near = [(one, below), (a ** k, b ** k), (math.comb(n, k) * a ** (n - k) * miss ** k, below), (k, n), (k * a, n * b)]
    return _chance_is(f"You try {n} times, and each try is a hit with this chance. What's the chance of exactly {k} {'hit' if k == 1 else 'hits'}?", f"p = {_over(a, b)}", good, below, near, f"The number of ways, times the hits, times the misses: {_f(said)}.{_reduced(good, below)}")


def _dis_few(rng: Rng) -> Made:
    (a, b), n = _hit(rng), rng.int(3, 4)
    miss, below = b - a, b ** n
    none, one = miss ** n, n * a * miss ** (n - 1)
    good = none + one
    why = f"No hit, or exactly one: {_f(f'{_over(none, below)} + {_over(one, below)} = {_over(good, below)}')}.{_reduced(good, below)}"
    return _chance_is(f"You try {n} times, and each try is a hit with this chance. What's the chance of at most 1 hit?", f"p = {_over(a, b)}", good, below, [(one, below), (none, below), (below - good, below), (none + one // n, below)], why)


def _dis_sd(rng: Rng) -> Made:
    n, p = rng.pick(_STEADY)
    square = n * p * (10 - p) // 100
    right, said = math.isqrt(square), f"{n} {DOT} {_parts(p, 10)} {DOT} {_parts(10 - p, 10)}"
    root = f"\\sqrt{{{said}}} = \\sqrt{{{square}}} = {right}"
    return _whole("You count the hits. What's the standard deviation of their number?", _said(f"n = {n}", f"p = {_parts(p, 10)}"), right, _without([square, n * p // 10, right * 2, math.isqrt(n)], right), f"It's the root of the tries times the chance of a hit times the chance of a miss: {_f(root)}.")


def _dis_find(rng: Rng) -> Made:
    (a, b), k = _hit(rng), rng.int(2, 12)
    n, hits = b * k, a * k
    why = f"The expected number of hits is the number of tries times {_f('p')}, so divide: {_f(_over(hits, n))}.{_reduced(hits, n)}"
    return _chance_is("You expect this many hits in this many tries. What's the chance of a hit in one try?", _said(_of(hits, "hits"), _of(n, "tries")), hits, n, [(n - hits, n), (1, hits), (1, n), (hits, n + hits)], why)


def _dis_try(rng: Rng) -> Made:
    (a, b), k = _hit(rng), rng.int(2, 4)
    miss = b - a
    good, below = miss ** (k - 1) * a, b ** k
    before = "One miss" if k == 2 else f"{k - 1} misses"
    said = f"({_over(miss, b)})^{k - 1} {DOT} {_over(a, b)} = {_over(good, below)}" if k > 2 else f"{_over(miss, b)} {DOT} {_over(a, b)} = {_over(good, below)}"
    return _chance_is(f"You try until the first hit, and each try is a hit with this chance. What's the chance that it comes exactly on try {k}?", f"p = {_over(a, b)}", good, below,
                      [(k * good, below), (a ** (k - 1) * miss, below), (below - miss ** k, below), (miss ** k, below), (a, b)], f"{before}, and then a hit: {_f(said)}.{_reduced(good, below)}")


def _dis_by(rng: Rng) -> Made:
    (a, b), k = _hit(rng), rng.int(2, 3)
    miss, below = (b - a) ** k, b ** k
    why = f"{'Both' if k == 2 else 'All 3'} tries miss with the chance {_f(_over(miss, below))}. The rest is {_f(f'1 - {_over(miss, below)} = {_over(below - miss, below)}')}."
    return _chance_is(f"You try until the first hit, and each try is a hit with this chance. What's the chance that you need at most {k} tries?", f"p = {_over(a, b)}", below - miss, below, [(miss, below), (a ** k, below), (k * a, k * b), ((b - a) ** (k - 1) * a, below)], why)


def _dis_wait(rng: Rng) -> Made:
    p, right = rng.pick([(1, 100), (2, 50), (4, 25), (5, 20), (10, 10), (20, 5), (25, 4), (50, 2)])
    done = rng.pick([0, 0, 3, 5, 8, 12])
    ask = f"You've had {done} misses in a row. How many more tries do you need on average until the first hit?" if done else "How many tries do you need on average until the first hit?"
    start = "The misses so far don't change anything. " if done else ""
    return _whole(ask, f"p = {_hundredths(p)}", right, _without([p, right - done, right + done, right * 2, max(1, right // 2)], right), f"{start}On average it takes 1 divided by the chance: {_f(f'1 : {_hundredths(p)} = {right}')}.")


def _dis_rate(rng: Rng) -> Made:
    unit, each, k = rng.pick([10, 15, 20, 30]), rng.int(2, 9), rng.int(2, 6)
    right = each * k
    return _whole(f"A web page gets {each} visits in {unit} minutes on average. How many do you expect in this time?", _of(unit * k, "minutes"), right, _without([each + k, each, unit * k // each, each * unit], right), f"That's {k} times as long, so expect {k} times as many: {_f(f'{k} {DOT} {each} = {right}')}.")


def _dis_events(rng: Rng) -> Made:
    root = rng.int(2, 12)
    mean = root * root
    said = f"\\sqrt{{{mean}}} = {root}"
    why = f"For a Poisson distribution, the variance is the same as the mean, so take the root: {_f(said)}."
    return _whole("The number of events follows a Poisson distribution with this mean. What's its standard deviation?", f"\\mu = {mean}", root, _without([mean, mean // 2, 2 * root, root * mean], root), why)


def _dis_flat(rng: Rng) -> Made:
    a, wide = rng.int(0, 10), rng.int(4, 12)
    low = rng.int(0, wide - 2)
    size = rng.int(1, wide - low - 1)
    b, c, d = a + wide, a + low, a + low + size
    why = f"The part is {size} wide, and everything together is {wide} wide: {_f(_over(size, wide))}.{_reduced(size, wide)}"
    return _chance_is(f"X can be any number between {a} and {b}, and all places are alike. What's this chance?", f"P({c} < X < {d})", size, wide, [(size + 1, wide + 1), (wide - size, wide), (size, b), (1, wide), (c, d)], why)


def _dis_height(rng: Rng) -> Made:
    a, wide = rng.int(0, 12), rng.int(3, 15)
    why = f"The area is 1, and it's {wide} wide: {_f(f'1 : {wide} = {_over(1, wide)}')}."
    return _chance_is("X can be any number between these two, and all places are alike. How high is the density?", f"{a} < X < {a + wide}", 1, wide, [(1, a + wide), (1, 2 * a + wide), (2, wide), (1, wide + 1), (1, wide - 1)], why)


def _dis_falling(rng: Rng) -> Made:
    wide = rng.pick([4, 5, 6, 8, 10])
    c = rng.int(1, wide - 1)
    part = wide - c
    good, below = part * part, wide * wide
    why = f"It's a small triangle, {part} wide out of {wide} and lower by the same factor: {_f(f'({_over(part, wide)})^2 = {_over(good, below)}')}.{_reduced(good, below)}"
    return _chance_is(f"A density falls in a straight line from 0 to {wide}, where it reaches 0. What's this chance?", f"P(X > {c})", good, below, [(part, wide), (c, wide), (below - good, below), (c * c, below)], why)


def _dis_rule(rng: Rng) -> Made:
    m, sd, k, side = rng.int(8, 40) * 5, rng.int(2, 9), rng.int(1, 2), rng.int(0, 2)
    inside = 680 if k == 1 else 950
    half = (1000 - inside) // 2
    tex = [f"P({m - k * sd} < X < {m + k * sd})", f"P(X > {m + k * sd})", f"P(X < {m + k * sd})"][side]
    right = [inside, half, 1000 - half][side]
    steps = "one standard deviation" if k == 1 else "two standard deviations"
    start = f"{_parts(inside, 10)}% lie within {steps} of the mean"
    why = [f"{start}.", f"{start}. The rest is split between both sides, so {_parts(half, 10)}% are above.", f"{start}. Above that are {_parts(half, 10)}%, and everything else is below."][side]
    ask = f"X follows a bell curve with the mean {m} and the standard deviation {sd}. How many percent is this chance? Use the rule 68, 95, 99.7."
    return _in_parts(ask, tex, right, 10, [680, 950, 160, 25, 840, 975, 320], why)


def _dis_border(rng: Rng) -> Made:
    (z, percent), m, quarters, low = rng.pick(_BORDERS), rng.int(2, 9) * 100, rng.int(1, 4), rng.int(0, 1) == 1
    sd = 25 * quarters
    step = z * quarters // 4
    right = m - step if low else m + step
    share = 100 - percent if low else percent
    start = f"By symmetry, {_f(f'z = -{_hundredths(z)}')} has {share}% to its left. " if low else ""
    sign = "-" if low else "+"
    why = f"{start}Go from the mean by {_hundredths(z)} standard deviations: {_f(f'{m} {sign} {_hundredths(z)} {DOT} {sd} = {right}')}."
    ask = f"To the left of {_f(f'z = {_hundredths(z)}')} is {percent}% of a bell curve. Which value of X has {share}% below it?"
    return _whole(ask, _said(f"\\mu = {m}", f"\\sigma = {sd}"), right, _without([2 * m - right, m + sd, m - sd, m + percent, m], right), why)


def _tenthousandths(n: int) -> str:
    return f"0.{n:04}"


def _dis_areas(rng: Rng) -> Made:
    (z, left), side = rng.pick(_LEFT_OF), rng.int(0, 2)
    size, rest = _parts(z, 10), 10000 - left
    right = [rest, rest, left - rest][side]
    tex = [f"P(Z > {size})", f"P(Z < -{size})", f"P(-{size} < Z < {size})"][side]
    one = _f(f"1 - {_tenthousandths(left)} = {_tenthousandths(rest)}")
    both = _f(f"{_tenthousandths(left)} - {_tenthousandths(rest)} = {_tenthousandths(right)}")
    why = [f"Everything that isn't to the left: {one}.", f"By symmetry, it's as much as to the right of {size}: {one}.", f"To the left of {_f(f'-{size}')} is {one}, so between them is {both}."][side]
    near = _without([left, rest, left - rest, 5000 - rest, 2 * rest, rest // 2, left // 2], right)
    return _math("Z follows the standard bell curve. You know the first chance. What's the second one?", _said(f"P(Z < {size}) = {_tenthousandths(left)}", f"{tex} = {{?}}"), _tenthousandths(right), _tenthousandths(right), [_tenthousandths(v) for v in near], why)


def _dis_total(rng: Rng) -> Made:
    root, sd, m = rng.int(2, 7), rng.int(2, 9), rng.int(4, 20) * 5
    n, right = root * root, root * sd
    why = f"Variances add, so the standard deviation grows with the root of {n}: {_f(f'{root} {DOT} {sd} = {right}')}."
    return _whole(f"A box holds {n} parts. The weight of one part follows a bell curve with these numbers. What's the standard deviation of the weight of all {n} together?", _said(f"\\mu = {m}", f"\\sigma = {sd}"), right, _without([n * sd, sd, right * sd, n * m, root * m], right), why)


def _dis_load(rng: Rng) -> Made:
    root, sd, m, z = rng.int(2, 6), rng.int(2, 9), rng.int(6, 20) * 5, rng.pick([-3, -2, -1, 1, 2, 3])
    n = root * root
    middle, wide = n * m, root * sd
    load = middle + z * wide
    score = f"{_tall(f'{load} - {middle}', str(wide))} = {z}"
    why = f"All together weigh {_f(f'{n} {DOT} {m} = {middle}')} on average, with the standard deviation {_f(f'{root} {DOT} {sd} = {wide}')}: {_f(score)}."
    return _whole(f"One part has these numbers. {n} independent parts weigh {load} together. What's the z-score of that?", _said(f"\\mu = {m}", f"\\sigma = {sd}"), z, _without([-z, z * root, 0, z + 1, z - 1], z), why)


def _dis_half(rng: Rng) -> Made:
    k, which = rng.int(20, 90), rng.int(0, 3)
    ask = ["at least", "more than", "at most", "fewer than"][which]
    first = [k, k + 1, k, k - 1][which]
    up = which < 2
    right = 2 * first - 1 if up else 2 * first + 1
    why = f"The {'first' if up else 'last'} bar that counts is {first}. It {'begins' if up else 'ends'} half a step {'below' if up else 'above'} that, at {_f(_parts(right, 2))}."
    return _in_parts(f"You use a bell curve for the number of hits, with half steps. Where does the area {'begin' if up else 'end'}?", f"\\text{{{ask} {k} hits}}", right, 2, [2 * k, 2 * k + 1, 2 * k - 1, 2 * k + 3, 2 * k - 3], why)


#: A share p and how many people, where the standard error is whole. The share and the error count hundredths.
_CLEAN_SHARES = ((50, 100, 5), (50, 625, 2), (50, 2500, 1), (20, 100, 4), (80, 100, 4), (20, 400, 2), (80, 400, 2), (20, 1600, 1), (80, 1600, 1),
                 (10, 100, 3), (90, 100, 3), (10, 225, 2), (90, 225, 2), (10, 900, 1), (90, 900, 1), (36, 64, 6), (64, 64, 6), (36, 144, 4), (64, 144, 4), (36, 256, 3), (64, 256, 3), (36, 576, 2), (64, 576, 2))
#: The rule of thumb: how many people, and the margin in tenths of a percentage point.
_THUMBS = ((100, 100), (400, 50), (625, 40), (1600, 25), (2500, 20), (10000, 10))
#: The root of how many values there are, and t for 95%, in thousandths.
_SMALL_T = ((2, 3182), (3, 2306), (4, 2131), (5, 2064))
#: Two short sides of a right triangle, and the long one.
_RIGHT_SIDES = ((3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 6, 10), (4, 3, 5), (9, 12, 15), (12, 5, 13), (8, 15, 17))


def _thousandths(n: int) -> str:
    """2.776, 0.05 or 4, from 2776, 50 or 4000."""
    whole, rest = divmod(n, 1000)
    digits = f"{rest:03}".rstrip("0")
    return f"{whole}{f'.{digits}' if digits else ''}"


def _in_hundredths(ask: str, tex: str, right: int, wrong: list[int], why: str) -> Made:
    """A question whose answer has two decimals. The numbers count hundredths."""
    return _math(ask, tex, _hundredths(right), _hundredths(right), [_hundredths(w) for w in _without(wrong, right)], why)


def _sam_scale(rng: Rng) -> Made:
    n, k, times = rng.int(4, 20) * 10, rng.int(5, 35), rng.int(5, 60)
    people, right = n * times, k * times
    why = f"The share in the sample is {_f(_over(k, n))}. Take the same share of all: {_f(f'{_over(k, n)} {DOT} {people} = {right}')}."
    tex = _said(_of(n, "homes asked"), _of(k, "with a garden"))
    return _whole(f"A town has {people} homes. You ask some of them by lot. About how many homes in the town have a garden?", tex, right, _without([k * n, people - right, people // k, right + times, right - times], right), why)


def _sam_strata(rng: Rng) -> Made:
    a, b, k = rng.int(2, 9), rng.int(2, 9), rng.int(3, 12)
    size = rng.pick((10, 20, 50))
    n, right = (a + b) * k, a * k
    why = f"The first group is {_f(_over(a * size, (a + b) * size))} of everybody, so it gets the same share of the sample: {_f(f'{_over(a * size, (a + b) * size)} {DOT} {n} = {right}')}."
    return _whole(f"Two groups have these sizes. You want a stratified sample of {n}. How many come from the first group?", _said(str(a * size), str(b * size)), right, _without([b * k, n // 2, n - a, a * size // 10], right), why)


def _sam_weight(rng: Rng) -> Made:
    w, p = rng.pick((1, 2, 3, 4, 6, 7, 8, 9)), rng.int(1, 9)
    q = rng.pick([v for v in range(1, 10) if v != p])
    right = w * p + (10 - w) * q
    said = f"{_parts(w, 10)} {DOT} {p * 10} + {_parts(10 - w, 10)} {DOT} {q * 10} = {right}"
    return _whole(f"{w * 10}% of a town are under 60, and {100 - w * 10}% are older. In a poll, this many percent of each group say yes. How many percent of the whole town is that?", _said(f"\\text{{under 60: }} {p * 10}", f"\\text{{older: }} {q * 10}"),
                  right, _without([5 * (p + q), (10 - w) * p + w * q, 10 * p, 10 * q], right), f"Weight each group by its true share: {_f(said)}.")


def _sam_means(rng: Rng) -> Made:
    a, b, c, m = rng.int(1, 9), rng.int(1, 9), rng.int(1, 9), rng.int(7, 12)
    last = 4 * m - a - b - c
    values = [a, b, c, last]
    why = f"The mean of a sample is right on average, so it's the mean of the population: {_f(f'{4 * m} : 4 = {m}')}."
    return _whole("These four numbers are the whole population. You draw two of them, and take their mean. What's the mean of all the means that you can get?", ", ".join(map(str, values)), m, _without([2 * m, 4 * m, max(values), min(values), m // 2], m), why)


def _sam_error(rng: Rng) -> Made:
    root, right = rng.int(2, 12), rng.int(1, 9)
    n, sd = root * root, root * right
    below = f"\\sqrt{{{n}}}"
    steps = f"{_tall(str(sd), below)} = {_over(sd, root)} = {right}"
    why = f"Divide by the root of how many values there are: {_f(steps)}."
    return _whole("What's the standard error of the mean?", _said(f"\\sigma = {sd}", f"n = {n}"), right, _without([sd, root, sd * root, right * 2, root + right], right), why)


def _sam_values(rng: Rng) -> Made:
    root, error = rng.int(2, 12), rng.int(1, 6)
    sd, right = root * error, root * root
    why = f"The root of the number has to be {_f(f'{sd} : {error} = {root}')}, so you need {_f(f'{root}^2 = {right}')} values."
    return _whole("How many values do you need for this standard error of the mean?", _said(f"\\sigma = {sd}", f"SE = {error}"), right, _without([root, sd * error, sd, 2 * root, sd * sd], right), why)


def _sam_factor(rng: Rng) -> Made:
    n, k = rng.int(2, 40) * 10, rng.pick((2, 3, 4, 5, 10))
    margin, right = k * rng.int(1, 4), n * k * k
    why = f"The margin should be {k} times as small. The root of the number needs a factor of {k}, so the number needs {_f(f'{k}^2 = {k * k}')}: {_f(f'{k * k} {DOT} {n} = {right}')}."
    return _whole(f"With this many values, the margin of error is {margin}. How many values do you need for the margin {margin // k}?", _of(n, "values"), right, _without([n * k, n * k * 2, n + k * k, n * k * k * k], right), why)


def _sam_share(rng: Rng) -> Made:
    p, n, right = rng.pick(_CLEAN_SHARES)
    said = f"\\sqrt{{{_tall(f'{_hundredths(p)} {DOT} {_hundredths(100 - p)}', str(n))}}} = {_hundredths(right)}"
    return _in_hundredths("What's the standard error of the share?", _said(f"p = {_hundredths(p)}", f"n = {n}"), right, [right * 2, right + 1, right * 10, right + 3, p // 10, right * 5], f"Multiply the chances of yes and no, divide by how many you ask, and take the root: {_f(said)}.")


def _sam_margin(rng: Rng) -> Made:
    root, error = rng.int(2, 10), rng.int(1, 6)
    n, sd, right = root * root, root * error, 196 * error
    near = [100 * error, 196 * sd, 98 * error, 392 * error, 165 * error, right + 100]
    return _in_hundredths("How large is the margin of error for the mean, with 95%? Use 1.96.", _said(f"\\sigma = {sd}", f"n = {n}"), right, near,
                 f"The standard error is {_f(f'{sd} : {root} = {error}')}, and the margin is {_f(f'1.96 {DOT} {error} = {_hundredths(right)}')}.")


def _sam_end(rng: Rng) -> Made:
    m, error, low = rng.int(30, 200), rng.int(1, 5), rng.int(0, 1) == 1
    right = 100 * m - 196 * error if low else 100 * m + 196 * error
    near = [200 * m - right, 100 * m - 100 * error, 100 * m + 100 * error, 100 * m - 196, 100 * m + 196, 100 * m]
    sign = "-" if low else "+"
    return _in_hundredths(f"Where does the 95% interval for the mean {'begin' if low else 'end'}? Use 1.96.", _said(f"\\bar{{x}} = {m}", f"SE = {error}"), right, near,
                 f"Go {'down' if low else 'up'} by the margin of error: {_f(f'{m} {sign} 1.96 {DOT} {error} = {_hundredths(right)}')}.")


def _sam_middle(rng: Rng) -> Made:
    a, wide, mean = rng.int(10, 150), rng.int(3, 24), rng.int(0, 1) == 1
    b = a + wide
    right = a + b if mean else wide
    half = _f(f"{_tall(f'{a} + {b}' if mean else f'{b} - {a}', '2')} = {_parts(right, 2)}")
    why = f"The mean is in the middle: {half}." if mean else f"The margin goes from the middle to an end, so it's half of the whole width: {half}."
    ask = "What's the mean of the sample" if mean else "How large is the margin of error"
    return _in_parts(f"This is a 95% interval. {ask}?", f"{a} < \\mu < {b}", right, 2, [2 * wide, 2 * a, 2 * b, a + b if not mean else wide], why)


def _sam_thumb(rng: Rng) -> Made:
    (n, margin), back = rng.pick(_THUMBS), rng.int(0, 1) == 1
    points, share, root = _parts(margin, 10), _thousandths(margin), math.isqrt(n)
    if back:
        square = f"{share}^2"
        tex = f"{points} \\text{{ percentage points}}"
        why = f"Turn the rule of thumb around: {_f(f'{_over(1, square)} = {n}')}."
        return _whole("You want this margin of error for a share. How many people does the rule of thumb say?", tex, n, _without([root, n * 2, n // 2, n * 4, n // 4], n), why)
    why = f"The rule of thumb is 1 divided by the root of how many you ask: {_f(f'{_over(1, root)} = {share}')}, and that's {points} percentage points."
    return _in_parts("What margin of error does the rule of thumb give for a share? Answer in percentage points.", _of(n, "people"), margin, 10, [margin * 2, margin // 2, root, margin + 10, margin * 3], why)


def _sam_need(rng: Rng) -> Made:
    margin, half = rng.int(1, 5), rng.int(2, 10)
    sd, root = margin * half, 2 * half
    right = root * root
    said = f"({_tall(f'2 {DOT} {sd}', str(margin))})^2 = {root}^2 = {right}"
    return _whole("How many values do you need for this margin of error, with about 95%? Use 2 instead of 1.96.", _said(f"\\sigma = {sd}", f"E = {margin}"), right, _without([root, half * half, half, 2 * sd * margin, 2 * right], right), f"Twice the standard deviation, divided by the margin, and then the square: {_f(said)}.")


def _sam_miss(rng: Rng) -> Made:
    level, tens = rng.pick((80, 90, 95, 99)), rng.int(1, 9)
    n = tens * 100
    right = (100 - level) * tens
    why = f"{level}% of them catch it, so {100 - level}% miss: {_f(f'{_hundredths(100 - level)} {DOT} {n} = {right}')}."
    return _whole(f"{n} labs each publish one interval at this level. About how many of the intervals miss the truth?", f"{level}\\%", right, _without([n - right, 100 - level, right * 2, tens, 5 * tens], right), why)


def _sam_small(rng: Rng) -> Made:
    (root, t), error = rng.pick(_SMALL_T), rng.int(1, 6)
    n, s, right = root * root, root * error, t * error
    near = _without([1960 * error, t * s, t, right + 1000, 1000 * error, t * s // n], right)
    return _math(f"For {n - 1} degrees of freedom and 95%, t is {_thousandths(t)}. How large is the margin of error of the mean?", _said(f"s = {s}", f"n = {n}"), _thousandths(right), _thousandths(right), [_thousandths(v) for v in near],
                 f"The standard error is {_f(f'{s} : {root} = {error}')}, and the margin is {_f(f'{_thousandths(t)} {DOT} {error} = {_thousandths(right)}')}.")


def _sam_gap(rng: Rng) -> Made:
    a, b, right = rng.pick(_RIGHT_SIDES)
    steps = f"\\sqrt{{{a}^2 + {b}^2}} = \\sqrt{{{right * right}}} = {right}"
    why = f"The variances add: {_f(steps)}."
    return _whole("The means of two groups have these standard errors. What's the standard error of the difference?", _said(f"SE_1 = {a}", f"SE_2 = {b}"), right, _without([a + b, abs(a - b), right * right, max(a, b)], right), why)


def _sam_apart(rng: Rng) -> Made:
    (a, b, error), m, gap = rng.pick(_RIGHT_SIDES[:5]), rng.int(40, 90), rng.int(5, 40)
    right = gap - 2 * error
    zero = "0 is inside, and it could be luck" if right <= 0 else "0 is outside"
    root = f"\\sqrt{{{a}^2 + {b}^2}} = {error}"
    why = f"The error of the difference is {_f(root)}. Go two of them down: {_f(f'{gap} - 2 {DOT} {error} = {right}')}. The interval ends at {gap + 2 * error}, so {zero}."
    return _whole(f"Two groups have the means {m + gap} and {m}, with these standard errors. Where does the interval for the difference begin? Go two standard errors to each side.", _said(f"SE_1 = {a}", f"SE_2 = {b}"), right,
                  _without([gap - error, gap - 2 * (a + b), gap + 2 * error, gap, gap - a - b], right), why)


def _sam_three(rng: Rng) -> Made:
    n = rng.pick((10, 12, 15, 20, 24, 30, 50, 60, 75, 90, 100, 120, 150, 200, 300, 500, 600, 1000, 1500))
    why = f"The rule of three: divide 3 by the number of tries. That's {_f(_over(3, n))}.{_reduced(3, n)}"
    return _chance_is("Something never happened in this many tries. How large can its chance be, with 95% confidence? Use the rule of three.", _of(n, "tries"), 3, n, [(1, n), (5, n), (3, 100), (1, 3 * n), (2, n)], why)


def _sam_two(rng: Rng) -> Made:
    n = rng.int(3, 20)
    k = rng.int(0, n)
    total = _f(f"{_tall(f'{k} + 2', f'{n} + 4')} = {_over(k + 2, n + 4)}")
    why = f"Act as if there had been two more hits and two more misses: {total}.{_reduced(k + 2, n + 4)}"
    return _chance_is("The sample is small. Add two hits and two misses. What's the share then?", _said(_of(k, "hits"), _of(n, "tries")), k + 2, n + 4, [(k + 2, n + 2), (k, n) if 0 < k < n else (1, n + 1), (k + 1, n + 4), (k + 1, n + 2), (k + 2, n + 5)], why)


def _sam_fish(rng: Rng) -> Made:
    marked, again, q = rng.int(3, 20) * 10, rng.int(3, 12), rng.int(2, 9)
    caught, right = again * q, marked * q
    steps = f"{_tall(f'{marked} {DOT} {caught}', str(again))} = {right}"
    why = f"Marked fish times the second catch, divided by the marked ones in it: {_f(steps)}."
    return _whole(f"You mark {marked} fish in a lake. This is what you catch later. About how many fish are there?", _said(_of(caught, "fish"), _of(again, "of them marked")), right, _without([marked + caught - again, marked + caught, marked * again, caught * again, right + marked], right), why)


def _sam_tanks(rng: Rng) -> Made:
    k, gap = rng.int(2, 9), rng.int(4, 30)
    top = k * gap
    right = top + gap - 1
    why = f"Add the usual gap to the largest number: {_f(f'{top} + {_over(top, k)} - 1 = {right}')}."
    return _whole(f"Things are numbered 1, 2, 3 and so on. You've seen {k} of them, and this is the largest number. How many are there, about?", str(top), right, _without([top, right + 1, 2 * top - 1, top + k - 1, top + k], right), why)


def _sam_cut(rng: Rng) -> Made:
    runs, level = rng.int(1, 10) * 1000, rng.pick((80, 90, 95, 98))
    right = runs * (100 - level) // 200
    why = f"{100 - level}% are outside, half of them at each end: {_f(f'{_thousandths((100 - level) * 5)} {DOT} {runs} = {right}')}."
    return _whole(f"For a bootstrap, you put these means in order. You want the middle {level}%. How many do you cut off at each end?", _of(runs, "means"), right, _without([2 * right, 100 - level, runs * level // 100, right // 2, right * 10], right), why)


#: A line in percent, and by how many tests you can divide it.
_LINES = ((5, (2, 5, 10, 25, 50)), (10, (2, 4, 5, 10, 20, 50)), (1, (2, 5, 10)))


def _in_thousandths(ask: str, tex: str, right: int, wrong: list[int], why: str) -> Made:
    """A question whose answer has three decimals. The numbers count thousandths."""
    return _math(ask, tex, _thousandths(right), _thousandths(right), [_thousandths(w) for w in _without(wrong, right)], why)


def _tst_guess(rng: Rng) -> Made:
    kinds, most = rng.pick(((2, 8), (3, 4), (4, 4), (5, 3), (6, 3)))
    k = rng.int(2, most)
    ways = kinds ** k
    why = f"Each guess is right with the chance {_f(_over(1, kinds))}, and they're independent: {_f(f'({_over(1, kinds)})^{k} = {_over(1, ways)}')}."
    return _chance_is("Somebody only guesses. How likely is it that all the answers are right?", _said(_of(k, "questions"), _of(kinds, "choices each")), 1, ways, [(1, kinds * k), (k, ways), (1, kinds), (2, ways), (1, 2 * ways)], why)


def _tst_most(rng: Rng) -> Made:
    n = rng.int(4, 10)
    ways = 2 ** n
    why = f"One way has {n} heads, and {n} ways have {n - 1}: {_f(_over(n + 1, ways))}.{_reduced(n + 1, ways)}"
    ask = "You toss a fair coin. What's the p-value for this result or an even better one? Count only the side with many heads."
    return _chance_is(ask, _said(_of(n, "tosses"), _of(n - 1, "heads")), n + 1, ways, [(n, ways), (1, ways), (2 * n + 2, ways), (n - 1, ways), (n - 1, n)], why)


def _tst_sign(rng: Rng) -> Made:
    n = rng.int(4, 12)
    ways = 2 ** n
    why = f"If it's only luck, each one is like a coin toss. All better or all worse is just as extreme, so there are two ways: {_f(_over(2, ways))}.{_reduced(2, ways)}"
    ask = "All of these people say that the new version is better. What's the p-value of the sign test, for both sides?"
    return _chance_is(ask, _of(n, "people"), 2, ways, [(1, ways), (4, ways), (1, n), (2, n), (n, ways)], why)


def _tst_deal(rng: Rng) -> Made:
    a, b = rng.int(2, 5), rng.int(2, 5)
    ways = math.comb(a + b, a)
    why = f"There are {_f(f'{_binom(a + b, a)} = {ways}')} ways to deal out the labels, and one of them is this one."
    ask = "All values in group A are larger than those in group B. You shuffle the labels. How likely is it that A gets all of the largest values again?"
    return _chance_is(ask, _said(f"\\text{{A: }} {a}", f"\\text{{B: }} {b}"), 1, ways, [(1, a * b), (1, a + b), (2, ways), (1, 2 ** (a + b)), (a, ways)], why)


def _tst_both(rng: Rng) -> Made:
    one, back = rng.int(2, 99), rng.int(0, 1) == 1
    near = [4 * one, 1000 - one, 1000 - 2 * one, one + 25]
    if back:
        why = f"One side is half of both: {_f(f'{_thousandths(2 * one)} : 2 = {_thousandths(one)}')}."
        ask = "This is the p-value for both sides of a bell curve. What's the one for the side on which the result lies?"
        return _in_thousandths(ask, f"p = {_thousandths(2 * one)}", one, [2 * one, *near], why)
    why = f"The other side is just as large, so take it twice: {_f(f'2 {DOT} {_thousandths(one)} = {_thousandths(2 * one)}')}."
    ask = "This is the p-value for one side of a bell curve, the one on which the result lies. What's the p-value for both sides?"
    return _in_thousandths(ask, f"p = {_thousandths(one)}", 2 * one, [one, *near], why)


def _tst_alarms(rng: Rng) -> Made:
    line, n = rng.pick((1, 5, 10)), rng.int(2, 30) * 10
    right = n * line
    why = f"Each test sets off a false alarm with the chance {_f(_hundredths(line))}: {_f(f'{n} {DOT} {_hundredths(line)} = {_hundredths(right)}')}."
    return _in_hundredths("You do this many tests, and nothing is going on in any of them. How many false alarms do you expect?", _said(_of(n, "tests"), f"\\alpha = {_hundredths(line)}"), right, [100 * n - right, 2 * right, 100 * line, 10 * right, right + 100], why)


def _tst_share_line(rng: Rng) -> Made:
    line, parts = rng.pick(_LINES)
    m = rng.pick(parts)
    right = 10 * line // m
    why = f"The Bonferroni correction divides the line by the number of tests: {_f(f'{_hundredths(line)} : {m} = {_thousandths(right)}')}."
    return _in_thousandths("You do several tests, and want the chance of even one false alarm below this. Where's the line for each test?", _said(f"\\alpha = {_hundredths(line)}", _of(m, "tests")), right, [10 * line, 2 * right, 10 * right, 5 * right, right + 5, 3 * right], why)


def _tst_wrong(rng: Rng) -> Made:
    good, power, line = rng.int(1, 6), rng.int(4, 9) * 10, rng.pick((1, 5, 10))
    found, alarms = good * power, (10 - good) * line
    both = found + alarms
    why = f"They find {_f(f'{good * 100} {DOT} {_hundredths(power)} = {found}')} good ones, and get {_f(f'{1000 - good * 100} {DOT} {_hundredths(line)} = {alarms}')} false alarms. So {_f(_over(alarms, both))} of the discoveries are wrong.{_reduced(alarms, both)}"
    ask = f"A lab tests 1000 ideas, and {good * 100} of them are good. What share of its discoveries is wrong?"
    return _chance_is(ask, _said(f"\\text{{power }} {_hundredths(power)}", f"\\alpha = {_hundredths(line)}"), alarms, both, [(line, 100), (found, both), (alarms, 1000), (100 - power, 100), (10 - good, 10)], why)


def _tst_miss(rng: Rng) -> Made:
    power, tens = rng.int(4, 19) * 5, rng.int(1, 9)
    right = (100 - power) * tens
    why = f"The power is the chance of finding it, so {_f(f'1 - {_hundredths(power)} = {_hundredths(100 - power)}')} is the chance of a miss: {_f(f'{_hundredths(100 - power)} {DOT} {tens * 100} = {right}')}."
    return _whole(f"{tens * 100} studies look for the same effect, and it's really there. About how many of them miss it?", f"\\text{{power }} {_hundredths(power)}", right, _without([power * tens, 5 * tens, 100 - power, 2 * right, right // 2], right), why)


def _tst_mean(rng: Rng) -> Made:
    root, error, claim, z = rng.int(2, 10), rng.int(1, 6), rng.int(40, 200), _nonzero(rng, -5, 5)
    mean, sd = claim + z * error, root * error
    away = f"{_tall(f'{mean} - {claim}', str(error))} = {z}"
    why = f"The standard error is {_f(f'{sd} : {root} = {error}')}. So the mean is {_f(away)} of them away."
    ask = f"The claim is that the mean is {claim}. How many standard errors is the sample away from it? Below the claim, the answer is negative."
    return _whole(ask, _said(f"\\bar{{x}} = {mean}", f"\\sigma = {sd}", f"n = {root * root}"), z, _without([-z, mean - claim, 2 * z, z + 2, z - 2], z), why)


def _tst_share(rng: Rng) -> Made:
    (p, n, error), z = rng.pick(_CLEAN_SHARES), rng.int(1, 4)
    z = -z if p > 50 or (p == 50 and rng.int(0, 1) == 1) else z
    seen = p + z * error
    below = f"\\sqrt{{{_tall(f'{_hundredths(p)} {DOT} {_hundredths(100 - p)}', str(n))}}} = {_hundredths(error)}"
    away = f"{_tall(f'{_hundredths(seen)} - {_hundredths(p)}', _hundredths(error))} = {z}"
    why = f"The claim goes under the root: {_f(below)}. The distance is {_f(away)} of these."
    ask = f"The claim is that the share is {_hundredths(p)}. How many standard errors is the sample away from it? Below the claim, the answer is negative."
    return _whole(ask, _said(f"\\hat{{p}} = {_hundredths(seen)}", f"n = {n}"), z, _without([-z, 2 * z, z * error, z + 2, z - 2], z), why)


def _tst_pooled(rng: Rng) -> Made:
    x, y, share, d = rng.int(1, 5), rng.int(1, 5), rng.int(10, 60), rng.int(1, 9)
    a, b = x * share + d, y * share - d
    n, m = 100 * x, 100 * y
    said = f"{_tall(f'{a} + {b}', f'{n} + {m}')} = {_over(a + b, n + m)} = {_hundredths(share)}"
    why = f"If both groups are really one, put them together: {_f(said)}."
    ask = "Two groups have these hits. The null hypothesis says that they're the same. What's the pooled share?"
    return _in_hundredths(ask, _said(f"{a} \\text{{ of }} {n}", f"{b} \\text{{ of }} {m}"), share, [share + d, share - d, 2 * share, share // 2, share + 10], why)


def _tst_two(rng: Rng) -> Made:
    (a, b, error), z, m = rng.pick(_RIGHT_SIDES), rng.int(1, 5), rng.int(20, 90)
    gap = z * error
    root = f"\\sqrt{{{a}^2 + {b}^2}} = {error}"
    why = f"The error of the difference is {_f(root)}, and {_f(f'{gap} : {error} = {z}')}."
    ask = f"Two groups have the means {m + gap} and {m}, with these standard errors. How many standard errors is the difference away from 0?"
    return _whole(ask, _said(f"SE_1 = {a}", f"SE_2 = {b}"), z, _without([gap, z + 2, 2 * z, error, a + b], z), why)


def _tst_free(rng: Rng) -> Made:
    n, which = rng.int(4, 40), rng.int(0, 2)
    kinds = rng.int(3, 12)
    if which == 2:
        why = f"All counts add up to the total, so the last one is fixed: {_f(f'{kinds} - 1 = {kinds - 1}')}."
        return _whole("You test with chi-squared if these kinds are equally likely. How many degrees of freedom are there?", _said(_of(kinds, "kinds"), _of(kinds * n, "things counted")), kinds - 1, _without([kinds, kinds - 2, kinds * n - 1, n - 1], kinds - 1), why)
    if which == 1:
        why = f"Take the difference in each pair first. That's one list with {n} values: {_f(f'{n} - 1 = {n - 1}')}."
        return _whole("You measure each person before and after. How many degrees of freedom does the paired t-test have?", _of(n, "people"), n - 1, _without([2 * n - 2, 2 * n - 1, n, 2 * n], n - 1), why)
    why = f"The mean is used up, so there's one less than there are values: {_f(f'{n} - 1 = {n - 1}')}."
    return _whole("You test the mean of one list against a claim. How many degrees of freedom does the t-test have?", _of(n, "values"), n - 1, _without([n, n - 2, n + 1, 2 * n], n - 1), why)


def _tst_pairs(rng: Rng) -> Made:
    before, changes, mean = [rng.int(20, 60) for _ in range(4)], [rng.int(-2, 6) for _ in range(3)], rng.int(1, 6)
    changes.append(4 * mean - sum(changes))
    after = [b + c for b, c in zip(before, changes)]
    first, last = (", ".join(map(str, vs)) for vs in (before, after))
    why = f"The changes are {_f(', '.join(map(str, changes)))}. Their mean is {_f(f'{4 * mean} : 4 = {mean}')}."
    ask = "Four people are measured before and after a course, always in the same order. What's the mean of the changes?"
    return _whole(ask, _said(f"\\text{{before: }} {first}", f"\\text{{after: }} {last}"), mean, _without([4 * mean, 2 * mean, max(changes), min(changes), -mean], mean), why)


def _tst_line(rng: Rng) -> Made:
    root, error, claim, high = rng.int(2, 10), rng.int(1, 6), rng.int(40, 200), rng.int(0, 1) == 1
    side, sign = (1, "+") if high else (-1, "-")
    sd, right = root * error, claim + side * 2 * error
    why = f"The standard error is {_f(f'{sd} : {root} = {error}')}. Go two of them away from the claim: {_f(f'{claim} {sign} 2 {DOT} {error} = {right}')}."
    ask = f"The claim is that the mean is {claim}. A result counts if it's 2 standard errors away. Where's the line {'above' if high else 'below'} the claim?"
    return _whole(ask, _said(f"\\sigma = {sd}", f"n = {root * root}"), right, _without([2 * claim - right, claim + side * 2 * sd, claim + side * error, claim, right + error], right), why)


def _tst_fit(rng: Rng) -> Made:
    each, a, b, four = rng.pick((10, 20, 50)), _nonzero(rng, -4, 4), _nonzero(rng, -4, 4), rng.int(0, 1) == 1
    off = [a, b, -a, -b] if four else [a, b, -a - b]
    squares = sum(d * d for d in off)
    right = squares * 100 // each
    why = f"You expect {each} of each kind. The squares of the distances add up to {squares}, and {_f(f'{squares} : {each} = {_hundredths(right)}')}."
    return _in_hundredths("All kinds should be equally likely. How large is chi-squared for these counts?", ", ".join(str(each + d) for d in off), right, [2 * right, squares * 100, right // 2, right + 100, sum(map(abs, off)) * 100 // each], why)


def _tst_field(rng: Rng) -> Made:
    everything, i, j = rng.pick((100, 200, 500)), rng.int(2, 9), rng.int(2, 9)
    row, column, right = 10 * i, everything // 10 * j, i * j
    why = f"The column has {_f(_over(column, everything))} of all, so the row should have the same share there: {_f(f'{row} {DOT} {_over(column, everything)} = {right}')}."
    ask = f"A table counts {everything} people. If the rows and columns have nothing to do with each other, how many do you expect in the field with these totals?"
    return _whole(ask, _said(f"\\text{{row: }} {row}", f"\\text{{column: }} {column}"), right, _without([everything // 4, 2 * right, i + j, abs(row - column), 10 * right, right + 5], right), why)


def _tst_table(rng: Rng) -> Made:
    rows, columns = rng.int(2, 7), rng.int(2, 7)
    right = (rows - 1) * (columns - 1)
    why = f"One less than the rows, times one less than the columns: {_f(f'{rows - 1} {DOT} {columns - 1} = {right}')}."
    return _whole("You test with chi-squared if the rows and the columns of a table have something to do with each other. How many degrees of freedom are there?", _said(_of(rows, "rows"), _of(columns, "columns")), right, _without([rows * columns, rows * columns - 1, rows + columns, rows + columns - 2, right + 2], right), why)


def _tst_part(rng: Rng) -> Made:
    wanted, off = rng.pick((10, 20, 25, 50)), _nonzero(rng, -9, 9)
    right = off * off * 100 // wanted
    said = f"{_tall(f'({wanted + off} - {wanted})^2', str(wanted))} = {_over(off * off, wanted)} = {_hundredths(right)}"
    why = f"Square the distance, and divide by what you expect: {_f(said)}."
    return _in_hundredths("How much does this group add to chi-squared?", _said(f"O = {wanted + off}", f"E = {wanted}"), right, [abs(off) * 100 // wanted, off * off * 100, abs(off) * 100, 2 * right, right + 50, right + 100], why)


def _tst_effect(rng: Rng) -> Made:
    sd, gap, m, n = rng.pick((5, 10, 20, 25)), rng.int(1, 19), rng.int(40, 90), rng.pick((25, 100, 400))
    right = gap * 100 // sd
    why = f"Divide the difference by the standard deviation: {_f(f'{gap} : {sd} = {_hundredths(right)}')}. The number of people doesn't matter."
    ask = f"Two groups with {n} people each have the means {m + gap} and {m}. How large is the effect as Cohen's d?"
    return _in_hundredths(ask, f"s = {sd}", right, [gap * 100, 2 * right, right * math.isqrt(n), right // 2, right + 50, right + 100], why)


def _tst_size(rng: Rng) -> Made:
    effect, half = rng.int(1, 6), rng.int(2, 8)
    sd, root = effect * half, 3 * half
    right = root * root
    said = f"({_tall(f'3 {DOT} {sd}', str(effect))})^2 = {root}^2 = {right}"
    ask = "You plan a study, and the effect should be 3 standard errors away from 0. How many values do you need?"
    return _whole(ask, _said(f"\\text{{effect: }} {effect}", f"\\sigma = {sd}"), right, _without([root, half * half, 3 * half * half, 3 * sd * effect, 2 * right], right), f"Three times the standard deviation, divided by the effect, and then the square: {_f(said)}.")


def _hat(m: int, b: int) -> str:
    """The equation of a line that predicts, such as ``ŷ = 3x - 2``."""
    return f"\\hat{{y}} = {'' if m == 1 else '-' if m == -1 else m}x {'-' if b < 0 else '+'} {abs(b)}"


def _put_in(m: int, x: int, b: int) -> str:
    """The same line with a number in place of x."""
    return f"{m} {DOT} {_signed(x)} {'-' if b < 0 else '+'} {abs(b)} = {m * x + b}"


def _two_rows(xs: list[int], ys: list[int]) -> str:
    return _said(*(f"{name}\\text{{: }} {', '.join(map(str, vs))}" for name, vs in (("x", xs), ("y", ys))))


def _cor_predict(rng: Rng) -> Made:
    m, b, x = _nonzero(rng, -9, 9), _nonzero(rng, -30, 30), rng.int(2, 15)
    right = m * x + b
    why = f"Put the number in for x: {_f(_put_in(m, x, b))}."
    return _whole("This is the line that fits best. What does it predict?", _said(_hat(m, b), f"x = {x}"), right, _without([m * x - b, m + b, m + x + b, -m * x + b, m * (x + b)], right), why)


def _cor_points(rng: Rng) -> Made:
    m, b, x, wide, more = _nonzero(rng, -6, 6), rng.int(20, 60), rng.int(1, 6), rng.int(2, 5), rng.int(2, 6)
    far = x + wide + more
    low, high, right = m * x + b, m * (x + wide) + b, m * far + b
    slope = f"{_tall(f'{high} - {_signed(low)}', f'{x + wide} - {x}')} = {m}"
    why = f"The slope is {_f(slope)}. From the second point, go {more} further: {_f(f'{high} + {_signed(m)} {DOT} {more} = {right}')}."
    ask = f"You lay a line through a cloud, and it goes through these two points. What does it predict for {_f(f'x = {far}')}?"
    return _whole(ask, _said(f"({x}, {low})", f"({x + wide}, {high})"), right, _without([m * far, high + m, high + more, low + m * more, high - m * more], right), why)


def _cor_more(rng: Rng) -> Made:
    m, b, k = _nonzero(rng, -9, 9), _nonzero(rng, -30, 30), rng.int(2, 12)
    why = f"The slope says how much it changes for each 1: {_f(f'{k} {DOT} {_signed(m)} = {k * m}')}. The height at 0 doesn't matter."
    return _whole(f"By how much does the prediction change if x is {k} larger? If it gets smaller, the answer is negative.", _hat(m, b), k * m, _without([k * m + b, m, -k * m, k + m, b], k * m), why)


def _cor_gap(rng: Rng) -> Made:
    m, b, x, gap = _nonzero(rng, -6, 6), _nonzero(rng, -20, 20), rng.int(1, 9), _nonzero(rng, -9, 9)
    on = m * x + b
    why = f"The line says {_f(_put_in(m, x, b))}. The residual is what happened, less what the line says: {_f(f'{on + gap} - {_signed(on)} = {gap}')}."
    return _whole("What's the residual of this point?", _said(_hat(m, b), f"({x}, {on + gap})"), gap, _without([-gap, on, on + gap, on + gap - x, 2 * gap], gap), why)


def _cor_products(rng: Rng) -> Made:
    a, b, u = rng.int(3, 12), rng.int(5, 20), [rng.int(-3, 3) for _ in range(3)]
    v = [rng.int(-4, 4) for _ in range(3)]
    dx, dy = [*u, -sum(u)], [*v, -sum(v)]
    if a - max(map(abs, dx)) < 0:
        a += 9
    parts = [p * q for p, q in zip(dx, dy)]
    right = sum(parts)
    steps = " + ".join(map(_signed, parts))
    first, second = f"\\bar{{x}} = {a}", f"\\bar{{y}} = {b}"
    ask = f"The means are {_f(first)} and {_f(second)}. Multiply how far x and y are from their means, for each pair. What do these products add up to?"
    return _whole(ask, _two_rows([a + p for p in dx], [b + q for q in dy]), right, _without([-right, sum(map(abs, parts)), right + a, 2 * right, right - b, sum(p * p for p in dx)], right), f"The products are {_f(', '.join(map(str, parts)))}: {_f(f'{steps} = {right}')}.")


def _cor_cov(rng: Rng) -> Made:
    n, right = rng.int(4, 21), _nonzero(rng, -12, 12)
    total = right * (n - 1)
    said = f"{_tall(str(total), f'{n} - 1')} = {right}"
    why = f"Divide by one less than the number of pairs: {_f(said)}."
    ask = f"You multiplied the distances from the means for each of {n} pairs. This is the sum of all products. What's the covariance of the sample?"
    return _whole(ask, str(total), right, _without([total, -right, total * n, right * 2, right + n], right), why)


def _cor_r(rng: Rng) -> Made:
    r, a, b = _nonzero(rng, -19, 19) * 5, rng.pick((2, 4, 5, 10)), rng.pick((2, 3, 5, 6, 10))
    cov = r * a * b
    said = f"{_tall(_hundredths(cov), f'{a} {DOT} {b}')} = {_hundredths(r)}"
    why = f"Divide the covariance by both standard deviations: {_f(said)}."
    return _in_hundredths("What's the correlation?", _said(f"s_{{xy}} = {_hundredths(cov)}", f"s_x = {a}", f"s_y = {b}"), r, [-r, cov // a, r // 2, 100 - abs(r), r + 10, r - 10], why)


def _cor_sums(rng: Rng) -> Made:
    p, q, k, r = rng.int(1, 5), rng.int(1, 5), rng.pick((5, 10, 20)), _nonzero(rng, -9, 9) * 10
    if p == q:
        q += 1
    size = 100 if r * k * p * q % 100 else k
    xx, yy, xy = size * p * p, size * q * q, r * size * p * q // 100
    root = f"\\sqrt{{{xx} {DOT} {yy}}}"
    why = f"Divide the sum of the products by the root of both sums of squares, multiplied: {_f(f'{_tall(str(xy), root)} = {_over(xy, size * p * q)} = {_hundredths(r)}')}."
    return _in_hundredths("These are the sums of the products and of the squares around the means. What's the correlation?", _said(f"S_{{xy}} = {xy}", f"S_{{xx}} = {xx}", f"S_{{yy}} = {yy}"), r, [-r, 100 * xy // xx, r // 2, 100 - abs(r), r + 10, r - 10], why)


def _cor_units(rng: Rng) -> Made:
    cov, k, n = _nonzero(rng, -9, 9), rng.pick((10, 60, 100, 1000)), rng.int(5, 90)
    if rng.int(0, 1):
        why = f"Every distance from the mean is {k} times as large, and so is every product: {_f(f'{k} {DOT} {_signed(cov)} = {k * cov}')}."
        return _whole(f"You change the unit of x, so every x gets {k} times as large. What's the covariance now?", f"s_{{xy}} = {cov}", k * cov, _without([cov, k * k * cov, cov + k, -k * cov], k * cov), why)
    why = f"The distances from the mean stay the same, so the covariance does, too: {_f(str(cov))}."
    return _whole(f"You add {n} to every x. What's the covariance now?", f"s_{{xy}} = {cov}", cov, _without([cov + n, cov * n, -cov, cov - n], cov), why)


def _cor_ranks(rng: Rng) -> Made:
    places = rng.shuffled([1, 2, 3, 4, 5])
    gaps = [i - p for i, p in enumerate(places, 1)]
    squares = sum(d * d for d in gaps)
    right = 100 - 5 * squares
    said = f"1 - {_tall(f'6 {DOT} {squares}', f'5 {DOT} 24')} = {_hundredths(right)}"
    why = f"The differences are {_f(', '.join(map(str, gaps)))}, and their squares add up to {squares}: {_f(said)}."
    return _in_hundredths("Two judges put five cakes in order. These are the places that they give to the same cakes. What's the rank correlation?", _said("1, 2, 3, 4, 5", ", ".join(map(str, places))), right, [-right, 100 - right, right + 20, right - 20, 5 * squares - 50, right // 2], why)


def _cor_slope(rng: Rng) -> Made:
    m, xx = _nonzero(rng, -12, 12), rng.int(4, 40)
    xy = m * xx
    why = f"Divide the products by the squares in x: {_f(f'{_over(xy, xx)} = {m}')}."
    return _whole("These are the sums of the products and of the squares in x around the means. What's the slope of the line that fits best?", _said(f"S_{{xy}} = {xy}", f"S_{{xx}} = {xx}"), m, _without([-m, xy - xx, 2 * m, xy, m + 3], m), why)


def _cor_start(rng: Rng) -> Made:
    m, a, b = _nonzero(rng, -9, 9), rng.int(2, 12), rng.int(10, 90)
    right = b - m * a
    why = f"The line goes through the point of both means, so go back from there: {_f(f'{b} - {_signed(m)} {DOT} {a} = {right}')}."
    return _whole("The best line has this slope, and these are the means. What's its height at 0?", _said(f"m = {m}", f"\\bar{{x}} = {a}", f"\\bar{{y}} = {b}"), right, _without([b + m * a, b - m, b - a, m * a, a - m * b], right), why)


def _cor_from_r(rng: Rng) -> Made:
    r, sx, k = _nonzero(rng, -9, 9) * 10, rng.pick((2, 4, 5, 10)), rng.int(2, 9)
    sy = sx * k
    right = r * k
    why = f"The slope is the correlation times the standard deviation of y, divided by the one of x: {_f(f'{_hundredths(r)} {DOT} {_over(sy, sx)} = {_hundredths(right)}')}."
    return _in_hundredths("What's the slope of the line that fits best?", _said(f"r = {_hundredths(r)}", f"s_x = {sx}", f"s_y = {sy}"), right, [r, -right, r * sy, r + 100 * k, right * 2, right // 2], why)


def _cor_dots(rng: Rng) -> Made:
    a, half, bump = rng.int(5, 30), _nonzero(rng, -6, 6), _nonzero(rng, -4, 4)
    ys = [a, a + half + 3 * bump, a + 2 * half]
    middle, right = a + half + bump, half
    why = f"The means are 2 and {middle}. The products add up to {_f(f'-1 {DOT} {_signed(ys[0] - middle)} + 1 {DOT} {_signed(ys[2] - middle)} = {2 * half}')}, and the squares in x to 2: {_f(f'{_over(2 * half, 2)} = {half}')}."
    return _whole("What's the slope of the line that fits these three points best?", ", ".join(f"({x}, {y})" for x, y in enumerate(ys, 1)), right, _without([2 * half, half + 3 * bump, half + bump, -half, middle], right), why)


def _cor_squares(rng: Rng) -> Made:
    m, b, gaps = rng.int(1, 5), rng.int(1, 9), [rng.int(-4, 4) for _ in range(4)]
    if not any(gaps):
        gaps[0] = 2
    right = sum(g * g for g in gaps)
    ys = [m * x + b + g for x, g in enumerate(gaps, 1)]
    steps = " + ".join(f"{_signed(g)}^2" for g in gaps)
    why = f"The gaps are {_f(', '.join(map(str, gaps)))}. Square them and add them up: {_f(f'{steps} = {right}')}."
    return _whole(f"How large is the sum of the squared gaps between these points and the line {_f(_hat(m, b))}?", ", ".join(f"({x}, {y})" for x, y in enumerate(ys, 1)), right, _without([abs(sum(gaps)), sum(map(abs, gaps)), 2 * right, right * right, right + 4], right), why)


def _cor_explained(rng: Rng) -> Made:
    r = _nonzero(rng, -9, 9) * 10
    right = r * r // 100
    if rng.int(0, 1):
        why = f"The line explains {_f(f'{_in_brackets_of(r)}^2 = {_hundredths(right)}')} of it. The rest is {_f(f'1 - {_hundredths(right)} = {_hundredths(100 - right)}')}."
        return _in_hundredths("What share of the spread in y does the best line **not** explain?", f"r = {_hundredths(r)}", 100 - right, [right, 100 - abs(r), abs(r), 100 + right, right // 2 + 3], why)
    why = f"It's the square of the correlation: {_f(f'{_in_brackets_of(r)}^2 = {_hundredths(right)}')}."
    return _in_hundredths("What share of the spread in y does the best line explain?", f"r = {_hundredths(r)}", right, [abs(r), 100 - right, 100 - abs(r), -right, 2 * right], why)


def _in_brackets_of(r: int) -> str:
    """Hundredths, with brackets around a negative number."""
    return f"({_hundredths(r)})" if r < 0 else _hundredths(r)


def _cor_share(rng: Rng) -> Made:
    all_of_it, left = rng.pick((20, 25, 50, 100, 200)), rng.int(1, 19) * 5
    if all_of_it * left % 100:
        all_of_it *= 4
    rest = all_of_it * left // 100
    why = f"The share that is left is {_f(f'{_over(rest, all_of_it)} = {_hundredths(left)}')}, so {_f(f'1 - {_hundredths(left)} = {_hundredths(100 - left)}')} is explained."
    ask = f"The squares of the distances add up to {all_of_it} around the mean, and to {rest} around the best line. How large is this?"
    return _in_hundredths(ask, "r^2", 100 - left, [left, 100 + left, (100 - left) // 2, 100 * rest, 110 - left], why)


def _cor_usual(rng: Rng) -> Made:
    s, n = rng.int(1, 12), rng.int(4, 40)
    total = s * s * (n - 2)
    root = f"\\sqrt{{{_over(total, n - 2)}}} = {s}"
    why = f"The line takes two numbers from the data, so divide by {n - 2}, and take the root: {_f(root)}."
    ask = f"The squares of all the gaps to the best line add up to {total}. How far off is the line usually?"
    return _whole(ask, _of(n, "pairs"), s, _without([s * s, total // n, 2 * s, s + 2, n - 2], s), why)


def _cor_middle(rng: Rng) -> Made:
    mean, sd, r, z = rng.int(5, 15) * 10, rng.pick((10, 20)), rng.int(1, 9), _nonzero(rng, -3, 3)
    far, moved, share = z * sd, z * sd * r // 10, _hundredths(10 * r)
    score, right, sign = mean + far, mean + moved, "+" if z > 0 else "-"
    why = f"{score} is {abs(far)} {'above' if z > 0 else 'below'} the mean. Only {share} of that is left: {_f(f'{mean} {sign} {share} {DOT} {abs(far)} = {right}')}."
    ask = f"Two tests have the same mean and the same spread. Somebody has {score} points in the first one. How many do you expect in the second one?"
    return _whole(ask, _said(f"\\text{{mean }} {mean}", f"r = {share}"), right, _without([score, mean, mean - moved, score + moved, score - moved], right), why)


def _cor_both(rng: Rng) -> Made:
    a, b, k = rng.int(1, 9), rng.int(1, 9), rng.pick((1, 2, 4, 5))
    first, second, right = _hundredths(10 * a * k), _thousandths(100 * b // k), a * b
    why = f"Multiply both slopes: {_f(f'{first} {DOT} {second} = {_hundredths(right)}')}."
    ask = "One line predicts y from x, and the other one x from y. These are their slopes. How large is the share that they explain?"
    return _in_hundredths(ask, _said(f"m_1 = {first}", f"m_2 = {second}"), right, [10 * a * k, 100 - right, 2 * right, right + 10, 10 * a, 10 * b], why)


def _cor_t(rng: Rng) -> Made:
    error, t = rng.int(1, 40) * 5, _nonzero(rng, -8, 8)
    slope = error * t
    why = f"Divide the slope by its standard error: {_f(f'{_tall(_hundredths(slope), _hundredths(error))} = {t}')}."
    return _whole("How many standard errors is this slope away from 0? If it falls, the answer is negative.", _said(f"m = {_hundredths(slope)}", f"\\text{{SE}} = {_hundredths(error)}"), t, _without([-t, 2 * t, t * t, t + 3], t), why)


def _cor_free(rng: Rng) -> Made:
    n = rng.int(4, 60)
    why = f"The line takes two numbers from the data, its slope and its height: {_f(f'{n} - 2 = {n - 2}')}."
    return _whole("You test if the slope of the best line could be luck. How many degrees of freedom does the t curve have?", _of(n, "pairs"), n - 2, _without([n - 1, n, 2 * n - 2, n - 3], n - 2), why)


def _cor_error(rng: Rng) -> Made:
    root, right = rng.int(2, 12), rng.int(1, 9)
    s = root * right
    below = f"\\sqrt{{{root * root}}}"
    why = f"Divide by the root of the squares in x: {_f(f'{_tall(str(s), below)} = {_over(s, root)} = {right}')}."
    return _whole("The usual gap is s, and the squares in x around the mean add up to this. What's the standard error of the slope?", _said(f"s = {s}", f"S_{{xx}} = {root * root}"), right, _without([root, s * root, s, right * right, s - root], right), why)


def _cor_net(rng: Rng) -> Made:
    m, b, x, margin, low = rng.int(1, 9), rng.int(1, 40), rng.int(2, 12), rng.int(2, 19), rng.int(0, 1) == 1
    middle = m * x + b
    right = middle - margin if low else middle + margin
    sign, end = ("-", "begin") if low else ("+", "end")
    why = f"The middle is {_f(_put_in(m, x, b))}. From there, go the margin: {_f(f'{middle} {sign} {margin} = {right}')}."
    ask = f"The net for one new value has a margin of {margin} here. Where does it {end}?"
    return _whole(ask, _said(_hat(m, b), f"x = {x}"), right, _without([middle, 2 * middle - right, right + b, margin, middle - 2 * margin if low else middle + 2 * margin], right), why)


def _cor_growth(rng: Rng) -> Made:
    a, b, x = rng.int(2, 20), rng.pick((2, 3)), rng.int(2, 5)
    power = b ** x
    why = f"First the power, and then the factor in front: {_f(f'{a} {DOT} {power} = {a * power}')}."
    return _whole("You fitted growth by a factor. What does the curve predict?", _said(f"\\hat{{y}} = {a} {DOT} {b}^x", f"x = {x}"), a * power, _without([a * b * x, (a * b) ** x if x < 4 else a * b, power, a + power, a * b ** (x - 1)], a * power), why)


def _places(v) -> str:
    """A vector with any number of components: ``(1, -2, 3)``."""
    return f"({', '.join(map(str, v))})"


def _vector(ask: str, right: list[int], wrong: list[list[int]], why: str) -> Made:
    """A question whose answer is a vector."""
    first, last = right[0], right[-1]
    more = [[*right[:-1], last + 1], [first + 1, *right[1:]], [*right[:-1], last + 2], [first - 1, *right[1:]]]
    return {"prompt": f"{ask} Answer as {_places('abcd'[:len(right)])}.", "right": _f(_places(right)), "accept": [_places(right)], "match": "math",
            "wrong": [_f(_places(v)) for v in wrong], "more": [_f(_places(v)) for v in more], "why": why}


def _some_row(rng: Rng, size: int, most: int) -> list[int]:
    return [_nonzero(rng, -most, most) for _ in range(size)]


def _mixed(c: int, u: list[int], d: int, v: list[int]) -> list[int]:
    return [c * p + d * q for p, q in zip(u, v)]


def _plus(k: int, tex: str) -> str:
    """A part further along in a mix: ``+ 3 \\cdot (1, 2)`` or ``- (1, 2)``."""
    return f"{'-' if k < 0 else '+'} {'' if abs(k) == 1 else f'{abs(k)} {DOT} '}{tex}"


def _lin_mix(rng: Rng) -> Made:
    u, v, c, d = _some_row(rng, 3, 6), _some_row(rng, 3, 6), rng.int(2, 5), _nonzero(rng, -4, 4)
    first, second = [c * p for p in u], [d * q for q in v]
    why = f"Stretch both, and add place by place: {_f(f'{_places(first)} + {_places(second)}')}."
    return _vector(f"What is {_f(f'{c} {DOT} {_places(u)} {_plus(d, _places(v))}')}?", _mixed(c, u, d, v), [_mixed(c, u, -d, v), _mixed(c, u, 1, v), _mixed(c, u, c, v)], why)


def _lin_solve(rng: Rng) -> Made:
    x, u, k = _some_row(rng, 2, 6), _some_row(rng, 2, 9), rng.int(2, 6)
    goal = _mixed(k, x, 1, u)
    left = [k * p for p in x]
    why = f"Take {_f(_places(u))} away on both sides: {_f(f'{k}{chr(92)}vec{{x}} = {_places(left)}')}. Then divide by {k}."
    return _vector(f"Solve {_f(f'{k}{chr(92)}vec{{x}} + {_places(u)} = {_places(goal)}')}.", x, [left, _mixed(1, goal, -1, u), [-p for p in x], _mixed(1, x, 1, u)], why)


def _lin_way(rng: Rng) -> Made:
    a, b = _some_row(rng, 3, 9), _some_row(rng, 3, 9)
    steps = ", \\; ".join(f"{q} - {_signed(p)} = {q - p}" for p, q in zip(a, b))
    return _vector(f"Which vector leads from {_f(_places(a))} to {_f(_places(b))}?", _mixed(1, b, -1, a), [_mixed(1, a, -1, b), _mixed(1, a, 1, b), b], f"The end minus the start: {_f(steps)}.")


def _lin_parallel(rng: Rng) -> Made:
    u, c = _some_row(rng, 3, 7), rng.pick((-4, -3, -2, 2, 3, 4, 5))
    a, b, right = (c * p for p in u)
    why = f"Everything has to be multiplied by the same number. From {u[0]} to {a}, that's {c}, so {_f(f'k = {c} {DOT} {_signed(u[2])} = {right}')}."
    return _length(f"For which {_f('k')} is {_f(f'({a}, {b}, k)')} parallel to {_f(_places(u))}?", right, _without((-right, u[2], u[2] + a - u[0], 2 * right, c), right), why)


def _lin_mean(rng: Rng) -> Made:
    u, half = _some_row(rng, 3, 9), _some_row(rng, 3, 6)
    v = _mixed(1, u, 2, half)
    total = _mixed(1, u, 1, v)
    return _vector(f"What's the mean of {_f(_places(u))} and {_f(_places(v))}?", _mixed(1, u, 1, half), [total, half, [2 * p for p in half], v], f"Add both, and take half of {_f(_places(total))}.")


def _lin_weights(rng: Rng) -> Made:
    u, v = _some_row(rng, 2, 5), _some_row(rng, 2, 5)
    if u[0] * v[1] == u[1] * v[0]:
        v[1] = v[1] - 1 if v[1] > 1 else v[1] + 1 if v[1] < -1 else 2 * v[1]
    a, b = _nonzero(rng, -5, 5), _nonzero(rng, -5, 5)
    goal = _mixed(a, u, b, v)
    ask = f"Find the weights: {_f(f'a {DOT} {_places(u)} + b {DOT} {_places(v)} = {_places(goal)}')}."
    why = f"Each place gives one equation. Check it: {_f(f'{a} {DOT} {_places(u)} {_plus(b, _places(v))} = {_places(goal)}')}."
    return _vector(ask, [a, b], _without_rows([[b, a], [-a, b], [a, -b], [-a, -b]], [a, b]), why)


def _without_rows(rows: list[list[int]], right: list[int]) -> list[list[int]]:
    """The different vectors that aren't the right one."""
    return [r for i, r in enumerate(rows) if r != right and r not in rows[:i]]


def _lin_stairs(rng: Rng) -> Made:
    p, q, r = (rng.int(1, 4) for _ in range(3))
    a, b, c = (_nonzero(rng, -5, 5) for _ in range(3))
    goal = [a + b * p + c * q, b + c * r, c]
    first, second, third = [1, 0, 0], [p, 1, 0], [q, r, 1]
    ask = f"Find the weights: {_f(f'a {DOT} {_places(first)} + b {DOT} {_places(second)} + c {DOT} {_places(third)} = {_places(goal)}')}."
    why = f"Start at the last place: {_f(f'c = {c}')}. Then the middle one says {_f(f'b + {r} {DOT} {_signed(c)} = {goal[1]}')}, so {_f(f'b = {b}')}, and the first one gives {_f('a')}."
    return _vector(ask, [a, b, c], _without_rows([goal, [c, b, a], [goal[0], b, c], [a, goal[1], c]], [a, b, c]), why)


#: Two things that you can have several of, what each of them has two kinds of, and the words for these.
PACKS = (("oat bars", "shakes", "grams of carbohydrates", "grams of protein"), ("bags", "boxes", "large screws", "small screws"), ("small bouquets", "large bouquets", "roses", "tulips"), ("vans", "trucks", "tables", "chairs"))


def _lin_packs(rng: Rng) -> Made:
    one, two, first, second = rng.pick(PACKS)
    a, b, c, d = (rng.int(2, 12) for _ in range(4))
    m, n = rng.int(2, 6), rng.int(2, 6)
    right = m * b + n * d
    ask = f"There are {m} {one} and {n} {two}. Each of the {one} has {_f(_places([a, b]))}, and each of the {two} has {_f(_places([c, d]))}. The places stand for {first} and {second}. How many {second} are there in total?"
    return _length(ask, right, _without((m * a + n * c, b + d, (m + n) * (b + d), m * c + n * d), right), f"Only the second places count: {_f(f'{m} {DOT} {b} + {n} {DOT} {d} = {right}')}.")


#: Reactions: what goes in, what comes out, and the smallest whole numbers.
REACTIONS = ((("H_2", "O_2"), ("H_2O",), (2, 1, 2)), (("N_2", "H_2"), ("NH_3",), (1, 3, 2)), (("CH_4", "O_2"), ("CO_2", "H_2O"), (1, 2, 1, 2)), (("C_3H_8", "O_2"), ("CO_2", "H_2O"), (1, 5, 3, 4)),
             (("C_2H_6", "O_2"), ("CO_2", "H_2O"), (2, 7, 4, 6)), (("Fe", "O_2"), ("Fe_2O_3",), (4, 3, 2)), (("Al", "Cl_2"), ("AlCl_3",), (2, 3, 2)), (("C_2H_4", "O_2"), ("CO_2", "H_2O"), (1, 3, 2, 2)),
             (("P", "O_2"), ("P_2O_5",), (4, 5, 2)), (("Na", "Cl_2"), ("NaCl",), (2, 1, 2)))


def _molecule(name: str) -> str:
    """A molecule with upright letters."""
    return re.sub(r"([A-Za-z]+)", r"\\text{\1}", name)


def _lin_react(rng: Rng) -> Made:
    taken, made, counts = rng.pick(REACTIONS)
    k, names = rng.int(2, 9), [*taken, *made]
    i = rng.int(0, len(names) - 1)
    j = (i + rng.int(1, len(names) - 1)) % len(names)
    right = counts[j] * k
    said = f"{' + '.join(map(_molecule, taken))} \\to {' + '.join(map(_molecule, made))}"
    full = " + ".join(f"{_in_front(n)}{_molecule(m)}" for n, m in zip(counts, taken)) + " \\to " + " + ".join(f"{_in_front(n)}{_molecule(m)}" for n, m in zip(counts[len(taken):], made))
    ask = f"Balance the reaction. How many {_f(_molecule(names[j]))} belong to {counts[i] * k} {_f(_molecule(names[i]))}?"
    return _whole(ask, said, right, _without([counts[i] * k, counts[j], k, 2 * right, right * counts[i]], right), f"The same atoms on both sides: {_f(full)}. Here, there's {k} times as much of everything.")


def _lin_dimension(rng: Rng) -> Made:
    size = rng.int(1, 3)
    u, k, m = _some_row(rng, 3, 5), rng.pick((-3, -2, 2, 3)), rng.pick((-1, 4, 5))
    if size == 1:
        rows, why = [u, [k * p for p in u], [m * p for p in u]], f"All of them are multiples of {_f(_places(u))}, so they span only a line."
    elif size == 2:
        v = [u[0], u[1] + rng.int(1, 4), u[2]]
        c, d = rng.int(1, 3), rng.pick((-2, -1, 1, 2))
        w = _mixed(c, u, d, v)
        rows, why = [u, v, w], f"The third one is a mix of the others: {_f(f'{_places(w)} = {c} {DOT} {_places(u)} {_plus(d, _places(v))}')}. So they span a plane."
    else:
        a, b, c = _some_row(rng, 3, 5)
        rows, why = [[a, 0, 0], [u[0], b, 0], [u[1], u[2], c]], "Each of them reaches a place that the ones before it leave at 0, so they span all of space."
    rows = rng.shuffled(rows)
    ask = "What's the dimension of the span of these vectors? A line has 1, a plane has 2, and all of space has 3."
    return {"prompt": f"{ask}\n\n{_f(_said(*map(_places, rows)))}", "right": _f(str(size)), "accept": [str(size)], "match": "math", "wrong": [_f(str(n)) for n in range(4) if n != size], "why": why}


def _lin_inside(rng: Rng) -> Made:
    p, q, a, b = _nonzero(rng, -6, 6), _nonzero(rng, -6, 6), _nonzero(rng, -7, 7), _nonzero(rng, -7, 7)
    right = a * p + b * q
    why = f"The first two places give the weights, {a} and {b}. So {_f(f'k = {a} {DOT} {_signed(p)} + {_signed(b)} {DOT} {_signed(q)} = {right}')}."
    return _length(f"For which {_f('k')} is {_f(f'({a}, {b}, k)')} in the span of {_f(_places([1, 0, p]))} and {_f(_places([0, 1, q]))}?", right, _without((a * q + b * p, a * p - b * q, p + q, -right, a + b), right), why)


def _lin_relation(rng: Rng) -> Made:
    u, v, a, b = _some_row(rng, 3, 4), _some_row(rng, 3, 4), _nonzero(rng, -4, 4), _nonzero(rng, -4, 4)
    if u[0] * v[1] == u[1] * v[0]:
        v[1] = -v[1]
    w = _mixed(a, u, b, v)
    ask = f"Find the weights: {_f(f'a {DOT} {_places(u)} + b {DOT} {_places(v)} = {_places(w)}')}."
    why = f"Two of the places give {_f('a')} and {_f('b')}, and the third one is a check: {_f(f'{a} {DOT} {_signed(u[2])} + {_signed(b)} {DOT} {_signed(v[2])} = {w[2]}')}."
    return _vector(ask, [a, b], _without_rows([[b, a], [-a, b], [a, -b], [-a, -b]], [a, b]), why)


def _lin_free(rng: Rng) -> Made:
    n, r = rng.int(4, 12), rng.int(1, 9)
    r = min(r, n - 1)
    right = n - r
    why = f"Each letter belongs to a column. {n} columns, less {r} with a leading number: {_f(f'{n} - {r} = {right}')}."
    return _length(f"A system has {n} letters and a solution. After you've eliminated, the number of columns with a leading number is {r}. How many letters are free?", right, _without((r, n, n + r, 0), right), why)


def _lin_most(rng: Rng) -> Made:
    n, d = rng.int(2, 12), rng.int(2, 12)
    right = min(n, d)
    why = f"There can't be more of them than vectors, and not more than places. The smaller number is {right}."
    return _length(f"You get {n} vectors with {d} components each, and don't know which ones. At most how many of them can be independent?", right, _without((max(n, d), n + d, abs(n - d), n * d, right - 1), right), why)


#: Four whole numbers whose squares add up to a square, and its root.
FOURS = ((1, 2, 2, 4, 5), (1, 1, 1, 1, 2), (1, 1, 3, 5, 6), (1, 3, 3, 9, 10), (2, 4, 5, 6, 9), (1, 1, 7, 7, 10), (2, 2, 4, 5, 7), (1, 4, 4, 4, 7), (0, 2, 3, 6, 7), (1, 2, 4, 10, 11), (1, 5, 5, 7, 10), (3, 3, 3, 3, 6), (2, 2, 3, 8, 9), (0, 1, 4, 8, 9), (0, 2, 6, 9, 11))


def _four_places(rng: Rng) -> tuple[list[int], int]:
    """A vector with four places and a whole length."""
    *v, size = rng.pick(FOURS)
    return [p if rng.int(0, 1) else -p for p in rng.shuffled(v)], size


def _sum_of_squares(v: list[int]) -> str:
    return " + ".join(f"{abs(p)}^2" for p in v)


def _lin_norm(rng: Rng) -> Made:
    v, size = _four_places(rng)
    return _length(f"How long is the vector {_f(_places(v))}?", size, _without((sum(map(abs, v)), size * size, max(map(abs, v)), abs(sum(v))), size), f"{_f(f'{ROOT}{{{_sum_of_squares(v)}}} = {ROOT}{{{size * size}}} = {size}')}")


def _lin_distance(rng: Rng) -> Made:
    (v, size), a = _four_places(rng), _some_row(rng, 4, 6)
    b = _mixed(1, a, 1, v)
    why = f"The difference is {_f(_places(v))}, and its length is {_f(f'{ROOT}{{{size * size}}} = {size}')}."
    return _length(f"How far apart are {_f(_places(a))} and {_f(_places(b))}?", size, _without((sum(map(abs, v)), size * size, max(map(abs, v)), 2 * size), size), why)


def _lin_dot(rng: Rng) -> Made:
    u, v = _some_row(rng, 4, 7), _some_row(rng, 4, 7)
    parts = [p * q for p, q in zip(u, v)]
    right = sum(parts)
    return _whole("Work out the dot product.", f"{_places(u)} {DOT} {_places(v)}", right, _without([sum(map(abs, parts)), -right, sum(u) + sum(v), sum(u) * sum(v), parts[0] + parts[1] - parts[2] - parts[3]], right), f"Multiply what belongs together, and add: {_f(' + '.join(map(_signed, parts)) + f' = {right}')}.")


def _lin_perpendicular(rng: Rng) -> Made:
    u, v, last, right = _some_row(rng, 2, 6), _some_row(rng, 2, 6), rng.pick((-1, 1)), rng.int(-9, 9)
    other = rng.pick((-1, 1))
    third = -other * (u[0] * v[0] + u[1] * v[1] + last * right)
    known = u[0] * v[0] + u[1] * v[1] + third * other
    first, second = f"({u[0]}, {u[1]}, {third}, k)", _places([*v, other, last])
    why = f"The dot product has to be 0. The first three places give {known}, so {_f(f'{known} {chr(43) if last > 0 else chr(45)} k = 0')}."
    return _length(f"For which {_f('k')} are {_f(first)} and {_f(second)} perpendicular?", right, _without((-right, known, -known, 0, right + third), right), why)


def _lin_cosine(rng: Rng) -> Made:
    (u, p), (v, q) = _four_places(rng), _four_places(rng)
    dot = sum(a * b for a, b in zip(u, v))
    if dot == 0:
        v = u
        dot, q = p * p, p
        v, dot = [-a for a in v], -dot
    top = dot
    right = _frac(top, p * q)
    wrong = _without([_frac(-top, p * q), _frac(top, p + q), _frac(top, p * p * q), _frac(p * q, top), _frac(top + 1, p * q), _frac(top - 1, p * q)], right)
    accept = f"{top}/{p * q}"
    return {"prompt": f"What's the cosine similarity of these two vectors? Give an exact fraction.\n\n{_f(_said(_places(u), _places(v)))}", "right": _f(right), "accept": [accept], "match": "math", "wrong": [_f(w) for w in wrong],
            "why": f"The dot product is {top}, and the lengths are {p} and {q}: {_f(_over(top, f'{p} {DOT} {q}'))}."}


def _lin_limits(rng: Rng) -> Made:
    p, q, which = rng.int(2, 12), rng.int(2, 12), rng.int(0, 3)
    if p == q:
        q += 1
    big, small = max(p, q), min(p, q)
    ask, right, why = (
        ("What's the largest value that their dot product can have?", p * q, f"It's largest if both point in the same direction: {_f(f'{p} {DOT} {q}')}."),
        ("What's the smallest value that their dot product can have?", -p * q, "It's smallest if they point in opposite directions. Then the cosine is -1."),
        ("How long can their sum be at most?", p + q, f"It's longest if both point in the same direction: {_f(f'{p} + {q}')}."),
        ("How long is their sum at least?", big - small, f"It's shortest if they point in opposite directions: {_f(f'{big} - {small}')}."),
    )[which]
    return _length(f"Two vectors have the lengths {p} and {q}. {ask}", right, _without((p * q, -p * q, p + q, big - small, 0), right), why)


def _lin_sphere(rng: Rng) -> Made:
    a, b, c, size = rng.pick(((1, 2, 2, 3), (2, 3, 6, 7), (1, 4, 8, 9), (4, 4, 7, 9), (2, 6, 9, 11), (2, 1, 2, 3), (6, 2, 3, 7), (8, 1, 4, 9)))
    r = rng.int(2, 9)
    why = f"It's the dot product of {_f(_places([a, b, c]))}, with the length {size}, and a vector of the length {r}. So it's at most {_f(f'{size} {DOT} {r}')}."
    return _length(f"A point lies on the sphere {_f(f'x^2 + y^2 + z^2 = {r * r}')}. How large can {_f(f'{_in_front(a)}x + {_in_front(b)}y + {_in_front(c)}z')} get?", size * r, _without(((a + b + c) * r, size * r * r, size, size * size * r, a + b + c), size * r), why)


def _lin_part(rng: Rng) -> Made:
    d = rng.pick((2, 3, 4, 5))
    n = rng.int(1, d - 1)
    a, step = _some_row(rng, 2, 7), _some_row(rng, 2, 4)
    b, right = _mixed(1, a, d, step), _mixed(1, a, n, step)
    way = [d * p for p in step]
    why = f"The whole way is {_f(_places(way))}, so go {_f(_places([n * p for p in step]))} from the start."
    return _vector(f"You go from {_f(_places(a))} to {_f(_places(b))} in a straight line. Where are you after {_f(_over(n, d))} of the way?", right, _without_rows([[n * p for p in step], _mixed(1, b, -n, step), _mixed(1, a, 1, way), _mixed(1, a, -n, step)], right), why)


def _lin_center(rng: Rng) -> Made:
    a, b, m = _some_row(rng, 2, 7), _some_row(rng, 2, 7), _some_row(rng, 2, 5)
    c = [3 * p - q - r for p, q, r in zip(m, a, b)]
    total = [3 * p for p in m]
    return _vector(f"Where's the balance point of the triangle with the corners {_f(_places(a))}, {_f(_places(b))} and {_f(_places(c))}?", m, _without_rows([total, _mixed(1, a, 1, b), _mixed(1, b, 1, c), c], m), f"Add all three corners, and take a third of {_f(_places(total))}.")


def _lin_curve(rng: Rng) -> Made:
    a, b = [rng.int(-4, 4), rng.int(-4, 4)], [rng.int(-6, 6), rng.int(-6, 6)]
    right = [rng.int(-4, 4), rng.int(-4, 4)]
    c = [4 * m - p - 2 * q for m, p, q in zip(right, a, b)]
    why = f"There, the weights are {_f(_frac(1, 4))}, {_f(_frac(1, 2))} and {_f(_frac(1, 4))}. So add {_f(_places(a))}, {_f(_places([2 * q for q in b]))} and {_f(_places(c))}, and divide by 4."
    return _vector(f"A Bézier curve has the points {_f(f'A = {_places(a)}')}, {_f(f'B = {_places(b)}')} and {_f(f'C = {_places(c)}')}. Where is it at {_f(f't = {_frac(1, 2)}')}?", right, _without_rows([b, _mixed(1, a, 1, c), [4 * m for m in right], [-m for m in right]], right), why)


def _lin_flow(rng: Rng) -> Made:
    a, b = 5 * rng.int(6, 60), 5 * rng.int(6, 60)
    c = 5 * rng.int(1, (a + b) // 5 - 1)
    right = a + b - c
    why = f"What comes in goes out: {_f(f'{a} + {b} - {c} = {right}')}."
    return _length(f"At a crossing, {a} and {b} cars per hour come in. There are two ways out, and {c} cars take the first one. How many take the second one?", right, _without((a + b + c, abs(a - b) + c, a + b, abs(a + c - b), c), right), why)


def _lin_family(rng: Rng) -> Made:
    one, move, t = _some_row(rng, 3, 6), _some_row(rng, 3, 4), rng.pick((-3, -2, 2, 3, 4))
    right = _mixed(1, one, t, move)
    why = f"Put the number in for {_f('t')}: {_f(f'{_places(one)} {_plus(t, _places(move))} = {_places(right)}')}."
    return _vector(f"All solutions of a system are {_f(f'{_places(one)} + t {DOT} {_places(move)}')}. Which one belongs to {_f(f't = {t}')}?", right, _without_rows([_mixed(1, one, 1, move), _mixed(t, one, 1, move), _mixed(1, one, -t, move), _mixed(0, one, t, move)], right), why)


def _some_table(rng: Rng, rows: int, wide: int, most: int) -> list[list[int]]:
    return [_some_row(rng, wide, most) for _ in range(rows)]


def _made_of(m, v) -> list[int]:
    """What a matrix makes of a vector."""
    return [_dot_of(r, v) for r in m]


def _flipped(m) -> list[list[int]]:
    """The rows as columns."""
    return [list(c) for c in zip(*m)]


def _mac_feed(rng: Rng) -> Made:
    m, v = _some_table(rng, 3, 2, 5), _some_row(rng, 2, 5)
    one, two = _flipped(m)
    right = _made_of(m, v)
    why = f"Mix the columns: {_f(f'{v[0]} {DOT} {_places(one)} {_plus(v[1], _places(two))} = {_places(right)}')}."
    return _vector(f"What does the machine {_f(_grid_tex(m))} make of {_f(_places(v))}?", right, _without_rows([_mixed(v[1], one, v[0], two), _mixed(1, one, 1, two), _mixed(v[0], one, -v[1], two)], right), why)


def _mac_size(rng: Rng) -> Made:
    a, b = rng.int(2, 9), rng.int(2, 9)
    if a == b:
        b += 1
    goes_in = rng.int(0, 1)
    right = b if goes_in else a
    ask = f"A matrix has {a} rows and {b} columns. How many numbers does the vector have that {'goes in' if goes_in else 'comes out'}?"
    return _length(ask, right, _without((a, b, a * b, a + b), right), "Each number of the input belongs to one column, and each number of the output to one row.")


def _mac_rule(rng: Rng) -> Made:
    u, v, a, b = _some_row(rng, 2, 6), _some_row(rng, 2, 6), rng.int(2, 5), _nonzero(rng, -4, 4)
    first, second = _f(f"T({chr(92)}vec{{u}}) = {_places(u)}"), _f(f"T({chr(92)}vec{{v}}) = {_places(v)}")
    what = _f(f"T({a}{chr(92)}vec{{u}} {'-' if b < 0 else '+'} {_in_front(abs(b))}{chr(92)}vec{{v}})")
    right = _mixed(a, u, b, v)
    why = f"A linear machine keeps the weights: {_f(f'{a} {DOT} {_places(u)} {_plus(b, _places(v))}')}."
    return _vector(f"{_f('T')} is linear, {first} and {second}. What is {what}?", right, _without_rows([_mixed(1, u, 1, v), _mixed(b, u, a, v), _mixed(a, u, -b, v)], right), why)


def _mac_land(rng: Rng) -> Made:
    p, q = _some_row(rng, 2, 9), _some_row(rng, 2, 9)
    right = _flipped([p, q])
    why = "Write the two places next to each other, as columns."
    return _tables(f"A linear machine sends {_f('(1, 0)')} to {_f(_places(p))}, and {_f('(0, 1)')} to {_f(_places(q))}. What's its matrix?", right, [[p, q], _flipped([q, p]), [q, p]], why)


def _mac_other(rng: Rng) -> Made:
    p, q, k = _some_row(rng, 2, 5), _some_row(rng, 2, 5), rng.pick((-2, -1, 1, 2, 3))
    goal = _mixed(k, p, 1, q)
    why = f"{_f(f'(0, 1) = ({k}, 1) - {_signed(k)} {DOT} (1, 0)')}, so it goes to {_f(f'{_places(goal)} - {_signed(k)} {DOT} {_places(p)} = {_places(q)}')}. That's the second column."
    return _tables(f"A linear machine sends {_f('(1, 0)')} to {_f(_places(p))}, and {_f(f'({k}, 1)')} to {_f(_places(goal))}. What's its matrix?", _flipped([p, q]), [_flipped([p, goal]), [p, q], [p, goal]], why)


#: Directions of lines through the origin.
THROUGH_ORIGIN = ((1, 1), (2, 1), (1, 2), (3, 1), (1, 3), (-1, 1), (-2, 1), (-1, 2), (3, 2), (-3, 1))


def _on_a_line(rng: Rng) -> tuple[list[int], list[int], list[int], list[int]]:
    """A line, a point next to it, its shadow and its mirror image."""
    a = list(rng.pick(THROUGH_ORIGIN))
    t, s = _nonzero(rng, -3, 3), _nonzero(rng, -2, 2)
    across = [-a[1], a[0]]
    return a, _mixed(t, a, s, across), [t * p for p in a], _mixed(t, a, -s, across)


def _mac_shadow(rng: Rng) -> Made:
    a, u, right, image = _on_a_line(rng)
    dot, size = _dot_of(u, a), _dot_of(a, a)
    why = f"The dot product is {dot}, and the square of the length is {size}. So it's {_f(f'{dot // size} {DOT} {_places(a)}')}."
    return _vector(f"Where's the shadow of {_f(_places(u))} on the line along {_f(_places(a))}?", right, _without_rows([image, _mixed(1, u, -1, right), [dot * p for p in a], a], right), why)


def _mac_mirror(rng: Rng) -> Made:
    a, u, drop, right = _on_a_line(rng)
    why = f"The shadow is {_f(_places(drop))}. Twice the shadow, less the point: {_f(f'{_places([2 * p for p in drop])} - {_places(u)} = {_places(right)}')}."
    return _vector(f"Where's the mirror image of {_f(_places(u))} in the line along {_f(_places(a))}?", right, _without_rows([drop, [-p for p in u], u[::-1], [-p for p in right]], right), why)


def _mac_shear(rng: Rng) -> Made:
    k, n = _nonzero(rng, -5, 5), rng.int(3, 20)
    right = k * n
    why = f"Each shear slides the top by {k}, and {n} of them slide it by {_f(f'{n} {DOT} {_signed(k)} = {right}')}."
    return _length(f"What stands at the top right of {_f(f'{_grid_tex([[1, k], [0, 1]])}^{{{n}}}')}?", right, _without((k, n, k + n, -right, k ** 3), right), why)


def _mac_chain(rng: Rng) -> Made:
    a, b = _some_table(rng, 2, 2, 4), _some_table(rng, 2, 2, 4)
    right = _grid_times(b, a)
    top = _f(_places([r[0] for r in a]))
    why = f"The one that works first stands on the right: {_f('BA')}. Its first column is {_f('B')} times {top}, so {_f(_places([r[0] for r in right]))}."
    return _tables(f"First {_f(f'A = {_grid_tex(a)}')} works, and then {_f(f'B = {_grid_tex(b)}')}. Which matrix does both?", right, [_grid_times(a, b), [_mixed(1, r, 1, s) for r, s in zip(a, b)], _flipped(right)], why)


def _mac_chain_size(rng: Rng) -> Made:
    a, b, c = rng.int(2, 9), rng.int(2, 9), rng.int(2, 9)
    if a == c:
        c += 1
    ask = f"The machine {_f('A')} takes {a} numbers and returns {b}. The machine {_f('B')} takes {b} and returns {c}. How many rows and columns does {_f('BA')} have? Give (rows, columns)."
    return _vector(ask, [c, a], _without_rows([[a, c], [b, b], [c, b], [b, a]], [c, a]), f"{a} numbers go in, so there are {a} columns. {c} numbers come out, so there are {c} rows.")


def _mac_across(rng: Rng) -> Made:
    m, p = _some_table(rng, 2, 3, 5), _some_row(rng, 2, 5)
    right = _made_of(_flipped(m), p)
    why = f"The rows of {_f('A')} are the columns of {_f('A^T')}. Mix them: {_f(f'{p[0]} {DOT} {_places(m[0])} {_plus(p[1], _places(m[1]))}')}."
    return _vector(f"{_f(f'A = {_grid_tex(m)}')}. What is {_f(f'A^T {_grid_tex([[v] for v in p])}')}?", right, _without_rows([_mixed(p[1], m[0], p[0], m[1]), _mixed(1, m[0], 1, m[1]), _mixed(p[0], m[0], -p[1], m[1])], right), why)


def _mac_symmetric(rng: Rng) -> Made:
    a, d, right, b, c = rng.int(-9, 9), rng.int(-9, 9), rng.int(-9, 9), _nonzero(rng, -9, 9), rng.int(2, 5)
    other = c * right + b
    entry = f"{c}k" + _tail(b, "")
    m = _grid_tex([[a, entry], [other, d]])
    why = f"The two numbers beside the diagonal have to be equal: {_f(f'{entry} = {other}')}."
    return _length(f"For which {_f('k')} is {_f(m)} symmetric?", right, _without((other, -right, other - b, right + b, c), right), why)


def _mac_move(rng: Rng) -> Made:
    k, on = _nonzero(rng, -9, 9), rng.int(0, 1)
    first, second = ("row 1", "row 2") if on else ("row 2", "row 1")
    made = lambda n, low: [[1, 0], [n, 1]] if low else [[1, n], [0, 1]]  # noqa: E731
    right = made(k, on)
    often = "" if abs(k) == 1 else f"{abs(k)} times "
    what = f"adds {often}{first} to {second}" if k > 0 else f"subtracts {often}{first} from {second}"
    return _tables(f"Which matrix {what} when it's multiplied from the left?", right, [made(-k, on), made(k, not on), made(-k, not on)], "Do the move with the identity, and you have the matrix.")


def _mac_split(rng: Rng) -> Made:
    a, b, k, right = _nonzero(rng, -5, 5), _nonzero(rng, -6, 6), _nonzero(rng, -4, 4), _nonzero(rng, -9, 9)
    m = [[a, b], [k * a, k * b + right]]
    why = f"{_f(f'{k * a}')} is {k} times {a}, so take away {k} times row 1: {_f(f'{m[1][1]} - {_signed(k)} {DOT} {_signed(b)} = {right}')}."
    return _length(f"You split {_f(f'{_grid_tex(m)} = LU')}, with ones on the diagonal of {_f('L')}. What's the last number of {_f('U')}?", right, _without((m[1][1], k, -right, m[1][1] + k * b), right), why)


def _mac_triangles(rng: Rng) -> Made:
    x, k, a, b, d = _some_row(rng, 2, 5), _nonzero(rng, -4, 4), rng.int(1, 4), _nonzero(rng, -4, 4), rng.int(1, 4)
    up = [[a, b], [0, d]]
    y = _made_of(up, x)
    goal = [y[0], k * y[0] + y[1]]
    ask = f"Solve {_f(f'{_grid_tex([[1, 0], [k, 1]])} {_grid_tex(up)} {chr(92)}vec{{x}} = {_grid_tex([[g] for g in goal])}')}."
    return _vector(ask, x, _without_rows([y, x[::-1], goal, [-p for p in x]], x), f"The first triangle gives {_f(_places(y))}, from top to bottom. The second one gives {_f(_places(x))}, from the bottom up.")


def _mac_flat(rng: Rng) -> Made:
    a, b, k = _nonzero(rng, -6, 6), _nonzero(rng, -6, 6), rng.pick((-3, -2, 2, 3, 4))
    right = k * b
    why = f"Then the second row has to be {k} times the first one, and the determinant is 0: {_f(f'{k} {DOT} {_signed(b)} = {right}')}."
    return _length(f"For which {_f('k')} does {_f(_grid_tex([[a, b], [k * a, 'k']]))} have no inverse?", right, _without((-right, b, k, k * a, k + b), right), why)


def _mac_back(rng: Rng) -> Made:
    m, v = _some_table(rng, 2, 2, 5), _some_row(rng, 2, 6)
    if _det_of(m) == 0:
        m[1][1] = -m[1][1]
    right = _made_of(m, v)
    why = f"{_f(f'{chr(92)}vec{{x}} = A^{{-1}}{chr(92)}vec{{b}}')}, so multiply by the inverse."
    wrong = [_made_of(_flipped(m), v), right[::-1], [m[0][0] * v[0], m[1][1] * v[1]]]
    return _vector(f"{_f(f'A^{{-1}} = {_grid_tex(m)}')}. Solve {_f(f'A{chr(92)}vec{{x}} = {_grid_tex([[p] for p in v])}')}.", right, _without_rows(wrong, right), why)


def _mac_product(rng: Rng) -> Made:
    p, q, which = _nonzero(rng, -7, 7), _nonzero(rng, -7, 7), rng.int(0, 3)
    what, right, why = (
        ("AB", p * q, f"The factors get multiplied: {_f(f'{_signed(p)} {DOT} {_signed(q)}')}."),
        ("A^2", p * p, f"It works twice: {_f(f'{_signed(p)} {DOT} {_signed(p)}')}."),
        ("A^T B", p * q, f"Rows and columns play the same role, so {_f(f'{chr(92)}det(A^T) = {p}')}, too."),
        ("A^{-1}BA", q, f"{_f('A')} and its inverse cancel, and only {_f(f'{chr(92)}det B')} is left."),
    )[which]
    return _length(f"{_f(f'{chr(92)}det A = {p}')} and {_f(f'{chr(92)}det B = {q}')}. What is {_f(f'{chr(92)}det({what})')}?", right, _without((p * q, p + q, p * p, q, p, -p * q), right), why)


def _mac_stretch(rng: Rng) -> Made:
    n, c, p = rng.int(2, 4), rng.pick((-2, -1, 2, 3)), _nonzero(rng, -5, 5)
    right = c ** n * p
    why = f"Each of the {n} rows gets {c} times as large: {_f(f'{_signed(c)}^{n} {DOT} {_signed(p)} = {right}')}."
    ask = f"{_f('A')} has {n} rows and {n} columns, and {_f(f'{chr(92)}det A = {p}')}. What is {_f(f'{chr(92)}det({_in_front(c) if c > 0 else chr(45) + _in_front(-c)}A)')}?"
    return _length(ask, right, _without((c * p, n * c * p, -right, p, c ** n), right), why)


def _mac_rows(rng: Rng) -> Made:
    p, c, k, swaps = _nonzero(rng, -9, 9), rng.int(2, 6), rng.int(2, 9), rng.int(1, 4)
    right = p * c * (-1) ** swaps
    ask = f"{_f(f'{chr(92)}det A = {p}')}. You multiply one row by {c}, then add {k} times row 1 to row 2, and then swap two rows {'once' if swaps == 1 else f'{swaps} times'}. What's the determinant now?"
    why = f"It gets {c} times as large. Adding a multiple of a row changes nothing, and each swap changes the sign."
    return _length(ask, right, _without((-right, right * k, p, -p, p * k), right), why)


def _mac_four(rng: Rng) -> Made:
    d = [rng.pick((-2, -1, 1, 2, 3)) for _ in range(4)]
    up = [[d[i] if i == j else rng.int(-2, 2) if j > i else 0 for j in range(4)] for i in range(4)]
    a, b, c = _some_row(rng, 3, 2)
    second = _mixed(1, up[1], a, up[0])
    m = [up[0], second, _mixed(1, up[2], b, second), _mixed(1, up[3], c, up[0])]
    right = d[0] * d[1] * d[2] * d[3]
    why = f"Eliminate down to a triangle with {_f(', '.join(map(str, d)))} on the diagonal, and multiply them."
    return _whole("What is this determinant?", _grid_tex(m, "v"), right, _without([-right, sum(d), m[0][0] * m[1][1] * m[2][2] * m[3][3], 2 * right], right), why)


def _mac_slide(rng: Rng) -> Made:
    m, move, p = _some_table(rng, 2, 2, 3), _some_row(rng, 2, 9), _some_row(rng, 2, 5)
    there = _made_of(m, p)
    right = _mixed(1, there, 1, move)
    big = [[*m[0], move[0]], [*m[1], move[1]], [0, 0, 1]]
    why = f"The block at the top left gives {_f(_places(there))}, and the last column slides it by {_f(_places(move))}."
    return _vector(f"Points are written with a 1 as their last number. Where does {_f(_grid_tex(big))} send the point {_f(_places(p))}?", right, _without_rows([there, _mixed(1, p, 1, move), _mixed(1, there, -1, move)], right), why)


def _mac_around(rng: Rng) -> Made:
    hub, way, quarters = _some_row(rng, 2, 6), _some_row(rng, 2, 5), rng.int(1, 3)
    left, back = [-way[1], way[0]], [-way[0], -way[1]]
    turned = (left, back, [way[1], -way[0]])[quarters - 1]
    start, right = _mixed(1, hub, 1, way), _mixed(1, hub, 1, turned)
    why = f"Seen from the center, it's at {_f(_places(way))}. Turned, that's {_f(_places(turned))}. Then go back: {_f(f'{_places(hub)} + {_places(turned)}')}."
    return _vector(f"You turn {_f(_places(start))} by {90 * quarters}° to the left, around the point {_f(_places(hub))}. Where does it go?", right, _without_rows([turned, _mixed(1, hub, -1, turned), _mixed(1, hub, 1, left), _mixed(1, hub, 1, back)], right), why)


def _mac_screen(rng: Rng) -> Made:
    d, k, right = rng.int(1, 4), rng.int(2, 5), _some_row(rng, 2, 6)
    p = [*(k * v for v in right), k * d]
    why = f"Everything shrinks by the factor {_f(_over(d, k * d))}, the distance of the screen divided by {_f('z')}."
    return _vector(f"Your eye is at the origin and looks along the z-axis. The screen is at the distance {d}. Where does the point {_f(_places(p))} appear on it?", right, _without_rows([p[:2], [d * v for v in p[:2]], [d * v for v in right], right[::-1]], right), why)


def _mac_last(rng: Rng) -> Made:
    right, w = _some_row(rng, 3, 6), rng.pick((2, 3, 4, 5))
    p = [w * v for v in right]
    return _vector(f"In a game, four numbers stand for a point in space, and the last one is what you divide by. Which point is {_f(_places([*p, w]))}?", right, _without_rows([p, _mixed(1, p, -1, [w] * 3), [w * v for v in p]], right), f"Divide the first three numbers by {w}.")


def _mac_network(rng: Rng) -> Made:
    m = [[0] * 4 for _ in range(4)]
    for i in range(4):
        for j in range(4):
            if i != j:
                m[i][j] = rng.int(0, 1)
    start, end = rng.int(1, 4), rng.int(1, 4)
    way, stops = m[start - 1], [r[end - 1] for r in m]
    right = _dot_of(way, stops)
    ask = f"A 1 in row {_f('i')} and column {_f('j')} means that there's a flight from {_f('i')} to {_f('j')}. In how many ways can you get from {start} to {end} with exactly two flights?\n\n{_f(_grid_tex(m))}"
    why = f"It's row {start} times column {end}: {_f(f' {DOT} '.join((_places(way), _places(stops))))}."
    return {"prompt": ask, "right": _f(str(right)), "accept": [str(right)], "match": "math", "wrong": [_f(str(n)) for n in (0, 1, 2, 3) if n != right], "why": why}


def _tenths(n: int) -> str:
    return f"0.{n}"


def _mac_factory(rng: Rng) -> Made:
    m = [[rng.int(1, 4), rng.int(1, 4)], [rng.int(1, 4), rng.int(1, 4)]]
    x = [10 * rng.int(5, 20), 10 * rng.int(5, 20)]
    used = [v // 10 for v in _made_of(m, x)]
    right = _mixed(1, x, -1, used)
    ask = f"Two factories use up part of what they make, with the matrix {_f(f'A = {_grid_tex([[_tenths(v) for v in r] for r in m])}')}. They make {_f(_places(x))}. What's left for the people?"
    return _vector(ask, right, _without_rows([used, _mixed(1, x, 1, used), [v // 10 for v in _made_of(_flipped(m), x)]], right), f"The factories use up {_f(f'A{chr(92)}vec{{x}} = {_places(used)}')}, and the rest is left.")


def _mac_make(rng: Rng) -> Made:
    share, right = rng.pick((1, 2, 3, 4, 5, 6)), 10 * rng.int(4, 40)
    left = right * (10 - share) // 10
    why = f"Of each unit, {_f(_tenths(10 - share))} is left. So divide: {_f(f'{left} {OVER} {_tenths(10 - share)} = {right}')}."
    return _length(f"To make 1 unit of power, a power plant uses up {_tenths(share)} units of its own power. How much does it have to make, so that {left} units are left?", right, _without((left + left * share // 10, left, left + share * 10, 2 * left), right), why)


def _mac_bend(rng: Rng) -> Made:
    w, b, x = _some_table(rng, 2, 2, 3), _some_row(rng, 2, 6), _some_row(rng, 2, 4)
    if _dot_of(w[0], x) + b[0] > 0 and _dot_of(w[1], x) + b[1] > 0:
        w[0], b[0] = [-v for v in w[0]], -b[0]
    slid = _mixed(1, _made_of(w, x), 1, b)
    right = [max(0, v) for v in slid]
    ask = f"A layer multiplies by {_f(f'W = {_grid_tex(w)}')}, adds {_f(_places(b))}, and turns every negative number into 0. What does it make of {_f(_places(x))}?"
    return _vector(ask, right, _without_rows([slid, [abs(v) for v in slid], [max(0, v) for v in _made_of(w, x)], [max(0, -v) for v in slid]], right), f"Before the bend, it's {_f(_places(slid))}.")


#: Pairs of directions whose matrix has the determinant 1 or -1, so that whole numbers stay whole.
OWN_DIRECTIONS = (((1, 1), (1, 2)), ((2, 1), (1, 1)), ((1, 0), (2, 1)), ((3, 1), (2, 1)), ((1, 2), (1, 3)), ((2, 3), (1, 2)), ((1, 1), (0, 1)), ((1, -1), (0, 1)), ((2, -1), (-1, 1)), ((1, 3), (0, -1)))


def _own_directions(rng: Rng) -> list[list[int]]:
    return [list(v) for v in rng.pick(OWN_DIRECTIONS)]


def _back_of(m) -> list[list[int]]:
    """The inverse of a matrix with the determinant 1 or -1."""
    (a, b), (c, d) = m
    k = _det_of(m)
    return [[k * d, -k * b], [-k * c, k * a]]


def _two_ways(rng: Rng, most: int) -> tuple[list[int], list[int]]:
    """Two directions that aren't parallel."""
    u, v = _some_row(rng, 2, most), _some_row(rng, 2, most)
    if _det_of([u, v]) == 0:
        v[0] = -v[0]
    return u, v


def _bas_lost(rng: Rng) -> Made:
    p, q = _nonzero(rng, -5, 5), _nonzero(rng, -5, 5)
    done, k, n = [[1, 0, -p], [0, 1, -q]], _nonzero(rng, -3, 3), _nonzero(rng, -2, 2)
    second = _mixed(1, done[1], k, done[0])
    m = [_mixed(1, done[0], n, second), second]
    right = [p, q, 1]
    why = f"The reduced form is {_f(_grid_tex(done))}. So {_f('x_3')} is free, and with {_f('x_3 = 1')}, you get {_f(f'x_1 = {p}')} and {_f(f'x_2 = {q}')}."
    return _vector(f"Which vector with a 1 at the end does {_f(_grid_tex(m))} send to zero?", right, _without_rows([[-p, -q, 1], [q, p, 1], [p, -q, 1]], right), why)


def _bas_gone(rng: Rng) -> Made:
    u, v, right, b, c = _nonzero(rng, -3, 3), rng.pick((-1, 1)), _nonzero(rng, -6, 6), _nonzero(rng, -5, 5), _nonzero(rng, -3, 3)
    a = -v * (b * right + c * u)
    total = f"{a * v}{_tail(b, 'k')}{_tail(c * u, '')} = 0"
    why = f"The dot product with the row has to be 0: {_f(total)}."
    return _length(f"For which {_f('k')} does the machine {_f(_grid_tex([[a, b, c]]))} send {_f(_places([v, 'k', u]))} to zero?", right, _without((-right, b, u, right * b, a + c), right), why)


def _bas_solutions(rng: Rng) -> Made:
    p, n, k = _some_row(rng, 3, 5), [1, *_some_row(rng, 2, 4)], _nonzero(rng, -4, 4)
    if rng.int(0, 1):
        n[0] = -1
    right = _mixed(1, p, k, n)
    why = f"All solutions are {_f(f'{_places(p)} + c {_places(n)}')}. For the first number {right[0]}, {_f('c')} is {k}."
    ask = f"{_f(_places(p))} solves the system {_f(f'A{chr(92)}vec{{x}} = {chr(92)}vec{{b}}')}, and {_f(_places(n))} spans the nullspace of {_f('A')}. Which solution has the first number {right[0]}?"
    return _vector(ask, right, _without_rows([_mixed(1, p, -k, n), _mixed(k, n, 0, p), [right[0], p[1], p[2]]], right), why)


def _bas_reach(rng: Rng) -> Made:
    a, b, p, x, y = _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), rng.int(0, 3), _nonzero(rng, -5, 5), _nonzero(rng, -5, 5)
    m, goal = [[1, 0], [p, 1], [a, b]], [x, p * x + y]
    right = a * x + b * y
    why = f"The first two rows say that you need {x} times the first column and {y} times the second one: {_f(f'{x} {DOT} {_signed(a)} {_plus(y, _signed(b))} = {right}')}."
    return _length(f"For which {_f('k')} is {_f(_places([*goal, 'k']))} in the column space of {_f(_grid_tex(m))}?", right, _without((-right, a + b, a * goal[0] + b * goal[1], a * x - b * y, a * y + b * x), right), why)


def _bas_flat(rng: Rng) -> Made:
    a, b, c = _nonzero(rng, -6, 6), _nonzero(rng, -6, 6), rng.pick((-3, -2, 2, 3, 4))
    right = c * a
    why = f"They're parallel if the second one is a multiple of the first one. {_f(str(c * b))} is {c} times {b}, so {_f(f'k = {c} {DOT} {_signed(a)} = {right}')}."
    return _length(f"For which {_f('k')} are {_f(_places([a, b]))} and {_f(_places(['k', c * b]))} **not** a basis of the plane?", right, _without((-right, a, c, a + c, c * b), right), why)


def _bas_plane(rng: Rng) -> Made:
    a, b, y, z = _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), rng.int(-3, 3), _nonzero(rng, -3, 3)
    right = -(a * y + b * z)
    equation = f"x{_tail(a, 'y')}{_tail(b, 'z')} = 0"
    put_in = f"k{_tail(a * y, '')}{_tail(b * z, '')} = 0"
    why = f"Put it into the equation: {_f(put_in)}."
    return _length(f"For which {_f('k')} does {_f(_places(['k', y, z]))} lie in the subspace {_f(equation)}?", right, _without((-right, a * y - b * z, a + b, -a - b, y + z), right), why)


def _tall_or_flat(rng: Rng, r: int, rows: int, wide: int) -> list[list[int]]:
    """A matrix with the rank ``r``: ``r`` independent rows, and mixes of them."""
    first = [[1 if j == i else 0 if j < r else rng.int(-3, 3) for j in range(wide)] for i in range(r)]
    if r == 1:
        return [_mixed(_nonzero(rng, -3, 3), first[0], 0, first[0]) for _ in range(rows)]
    out = [first[0], _mixed(1, first[1], rng.int(1, 2), first[0])]
    if r == 3:
        out.append(_mixed(1, first[2], rng.int(1, 2), first[1]))
    while len(out) < rows:
        out.append(_mixed(rng.int(1, 2), out[0], rng.pick((-1, 1, 2)), out[1]))
    return out


def _bas_keep(rng: Rng) -> Made:
    r = rng.int(1, 3)
    vs = _tall_or_flat(rng, r, 4, 3)
    words = ("they're all multiples of the first one", "two of them aren't parallel, and the others are mixes of these two", "three of them are independent, and in space, there can't be more")[r - 1]
    return {"prompt": f"How many vectors does a basis of the span of these four have?\n\n{_f(', '.join(map(_places, vs)))}", "right": _f(str(r)), "accept": [str(r)], "match": "math",
            "wrong": [_f(str(n)) for n in (1, 2, 3, 4) if n != r], "why": f"It's {r}, because {words}."}


def _bas_free(rng: Rng) -> Made:
    r = rng.int(1, 3)
    m = _tall_or_flat(rng, r, 3, 5)
    right = 5 - r
    return _length(f"What's the dimension of the nullspace of {_f(_grid_tex(m))}?", right, _without((r, 5, right - 1, right + 1), right), f"The rank is {r}, and there are 5 columns: {_f(f'5 - {r} = {right}')}.")


def _bas_count(rng: Rng) -> Made:
    which, a, b = rng.int(0, 4), rng.int(2, 6), rng.int(2, 6)
    what, right, why = (
        (f"all matrices with {a} rows and {b} columns", a * b, f"You can choose {_f(f'{a} {DOT} {b}')} numbers."),
        (f"all symmetric matrices with {a} rows and {a} columns", a * (a + 1) // 2, f"You can choose the {a} numbers on the diagonal and the {a * (a - 1) // 2} above it."),
        (f"all polynomials of degree {a + b} or less", a + b + 1, f"There's a number in front of each power, and the plain number counts, too: {_f(f'{a + b} + 1')}."),
        (f"all diagonal matrices with {a} rows and {a} columns", a, "Only the numbers on the diagonal can be chosen."),
        (f"all polynomials of degree {a + b} or less that are 0 at {_f('x = 1')}", a + b, f"The space of all of them has the dimension {a + b + 1}, and one equation takes one direction away."),
    )[which]
    return _length(f"What's the dimension of the space of {what}?", right, _without((a + b, a * b, a * a, a, a + b + 1, 2 * a), right), why)


def _bas_balance(rng: Rng) -> Made:
    r, lost, rows = rng.int(1, 6), rng.int(1, 6), rng.int(0, 3)
    m, n, back = r + rows, r + lost, rng.int(0, 1)
    if back:
        ask, right, why = f"A matrix has {m} rows and {n} columns, and its nullspace has the dimension {lost}. What's its rank?", r, f"The rank and what's lost add up to the number of columns: {_f(f'{n} - {lost} = {r}')}."
    else:
        ask, right, why = f"A matrix has {m} rows, {n} columns and the rank {r}. What's the dimension of its nullspace?", lost, f"The rank and what's lost add up to the number of columns: {_f(f'{n} - {r} = {lost}')}."
    return _length(ask, right, _without((m, n, rows, r, lost, n + m), right), why)


def _bas_least(rng: Rng) -> Made:
    m, right = rng.int(2, 9), rng.int(1, 8)
    n = m + right
    return _length(f"A system has {m} equations with 0 on the right side and {n} letters. What's the smallest dimension that the space of its solutions can have?", right, _without((n, m, right + 1, 0, n + m), right), f"The rank is at most {m}, and the other letters are free: {_f(f'{n} - {m} = {right}')}.")


def _bas_rooms(rng: Rng) -> Made:
    r, up, side, which = rng.int(1, 5), rng.int(1, 4), rng.int(1, 4), rng.int(0, 3)
    m, n = r + up, r + side
    name, right, why = (
        ("row space", r, "It's the rank."),
        ("column space", r, "It's the rank, as for the rows."),
        ("nullspace", side, f"The nullspace is at the entrance: {_f(f'{n} - {r} = {side}')}."),
        (f"nullspace of {_f('A^T')}", up, f"{_f('A^T')} has {m} columns and the same rank: {_f(f'{m} - {r} = {up}')}."),
    )[which]
    return _length(f"{_f('A')} has {m} rows, {n} columns and the rank {r}. What's the dimension of the {name}?", right, _without((m, n, r, up, side, m + n), right), why)


def _bas_coords(rng: Rng) -> Made:
    u, v = _two_ways(rng, 4)
    right = _some_row(rng, 2, 4)
    goal = _mixed(right[0], u, right[1], v)
    why = f"Mix it from the basis: {_f(f'{right[0]} {DOT} {_places(u)} {_plus(right[1], _places(v))} = {_places(goal)}')}."
    ask = f"What are the coordinates of {_f(_places(goal))} in the basis {_f(_places(u))} and {_f(_places(v))}?"
    return _vector(ask, right, _without_rows([right[::-1], goal, [-p for p in right], [right[0], -right[1]]], right), why)


def _bas_usual(rng: Rng) -> Made:
    u, v = _two_ways(rng, 5)
    c = _some_row(rng, 2, 5)
    right = _mixed(c[0], u, c[1], v)
    why = f"The coordinates are the weights: {_f(f'{c[0]} {DOT} {_places(u)} {_plus(c[1], _places(v))} = {_places(right)}')}."
    ask = f"The basis is {_f(_places(u))} and {_f(_places(v))}. Which usual vector has the coordinates {_f(_places(c))} in it?"
    return _vector(ask, right, _without_rows([_mixed(c[1], u, c[0], v), _mixed(1, u, 1, v), _mixed(c[0], u, -c[1], v)], right), why)


def _bas_stairs(rng: Rng) -> Made:
    a, b, c = right = _some_row(rng, 3, 6)
    goal = [a + b + c, b + c, c]
    why = f"From the bottom up: the last number gives {c}, the middle one {_f(f'{b + c} - {_signed(c)} = {b}')}, and the first one {_f(f'{goal[0]} - {_signed(goal[1])} = {a}')}."
    ask = f"What are the coordinates of {_f(_places(goal))} in the basis {_f('(1, 0, 0)')}, {_f('(1, 1, 0)')} and {_f('(1, 1, 1)')}?"
    return _vector(ask, right, _without_rows([goal, right[::-1], [a, b + c, c], [a + b, b, c]], right), why)


def _bas_dictionary(rng: Rng) -> Made:
    vs = _own_directions(rng)
    p = _flipped(vs)
    right = _back_of(p)
    why = f"The basis vectors are the columns of {_f(f'P = {_grid_tex(p)}')}, and that translates to the usual coordinates. You need its inverse."
    ask = f"Which matrix turns the usual coordinates into the coordinates in the basis {_f(_places(vs[0]))} and {_f(_places(vs[1]))}?"
    return _tables(ask, right, [p, _flipped(right), vs, [[-v for v in r] for r in right]], why)


def _bas_translate(rng: Rng) -> Made:
    u, v = _two_ways(rng, 3)
    vs, c = _own_directions(rng), _some_row(rng, 2, 4)
    usual = _mixed(c[0], u, c[1], v)
    right = _made_of(_back_of(_flipped(vs)), usual)
    ask = f"Anna uses the basis {_f(_places(u))} and {_f(_places(v))}, and Ben uses {_f(_places(vs[0]))} and {_f(_places(vs[1]))}. Anna's coordinates of a point are {_f(_places(c))}. What are Ben's?"
    why = f"In the usual numbers, it's {_f(_places(usual))}. For Ben, that's {_f(f'{right[0]} {DOT} {_places(vs[0])} {_plus(right[1], _places(vs[1]))}')}."
    return _vector(ask, right, _without_rows([usual, right[::-1], _made_of(_flipped(vs), usual), _made_of(_flipped(vs), c)], right), why)


def _bas_same(rng: Rng) -> Made:
    vs, right = _own_directions(rng), _some_table(rng, 2, 2, 4)
    if rng.int(0, 1):
        right[0][1] = right[1][0] = 0
    p = _flipped(vs)
    m = _grid_times(_grid_times(p, right), _back_of(p))
    one, two = _made_of(m, vs[0]), _made_of(m, vs[1])
    why = f"{_f(_places(vs[0]))} goes to {_f(_places(one))}, and {_f(_places(vs[1]))} to {_f(_places(two))}. Their coordinates in the basis are the columns."
    ask = f"What does the machine {_f(_grid_tex(m))} look like in the basis {_f(_places(vs[0]))} and {_f(_places(vs[1]))}?"
    return _tables(ask, right, [_flipped(right), _flipped([one, two]), _grid_times(_grid_times(_back_of(p), right), p), [right[1], right[0]]], why)


def _bas_trace(rng: Rng) -> Made:
    p, right, b, k = _nonzero(rng, -6, 6), _nonzero(rng, -6, 6), _nonzero(rng, -3, 3), _nonzero(rng, -2, 2)
    if right == p:
        right = -p
    m = [[p + k * b, b], [k * (right - p) - k * k * b, right - k * b]]
    why = f"The sum of the diagonal stays the same in every basis: {_f(f'{m[0][0]} + {_signed(m[1][1])} = {p + right}')}, and {_f(f'{p + right} - {_signed(p)} = {right}')}."
    return _length(f"{_f(_grid_tex(m))} and {_f(_grid_tex([[p, 0], [0, 'k']]))} are the same machine in two different bases. What's {_f('k')}?", right, _without((m[1][1], -right, p + right, p, p * right), right), why)


def _bas_powers(rng: Rng) -> Made:
    u, v = _own_directions(rng)
    s, t, c, d, n = rng.pick((2, 3, -2, -1)), rng.pick((1, 0, 5)), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3), rng.int(2, 4)
    start, right = _mixed(c, u, d, v), _mixed(c * s ** n, u, d * t ** n, v)
    ask = f"A machine stretches {_f(_places(u))} by {s} and {_f(_places(v))} by {t}. What does it make of {_f(f'{_places(start)} = {c} {DOT} {_places(u)} {_plus(d, _places(v))}')} if you use it {n} times in a row?"
    second = _plus(d, f"{t}^{n} {DOT} {_places(v)}")
    why = f"Each part goes its own way: {_f(f'{c} {DOT} {_signed(s)}^{n} {DOT} {_places(u)} {second}')}."
    return _vector(ask, right, _without_rows([_mixed(c * s, u, d * t, v), _mixed(c * s * n, u, d * t * n, v), _mixed(s ** n, u, t ** n, v), [s ** n * p for p in start]], right), why)


def _bas_numbers(rng: Rng) -> Made:
    right, gap = _some_row(rng, 3, 9), rng.int(0, 2)
    right.insert(gap, 0)
    powers = ("", "x", "x^2", "x^3")
    order = [k for k in rng.pick(((3, 1, 0, 2), (2, 0, 3, 1), (1, 3, 2, 0), (3, 0, 2, 1))) if right[k]]
    lead = right[order[0]]
    start = (("-" if lead < 0 else "") + (_in_front(abs(lead)) if order[0] else str(abs(lead)))) + powers[order[0]]
    shown = start + "".join(_tail(right[k], powers[k]) for k in order[1:])
    why = f"Take the numbers in front of 1, {_f('x')}, {_f('x^2')} and {_f('x^3')}, one after the other. {_f(powers[gap]) if gap else 'The plain number'} is missing, so there's a 0."
    ask = f"What are the coordinates of {_f(shown)} in the basis {_f('1, x, x^2, x^3')}?"
    return _vector(ask, right, _without_rows([right[::-1], [*[v for v in right if v], 0], [right[k] for k in order] + [0]], right), why)


def _bas_near(rng: Rng) -> Made:
    a, b, c = _nonzero(rng, -4, 4), rng.int(-6, 6), rng.int(-9, 9)
    right = [a + b + c, 2 * a + b, a]
    shown = {-1: "-"}.get(a, _in_front(a)) + "x^2" + _tail(b, "x") + _tail(c, "")
    why = f"The value at {_f('x = 1')} is {right[0]}, the slope there is {right[1]}, and the number in front of the square stays {a}."
    ask = f"What are the coordinates of {_f(shown)} in the basis {_f('1, x - 1, (x - 1)^2')}?"
    return _vector(ask, right, _without_rows([[c, b, a], right[::-1], [a + b + c, b, a], [c, 2 * a + b, a]], right), why)


def _bas_slope(rng: Rng) -> Made:
    v = _some_row(rng, 4, 6)
    right = [v[1], 2 * v[2], 3 * v[3], 0]
    why = f"{_f('x')} becomes 1, {_f('x^2')} becomes {_f('2x')} and {_f('x^3')} becomes {_f('3x^2')}. The plain number is lost."
    ask = f"A polynomial has the coordinates {_f(_places(v))} in the basis {_f('1, x, x^2, x^3')}. What are the coordinates of its derivative?"
    return _vector(ask, right, _without_rows([[v[1], v[2], v[3], 0], [0, v[1], 2 * v[2], 3 * v[3]], [0, v[0], v[1], v[2]], [v[0], 2 * v[1], 3 * v[2], 4 * v[3]]], right), why)


def _bas_parabola(rng: Rng) -> Made:
    c, b, right = rng.int(-6, 6), rng.int(-5, 5), _nonzero(rng, -4, 4)
    p, q, r = c, right + b + c, 4 * right + 2 * b + c
    why = f"The steps from height to height are {q - p} and {r - q}. They change by {r - 2 * q + p}, and that's twice the number."
    ask = f"A parabola goes through {_f(_places([0, p]))}, {_f(_places([1, q]))} and {_f(_places([2, r]))}. What's the number in front of {_f('x^2')}?"
    return _length(ask, right, _without((2 * right, b, -right, right + b, c), right), why)


def _bas_secret(rng: Rng) -> Made:
    m, right, s, gap = _nonzero(rng, -9, 9), rng.int(10, 99), rng.int(1, 4), rng.int(1, 4)
    p, q = [s, m * s + right], [s + gap, m * (s + gap) + right]
    why = f"The slope is {_f(f'{_over(q[1] - p[1], gap)} = {m}')}, so {_f(f'b = {p[1]} - {_signed(m)} {DOT} {s} = {right}')}."
    ask = f"A secret is the height of a line at {_f('x = 0')}. Two people know the points {_f(_places(p))} and {_f(_places(q))} of the line. What's the secret?"
    return _length(ask, right, _without((p[1], q[1], p[1] + m, p[1] + m * s, right + 10), right), why)


def _bas_magic(rng: Rng) -> Made:
    m, a, b, which = rng.int(-9, 20), _nonzero(rng, -9, 9), _nonzero(rng, -9, 9), rng.int(0, 2)
    top = [m - b, m + a + b, m - a]
    if which == 0:
        ask, right, why = f"The top row of a 3 × 3 magic square is {_f(_places(top))}. What's in the middle?", m, f"The middle is a third of the sum, and the sum is {3 * m}."
    elif which == 1:
        ask, right, why = f"A 3 × 3 magic square has {m} in the middle and {top[0]} in the top left corner. What's in the bottom right corner?", m + b, f"The sum is three times the middle, so {3 * m}. The diagonal needs {_f(f'{3 * m} - {_signed(m)} - {_signed(top[0])} = {m + b}')}."
    else:
        ask, right, why = f"A 3 × 3 magic square starts with {top[0]} and {top[1]} in the top row, and it has {m} in the middle. What's in the top right corner?", top[2], f"The sum is three times the middle, so {3 * m}. The row needs {_f(f'{3 * m} - {_signed(top[0])} - {_signed(top[1])} = {top[2]}')}."
    return _length(ask, right, _without((3 * m, m, top[0], top[1], m - b - a, m + a), right), why)


def _bas_heal(rng: Rng) -> Made:
    said, right = [rng.int(0, 1) for _ in range(4)], rng.int(1, 7)
    x, y, z, w = said
    word = [(x + y + w) % 2, (x + z + w) % 2, x, (y + z + w) % 2, y, z, w]
    word[right - 1] = 1 - word[right - 1]
    odd = [sum(word[k - 1] for k in places) % 2 for places in ((4, 5, 6, 7), (2, 3, 6, 7), (1, 3, 5, 7))]
    text = "".join(map(str, word))
    ask = f"Seven digits arrive: **{text}**. In a code word, the number of ones is even at the places 4, 5, 6, 7, at the places 2, 3, 6, 7 and at the places 1, 3, 5, 7. One digit has flipped. At which place?"
    why = f"The remainders of the three counts are {odd[0]}, {odd[1]} and {odd[2]}, and in binary, {odd[0]}{odd[1]}{odd[2]} is {right}."
    return {"prompt": ask, "right": _f(str(right)), "accept": [str(right)], "match": "math", "wrong": [_f(str(k)) for k in range(1, 8) if k != right], "why": why}


def _bas_thin(rng: Rng) -> Made:
    m, n, r = 100 * rng.int(2, 9), 100 * rng.int(2, 9), 5 * rng.int(1, 6)
    right = r * (m + n)
    why = f"{_f('C')} has {_f(f'{m} {DOT} {r}')} numbers, and {_f('R')} has {_f(f'{r} {DOT} {n}')}."
    return _length(f"A table has {m} rows, {n} columns and the rank {r}. You write it as {_f('CR')}, with the needed columns in {_f('C')}. How many numbers do {_f('C')} and {_f('R')} have together?", right, _without((m * n, r * m, r * n, r * m * n, m + n + r), right), why)


def _bas_rank_one(rng: Rng) -> Made:
    a, b, c, k = _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), rng.pick((-3, -2, 2, 3, 4))
    right = k * c
    why = f"The second row is {k} times the first one: {_f(f'{k} {DOT} {_signed(c)} = {right}')}."
    return _length(f"For which {_f('k')} does {_f(_grid_tex([[a, b, c], [k * a, k * b, 'k']]))} have the rank 1?", right, _without((-right, c, k, c + k, k * a + k * b), right), why)


#: Three directions in space that are perpendicular to each other.
SQUARE_CORNERS = (((1, 1, 0), (1, -1, 1), (1, -1, -2)), ((1, 1, 1), (1, -1, 0), (1, 1, -2)), ((2, 1, 2), (1, 2, -2), (2, -2, -1)), ((1, 0, 1), (0, 1, 0), (1, 0, -1)), ((1, 2, -1), (1, 0, 1), (1, -1, -1)),
                  ((2, 1, 0), (1, -2, 1), (1, -2, -5)))
#: Vectors whose length comes out even, with their length at the end.
EVEN_LENGTHS = ((3, 4, 5), (4, 3, 5), (5, 12, 13), (12, 5, 13), (8, 15, 17), (1, 2, 2, 3), (2, 1, 2, 3), (2, 3, 6, 7), (6, 2, 3, 7), (1, 4, 8, 9), (4, 4, 7, 9))
#: Directions in the plane with short numbers.
SHORT_WAYS = ((1, 1), (2, 1), (1, 2), (3, 1), (1, 3), (2, 3), (3, 2), (1, -1), (2, -1), (1, -2), (3, -1))


def _corner(rng: Rng) -> list[list[int]]:
    """Three perpendicular directions, in any of three orders."""
    k, vs = rng.int(0, 2), [list(v) for v in rng.pick(SQUARE_CORNERS)]
    return vs[k:] + vs[:k]


def _across_from(v) -> list[int]:
    """The direction that's perpendicular to one in the plane."""
    return [-v[1], v[0]]


def _prp_angle(rng: Rng) -> Made:
    u, v, s = _some_row(rng, 2, 6), _some_row(rng, 2, 6), rng.pick((-1, 1))
    rest = _dot_of(u, v)
    right = -s * rest
    total = f"{'-' if s < 0 else ''}k{_tail(rest, '')} = 0"
    why = f"The dot product has to be 0: {_f(total)}."
    return _length(f"For which {_f('k')} are {_f(_places(['k', *u]))} and {_f(_places([s, *v]))} orthogonal?", right, _without((-right, u[0] * v[1] + u[1] * v[0], right + s, u[0] + v[0], u[0] * v[0]), right), why)


def _prp_coords(rng: Rng) -> Made:
    u = list(rng.pick(SHORT_WAYS))
    v, right = _across_from(u), _some_row(rng, 2, 5)
    goal, size = _mixed(right[0], u, right[1], v), _dot_of(u, u)
    why = f"The two are perpendicular, so each coordinate is a dot product: {_f(f'{_over(_dot_of(goal, u), size)} = {right[0]}')} and {_f(f'{_over(_dot_of(goal, v), size)} = {right[1]}')}."
    wrong = [right[::-1], [_dot_of(goal, u), _dot_of(goal, v)], [right[0], -right[1]], goal]
    return _vector(f"What are the coordinates of {_f(_places(goal))} in the basis {_f(_places(u))} and {_f(_places(v))}?", right, _without_rows(wrong, right), why)


def _prp_one(rng: Rng) -> Made:
    vs, c, which = _corner(rng), _some_row(rng, 3, 4), rng.int(0, 2)
    goal = _mixed(1, _mixed(c[0], vs[0], c[1], vs[1]), c[2], vs[2])
    right, top, size = c[which], _dot_of(goal, vs[which]), _dot_of(vs[which], vs[which])
    ask = f"{_f(_places(vs[0]))}, {_f(_places(vs[1]))} and {_f(_places(vs[2]))} are orthogonal. What's the **{('first', 'second', 'third')[which]}** coordinate of {_f(_places(goal))} in this basis?"
    why = f"You only need this one vector. The dot products are {top} and {size}: {_f(f'{_over(top, size)} = {right}')}."
    return _length(ask, right, _without((top, -right, c[(which + 1) % 3], c[(which + 2) % 3], size), right), why)


def _prp_long(rng: Rng) -> Made:
    *v, right = rng.pick(EVEN_LENGTHS)
    letters = ("u", "v", "w")[:len(v)]
    signs = [rng.pick((-1, 1)) for _ in v[1:]]
    arrow = lambda k, name: f"{_in_front(k)}{chr(92)}vec{{{name}}}"  # noqa: E731
    shown = arrow(v[0], "u") + "".join(f" {'-' if s < 0 else '+'} {arrow(k, name)}" for s, k, name in zip(signs, v[1:], letters[1:]))
    names = [_f(f"{chr(92)}vec{{{name}}}") for name in letters]
    squares = " + ".join(f"{k}^2" for k in v)
    ask = f"{', '.join(names[:-1])} and {names[-1]} are orthonormal. How long is {_f(shown)}?"
    return _length(ask, right, _without((sum(v), right * right, right + 1, max(v), right - 1), right), f"Right angles and the length 1, so Pythagoras is enough: {_f(f'{ROOT}{{{squares}}} = {right}')}.")


def _prp_nearest(rng: Rng) -> Made:
    a, t, s = list(rng.pick(SHORT_WAYS)), _nonzero(rng, -4, 4), _nonzero(rng, -3, 3)
    n = _across_from(a)
    w, right, size = _mixed(t, a, s, n), _mixed(t, a, 0, a), _dot_of(a, a)
    why = f"It's the shadow: {_f(f'{_over(t * size, size)} {DOT} {_places(a)} = {_places(right)}')}. What's left, {_f(_places(_mixed(s, n, 0, n)))}, is perpendicular to the line."
    ask = f"Which point on the line through the origin along {_f(_places(a))} is nearest to {_f(_places(w))}?"
    return _vector(ask, right, _without_rows([_mixed(s, n, 0, n), _mixed(t + 1, a, 0, a), _mixed(t - 1, a, 0, a), _mixed(t, a, -s, n)], right), why)


def _prp_nearest_space(rng: Rng) -> Made:
    a, n, _ = _corner(rng)
    t, s = _nonzero(rng, -4, 4), _nonzero(rng, -3, 3)
    w, right, size = _mixed(t, a, s, n), _mixed(t, a, 0, a), _dot_of(a, a)
    why = f"The dot products are {t * size} and {size}, so it's {t} times {_f(_places(a))}."
    ask = f"What's the shadow of {_f(_places(w))} on the line through the origin along {_f(_places(a))}?"
    return _vector(ask, right, _without_rows([_mixed(s, n, 0, n), _mixed(t + 1, a, 0, a), _mixed(-t, a, 0, a), _mixed(t, a, -s, n)], right), why)


def _prp_distance(rng: Rng) -> Made:
    p, q, h = rng.pick(EVEN_LENGTHS[:5])
    a = [p, q] if rng.int(0, 1) else [q, -p]
    t, s = _nonzero(rng, -2, 2), _nonzero(rng, -3, 3)
    n = _across_from(a)
    w, right = _mixed(t, a, s, n), abs(s) * h
    why = f"The nearest point is {_f(_places(_mixed(t, a, 0, a)))}, and what's left is {_f(_places(_mixed(s, n, 0, n)))} with the length {right}."
    ask = f"How far is {_f(_places(w))} from the line through the origin along {_f(_places(a))}?"
    return _length(ask, right, _without((abs(t) * h, h, right * h, abs(s), right + h), right), why)


def _prp_beside(rng: Rng) -> Made:
    a, start, t, s = list(rng.pick(SHORT_WAYS)), _some_row(rng, 2, 5), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3)
    n = _across_from(a)
    moved, shade = _mixed(t, a, s, n), _mixed(t, a, 0, a)
    w, right = _mixed(1, start, 1, moved), _mixed(1, start, 1, shade)
    why = f"Slide the line to the origin: {_f(_places(w))} becomes {_f(_places(moved))}, its shadow is {_f(_places(shade))}, and then slide back."
    ask = f"Which point on the line through {_f(_places(start))} along {_f(_places(a))} is nearest to {_f(_places(w))}?"
    return _vector(ask, right, _without_rows([shade, _mixed(1, start, t + 1, a), _mixed(1, start, -t, a), _mixed(1, start, s, n)], right), why)


def _prp_plane(rng: Rng) -> Made:
    u, v, n = _corner(rng)
    c, s = _some_row(rng, 2, 3), _nonzero(rng, -3, 3)
    right = _mixed(c[0], u, c[1], v)
    w = _mixed(1, right, s, n)
    why = f"{_f(_places(u))} and {_f(_places(v))} are perpendicular, so add the two shadows: {_f(f'{c[0]} {DOT} {_places(u)} {_plus(c[1], _places(v))} = {_places(right)}')}."
    ask = f"Which point in the span of {_f(_places(u))} and {_f(_places(v))} is nearest to {_f(_places(w))}?"
    return _vector(ask, right, _without_rows([_mixed(c[0], u, 0, v), _mixed(0, u, c[1], v), _mixed(s, n, 0, n), _mixed(1, right, -s, n)], right), why)


def _prp_from_plane(rng: Rng) -> Made:
    u, v, n = _corner(rng)
    if n[0] < 0:
        n = _mixed(-1, n, 0, n)
    c, s = _some_row(rng, 2, 2), _nonzero(rng, -3, 3)
    right = _mixed(c[0], u, c[1], v)
    w = _mixed(1, right, s, n)
    shown = [f"{_in_front(n[0])}x"] if n[0] else []
    for k, name in ((n[1], "y"), (n[2], "z")):
        if k:
            shown.append(_tail(k, name) if shown else f"{'-' if k < 0 else ''}{_in_front(abs(k))}{name}")
    why = f"{_f(_places(n))} is perpendicular to the plane. The shadow on it is {_f(_places(_mixed(s, n, 0, n)))}, so take that away."
    ask = f"Which point of the plane {_f(''.join(shown) + ' = 0')} is nearest to {_f(_places(w))}?"
    return _vector(ask, right, _without_rows([_mixed(s, n, 0, n), _mixed(1, right, 2 * s, n), _mixed(1, right, -s, n), _mixed(-1, right, 0, n)], right), why)


def _prp_left(rng: Rng) -> Made:
    u, n, _ = _corner(rng)
    t, s = _nonzero(rng, -3, 3), _nonzero(rng, -2, 2)
    w, right, size = _mixed(t, u, s, n), _mixed(s, n, 0, n), _dot_of(u, u)
    why = f"The shadow is {_f(f'{_over(t * size, size)} {DOT} {_places(u)} = {_places(_mixed(t, u, 0, u))}')}. Take it away from {_f(_places(w))}."
    ask = f"You straighten {_f(_places(u))} and {_f(_places(w))}, in this order. What's left of the second vector?"
    return _vector(ask, right, _without_rows([_mixed(t, u, 0, u), _mixed(1, w, -1, u), _mixed(1, w, t, u), _mixed(-1, right, 0, u)], right), why)


def _prp_third(rng: Rng) -> Made:
    u, v, n = _corner(rng)
    k, c, s = rng.pick((-1, 1, 2)), _some_row(rng, 2, 2), _nonzero(rng, -2, 2)
    second, right = _mixed(1, v, k, u), _mixed(s, n, 0, n)
    w = _mixed(1, _mixed(c[0], u, c[1], v), s, n)
    why = f"The second one becomes {_f(_places(v))}. From the third one, take away {_f(f'{c[0]} {DOT} {_places(u)}')} and {_f(f'{c[1]} {DOT} {_places(v)}')}."
    ask = f"You straighten {_f(_places(u))}, {_f(_places(second))} and {_f(_places(w))}, in this order, without changing any lengths to 1. What does the **third** one become?"
    return _vector(ask, right, _without_rows([v, _mixed(1, w, -c[0], u), _mixed(1, w, -c[1], v), _mixed(-1, right, 0, u)], right), why)


def _whole_over(rng: Rng) -> tuple[list[list[int]], int, int]:
    """A turn or a mirror with fractions: the numbers above, the number below, and 1 or -1 for the determinant."""
    p, q, h = rng.pick(EVEN_LENGTHS[:5])
    q, s = q * rng.pick((-1, 1)), rng.pick((-1, 1))
    return [[p, -s * q], [q, s * p]], h, s


def _prp_missing(rng: Rng) -> Made:
    m, h, _ = _whole_over(rng)
    right = m[0][1]
    shown = [[m[0][0], "k"], m[1]]
    total = f"{m[0][0]}k{_tail(m[1][0] * m[1][1], '')} = 0"
    why = f"The columns have to be perpendicular: {_f(total)}."
    return _length(f"For which {_f('k')} does {_f(_over(1, h) + ' ' + _grid_tex(shown))} keep all lengths?", right, _without((-right, m[0][0], m[1][1], -m[0][0], h), right), why)


def _prp_undo(rng: Rng) -> Made:
    m, h, _ = _whole_over(rng)
    right = _flipped(m)
    ask = f"The inverse of {_f(_over(1, h) + ' ' + _grid_tex(m))} is {_f(_over(1, h))} times a matrix. Which one?"
    wrong = [m, [[-p for p in r] for r in right], [m[1], m[0]], [[m[1][1], m[0][1]], [m[1][0], m[0][0]]]]
    return _tables(ask, right, wrong, "The columns are orthonormal, so the transpose is the inverse: swap rows and columns.")


def _prp_keeps(rng: Rng) -> Made:
    *v, h = rng.pick(EVEN_LENGTHS)
    v = [rng.pick((-1, 1)) * p for p in v]
    start = f"{_f('Q')} has orthonormal columns and as many rows."
    if rng.int(0, 1):
        ask, right, why = f"{start} How long is {_f(f'Q {_places(v)}')}?", h, f"It keeps lengths: {_f(f'{ROOT}{{{_dot_of(v, v)}}} = {h}')}."
        near = (h * h, sum(map(abs, v)), h + 1, 1, 0)
    else:
        w = _some_row(rng, len(v), 5)
        right = _dot_of(v, w)
        ask = f"{start} What's the dot product of {_f(f'Q {_places(v)}')} and {_f(f'Q {_places(w)}')}?"
        why, near = f"It keeps dot products, so work it out without {_f('Q')}: {right}.", (0, -right, right + h, h, 1)
    return _length(ask, right, _without(near, right), why)


def _prp_triangle(rng: Rng) -> Made:
    p, q, h = rng.pick(EVEN_LENGTHS[:2])
    a, b, c = rng.int(1, 3), _nonzero(rng, -3, 3), rng.int(1, 3)
    m = [[p * a, p * b - q * c], [q * a, q * b + p * c]]
    right = [[h * a, h * b], [0, h * c]]
    why = f"The first column has the length {h * a}. The second one has the dot product {h * b} with the first direction, and what's left of it has the length {h * c}."
    ask = f"Write {_f(_grid_tex(m))} as {_f('QR')}, with orthonormal columns in {_f('Q')} and positive numbers on the diagonal of the triangle {_f('R')}. What's {_f('R')}?"
    return _tables(ask, right, [[[h * a, 0], [h * b, h * c]], [[p, -q], [q, p]], [[h * a, h * b], [0, 1]], [[a, b], [0, c]]], why)


def _prp_solve(rng: Rng) -> Made:
    a, b, c, right = rng.int(1, 5), _nonzero(rng, -5, 5), rng.int(2, 5), _some_row(rng, 2, 6)
    x, y = right
    goal = [a * x + b * y, c * y]
    ask = f"{_f('A = QR')} with {_f(f'R = {_grid_tex([[a, b], [0, c]])}')} and {_f(f'Q^T{chr(92)}vec{{b}} = {_places(goal)}')}. What's the solution of {_f(f'A{chr(92)}vec{{x}} = {chr(92)}vec{{b}}')}?"
    first = f"{_in_front(a)}x_1{_tail(b * y, '')} = {goal[0]}"
    why = f"Solve {_f(f'R{chr(92)}vec{{x}} = Q^T{chr(92)}vec{{b}}')} from the bottom up: {_f(f'{c}x_2 = {goal[1]}')} gives {y}, and then {_f(first)} gives {x}."
    return _vector(ask, right, _without_rows([right[::-1], goal, [goal[0] - y, y], [-x, y]], right), why)


def _prp_volume(rng: Rng) -> Made:
    a, b, c = rng.int(2, 7), rng.int(2, 7), rng.int(2, 7)
    p, q, r = _some_row(rng, 3, 6)
    right = a * b * c
    ask = f"{_f('A = QR')}, and {_f(f'R = {_grid_tex([[a, p, q], [0, b, r], [0, 0, c]])}')}. What's the volume of the box that the columns of {_f('A')} span?"
    return _length(ask, right, _without((a + b + c, right + p, a * b, b * c, right * 2), right), f"{_f('Q')} keeps every volume, so only the diagonal of the triangle counts: {_f(f'{a} {DOT} {b} {DOT} {c} = {right}')}.")


def _prp_mean(rng: Rng) -> Made:
    right, gaps = rng.int(20, 90), _some_row(rng, 3, 6)
    values = [right + g for g in gaps] + [right - sum(gaps)]
    why = f"The best answer is the mean: {_f(f'{_over(sum(values), 4)} = {right}')}."
    ask = f"You measure the same length four times: {values[0]}, {values[1]}, {values[2]} and {values[3]} mm. Which {_f('x')} makes the sum of the squares of the four gaps as small as possible?"
    low, high = sorted(values)[1:3]
    return _length(ask, right, _without((low, high, max(values), min(values), right - 1), right), why)


def _prp_scale(rng: Rng) -> Made:
    a, b, k = rng.int(10, 60), rng.int(10, 60), _nonzero(rng, -3, 3)
    c, right = a + b + 3 * k, [a + k, b + k]
    word = "too much" if k > 0 else "too little"
    why = f"Together, it's {3 * abs(k)} g {word}. That's shared by three measurements, {abs(k)} g for each. Or solve {_f(f'2x + y = {a + c}')} and {_f(f'x + 2y = {b + c}')}."
    ask = f"A letter weighs {a} g, another one {b} g, and both together {c} g. That can't be right. What are the best two weights by least squares?"
    return _vector(ask, right, _without_rows([[a, b], [a + 3 * k, b], [a, b + 3 * k], [a - k, b - k], [a + 2 * k, b + 2 * k]], right), why)


def _prp_products(rng: Rng) -> Made:
    m = _some_table(rng, 3, 2, 4)
    u, v = _flipped(m)
    right = [[_dot_of(u, u), _dot_of(u, v)], [_dot_of(u, v), _dot_of(v, v)]]
    why = f"The entries are the dot products of the columns: {right[0][0]}, {right[0][1]} and {right[1][1]}."
    ask = f"What's {_f('A^T A')} for {_f(f'A = {_grid_tex(m)}')}?"
    return _tables(ask, right, [[[right[0][0], 0], [0, right[1][1]]], [right[1], right[0]], [[right[0][0], -right[0][1]], [-right[0][1], right[1][1]]], [[sum(u), right[0][1]], [right[0][1], sum(v)]]], why)


def _prp_goal(rng: Rng) -> Made:
    m, b = _some_table(rng, 3, 2, 4), _some_row(rng, 3, 5)
    u, v = _flipped(m)
    right = [_dot_of(u, b), _dot_of(v, b)]
    ask = f"What's {_f(f'A^T{chr(92)}vec{{b}}')} for {_f(f'A = {_grid_tex(m)}')} and {_f(f'{chr(92)}vec{{b}} = {_places(b)}')}?"
    wrong = [right[::-1], [-p for p in right], [_dot_of(m[0], b[:2]), _dot_of(m[1], b[:2])], [sum(u), sum(v)]]
    return _vector(ask, right, _without_rows(wrong, right), f"It's the dot product of each column with {_f(f'{chr(92)}vec{{b}}')}.")


def _prp_line(rng: Rng) -> Made:
    c, m, s = rng.int(-6, 6), _nonzero(rng, -5, 5), _nonzero(rng, -3, 3)
    heights = [c + s, c + m - 2 * s, c + 2 * m + s]
    right, total, mixed = [c, m], sum(heights), heights[1] + 2 * heights[2]
    one, two, three = (_f(_places([x, y])) for x, y in enumerate(heights))
    why = f"The normal equations are {_f(f'3c + 3m = {total}')} and {_f(f'3c + 5m = {mixed}')}."
    ask = f"You fit a line {_f('y = c + mx')} to {one}, {two} and {three} by least squares. What's {_f('(c, m)')}?"
    return _vector(ask, right, _without_rows([right[::-1], [heights[0], heights[1] - heights[0]], [heights[0], m], [c, m + s]], right), why)


def _prp_gaps(rng: Rng) -> Made:
    c, m, gaps = rng.int(-5, 5), _nonzero(rng, -4, 4), [rng.int(-3, 3) for _ in range(4)]
    if not any(gaps):
        gaps[0] = 1
    points = ", ".join(_f(_places([x, c + m * x + g])) for x, g in enumerate(gaps))
    right = _dot_of(gaps, gaps)
    line = f"y = {'-' if m < 0 else ''}{_in_front(abs(m))}x{_tail(c, '')}"
    why = f"The gaps are {gaps[0]}, {gaps[1]}, {gaps[2]} and {gaps[3]}. Square each one and add."
    ask = f"The line is {_f(line)}, and the points are {points}. What do the squares of the four gaps add up to?"
    return _length(ask, right, _without((sum(map(abs, gaps)), abs(sum(gaps)), right + 2, right * 2, sum(gaps) ** 2), right), why)


def _prp_origin(rng: Rng) -> Made:
    xs, n = (list(v) for v in rng.pick((((1, 2, 2), (2, 1, -2)), ((1, 2, 3), (1, 1, -1)), ((1, 1, 2), (1, 1, -1)), ((1, 2, 3), (3, 0, -1)), ((1, 3, 4), (1, 1, -1)), ((1, 2, 4), (2, 1, -1)))))
    right, s = _nonzero(rng, -5, 5), _nonzero(rng, -3, 3)
    ys = _mixed(right, xs, s, n)
    top, size = _dot_of(xs, ys), _dot_of(xs, xs)
    one, two, three = (_f(_places(p)) for p in zip(xs, ys))
    why = f"There's only one column, {_f(_places(xs))}, so it's one shadow: {_f(f'{_over(top, size)} = {right}')}."
    ask = f"Which slope {_f('m')} is the best one by least squares for a line {_f('y = mx')} through the origin and the points {one}, {two} and {three}?"
    return _length(ask, right, _without((top, -right, ys[0], right + s, right - s), right), why)


def _prp_projector(rng: Rng) -> Made:
    a, b = v = list(rng.pick(SHORT_WAYS))
    size = a * a + b * b
    right = [[a * a, a * b], [a * b, b * b]]
    ask = f"The matrix that drops everything onto the line along {_f(_places(v))} is {_f(_over(1, size))} times a matrix of whole numbers. Which one?"
    wrong = [[[b * b, -a * b], [-a * b, a * a]], [[a * a, 0], [0, b * b]], [[a, b], [a, b]], [[a * a, -a * b], [-a * b, b * b]]]
    return _tables(ask, right, wrong, f"It's the column {_f(_places(v))} times the same numbers as a row, and {size} is the square of the length.")


def _prp_complement(rng: Rng) -> Made:
    n, r = rng.int(5, 12), rng.int(1, 4)
    right = n - r
    ask = f"A projection matrix has {n} rows, and its diagonal adds up to {r}. What's the dimension of the space that it sends to zero?"
    return _length(ask, right, _without((r, n, right + 1, right - 1, n + r), right), f"The sum of the diagonal is the dimension of the space where everything lands. The rest is lost: {_f(f'{n} - {r} = {right}')}.")


def _prp_shortest(rng: Rng) -> Made:
    v, t = _some_row(rng, 3, 3), _nonzero(rng, -4, 4)
    v[0] = abs(v[0])
    size, right = _dot_of(v, v), _mixed(t, v, 0, v)
    shown = f"{_in_front(v[0])}x{_tail(v[1], 'y')}{_tail(v[2], 'z')} = {t * size}"
    why = f"It's a multiple of the row {_f(_places(v))}, and {_f(f't {DOT} {size} = {t * size}')} gives {_f(f't = {t}')}."
    wrong = [v, _mixed(-t, v, 0, v), [t * size, 0, 0], _mixed(t + 1, v, 0, v), _mixed(t - 1, v, 0, v)]
    return _vector(f"What's the shortest solution {_f('(x, y, z)')} of {_f(shown)}?", right, _without_rows(wrong, right), why)


def _prp_waste(rng: Rng) -> Made:
    u, v, n = _corner(rng)
    c, s = _some_row(rng, 2, 2), _nonzero(rng, -3, 3)
    right = _mixed(c[0], u, c[1], v)
    p = _mixed(1, right, s, n)
    ask = f"{_f(_places(p))} solves a system, and {_f(_places(n))} spans the nullspace of its matrix. What's the shortest solution?"
    why = f"Take away the part in the nullspace, the shadow {_f(_places(_mixed(s, n, 0, n)))}."
    return _vector(ask, right, _without_rows([_mixed(1, right, -s, n), _mixed(s, n, 0, n), _mixed(1, right, 2 * s, n), _mixed(1, p, -1, n)], right), why)


def _prp_flip(rng: Rng) -> Made:
    v, n, _ = _corner(rng)
    t, s = _nonzero(rng, -3, 3), _nonzero(rng, -3, 3)
    w, right = _mixed(t, v, s, n), _mixed(-t, v, s, n)
    why = f"The shadow on {_f(_places(v))} is {_f(_places(_mixed(t, v, 0, v)))}. Take it away twice."
    ask = f"{_f(_places(v))} sticks straight out of a mirror through the origin. Where does the mirror send {_f(_places(w))}?"
    return _vector(ask, right, _without_rows([_mixed(0, v, s, n), _mixed(-1, right, 0, v), _mixed(-1, w, 0, v), _mixed(-2 * t, v, s, n)], right), why)


def _prp_aim(rng: Rng) -> Made:
    *a, h = rng.pick(EVEN_LENGTHS)
    a = [rng.pick((-1, 1)) * p for p in a]
    right = [a[0] - h, *a[1:]]
    goal = [h] + [0] * (len(a) - 1)
    why = f"The mirror keeps the length, so the goal is {_f(_places(goal))}. The way from there to {_f(_places(a))} sticks straight out of the mirror."
    ask = f"A mirror sends {_f(_places(a))} onto the positive x-axis. Take the vector less its goal. What do you get?"
    return _vector(ask, right, _without_rows([goal, [a[0] + h, *a[1:]], [0, *a[1:]], [a[0] - 1, *a[1:]]], right), why)


def _prp_functions(rng: Rng) -> Made:
    a, b = _nonzero(rng, -6, 6), _nonzero(rng, -9, 9)
    right = -a
    shown = f"{'-' if a < 0 else ''}{abs(3 * a)}x^2{_tail(b, 'x')} + k"
    why = f"The part with {_f('x')} cancels. From {_f('-1')} to 1, the integral of {_f(f'{3 * a}x^2')} is {2 * a}, and that of {_f('k')} is {_f('2k')}."
    ask = f"The dot product of two functions is the integral of their product from {_f('-1')} to 1. For which {_f('k')} is {_f(shown)} perpendicular to the function 1?"
    return _length(ask, right, _without((a, -3 * a, b, -b, 2 * a), right), why)


def _prp_waves(rng: Rng) -> Made:
    a, b, c, d = _some_row(rng, 4, 6)
    m, n, k = rng.pick(((1, 2, 3), (2, 3, 5), (3, 1, 4), (2, 5, 1), (4, 2, 3)))
    wave = lambda speed: f"{chr(92)}sin {_in_front(speed)}x"  # noqa: E731
    lead = lambda v: "-" if v == -1 else _in_front(v)  # noqa: E731
    f, g = f"{lead(a)}{wave(m)}{_tail(b, wave(n))}", f"{lead(c)}{wave(k)}{_tail(d, wave(m))}"
    right = a * d
    why = f"Different waves are perpendicular. Only {_f(wave(m))} is in both, and its dot product with itself is {_f(PI)}: {_f(f'{a} {DOT} {_signed(d)} = {right}')}."
    ask = f"The dot product of two functions is the integral of their product from {_f(f'-{PI}')} to {_f(PI)}. For {_f(f)} and {_f(g)}, it's a number times {_f(PI)}. Which number?"
    return _length(ask, right, _without((a * c + b * d, a * c, b * d, 0, a + d, -right), right), why)


#: Four dots in a row: how bright they are, left against right, and the neighbors.
FOUR_DOTS = ((1, 1, 1, 1), (1, 1, -1, -1), (1, -1, 0, 0), (0, 0, 1, -1))
FOUR_DOTS_BASIS = f"{', '.join(_f(_places(v)) for v in FOUR_DOTS[:3])} and {_f(_places(FOUR_DOTS[3]))}"


def _dots_of(c: list[int]) -> list[int]:
    return [c[0] + c[1] + c[2], c[0] + c[1] - c[2], c[0] - c[1] + c[3], c[0] - c[1] - c[3]]


def _prp_blocks(rng: Rng) -> Made:
    right = [rng.int(4, 9), *(rng.int(-2, 2) for _ in range(3))]
    a, b, c, d = dots = _dots_of(right)
    ask = f"A row of four dots has the brightness {_f(_places(dots))}. What are its coordinates in the basis {FOUR_DOTS_BASIS}?"
    why = f"The first one is the mean, {right[0]}. The second one is {_f(f'{_over(a + b - c - d, 4)} = {right[1]}')}, and the others are half of the differences {_f(f'{a} - {_signed(b)}')} and {_f(f'{c} - {_signed(d)}')}."
    wrong = [[a + b + c + d, a + b - c - d, a - b, c - d], [right[0], 2 * right[1], a - b, c - d], [right[0], *right[:0:-1]], [right[0], -right[1], right[2], right[3]]]
    return _vector(ask, right, _without_rows(wrong, right), why)


def _prp_dots(rng: Rng) -> Made:
    c = [rng.int(4, 9), *(_nonzero(rng, -2, 2) for _ in range(3))]
    right = _dots_of(c)
    ask = f"The coordinates of four dots are {_f(_places(c))} in the basis {FOUR_DOTS_BASIS}. How bright are the dots?"
    why = f"The two on the left have the mean {c[0] + c[1]}, and the two on the right {c[0] - c[1]}. The last two numbers say how far each dot is from there."
    left, side = c[0] + c[1], c[0] - c[1]
    return _vector(ask, right, _without_rows([[left, left, side, side], right[::-1], [right[1], right[0], right[3], right[2]], c], right), why)


def _prp_error(rng: Rng) -> Made:
    c = [rng.int(5, 9), _nonzero(rng, -4, 4), _nonzero(rng, -4, 4), _nonzero(rng, -4, 4)]
    right = 2 * (c[2] ** 2 + c[3] ** 2)
    ask = f"The coordinates of four dots are {_f(_places(c))} in the basis {FOUR_DOTS_BASIS}. You leave out the last two coordinates. What's the square of the length of the gap?"
    why = f"With right angles, the error is what you leave out: {_f(f'{_signed(c[2])}^2 {DOT} 2 + {_signed(c[3])}^2 {DOT} 2 = {right}')}."
    return _length(ask, right, _without((c[2] ** 2 + c[3] ** 2, 2 * right, abs(c[2]) + abs(c[3]), 4 * c[1] ** 2, right + 4 * c[1] ** 2), right), why)


def _prp_towers(rng: Rng) -> Made:
    s = rng.pick((10, 12, 20))
    x, y = right = [rng.int(1, 9), rng.int(1, 9)]
    d, e, g = x * x + y * y, (s - x) ** 2 + y * y, x * x + (s - y) ** 2
    ask = f"Towers stand at {_f('(0, 0)')}, {_f(f'({s}, 0)')} and {_f(f'(0, {s})')}. The **squares** of your distances to them are {d}, {e} and {g}. Where are you?"
    why = f"Take the first equation away from the others: {_f(f'-{2 * s}x + {s * s} = {e - d}')} and {_f(f'-{2 * s}y + {s * s} = {g - d}')}."
    return _vector(ask, right, _without_rows([[y, x], [s - x, s - y], [x, s - y], [s - x, y]], right), why)


#: Two directions in the plane whose matrix has the determinant 1 or -1, so everything stays whole.
WHOLE_WAYS = (((1, 1), (1, 2)), ((1, 1), (2, 1)), ((1, 0), (1, 1)), ((2, 1), (1, 1)), ((1, 2), (1, 3)), ((2, 1), (3, 1)), ((1, -1), (2, -1)), ((1, -1), (1, -2)), ((1, 2), (0, 1)), ((3, 2), (1, 1)),
              ((1, 3), (1, 2)), ((2, 3), (1, 1)), ((1, -2), (0, 1)), ((3, 1), (2, 1)))
EIGEN = f"{chr(92)}lambda"
OMEGA = f"{chr(92)}omega"
PRIME = "'"


def _stretching(u: tuple, v: tuple, p: int, q: int) -> list[list[int]]:
    """The matrix that stretches ``u`` by ``p`` and ``v`` by ``q``."""
    d = u[0] * v[1] - u[1] * v[0]
    return [[d * (p * u[0] * v[1] - q * v[0] * u[1]), d * u[0] * v[0] * (q - p)], [d * u[1] * v[1] * (p - q), d * (q * v[1] * u[0] - p * u[1] * v[0])]]


def _two_stretches(rng: Rng, most: int) -> tuple:
    """Two directions and two different factors for them."""
    u, v = rng.pick(WHOLE_WAYS)
    p = _nonzero(rng, -most, most)
    q = _nonzero(rng, -most, most - 1)
    return u, v, p, q if q < p else (q + 1 or 1)


def _eig_own(rng: Rng) -> Made:
    u, v, p, q = _two_stretches(rng, 6)
    m = _stretching(u, v, p, q)
    k = rng.pick((1, 1, 2, -1))
    w = _mixed(k, u, 0, u)
    why = f"The matrix sends it to {_f(_places(_mixed(p, w, 0, w)))}, and that's {p} times the vector."
    return _length(f"{_f(_places(w))} is an eigenvector of {_f(_grid_tex(m))}. What's its eigenvalue?", p, _without((q, -p, p + q, p * q, m[0][0]), p), why)


def _eig_mix(rng: Rng) -> Made:
    u, v, p, q = _two_stretches(rng, 5)
    c, d = _some_row(rng, 2, 4)
    w, right = _mixed(c, u, d, v), _mixed(c * p, u, d * q, v)
    ask = f"A machine stretches {_f(_places(u))} by {p} and {_f(_places(v))} by {q}. What does it make of {_f(f'{_places(w)} = {_first_part(c)}{_places(u)} {_plus(d, _places(v))}')}?"
    why = f"Stretch each part by its own number: {_f(f'{_first_part(c * p)}{_places(u)} {_plus(d * q, _places(v))}')}."
    return _vector(ask, right, _without_rows([_mixed(c * q, u, d * p, v), _mixed(p, w, 0, w), _mixed(q, w, 0, w), _mixed(p, u, q, v)], right), why)


def _first_part(k: int) -> str:
    """A factor at the start of a mix: nothing for 1, a minus for -1."""
    return "" if k == 1 else "-" if k == -1 else f"{k} {DOT} "


def _eig_poly(rng: Rng) -> Made:
    m = [_some_row(rng, 2, 7), _some_row(rng, 2, 7)]
    total, product = m[0][0] + m[1][1], m[0][0] * m[1][1] - m[0][1] * m[1][0]
    right = [-total, product]
    ask = f"For {_f(f'A = {_grid_tex(m)}')}, {_f(f'{chr(92)}det(A - {EIGEN} I)')} is {_f(f'{EIGEN}^2 + b{EIGEN} + c')}. What's {_f('(b, c)')}?"
    why = f"The trace is {total}, and it comes with a minus. The determinant is {product}."
    return _vector(ask, right, _without_rows([[total, product], [product, -total], [-total, m[0][0] * m[1][1] + m[0][1] * m[1][0]], [total, -product]], right), why)


def _eig_larger(rng: Rng) -> Made:
    u, v, p, q = _two_stretches(rng, 6)
    m, right = _stretching(u, v, p, q), max(p, q)
    why = f"The sum is {p + q} and the product is {p * q}, so the eigenvalues are {p} and {q}."
    return _length(f"What's the larger eigenvalue of {_f(_grid_tex(m))}?", right, _without((min(p, q), p + q, -min(p, q), max(m[0][0], m[1][1]), p * q), right), why)


def _eig_other(rng: Rng) -> Made:
    u, v, p, q = _two_stretches(rng, 9)
    m = _stretching(u, v, p, q)
    why = f"The eigenvalues add up to the trace: {_f(f'{m[0][0]} {_signed_tail(m[1][1])} = {p + q}')}."
    return _length(f"One eigenvalue of {_f(_grid_tex(m))} is {p}. What's the other one?", q, _without((-q, p + q, p * q, q + 1, m[1][1]), q), why)


def _signed_tail(k: int) -> str:
    return f"{'-' if k < 0 else '+'} {abs(k)}"


def _eig_sum(rng: Rng) -> Made:
    p, q = rng.int(3, 12), _nonzero(rng, -8, 2)
    why = f"Which two numbers have this sum and this product? {_f(f'{p} {_signed_tail(q)} = {p + q}')} and {_f(f'{p} {DOT} {_signed(q)} = {p * q}')}."
    return _length(f"A 2 × 2 matrix has the trace {p + q} and the determinant {p * q}. What's its larger eigenvalue?", p, _without((q, -q, p + q, p + 1, p - 1), p), why)


def _eig_triangle(rng: Rng) -> Made:
    a, b, c = d = _some_row(rng, 3, 9)
    p, q, r = _some_row(rng, 3, 9)
    lower = rng.int(0, 1)
    m = [[a, 0, 0], [p, b, 0], [q, r, c]] if lower else [[a, p, q], [0, b, r], [0, 0, c]]
    right = max(d)
    return _length(f"What's the largest eigenvalue of {_f(_grid_tex(m))}?", right, _without((min(d), sum(d), max(p, q, r), sorted(d)[1], a * b * c), right), f"It's a triangle, so the eigenvalues stand on the diagonal: {a}, {b} and {c}.")


def _eig_second(rng: Rng) -> Made:
    u, v, p, q = _two_stretches(rng, 5)
    m = _stretching(u, v, p, q)
    if u[0] < 0:
        u = _mixed(-1, u, 0, u)
    k = rng.pick((1, 2, 3))
    right = k * u[1]
    top = [m[0][0] - p, m[0][1]]
    bottom = [m[1][0], m[1][1] - p]
    row = top if any(top) else bottom
    ask = f"{p} is an eigenvalue of {_f(_grid_tex(m))}. For which {_f('y')} is {_f(f'({k * u[0]}, y)')} an eigenvector for it?"
    why = f"Take {p} away on the diagonal. Then {_f(f'{_places(row)} {DOT} ({k * u[0]}, y)')} has to be 0."
    return _length(ask, right, _without((-right, k * v[1], k * u[0], right + k, right - k), right), why)


def _eig_rebuild(rng: Rng) -> Made:
    u, v, p, q = _two_stretches(rng, 5)
    right = _stretching(u, v, p, q)
    ask = f"A machine stretches {_f(_places(u))} by {p} and {_f(_places(v))} by {q}. What's its matrix?"
    wrong = [_stretching(u, v, q, p), [[p, 0], [0, q]], _flipped(right), [[p * u[0], q * v[0]], [p * u[1], q * v[1]]]]
    why = f"It's {_f('PDP^{-1}')} with {_f(f'P = {_grid_tex(_flipped([u, v]))}')} and {_f(f'D = {_grid_tex([[p, 0], [0, q]])}')}."
    return _tables(ask, right, wrong, why)


def _eig_det(rng: Rng) -> Made:
    a, b, c = _some_row(rng, 3, 6)
    right = a * b * c
    return _length(f"A 3 × 3 matrix has the eigenvalues {a}, {b} and {c}. What's its determinant?", right, _without((a + b + c, -right, a * b, b * c, right + a), right), f"It's the product of the eigenvalues: {_f(f'{a} {DOT} {_signed(b)} {DOT} {_signed(c)} = {right}')}.")


def _eig_again(rng: Rng) -> Made:
    p, n = _nonzero(rng, -5, 5), rng.int(2, 4)
    if abs(p) == 1:
        p *= 6
    right = p ** n
    ask = f"{_f(f'A{chr(92)}vec{{v}} = {p}{chr(92)}vec{{v}}')}. By which number does {_f(f'A^{n}')} stretch {_f(f'{chr(92)}vec{{v}}')}?"
    return _length(ask, right, _without((n * p, -right, p, p ** (n - 1), p + n), right), f"Each use multiplies by {p}: {_f(f'{_signed(p)}^{n} = {right}')}.")


def _eig_steps(rng: Rng) -> Made:
    u, v = rng.pick(WHOLE_WAYS)
    p, q = rng.pick(((2, 1), (3, 1), (2, -1), (3, -1), (3, 2), (1, 2), (-1, 2), (-2, 1), (1, -2), (4, 1), (1, 0), (2, 0)))
    n, (c, d) = rng.int(3, 4), _some_row(rng, 2, 3)
    w, right = _mixed(c, u, d, v), _mixed(c * p ** n, u, d * q ** n, v)
    ask = f"{_f('A')} stretches {_f(_places(u))} by {p} and {_f(_places(v))} by {q}, and {_f(f'{_places(w)} = {_first_part(c)}{_places(u)} {_plus(d, _places(v))}')}. What's {_f(f'A^{n}{_places(w)}')}?"
    why = f"The powers are {_f(f'{_signed(p)}^{n} = {p ** n}')} and {_f(f'{_signed(q)}^{n} = {q ** n}')}. Multiply each part by its own one, and add."
    return _vector(ask, right, _without_rows([_mixed(c * q ** n, u, d * p ** n, v), _mixed(c * p * n, u, d * q * n, v), _mixed(c * p, u, d * q, v), _mixed(p ** n, w, 0, w)], right), why)


def _eig_sequence(rng: Rng) -> Made:
    p, q = rng.int(2, 7), _nonzero(rng, -6, 1)
    b, c = p + q, -p * q
    rule = f"{'' if b == 1 else '-' if b == -1 else b}a_n{_tail(c, 'a_{n-1}')}" if b else f"{_in_front(c)}a_{{n-1}}"
    square = f"{EIGEN}^2 = {'' if b == 1 else '-' if b == -1 else b}{EIGEN}{_tail(c, '')}" if b else f"{EIGEN}^2 = {c}"
    ask = f"A sequence follows {_f(f'a_{{n+1}} = {rule}')}. What's its larger eigenvalue?"
    return _length(ask, p, _without((q, b, c, p + 1, -p), p), f"{_f(square)} has the solutions {p} and {q}.")


def _eig_weights(rng: Rng) -> Made:
    p, q = rng.pick(((2, -1), (3, 1), (3, -1), (2, 1), (3, 2), (4, 1), (5, 2), (4, -1), (3, -2)))
    c, d = right = _some_row(rng, 2, 5)
    start, following = c + d, c * p + d * q
    ask = f"A sequence has the form {_f(f'a_n = c {DOT} {_signed(p)}^n + d {DOT} {_signed(q)}^n')}. It starts with {_f(f'a_0 = {start}')} and {_f(f'a_1 = {following}')}. What's {_f('(c, d)')}?"
    why = f"Solve {_f(f'c + d = {start}')} and {_f(f'{p}c{_tail(q, chr(100))} = {following}')}."
    return _vector(ask, right, _without_rows([right[::-1], [start, following], [-c, -d], [following, start]], right), why)


#: Percent that leave each of two places, and how many things there are, so that the end comes out whole.
SHARED_MOVES = ((10, 20, 30), (20, 30, 50), (10, 40, 50), (30, 10, 40), (20, 40, 60), (5, 15, 80), (10, 30, 80), (25, 15, 40), (20, 5, 100), (40, 10, 100), (15, 45, 80), (30, 20, 100), (12, 8, 100), (6, 14, 60))


def _eig_settle(rng: Rng) -> Made:
    a, b, whole = rng.pick(SHARED_MOVES)
    whole *= rng.int(1, 5)
    right = whole * b // (a + b)
    ask = f"A town has {whole} bikes. Every day, {a}% of the bikes at A go to B, and {b}% of those at B go to A. How many are at A in the long run?"
    why = f"As many leave as come, so {a} times the bikes at A is {b} times the bikes at B. That's a share of {_f(_frac(b, a + b))}."
    return _length(ask, right, _without((whole - right, whole // 2, whole * b // 100, right + 1, whole), right), why)


def _eig_left(rng: Rng) -> Made:
    a, b = rng.int(3, 40), rng.int(3, 40)
    right = 100 - a - b
    ask = f"Every day, {a}% of the bikes at A go to B, and {b}% of those at B go to A. How many percent of the distance to the steady state are left after one day?"
    why = f"The eigenvalues add up to the trace, {100 - a}% and {100 - b}% together, and one of them is 100%. So the other one is {right}%."
    return _length(ask, right, _without((a + b, 100 - a, 100 - b, abs(a - b), 100), right), why)


def _eig_day(rng: Rng) -> Made:
    a, b = 10 * rng.int(1, 5), 10 * rng.int(1, 5)
    x, y = 10 * rng.int(1, 12), 10 * rng.int(1, 12)
    leave, come = a * x // 100, b * y // 100
    right = [x - leave + come, y + leave - come]
    ask = f"Every day, {a}% of the bikes at A go to B, and {b}% of those at B go to A. Today, there are {x} at A and {y} at B. How many are there tomorrow?"
    return _vector(ask, right, _without_rows([[x - leave, y - come], [y + leave - come, x - leave + come], [x + leave - come, y - leave + come], [x, y]], right), f"{leave} go from A to B, and {come} from B to A.")


def _eig_votes(rng: Rng) -> Made:
    m, n = rng.int(2, 5), rng.int(2, 5)
    a, b = rng.int(2, 7), rng.int(2, 7)
    right = a + b
    ask = f"Page A has {a * m}% of all visits and links to {m} pages. Page B has {b * n}% and links to {n} pages. C is linked from both, and from nowhere else. How many percent does C get, without random jumps?"
    return _length(ask, right, _without((a * m + b * n, max(a, b), right + 1, a * m, (a * m + b * n) // 2), right), f"Each page shares its visits among its links: {_f(f'{_over(a * m, m)} + {_over(b * n, n)} = {right}')}.")


def _eig_stretch(rng: Rng) -> Made:
    p, q, h = rng.pick(EVEN_LENGTHS[:5])
    k = rng.int(1, 3)
    a, b, right = k * p, k * q * rng.pick((-1, 1)), k * h
    ask = f"{_f(_grid_tex([[a, -b], [b, a]]))} turns every arrow and stretches it. By which factor does it stretch?"
    why = f"The eigenvalues are {_f(f'{a} {chr(92)}pm {abs(b)}i')}, and their size is {_f(f'{ROOT}{{{a * a} + {b * b}}} = {right}')}."
    return _length(ask, right, _without((a + abs(b), right * right, a, abs(b), right + 1), right), why)


def _eig_complex(rng: Rng) -> Made:
    a, b = right = [rng.int(-6, 6), rng.int(1, 6)]
    total, product = 2 * a, a * a + b * b
    ask = f"A real 2 × 2 matrix has the trace {total} and the determinant {product}. Its eigenvalues are {_f(f'a {chr(92)}pm bi')} with a positive {_f('b')}. What's {_f('(a, b)')}?"
    why = f"{_f('a')} is half of the trace, and {_f(f'a^2 + b^2 = {product}')}."
    return _vector(ask, right, _without_rows([[total, b], [a, b * b], [b, a], [-a, b]], right), why)


def _eig_spring(rng: Rng) -> Made:
    p, q = rng.int(1, 5), rng.int(1, 5)
    q += 5 if p == q else 0
    right = -min(p, q)
    ask = f"A spring with a brake follows {_f(f'x{PRIME}{PRIME} = -{_in_front(p * q)}x - {p + q}x{PRIME}')}. Its matrix is {_f(_grid_tex([[0, 1], [-p * q, -p - q]]))}. What's the larger eigenvalue?"
    why = f"{_f(f'{EIGEN}^2 + {p + q}{EIGEN} + {p * q} = 0')} has the solutions {-p} and {-q}. Both are negative, so the spring comes to rest."
    return _length(ask, right, _without((-max(p, q), -right, -p - q, right - 1, -p * q), right), why)


def _eig_swing(rng: Rng) -> Made:
    r, b = rng.int(1, 6), rng.int(1, 9)
    a = r * r + b
    ask = f"Two weights on springs follow {_f(f'{chr(92)}vec{{x}}{PRIME}{PRIME} = -K{chr(92)}vec{{x}}')} with {_f(f'K = {_grid_tex([[a, -b], [-b, a]])}')}. In the slow mode, both move together, along {_f('(1, 1)')}. What's its {_f(OMEGA)}?"
    why = f"{_f('(1, 1)')} has the eigenvalue {_f(f'{a} - {b} = {r * r}')}, and {_f(OMEGA)} is the root of it."
    return _length(ask, r, _without((r * r, a, a + b, b, r + 1), r), why)


def _eig_shrink(rng: Rng) -> Made:
    p, q, r = rng.int(5, 12), rng.int(3, 4), rng.pick((-2, -1, 1, 2))
    s = rng.pick((-1, 1))
    ask = f"A matrix has the eigenvalues {s * p}, {-s * q} and {r}. By which factor does the unwanted rest shrink in each step of the power method, in the long run?"
    why = f"The largest size is {p} and the second largest {q}, so it's {_f(_over(q, p))}."
    wrong = [w for w in dict.fromkeys(map(_frac, (p, abs(r), abs(r), 1), (q, p, q, p))) if w != _frac(q, p)]
    return {"prompt": ask, "right": _f(_frac(q, p)), "accept": [_slash(q, p)], "match": "math", "wrong": [_f(w) for w in wrong], "more": [_f(_frac(q, p + k)) for k in (1, 2, 3)], "why": why}


def _eig_target(rng: Rng) -> Made:
    a, b, c = rng.int(-6, -1), rng.int(1, 4), rng.int(5, 9)
    s = _nonzero(rng, -9, 12)
    if 2 * s == a + c:
        s += 1
    right = a if c - s < s - a else c
    ask = f"{_f('A')} has the eigenvalues {a}, {b} and {c}. You use the power method with {_f(f'A {_signed_tail(-s)}I' if abs(s) > 1 else f'A {chr(45) if s > 0 else chr(43)} I')}. Which eigenvalue of {_f('A')} does it lead to?"
    why = f"The new eigenvalues are {a - s}, {b - s} and {c - s}, and {right - s} has the largest size."
    return _length(ask, right, _without((a, b, c, right - s, s), right), why)


def _eig_partner(rng: Rng) -> Made:
    a, b = rng.int(1, 9), _nonzero(rng, -9, 9)
    k = rng.pick((1, 1, 2))
    right = -k * a
    ask = f"{_f(_places((a, b)))} is an eigenvector of a symmetric matrix, and {_f(f'({k * b}, k)')} is one for another eigenvalue. What's {_f('k')}?"
    return _length(ask, right, _without((-right, k * b, a, -b, right - 1), right), f"The directions are perpendicular, so {_f(f'{a} {DOT} {_signed(k * b)}{_tail(b, chr(107))} = 0')}.")


def _eig_symmetric(rng: Rng) -> Made:
    a, b = rng.int(-6, 6), _nonzero(rng, -6, 6)
    p, q, right = a + b, a - b, [[a, b], [b, a]]
    ask = f"A symmetric matrix stretches {_f('(1, 1)')} by {p} and {_f('(1, -1)')} by {q}. What's the matrix?"
    return _tables(ask, right, [[[p, 0], [0, q]], [[a, -b], [-b, a]], [[p, q], [q, p]], [[b, a], [a, b]]], f"The diagonal is half of the sum, {a}, and the other two numbers are half of the difference, {b}.")


def _form(a: int, b: int, c: int) -> str:
    """``ax^2 + bxy + cy^2``, and a isn't 0."""
    return f"{'' if a == 1 else '-' if a == -1 else a}x^2{_tail(b, 'xy')}{_tail(c, 'y^2')}"


def _eig_form(rng: Rng) -> Made:
    a, b, c = _some_row(rng, 3, 8)
    ask = f"What's the symmetric matrix of {_f(_form(a, 2 * b, c))}?"
    why = f"The squares go on the diagonal, and {2 * b} is split into two halves."
    return _tables(ask, [[a, b], [b, c]], [[[a, 2 * b], [2 * b, c]], [[a, 2 * b], [0, c]], [[c, b], [b, a]], [[a, -b], [-b, c]]], why)


def _eig_value(rng: Rng) -> Made:
    (a, b, c), (x, y) = _some_row(rng, 3, 6), _some_row(rng, 2, 4)
    right = a * x * x + 2 * b * x * y + c * y * y
    ask = f"What's {_f(f'{chr(92)}vec{{x}}^T S {chr(92)}vec{{x}}')} for {_f(f'S = {_grid_tex([[a, b], [b, c]])}')} and {_f(f'{chr(92)}vec{{x}} = {_places((x, y))}')}?"
    why = f"It's {_f(_form(a, 2 * b, c))}, so {_f(f'{a * x * x} {_signed_tail(2 * b * x * y)} {_signed_tail(c * y * y)} = {right}')}."
    return _length(ask, right, _without((a * x * x + b * x * y + c * y * y, a * x * x + c * y * y, a * x + 2 * b + c * y, -right, right + 2), right), why)


def _eig_most(rng: Rng) -> Made:
    a, b = _some_row(rng, 2, 9)
    least = rng.int(0, 1)
    right = a - abs(b) if least else a + abs(b)
    ask = f"What's the **{'smallest' if least else 'largest'}** value of {_f(_form(a, 2 * b, a))} on the unit circle?"
    why = f"The matrix is {_f(_grid_tex([[a, b], [b, a]]))}, with the eigenvalues {a + b} and {a - b}. The values on the unit circle lie between them."
    return _length(ask, right, _without((a - abs(b) if not least else a + abs(b), a, 2 * a + 2 * b, a + 2 * b, b), right), why)


def _eig_floor(rng: Rng) -> Made:
    m, n = rng.int(1, 7), rng.int(1, 7)
    right = 2 * m * n
    shown = f"{_in_front(m * m)}x^2 + kxy + {_in_front(n * n)}y^2"
    ask = f"For which positive {_f('k')} is {_f(shown)} a valley with a flat floor, so that one eigenvalue is 0?"
    square = f"({_in_front(m)}x + {_in_front(n)}y)^2"
    return _length(ask, right, _without((m * n, m * m * n * n, m * m + n * n, m + n, right + 2), right), f"Then it's {_f(square)}, and the mixed term of this square is {_f(f'{right}xy')}.")


def _eig_axis(rng: Rng) -> Made:
    p, q, r = rng.int(2, 9), rng.int(1, 6), rng.int(1, 6)
    if p == q:
        q += 1
    total = q * r * r
    ask = f"In its own directions, an ellipse is {_f(f'{p}u^2 + {_in_front(q)}v^2 = {total}')}. How long is its half axis along the {_f('v')} direction?"
    return _length(ask, r, _without((r * r, total, q, 2 * r, r + 1), r), f"With {_f('u = 0')}, you get {_f(f'v^2 = {_over(total, q)} = {r * r}')}.")


def _eig_sigma(rng: Rng) -> Made:
    p, q, h = rng.pick(EVEN_LENGTHS[:3])
    a, b = rng.int(1, 4), rng.int(1, 4)
    b += 1 if a == b else 0
    s = rng.pick((-1, 1))
    m, right = [[a * p, -s * b * q], [a * q, s * b * p]], h * max(a, b)
    ask = f"The columns of {_f(_grid_tex(m))} are perpendicular. What's its largest singular value?"
    why = f"{_f('A^T A')} is {_f(_grid_tex([[a * a * h * h, 0], [0, b * b * h * h]]))}. So the singular values are the lengths of the columns, {a * h} and {b * h}."
    return _length(ask, right, _without((h * min(a, b), right * right, max(a, b) * max(p, q), h * (a + b), h), right), why)


def _eig_condition(rng: Rng) -> Made:
    b, right = rng.int(2, 9), rng.int(2, 12)
    a, s = b * right, rng.pick((-1, 1))
    m = [[a, 0], [0, s * b]] if rng.int(0, 1) else [[s * b, 0], [0, a]]
    ask = f"What's the condition number of {_f(_grid_tex(m))}, the largest singular value divided by the smallest one?"
    return _length(ask, right, _without((-right, a, a - b, a * b, right + 1), right), f"The singular values are {a} and {b}, because they're never negative: {_f(f'{_over(a, b)} = {right}')}.")


def _eig_squares(rng: Rng) -> Made:
    a, b, c = sizes = [rng.int(5, 12), rng.int(3, 5), rng.int(1, 3)]
    right = _dot_of(sizes, sizes)
    ask = f"A matrix has the singular values {a}, {b} and {c}. What do the squares of all its numbers add up to?"
    return _length(ask, right, _without((sum(sizes), sum(sizes) ** 2, a * a, a * b * c, right + 2), right), f"To the squares of the singular values: {_f(f'{a}^2 + {b}^2 + {c}^2 = {right}')}.")


def _eig_gap(rng: Rng) -> Made:
    a, b, c, d = sizes = [rng.int(9, 15), rng.int(6, 9), rng.int(3, 6), rng.int(1, 3)]
    k = rng.int(1, 3)
    rest = sizes[k:]
    right = _dot_of(rest, rest)
    ask = f"A matrix has the singular values {a}, {b}, {c} and {d}. You take the best matrix with the rank {k}. What do the squares of the gaps add up to?"
    kept = sizes[:k]
    return _length(ask, right, _without((_dot_of(kept, kept), sum(rest), rest[0] ** 2 if k < 3 else d, right + c * c, right + 1), right), f"To the squares of the ones that you left out: {_f(f'{_squares_of(rest)} = {right}')}.")


def _squares_of(sizes) -> str:
    return " + ".join(f"{s}^2" for s in sizes)


#: Singular values whose first piece holds a whole percentage.
WHOLE_SHARES = ((3, 1), (2, 1), (7, 1), (6, 3), (6, 2), (8, 4), (5, 4, 3), (8, 4, 4, 2), (7, 5, 5, 1), (9, 3, 3, 1), (4, 2, 2, 1), (7, 4, 4, 4, 1, 1, 1), (12, 4), (9, 3))


def _eig_share(rng: Rng) -> Made:
    sizes = rng.pick(WHOLE_SHARES)
    whole = _dot_of(sizes, sizes)
    right = 100 * sizes[0] ** 2 // whole
    names = f"{', '.join(map(str, sizes[:-1]))} and {sizes[-1]}"
    ask = f"A matrix has the singular values {names}. How many percent of the sum of all squares does the first piece keep?"
    return _length(ask, right, _without((100 - right, 100 * sizes[0] // sum(sizes), 100, right + 5, right - 5), right), f"It's {_f(f'{_over(sizes[0] ** 2, whole)}')}, with {_f(f'{_squares_of(sizes)} = {whole}')} at the bottom.")


def _eig_pieces(rng: Rng) -> Made:
    k, m, n = rng.int(2, 9) * 5, rng.int(3, 20) * 100, rng.int(3, 20) * 100
    right = k * (m + n + 1)
    ask = f"You store a photo with {m} × {n} dots as {k} pieces, each with a column, a row and a singular value. How many numbers is that?"
    return _length(ask, right, _without((m * n, k * (m + n), k * m * n, m + n + k, k * m + n), right), f"{_f(f'{k} {DOT} ({m} + {n} + 1) = {right}')}, instead of {m * n}.")


def _eig_piece(rng: Rng) -> Made:
    (a, b), (c, d) = _some_row(rng, 2, 6), _some_row(rng, 2, 6)
    ask = f"What's the column {_f(_places((a, b)))} times the row {_f(_places((c, d)))}, as a matrix of rank 1?"
    return _tables(ask, [[a * c, a * d], [b * c, b * d]], [[[a * c, b * c], [a * d, b * d]], [[a * c, 0], [0, b * d]], [[a, c], [b, d]], [[a * d, a * c], [b * d, b * c]]], "Each number of the column times each one of the row. All the rows are multiples of the same one.")


#: Ways of three points from their mean. Everything about them stays whole.
AWAY = ((-2, 0, 2), (2, 0, -2), (0, 2, -2), (-2, 2, 0), (2, -2, 0), (4, -2, -2), (-2, 4, -2), (-2, -2, 4), (2, 2, -4), (-4, 2, 2))


def _eig_covariance(rng: Rng) -> Made:
    xs, ys = rng.pick(AWAY), rng.pick(AWAY)
    p, q = rng.int(3, 9), rng.int(3, 9)
    one, two, three = (_f(_places((p + x, q + y))) for x, y in zip(xs, ys))
    a, b, c = _dot_of(xs, xs) // 2, _dot_of(xs, ys) // 2, _dot_of(ys, ys) // 2
    ask = f"What's the covariance matrix of the points {one}, {two} and {three}? Divide by {_f('n - 1')}."
    why = f"The mean is {_f(_places((p, q)))}. The squares of the ways from there add up to {2 * a} and {2 * c}, and the products to {2 * b}. Divide by 2."
    return _tables(ask, [[a, b], [b, c]], [[[2 * a, 2 * b], [2 * b, 2 * c]], [[c, b], [b, a]], [[a, -b], [-b, c]], [[a, 0], [0, c]]], why)


def _eig_widest(rng: Rng) -> Made:
    half = rng.pick((5, 10, 20, 25, 50))
    part = rng.int(1, 9) * half // 10 if half > 5 else rng.int(1, 4)
    b = part * rng.pick((-1, 1))
    top = half + part
    right = 100 * top // (2 * half)
    ask = f"The covariance matrix of some data is {_f(_grid_tex([[half, b], [b, half]]))}. How many percent of the spread does the widest direction hold?"
    why = f"The eigenvalues are {top} and {half - part}, and together that's {2 * half}: {_f(_over(top, 2 * half))} is {right}%."
    return _length(ask, right, _without((100 - right, 50, top, right + 5, right - 5), right), why)


#: The words of logic: how they look in a formula, and how you type them.
LOGIC_SIGNS = {"and": ("\\land", "and"), "or": ("\\lor", "or"), "to": ("\\to", "->"), "same": ("\\leftrightarrow", "<->")}
LOGIC_ROWS = tuple({"p": p, "q": q, "r": r} for p in (True, False) for q in (True, False) for r in (True, False))
TWO_ROWS = LOGIC_ROWS[::2]


def _logic_text(t, typed: bool = False) -> str:
    """A statement such as ``("and", "p", ("not", "q"))`` as TeX, or as you type it."""
    if isinstance(t, str):
        return t
    if t[0] == "not":
        inner = _logic_text(t[1], typed)
        return ("not " if typed else "\\neg " if isinstance(t[1], str) else "\\neg") + (inner if isinstance(t[1], str) else f"({inner})")
    return f" {LOGIC_SIGNS[t[0]][typed]} ".join(f"({_logic_text(x, typed)})" if x[0] in LOGIC_SIGNS else _logic_text(x, typed) for x in t[1:])


def _holds(t, row: dict) -> bool:
    if isinstance(t, str):
        return row[t]
    if t[0] == "not":
        return not _holds(t[1], row)
    a, b = _holds(t[1], row), _holds(t[2], row)
    return {"and": a and b, "or": a or b, "to": not a or b, "same": a == b}[t[0]]


def _truths(t) -> list[bool]:
    return [_holds(t, row) for row in LOGIC_ROWS]


def _opposed(t):
    return t[1] if t[0] == "not" else ("not", t)


def _maybe_not(rng: Rng, letter: str):
    return ("not", letter) if rng.int(0, 2) == 0 else letter


def _statement(ask: str, right, wrong: list, why: str, form: str = "") -> Made:
    """A question whose answer is a statement. Only wrong choices that don't mean the same are kept."""
    wrong = [w for w in wrong if _truths(w) != _truths(right)]
    made = {"prompt": ask, "right": _f(_logic_text(right)), "accept": [_logic_text(right, True)], "match": "math", "wrong": [_f(_logic_text(w)) for w in wrong], "why": why}
    return {**made, "form": form} if form else made


def _log_rows(rng: Rng) -> Made:
    ops = ("and", "or", "and", "or", "to")
    p, q, r = (_maybe_not(rng, x) for x in "pqr")
    inner = (rng.pick(ops), p, q)
    t = (rng.pick(ops), r, inner) if rng.int(0, 1) else (rng.pick(ops), inner, r)
    right = sum(_truths(t))
    why = f"The bracket is true in {2 * sum(_holds(inner, row) for row in TWO_ROWS)} of the 8 rows, and {_f('r')} is true in every second one. Together, that gives {right} of the 8 rows."
    return _length(f"A truth table for {_f(_logic_text(t))} has 8 rows. In how many of them is the statement true?", right, _without((8 - right, right + 1, right - 1, 4), right), why)


def _log_size(rng: Rng) -> Made:
    n = rng.int(3, 10)
    return _length(f"A statement has {n} different letters. How many rows does its truth table have?", 2 ** n, _without((2 * n, n * n, 2 ** (n - 1), 2 ** (n + 1)), 2 ** n), f"Each letter doubles the number of cases: {_f(f'2^{{{n}}} = {2 ** n}')}.")


def _log_which(rng: Rng) -> Made:
    row = rng.pick(LOGIC_ROWS)
    good, bad = [], []
    while not good or len(bad) < 3:
        a, b = rng.pick(("pq", "qr", "pr", "qp", "rq"))
        t = (rng.pick(("and", "or", "to", "same")), _maybe_not(rng, a), _maybe_not(rng, b))
        where = good if _holds(t, row) else bad
        if t not in where:
            where.append(t)
    said = [f"{_f(x)} is {'true' if row[x] else 'false'}" for x in "pqr"]
    return {"prompt": f"{said[0]}, {said[1]} and {said[2]}. Which statement is true?", "right": _f(_logic_text(good[0])), "wrong": [_f(_logic_text(t)) for t in bad[:3]],
            "why": "An \"and\" needs both parts, an \"or\" needs one. An arrow is only false from true to false, and a double arrow is true if both sides agree."}


def _log_column(rng: Rng) -> Made:
    a, b = _maybe_not(rng, "p"), _maybe_not(rng, "q")
    right = (rng.pick(("and", "or", "to", "same")), a, b)
    shown = ", ".join("T" if _holds(right, row) else "F" for row in TWO_ROWS)
    wrong = [(op, x, y) for op in ("and", "or", "to") for x, y in ((a, b), (_opposed(a), b), (a, _opposed(b)))]
    ask = f"The rows of a truth table are TT, TF, FT and FF for {_f('p')} and {_f('q')}. A statement has the column {shown}. Which one?"
    return _statement(ask, right, rng.shuffled(wrong), "Go through the four rows and compare. One row that differs is enough to rule a statement out.")


def _log_binary(rng: Rng) -> Made:
    a, b = rng.int(5, 31), rng.int(5, 31)
    right = a + b
    why = f"Add from the right, and carry a 1 whenever two of the three digits are 1. As a check, that's {a} + {b} = {right}."
    return {"prompt": f"What's {_f(f'{a:b} + {b:b}')} in binary?", "right": _f(f"{right:b}"), "accept": [f"{right:b}"], "match": "math",
            "wrong": [_f(f"{w:b}") for w in _without((a | b, a ^ b, right + 1, right - 1, right + 2, right + 4), right)], "why": why}


#: What somebody on the island can say about themselves (a) and the other one (b), who are knights if true.
ISLAND_WORDS = (
    ("We are both knaves.", lambda a, b: not a and not b),
    ("At least one of us is a knave.", lambda a, b: not a or not b),
    ("We are of the same kind.", lambda a, b: a == b),
    ("We are of different kinds.", lambda a, b: a != b),
    ("Exactly one of us is a knight.", lambda a, b: a != b),
    ("The other one is a knave.", lambda a, b: not b),
    ("The other one is a knight.", lambda a, b: b),
    ("I'm a knave, or the other one is a knight.", lambda a, b: not a or b),
    ("I'm a knight, and the other one is a knave.", lambda a, b: a and not b),
)
ISLANDERS = (("Ada", "Ben"), ("Cleo", "Dan"), ("Emma", "Finn"), ("Gina", "Hugo"), ("Mia", "Noah"))


def _log_island(rng: Rng) -> Made:
    one, two = rng.pick(ISLANDERS)
    pairs = [(row["p"], row["q"]) for row in TWO_ROWS]
    while True:
        (first, says), (second, answers) = rng.pick(ISLAND_WORDS), rng.pick(ISLAND_WORDS)
        fits = [(a, b) for a, b in pairs if a == says(a, b) and b == answers(b, a)]
        if len(fits) == 1:
            break
    words = lambda pair: f"{one} is a {'knight' if pair[0] else 'knave'}, and {two} is a {'knight' if pair[1] else 'knave'}."  # noqa: E731
    return {"prompt": f"Knights always tell the truth, and knaves always lie. {one} says: \"{first}\" {two} says: \"{second}\" What are they?", "right": words(fits[0]),
            "wrong": [words(pair) for pair in pairs if pair != fits[0]], "why": "Try all four cases. What a knight says has to be true, and what a knave says has to be false. Only one case fits both sentences."}


def _log_fits(rng: Rng) -> Made:
    ops = ("and", "or", "to", "same")
    while True:
        one = (rng.pick(ops), _maybe_not(rng, "p"), _maybe_not(rng, "q"))
        two = (rng.pick(ops), _maybe_not(rng, "q"), _maybe_not(rng, "r"))
        right = sum(a and b for a, b in zip(_truths(one), _truths(two)))
        if right:
            break
    ask = f"How many of the 8 cases for {_f('p')}, {_f('q')} and {_f('r')} make both {_f(_logic_text(one))} and {_f(_logic_text(two))} true?"
    return _length(ask, right, _without((right + 1, right - 1, 8 - right, sum(_truths(one)), sum(_truths(two))), right), f"The first one is true in {sum(_truths(one))} cases, and the second one in {sum(_truths(two))}. They share {right}.")


def _log_negate(rng: Rng) -> Made:
    a, b, c = (_maybe_not(rng, x) for x in rng.pick(("pqr", "qrp", "rpq")))
    na, nb, nc = _opposed(a), _opposed(b), _opposed(c)
    t, right, wrong = rng.pick((
        (("and", a, b), ("or", na, nb), [("and", na, nb), ("or", a, b), ("or", na, b)]),
        (("or", a, b), ("and", na, nb), [("or", na, nb), ("and", a, b), ("and", na, b)]),
        (("to", a, b), ("and", a, nb), [("to", a, nb), ("and", na, nb), ("or", na, b)]),
        (("and", a, ("or", b, c)), ("or", na, ("and", nb, nc)), [("and", na, ("or", nb, nc)), ("or", na, ("or", nb, nc)), ("or", na, ("and", b, c))]),
        (("or", a, ("and", b, c)), ("and", na, ("or", nb, nc)), [("or", na, ("and", nb, nc)), ("and", na, ("and", nb, nc)), ("and", na, ("or", b, c))]),
        (("to", a, ("or", b, c)), ("and", a, ("and", nb, nc)), [("and", a, ("or", nb, nc)), ("to", a, ("and", nb, nc)), ("and", na, ("and", nb, nc))]),
    ))
    return _statement(f"Write {_f(_logic_text(('not', t)))} without an arrow, and with \"not\" only in front of single letters.", right, wrong,
                      "\"Not\" turns every part around and swaps \"and\" with \"or\". An arrow is false only if its first part is true and the second one isn't.", "inside")


def _log_outside(rng: Rng) -> Made:
    x, low = rng.pick("xyn"), rng.int(-5, 4)
    high, one, two = low + rng.int(2, 7), rng.int(0, 1), rng.int(0, 1)
    sign, typed = ("<", "\\le"), ("<", "<=")
    ask = f"{low} {sign[one]} {x} {sign[two]} {high}"
    parts = lambda s, a, b, word: f"{x} {s[a]} {low}{word}{x} {s[b].replace('<', '>').replace('le', 'ge')} {high}"  # noqa: E731
    wrong = [parts(sign, one, two, OR), parts(sign, one, 1 - two, OR), parts(sign, 1 - one, two, OR), f"{high} {sign[1 - two]} {x} {sign[1 - one]} {low}"]
    return {"prompt": f"What's the opposite of {_f(ask)}?", "right": _f(parts(sign, 1 - one, 1 - two, OR)), "accept": [parts(typed, 1 - one, 1 - two, " or ")], "match": "math",
            "wrong": [_f(w) for w in wrong], "why": f"The double inequality is an \"and\", so its opposite is an \"or\". And an end that counted before doesn't count now: {_f(low)} and {_f(high)} change sides."}


def _log_arrow(rng: Rng) -> Made:
    a, b = (_maybe_not(rng, x) for x in rng.pick(("pq", "qp", "pr", "qr")))
    right = ("or", _opposed(a), b)
    return _statement(f"Write {_f(_logic_text(('to', a, b)))} without an arrow, and with \"not\" only in front of single letters.", right, [("or", a, _opposed(b)), ("and", _opposed(a), b), ("or", a, b), ("and", a, _opposed(b))],
                      "The arrow is kept if the first part is false or the second one is true.", "inside")


def _log_relative(rng: Rng) -> Made:
    a, b = (_maybe_not(rng, x) for x in rng.pick(("pq", "qp", "pr", "qr")))
    forms = {"converse": ("to", b, a), "inverse": ("to", _opposed(a), _opposed(b)), "contrapositive": ("to", _opposed(b), _opposed(a))}
    name = rng.pick(("contrapositive", "contrapositive", "converse", "inverse"))
    why = {"converse": "The converse only swaps both ends.", "inverse": "The inverse keeps the order and turns both ends over.", "contrapositive": "Swap both ends and turn them over. It means the same as the arrow itself."}[name]
    others = [t for n, t in forms.items() if n != name] + [("to", a, _opposed(b))]
    return {"prompt": f"What's the {name} of {_f(_logic_text(('to', a, b)))}?", "right": _f(_logic_text(forms[name])), "wrong": [_f(_logic_text(t)) for t in others], "why": why}


def _log_short(rng: Rng) -> Made:
    a, b = (_maybe_not(rng, x) for x in rng.pick(("pq", "qp", "pr", "rq")))
    na, nb = _opposed(a), _opposed(b)
    t, right, why = rng.pick((
        (("or", ("and", a, b), ("and", a, nb)), a, "The two brackets differ only in one letter, so it doesn't matter."),
        (("and", ("or", a, b), ("or", a, nb)), a, "If this letter were false, both parts of the other one would have to be true at once."),
        (("and", a, ("or", a, b)), a, "If the first part is true, the bracket is true anyway."),
        (("or", a, ("and", a, b)), a, "The bracket is only true if the first part is, so it adds nothing."),
        (("or", a, ("and", na, b)), ("or", a, b), "If the first part is false, only the second letter in the bracket counts."),
        (("and", a, ("or", na, b)), ("and", a, b), "The first part is true, so the bracket needs its second letter."),
        (("and", ("to", a, b), a), ("and", a, b), "If the first letter is true, the arrow leads to the second one."),
    ))
    pool = [t for t in (a, b, ("and", a, b), ("or", a, b), ("or", na, b), ("and", a, nb), nb) if _truths(t) != _truths(right)]
    return {"prompt": f"What's the shortest way to write {_f(_logic_text(t))}?", "right": _f(_logic_text(right)), "wrong": [_f(_logic_text(w)) for w in rng.shuffled(pool)[:3]], "why": why}


def _log_argument(rng: Rng) -> Made:
    a, b, c = (_maybe_not(rng, x) for x in rng.pick(("pqr", "qrp", "rqp")))
    na, nb, nc = _opposed(a), _opposed(b), _opposed(c)
    known, right, why = rng.pick((
        ([("to", a, b), a], b, "The first part of the arrow is true, so the second one is, too."),
        ([("to", a, b), nb], na, "If the first part were true, the second one would be, too. But it isn't."),
        ([("or", a, b), na], b, "One of the two has to be true, and only one is left."),
        ([("to", a, b), ("to", b, c), a], c, "The arrows make a chain, and its first part is true."),
        ([("to", a, b), ("to", b, c), nc], na, "Go through the chain backwards: the end is false, so everything before it is false."),
        ([("to", a, b), ("to", b, c)], ("to", a, c), "The two arrows make a chain."),
        ([("or", a, b), ("to", a, c), ("to", b, c)], c, "One of the two is true, and both lead to the same end."),
        ([("or", a, b), ("to", a, c), nc], b, "The end is false, so the first part of the arrow is false, too. Then only one of the two is left."),
    ))
    left = [row for row in LOGIC_ROWS if all(_holds(k, row) for k in known)]
    open_ends = [t for t in (a, na, b, nb, c, nc, ("to", c, a), ("to", b, a), ("and", a, c)) if not all(_holds(t, row) for row in left) and t not in known]
    names = [_f(_logic_text(k)) for k in known]
    return {"prompt": f"You know that {', '.join(names[:-1])} and {names[-1]} are true. What follows?", "right": _f(_logic_text(right)), "wrong": [_f(_logic_text(t)) for t in rng.shuffled(open_ends)[:3]], "why": why}


def _log_example(rng: Rng) -> Made:
    r = rng.int(3, 15)
    s = rng.int(1, r - 1)
    right_side = _poly(r - s, r * s, letter="n")
    return _length(f"There is a positive whole number with {_f(f'n^2 = {right_side}')}. Which one?", r, _without((s, r - s, r * s, r + 1, r - 1), r), f"One example is enough: {_f(f'{r}^2 = {r * r}')}, and the right side is {r * r}, too.")


def _log_break(rng: Rng) -> Made:
    while True:
        a, b = rng.int(2, 11), rng.int(1, 25)
        right = next(n for n in range(1, 40) if n * n >= a * n + b)
        if right > 2:
            break
    side = _poly(a, b, letter="n")
    why = f"For {right}, the left side is {right * right} and the right side is {a * right + b}. For {right - 1}, it's still fine: {(right - 1) ** 2} and {a * (right - 1) + b}."
    return _length(f"Somebody claims: {_f(f'n^2 < {side}')} for all positive whole numbers. What's the smallest counterexample?", right, _without((right - 1, right + 1, a, a + b, b), right), why)


def _log_turn(rng: Rng) -> Made:
    words = ("\\forall", "\\exists")
    signs = (("<", "\\ge"), (">", "\\le"), ("=", "\\ne"), ("\\le", ">"), ("\\ge", "<"), ("\\ne", "="))
    one, two = rng.int(0, 1), rng.int(0, 1)
    sign, turned = rng.pick(signs)
    left, k = rng.pick(("x + y", "xy", "x - y", "x^2 + y", "2x - y")), rng.int(0, 9)
    line = lambda p, q, s: _f(f"{words[p]} x \\, {words[q]} y: {left} {s} {k}")  # noqa: E731
    return {"prompt": f"What's the opposite of {line(one, two, sign)}?", "right": line(1 - one, 1 - two, turned),
            "wrong": [line(one, two, turned), line(1 - one, 1 - two, sign), line(1 - one, two, turned), line(one, 1 - two, turned)], "why": "Turn over each of the two signs in front, and then the sentence at the end."}


def _log_inside(rng: Rng) -> Made:
    odd = rng.int(0, 2) > 0
    a, b, c = rng.int(1, 3), _nonzero(rng, -5, 5), rng.int(0, 5)
    whole = (4 * a, 4 * a + 2 * b, a + b + c) if odd else (4 * a, 2 * b, c)
    left = whole[2] % 2
    half = lambda p: tuple(v // 2 for v in p)  # noqa: E731
    right = half((whole[0], whole[1], whole[2] - left))
    n, shown = "2k + 1" if odd else "2k", _poly(a, b, c, letter="n")
    tail = " + 1" if left else ""
    wrong = [(right[0], right[1], right[2] + 1), whole, (right[0], half(whole)[1] + b, right[2]), (a, right[1], right[2]), (right[0], right[1] + 1, right[2]), (right[0], right[1], right[2] - 1)]
    return {"prompt": f"Let {_f(f'n = {n}')}. Then {_f(f'{shown} = 2 {DOT} (…){tail}')}. What's in the brackets?".replace("…", "\\ldots"), "right": _f(_poly(*right, letter="k")), "accept": [_poly(*right, letter="k")], "match": "math",
            "wrong": [_f(_poly(*w, letter="k")) for w in dict.fromkeys(wrong) if w != right], "why": f"Put it in and multiply out: {_f(_poly(*whole, letter='k'))}. Then take out 2. So the number is always {'odd' if left else 'even'}."}


def _log_remainder(rng: Rng) -> Made:
    m = rng.int(3, 9)
    r, a, b = rng.int(1, m - 1), _nonzero(rng, -4, 6), rng.int(0, 9)
    value = r * r + a * r + b
    right = value % m
    ask = f"{_f('n')} leaves the rest {r} when you divide it by {m}. Which rest does {_f(_poly(1, a, b, letter='n'))} leave?"
    return _length(ask, right, _without((r, (right + 1) % m, (right + 2) % m, (r * r) % m, (right + m - 1) % m), right), f"Only the rest counts, so put in {r}: {_f(f'{value}')}. Dividing by {m} leaves {right}.")


def _log_socks(rng: Rng) -> Made:
    what, box = rng.pick((("socks of the same color, from a drawer with {} colors", "colors"), ("people with their birthday in the same one of {} months", "months"), ("students with the same one of {} grades", "grades"),
                          ("cards of the same one of {} suits", "suits"), ("letters in the same one of {} mailboxes", "mailboxes")))
    boxes = {"months": 12, "suits": 4}.get(box) or rng.int(3, 9)
    k = rng.int(2, 6)
    right = boxes * (k - 1) + 1
    ask = f"You want to be sure of {k} {what.format(boxes)}. What's the smallest number that is always enough?"
    return _length(ask, right, _without((boxes * k, boxes * (k - 1), boxes + 1, boxes * k + 1, boxes + k), right), f"With {boxes * (k - 1)}, each of the {boxes} {box} could have only {k - 1}. One more, and that's impossible.")


def _log_partners(rng: Rng) -> Made:
    n = rng.int(4, 25)
    ask = f"How many different whole numbers from 1 to {2 * n} do you have to take until two of them have the sum {2 * n + 1} for sure?"
    return _length(ask, n + 1, _without((n, 2 * n, n + 2, 2 * n - 1, 3), n + 1), f"The boxes are the {n} pairs {_f(f'(1, {2 * n})')}, {_f(f'(2, {2 * n - 1})')} and so on. With {n + 1} numbers, two are in the same box.")


def _log_odds(rng: Rng) -> Made:
    n = rng.int(6, 30)
    return _length(f"What's {_f(f'1 + 3 + 5 + {chr(92)}ldots + {2 * n - 1}')}?", n * n, _without((n * (n + 1), (n + 1) ** 2, (n - 1) ** 2, n * (n + 1) // 2, (2 * n - 1) * n), n * n), f"These are the first {n} odd numbers, and their sum is {_f(f'{n}^2')}.")


def _log_gauss(rng: Rng) -> Made:
    k, n = rng.pick((1, 1, 2, 3, 5)), rng.int(8, 40)
    whole = n * (n + 1) // 2
    ask = f"What's {_f(f'{k} + {2 * k} + {3 * k} + {chr(92)}ldots + {k * n}')}?"
    front, half = "" if k == 1 else f"{k} {DOT} ", f"{FRAC}{{{n} {DOT} {n + 1}}}{{2}}"
    return _length(ask, k * whole, _without((k * n * (n + 1), k * n * n, k * n * (n - 1) // 2, whole, whole + n + 1), k * whole), f"{_f(f'{front}{half} = {k * whole}')}.")


def _log_next(rng: Rng) -> Made:
    a, b = rng.int(2, 9), rng.int(-4, 5)
    b = -b if a + b < 0 else b
    terms = [a * k + b for k in (1, 2, 3)]
    last = _poly(a, b, letter="n")
    ask = f"You prove a formula for {_f(f'{terms[0]} + {terms[1]} + {terms[2]} + {chr(92)}ldots + ({last})')} by induction. What do you add on both sides to get from {_f('n')} to {_f('n + 1')}?"
    right = (a, a + b)
    wrong = [(a, b), (a, b + 1), (1, 1), (a, 2 * a + b), (a + 1, b)]
    return {"prompt": ask, "right": _f(_poly(*right, letter="n")), "accept": [_poly(*right, letter="n")], "match": "math", "wrong": [_f(_poly(*w, letter="n")) for w in dict.fromkeys(wrong) if w != right],
            "why": f"The next term. Put {_f('n + 1')} into {_f(last)}: {_f(f'{a}(n + 1) {_signed_tail(b)}' if b else f'{a}(n + 1)')}."}


def _log_closed(rng: Rng) -> Made:
    half, b = rng.int(1, 5), rng.int(-1, 5)
    a = 2 * half
    terms, right = [a * k + b for k in (1, 2, 3)], (half, half + b, 0)
    wrong = [(half, half, b), (a, b, 0), (half, b, 0), (half, half + b, 1), (half, -half - b, 0), (half + 1, half + b - 1, 0)]
    last = _poly(a, b, letter="n")
    ask = f"Which formula gives {_f(f'{terms[0]} + {terms[1]} + {terms[2]} + {chr(92)}ldots + ({last})')} for every {_f('n')} from 1 on?"
    return {"prompt": ask, "right": _f(_poly(*right, letter="n")), "accept": [_poly(*right, letter="n")], "match": "math", "wrong": [_f(_poly(*w, letter="n")) for w in dict.fromkeys(wrong) if w != right],
            "why": f"For 1 it gives {terms[0]}, and for 2 it gives {terms[0] + terms[1]}. And from {_f('n')} to {_f('n + 1')} it grows by exactly the next term."}


def _log_stamps(rng: Rng) -> Made:
    a, b = rng.pick(((3, 5), (3, 7), (3, 8), (3, 10), (3, 11), (4, 5), (4, 7), (4, 9), (4, 11), (5, 6), (5, 7), (5, 8), (5, 9), (6, 7), (2, 9), (2, 11), (6, 11), (7, 8)))
    right = a * b - a - b
    why = f"From {right + 1} on, there are {a} amounts in a row that work, and adding {a}-cent stamps gives all the others."
    return _length(f"You have {a}-cent and {b}-cent stamps. What's the largest amount in cents that you can't pay with them?", right, _without((a * b, a + b, right + 1, a * b - a, right - 1), right), why)


def _log_tiles(rng: Rng) -> Made:
    n = rng.int(2, 6)
    side, right = 2 ** n, (4 ** n - 1) // 3
    ask = f"A board has {side} × {side} squares, and one of them is missing. You cover the rest with L-shaped tiles of three squares. How many do you need?"
    return _length(ask, right, _without((4 ** n - 1, 4 ** n // 3 + 1, 4 ** (n - 1), side, right - 1), right), f"{_f(f'{side}^2 - 1 = {4 ** n - 1}')} squares are left, and each tile covers 3.")


def _log_breaks(rng: Rng) -> Made:
    if rng.int(0, 1):
        n = rng.int(9, 90)
        return _length(f"{n} players are in a tournament. Whoever loses a game is out. How many games are played until one is left?", n - 1, _without((n, n // 2, n + 1, 2 * n), n - 1), f"Each game throws out exactly one player, and {n - 1} have to go.")
    a, b = rng.int(3, 9), rng.int(4, 12)
    ask = f"You break a bar of chocolate with {a} × {b} pieces, always one part along a line. How many breaks until all the pieces are single?"
    return _length(ask, a * b - 1, _without((a * b, a + b, a + b - 2, (a - 1) * (b - 1), a * b + 1), a * b - 1), f"Each break makes one part more. You start with 1 part and end with {a * b}.")


def _log_subtract(rng: Rng) -> Made:
    k = rng.int(1, 9)
    a, b = rng.pick(((5, 3), (7, 4), (8, 5), (9, 4), (7, 3), (11, 4), (9, 7), (10, 3), (8, 3), (13, 5)))
    ask = f"Start with {_f(f'({a * k}, {b * k})')}. In each step, take the smaller number away from the larger one, until both are the same. Which number is that?"
    return _length(ask, k, _without((k + 1, a * k - b * k, b * k, 2 * k, 1), k), "The common divisors never change, so it stops at the largest one.")


def _log_reach(rng: Rng) -> Made:
    m, start = rng.int(3, 9), rng.int(1, 9)
    right = start + m * rng.int(5, 15)
    wrong = [right + 1, right - 1, right + m + 1, right + 2 * m - 1, right + 2 if m > 2 else right + 1]
    return {"prompt": f"You start at {start}. Each move adds {m} or takes {m} away. Which of these numbers can you reach?", "right": _f(right), "wrong": [_f(w) for w in wrong if (w - start) % m],
            "why": f"The rest after dividing by {m} never changes. It's {start % m}, and only {right} has the same one."}


def _log_wipe(rng: Rng) -> Made:
    n, d = rng.int(5, 20), rng.pick((0, 0, 1, -1))
    whole = n * (n + 1) // 2
    right = whole + d * (n - 1)
    how = {0: "their sum", 1: "their sum plus 1", -1: "their sum minus 1"}[d]
    why = f"The sum of all the numbers is {whole} at the start. There are {n - 1} moves, " + ("and none of them changes the sum." if d == 0 else f"and each one makes the sum {'larger' if d > 0 else 'smaller'} by 1.")
    return _length(f"The numbers from 1 to {n} are on a board. In each move, you wipe out two of them and write down {how}. Which number is left at the end?", right, _without((whole, right + 1, right - 1, whole - d * (n - 1), n * n), right), why)


#: The signs that join two sets, for the words of logic in ``_logic_text``.
SET_SIGNS = {"and": "\\cap", "or": "\\cup", "minus": "\\setminus"}


def _set_text(t) -> str:
    """Sets joined by signs, such as ``("and", "A", ("not", "B"))``, as TeX."""
    if isinstance(t, str):
        return t
    if t[0] == "not":
        return f"\\overline{{{_set_text(t[1])}}}"
    return f" {SET_SIGNS[t[0]]} ".join(_set_text(x) if isinstance(x, str) or x[0] == "not" else f"({_set_text(x)})" for x in t[1:])


def _set_cells(t) -> list[bool]:
    """Which of the eight parts of a drawing with A, B and C are in the set."""
    def inside(x, row: dict) -> bool:
        if isinstance(x, str):
            return row[x]
        if x[0] == "not":
            return not inside(x[1], row)
        a, b = inside(x[1], row), inside(x[2], row)
        return {"and": a and b, "or": a or b, "minus": a and not b}[x[0]]
    return [inside(t, {name: bool(k >> i & 1) for i, name in enumerate("ABC")}) for k in range(8)]


def _set_tex(values: Iterable) -> str:
    inside = ", ".join(str(v) for v in values)
    return f"\\{{{inside}\\}}" if inside else "\\varnothing"


def _set_of(ask: str, right: Iterable, wrong: list, why: str) -> Made:
    """A question whose answer is a set of numbers."""
    right = sorted(set(right))
    others = [w for w in dict.fromkeys(tuple(sorted(set(w))) for w in wrong) if list(w) != right]
    top = max([*right, 0])
    more = [(*right, top + 1), (*right, top + 2), tuple(right[1:]), tuple(right[:-1])]
    return {"prompt": f"{ask} Answer with a set such as {{1, 2}}.", "right": _f(_set_tex(right)), "accept": [f"{{{', '.join(map(str, right))}}}"], "match": "math",
            "wrong": [_f(_set_tex(w)) for w in others], "more": [_f(_set_tex(w)) for w in dict.fromkeys(more) if w not in others and list(w) != right], "why": why}


def _some_of(rng: Rng, values: Iterable, count: int) -> list:
    """A few of these values, in their old order."""
    values = list(values)
    chosen = rng.shuffled(values)[:count]
    return [v for v in values if v in chosen]


def _set_members(rng: Rng) -> Made:
    kind, k = rng.int(0, 4), rng.int(2, 6)
    if kind == 0:
        most = k * k + rng.int(1, 2 * k)
        rule, right = f"x \\in \\mathbb{{N}} \\mid x^2 < {most}", range(k + 1)
        wrong, why = [range(1, k + 1), range(k), range(k + 2)], f"{_f(f'{k}^2 = {k * k}')} is still below {most}, but {_f(f'{k + 1}^2 = {(k + 1) ** 2}')} isn't. And 0 is a natural number here."
    elif kind == 1:
        rule, right = f"x \\in \\mathbb{{Z}} \\mid x^2 = {k * k}", (-k, k)
        wrong, why = [(k,), (-k,), (-k, 0, k)], f"Both {_f(k)} and {_f(-k)} have the square {k * k}."
    elif kind == 2:
        n = rng.pick((6, 8, 10, 12, 14, 15, 16, 18, 20, 21))
        divisors = [d for d in range(1, n + 1) if n % d == 0]
        rule, right = f"x \\in \\mathbb{{N}} \\mid x \\text{{ divides }} {n}", divisors
        wrong, why = [divisors[1:-1], divisors[:-1], divisors[1:]], f"1 and {n} divide {n}, too."
    elif kind == 3:
        low = rng.int(-4, 1)
        rule, right = f"x \\in \\mathbb{{Z}} \\mid {low} < x \\le {low + k}", range(low + 1, low + k + 1)
        wrong, why = [range(low, low + k + 1), range(low + 1, low + k), range(low, low + k)], f"{_f(low + k)} counts, because of the sign {_f(chr(92) + 'le')}. {_f(low)} doesn't."
    else:
        most = k * rng.int(3, 4) + rng.int(1, k - 1)
        rule, right = f"x \\in \\mathbb{{N}} \\mid x < {most} \\text{{ and }} x \\text{{ is a multiple of }} {k}", range(0, most, k)
        wrong, why = [range(k, most, k), range(0, most + k, k), range(k, most + k, k)], f"0 is a multiple of every number, because {_f(f'0 {DOT} {k} = 0')}."
    return _set_of(f"Write down all the members of {_f(f'{chr(92)}{{{rule}{chr(92)}}}')}.", right, wrong, why)


def _set_size(rng: Rng) -> Made:
    values = [rng.int(1, 9) for _ in range(rng.int(5, 8))]
    if len(set(values)) == len(values):
        values.append(values[0])
    right = len(set(values))
    return _length(f"How many members does {_f(_set_tex(values))} have?", right, _without((len(values), right + 1, right - 1, sum(values)), right), "A set can't have a member twice. Count each number only once.")


def _set_subsets(rng: Rng) -> Made:
    n, kind = rng.int(3, 9), rng.int(0, 2)
    if kind == 0:
        return _length(f"A set has {n} members. How many subsets does it have?", 2 ** n, _without((2 * n, n * n, 2 ** n - 1, 2 ** (n - 1)), 2 ** n), f"Each member is in or out, so it's {_f(f'2^{n} = {2 ** n}')}.")
    if kind == 1:
        return _length(f"A set has {n} members. How many proper subsets does it have?", 2 ** n - 1, _without((2 ** n, 2 ** n - 2, 2 * n, n), 2 ** n - 1), f"It has {_f(f'2^{n} = {2 ** n}')} subsets. Only the set itself isn't proper.")
    return _length(f"A set has {2 ** n} subsets. How many members does it have?", n, _without((n + 1, n - 1, 2 ** (n - 1), 2 * n), n), f"{_f(f'2^{n} = {2 ** n}')}.")


SET_JOINS = (("A \\cap B", "in both"), ("A \\cup B", "in at least one of them"), ("A \\setminus B", "in the first one, but not in the second one"),
             ("B \\setminus A", "in the second one, but not in the first one"), ("A \\mathbin{\\triangle} B", "in exactly one of them"))


def _set_ways(a: set, b: set) -> list[set]:
    return [a & b, a | b, a - b, b - a, a ^ b]


def _set_combine(rng: Rng) -> Made:
    both = _some_of(rng, range(1, 10), rng.int(5, 7))
    cut = rng.int(1, 2)
    first = rng.shuffled(both)
    a, b = set(first[cut:]), set(first[:-2])
    which = rng.int(0, 4)
    sign, words = SET_JOINS[which]
    results = _set_ways(a, b)
    return _set_of(f"{_f(f'A = {_set_tex(sorted(a))}')} and {_f(f'B = {_set_tex(sorted(b))}')}. What is {_f(sign)}?", results[which], [r for i, r in enumerate(results) if i != which], f"Take everything that's {words}.")


def _set_outside(rng: Rng) -> Made:
    n = rng.int(7, 9)
    a, b = set(_some_of(rng, range(1, n + 1), rng.int(3, 4))), set(_some_of(rng, range(1, n + 1), rng.int(3, 4)))
    whole = set(range(1, n + 1))
    sign, right, why = rng.pick((
        ("\\overline{A}", whole - a, "Take everything that isn't in the first set."),
        ("\\overline{A \\cup B}", whole - a - b, "Take everything that's in neither of them."),
        ("\\overline{A \\cap B}", whole - (a & b), "Leave out only what's in both of them."),
        ("\\overline{A} \\cap B", b - a, "Take what's in the second set, but not in the first one."),
        ("A \\cup \\overline{B}", whole - (b - a), "Leave out only what's in the second set and not in the first one."),
    ))
    wrong = [whole - a, whole - a - b, whole - (a & b), b - a, whole - (b - a), a, a | b]
    ask = f"Everything is in {_f(f'U = {_set_tex(sorted(whole))}')}. Let {_f(f'A = {_set_tex(sorted(a))}')} and {_f(f'B = {_set_tex(sorted(b))}')}. What is {_f(sign)}?"
    return _set_of(ask, right, wrong, why)


def _set_same(rng: Rng) -> Made:
    a, b, c = rng.pick(("ABC", "BCA", "CAB", "BAC"))
    na, nb, nc = ("not", a), ("not", b), ("not", c)
    t, right, why = rng.pick((
        (("not", ("or", a, b)), ("and", na, nb), "Not in the union means: not in the one and not in the other."),
        (("not", ("and", a, b)), ("or", na, nb), "Not in both means: missing in at least one of them."),
        (("minus", a, b), ("and", a, nb), "Minus is the same as \"and not\"."),
        (("and", a, ("or", b, c)), ("or", ("and", a, b), ("and", a, c)), "The cut is shared out, like a factor in front of a bracket."),
        (("or", a, ("and", b, c)), ("and", ("or", a, b), ("or", a, c)), "The union is shared out over both sets in the bracket."),
        (("or", a, ("and", a, b)), a, "The bracket is a part of the first set already."),
        (("and", a, ("or", a, b)), a, "The first set is a part of the bracket."),
        (("minus", a, ("minus", a, b)), ("and", a, b), "Take away what isn't in the second set, and what's in both is left."),
        (("minus", ("or", a, b), b), ("minus", a, b), "The second set is gone completely, also the part that it shares."),
        (("minus", a, ("or", b, c)), ("minus", ("minus", a, b), c), "It must be in neither of the two, so you can take them away one after the other."),
        (("not", ("minus", a, b)), ("or", na, b), "Not (in the first and not in the second) means: not in the first, or in the second."),
        (("not", ("and", na, nb)), ("or", a, b), "\"Not\" turns each part around and swaps the signs."),
        (("minus", a, nc), ("and", a, c), "What's left is what isn't outside of the third set, so it's in it."),
    ))
    pool = (("and", a, b), ("or", a, b), ("and", na, nb), ("or", na, nb), ("minus", a, b), ("minus", b, a), ("or", na, b), ("and", a, c), ("and", a, ("and", b, c)), ("or", ("and", a, b), c), a, b)
    wrong = [w for w in pool if _set_cells(w) != _set_cells(right)]
    return {"prompt": f"Which set is always the same as {_f(_set_text(t))}?", "right": _f(_set_text(right)), "wrong": [_f(_set_text(w)) for w in rng.shuffled(wrong)[:3]], "why": why}


def _set_true(rng: Rng) -> Made:
    a, b = _some_of(rng, range(1, 10), 2)
    c = rng.pick([v for v in range(1, 10) if v not in (a, b)])
    s = _set_tex((a, b))
    true = (f"{a} \\in {s}", f"\\{{{a}\\}} \\subseteq {s}", f"{c} \\notin {s}", f"\\varnothing \\subseteq {s}", f"{s} \\subseteq {s}", f"\\{{{b}\\}} \\in \\{{{a}, \\{{{b}\\}}\\}}", f"{s} = \\{{{b}, {a}, {b}\\}}")
    false = (f"\\{{{a}\\}} \\in {s}", f"\\varnothing \\in {s}", f"{c} \\in {s}", f"\\{{{a}, {c}\\}} \\subseteq {s}", f"{b} \\in \\{{{a}, \\{{{b}\\}}\\}}", f"{s} = \\{{{a}, \\{{{b}\\}}\\}}", f"{b} \\notin {s}")
    return {"prompt": "Which one is true?", "right": _f(rng.pick(true)), "wrong": [_f(w) for w in rng.shuffled(false)[:3]],
            "why": f"{_f(chr(92) + 'in')} asks if something lies in the bag. {_f(chr(92) + 'subseteq')} asks if everything from the first bag is in the second one."}


def _set_union(rng: Rng) -> Made:
    a, b = rng.int(8, 40), rng.int(8, 40)
    both = rng.int(2, min(a, b) - 2)
    whole = a + b - both
    if rng.int(0, 1):
        ask = f"{_f(f'|A| = {a}')}, {_f(f'|B| = {b}')} and {_f(f'|A {chr(92)}cap B| = {both}')}. What is {_f('|A ' + chr(92) + 'cup B|')}?"
        return _length(ask, whole, _without((a + b, whole - both, a + b + both, whole + 1), whole), f"The {both} are counted twice, so take them away once: {_f(f'{a} + {b} - {both} = {whole}')}.")
    ask = f"{_f(f'|A| = {a}')}, {_f(f'|B| = {b}')} and {_f(f'|A {chr(92)}cup B| = {whole}')}. What is {_f('|A ' + chr(92) + 'cap B|')}?"
    return _length(ask, both, _without((whole - a, whole - b, abs(a - b), both + 1, a + b), both), f"Both sizes together count the overlap twice: {_f(f'{a} + {b} - {whole} = {both}')}.")


SET_CLUBS = (("play an instrument", "do a sport"), ("have a dog", "have a cat"), ("speak Spanish", "speak French"), ("like tea", "like coffee"), ("read comics", "read novels"))


def _set_neither(rng: Rng) -> Made:
    one, two = rng.pick(SET_CLUBS)
    only, other, both, none = rng.int(4, 15), rng.int(4, 15), rng.int(2, 9), rng.int(2, 9)
    a, b, n = only + both, other + both, only + other + both + none
    ask = f"Of {n} people, {a} {one}, {b} {two}, and {both} do both."
    kind = rng.int(0, 2)
    if kind == 0:
        return _length(f"{ask} How many do neither?", none, _without((abs(n - a - b), n - a, n - b, none + both, only), none), f"At least one: {_f(f'{a} + {b} - {both} = {n - none}')}. The rest is {_f(f'{n} - {n - none} = {none}')}.")
    if kind == 1:
        return _length(f"{ask} How many do exactly one of the two?", only + other, _without((n - none, a + b, n - both, only, other), only + other), f"{_f(f'{a} - {both} = {only}')} and {_f(f'{b} - {both} = {other}')}, together {only + other}.")
    return _length(f"{ask} How many {one}, but don't {two}?", only, _without((a, other, n - b, a - none, none), only), f"Take away those who do both: {_f(f'{a} - {both} = {only}')}.")


def _set_divisible(rng: Rng) -> Made:
    a, b = rng.pick(((2, 3), (2, 5), (3, 4), (3, 5), (2, 7), (4, 6), (3, 7), (4, 5), (6, 9), (4, 10), (5, 6)))
    n = 10 * rng.int(5, 20)
    c = math.lcm(a, b)
    x, y, z = n // a, n // b, n // c
    right = x + y - z
    ask = f"How many whole numbers from 1 to {n} are divisible by {a} or by {b}?"
    return _length(ask, right, _without((x + y, right - z, n - right, z, n // (a * b)), right), f"There are {x} multiples of {a} and {y} multiples of {b}. {z} are both, because they're multiples of {c}: {_f(f'{x} + {y} - {z} = {right}')}.")


def _set_three(rng: Rng) -> Made:
    a, b, c, ab, ac, bc = (rng.int(2, 9) for _ in range(6))
    every = rng.int(1, 5)
    one, two, three = a + ab + ac + every, b + ab + bc + every, c + ac + bc + every
    right = a + b + c + ab + ac + bc + every
    ask = (f"{_f(f'|A| = {one}, |B| = {two}, |C| = {three}')}. Two at a time, they share {_f(f'|A {chr(92)}cap B| = {ab + every}')}, {_f(f'|A {chr(92)}cap C| = {ac + every}')} and "
           f"{_f(f'|B {chr(92)}cap C| = {bc + every}')}. {every} {'member is' if every == 1 else 'members are'} in all three. How many are in at least one of the sets?")
    return _length(ask, right, _without((right - every, one + two + three, right - 2 * every, one + two + three - every, right + every), right),
                   f"{_f(f'{one + two + three} - {ab + ac + bc + 3 * every} + {every} = {right}')}. The ones in all three are added three times, taken away three times, and added again.")


def _set_product(rng: Rng) -> Made:
    a, b, kind = rng.int(3, 12), rng.int(3, 12), rng.int(0, 2)
    if kind == 0:
        ask = f"{_f(f'|A| = {a}')} and {_f(f'|B| = {b}')}. How many pairs are in {_f('A ' + chr(92) + 'times B')}?"
        return _length(ask, a * b, _without((a + b, 2 * a * b, a ** 2, 2 ** min(a, b)), a * b), f"The pairs fill a rectangle: {_f(f'{a} {DOT} {b} = {a * b}')}.")
    if kind == 1:
        ask = f"{_f('A ' + chr(92) + f'times B')} has {a * b} pairs, and {_f('A')} has {a} members. How many members does {_f('B')} have?"
        return _length(ask, b, _without((a * b - a, a + b, a, b + 1), b), f"{_f(f'{a} {DOT} {b} = {a * b}')}.")
    n = rng.int(3, 9)
    right = n * (n - 1) // 2
    ask = f"How many pairs {_f('(a, b)')} with {_f('a < b')} are there in {_f(f'{chr(92)}{{1, 2, {chr(92)}ldots, {n}{chr(92)}}} {chr(92)}times {chr(92)}{{1, 2, {chr(92)}ldots, {n}{chr(92)}}}')}?"
    return _length(ask, right, _without((n * n, n * (n - 1), n * (n + 1) // 2, 2 * n), right), f"There are {n * n} pairs. {n} of them have equal parts, and the other {n * n - n} are split in half.")


def _set_functions(rng: Rng) -> Made:
    a, b = rng.pick(((2, 3), (3, 2), (2, 4), (4, 2), (3, 4), (4, 3), (2, 5), (5, 2), (3, 5), (5, 3), (2, 6), (6, 2), (3, 3), (2, 7)))
    right = b ** a
    ask = f"How many functions are there from a set with {a} members to a set with {b} members?"
    return _length(ask, right, _without((a ** b, a * b, a + b, 2 ** (a * b), right - 1), right), f"Each of the {a} members has {b} choices for its arrow: {_f(f'{b}^{a} = {right}')}.")


def _pairs_tex(pairs: Iterable) -> str:
    return _set_tex(f"({a}, {b})" for a, b in pairs)


def _set_arrows(rng: Rng) -> Made:
    goals = "abc"
    good = [(k, rng.pick(goals)) for k in (1, 2, 3)]
    gone = rng.int(0, 2)
    twice = lambda pairs, at: sorted([*pairs, (at, rng.pick([g for g in goals if (at, g) not in pairs]))])  # noqa: E731
    wrong = [good[:gone] + good[gone + 1:], twice(good, rng.int(1, 3))]
    other = [(k, rng.pick(goals)) for k in (1, 2, 3)]
    wrong.append(twice([p for p in other if p[0] != 1 + gone], 1 + (gone + 1) % 3))
    return {"prompt": f"Which one is a function from {_f(_set_tex((1, 2, 3)))} to {_f(_set_tex(goals))}?", "right": _f(_pairs_tex(good)), "wrong": [_f(_pairs_tex(w)) for w in wrong], "why": "Each of 1, 2 and 3 needs exactly one pair. Not zero, and not two."}


def _set_kind(rng: Rng) -> Made:
    kind = rng.int(0, 3)
    if kind == 0:
        goals, ends = "abc", rng.shuffled("abc")
    elif kind == 1:
        goals = "abcd"
        ends = rng.shuffled("abcd")[:3]
    elif kind == 2:
        goals = "ab"
        ends = rng.pick(("aab", "aba", "baa", "abb", "bab", "bba"))
    else:
        goals = "abc"
        ends = rng.pick(("aab", "aca", "baa", "abb", "ccb", "bcc"))
    words = ("injective and surjective", "injective, but not surjective", "surjective, but not injective", "neither injective nor surjective")
    why = ("Each goal is hit exactly once, so it's bijective.", "No goal is hit twice, but one is missed.", "Each goal is hit, but one of them twice.", "One goal is hit twice, and another one is missed.")[kind]
    ask = f"What is the function {_f(_pairs_tex(zip((1, 2, 3), ends)))} from {_f(_set_tex((1, 2, 3)))} to {_f(_set_tex(goals))}?"
    return {"prompt": ask, "right": words[kind], "wrong": [w for w in words if w != words[kind]], "why": why}


def _set_image(rng: Rng) -> Made:
    low = -rng.int(1, 3)
    start = list(range(low, rng.int(1, 3) + 1))
    a, b = rng.pick((1, 1, 2, -1)), rng.int(-3, 5)
    rule = lambda x: a * x * x + b  # noqa: E731
    ask = f"What is the image of {_f(f'f(x) = {_poly(a, 0, b)}')} with the domain {_f(_set_tex(start))}?"
    wrong = [[a * x + b for x in start], [rule(x) for x in start if x > 0], [rule(x) for x in start if x], [-a * x * x + b for x in start]]
    return _set_of(ask, [rule(x) for x in start], wrong, f"Work out all the values. {_f(-1)} and {_f(1)} give the same one, and it counts once.")


def _set_round(rng: Rng) -> Made:
    kind = rng.int(0, 2)
    if kind == 2:
        size, full = rng.int(4, 12), rng.int(3, 9)
        n = size * full + rng.int(1, size - 1)
        return _length(f"{n} guests sit at tables for {size}. How many tables do you need?", full + 1, _without((full, full + 2, size, n - size * full), full + 1), f"{_f(f'{full} {DOT} {size} = {size * full}')} isn't enough for everybody, so round up.")
    whole, tenth = rng.int(-6, 6), rng.int(1, 9)
    shown = f"{'-' if 10 * whole + tenth < 0 else ''}{abs(10 * whole + tenth) // 10}.{abs(10 * whole + tenth) % 10}"
    right = whole + kind
    line = f"\\{'lceil' if kind else 'lfloor'} {shown} \\{'rceil' if kind else 'rfloor'}"
    return _length(f"What is {_f(line)}?", right, _without((whole + 1 - kind, -right, right - 1, right + 1), right), f"{'Up means to the right' if kind else 'Down means to the left'} on the number line, also for negative numbers.")


def _set_chain(rng: Rng) -> Made:
    a, b, c, d, x = rng.int(2, 5), _nonzero(rng, -6, 6), rng.int(2, 5), _nonzero(rng, -6, 6), rng.int(-3, 5)
    f, g = (lambda v: a * v + b), (lambda v: c * v + d)
    swap = rng.int(0, 1)
    right, other = (f(g(x)), g(f(x))) if swap else (g(f(x)), f(g(x)))
    first, second = ("g", "f") if swap else ("f", "g")
    middle = g(x) if swap else f(x)
    ask = f"{_f(f'f(x) = {_poly(a, b)}')} and {_f(f'g(x) = {_poly(c, d)}')}. What is {_f(f'({second} {chr(92)}circ {first})({x})')}?"
    return _length(ask, right, _without((other, f(x) + g(x), f(x) * g(x), middle, right + 1), right), f"The one next to the number is done first: {_f(f'{first}({x}) = {middle}')}, and then {_f(f'{second}({middle}) = {right}')}.")


def _set_steps(rng: Rng) -> Made:
    ends = rng.shuffled("abc")
    goals = [rng.pick("xyz") for _ in range(3)]
    f, g = list(zip((1, 2, 3), ends)), list(zip("abc", goals))
    if len(set(goals)) == 1:
        g[0] = ("a", "x" if goals[0] != "x" else "y")
    after = dict(g)
    right = [(k, after[v]) for k, v in f]
    straight = [(k, v) for k, (_, v) in zip((1, 2, 3), g)]
    turned = [*right[1:], right[0]]
    moved = [(k, v) for k, (_, v) in zip((1, 2, 3), turned)]
    back = [(k, right[3 - k][1]) for k in (1, 2, 3)]
    wrong = [w for i, w in enumerate((straight, moved, back)) if w != right and w not in (straight, moved, back)[:i]]
    other = [[(k, y if k == at else v) for k, v in right] for at, y in ((1, "x"), (2, "y"), (3, "z"), (1, "y"), (2, "z"), (3, "x"))]
    typed = f"{{{', '.join(f'({a}, {b})' for a, b in right)}}}"
    more = [_f(_pairs_tex(w)) for i, w in enumerate(other) if w != right and w not in wrong and w not in other[:i]]
    return {"prompt": f"{_f(f'f = {_pairs_tex(f)}')} and {_f(f'g = {_pairs_tex(g)}')}. What is {_f('g ' + chr(92) + 'circ f')}? Write down its pairs.", "right": _f(_pairs_tex(right)), "accept": [typed], "match": "math",
            "wrong": [_f(_pairs_tex(w)) for w in wrong], "more": more, "why": f"Walk on from where the first arrow ends. For example, 1 goes to {_f(f[0][1])}, and from there to {_f(right[0][1])}."}


def _set_shift(rng: Rng) -> Made:
    n = rng.pick((7, 10, 12, 24, 26))
    k, x = rng.int(2, n - 1), rng.int(0, n - 1)
    y = (x + k) % n
    if rng.int(0, 1):
        ask = f"What is {_f(f'({x} + {k}) {chr(92)}bmod {n}')}?"
        return _length(ask, y, _without((x + k, (y + 1) % n, abs(x - k), (y - 1) % n), y), f"Divide {x + k} by {n}, and take the rest.")
    ask = f"{_f(f'f(x) = (x + {k}) {chr(92)}bmod {n}')} moves the numbers from 0 to {n - 1} in a circle. What is {_f(f'f^{{-1}}({y})')}?"
    return _length(ask, x, _without(((y + k) % n, abs(y - k), y, (x + 1) % n, (x - 1) % n), x), f"Go back by {k}, and start again at the end if you fall below 0. Check it: {_f(f'({x} + {k}) {chr(92)}bmod {n} = {y}')}.")


def _transitive(pairs: Iterable) -> set:
    now = set(pairs)
    while new := {(a, d) for a, b in now for c, d in now if b == c} - now:
        now |= new
    return now


RELATION_TESTS = (
    ("reflexive", lambda r: all((x, x) in r for x in (1, 2, 3)), "Each of 1, 2 and 3 needs a pair with itself."),
    ("symmetric", lambda r: all((b, a) in r for a, b in r), "Each pair needs its mirror image."),
    ("transitive", lambda r: _transitive(r) == r, "Two pairs in a row always need the shortcut."),
    ("antisymmetric", lambda r: all(a == b or (b, a) not in r for a, b in r), "No pair of two different numbers may come with its mirror image."),
)
NINE = tuple((a, b) for a in (1, 2, 3) for b in (1, 2, 3))


def _set_property(rng: Rng) -> Made:
    name, test, why = rng.pick(RELATION_TESTS)
    good, bad = [], []
    while not good or len(bad) < 3:
        loops = [(x, x) for x in (1, 2, 3)] if rng.int(0, 1) else []
        links = [p for p in NINE if p in loops or rng.int(0, 2) == 0 and (p[0] != p[1] or not loops)]
        where = good if test(set(links)) else bad
        if 2 <= len(links) <= 5 and links not in where:
            where.append(links)
    return {"prompt": f"Which relation on {_f(_set_tex((1, 2, 3)))} is {name}?", "right": _f(_pairs_tex(good[0])), "wrong": [_f(_pairs_tex(w)) for w in bad[:3]], "why": why}


def _set_missing(rng: Rng) -> Made:
    a, b, c, d = rng.shuffled((1, 2, 3, 4))
    links = sorted(((a, b), (b, c), (d, c)))
    right = (a, c)
    wrong = [(c, a), (a, d), (b, d), (b, a)]
    ask = f"Which pair do you have to add to make {_f(_pairs_tex(links))} transitive?"
    typed = f"({a}, {c})"
    return {"prompt": ask, "right": _f(typed), "accept": [typed], "match": "math", "wrong": [_f(f"({x}, {y})") for x, y in wrong if (x, y) != right],
            "why": f"{_f(f'({a}, {b})')} and {_f(f'({b}, {c})')} are two steps in a row, so you need the shortcut. No other two pairs follow each other."}


def _set_class(rng: Rng) -> Made:
    m, n = rng.int(3, 7), rng.int(18, 30)
    a = rng.int(1, m - 1) + m * rng.int(0, 1)
    rest = a % m
    right = range(rest, n + 1, m)
    wrong = [range(m, n + 1, m), range(rest, n + 1, rest) if rest > 2 else range(rest + 1, n + 1, m), range(rest + m, n + 1, m), range((rest + 1) % m or m, n + 1, m)]
    return _set_of(f"Which whole numbers from 1 to {n} are congruent to {a} modulo {m}?", right, wrong, f"They all leave the rest {rest} when you divide by {m}. So start at {rest}, and go on in steps of {m}.")


def _set_congruent(rng: Rng) -> Made:
    m, a = rng.int(3, 12), rng.int(10, 40)
    good = a + m * rng.pick((-2, -1, 1, 2, 3))
    wrong = [good + d for d in rng.shuffled([d for d in range(-m + 1, m) if d % m])[:3]]
    line = lambda b: _f(f"{a} \\equiv {b} \\pmod{{{m}}}")  # noqa: E731
    return {"prompt": "Which one is true?", "right": line(good), "wrong": [line(w) for w in wrong], "why": f"The difference has to be divisible by {m}: {_f(f'{max(a, good)} - {_signed(min(a, good))} = {abs(a - good)}')}."}


WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def _set_weekday(rng: Rng) -> Made:
    start, n = rng.int(0, 6), rng.int(20, 200)
    right = (start + n) % 7
    others = rng.shuffled([d for d in range(7) if d != right])[:3]
    return {"prompt": f"Today is {WEEKDAYS[start]}. Which day of the week is it in {n} days?", "right": WEEKDAYS[right], "accept": [WEEKDAYS[right], WEEKDAYS[right][:3]], "wrong": [WEEKDAYS[d] for d in others],
            "why": f"Only the rest after dividing by 7 counts: {_f(f'{n} = {n // 7} {DOT} 7 + {n % 7}')}. So go on by {n % 7} day{'' if n % 7 == 1 else 's'}."}


def _set_classes(rng: Rng) -> Made:
    kind, n = rng.int(0, 2), rng.int(4, 12)
    if kind == 0:
        ask = f"On the whole numbers from {_f(-n)} to {_f(n)}, two numbers count as the same if they have the same square. How many classes are there?"
        return _length(ask, n + 1, _without((n, 2 * n + 1, 2 * n, n + 2), n + 1), f"0 is alone, and each of the numbers from 1 to {n} shares a class with its opposite.")
    if kind == 1:
        ask = f"On all the whole numbers, two numbers count as the same if their difference is divisible by {n}. How many classes are there?"
        return _length(ask, n, _without((n - 1, n + 1, 2 * n, 2), n), f"There's one class for each rest: 0, 1, 2 and so on up to {n - 1}.")
    most = 10 ** rng.int(2, 5) - 1
    digits = len(str(most))
    ask = f"On the whole numbers from 1 to {most}, two numbers count as the same if they have equally many digits. How many classes are there?"
    return _length(ask, digits, _without((digits + 1, digits - 1, 9, 10), digits), f"There's one class for each number of digits, from 1 to {digits}.")


def _set_closure(rng: Rng) -> Made:
    kind, n = rng.int(0, 1), rng.int(3, 7)
    names = "abcdfgh"[:n]
    links = list(zip(names, names[1:]))
    if kind:
        n = rng.int(3, 5)
        names = "abcdf"[:n]
        links = list(zip(names, names[1:] + names[:1]))
    right = len(_transitive(links))
    why = f"You can get everywhere from everywhere, also back to the start: {_f(f'{n} {DOT} {n} = {n * n}')}." if kind else f"Each letter leads to all the later ones: {_f(' + '.join(str(k) for k in range(n - 1, 0, -1)) + f' = {right}')}."
    return _length(f"How many pairs does the transitive closure of {_f(_pairs_tex(links))} have?", right, _without((len(links), n * n - n, n * (n - 1) // 2, n * n, right + 1), right), why)


def _set_order(rng: Rng) -> Made:
    names = rng.shuffled("abcdf")
    links = [(names[i], names[j]) for i, j in rng.pick((((0, 1), (1, 3), (2, 3), (3, 4)), ((0, 2), (1, 2), (2, 3), (2, 4)), ((0, 1), (0, 2), (1, 3), (2, 4)), ((0, 3), (1, 3), (2, 4), (3, 4))))]
    fits = lambda order: all(order.index(a) < order.index(b) for a, b in links)  # noqa: E731
    wrong = []
    while len(wrong) < 3:
        order = rng.shuffled(names)
        if not fits(order) and order not in wrong:
            wrong.append(order)
    said = ", ".join(f"{_f(a)} before {_f(b)}" for a, b in sorted(links))
    row = lambda order: _f(", ".join(order))  # noqa: E731
    return {"prompt": f"These have to be done in the right order: {said}. Which order works?", "right": row(names), "wrong": [row(w) for w in wrong], "why": "Check each rule one after the other. A single broken one is enough to throw an order out."}


def _set_hasse(rng: Rng) -> Made:
    n = rng.pick((6, 8, 10, 12, 15, 16, 18, 20, 24, 27, 28, 30, 32, 42))
    divisors = [d for d in range(1, n + 1) if n % d == 0]
    below = [(a, b) for a in divisors for b in divisors if a < b and b % a == 0]
    lines = [(a, b) for a, b in below if not any((a, c) in below and (c, b) in below for c in divisors)]
    right = len(lines)
    ask = f"\"Divides\" is an order on {_f(_set_tex(divisors))}. How many lines does its Hasse diagram have?"
    return _length(ask, right, _without((len(below), len(divisors), right + 1, right - 1, len(below) + len(divisors)), right), "Draw a line only if nothing lies between the two numbers. That's when the larger one is a prime number times the smaller one.")


def _set_list(rng: Rng) -> Made:
    kind, k = rng.int(0, 2), rng.int(6, 60)
    start = f"The list {_f('0, 1, -1, 2, -2, 3, -3, ' + chr(92) + 'ldots')} has all the whole numbers. The 0 is at place 0."
    if kind == 0:
        return _length(f"{start} At which place is {_f(k)}?", 2 * k - 1, _without((2 * k, 2 * k + 1, k, 2 * k - 2), 2 * k - 1), f"The positive numbers have the odd places: 1 is at 1, 2 is at 3, and {k} is at {_f(f'2 {DOT} {k} - 1')}.")
    if kind == 1:
        return _length(f"{start} At which place is {_f(-k)}?", 2 * k, _without((2 * k - 1, 2 * k + 1, k, -2 * k), 2 * k), f"The negative numbers have the even places: {_f(-1)} is at 2, {_f(-2)} is at 4, and {_f(-k)} is at {_f(f'2 {DOT} {k}')}.")
    right = -(k // 2) if k % 2 == 0 else (k + 1) // 2
    return _length(f"{start} Which number is at place {k}?", right, _without((-right, k, right + 1, right - 1), right), f"{k} is {'even, so the number is negative' if k % 2 == 0 else 'odd, so the number is positive'}.")


def _set_diagonal(rng: Rng) -> Made:
    rows = [[rng.pick((0, 1, 2, 3, 4, 4, 5, 6, 7, 8, 9)) for _ in range(4)] for _ in range(4)]
    digits = lambda ds: "0." + "".join(map(str, ds))  # noqa: E731
    flip = lambda ds: [5 if d == 4 else 4 for d in ds]  # noqa: E731
    diagonal = [rows[i][i] for i in range(4)]
    right = flip(diagonal)
    wrong = [diagonal, flip(rows[0]), flip([r[0] for r in rows]), flip([rows[i][3 - i] for i in range(4)])]
    others = [w for w in dict.fromkeys(digits(w) for w in wrong) if w != digits(right)]
    ask = f"A list of numbers starts with {', '.join(_f(digits(r)) for r in rows[:3])} and {_f(digits(rows[3]))}. Build a new number from the diagonal: a 4 becomes a 5, and everything else becomes a 4. How does it start?"
    more = [digits(right[:i] + [9 - right[i]] + right[i + 1:]) for i in range(4)]
    return {"prompt": ask, "right": _f(digits(right)), "accept": [digits(right)], "match": "math", "wrong": [_f(w) for w in others], "more": [_f(w) for w in more if w not in others],
            "why": f"The diagonal is {', '.join(map(str, diagonal))}: the first digit of the first number, the second digit of the second one, and so on."}


COUNTABLE = ("the whole numbers", "the fractions", "the even numbers", "all the texts that can be written with 26 letters", "all pairs of whole numbers", "the prime numbers", "all the computer programs", "the multiples of 1000")
UNCOUNTABLE = ("the real numbers", "the real numbers between 0 and 1", "all the subsets of the natural numbers", "all the endless rows of 0 and 1", "the numbers that aren't fractions", "the points of a plane")


def _set_countable(rng: Rng) -> Made:
    if rng.int(0, 1):
        return {"prompt": "Which of these sets is uncountable?", "right": rng.pick(UNCOUNTABLE), "wrong": rng.shuffled(COUNTABLE)[:3], "why": "No list can hold all of them, not even an endless one. The other three fit into a list."}
    return {"prompt": "Which of these sets is countable?", "right": rng.pick(COUNTABLE), "wrong": rng.shuffled(UNCOUNTABLE)[:3], "why": "You can put them in a list so that each one comes up at some point. For the other three, no list is enough."}


def _sure(ask: str, right: int, wrong: Iterable[int], why: str) -> Made:
    """A counting question. A wrong answer that isn't above 0 is left out."""
    return _length(ask, right, [w for w in _without(wrong, right) if w > 0], why)


def _product_text(values: Iterable[int]) -> str:
    return f" {DOT} ".join(map(str, values))


def _over_text(top, bottom) -> str:
    return f"\\frac{{{top}}}{{{bottom}}}"


def _choose_text(n: int, k: int) -> str:
    return f"\\binom{{{n}}}{{{k}}}"


def _cnt_menu(rng: Rng) -> Made:
    a, b, c = rng.int(2, 6), rng.int(3, 8), rng.int(2, 5)
    right = a * b * c
    return _sure(f"A menu has {a} starters, {b} main dishes and {c} desserts. How many meals with one of each can you put together?", right,
                 [a + b + c, a * b + c, a * b, right * 2], f"One step after the other, so multiply: {_f(f'{_product_text((a, b, c))} = {right}')}.")


def _cnt_shelf(rng: Rng) -> Made:
    a, b, both = rng.int(5, 20), rng.int(4, 15), rng.int(0, 1)
    ask = f"A shelf has {a} novels and {b} comics. "
    if both:
        return _sure(ask + "You take one novel and one comic. How many ways are there?", a * b, [a + b, a * b - 1, 2 * a * b, a * (b - 1)], f"\"And\" multiplies: {_f(f'{a} {DOT} {b} = {a * b}')}.")
    return _sure(ask + "You take one book. How many ways are there?", a + b, [a * b, a + b - 1, 2 * (a + b), a], f"\"Or\" adds: {_f(f'{a} + {b} = {a + b}')}.")


def _cnt_code(rng: Rng) -> Made:
    size, n, twice = rng.int(4, 9), rng.int(3, 4), rng.int(0, 1)
    every, once = size ** n, math.perm(size, n)
    ask = f"A code has {n} places, and each one is a digit from 1 to {size}."
    if twice:
        return _sure(f"{ask} How many codes are there?", every, [once, size * n, n ** size, size ** (n - 1)], f"There are {size} choices for each place: {_f(f'{size}^{n} = {every}')}.")
    return _sure(f"{ask} No digit comes twice. How many codes are there?", once, [every, size * n, math.comb(size, n), once * 2], f"There's one choice less for each place: {_f(f'{_product_text(range(size, size - n, -1))} = {once}')}.")


def _cnt_roads(rng: Rng) -> Made:
    a, b, c = rng.int(2, 7), rng.int(2, 7), rng.int(1, 5)
    right = a * b + c
    return _sure(f"There are {a} roads from Ash to Birch and {b} from Birch to Cedar. There {'is 1 road' if c == 1 else f'are {c} roads'} straight from Ash to Cedar. In how many ways can you get from Ash to Cedar, without going back?", right,
                 [a + b + c, a * b * c, a * b, a * (b + c)], f"Through Birch or straight: {_f(f'{a} {DOT} {b} + {c} = {right}')}.")


def _cnt_rest(rng: Rng) -> Made:
    size, n = rng.int(4, 10), rng.int(2, 4)
    last, digit = size - 1, rng.int(0, size - 1)
    every, none = size ** n, (size - 1) ** n
    return _sure(f"A code has {n} places, and each one is a digit from 0 to {last}. How many codes have at least one {digit}?", every - none,
                 [none, n * size ** (n - 1), n * (size - 1) ** (n - 1), every - none - 1], f"Take the codes without it away from all of them: {_f(f'{size}^{n} - {size - 1}^{n} = {every} - {none}')}.")


def _cnt_apart(rng: Rng) -> Made:
    n = rng.int(4, 7)
    every, beside = math.factorial(n), 2 * math.factorial(n - 1)
    return _sure(f"{n} people stand in a row, and two of them don't want to stand side by side. In how many ways can they stand?", every - beside,
                 [every, beside, every - beside // 2, every - 2], f"Glue the two together to count the bad rows: {_f(f'{n}! - 2 {DOT} {n - 1}! = {every} - {beside}')}.")


def _cnt_order(rng: Rng) -> Made:
    n = rng.int(3, 8)
    right = math.factorial(n)
    thing = rng.pick(("songs", "books", "photos", "flags", "cards"))
    return _sure(f"In how many orders can you put {n} different {thing}?", right, [n * n, n * (n + 1) // 2, right // n, 2 ** n], f"{_f(f'{n}! = {_product_text(range(n, 0, -1))} = {right}')}.")


def _cnt_podium(rng: Rng) -> Made:
    n, k = rng.int(6, 12), rng.int(2, 3)
    right = math.perm(n, k)
    jobs = "a chair and a deputy" if k == 2 else "a chair, a deputy and a treasurer"
    return _sure(f"A club with {n} members needs {jobs}, all of them different people. How many ways are there?", right, [n ** k, math.comb(n, k), n * k, right // (n - k + 1)],
                 f"There's one choice less for each job: {_f(f'{_product_text(range(n, n - k, -1))} = {right}')}.")


def _cnt_glue(rng: Rng) -> Made:
    a, b = rng.int(2, 4), rng.int(2, 4)
    right = math.factorial(a) * math.factorial(b + 1)
    return _sure(f"{a} cats and {b} dogs stand in a row, and all the cats stand together. How many ways are there?", right,
                 [math.factorial(a + b), math.factorial(a) * math.factorial(b), math.factorial(b + 1), 2 * right], f"The cats are one block with {_f(f'{a}!')} orders inside, and with the dogs there are {b + 1} things in a row: {_f(f'{a}! {DOT} {b + 1}! = {right}')}.")


def _cnt_gaps(rng: Rng) -> Made:
    b = rng.int(2, 5)
    a = rng.int(2, min(3, b + 1))
    dogs, gaps = math.factorial(b), math.perm(b + 1, a)
    return _sure(f"{a} cats and {b} dogs stand in a row, and no two cats stand side by side. How many ways are there?", dogs * gaps,
                 [math.factorial(a + b), dogs * math.comb(b + 1, a), dogs * math.factorial(a), math.factorial(a + b) - math.factorial(a) * math.factorial(b + 1)],
                 f"The dogs have {_f(f'{b}! = {dogs}')} orders and make {b + 1} gaps. The cats choose gaps: {_f(f'{_product_text(range(b + 1, b + 1 - a, -1))} = {gaps}')}. Multiply.")


COUNT_WORDS = ("BOOK", "KAYAK", "BANANA", "PEPPER", "COFFEE", "LETTER", "CHEESE", "TATTOO", "BALLOON", "SUCCESS", "BUBBLE", "PUZZLE", "TOMATO", "COCOA", "RADAR", "EERIE", "MUMMY", "BAMBOO", "POPPY", "APPLE", "ROTOR", "CANAL", "HAMMER", "KITTEN")


def _cnt_word(rng: Rng) -> Made:
    word = rng.pick(COUNT_WORDS)
    n = len(word)
    sizes = [word.count(c) for c in dict.fromkeys(word) if word.count(c) > 1]
    below = math.prod(map(math.factorial, sizes))
    right = math.factorial(n) // below
    over = _over_text(f"{n}!", f" {DOT} ".join(f"{k}!" for k in sizes))
    return _sure(f"How many different words can you make from the letters of {word}? They don't have to mean anything.", right,
                 [math.factorial(n), math.factorial(n) // sum(sizes), right * 2, right // 2, math.factorial(len(set(word)))], f"Divide by the orders of the equal letters: {_f(f'{over} = {right}')}.")


def _cnt_round(rng: Rng) -> Made:
    ring, n = rng.int(0, 1), rng.int(4, 8)
    seats = math.factorial(n - 1)
    over = _over_text(f"{n}!", f"{n} {DOT} 2" if ring else n)
    if ring:
        return _sure(f"{n} different beads are on a ring, and you can turn the ring over. How many different rings are there?", seats // 2, [seats, math.factorial(n), math.factorial(n) // 2, seats // 4],
                     f"Turning gives {n} equal ones and the mirror doubles that: {_f(f'{over} = {seats // 2}')}.")
    return _sure(f"{n} people sit down at a round table. Only who sits next to whom on which side counts. How many ways are there?", seats, [math.factorial(n), seats // 2, n * n, math.factorial(n - 2)],
                 f"All {n} turns of the table are the same: {_f(f'{over} = {n - 1}! = {seats}')}.")


def _cnt_partners(rng: Rng) -> Made:
    n = rng.int(2, 5)
    odd = list(range(2 * n - 1, 0, -2))
    right = math.prod(odd)
    return _sure(f"In how many ways can you split {2 * n} people into {n} pairs?", right, [math.comb(2 * n, 2), math.factorial(2 * n) // 2 ** n, math.factorial(n), right * 2, right + n],
                 f"The first one has {2 * n - 1} possible partners, the next one that's left has two less, and so on: {_f(f'{_product_text(odd)} = {right}')}.")


def _cnt_team(rng: Rng) -> Made:
    n = rng.int(5, 12)
    k = rng.int(2, min(4, n - 2))
    right = math.comb(n, k)
    over = _over_text(_product_text(range(n, n - k, -1)), _product_text(range(k, 0, -1)))
    return _sure(f"How many teams of {k} can you choose from {n} people?", right, [math.perm(n, k), n * k, math.comb(n, k - 1), math.comb(n - 1, k)],
                 f"{_f(f'{_choose_text(n, k)} = {over} = {right}')}.")


def _cnt_ones(rng: Rng) -> Made:
    n = rng.int(5, 10)
    k = rng.int(2, n - 2)
    right = math.comb(n, k)
    return _sure(f"How many rows of {n} digits, each 0 or 1, have exactly {k} ones?", right, [2 ** n, n * k, 2 ** k, math.comb(n, k - 1), math.comb(n - 1, k)], f"Choose the places for the ones: {_f(f'{_choose_text(n, k)} = {right}')}.")


def _cnt_city(rng: Rng) -> Made:
    a, b = rng.int(3, 6), rng.int(2, 4)
    every = math.comb(a + b, b)
    ask = f"You go {a} blocks to the right and {b} blocks up, and never back."
    if rng.int(0, 1):
        return _sure(f"{ask} How many ways are there?", every, [a * b, 2 ** (a + b), math.comb(a + b, b - 1), every - 1, (a + 1) * (b + 1)], f"A way is a word with {a} R and {b} U: {_f(f'{_choose_text(a + b, b)} = {every}')}.")
    c, d = rng.int(1, a - 1), rng.int(1, b - 1)
    first, then = math.comb(c + d, d), math.comb(a + b - c - d, b - d)
    return _sure(f"{ask} You have to pass the corner that's {c} to the right and {d} up. How many ways are there?", first * then, [every, first + then, every - first * then, first * every],
                 f"To the corner and then on: {_f(f'{_choose_text(c + d, d)} {DOT} {_choose_text(a + b - c - d, b - d)} = {first} {DOT} {then} = {first * then}')}.")


def _cnt_committee(rng: Rng) -> Made:
    a, b = rng.int(4, 8), rng.int(4, 8)
    i, j = rng.int(1, 3), rng.int(1, 3)
    one, two = math.comb(a, i), math.comb(b, j)
    return _sure(f"You choose {i} of {a} women and {j} of {b} men for a team. How many teams are there?", one * two, [one + two, math.comb(a + b, i + j), math.perm(a, i) * math.perm(b, j), i * a * j * b],
                 f"Two steps, so multiply: {_f(f'{_choose_text(a, i)} {DOT} {_choose_text(b, j)} = {one} {DOT} {two} = {one * two}')}.")


def _cnt_one_teacher(rng: Rng) -> Made:
    a, b, k = rng.int(2, 5), rng.int(4, 7), rng.int(2, 3)
    every, none = math.comb(a + b, k), math.comb(b, k)
    return _sure(f"A team of {k} is chosen from {a} teachers and {b} students. How many teams have at least one teacher?", every - none, [a * math.comb(a + b - 1, k - 1), every, none, a * math.comb(b, k - 1)],
                 f"Take the teams with no teacher away: {_f(f'{_choose_text(a + b, k)} - {_choose_text(b, k)} = {every} - {none}')}.")


def _cnt_two_above(rng: Rng) -> Made:
    n = rng.int(6, 12)
    k = rng.int(1, n - 2)
    a, b = math.comb(n, k), math.comb(n, k + 1)
    return _sure(f"{_f(f'{_choose_text(n, k)} = {a}')} and {_f(f'{_choose_text(n, k + 1)} = {b}')}. What is {_f(_choose_text(n + 1, k + 1))}?", a + b, [a * b, abs(a - b), 2 * b, 2 * a, a + b + 1],
                 f"Each number in the triangle is the sum of the two above it: {_f(f'{a} + {b} = {a + b}')}.")


def _cnt_front(rng: Rng) -> Made:
    c, n = rng.int(1, 4), rng.int(4, 7)
    k = rng.int(1, n - 1)
    ways = math.comb(n, k)
    right = ways * c ** (n - k)
    return _sure(f"Which number stands in front of {_f('x' if k == 1 else f'x^{k}')} in {_f(f'(x + {c})^{n}')}?", right, [ways, ways * c, ways * c ** k, c ** (n - k), right + ways],
                 f"Take the x from {k} of the {n} brackets, and the {c} from the others: {_f(f'{_choose_text(n, k)} {DOT} {c}^{n - k} = {right}')}.")


def _cnt_shakes(rng: Rng) -> Made:
    n, each = rng.int(5, 14), rng.int(2, 4)
    if n * each % 2:
        n += 1
    right = n * each // 2
    return _sure(f"At a party with {n} people, each one shook exactly {each} hands. How many handshakes were there?", right, [n * each, math.comb(n, 2), n * each - 1, n + each], f"The sum {_f(f'{n} {DOT} {each} = {n * each}')} counts each handshake twice.")


def _cnt_scoops(rng: Rng) -> Made:
    kinds, k = rng.int(3, 7), rng.int(2, 6)
    right = math.comb(kinds + k - 1, k)
    return _sure(f"A shop has {kinds} kinds of donuts. How many different boxes of {k} are there, if you may take a kind several times?", right, [kinds ** k, math.comb(kinds + k, k), kinds * k, k ** kinds, right + 1],
                 f"{k} stars and {kinds - 1} bars: {_f(f'{_choose_text(kinds + k - 1, k)} = {right}')}.")


def _cnt_equation(rng: Rng) -> Made:
    letters, least = rng.int(3, 4), rng.int(0, 1)
    n = rng.int(5, 12)
    left = n - least * letters
    right = math.comb(left + letters - 1, letters - 1)
    other = math.comb(n + letters - 1, letters - 1) if least else math.comb(n - 1, letters - 1)
    why = f"{left} stars and {letters - 1} bars: {_f(f'{_choose_text(left + letters - 1, letters - 1)} = {right}')}."
    names = " + ".join("xyzw"[:letters])
    return _sure(f"How many solutions with whole numbers from {least} up does {_f(f'{names} = {n}')} have?", right,
                 [other, letters ** n if n < 6 else n * letters, math.comb(n, letters), right + letters], f"First give 1 to each letter. Then {why}" if least else why)


def _cnt_socks(rng: Rng) -> Made:
    colors, same = rng.int(3, 8), rng.int(2, 4)
    right = colors * (same - 1) + 1
    return _sure(f"A drawer has many socks in {colors} colors. How many do you have to take without looking to be sure of {same} with the same color?", right, [colors * same, right - 1, colors + same, same, colors + 1],
                 f"In the worst case, you have {same - 1} of each color, and that's {colors * (same - 1)}. The next one decides it.")


def _cnt_fullest(rng: Rng) -> Made:
    holes, things = rng.int(3, 12), rng.int(20, 100)
    right = -(-things // holes)
    return _sure(f"{things} letters go into {holes} boxes. How many letters does the fullest box have at least?", right, [things // holes, right + 1, right - 1, things - holes, holes],
                 f"With at most {right - 1} in each box, there would be room for only {holes * (right - 1)}.")


WRONG_HATS = (1, 0, 1, 2, 9, 44, 265, 1854)


def _cnt_hats(rng: Rng) -> Made:
    n = rng.int(4, 7)
    k = rng.int(0, 2)
    ways, rest = math.comb(n, k), WRONG_HATS[n - k]
    right = ways * rest
    words = ("nobody gets", "exactly one person gets", "exactly two people get")[k]
    why = f"There are {_f(f'D_{n} = {rest}')} such orders." if k == 0 else f"Choose who is right in {ways} ways, and all the others are wrong: {_f(f'{ways} {DOT} D_{n - k} = {ways} {DOT} {rest} = {right}')}."
    return _sure(f"{n} people take their hats back without looking. In how many ways does it happen that {words} the right hat?", right, [math.factorial(n) - right, ways * math.factorial(n - k), WRONG_HATS[n - 1], math.factorial(n - 1), rest], why)


def _onto_count(n: int, k: int) -> int:
    return sum((-1) ** j * math.comb(k, j) * (k - j) ** n for j in range(k + 1))


def _cnt_nobody_empty(rng: Rng) -> Made:
    k = rng.int(2, 4)
    n = rng.int(k + 1, 6)
    right = _onto_count(n, k)
    return _sure(f"{n} different toys go to {k} children, and each child gets at least one. How many ways are there?", right, [k ** n, right // math.factorial(k), k ** n - k, math.perm(n, k), n ** k],
                 f"Take away the ways that miss one child, and put back what you took away twice. It's {_f(str(right))} of the {_f(f'{k}^{n} = {k ** n}')} ways.")


def _cnt_groups(rng: Rng) -> Made:
    n, k = rng.int(4, 8), rng.int(2, 4)
    if k >= n:
        k = n - 1
    joins, alone = (_onto_count(n - 1, j) // math.factorial(j) for j in (k, k - 1))
    right = k * joins + alone
    return _sure(f"{n - 1} people can split into {k - 1} group{'' if k == 2 else 's'} in {alone} way{'' if alone == 1 else 's'}, and into {k} groups in {joins} way{'' if joins == 1 else 's'}. In how many ways can {n} people split into {k} groups?", right,
                 [joins + alone, k * (joins + alone), joins + k * alone, k * joins], f"The last person is alone, or joins one of the {k} groups: {_f(f'{alone} + {k} {DOT} {joins} = {right}')}.")


def _split_count(n: int, k: int) -> int:
    """Ways to write n as a sum of k parts, in any order."""
    if n <= 0 or k <= 0:
        return int(n == k == 0)
    return _split_count(n - 1, k - 1) + _split_count(n - k, k)


def _cnt_sums(rng: Rng) -> Made:
    kind, n = rng.int(0, 2), rng.int(5, 9)
    unordered = sum(_split_count(n, k) for k in range(1, n + 1))
    if kind == 0:
        right = 2 ** (n - 1)
        return _sure(f"In how many ways can you write {n} as a sum of whole numbers from 1 up, if the order counts? The number alone counts, too.", right, [unordered, 2 ** n, right - 1, n * n], f"There are {n - 1} gaps between {n} ones, and each one gets a plus or not: {_f(f'2^{{{n - 1}}} = {right}')}.")
    if kind == 1:
        k = rng.int(2, 4)
        right = math.comb(n - 1, k - 1)
        return _sure(f"In how many ways can you write {n} as a sum of {k} whole numbers from 1 up, if the order counts?", right, [_split_count(n, k), math.comb(n, k), 2 ** (n - 1), math.comb(n + k - 1, k - 1)], f"Choose {k - 1} of the {n - 1} gaps for a plus: {_f(f'{_choose_text(n - 1, k - 1)} = {right}')}.")
    k = rng.int(2, 3)
    right = _split_count(n, k)
    return _sure(f"In how many ways can you write {n} as a sum of {k} whole numbers from 1 up, if the order doesn't count?", right, [math.comb(n - 1, k - 1), unordered, right + 1, right + 2], "Write the largest part first, and go through them one by one.")


def _cnt_follow(rng: Rng) -> Made:
    p, q = rng.int(1, 3), rng.int(1, 3)
    values = [rng.int(0, 3), rng.int(1, 4)]
    while len(values) < 6:
        values.append(p * values[-1] + q * values[-2])
    rule = f"a_n = {p if p > 1 else ''}a_{{n-1}} + {q if q > 1 else ''}a_{{n-2}}"
    last = rng.int(4, 5)
    return _sure(f"{_f(rule)} with {_f(f'a_0 = {values[0]}')} and {_f(f'a_1 = {values[1]}')}. What is {_f(f'a_{last}')}?", values[last], [values[last - 1], values[last] + 1, p * values[last - 2] + q * values[last - 1], values[last - 1] + values[last - 2], values[last] + p],
                 f"Step by step: {', '.join(map(str, values[:last + 1]))}.")


def _cnt_stairs(rng: Rng) -> Made:
    steps = rng.pick(((1, 2), (1, 3), (1, 2, 3), (2, 3), (1, 4)))
    n = rng.int(5, 9)
    ways = [1]
    for i in range(1, n + 1):
        ways.append(sum(ways[i - s] for s in steps if s <= i))
    words = " or ".join(map(str, steps)) if len(steps) == 2 else "1, 2 or 3"
    return _sure(f"You go up {n} stairs. With each step, you take {words} of them. How many ways are there?", ways[n], [ways[n - 1], ways[n] + 1, 2 ** (n - 1), n, ways[n] + ways[n - 1]],
                 f"Look at the last step: the ways to stair n are the sum of the ways {' and '.join(str(s) for s in steps)} stairs before. That gives {', '.join(map(str, ways[1:]))}.")


def _cnt_formula(rng: Rng) -> Made:
    r = rng.int(2, 6)
    s = rng.int(1, r - 1)
    a, b = rng.int(1, 3), rng.int(1, 3)
    first, second = a + b, a * r + b * s

    def shown(a: int, b: int, r: int, s: int) -> str:
        part = lambda c, x: str(c) if x == 1 else f"{'' if c == 1 else f'{c} {DOT} '}{x}^n"  # noqa: E731
        return f"{part(a, r)} + {part(b, s)}"
    right = shown(a, b, r, s)
    wrong = [w for w in dict.fromkeys((shown(b, a, r, s), shown(a, b, r + 1, s), shown(a + 1, b, r, s), shown(a, b + 1, r, s))) if w != right]
    p, q = r + s, r * s
    return {"prompt": f"{_f(f'a_n = {p}a_{{n-1}} - {q}a_{{n-2}}')} with {_f(f'a_0 = {first}')} and {_f(f'a_1 = {second}')}. What's the formula for {_f('a_n')}?", "right": _f(right), "accept": [right.replace(DOT, "*")], "match": "math",
            "wrong": [_f(w) for w in wrong[:3]], "why": f"{_f(f'x^2 = {p}x - {q}')} has the solutions {r} and {s}. The start gives the numbers in front."}


def _cnt_growth(rng: Rng) -> Made:
    r = rng.int(2, 9)
    s = rng.pick([v for v in range(-r + 1, r) if v])
    p, q = r + s, -r * s
    rule = f"{'' if p == 1 else p}a_{{n-1}} {'-' if q < 0 else '+'} {'' if abs(q) == 1 else abs(q)}a_{{n-2}}"
    return _sure(f"What is the largest solution of the characteristic equation of {_f(f'a_n = {rule}')}?", r, [abs(s), r + 1, p, abs(q), r + 2], f"The solutions are {_f(str(r))} and {_f(str(s))}, because their sum is {_f(str(p))} and their product is {_f(str(r * s))}.")


def _cnt_coins(rng: Rng) -> Made:
    coins = rng.pick(((1, 2), (1, 2, 5), (1, 5, 10), (2, 5), (1, 3), (1, 2, 3), (2, 3), (1, 5), (1, 2, 4)))
    amount = rng.int(6, 20)
    ways = [1] + [0] * amount
    for coin in coins:
        for i in range(coin, amount + 1):
            ways[i] += ways[i - coin]
    right = ways[amount]
    names = ", ".join(map(str, coins[:-1])) + f" and {coins[-1]}"
    return _sure(f"In how many ways can you pay {amount} with coins of {names}? The order doesn't count.", right, [right + 1, right - 1, amount // coins[-1], right * 2, amount],
                 f"Go through the number of coins of {coins[-1]}, and count what's possible for the rest.")


def _cnt_bowl(rng: Rng) -> Made:
    a, b = rng.int(2, 5), rng.int(2, 5)
    k = rng.int(2, a + b - 1)
    right = sum(1 for i in range(a + 1) if 0 <= k - i <= b)
    bracket = lambda m: "(1 + x" + "".join(f" + x^{i}" for i in range(2, m + 1)) + ")"  # noqa: E731
    return _sure(f"Which number stands in front of {_f(f'x^{k}')} in {_f(bracket(a) + bracket(b))}?", right, [k, k + 1, right + 1, right - 1, a * b],
                 f"Count the ways to reach the exponent {k} with one power from each bracket.")


CATALAN = (1, 1, 2, 5, 14, 42, 132, 429)


def _cnt_match(rng: Rng) -> Made:
    n, kind = rng.int(2, 6), rng.int(0, 2)
    right = CATALAN[n]
    ask = (f"In how many ways can you write {n} pairs of brackets so that they match?", f"In how many ways can you cut a polygon with {n + 2} corners into triangles, without cuts that cross?",
           f"In how many ways can you put brackets into a product of {n + 1} factors, without changing their order?")[kind]
    return _sure(ask, right, [CATALAN[n - 1], math.comb(2 * n, n), CATALAN[n + 1], 2 ** n, right + n], f"It's the Catalan number {_f(f'C_{n} = {_over_text(1, n + 1)}{_choose_text(2 * n, n)} = {right}')}.")


RINGS = {
    4: ("-1.2, 1.2", "1.2, 1.2", "1.2, -1.2", "-1.2, -1.2"),
    5: ("0, 1.6", "1.52, 0.49", "0.94, -1.29", "-0.94, -1.29", "-1.52, 0.49"),
    6: ("0, 1.6", "1.39, 0.8", "1.39, -0.8", "0, -1.6", "-1.39, -0.8", "-1.39, 0.8"),
    7: ("0, 1.6", "1.25, 1", "1.56, -0.36", "0.69, -1.44", "-0.69, -1.44", "-1.56, -0.36", "-1.25, 1"),
}
_MAP = ("-3, 0", "-1.2, 1.3", "-1.2, -1.3", "1.2, 1.3", "1.2, -1.3", "3, 0")
_ROADS = ((0, 1, "-2.24, 0.85"), (0, 2, "-2.24, -0.85"), (1, 2, "-1.44, 0"), (1, 3, "0, 1.54"), (2, 3, "0.35, -0.05"), (2, 4, "0, -1.54"), (3, 4, "1.44, 0"), (3, 5, "2.24, 0.85"), (4, 5, "2.24, -0.85"))
Edge = tuple[int, int]


def _drawing(spots: Iterable[str], lines: list[str], alt: str, wide: str = "-2.3..2.3") -> str:
    dots = [f'point ({spot}) "{"abcdefg"[i]}"' for i, spot in enumerate(spots)]
    return "\n".join([f"alt: {alt}", "grid: none", f"x: {wide}", "y: -2.1..2.1", *lines, *dots])


def _pair_text(line: tuple) -> str:
    a, b, *size = line
    return f"({', '.join(['abcdefg'[a], 'abcdefg'[b], *map(str, size)])})"


class _Picture:
    """A network with its drawing: ``n`` dots on a ring, with these lines."""

    def __init__(self, n: int, lines: Iterable[Edge]) -> None:
        self.lines = sorted(lines)
        self.net = Net([*"abcdefg"[:n]], [(a, b, 1) for a, b in self.lines])
        self.text = f"A network has the dots a to {'abcdefg'[n - 1]} and the lines {', '.join(map(_pair_text, self.lines))}."
        self.graph = _drawing(RINGS[n], [f"segment ({RINGS[n][a]}) ({RINGS[n][b]})" for a, b in self.lines], self.text)

    def ask(self, question: str, right: int, wrong: Iterable[int], why: str) -> Made:
        return {**_sure(f"{self.text} {question}", right, wrong, why), "graph": self.graph}


def _every_pair(n: int) -> list[Edge]:
    return [(a, b) for a in range(n) for b in range(a + 1, n)]


def _some_net(rng: Rng, n: int, low: int, high: int) -> _Picture:
    return _Picture(n, rng.shuffled(_every_pair(n))[:rng.int(low, high)])


def _net_lines(rng: Rng) -> Made:
    n = rng.int(4, 7)
    degrees = sorted((len(near) for near in _some_net(rng, n, n - 1, 2 * n - 2).net.next), reverse=True)
    total = sum(degrees)
    return _sure(f"The dots of a network have the degrees {', '.join(map(str, degrees))}. How many lines does it have?", total // 2, [total, n, total // 2 + 1, total // 2 - 1], f"The sum is {total}, and it counts each line twice.")


def _net_degree(rng: Rng) -> Made:
    n = rng.int(5, 7)
    shown = _some_net(rng, n, n, 2 * n - 1)
    d = rng.int(0, n - 1)
    near = shown.net.next[d]
    why = f"The lines at {'abcdefg'[d]} go to {shown.net.few(near)}." if near else "No line ends there."
    return shown.ask(f"What is the degree of {'abcdefg'[d]}?", len(near), [len(near) + 1, len(near) - 1, len(near) + 2, len(shown.lines)], why)


def _net_regular(rng: Rng) -> Made:
    k = rng.int(3, 6)
    n = rng.int(k + 2, 14)
    if n * k % 2:
        n += 1
    return _sure(f"In a network with {n} dots, each dot has the degree {k}. How many lines are there?", n * k // 2, [n * k, n * (n - 1) // 2, n + k, n * k // 2 - 1], f"The degrees add up to {_f(f'{n} {DOT} {k} = {n * k}')}, twice the number of lines.")


def _net_missing(rng: Rng) -> Made:
    n = rng.int(5, 12)
    most = n * (n - 1) // 2
    m = rng.int(3, most - 2)
    over = _over_text(f"{n} {DOT} {n - 1}", 2)
    return _sure(f"A network has {n} dots and {m} lines. How many lines does its complement have?", most - m, [most, m, n * n - m, most - m + n], f"There are {_f(f'{over} = {most}')} pairs of dots, and {m} of them are taken.")


def _net_family(rng: Rng) -> Made:
    kind, n, m = rng.int(0, 4), rng.int(4, 9), rng.int(2, 6)
    if kind == 4:
        n = rng.int(3, 6)
    name = (f"K_{n}", f"K_{{{m},{n}}}", f"C_{n}", f"P_{n}", f"Q_{n}")[kind]
    right = (n * (n - 1) // 2, m * n, n, n - 1, n * 2 ** (n - 1))[kind]
    why = ("Every two dots have a line.", f"Each of the {m} dots on one side is linked to all {n} on the other side.", "A ring has as many lines as dots.",
           "A path has one line less than dots.", f"There are {_f(f'2^{n}')} dots with the degree {n}, and each line is counted twice.")[kind]
    return _sure(f"How many lines does {_f(name)} have?", right, [n * n, n * (n - 1), n * (n + 1) // 2, m + n, 2 ** n, right + 1, right - 1][kind % 3:], why)


def _net_matrix(rng: Rng) -> Made:
    n, zeros = rng.int(5, 12), rng.int(0, 1)
    m = rng.int(n - 1, n * (n - 1) // 2 - 1)
    ask = f"A network has {n} dots and {m} lines. How many entries of its adjacency matrix are {'0' if zeros else '1'}?"
    if zeros:
        return _sure(ask, n * n - 2 * m, [n * n - m, 2 * m, n * (n - 1) - 2 * m, n * (n - 1) // 2 - m], f"The matrix has {_f(f'{n}^2 = {n * n}')} entries, and each line makes two of them 1.")
    return _sure(ask, 2 * m, [m, n * n - 2 * m, 2 * m + n, n * m], "Each line is in the matrix twice, once in each direction.")


def _net_walks(rng: Rng) -> Made:
    n, steps = rng.int(4, 5), rng.int(2, 3)
    shown = _some_net(rng, n, n, n + 2)
    a, b = rng.shuffled(range(n))[:2]
    right, _, _, table = net_walks(shown.net, a, b, steps)
    before = table["rows"][steps - 1][1:]
    if not right:
        return _net_walks(rng)
    why = f"After {steps - 1} step{'s' if steps > 2 else ''}, the numbers of ways to {', '.join(shown.net.names)} are {', '.join(before)}. Add up the ones next to {'abcdefg'[b]}."
    return shown.ask(f"How many walks with exactly {steps} steps go from {'abcdefg'[a]} to {'abcdefg'[b]}? A walk may come back to the same dot.", right, [right + 1, right - 1, right + 2, right * 2], why)


def _net_far(rng: Rng) -> Made:
    n = rng.int(6, 7)
    shown = _some_net(rng, n, n - 1, n + 1)
    far = dict(net_hops(shown.net, 0)[0])
    last = max(far, key=lambda d: (far[d], -d))
    if far[last] < 2:
        return _net_far(rng)
    way = net_hops(shown.net, 0, last)[0]
    return shown.ask(f"How many steps is {'abcdefg'[last]} away from a, on a way with as few steps as possible?", far[last], [far[last] + 1, far[last] - 1, far[last] + 2, n - 1], f"For example: {shown.net.way(way)}.")


def _net_parts(rng: Rng) -> Made:
    n = rng.int(6, 7)
    shown = _some_net(rng, n, 2, 5)
    parts = net_components(shown.net)[0]
    return shown.ask("How many components does it have?", len(parts), [len(parts) + 1, len(parts) - 1, n - len(shown.lines) + 1, len(shown.lines)], f"The parts: {', '.join('{' + shown.net.few(p) + '}' for p in parts)}. A dot without a line counts, too.")


def _net_bridges(rng: Rng) -> Made:
    n = rng.int(5, 7)
    shown = _some_net(rng, n, n - 1, n + 1)
    found = net_bridges(shown.net)[0]
    if not found:
        return _net_bridges(rng)
    return shown.ask("How many bridges does it have?", len(found), [len(found) + 1, len(found) - 1, len(shown.lines), len(shown.lines) - len(found)], f"The bridges: {', '.join(map(_pair_text, found))}." + (" The other lines are part of a circle." if len(found) < len(shown.lines) else ""))


def _net_least(rng: Rng) -> Made:
    n = rng.int(8, 40)
    if rng.int(0, 1):
        return _sure(f"How many lines does a connected network with {n} dots have at least?", n - 1, [n, n + 1, n // 2, n * (n - 1) // 2], "Without lines, there's one part for each dot. Each line makes at most one part less.")
    m = rng.int(2, n - 3)
    return _sure(f"A network has {n} dots and {m} lines. How many components does it have at least?", n - m, [n - m + 1, n - m - 1, 1, m], f"Without lines, there are {n} parts. Each line makes at most one part less: {_f(f'{n} - {m} = {n - m}')}.")


STROKES = ("Yes, and you end where you started", "Yes, but you end at another dot", "No, too many dots have an odd degree", "No, the lines aren't all connected")


def _net_stroke(rng: Rng) -> Made:
    kind, n = rng.int(0, 2), rng.int(5, 6)
    while True:
        shown = _some_net(rng, n, n, n + 4)
        degrees = [len(near) for near in shown.net.next]
        odd = [d for d in range(n) if degrees[d] % 2]
        if min(degrees) and len(net_components(shown.net)[0]) == 1 and min(len(odd), 3) == (0, 2, 3)[kind]:
            break
    why = f"All the degrees are even: {', '.join(map(str, degrees))}." if not odd else f"The dots with an odd degree are {shown.net.few(odd)}. {'They have to be the start and the end' if kind == 1 else 'Only two are allowed'}."
    return {"prompt": f"{shown.text} Can you draw it in one stroke, with every line exactly once?", "right": STROKES[kind], "wrong": [s for s in STROKES if s != STROKES[kind]], "why": why, "graph": shown.graph}


def _net_repair(rng: Rng) -> Made:
    odd, even = 2 * rng.int(2, 6), rng.int(1, 9)
    back = rng.int(0, 1)
    right = odd // 2 - (0 if back else 1)
    end = "comes back to its start" if back else "starts and ends anywhere"
    ask = f"A connected network has {odd} dots with an odd degree and {even} with an even one. How many lines do you have to add at least, so that there's a walk over every line exactly once that {end}? Two dots may get more than one line."
    return _sure(ask, right, [odd, odd // 2, odd // 2 - 1, odd - 2, odd // 2 + 1], f"Each new line repairs two odd dots. {'None may be left' if back else 'Two may be left, the start and the end'}.")


def _net_trips(rng: Rng) -> Made:
    n = rng.int(4, 9)
    right = math.factorial(n - 1) // 2
    return _sure(f"There's a road between every two of {n} towns. How many different round trips go through every town once? The start and the direction don't matter.", right, [2 * right, math.factorial(n), math.factorial(n) // 2, n * (n - 1) // 2], f"There are {_f(f'{n - 1}! = {2 * right}')} orders after the first town, and each trip was counted in both directions.")


def _net_tree(rng: Rng) -> Made:
    kind, n = rng.int(0, 3), rng.int(6, 60)
    if kind == 0:
        return _sure(f"How many lines does a tree with {n} dots have?", n - 1, [n, n + 1, n // 2, 2 * n - 2], "A tree always has one line less than dots.")
    if kind == 1:
        return _sure(f"What do all the degrees of a tree with {n} dots add up to?", 2 * n - 2, [n - 1, 2 * n, n, 2 * n - 1], f"It has {n - 1} lines, and each one counts for two dots.")
    if kind == 2:
        return _sure(f"In a knockout tournament, the loser of each game is out. {n} teams start. How many games are there until one team is left?", n - 1, [n, n // 2, n + 1, 2 * n], f"{n - 1} teams have to lose, and each game has one loser.")
    parts = rng.int(2, 5)
    return _sure(f"A network has {n} dots, no circle and {parts} components. How many lines does it have?", n - parts, [n - 1, n - parts + 1, n + parts, n - parts - 1], "Each component is a tree, with one line less than dots.")


def _net_leaves(rng: Rng) -> Made:
    inner = sorted((rng.int(2, 5) for _ in range(rng.int(2, 5))), reverse=True)
    right = 2 + sum(d - 2 for d in inner)
    n = len(inner) + right
    ask = f"In a tree, the dots that aren't leaves have the degrees {', '.join(map(str, inner))}. How many leaves does it have?"
    return _sure(ask, right, [right - 1, right + 1, right - 2, sum(inner)], f"With {right} leaves, there are {n} dots and {n - 1} lines, and the degrees add up to {_f(f'{sum(inner)} + {right} = {2 * n - 2}')}, twice as many.")


def _net_cayley(rng: Rng) -> Made:
    n = rng.int(3, 7)
    right = n ** (n - 2)
    return _sure(f"How many spanning trees does {_f(f'K_{n}')} have?", right, [n ** (n - 1), math.factorial(n - 1), n * (n - 1) // 2, 2 ** n, right + n], f"Cayley's formula: {_f(f'{n}^{n - 2} = {right}')}." if n > 3 else "Leave out any one of the three lines.")


def _map_net(rng: Rng) -> tuple[Net, str, str]:
    """Six towns, and roads with lengths that are all different."""
    sizes = rng.shuffled(range(1, 13))[:9]
    lines = [(a, b, size) for (a, b, _), size in zip(_ROADS, sizes)]
    text = f"The roads between six towns, each one with its length: {', '.join(map(_pair_text, lines))}."
    drawn = [f"segment ({_MAP[a]}) ({_MAP[b]})" for a, b, _ in _ROADS] + [f'text ({spot}) "{size}"' for (_, _, spot), size in zip(_ROADS, sizes)]
    return Net([*"abcdef"], lines), text, _drawing(_MAP, drawn, text, "-3.6..3.6")


def _net_cheapest(rng: Rng) -> Made:
    net, text, graph = _map_net(rng)
    taken = net_spantree(net)[0]
    sizes = sorted(net.weight[line] for line in taken)
    right = sum(sizes)
    every = sorted(w for *_, w in net.lines)
    added = " + ".join(map(str, sizes))
    wrong = [sum(every[:5]), right + 1, right + 2, right - 1, sum(every)]
    return {**_sure(f"{text} Choose roads that connect all the towns, with the smallest sum. What's the sum?", right, wrong, f"Take the shortest roads first, and leave out what closes a circle: {_f(f'{added} = {right}')}."), "graph": graph}


def _net_route(rng: Rng) -> Made:
    net, text, graph = _map_net(rng)
    way = net_route(net, 0, 5)[0]
    sizes = [net.weight[line] for line in zip(way, way[1:])]
    right = sum(sizes)
    added = " + ".join(map(str, sizes))
    fewest = net_hops(net, 0, 5)[0]
    simple = sum(net.weight[line] for line in zip(fewest, fewest[1:]))
    return {**_sure(f"{text} How long is the shortest way from a to f?", right, [simple, right + 1, right + 2, right - 1, right + 3], f"It's {net.way(way)}, with {_f(f'{added} = {right}')}."), "graph": graph}


_PIPES = ((0, 1, "-2.24, 0.85", "-2.88, 0.08", "-1.32, 1.22"), (0, 2, "-2.24, -0.85", "-2.88, -0.08", "-1.32, -1.22"), (1, 2, "-1.5, 0", "-1.2, 1.15", "-1.2, -1.15"), (1, 3, "0, 1.56", "-1.05, 1.3", "1.05, 1.3"),
          (2, 3, "0.3, -0.1", "-1.1, -1.19", "1.1, 1.19"), (2, 4, "0, -1.56", "-1.05, -1.3", "1.05, -1.3"), (3, 5, "2.24, 0.85", "1.32, 1.22", "2.88, 0.08"), (4, 5, "2.24, -0.85", "1.32, -1.22", "2.88, -0.08"))


def _net_flow(rng: Rng) -> Made:
    sizes = [rng.int(1, 9) for _ in _PIPES]
    lines = [(a, b, size) for (a, b, *_), size in zip(_PIPES, sizes)]
    right, steps, _, _ = net_flow([*"abcdef"], lines, 0, 5)
    text = f"One-way pipes, each one with its limit: {', '.join(map(_pair_text, lines))}."
    drawn = [f"vector ({start}) ({end})" for *_, start, end in _PIPES] + [f'text ({spot}) "{size}"' for (_, _, spot, *_), size in zip(_PIPES, sizes)]
    first, last = sizes[0] + sizes[1], sizes[6] + sizes[7]
    why = steps[-1][0].removeprefix("Now every way is blocked. ")
    return {**_sure(f"{text} How much can flow from a to f at most?", right, [first, last, right + 1, right - 1, right + 2], why), "graph": _drawing(_MAP, drawn, text, "-3.6..3.6")}


def _net_sides(rng: Rng) -> Made:
    n = rng.int(6, 25)
    a, b = n // 2, n - n // 2
    return _sure(f"A bipartite network has {n} dots. How many lines can it have at most?", a * b, [n * (n - 1) // 2, n * n // 2, a * b - 1, (a - 1) * (b + 1), n], f"Make the teams as equal as possible: {_f(f'{a} {DOT} {b} = {a * b}')}.")


def _net_colors(rng: Rng) -> Made:
    n = rng.int(5, 6)
    shown = _some_net(rng, n, n, 2 * n)
    right, steps, _, table = net_colors(shown.net)
    rows = " and ".join("{" + dots + "}" for _, dots in table["rows"])
    reason = " ".join(said for said, _ in steps[:-1])
    return shown.ask("How many colors do you need, so that no line joins two dots of the same color?", right, [right + 1, right - 1, right + 2, n], f"This works: {rows}. {reason}")


def _net_chi(rng: Rng) -> Made:
    kind, n, m = rng.int(0, 4), rng.int(5, 15), rng.int(2, 7)
    odd = n % 2
    ask = (f"the ring {_f(f'C_{{{n}}}')}", _f(f"K_{{{n}}}"), _f(f"K_{{{m},{n}}}"), f"a tree with {n} dots", f"a wheel: the ring {_f(f'C_{{{n}}}')} and one dot in the middle that's linked to all of them")[kind]
    right = (2 + odd, n, 2, 2, 3 + odd)[kind]
    why = (f"The ring has an {'odd' if odd else 'even'} length.", "Every two dots are linked, so all colors are different.", "Give each side one color.",
           "A tree has no circles, so it's bipartite.", f"The ring needs {2 + odd}, and the middle needs one of its own.")[kind]
    return _sure(f"What's the chromatic number of {ask}?", right, [2, 3, 4, n, n - 1, m][kind % 2:], why)


def _net_pairs(rng: Rng) -> Made:
    lines = sorted(rng.shuffled([(a, b) for a in range(4) for b in range(4)])[:rng.int(5, 7)])
    names = [*"1234abcd"]
    net = Net(names, [(a, b + 4, 1) for a, b in lines])
    if not all(net.next):
        return _net_pairs(rng)
    found, _, _, _ = net_matching(net)
    pairs = [(min(p), max(p)) for p in found]
    right = len(pairs)
    text = f"Who can do which job? {', '.join(f'{names[a]} {names[b + 4]}' for a, b in lines)}."
    spots = [f"{side}, {y}" for side in ("-2", "2") for y in ("1.5", "0.5", "-0.5", "-1.5")]
    graph = "\n".join([f"alt: Four people 1 to 4 and four jobs a to d. {text}", "grid: none", "x: -2.7..2.7", "y: -2.1..2.1", *(f"segment ({spots[a]}) ({spots[b + 4]})" for a, b in lines), *(f'point ({spots[i]}) "{names[i]}"' for i in range(8))])
    why = f"For example: {', '.join(f'{names[a]} {names[b]}' for a, b in sorted(pairs))}." + ("" if right == 4 else " Some group has fewer jobs than people, so one more isn't possible.")
    return {**_sure(f"{text} Nobody gets two jobs, and no job goes to two people. How many people can get a job at the same time at most?", right, [4, 3, 2, 1, 5], why), "graph": graph}


def _net_faces(rng: Rng) -> Made:
    v, kind = rng.int(5, 20), rng.int(0, 2)
    f = rng.int(3, 2 * v - 6 if v < 8 else 12)
    e = v + f - 2
    ask = "A connected network is drawn without crossings. It has"
    line = _f(f"{v} - {e} + {f} = 2")
    if kind == 0:
        return _sure(f"{ask} {v} dots and {e} lines. How many faces are there, with the one outside?", f, [f - 1, f + 1, e - v, f + 2], f"Euler's formula: {line}.")
    if kind == 1:
        return _sure(f"{ask} {v} dots and {f} faces, with the one outside. How many lines are there?", e, [e + 2, e - 1, e + 1, v + f], f"Euler's formula: {line}.")
    return _sure(f"{ask} {e} lines and {f} faces, with the one outside. How many dots are there?", v, [v + 1, v - 1, v - 2, e - f], f"Euler's formula: {line}.")


def _net_room(rng: Rng) -> Made:
    n, sides = rng.int(5, 25), rng.int(0, 1)
    if sides:
        right = 2 * n - 4
        return _sure(f"How many lines can a **bipartite** network with {n} dots have at most, if you can draw it without crossings?", right, [3 * n - 6, 2 * n, right - 1, right + 1], f"Each face has at least 4 lines around it: {_f(f'2 {DOT} {n} - 4 = {right}')}.")
    right = 3 * n - 6
    return _sure(f"How many lines can a network with {n} dots have at most, if you can draw it without crossings?", right, [n * (n - 1) // 2, 3 * n, 2 * n - 4, right + 1], f"Each face has at least 3 lines around it: {_f(f'3 {DOT} {n} - 6 = {right}')}.")


WEEK = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
BMOD, GCD, PHI, EQUIV = "\\bmod", "\\gcd", "\\varphi", "\\equiv"
MIDDLE_PRIMES = (7, 11, 13, 17, 19, 23)


def _rest_is(ask: str, right: int, wrong: Iterable[int], why: str) -> Made:
    """A question with a whole number from 0 up as its answer."""
    return _length(ask, right, [w for w in _without(wrong, right) if w >= 0], why)


def _same_rest(a, b, n: int) -> str:
    return f"{a} \\equiv {b} \\pmod{{{n}}}"


def _primes_of(n: int) -> list[tuple[int, int]]:
    """The primes of a number, each with its exponent."""
    found, p = [], 2
    while n > 1:
        k = 0
        while n % p == 0:
            n, k = n // p, k + 1
        if k:
            found.append((p, k))
        p += 1
    return found


def _in_primes(n: int) -> str:
    return f" {DOT} ".join(str(p) if k == 1 else f"{p}^{k}" for p, k in _primes_of(n))


def _cycle(a: int, n: int) -> list[int]:
    """The rests of a, a^2, a^3 and so on, until they start again."""
    row, now = [a % n], a * a % n
    while now != row[0]:
        row.append(now)
        now = now * a % n
    return row


def _two_with_gcd(rng: Rng, low: int, high: int, most: int) -> tuple[int, int, int]:
    """Two numbers, the larger one first, neither of them a multiple of the other, and their gcd."""
    g, p, q = rng.int(low, high), rng.int(2, most), rng.int(2, most)
    if p == q or math.gcd(p, q) > 1:
        return _two_with_gcd(rng, low, high, most)
    return g * max(p, q), g * min(p, q), g


def _whl_rest(rng: Rng) -> Made:
    n, q = rng.int(6, 19), rng.int(4, 30)
    r = rng.int(0, n - 1)
    a = q * n + r
    return _rest_is(f"What rest does {a} leave when you divide it by {n}?", r, [q, n - r, r + n, a % 10, r + 2, r - 1], f"{_f(f'{a} = {q} {DOT} {n} + {r}')}")


def _whl_below(rng: Rng) -> Made:
    n, a = rng.int(4, 12), rng.int(5, 70)
    if a % n == 0:
        return _whl_below(rng)
    r = -a % n
    k = (a + r) // n
    return _rest_is(f"What's {_f(f'-{a} {BMOD} {n}')}?", r, [a % n, n + r, a // n, n], f"The rest is never negative, so go down to the next multiple: {_f(f'-{a} = -{k} {DOT} {n} + {r}')}.")


def _whl_day(rng: Rng) -> Made:
    d, days = rng.int(0, 6), rng.int(20, 400)
    r = days % 7
    names = [WEEK[(d + r + i) % 7] for i in (0, 1, 6, 2, 5)]
    why = f"The days repeat every 7, and {_f(f'{days} = {days // 7} {DOT} 7 + {r}')}. " + (f"So it's {r} day{'s' if r > 1 else ''} later in the week." if r else "So it's the same day.")
    return {"prompt": f"Today is {WEEK[d]}. Which day is it in {days} days?", "right": names[0], "wrong": names[1:], "why": why}


def _whl_digit(rng: Rng) -> Made:
    digits = [rng.int(1, 9), rng.int(0, 9), rng.int(0, 9)]
    place, s = rng.int(1, 3), sum(digits)
    if s % 9 == 0:
        return _whl_digit(rng)
    right = -s % 9
    shown = "".join(map(str, digits[:place])) + "?" + "".join(map(str, digits[place:]))
    return _rest_is(f"In {shown}, one digit is missing. Which one is it, if the number is divisible by 9?", right, [s % 9, right + 1, right - 1, right + 3, 0], f"The other digits add up to {s}, and the next multiple of 9 is {s + right}.")


def _whl_smaller(rng: Rng) -> Made:
    n, k = rng.int(3, 9), rng.int(2, 6)
    big = n * k
    r = rng.int(n, big - 1)
    right = r % n
    return _rest_is(f"A number leaves the rest {r} when you divide it by {big}. What rest does it leave for {n}?", right, [r, r // n, n - right, k, right + 1], f"{big} is a multiple of {n}, so only the {r} counts: {_f(f'{r} = {r // n} {DOT} {n} + {right}')}.")


def _in_base(v: int, b: int) -> list[int]:
    return [*(_in_base(v // b, b) if v >= b else []), v % b]


def _whl_from(rng: Rng) -> Made:
    b = rng.pick((2, 2, 2, 3, 5, 6, 7, 8))
    v = rng.int(17, 100) if b == 2 else rng.int(b * b, min(b ** 3 - 1, 300))
    digits = _in_base(v, b)
    places = [f"{d} {DOT} {b ** (len(digits) - 1 - i)}" for i, d in enumerate(digits) if d]
    turned = sum(d * b ** i for i, d in enumerate(digits))
    said = f"{''.join(map(str, digits))}_{b}"
    return _rest_is(f"What's {_f(said)} in base 10?", v, [turned, v + b, v - b, v - 1, 2 * v], f"The places are worth 1, {b}, {b * b} and so on: {_f(' + '.join(places) + f' = {v}')}.")


def _whl_to(rng: Rng) -> Made:
    b = rng.pick((2, 2, 2, 3, 4, 5, 8))
    v = rng.int(9, 63) if b == 2 else rng.int(b * b, min(b ** 3 - 1, 300))
    digits = _in_base(v, b)
    right, more, less, next_place = (int("".join(map(str, _in_base(n, b)))) for n in (v, v + 1, v - 1, v + b))
    turned = int("".join(map(str, digits[::-1])))
    return _rest_is(f"Write {v} in base {b}.", right, [turned, more, next_place, less], f"Divide by {b} again and again. The rests are {', '.join(map(str, digits[::-1]))}, and you read them from the last one to the first one.")


def _whl_hex(rng: Rng) -> Made:
    v = rng.int(26, 255)
    one, two = v // 16, v % 16
    if one < 10 and two < 10:
        return _whl_hex(rng)
    named = [f"{'ABCDEF'[d - 10]} is {d}" for d in dict.fromkeys((one, two)) if d > 9]
    said = f"\\text{{{v:X}}}_{{16}}"
    return _rest_is(f"What's {_f(said)} in base 10?", v, [10 * one + two, 16 * two + one, one + two, v + 16, v - 16], f"{' and '.join(named)}, so it's {_f(f'{one} {DOT} 16 + {two} = {v}')}.")


def _whl_gcd(rng: Rng) -> Made:
    a, b, g = _two_with_gcd(rng, 2, 15, 12)
    rests, one, two = [], a, b
    while two:
        one, two = two, one % two
        rests.append(two)
    return _rest_is(f"What's {_f(f'{GCD}({a}, {b})')}?", g, [2 * g, 3 * g, a - b, 1, g // 2 if g % 2 == 0 else g + 2, a // g], f"Divide, and go on with the rest. The rests are {', '.join(map(str, rests))}, and the last divisor is {g}.")


def _whl_lcm(rng: Rng) -> Made:
    a, b, g = _two_with_gcd(rng, 2, 8, 9)
    right = a * b // g
    return _rest_is(f"One lamp blinks every {a} seconds, and another one every {b} seconds. Both blink now. After how many seconds do they blink together again?", right, [a * b, a + b, g, 2 * right, right - a], f"The gcd is {g}, so the lcm is {_f(_over_text(f'{a} {DOT} {b}', g) + f' = {right}')}.")


def _whl_other(rng: Rng) -> Made:
    a, b, g = _two_with_gcd(rng, 2, 9, 9)
    if rng.int(0, 1):
        a, b = b, a
    m = a * b // g
    return _rest_is(f"Two numbers have the gcd {g} and the lcm {m}. One of them is {a}. What's the other one?", b, [m // a, m // g, b + g, 2 * b, a + g], f"gcd times lcm is the product of both numbers: {_f(_over_text(f'{g} {DOT} {m}', a) + f' = {b}')}.")


def _whl_mix(rng: Rng) -> Made:
    a, b = rng.int(3, 13), rng.int(4, 13)
    if a == b or math.gcd(a, b) > 1:
        return _whl_mix(rng)
    x = pow(a, -1, b)
    m = (a * x - 1) // b
    return _rest_is(f"{_f(f'{a}x + {b}y = 1')} has solutions in whole numbers. What's the smallest {_f('x')} from 0 up?", x, [b - x, m, x + b, a - m, x + 1], f"{_f(f'{a} {DOT} {x} = {a * x} = {m} {DOT} {b} + 1')}, so {_f(f'y = {-m}')}.")


def _whl_pay(rng: Rng) -> Made:
    a, b = rng.int(2, 7), rng.int(5, 11)
    s = rng.int(30, 110)
    if a >= b or math.gcd(a, b) > 1 or s < a * b:
        return _whl_pay(rng)
    ways = [y for y in range(s // b + 1) if (s - b * y) % a == 0]
    right = len(ways)
    return _rest_is(f"You have many coins of {a} and of {b}. In how many ways can you pay exactly {s}? You may use only one kind.", right, [right + 1, right - 1, s // (a + b), s // b, 0], f"The number of coins of {b} can be {_listed_or(ways)}. From one way to the next, {a} coins of {b} take the place of {b} coins of {a}.")


def _listed_or(values: list[int]) -> str:
    return " or ".join([*([", ".join(map(str, values[:-1]))] if values[1:] else []), str(values[-1])])


def _is_prime(n: int) -> bool:
    return n > 1 and all(n % d for d in range(2, n) if d * d <= n)


def _whl_prime(rng: Rng) -> Made:
    odd = [n for n in range(49, 250) if n % 2 and n % 3 and n % 5]
    right = rng.pick([n for n in odd if _is_prime(n)])
    wrong = rng.shuffled([n for n in odd if not _is_prime(n)])[:3]
    said = ", ".join(_f(f"{n} = {_in_primes(n)}") for n in wrong)
    return {"prompt": "Which of these numbers is a prime?", "right": str(right), "wrong": [str(n) for n in wrong], "why": f"The others can be split: {said}."}


def _whl_largest(rng: Rng) -> Made:
    i = rng.int(0, 5)
    p = MIDDLE_PRIMES[i]
    n = 2 ** rng.int(1, 3) * 3 ** rng.int(0, 2) * p
    return _rest_is(f"What's the largest prime that divides {n}?", p, [MIDDLE_PRIMES[(i + 1) % 6], 3, MIDDLE_PRIMES[(i + 2) % 6], n // p, 2 * p], f"{_f(f'{n} = {_in_primes(n)}')}")


def _whl_exponent(rng: Rng) -> Made:
    p = rng.pick((2, 2, 3, 5))
    k = rng.int(2, {2: 6, 3: 4, 5: 3}[p])
    m = rng.pick((1, 7, 11, 13))
    n = p ** k * m
    return _rest_is(f"You write {n} as a product of primes. How often is {p} in it?", k, [k + 1, k - 1, k + 2, p * k, p], f"{_f(f'{n} = {_in_primes(n)}')}")


def _whl_divisors(rng: Rng) -> Made:
    n = 2 ** rng.int(1, 4) * 3 ** rng.int(0, 2) * rng.pick((1, 5, 7))
    powers = [k for _, k in _primes_of(n)]
    right = math.prod(k + 1 for k in powers)
    said = f" {DOT} ".join(f"({k} + 1)" for k in powers)
    return _rest_is(f"How many positive divisors does {n} have?", right, [sum(powers), right - 1, right - 2, right + 2, 2 * right], f"{_f(f'{n} = {_in_primes(n)}')}, so it's {_f(f'{said} = {right}')}.")


def _whl_sum(rng: Rng) -> Made:
    n = rng.int(6, 60)
    if _is_prime(n):
        return _whl_sum(rng)
    found = [d for d in range(1, n + 1) if n % d == 0]
    right = sum(found)
    return _rest_is(f"What do all positive divisors of {n} add up to, with {n} itself?", right, [right - n, right - 1, right + n, n + 1, 2 * n], f"The divisors are {', '.join(map(str, found))}.")


def _whl_square(rng: Rng) -> Made:
    s, k = rng.pick((2, 3, 5, 6, 7, 10, 14, 15)), rng.int(2, 6)
    n = s * k * k
    return _rest_is(f"What's the smallest positive number that you can multiply {n} by to get a square?", s, [n, k, s * k, 2 * s, s + 2], f"{_f(f'{n} = {_in_primes(n)}')}, and all the exponents have to be even. {_f(f'{n} {DOT} {s} = {s * k}^2')}")


def _whl_zeros(rng: Rng) -> Made:
    n = rng.int(10, 140)
    one, two, three = n // 5, n // 25, n // 125
    right = one + two + three
    why = f"There are more than enough factors 2, so count the fives. {one} of the numbers up to {n} are divisible by 5"
    why += f", {two} of them by 25" if two else ""
    why += f", and {three} by 125" if three else ""
    return _rest_is(f"In how many zeros does {_f(f'{n}!')} end?", right, [one, n // 10, right + 1, right - 1, right + 2], why + (". Each power of 5 brings one more." if two else "."))


def _whl_product(rng: Rng) -> Made:
    a, b, n = rng.int(20, 99), rng.int(20, 99), rng.int(5, 13)
    r, s = a % n, b % n
    if r < 2 or s < 2:
        return _whl_product(rng)
    right = r * s % n
    return _rest_is(f"What rest does {_f(f'{a} {DOT} {b}')} leave for {n}?", right, [(r + s) % n, r * s, n - right, right + 1, right - 1], f"The rests of the two numbers are {r} and {s}. {_f(f'{r} {DOT} {s} = {r * s} = {r * s // n} {DOT} {n} + {right}')}")


def _whl_power(rng: Rng) -> Made:
    a, n, e = rng.int(2, 9), rng.int(5, 13), rng.int(20, 200)
    if math.gcd(a, n) > 1 or a % n == 1:
        return _whl_power(rng)
    row = _cycle(a, n)
    k = len(row)
    right = row[(e - 1) % k]
    return _rest_is(f"What rest does {_f(f'{a}^{{{e}}}')} leave for {n}?", right, [row[e % k], row[(e + 1) % k], n - right, row[(e - 2) % k], 0, right + 1], _around(row, e))


def _around(row: list[int], e: int) -> str:
    k = len(row)
    r = e % k
    where = f"so it's number {r} in this row" if r else "so it's the last one in this row"
    return f"The powers leave the rests {', '.join(map(str, row))}, and then it starts again. {_f(f'{e} = {e // k} {DOT} {k} + {r}')}, {where}."


def _whl_last(rng: Rng) -> Made:
    a, e = rng.int(2, 19), rng.int(20, 2030)
    if a % 10 in (0, 1, 5, 6):
        return _whl_last(rng)
    row = _cycle(a, 10)
    k = len(row)
    right = row[(e - 1) % k]
    others = [d for d in (1, 3, 7, 9) if d != right] if a % 2 else [d for d in (2, 4, 6, 8) if d != right]
    return _rest_is(f"What's the last digit of {_f(f'{a}^{{{e}}}')}?", right, others, _around(row, e))


def _whl_inverse(rng: Rng) -> Made:
    n, a = rng.int(5, 20), rng.int(2, 19)
    if a >= n or math.gcd(a, n) > 1:
        return _whl_inverse(rng)
    x = pow(a, -1, n)
    return _rest_is(f"What's the inverse of {a} modulo {n}? Take the one from 1 to {n - 1}.", x, [n - x, n - a, a, x + 1, x - 1], f"{_f(f'{a} {DOT} {x} = {a * x} = {a * x // n} {DOT} {n} + 1')}")


def _whl_solve(rng: Rng) -> Made:
    n, a, b = rng.int(5, 15), rng.int(2, 12), rng.int(2, 14)
    if a >= n or b >= n or math.gcd(a, n) > 1:
        return _whl_solve(rng)
    undo = pow(a, -1, n)
    x = undo * b % n
    return _rest_is(f"{_f(_same_rest(f'{a}x', b, n))}. What's the smallest {_f('x')} from 0 up?", x, [undo, a * b % n, n - x, x + 1, b], f"The inverse of {a} is {undo}, so {_f(f'x {EQUIV} {undo} {DOT} {b} = {undo * b} = {undo * b // n} {DOT} {n} + {x}')}.")


def _whl_many(rng: Rng) -> Made:
    d, m, some = rng.int(2, 6), rng.int(2, 6), rng.int(0, 3)
    k, j = rng.int(1, m), rng.int(0, m - 1)
    if math.gcd(k, m) > 1:
        return _whl_many(rng)
    a, n = d * k, d * m
    b = d * j + (0 if some else rng.int(1, d - 1))
    why = f"{_f(f'{GCD}({a}, {n}) = {d}')}, and {d} " + (f"divides {b}." if some else f"doesn't divide {b}, so there are none.")
    return _rest_is(f"How many solutions does {_f(_same_rest(f'{a}x', b, n))} have among 0 to {n - 1}?", d if some else 0, [1, 0, d, m, d + 1, k], why)


def _whl_clocks(rng: Rng) -> Made:
    m, n = rng.int(3, 8), rng.int(4, 11)
    if m >= n or math.gcd(m, n) > 1:
        return _whl_clocks(rng)
    x = rng.int(n, m * n - 1)
    r, s = x % m, x % n
    row = ", ".join(map(str, range(s, x + 1, n)))
    return _rest_is(f"{_f(_same_rest('x', r, m))} and {_f(_same_rest('x', s, n))}. What's the smallest {_f('x')} from 0 up?", x, [x + m, x - m, x + n, r * s, m * n - x], f"Go on from {s} in steps of {n} until the rest for {m} is {r}: {row}.")


def _whl_check(rng: Rng) -> Made:
    digits = [rng.int(1, 9), *(rng.int(0, 9) for _ in range(11))]
    s = sum(d * (3 if i % 2 else 1) for i, d in enumerate(digits))
    right = -s % 10
    return _rest_is(f"The first 12 digits of a bar code are {''.join(map(str, digits))}. From the left, they count 1, 3, 1, 3 and so on. What's the check digit?", right, [s % 10, (right + 5) % 10, (right + 1) % 10, (right + 9) % 10], f"With their factors, the digits add up to {s}, and {_f(f'{s} + {right} = {s + right}')} ends in 0.")


def _whl_fermat(rng: Rng) -> Made:
    p, a, q, j = rng.pick(MIDDLE_PRIMES), rng.int(2, 9), rng.int(2, 20), rng.int(1, 3)
    if a >= p:
        return _whl_fermat(rng)
    e = q * (p - 1) + j
    right = a ** j % p
    return _rest_is(f"{p} is a prime. What rest does {_f(f'{a}^{{{e}}}')} leave for {p}?", right, [1, a * right % p, p - right, a, j, right + 1], f"By Fermat, {_f(f'{a}^{{{p - 1}}}')} leaves the rest 1, and {_f(f'{e} = {q} {DOT} {p - 1} + {j}')}. So only {_f(f'{a}^{j} = {a ** j}')} counts.")


def _whl_phi(rng: Rng) -> Made:
    n = rng.int(10, 99)
    primes = [p for p, _ in _primes_of(n)]
    right = n
    for p in primes:
        right = right // p * (p - 1)
    why = f"{n} is a prime, so everything below it is coprime to it." if primes == [n] else f"{_f(f'{n} = {_in_primes(n)}')}, so it's {_f(f' {DOT} '.join([str(n), *(_over_text(p - 1, p) for p in primes)]))}."
    return _rest_is(f"What's {_f(f'{PHI}({n})')}, the number of numbers from 1 to {n} that are coprime to {n}?", right, [n - 1, right + 2, right - 2, n - right, n // 2], why)


CODE_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
SMALL_PRIMES = (7, 11, 13, 17, 19, 23)
RSA_PRIMES = (3, 5, 7, 11, 13)
#: Primes for curves with numbers that are small enough to work with on paper.
CURVE_PRIMES = (7, 11, 13, 17)


def _as_division(x: int, n: int) -> str:
    return f"{x // n} {DOT} {n} + {x % n}"


def _power_rest(a: int, k: int, n: int) -> str:
    """How to get the rest of a power, step by step."""
    row = _cycle(a, n)[:k]
    return f"Multiply by {a} again and again, and keep the rest for {n}: {', '.join(map(str, row))}."


def _in_bits(v: int, size: int) -> str:
    return f"{v:0{size}b}"


def _enc_shift(rng: Rng) -> Made:
    x, k = rng.int(0, 25), rng.int(2, 24)
    right = (x + k) % 26
    others = _without((i % 26 for i in (x - k, right + 1, right - 1, right + 2)), right)
    why = f"{CODE_LETTERS[x]} is number {x}, if A is 0. {_f(f'{x} + {k} = {x + k}')}" + (f", and that's {right} after Z" if x + k > 25 else "") + f". Number {right} is {CODE_LETTERS[right]}."
    return {"prompt": f"Every letter is shifted {k} places on, and after Z comes A. What does {CODE_LETTERS[x]} become?", "right": CODE_LETTERS[right], "wrong": [CODE_LETTERS[i] for i in others], "why": why}


def _affine_key(rng: Rng) -> tuple[int, int]:
    return rng.pick((3, 5, 7, 9, 11)), rng.int(1, 20)


def _enc_affine(rng: Rng) -> Made:
    (a, b), x = _affine_key(rng), rng.int(3, 25)
    v = a * x + b
    if v < 26:
        return _enc_affine(rng)
    right = v % 26
    return _rest_is(f"A letter with the number x becomes {_f(f'({a}x + {b}) {BMOD} 26')}. Which number does {x} become?", right, [a * x % 26, v // 26, right + 1, (x + b) % 26, 26 - right], f"{_f(f'{a} {DOT} {x} + {b} = {v} = {_as_division(v, 26)}')}")


def _enc_back(rng: Rng) -> Made:
    (a, b), x = _affine_key(rng), rng.int(2, 25)
    y, undo = (a * x + b) % 26, pow(a, -1, 26)
    t = (y - b) % 26
    return _rest_is(f"A letter with the number x becomes {_f(f'({a}x + {b}) {BMOD} 26')}. Now it's {y}. What was it before, from 0 to 25?", x, [t, undo, a * y % 26, 26 - x, x + 1], f"Take away {b}, so {t} is left modulo 26. The inverse of {a} is {undo}, and {_f(f'{undo} {DOT} {t} = {undo * t} = {_as_division(undo * t, 26)}')}.")


def _enc_keys(rng: Rng) -> Made:
    n = rng.int(20, 40)
    many = sum(math.gcd(a, n) == 1 for a in range(1, n))
    return _rest_is(f"An alphabet has {n} letters. How many keys does {_f(f'(ax + b) {BMOD} {n}')} have, if every message must open again?", many * n, [n * n, many, (n - 1) * n, many * (n - 1), many + n], f"{many} of the numbers below {n} are coprime to it, so they work as {_f('a')}. {_f('b')} can be anything: {_f(f'{many} {DOT} {n} = {many * n}')}.")


def _enc_xor(rng: Rng) -> Made:
    a, b = rng.int(5, 31), rng.int(3, 31)
    c = a ^ b
    if a == b or c == a + b:
        return _enc_xor(rng)
    size = max(a, b).bit_length()
    return _rest_is(f"What's the XOR of {a} and {b}?", c, [a + b, a | b, a & b, abs(a - b), c + 1], f"In binary, that's {_in_bits(a, size)} and {_in_bits(b, size)}. The places that differ give {_in_bits(c, size)}.")


def _enc_key(rng: Rng) -> Made:
    m, k = rng.int(33, 63), rng.int(9, 63)
    c = m ^ k
    if c in (0, m) or k == m:
        return _enc_key(rng)
    return _rest_is(f"The message {m} was locked with XOR, and {c} came out. What was the key?", k, [m + c, abs(m - c), m | c, k + 1, k - 1], f"XOR the message and the result: {_in_bits(m, 6)} and {_in_bits(c, 6)} differ in the places of {_in_bits(k, 6)}.")


def _enc_odd(rng: Rng) -> Made:
    s, d = rng.int(2, 6), rng.pick((3, 5, 7, 9, 11, 13, 15))
    n = 2 ** s * d + 1
    return _rest_is(f"For the Miller–Rabin test of {n}, you write {_f(f'{n - 1} = 2^s {DOT} d')} with an odd {_f('d')}. What's {_f('d')}?", d, [2 * d, 4 * d, s, d + 2, (n - 1) // 2], f"Halve {n - 1} until it's odd: {_f(f'{n - 1} = 2^{s} {DOT} {d}')}.")


def _enc_start(rng: Rng) -> Made:
    s, d, a = rng.int(2, 5), rng.pick((3, 5, 7)), rng.int(2, 5)
    n = 2 ** s * d + 1
    v = a ** d
    if v < n or math.gcd(a, n) > 1:
        return _enc_start(rng)
    right = v % n
    return _rest_is(f"What does the row of the Miller–Rabin test for {n} with the number {a} start with?", right, [d, right * right % n, a ** 2 % n, n - right, right + 1], f"{_f(f'{n - 1} = 2^{s} {DOT} {d}')}, so it starts with the rest of {_f(f'{a}^{d} = {v} = {_as_division(v, n)}')}.")


def _enc_order(rng: Rng) -> Made:
    p = rng.pick(SMALL_PRIMES)
    a = rng.int(2, p - 1)
    k = len(_cycle(a, p))
    return _rest_is(f"What's the order of {a} modulo {p}?", k, [p - 1, k + 1, 2 * k, p, k - 1, (p - 1) // 2], f"The powers leave the rests {', '.join(map(str, _cycle(a, p)))}. The order is the first exponent that gives 1.")


def _root_of(rng: Rng, p: int) -> int:
    """A primitive root modulo p, one of the small ones."""
    return rng.pick([g for g in range(2, p) if len(_cycle(g, p)) == p - 1][:3])


def _enc_log(rng: Rng) -> Made:
    p = rng.pick(SMALL_PRIMES)
    g, x = _root_of(rng, p), rng.int(3, p - 2)
    h = pow(g, x, p)
    return _rest_is(f"{_f(_same_rest(f'{g}^x', h, p))}. What's the smallest {_f('x')} from 0 up?", x, [x + 1, x - 1, p - 1 - x, h, x + 2], _power_rest(g, x, p))


def _enc_send(rng: Rng) -> Made:
    p = rng.pick(SMALL_PRIMES)
    g, a = _root_of(rng, p), rng.int(3, p - 2)
    right = pow(g, a, p)
    return _rest_is(f"In a Diffie–Hellman key exchange, {_f(f'p = {p}')} and {_f(f'g = {g}')}. Your secret is {a}. Which number do you send?", right, [g * a % p, a, p - right, right * g % p, right + 1], _power_rest(g, a, p))


def _enc_agree(rng: Rng) -> Made:
    p = rng.pick(SMALL_PRIMES)
    b, a = rng.int(2, p - 2), rng.int(3, 9)
    if len(_cycle(b, p)) < a:
        return _enc_agree(rng)
    right = pow(b, a, p)
    return _rest_is(f"In a Diffie–Hellman key exchange modulo {p}, your secret is {a}, and you get the number {b}. What's the key?", right, [a * b % p, p - right, right * b % p, a, pow(a, b, p), right + 1], f"It's {_f(f'{b}^{a}')}. {_power_rest(b, a, p)}")


def _enc_break(rng: Rng) -> Made:
    p = rng.pick((7, 11, 13))
    g, a, b = _root_of(rng, p), rng.int(2, p - 2), rng.int(2, p - 2)
    one, two, right = pow(g, a, p), pow(g, b, p), pow(g, a * b, p)
    if one == two or right == 1:
        return _enc_break(rng)
    e = a * b % (p - 1)
    why = f"The powers of {g} leave the rests {', '.join(map(str, _cycle(g, p)))}. So the secrets are {a} and {b}. {_f(f'{a} {DOT} {b} = {a * b} = {_as_division(a * b, p - 1)}')}, and number {e} in this row is {right}."
    return _rest_is(f"You listen to a Diffie–Hellman key exchange with {_f(f'p = {p}')} and {_f(f'g = {g}')}. One side sends {one}, the other one {two}. What's the key?", right, [one * two % p, (one + two) % p, p - right, a * b % p, right + 1], why)


def _two_primes(rng: Rng) -> tuple[int, int]:
    i, j = rng.int(0, 4), rng.int(0, 4)
    p, q = RSA_PRIMES[min(i, j)], RSA_PRIMES[max(i, j)]
    return (p, q) if p < q and p * q > 20 else _two_primes(rng)


def _enc_secret_size(rng: Rng) -> Made:
    p, q = _two_primes(rng)
    right = (p - 1) * (q - 1)
    return _rest_is(f"An RSA key is made of the primes {p} and {q}. What's {_f(f'{PHI}(n)')}?", right, [p * q, p * q - 1, (p - 1) * q, p + q, right + 1], f"{_f(f'{p - 1} {DOT} {q - 1} = {right}')}")


def _rsa_key(rng: Rng) -> tuple[int, int, int, int]:
    """Two primes, the public exponent and the secret one."""
    p, q = _two_primes(rng)
    size = (p - 1) * (q - 1)
    e = rng.pick([k for k in (3, 5, 7, 11) if math.gcd(k, size) == 1 and k < size])
    return p, q, e, pow(e, -1, size)


def _enc_private(rng: Rng) -> Made:
    p, q, e, d = _rsa_key(rng)
    size = (p - 1) * (q - 1)
    return _rest_is(f"An RSA key is made of the primes {p} and {q}, and {_f(f'e = {e}')}. What's the secret {_f('d')}, from 1 to {size - 1}?", d, [size - d, d + 2, size - e, d - 2, p * q - d], f"{_f(f'{PHI}(n) = {p - 1} {DOT} {q - 1} = {size}')}, and {_f(f'{e} {DOT} {d} = {e * d} = {_as_division(e * d, size)}')}.")


def _enc_lock(rng: Rng) -> Made:
    p, q, e, _ = _rsa_key(rng)
    n, m = p * q, rng.int(2, 9)
    v = m ** e
    if v < n or e > 5 or v % n in (0, 1, m):
        return _enc_lock(rng)
    right = v % n
    return _rest_is(f"An RSA key has {_f(f'n = {n}')} and {_f(f'e = {e}')}. Lock the message {m}.", right, [m * e % n, n - right, v // n, right + 1, right - 1], f"{_f(f'{m}^{e} = {v} = {_as_division(v, n)}')}")


def _enc_open(rng: Rng) -> Made:
    p, q, e, d = _rsa_key(rng)
    n, m = p * q, rng.int(2, 9)
    c = m ** e % n
    if e > 5 or m ** e < n or c in (0, 1, m) or m % p == 0:
        return _enc_open(rng)
    return _rest_is(f"An RSA key has {_f(f'n = {n}')} and the secret {_f(f'd = {d}')}. Open the locked message {c}.", m, [c * d % n, n - m, m + 1, m + 3, d], f"Work out {_f(f'{c}^{{{d}}}')} with squares, and keep the rest for {n}. Check it with {_f(f'e = {e}')}: {_f(f'{m}^{e} = {m ** e} = {_as_division(m ** e, n)}')}.")


def _enc_primes(rng: Rng) -> Made:
    primes = [p for p in range(5, 60) if _is_prime(p)]
    p, q = rng.pick(primes), rng.pick(primes)
    if p >= q:
        return _enc_primes(rng)
    n, size = p * q, (p - 1) * (q - 1)
    return _rest_is(f"An RSA key has {_f(f'n = {n}')}, and you find out that {_f(f'{PHI}(n) = {size}')}. What's the larger prime?", q, [p, q + 2, p + q, q - 2, q + 4], f"{_f(f'p + q = {n} - {size} + 1 = {p + q}')}, and the two primes with this sum and the product {n} are {p} and {q}.")


def _enc_signed(rng: Rng) -> Made:
    p, q, e, _ = _rsa_key(rng)
    n, s = p * q, rng.int(2, 12)
    v = s ** e
    if v < n or e > 5 or v % n in (0, 1, s):
        return _enc_signed(rng)
    right = v % n
    return _rest_is(f"The public RSA key is {_f(f'n = {n}')} and {_f(f'e = {e}')}. The signature is {s}. Which message does it belong to?", right, [s, n - right, s * e % n, right + 1, right + 2], f"Check it with the public key: {_f(f'{s}^{e} = {v} = {_as_division(v, n)}')}.")


def _enc_hash(rng: Rng) -> Made:
    bits = 8 * rng.int(2, 64)
    return _rest_is(f"A hash has {bits} bits. It takes about {_f('2^k')} tries to find two messages with the same hash. What's {_f('k')}?", bits // 2, [bits, bits - 1, bits // 4, 2 * bits, bits // 2 + 1], f"By the birthday paradox, it's about the root of {_f(f'2^{{{bits}}}')}. That halves the exponent.")


def _enc_square(rng: Rng) -> Made:
    p = rng.pick(SMALL_PRIMES)
    squares = sorted({x * x % p for x in range(1, p)})
    x = rng.int(4, p - 1) if p > 7 else rng.int(3, 4)
    right = x * x % p
    others = rng.shuffled([a for a in range(2, p) if a not in squares])[:3]
    if right in (1, 4, 9, 16):
        return _enc_square(rng)
    return {"prompt": f"Which of these numbers is a square modulo {p}?", "right": str(right), "wrong": [str(v) for v in others], "why": f"{_f(f'{x}^2 = {x * x} = {_as_division(x * x, p)}')}. The squares modulo {p} are {', '.join(map(str, squares))}."}


def _enc_root(rng: Rng) -> Made:
    p = rng.pick(SMALL_PRIMES)
    x = rng.int(2, (p - 1) // 2)
    if x * x < p:
        return _enc_root(rng)
    a = x * x % p
    return _rest_is(f"{_f(_same_rest('x^2', a, p))}. What's the smallest {_f('x')} from 0 up?", x, [p - x, a, x + 1, x - 1, p - a], f"{_f(f'{x}^2 = {x * x} = {_as_division(x * x, p)}')}. The other solution is {p - x}.")


def _enc_split(rng: Rng) -> Made:
    x, y = rng.int(8, 60), rng.int(1, 9)
    n = x * x - y * y
    if n % 2 == 0 or y > x - 5 or y * y >= 2 * x - 1:
        return _enc_split(rng)
    a, b = x - y, x + y
    return _rest_is(f"Split {n} with Fermat's method. What's the smaller of the two factors?", a, [b, x, a - 2, a + 2, y], f"The first square above {n} is {_f(f'{x}^2 = {x * x}')}, and {_f(f'{x * x} - {n} = {y * y} = {y}^2')}. So it's {_f(f'({x} - {y})({x} + {y}) = {a} {DOT} {b}')}.")


def _enc_runners(rng: Rng) -> Made:
    primes = [p for p in range(11, 60) if _is_prime(p)]
    p, q, k = rng.pick(primes), rng.pick(primes), rng.int(2, 9)
    n = p * q
    if p == q or p * k >= n - 10 or k == q:
        return _enc_runners(rng)
    one = rng.int(2, n - p * k - 1)
    two = one + p * k
    return _rest_is(f"Pollard's method splits {n}. The two runners are at {one} and {two}. Which prime divisor of {n} does that show?", p, [q, p * k, k, p + 2, p - 2], f"The difference is {_f(f'{two} - {one} = {p * k} = {k} {DOT} {p}')}, and its gcd with {n} is {p}.")


def _enc_group(rng: Rng) -> Made:
    n = rng.int(6, 60)
    found = [d for d in range(1, n + 1) if n % d == 0]
    right = len(found)
    return _rest_is(f"A group has {n} elements. How many different sizes can its subgroups have at most, by Lagrange's theorem?", right, [n, right - 1, right + 1, right + 2, right - 2], f"The size of a subgroup divides {n}: {', '.join(map(str, found))}.")


def _enc_field(rng: Rng) -> Made:
    a, b = rng.int(2, 7), rng.int(2, 7)
    v = 0
    for k in range(3):
        v ^= (a << k) * (b >> k & 1)
    if v < 8:
        return _enc_field(rng)
    right = v
    for k in (1, 0):
        right ^= (11 << k) * (right >> (3 + k) & 1)
    text, whole = (" + ".join(("1", "x", "x^2", "x^3", "x^4")[i] for i in range(4, -1, -1) if w >> i & 1) for w in (right, v))
    names = " and ".join(f"{w} is {_f(' + '.join(('1', 'x', 'x^2')[i] for i in (2, 1, 0) if w >> i & 1))}" for w in dict.fromkeys((a, b)))
    return _rest_is(f"In the field with 8 elements, a number stands for a polynomial, and {_f('x^3 = x + 1')}. What's {a} times {b}?", right, [a * b, v, a ^ b, a * b % 8, right + 1, right - 1], f"{names}. With {_f('1 + 1 = 0')}, the product is {_f(whole)}. Put in {_f('x^3 = x + 1')}, and {_f(text)} is left. That's {right}.")


def _curve_with_points(rng: Rng) -> tuple[int, int, int, list[tuple[int, int]]]:
    p, a, b = rng.pick(CURVE_PRIMES), rng.int(1, 5), rng.int(1, 6)
    points = [(x, y) for x in range(p) for y in range(p) if (y * y - x * x * x - a * x - b) % p == 0]
    return (p, a, b, points) if (4 * a * a * a + 27 * b * b) % p and len(points) > 3 else _curve_with_points(rng)


def _on_curve(a: int, b: int, p: int) -> str:
    return _f(_same_rest("y^2", f"x^3 + {a if a > 1 else ''}x + {b}", p))


def _enc_mirror(rng: Rng) -> Made:
    p, a, b, points = _curve_with_points(rng)
    x, y = rng.pick(points)
    if y == 0:
        return _enc_mirror(rng)
    return _rest_is(f"On the curve {_on_curve(a, b, p)}, there's the point {_f(f'P = ({x}, {y})')}. What's the second number of {_f('-P')}, from 0 to {p - 1}?", p - y, [y, x, p - x, p - y + 1, p - y - 1], f"It's the mirror image, so {_f(f'-{y} {EQUIV} {p - y}')}.")


def _enc_curve(rng: Rng) -> Made:
    p, a, b, points = _curve_with_points(rng)
    (x1, y1), (x2, y2) = rng.pick(points), rng.pick(points)
    if x1 >= x2:
        return _enc_curve(rng)
    m = (y2 - y1) * pow(x2 - x1, -1, p) % p
    v = m * m - x1 - x2
    x = v % p
    return _rest_is(f"On the curve {_on_curve(a, b, p)}, you add {_f(f'({x1}, {y1})')} and {_f(f'({x2}, {y2})')}. What's the first number of the result, from 0 to {p - 1}?", x, [(x1 + x2) % p, m, p - x, (m * m) % p, x + 1], f"The slope is {_f(_over_text(y2 - y1, x2 - x1))}, and modulo {p}, that's {m}. {_f(f'{m}^2 - {x1} - {x2} = {v}')}" + (f", and the rest is {x}." if v != x else "."))


def _enc_line(rng: Rng) -> Made:
    s, m = rng.int(2, 40), rng.int(2, 12)
    i, j = rng.int(1, 4), rng.int(2, 6)
    if i >= j:
        return _enc_line(rng)
    y, z = s + m * i, s + m * j
    return _rest_is(f"A secret is the height of a line at 0. The pieces are {_f(f'({i}, {y})')} and {_f(f'({j}, {z})')}. What's the secret?", s, [m, y - 1, s + m, s - m, s + 1], f"The slope is {_f(_over_text(f'{z} - {y}', f'{j} - {i}') + f' = {m}')}, so the height at 0 is {_f(f'{y} - {m} {DOT} {i} = {s}')}.")


def _enc_pieces(rng: Rng) -> Made:
    p = rng.pick(SMALL_PRIMES)
    s, m, j = rng.int(1, p - 1), rng.int(1, p - 1), rng.int(2, 4)
    y, z = (s + m) % p, (s + m * j) % p
    undo = pow(j - 1, -1, p)
    how = f"The slope is {_f(_over_text(z - y, j - 1))}" + (f", and that's {m} modulo {p}" if undo > 1 or z - y != m else "")
    return _rest_is(f"A secret is the value of a line at 0, modulo {p}. The pieces are {_f(f'(1, {y})')} and {_f(f'({j}, {z})')}. What's the secret, from 0 to {p - 1}?", s, [m, p - s, y, (s + 1) % p, (y + m) % p], f"{how}. So the secret is {_f(f'{y} - {m} = {y - m}')}" + (f", and the rest is {s}." if y < m else "."))


def _enc_proof(rng: Rng) -> Made:
    q = rng.pick(SMALL_PRIMES)
    x, r, c = rng.int(2, q - 1), rng.int(1, q - 1), rng.int(2, q - 1)
    v = r + c * x
    if v < q:
        return _enc_proof(rng)
    right = v % q
    return _rest_is(f"In a proof without telling, the order is {q}, the secret {_f(f'x = {x}')}, and the random number {_f(f'r = {r}')}. The question is {_f(f'c = {c}')}. What's the answer {_f('s = r + cx')}, from 0 to {q - 1}?", right, [c * x % q, (r + x) % q, q - right, right + 1, (r + c) % q], f"{_f(f'{r} + {c} {DOT} {x} = {v} = {_as_division(v, q)}')}")


TIMES = "\\times"
SMALL_WORDS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen",
               "fifteen", "sixteen", "seventeen", "eighteen", "nineteen")
TEN_WORDS = ("", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")


def _with_comma(n: int) -> str:
    return f"{n:,}"


def _in_words(n: int) -> str:
    """A number below a million, in words."""
    if n >= 1000:
        return f"{_in_words(n // 1000)} thousand" + (f" {_in_words(n % 1000)}" if n % 1000 else "")
    if n >= 100:
        return f"{SMALL_WORDS[n // 100]} hundred" + (f" {_in_words(n % 100)}" if n % 100 else "")
    return SMALL_WORDS[n] if n < 20 else TEN_WORDS[n // 10] + (f"-{SMALL_WORDS[n % 10]}" if n % 10 else "")


def _rounded(n: int, unit: int) -> int:
    return (n + unit // 2) // unit * unit


def _ops_worth(rng: Rng) -> Made:
    digits = rng.shuffled(range(10))[:rng.int(4, 6)]
    if not digits[0]:
        digits = digits[::-1]
    at = rng.int(0, len(digits) - 2)
    d, zeros = digits[at], len(digits) - 1 - at
    if not d:
        return _ops_worth(rng)
    n = int("".join(map(str, digits)))
    right = d * 10 ** zeros
    return _rest_is(f"What's the {d} worth in {_with_comma(n)}?", right, [d, right // 10, right * 10, n // 10 ** zeros], f"Count the places from the right: 1, 10, 100 and so on. The {d} stands where each one counts {_with_comma(10 ** zeros)}.")


def _ops_words(rng: Rng) -> Made:
    n = rng.int(1, 99) * 1000 + rng.pick((rng.int(1, 9), rng.int(10, 99), rng.int(1, 9) * 100, rng.int(1, 9) * 100 + rng.int(1, 9)))
    front, back = n // 1000, n % 1000
    return _rest_is(f"Write with digits: {_in_words(n)}.", n, [int(f"{front}{back}"), front * 10000 + back, int(f"{front}{back:02}"), front * 100 + back, n * 10],
                    f"There are {front} thousands, and the group behind them always has three digits: {back:03}.")


def _ops_largest(rng: Rng) -> Made:
    a, b, c = rng.shuffled(range(1, 10))[:3]
    a, b, c = sorted((a, b, c), reverse=True)
    front = rng.int(1, 9)
    row = [front * 1000 + int(f"{x}{y}{z}") for x, y, z in ((a, 0, b), (b, a, c), (c, a, b), (0, a, b))]
    return {"prompt": "Which of these numbers is the largest?", "right": _with_comma(row[0]), "wrong": [_with_comma(n) for n in row[1:]],
            "why": f"They all start with {front} thousand, so the hundreds decide, and {a} is the largest one."}


def _ops_round(rng: Rng) -> Made:
    unit = rng.pick((10, 100, 100, 1000))
    n = rng.int(unit + 1, 99 * unit)
    if n % unit == 0:
        return _ops_round(rng)
    name = {10: "ten", 100: "hundred", 1000: "thousand"}[unit]
    right, down = _rounded(n, unit), n // unit * unit
    digit = n // (unit // 10) % 10
    return _rest_is(f"Round {_with_comma(n)} to the nearest {name}.", right, [down, down + unit, _rounded(n, unit // 10) if unit > 10 else down + 5, right + unit, right // 10],
                    f"Look at the digit to the right of that place: {digit}. So it goes {'up' if digit > 4 else 'down'}.")


def _ops_smallest(rng: Rng) -> Made:
    unit = rng.pick((10, 100, 1000))
    n = rng.int(2, 60) * unit
    name = {10: "ten", 100: "hundred", 1000: "thousand"}[unit]
    right = n - unit // 2
    return _rest_is(f"What's the smallest whole number that gives {_with_comma(n)} when you round it to the nearest {name}?", right, [right + 1, right - 1, n - unit, n],
                    f"The middle between {_with_comma(n - unit)} and {_with_comma(n)} is {_with_comma(right)}, and it goes up.")


def _ops_ten(rng: Rng) -> Made:
    a, b = rng.int(1, 9) * 10 + rng.int(5, 9), rng.int(5, 9)
    if a % 10 + b <= 10:
        return _ops_ten(rng)
    to = 10 - a % 10
    return _rest_is(_f(f"{a} + {b}"), a + b, [a + b - 10, a + b + 10, a + b + 1, a + b - 1], f"{to} to the next ten, {a + to}, and {b - to} more.")


def _ops_add(rng: Rng) -> Made:
    a, b = rng.int(125, 989), rng.int(125, 989)
    if a % 10 + b % 10 < 10 and a % 100 + b % 100 < 100:
        return _ops_add(rng)
    ones, rest = a % 10 + b % 10, a % 100 + b % 100
    return _rest_is(_f(f"{a} + {b}"), a + b, [a + b - 10, a + b - 100, a + b + 10, a + b - 110],
                    f"The ones make {ones}{', so carry 1' if ones > 9 else ''}. The tens make {rest // 10}{', so carry 1' if rest > 99 else ''}. The hundreds make {(a + b) // 100}.")


def _ops_friends(rng: Rng) -> Made:
    a, b = rng.int(1, 9), rng.int(1, 9)
    if a == b or a + b == 10:
        return _ops_friends(rng)
    p, q = rng.int(1, 4) * 10, rng.int(1, 4) * 10
    row = [p + a, q + b, 10 - a, 10 - b]
    s = sum(row)
    return _rest_is(_f(" + ".join(map(str, row))), s, [s - 10, s + 10, s - 1, s + 2], f"Look for friends: {_f(f'{row[0]} + {row[2]} = {p + 10}')} and {_f(f'{row[1]} + {row[3]} = {q + 10}')}.")


def _ops_gap(rng: Rng) -> Made:
    goal = rng.pick((100, 1000))
    a = rng.int(11, 89) if goal == 100 else rng.int(101, 989)
    if a % 10 == 0:
        return _ops_gap(rng)
    right = goal - a
    return _rest_is(f"How far is it from {a} to {_with_comma(goal)}?", right, [right + 10, right + goal // 10, right - 10, right + 1], f"Go up in steps: first {10 - a % 10} to {a + 10 - a % 10}, then on to {_with_comma(goal)}.")


def _ops_close(rng: Rng) -> Made:
    middle = rng.int(2, 20) * 100
    up, down = rng.int(1, 9), rng.int(1, 9)
    return _rest_is(_f(f"{middle + up} - {middle - down}"), up + down, [abs(up - down), up + down + 10, 100 + up - down, up + down + 100], f"They're close together, so count up: {down} to {_with_comma(middle)}, and {up} more.")


def _ops_subtract(rng: Rng) -> Made:
    a, b = rng.int(301, 989), rng.int(118, 689)
    if a - b < 20 or a % 10 >= b % 10 or a % 10 == 9:
        return _ops_subtract(rng)
    d = a - b
    turned = sum(abs(a // u % 10 - b // u % 10) * u for u in (1, 10, 100))
    return _rest_is(_f(f"{a} - {b}"), d, [turned, d + 10, d + 100, d - 10], f"{a % 10} is less than {b % 10}, so take a ten apart: {_f(f'{a % 10 + 10} - {b % 10} = {d % 10}')}. Check it with {_f(f'{d} + {b} = {a}')}.")


def _ops_missing(rng: Rng) -> Made:
    a, x, shape = rng.int(12, 89), rng.int(12, 89), rng.int(0, 2)
    asked = (f"\\square + {a} = {x + a}", f"\\square - {a} = {x}", f"{x + a} - \\square = {x}")[shape]
    right = (x, x + a, a)[shape]
    why = (f"Plus is undone by minus: {_f(f'{x + a} - {a}')}.", f"Minus is undone by plus: {_f(f'{x} + {a}')}.", f"It's the distance from {x} to {x + a}.")[shape]
    return _rest_is(f"Which number is missing? {_f(asked)}", right, [(x + 2 * a, abs(x - a), 2 * x + a)[shape], right + 10, right - 10, right + 1], why)


def _ops_digit(rng: Rng) -> Made:
    d, a, b, c = rng.int(1, 8), rng.int(1, 9), rng.int(1, 9), rng.int(1, 9)
    if a + b < 10:
        return _ops_digit(rng)
    s = 10 * d + a + 10 * c + b
    return _rest_is(f"Which digit is missing? {_f(f'{chr(92)}square{a} + {10 * c + b} = {s}')}", d, [d + 1, d - 1, abs(s // 10 - 2 * c), s % 10],
                    f"The ones make {a + b}, so 1 is carried. The tens have to make {s // 10}, and {_f(f'{s // 10} - {c} - 1 = {d}')}.")


def _ops_table(rng: Rng) -> Made:
    a, b = rng.pick((3, 4, 6, 7, 8, 9)), rng.pick((4, 6, 7, 8, 9))
    low, high = min(a, b), max(a, b)
    why = f"Ten times less one: {_f(f'{10 * low} - {low}')}." if high == 9 else f"Start with five: {_f(f'5 {TIMES} {low} + {high - 5} {TIMES} {low} = {5 * low} + {(high - 5) * low}')}." if high > 5 else f"Double {2 * low}."
    return _rest_is(_f(f"{a} {TIMES} {b}"), a * b, [a * b + a, a * b - b, (a + 1) * (b + 1), a * b + 2, a + b], why)


def _ops_neighbor(rng: Rng) -> Made:
    a, b, up = rng.int(12, 48), rng.int(3, 9), rng.int(0, 1)
    p, c = a * b, a + 1 if up else a - 1
    return _rest_is(f"{_f(f'{a} {TIMES} {b} = {p}')}. What's {_f(f'{c} {TIMES} {b}')}?", c * b, [p + 1 if up else p - 1, 2 * p - c * b, p + a, c * b + 10], f"One {b} {'more' if up else 'less'}: {_f(f'''{p} {'+' if up else '-'} {b}''')}.")


def _ops_zeros(rng: Rng) -> Made:
    a, b, i, j = rng.int(2, 9), rng.int(2, 9), rng.int(1, 3), rng.int(1, 2)
    right = a * b * 10 ** (i + j)
    return _rest_is(_f(f"{a * 10 ** i} {TIMES} {b * 10 ** j}"), right, [right // 10, right * 10, (a + b) * 10 ** (i + j), right * 100], f"{_f(f'{a} {TIMES} {b} = {a * b}')}, and {i + j} zeros come on top.")


def _ops_almost(rng: Rng) -> Made:
    around, off, b = rng.pick((20, 30, 50, 100, 100)), rng.pick((-2, -1, 1)), rng.int(3, 19)
    right = (around + off) * b
    return _rest_is(_f(f"{around + off} {TIMES} {b}"), right, [around * b + off, around * b, around * b - off * b, right + 10], f"Take the round number and correct it: {_f(f'''{around} {TIMES} {b} {'+' if off > 0 else '-'} {abs(off) * b} = {right}''')}.")


def _ops_multiply(rng: Rng) -> Made:
    a, b = rng.int(13, 79), rng.int(13, 79)
    if a % 10 == 0 or b % 10 == 0:
        return _ops_multiply(rng)
    ones, tens = a * (b % 10), a * (b - b % 10)
    return _rest_is(_f(f"{a} {TIMES} {b}"), a * b, [(a // 10) * (b // 10) * 100 + (a % 10) * (b % 10), ones + tens // 10, a * b + 10, a * b - 100], f"{_f(f'{a} {TIMES} {b % 10} = {ones}')} and {_f(f'{a} {TIMES} {b - b % 10} = {tens}')}. Add them.")


def _ops_box(rng: Rng) -> Made:
    a, b, c, d = rng.int(2, 9), rng.int(2, 9), rng.int(2, 9), rng.int(2, 9)
    boxes = [100 * a * c, 10 * b * c, 10 * a * d, b * d]
    at = rng.int(0, 3)
    one, two = ((10 * a, 10 * c), (b, 10 * c), (10 * a, d), (b, d))[at]
    shown = ", ".join(_with_comma(v) for i, v in enumerate(boxes) if i != at)
    right = boxes[at]
    return _rest_is(f"You cut {_f(f'{10 * a + b} {TIMES} {10 * c + d}')} into four boxes at the tens. Three of them are {shown}. What's the fourth one?", right, [right * 10, right // 10, one + two, right + 10],
                    f"It's {_f(f'{one} {TIMES} {two}')}. Every part of one number meets every part of the other.")


def _ops_divide(rng: Rng) -> Made:
    a, b = rng.int(3, 9), rng.int(6, 24)
    n = a * b
    more = f"Split it: {_f(f'{10 * a} {OVER} {a} = 10')}, and {_f(f'{n - 10 * a} {OVER} {a} = {b - 10}')}." if b > 10 else f"Because {_f(f'{a} {TIMES} {b} = {n}')}."
    return _rest_is(_f(f"{n} {OVER} {a}"), b, [b + 1, b - 1, b + 10, n - a], more)


def _ops_rest(rng: Rng) -> Made:
    b, q = rng.int(4, 9), rng.int(4, 12)
    r = rng.int(1, b - 1)
    n = b * q + r
    return _rest_is(f"What's the rest of {_f(f'{n} {OVER} {b}')}?", r, [q, b - r, r + b, n % 10, 0], f"{_f(f'{b} {TIMES} {q} = {b * q}')}, and {r} {'is' if r == 1 else 'are'} left.")


def _ops_long(rng: Rng) -> Made:
    b, q = rng.int(3, 9), rng.pick((rng.int(102, 109), rng.int(113, 498)))
    n = b * q
    dropped = int(str(q).replace("0", "")) if "0" in str(q) else q + 10
    return _rest_is(_f(f"{n} {OVER} {b}"), q, [dropped, q * 10, q - 1, q + 100], f"Digit by digit, from the left. Check: {_f(f'{q} {TIMES} {b} = {n}')}.")


def _ops_groups(rng: Rng) -> Made:
    size, q = rng.int(4, 12), rng.int(4, 12)
    r, up = rng.int(1, size - 1), rng.int(0, 1)
    n = size * q + r
    ask = f"{n} people want to cross a river, and the boat takes {size} at a time. How many trips does it need?" if up else f"A rope is {n} meters long. How many pieces of {size} meters can you cut from it?"
    why = f"{q} trips take only {size * q} people, so it needs one more." if up else f"{q} pieces are {size * q} meters. The other {r} {'is' if r == 1 else 'are'} too short for one more."
    return _rest_is(ask, q + up, [q + 1 - up, r, q + 2, q - 1], why)


def _ops_back(rng: Rng) -> Made:
    b, q = rng.int(4, 12), rng.int(5, 20)
    r = rng.int(1, b - 1)
    n = b * q + r
    return _rest_is(f"You divide a number by {b} and get {q}, with the rest {r}. What's the number?", n, [b * q, b * q - r, (q + r) * b, b + q + r], f"Multiply back and add the rest: {_f(f'{b} {TIMES} {q} + {r}')}.")


def _ops_order(rng: Rng) -> Made:
    a, b, c, shape = rng.int(2, 9), rng.int(3, 9), rng.int(2, 9), rng.int(0, 3)
    if shape == 0:
        tex, right, wrong, why = f"{a} + {b} {TIMES} {c}", a + b * c, [(a + b) * c, a * b + c, a + b + c], f"{b} {TIMES} {c} = {b * c}"
    elif shape == 1:
        a += b * c
        tex, right, wrong, why = f"{a} - {b} {TIMES} {c}", a - b * c, [(a - b) * c, a - b - c, a - b + c], f"{b} {TIMES} {c} = {b * c}"
    elif shape == 2:
        a += b
        tex, right, wrong, why = f"{a} + {b * c} {OVER} {c}", a + b, [(a + b * c) // c, a + b * c - c, a + b * c], f"{b * c} {OVER} {c} = {b}"
    else:
        d = rng.int(2, 9)
        tex, right, wrong, why = f"{a} {TIMES} {b} + {c} {TIMES} {d}", a * b + c * d, [(a * b + c) * d, a * (b + c) * d, a + b + c + d], f"{a} {TIMES} {b} = {a * b}"
    return _rest_is(_f(tex), right, [*wrong, right + 10], f"Times and divided by come before plus and minus: {_f(why)} first.")


def _ops_brackets(rng: Rng) -> Made:
    a, b, c, d = rng.int(2, 9), rng.int(3, 12), rng.int(2, 9), rng.int(2, 20)
    if rng.int(0, 1):
        return _rest_is(_f(f"{a} {TIMES} ({b} + {c}) + {d}"), a * (b + c) + d, [a * b + c + d, a * (b + c + d), a * b + a * c, a * (b + c) + d + 10], f"The brackets are {b + c}, and {_f(f'{a} {TIMES} {b + c} = {a * (b + c)}')}.")
    n = a * (b + c) + d
    return _rest_is(_f(f"{n} - {a} {TIMES} ({b} + {c})"), d, [(n - a) * (b + c), n - a * b + c, n - a * b, d + 10], f"The brackets are {b + c}, and {_f(f'{a} {TIMES} {b + c} = {a * (b + c)}')}. Only then comes the minus.")


def _ops_left(rng: Rng) -> Made:
    a, b, c = rng.int(3, 9), rng.int(2, 6), rng.int(2, 6)
    if rng.int(0, 1):
        n = a * b * c
        return _rest_is(_f(f"{n} {OVER} {b} {TIMES} {c}"), a * c * c, [a, a * c, n // b + c, a * c * c + 10], f"Both are equally strong, so go from left to right: {_f(f'{n} {OVER} {b} = {a * c}')} first.")
    n, p, q = rng.int(40, 90), rng.int(11, 29), rng.int(3, 10)
    return _rest_is(_f(f"{n} - {p} + {q}"), n - p + q, [n - p - q, n + p + q, n - p, n - p + q + 10], f"Both are equally strong, so go from left to right: {_f(f'{n} - {p} = {n - p}')} first.")


def _ops_power(rng: Rng) -> Made:
    a, b, k, shape = rng.int(2, 6), rng.int(2, 5), rng.int(2, 3), rng.int(0, 2)
    p = b ** k
    if shape == 0:
        return _rest_is(_f(f"{b}^{k}"), p, [b * k, b + k, k ** b, p * b], f"The exponent counts the factors: {_f(f' {TIMES} '.join([str(b)] * k))}.")
    if shape == 1:
        return _rest_is(_f(f"{a} {TIMES} {b}^{k}"), a * p, [(a * b) ** k, a * b * k, a + p, a * p + 10], f"The power comes first: {_f(f'{b}^{k} = {p}')}.")
    return _rest_is(_f(f"({a} + {b})^2"), (a + b) ** 2, [a * a + b * b, 2 * (a + b), a + b * b, a * a + b], f"The brackets come first: {_f(f'{a + b}^2')}.")


def _ops_root(rng: Rng) -> Made:
    a, b = rng.int(3, 12), rng.int(2, 9)
    return _rest_is(_f(f"{ROOT}{{{a * a}}} + {b}"), a + b, [a * a + b, a * a // 2 + b, a, a * b], f"{a} times {a} is {a * a}, so the root is {a}.")


def _ops_story(rng: Rng) -> Made:
    k, p, x, shape = rng.int(3, 12), rng.int(4, 15), rng.int(5, 30), rng.int(0, 2)
    if shape == 0:
        return _rest_is(f"You buy {k} tickets for {p} euros each and snacks for {x} euros. How many euros do you pay?", k * p + x, [k + p + x, k * (p + x), k * p, k * p - x], f"The tickets first: {_f(f'{k} {TIMES} {p} = {k * p}')}. The snacks come on top.")
    if shape == 1:
        n = k * p + x
        return _rest_is(f"You have {n} euros and buy {k} books for {p} euros each. How many euros are left?", x, [n - p, n - k - p, k * p, x + 10], f"The books cost {_f(f'{k} {TIMES} {p} = {k * p}')} euros.")
    total = k * p + x
    return _rest_is(f"{k} friends rent a boat. It costs {total} euros, and they have a voucher for {x} euros. They share the rest equally. How many euros does each one pay?", p, [total // k, p + x, p + 1, p + 10], f"{_f(f'({total} - {x}) {OVER} {k} = {k * p} {OVER} {k}')}")


def _ops_time(rng: Rng) -> Made:
    start, long = rng.int(7, 19) * 60 + rng.int(1, 11) * 5, rng.int(8, 40) * 5
    end = start + long
    at = [f"{t // 60}:{t % 60:02}" for t in (start, end)]
    first = 60 - start % 60
    if end // 60 == start // 60:
        return _ops_time(rng)
    as_numbers = end // 60 * 100 + end % 60 - start // 60 * 100 - start % 60
    return _rest_is(f"A train leaves at {at[0]} and arrives at {at[1]}. How many minutes does it take?", long, [as_numbers, long + 60, long - 10, long + 10], f"{first} minutes to {start // 60 + 1}:00, and {long - first} more. An hour has 60 minutes, not 100.")


def _ops_posts(rng: Rng) -> Made:
    gap, k, ends = rng.int(2, 12), rng.int(5, 20), rng.int(0, 1)
    ask = f"Trees stand along a path of {gap * k} meters, one every {gap} meters, also at both ends. How many trees are there?" if ends else f"Trees stand around a round lake, one every {gap} meters. The way around is {gap * k} meters long. How many trees are there?"
    why = f"There are {k} gaps, and one tree more than gaps." if ends else f"There are {k} gaps, and in a circle, there are as many trees as gaps."
    return _rest_is(ask, k + ends, [k + 1 - ends, k - 1, k + 2, gap * k - 1], why)


def _ops_two(rng: Rng) -> Made:
    small, more, asked = rng.int(8, 45), rng.int(2, 19), rng.int(0, 1)
    s, right = 2 * small + more, small + asked * more
    return _rest_is(f"Two numbers add up to {s}, and one is {more} more than the other. What's the {'larger' if asked else 'smaller'} one?", right, [small + (1 - asked) * more, s // 2, s - more, right + more],
                    f"Take the {more} away, and two equal parts are left: {_f(f'{s - more} {OVER} 2 = {small}')}." + (f" The larger one has the {more} on top." if asked else ""))


SHORT = "Work it out, and shorten the result if you can:"
BOX = "\\square"
CAKES = ("cake", "pizza", "chocolate bar", "melon")


def _box_over(low: int) -> str:
    return f"\\frac{{{BOX}}}{{{low}}}"


def _part(ask: str, top: int, low: int, wrong: Iterable[tuple[int, int]], why: str) -> Made:
    """A question with a fraction, as short as possible, as its answer."""
    near = [*(w for w in wrong if w[0] > 0 and w[1] > 0), *((top + k, low) for k in range(1, 5))]
    right = _frac_text(top, low)
    return {"prompt": ask, "right": right, "accept": [_slash(top, low)], "match": "math", "form": "simplest", "wrong": _without((_frac_text(*w) for w in near[:-4]), right),
            "more": [_frac_text(*w) for w in near[-4:]], "why": why}


def _mixed_tex(top: int, low: int) -> str:
    """7/4 as 1 3/4, as short as possible."""
    top, low = _lowest(top, low)
    whole, more = divmod(top, low)
    return f"{whole or ''}{_over(more, low)}" if more else str(whole)


def _mixed_part(ask: str, top: int, low: int, wrong: Iterable[tuple[int, int]], why: str) -> Made:
    """A question with a mixed number as its answer. Typed as a fraction, it counts as well."""
    right = _f(_mixed_tex(top, low))
    return {"prompt": ask, "right": right, "accept": [_slash(top, low)], "match": "math", "wrong": _without((_f(_mixed_tex(*w)) for w in wrong if w[0] > 0 and w[1] > 0), right),
            "more": [_f(_mixed_tex(top + k * low, low)) for k in range(1, 5)], "why": why}


def _shorter(top: int, low: int) -> str:
    """The last step, if there is one."""
    return "" if _lowest(top, low)[1] == low else f" Shortened, that's {_frac_text(top, low)}."


def _two_parts(rng: Rng, most: int = 9) -> tuple[int, int, int, int]:
    """Two fractions below 1 that can't be shortened, with different bottoms."""
    a, b = rng.int(1, most - 1), rng.int(2, most)
    c, d = rng.int(1, most - 1), rng.int(2, most)
    fine = a < b and c < d and b != d and math.gcd(a, b) == 1 and math.gcd(c, d) == 1
    return (a, b, c, d) if fine else _two_parts(rng, most)


def _fra_left(rng: Rng) -> Made:
    n, cake = rng.int(5, 12), rng.pick(CAKES)
    k = rng.int(2, n - 1)
    return _part(f"A {cake} is cut into {n} equal pieces, and you eat {k} of them. Which part of the {cake} is left?", n - k, n, [(k, n), (n - k, k), (1, n - k), (k, n + k)],
                 f"{n - k} of the {n} pieces {'is' if n - k == 1 else 'are'} left: {_f(_over(n - k, n))}.{_shorter(n - k, n)}")


def _fra_unit(rng: Rng) -> Made:
    lows = rng.shuffled(range(2, 13))[:4]
    low = min(lows)
    return {"prompt": "Which of these fractions is the largest?", "right": _f(_over(1, low)), "wrong": [_f(_over(1, d)) for d in lows if d != low],
            "why": f"It's one piece each time, and pieces are largest if the whole is cut into only {low}."}


def _fra_share(rng: Rng) -> Made:
    k, n = rng.int(2, 9), rng.int(3, 12)
    if k >= n:
        return _fra_share(rng)
    thing = rng.pick(("liters of juice", "pizzas", "kg of rice", "meters of ribbon"))
    unit = {"pizzas": "How many pizzas", "liters of juice": "How many liters", "kg of rice": "How many kg", "meters of ribbon": "How many meters"}[thing]
    return _part(f"{n} friends share {k} {thing} equally. {unit} does each one get?", k, n, [(n, k), (1, n), (1, k), (k, n + k)], f"{_f(f'{k} {OVER} {n} = {_over(k, n)}')}, because the bar means divided by.{_shorter(k, n)}")


def _fra_wholes(rng: Rng) -> Made:
    low, whole = rng.int(3, 9), rng.int(2, 9)
    more = rng.int(1, low - 1)
    top = whole * low + more
    return _rest_is(f"How many whole ones are in {_f(_over(top, low))}?", whole, [whole + 1, more, top - low, low], f"{_f(f'{whole} {TIMES} {low} = {whole * low}')}, and {more} {'is' if more == 1 else 'are'} left. So it's {_f(f'{whole}{_over(more, low)}')}.")


def _fra_mixed(rng: Rng) -> Made:
    low, whole = rng.int(3, 9), rng.int(1, 9)
    more = rng.int(1, low - 1)
    if whole == more or math.gcd(more, low) > 1:
        return _fra_mixed(rng)
    top = whole * low + more
    return _mixed_part(f"Which mixed number is {_f(_over(top, low))}?", top, low, [(more * low + whole, low), (whole * low + low - more, low), ((whole + 1) * low + more, low)], f"{low} goes into {top} {whole} time{'' if whole == 1 else 's'}, and the rest is {more}. The bottom stays.")


def _fra_top(rng: Rng) -> Made:
    low, whole = rng.int(3, 9), rng.int(2, 9)
    more = rng.int(1, low - 1)
    top = whole * low + more
    return _rest_is(f"Which number is missing? {_f(f'{whole}{_over(more, low)} = {_box_over(low)}')}", top, [whole + more, whole * more, whole * more + low, whole * low], f"The whole ones are {_f(f'{whole} {TIMES} {low} = {whole * low}')} pieces, and there {'is' if more == 1 else 'are'} {more} more.")


def _fra_same(rng: Rng) -> Made:
    low, k = rng.int(2, 9), rng.int(2, 9)
    top = rng.int(1, low - 1)
    return _rest_is(f"Which number is missing? {_f(f'{_over(top, low)} = {_box_over(low * k)}')}", top * k, [top, top + low * k - low, low * k - low + top + 1, top * k + k, k], f"From {low} to {low * k}, it's times {k}. So the top needs times {k}, too: {_f(f'{top} {TIMES} {k}')}.")


def _fra_below(rng: Rng) -> Made:
    low, k = rng.int(3, 9), rng.int(2, 9)
    top = rng.int(2, low)
    if top == low:
        return _fra_below(rng)
    return _rest_is(f"Which number is missing? {_f(f'{_over(top, low)} = {_over(top * k, BOX)}')}", low * k, [low, low + top * k - top, low * k + k, top * k * low], f"From {top} to {top * k}, it's times {k}. So the bottom needs times {k}, too: {_f(f'{low} {TIMES} {k}')}.")


def _fra_shorten(rng: Rng) -> Made:
    low, k = rng.int(3, 12), rng.pick((2, 3, 4, 5, 6, 8, 9, 10, 12))
    top = rng.int(1, low - 1)
    if math.gcd(top, low) > 1:
        return _fra_shorten(rng)
    return _part(f"Shorten {_f(_over(top * k, low * k))} as much as possible.", top, low, [(top + 1, low + 1), (top, low + 1), (low - top, low), (top + 1, low)], f"The largest number that divides both is {k}: {_f(f'{top * k} {OVER} {k} = {top}')} and {_f(f'{low * k} {OVER} {k} = {low}')}.")


def _fra_divisor(rng: Rng) -> Made:
    g, a, b = rng.int(3, 15), rng.int(2, 8), rng.int(2, 8)
    if a >= b or math.gcd(a, b) > 1:
        return _fra_divisor(rng)
    small = next(p for p in (2, 3, 5, 7, 11, 13) if g % p == 0)
    return _rest_is(f"What's the largest number that divides both {g * a} and {g * b}?", g, [small if small < g else 1, (b - a) * g if b - a > 1 else g * a, g * 2, g + 1, a], f"{_f(f'{g * a} = {a} {TIMES} {g}')} and {_f(f'{g * b} = {b} {TIMES} {g}')}, and {a} and {b} have nothing in common.")


def _fra_digits(rng: Rng) -> Made:
    by = rng.pick((3, 9))
    row = [rng.int(12, 109) * by] + [rng.int(12, 109) * by + rng.int(1, by - 1) for _ in range(3)]
    if len(set(row)) < 4:
        return _fra_digits(rng)
    digits = [int(c) for c in str(row[0])]
    return {"prompt": f"Which of these numbers can be divided by {by}?", "right": _f(str(row[0])), "wrong": [_f(str(n)) for n in row[1:]],
            "why": f"Add the digits: {_f(f'''{' + '.join(map(str, digits))} = {sum(digits)}''')}, and {by} goes into that."}


def _fra_minutes(rng: Rng) -> Made:
    low = rng.pick((2, 3, 4, 5, 6, 10, 12, 15, 20))
    top = rng.int(1, low - 1)
    if math.gcd(top, low) > 1:
        return _fra_minutes(rng)
    one = 60 // low
    return _rest_is(f"How many minutes are {_f(_over(top, low))} of an hour?", top * one, [60 - top * one, one, low, top * one + 5, top * 10 + low], f"An hour has 60 minutes, so one part is {_f(f'60 {OVER} {low} = {one}')}.")


def _fra_larger(rng: Rng) -> Made:
    row = []
    while len(row) < 4:
        low = rng.int(3, 12)
        top = rng.int(1, low - 1)
        if math.gcd(top, low) == 1 and all(top * d != n * low for n, d in row):
            row.append((top, low))
    best, common = max(row, key=lambda v: v[0] / v[1]), math.lcm(*(d for _, d in row))
    if common > 120:
        return _fra_larger(rng)
    return {"prompt": f"Which of these fractions is the largest? They all have the common bottom {common}.", "right": _f(_over(*best)), "wrong": [_f(_over(*v)) for v in row if v != best],
            "why": f"With the bottom {common}, the tops are {', '.join(str(n * common // d) for n, d in sorted(row, key=lambda v: v[0] / v[1]))}, from the smallest to the largest."}


def _fra_half(rng: Rng) -> Made:
    more, row = rng.int(0, 1), []
    while len(row) < 4:
        low = rng.int(5, 25)
        off = rng.int(1, 2)
        up = bool(more) != bool(row)
        top = (low + off) // 2 + (low % 2 == 0 and off == 1) if up else (low - off) // 2
        if 2 * top != low and (2 * top > low) == up and all(d != low and n * low != top * d for n, d in row):
            row.append((top, low))
    n, d = row[0]
    return {"prompt": f"Which of these fractions is {'more' if more else 'less'} than a half?", "right": _f(_over(n, d)), "wrong": [_f(_over(*v)) for v in row[1:]],
            "why": f"Twice the top is {2 * n}, and that's {'more' if more else 'less'} than {d}. For the others, it's the other way around."}


def _fra_common(rng: Rng) -> Made:
    a, b = rng.int(2, 15), rng.int(2, 15)
    if a >= b or a * b == math.lcm(a, b) and a * b > 60:
        return _fra_common(rng)
    m = math.lcm(a, b)
    return _rest_is(f"What's the smallest common bottom of {_f(_over(1, a))} and {_f(_over(1, b))}?", m, [a * b, a + b, 2 * m, b, m + b], f"Go through the table of {b}, until {a} fits: {_f(f'{m} = {m // b} {TIMES} {b} = {m // a} {TIMES} {a}')}.")


def _fra_together(rng: Rng) -> Made:
    a, b, shape = rng.int(4, 20), rng.int(4, 24), rng.int(0, 1)
    m = math.lcm(a, b)
    if a >= b or m == b or m > 180:
        return _fra_together(rng)
    ask = (f"One light blinks every {a} seconds, another one every {b} seconds. Now they blink together. After how many seconds does that happen again?",
           f"One bus leaves every {a} minutes, another one every {b} minutes. Now they leave together. After how many minutes does that happen again?")[shape]
    return _rest_is(ask, m, [a * b, a + b, 2 * m, b, m + b], f"It's the smallest number in both tables: {_f(f'{m} = {m // a} {TIMES} {a} = {m // b} {TIMES} {b}')}.")


def _fra_count(rng: Rng) -> Made:
    n, minus = rng.int(5, 15), rng.int(0, 1)
    a, b = rng.int(2, n - 1), rng.int(1, n - 1)
    if minus and a <= b:
        return _fra_count(rng)
    top, sign = (a - b, "-") if minus else (a + b, "+")
    return _part(f"{SHORT} {_f(f'{_over(a, n)} {sign} {_over(b, n)}')}", top, n, [(top, 2 * n), (a * b, n), (top + 1, n), (a + b, n) if minus else (top, n - 1)], f"The pieces are the same, so only count: {_f(_over(top, n))}. The bottom stays.{_shorter(top, n)}")


def _fra_one(rng: Rng) -> Made:
    whole, low = rng.int(1, 6), rng.int(3, 12)
    a = rng.int(1, low - 1)
    if math.gcd(a, low) > 1:
        return _fra_one(rng)
    top = whole * low - a
    before = _over(low, low) if whole == 1 else f"{whole - 1}{_over(low, low)}"
    return _mixed_part(f"Work it out: {_f(f'{whole} - {_over(a, low)}')}", top, low, [(whole * low + low - a, low), ((whole - 1) * low + a, low), (whole * low + a, low), (whole * low - 1, low)], f"Cut a whole one into {low} pieces: {_f(f'{before} - {_over(a, low)}')}.")


def _fra_add(rng: Rng) -> Made:
    a, b, c, d = _two_parts(rng)
    m = math.lcm(b, d)
    p, q = a * m // b, c * m // d
    return _part(f"{SHORT} {_f(f'{_over(a, b)} + {_over(c, d)}')}", p + q, m, [(a + c, b + d), (a + c, m), (a + c, b * d), (a * c, b * d)], f"Equal pieces first: {_f(f'{_over(p, m)} + {_over(q, m)} = {_over(p + q, m)}')}.{_shorter(p + q, m)}")


def _fra_subtract(rng: Rng) -> Made:
    a, b, c, d = _two_parts(rng)
    m = math.lcm(b, d)
    p, q = a * m // b, c * m // d
    if p <= q:
        return _fra_subtract(rng)
    return _part(f"{SHORT} {_f(f'{_over(a, b)} - {_over(c, d)}')}", p - q, m, [(abs(a - c), abs(b - d)), (abs(a - c), m), (p + q, m), (p - q, b + d)], f"Equal pieces first: {_f(f'{_over(p, m)} - {_over(q, m)} = {_over(p - q, m)}')}.{_shorter(p - q, m)}")


def _fra_mixadd(rng: Rng) -> Made:
    (a, b, c, d), w, v = _two_parts(rng, 6), rng.int(1, 6), rng.int(1, 6)
    m = math.lcm(b, d)
    p, q = a * m // b, c * m // d
    top = (w + v) * m + p + q
    more = f" The parts are more than a whole, so 1 goes to the {w + v}." if p + q > m else " That's one more whole." if p + q == m else ""
    return _mixed_part(f"Work it out: {_f(f'{w}{_over(a, b)} + {v}{_over(c, d)}')}", top, m, [((w + v) * (b + d) + a + c, b + d), (top - m, m), (top + 1, m), (w * v * m + p + q, m), (top - 1, m)],
                       f"The whole ones are {w + v}, and the parts are {_f(f'{_over(p, m)} + {_over(q, m)} = {_over(p + q, m)}')}.{more}")


def _fra_mixsub(rng: Rng) -> Made:
    n, w, v = rng.int(3, 9), rng.int(3, 9), rng.int(1, 7)
    a, b = rng.int(1, n - 2), rng.int(2, n - 1)
    if a >= b or w - v < 2 or math.gcd(a, n) > 1 or math.gcd(b, n) > 1:
        return _fra_mixsub(rng)
    top = (w - v) * n + a - b
    return _mixed_part(f"Work it out: {_f(f'{w}{_over(a, n)} - {v}{_over(b, n)}')}", top, n, [((w - v) * n + b - a, n), (top + n, n), ((w - v - 1) * n + b - a, n), (top - n, n), (top + 1, n)],
                       f"There aren't enough pieces, only {a}, so break up a whole one: {_f(f'{w - 1}{_over(a + n, n)} - {v}{_over(b, n)}')}.{_shorter(a + n - b, n) and ' Shorten at the end.'}")


def _fra_of(rng: Rng) -> Made:
    low, one = rng.int(3, 10), rng.int(3, 15)
    top = rng.int(2, low - 1)
    n = low * one
    if math.gcd(top, low) > 1:
        return _fra_of(rng)
    return _rest_is(f"What's {_f(_over(top, low))} of {n}?", top * one, [one, n - top * one, n - top, n // top if n % top == 0 else top * one + top, (top + 1) * one], f"One part is {_f(f'{n} {OVER} {low} = {one}')}, and you need {top} of them.")


def _fra_times(rng: Rng) -> Made:
    a, b, c, d = _two_parts(rng)
    return _part(f"{SHORT} {_f(f'{_over(a, b)} {TIMES} {_over(c, d)}')}", a * c, b * d, [(a * d, b * c), (a + c, b + d), (a * c, b + d), (a * c, math.lcm(b, d))], f"Top times top, bottom times bottom: {_f(_over(a * c, b * d))}.{_shorter(a * c, b * d)}")


def _fra_whole(rng: Rng) -> Made:
    k, low = rng.int(2, 9), rng.int(3, 11)
    top = rng.int(1, low - 1)
    if math.gcd(top, low) > 1:
        return _fra_whole(rng)
    return _part(f"{SHORT} {_f(f'{k} {TIMES} {_over(top, low)}')}", k * top, low, [(k * top, k * low), (k + top, low), (top, k * low), (k * low + top, low)], f"Only the top is multiplied: {_f(_over(k * top, low))}. {k} times as many pieces of the same size.{_shorter(k * top, low)}")


def _fra_back(rng: Rng) -> Made:
    low, one = rng.int(3, 10), rng.int(3, 12)
    top = rng.int(2, low - 1)
    if math.gcd(top, low) > 1:
        return _fra_back(rng)
    return _rest_is(f"{_f(_over(top, low))} of a number is {top * one}. What's the number?", low * one, [one, top * top * one // low, top * one + low, top * top * one, low * one + one], f"{top * one} is {top} parts, so one part is {one}. The whole number has {low} of them.")


def _fra_mixtimes(rng: Rng) -> Made:
    w, v, b, d = rng.int(1, 4), rng.int(1, 4), rng.int(2, 6), rng.int(2, 6)
    a, c = rng.int(1, b - 1), rng.int(1, d - 1)
    if math.gcd(a, b) > 1 or math.gcd(c, d) > 1:
        return _fra_mixtimes(rng)
    p, q = w * b + a, v * d + c
    return _mixed_part(f"Work it out: {_f(f'{w}{_over(a, b)} {TIMES} {v}{_over(c, d)}')}", p * q, b * d, [(w * v * b * d + a * c, b * d), (p * q + b * d, b * d), (p * d + q * b, b * d), (p * q + 1, b * d)],
                       f"Turn both into fractions: {_f(f'{_over(p, b)} {TIMES} {_over(q, d)} = {_over(p * q, b * d)}')}.")


def _fra_fits(rng: Rng) -> Made:
    k, low = rng.int(2, 9), rng.int(2, 9)
    return _rest_is(f"How often does {_f(_over(1, low))} fit into {k}?", k * low, [low, k + low, k * low + k, k * low - 1], f"{_f(f'{k} {OVER} {_over(1, low)} = {k} {TIMES} {low}')}, because it fits {low} times into each whole one.")


def _fra_divide(rng: Rng) -> Made:
    a, b, c, d = _two_parts(rng)
    return _part(f"{SHORT} {_f(f'{_over(a, b)} {OVER} {_over(c, d)}')}", a * d, b * c, [(a * c, b * d), (b * c, a * d), (a + d, b + c), (b * d, a * c)], f"Turn the second one around: {_f(f'{_over(a, b)} {TIMES} {_over(d, c)} = {_over(a * d, b * c)}')}.{_shorter(a * d, b * c)}")


def _fra_reciprocal(rng: Rng) -> Made:
    low, shape = rng.int(2, 9), rng.int(0, 2)
    top = 1 if shape == 0 else rng.int(1, low - 1)
    if math.gcd(top, low) > 1 or shape == 1 and top == 1:
        return _fra_reciprocal(rng)
    if shape == 0:
        return _part(f"What's the reciprocal of {low}?", 1, low, [(low, 1), (low - 1, low), (2, low), (1, low + 1)], f"{low} is {_f(_over(low, 1))}. Turned around, it's {_f(_over(1, low))}.")
    if shape == 1:
        return _part(f"What's the reciprocal of {_f(_over(top, low))}?", low, top, [(top, low), (low - top, low), (1, low), (1, top)], f"Turn it around. {_f(f'{_over(top, low)} {TIMES} {_over(low, top)} = 1')}")
    w = rng.int(1, 5)
    n = w * low + top
    return _part(f"What's the reciprocal of {_f(f'{w}{_over(top, low)}')}?", low, n, [(n, low), (w * top + low, top), (low, top), (top, n)], f"Write it as a fraction first: {_f(_over(n, low))}. Then turn it around.")


def _fra_glasses(rng: Rng) -> Made:
    k, low, thing = rng.int(2, 9), rng.int(3, 8), rng.int(0, 1)
    top = rng.int(2, low - 1)
    if math.gcd(top, low) > 1 or k * low % top == 0:
        return _fra_glasses(rng)
    ask = (f"You have {k} liters of juice, and a glass holds {_f(_over(top, low))} liter. How many glasses can you fill to the top?",
           f"You have {k} meters of ribbon, and a bow takes {_f(_over(top, low))} meter. How many bows can you make?")[thing]
    n = k * low // top
    return _rest_is(ask, n, [n + 1, k * low, k * top // low, n - 1], f"{_f(f'{k} {OVER} {_over(top, low)} = {k} {TIMES} {_over(low, top)} = {_mixed_tex(k * low, top)}')}, and only the full ones count.")


def _fra_factor(rng: Rng) -> Made:
    a, b, c, d = _two_parts(rng, 7)
    return _part(f"Which number is missing? {_f(f'{_over(a, b)} {TIMES} {BOX} = {_over(c, d)}')}", c * b, d * a, [(a * c, b * d), (a * d, b * c), (c, a) if c > a else (a, c), (b, d)], f"Undo the times: {_f(f'{_over(c, d)} {OVER} {_over(a, b)} = {_over(c, d)} {TIMES} {_over(b, a)}')}.")


def _fra_rest(rng: Rng) -> Made:
    a, b, one = rng.int(2, 6), rng.int(2, 6), rng.int(2, 12)
    n = a * b * one
    left = (a - 1) * (b - 1) * one
    rest = n - n // a
    return _rest_is(f"You have {n} euros. You spend {_f(_over(1, a))} of it on a present, and {_f(_over(1, b))} of the rest on lunch. How many euros are left?", left, [n - n // a - n // b, rest, rest // b, n // a, left + one],
                    f"After the present, {rest} euros are left. Lunch costs {_f(_over(1, b))} of these {rest}, and that's {rest // b}.")


def _fra_way(rng: Rng) -> Made:
    low, one = rng.int(4, 9), rng.int(2, 15)
    top = rng.int(1, low - 2)
    if math.gcd(top, low) > 1:
        return _fra_way(rng)
    left = (low - top) * one
    return _rest_is(f"After {_f(_over(top, low))} of a trip, there are {left} km left. How many km long is the trip?", low * one, [top * one, left + top, left * low, one, low * one + left],
                    f"The {left} km are the other {low - top} of {low} parts. One part is {one} km.")


def _fra_taps(rng: Rng) -> Made:
    a, b = rng.int(2, 9), rng.int(3, 12)
    if a >= b:
        return _fra_taps(rng)
    return _part(f"One tap fills a tub in {a} hours, another one in {b} hours. Both are open. Which part of the tub do they fill in one hour?", a + b, a * b, [(1, a + b), (2, a + b), (1, a * b), (a * b, a + b)],
                 f"The first one fills {_f(_over(1, a))} in an hour, the second one {_f(_over(1, b))}: {_f(f'{_over(1, a)} + {_over(1, b)} = {_frac(a + b, a * b)}')}.")


def _fra_amount(rng: Rng) -> Made:
    kg, low, share = rng.int(2, 6), rng.int(3, 8), rng.int(0, 1)
    top = rng.int(1, low - 1)
    if math.gcd(top, low) > 1:
        return _fra_amount(rng)
    part, other = kg * low - top, kg * (low - top)
    right, wrong = (other, part) if share else (part, other)
    what = f"{_f(_over(top, low))} of it" if share else f"{_f(_over(top, low))} kg"
    why = f"It's a share: {_f(f'{_over(top, low)} {TIMES} {kg} = {_frac(top * kg, low)}')} kg are gone." if share else f"It's an amount: {_f(f'{kg} - {_over(top, low)}')}."
    return _mixed_part(f"A bag holds {kg} kg of flour, and you use {what}. How many kg are left?", right, low, [(wrong, low), (kg * top, low), (right + 1, low), (low - top, low)], why)


PLACE_NAMES = ("ones", "tenths", "hundredths", "thousandths")
WARES = ("apples", "cherries", "cheese", "olives", "tomatoes")


def _decimal(n: int, places: int) -> str:
    """n tenths, hundredths and so on as a decimal, without zeros at its end."""
    whole, rest = divmod(n, 10 ** places)
    tail = str(rest).zfill(places).rstrip("0") if rest else ""
    return f"{whole}.{tail}" if tail else str(whole)


def _money(cents: int) -> str:
    """An amount of money, always with two digits after the point."""
    return f"{cents // 100}.{cents % 100:02d}"


def _decimal_is(ask: str, n: int, places: int, wrong: Iterable[tuple[int, int]], why: str) -> Made:
    """A question with a decimal as its answer."""
    right = _decimal(n, places)
    return {"prompt": ask, "right": _f(right), "accept": [right], "match": "math", "wrong": _without((_f(_decimal(*w)) for w in wrong if w[0] > 0), _f(right)),
            "more": [_f(_decimal(n + k, places)) for k in range(1, 5)], "why": why}


def _no_zero_end(rng: Rng, low: int, high: int) -> int:
    """A whole number that doesn't end in 0, so that all its digits after the point count."""
    n = rng.int(low, high)
    return n if n % 10 else _no_zero_end(rng, low, high)


def _dcm_worth(rng: Rng) -> Made:
    digits = rng.shuffled(range(1, 10))[:5]
    at = rng.int(1, 3)
    d, n = digits[at + 1], int("".join(map(str, digits)))
    return _decimal_is(f"What's the {d} worth in {_decimal(n, 3)}?", d, at, [(d, 0), (d, at + 1), (d, at - 1), (d, at % 3 + 1), (d * 10, 0)], f"It's at place {at} after the point, so it counts {PLACE_NAMES[at]}.")


def _dcm_read(rng: Rng) -> Made:
    whole, places = rng.int(0, 19), rng.int(2, 3)
    tail = _no_zero_end(rng, 1, 10 ** places - 1)
    text = str(tail).zfill(places)
    said = " ".join(SMALL_WORDS[int(c)] for c in text)
    n = whole * 10 ** places + tail
    return _decimal_is(f"Write it with digits: {SMALL_WORDS[whole]} point {said}.", n, places, [(n, places - 1), (n, places + 1), (whole * 10 ** places + int(text[::-1]), places), (whole * 10 ** (places + 1) + tail, places + 1), (n + 1, places)],
                       "After the point, there's one digit for each word.")


def _dcm_same(rng: Rng) -> Made:
    whole, tail = rng.int(1, 9), rng.int(1, 9)
    zeros = rng.int(1, 2)
    right = f"{whole}.{tail}"
    return {"prompt": f"Which of these is the same number as {right}?", "right": _f(right + "0" * zeros), "wrong": [_f(f"{whole}.0{tail}"), _f(f"{whole}0.{tail}"), _f(f"{whole}.{tail}0{tail}")],
            "why": "Zeros at the end, after the point, change nothing. Everywhere else, they push digits to another place."}


def _dcm_cents(rng: Rng) -> Made:
    euros, cents = rng.int(2, 40), rng.int(1, 9)
    return _decimal_is(f"{euros} euros and {cents} cent{'' if cents == 1 else 's'}: how many euros is that, written with a point?", euros * 100 + cents, 2, [(euros * 10 + cents, 1), (euros * 1000 + cents, 3), (euros * 100 + cents * 11, 2), (euros + cents, 0)],
                       f"{cents} cent{' is' if cents == 1 else 's are'} {cents} hundredth{'' if cents == 1 else 's'} of a euro, and there are no tenths.")


def _dcm_join(rng: Rng) -> Made:
    a, b, c, gap = rng.int(1, 9), rng.int(1, 9), rng.int(1, 9), rng.int(0, 1)
    if gap:
        return _decimal_is(f"Work it out: {_f(f'{a} + {_decimal(b, 2)} + {_decimal(c, 3)}')}", a * 1000 + b * 10 + c, 3, [(a * 100 + b * 10 + c, 2), (a * 1000 + b * 100 + c, 3), (a * 100 + b + c, 2), (a * 1000 + c * 10 + b, 3)], "There are no tenths, so a 0 comes first after the point.")
    return _decimal_is(f"Work it out: {_f(f'{a} + {_decimal(b, 1)} + {_decimal(c, 3)}')}", a * 1000 + b * 100 + c, 3, [(a * 100 + b * 10 + c, 2), (a * 1000 + b * 10 + c, 3), (a * 10 + b + c, 1), (a * 1000 + c * 100 + b, 3)], "There are no hundredths, so a 0 holds their place.")


def _dcm_parts(rng: Rng) -> Made:
    n, places = _no_zero_end(rng, 11, 99), rng.int(1, 2)
    right = n * 10 if places == 1 else n * 100
    unit = ("tenths", "hundredths", "thousandths")[places]
    return _rest_is(f"How many {unit} are the same as {_decimal(n, 1)}?", right, [n, right * 10, n * 1000 if places == 1 else n * 10, n // 10, right + 1], f"Write it with {places + 1} digits after the point: {n // 10}.{n % 10}{'0' * places}.")


def _dcm_largest(rng: Rng) -> Made:
    whole, small = rng.int(0, 9), rng.int(0, 1)
    top = rng.int(3, 7)
    row = [(whole * 10 + top, 1), (whole * 100 + top, 2), ((whole * 10 + top - 1) * 100 + rng.int(51, 99), 3), ((whole * 10 + top - 2) * 100 + rng.int(11, 99), 3)]
    if small:
        return {"prompt": "Which of these numbers is the smallest?", "right": _f(_decimal(*row[1])), "wrong": [_f(_decimal(*v)) for v in (row[0], row[2], row[3])],
                "why": "The whole numbers are the same, so the tenths decide, and only this one has 0 of them."}
    return {"prompt": "Which of these numbers is the largest?", "right": _f(_decimal(*row[0])), "wrong": [_f(_decimal(*v)) for v in row[1:]],
            "why": f"The whole numbers are the same, so the tenths decide, and only this one has {top} of them. How many digits there are doesn't matter."}


def _dcm_middle(rng: Rng) -> Made:
    n, places = rng.int(1, 98), rng.int(1, 2)
    return _decimal_is(f"Which number is exactly in the middle between {_decimal(n, places)} and {_decimal(n + 1, places)}?", n * 10 + 5, places + 1, [(n * 10 + 5, places), (n * 100 + 5, places + 2), (n * 10 + 1, places + 1), (n * 10 + 15, places + 1)],
                       f"With one more digit, they are {n * 10 // 10 ** (places + 1)}.{str(n * 10 % 10 ** (places + 1)).zfill(places + 1)} and {(n * 10 + 10) // 10 ** (places + 1)}.{str((n * 10 + 10) % 10 ** (places + 1)).zfill(places + 1)}.")


def _dcm_round(rng: Rng) -> Made:
    n, places = _no_zero_end(rng, 1001, 99999), rng.int(1, 2)
    unit = 10 ** (4 - places)
    rounded = (n + unit // 2) // unit
    if rounded % 10 == 0:
        return _dcm_round(rng)
    digit = n // (unit // 10) % 10
    down = n // unit
    return _decimal_is(f"Round {_decimal(n, 4)} to {places} digit{'' if places == 1 else 's'} after the point.", rounded, places, [(down + 1 if rounded == down else down, places), (rounded + 1, places), ((n + unit * 5) // (unit * 10), places - 1), ((n + unit // 20) // (unit // 10), places + 1)],
                       f"The next digit is {'an' if digit == 8 else 'a'} {digit}, so it {'stays as it is' if digit < 5 else 'goes up'}.")


def _dcm_ribbon(rng: Rng) -> Made:
    piece, length = _no_zero_end(rng, 11, 95), rng.int(3, 9)
    count = length * 100 // piece
    if length * 100 % piece == 0:
        return _dcm_ribbon(rng)
    return _rest_is(f"A ribbon is {length} m long. How many whole pieces of {_decimal(piece, 2)} m can you cut from it?", count, [count + 1, count - 1, count * 10, length * piece // 100], f"{_f(f'{length * 100} {OVER} {piece}')} is {count}, and {length * 100 - count * piece} cm are left. That's too short for another piece.")


def _dcm_fraction(rng: Rng) -> Made:
    places = rng.int(1, 3)
    n = _no_zero_end(rng, 2, 10 ** min(places, 2) - 1) * (5 if places == 3 else 1)
    if n >= 10 ** places or n % 10 == 0:
        return _dcm_fraction(rng)
    low = 10 ** places
    return _part(f"Write {_decimal(n, places)} as a fraction, as short as possible.", n, low, [(n, low // 10), (n, low * 10), (1, n), (low - n, low)],
                 f"{places} digit{'' if places == 1 else 's'} after the point, so these are {PLACE_NAMES[places]}: {_f(_over(n, low))}.{_shorter(n, low)}")


def _dcm_point(rng: Rng) -> Made:
    low, places = rng.pick(((2, 1), (4, 2), (5, 1), (8, 3), (20, 2), (25, 2), (40, 3), (50, 2)))
    top, whole = rng.int(1, low - 1), rng.int(0, 3)
    if math.gcd(top, low) > 1:
        return _dcm_point(rng)
    n = (whole * low + top) * 10 ** places // low
    k = 10 ** places // low
    made = _decimal_is(f"Write {_f(f'''{whole or ''}{_over(top, low)}''')} as a decimal.", n, places, [(n, places + 1), (whole * 10 ** len(str(low)) + low, len(str(low))), (whole * 10 ** len(str(top)) + top, len(str(top))), (whole * 100 + top * 10 + low, 2), (n + 1, places)],
                       f"Make the bottom {10 ** places}, with times {k}: {_f(f'{_over(top, low)} = {_over(top * k, 10 ** places)}')}.")
    right = _decimal(n, places)
    del made["match"]
    return {**made, "accept": [right, right[1:]] if right[0] == "0" else [right]}


def _dcm_ends(rng: Rng) -> Made:
    fine, other = rng.pick((8, 16, 20, 25, 40, 50)), rng.shuffled((3, 6, 7, 9, 11, 12, 13, 14, 15, 18))[:3]
    stops = rng.int(0, 1)
    if stops:
        return {"prompt": "Which of these fractions is a decimal that ends?", "right": _f(_over(1, fine)), "wrong": [_f(_over(1, d)) for d in other],
                "why": f"{fine} is made only of 2s and 5s, so the fraction can get a bottom such as 100 or 1000. The others have another prime number in the bottom."}
    row = rng.shuffled((4, 5, 8, 10, 16, 20, 25, 40, 50))[:3]
    return {"prompt": "Which of these fractions is a decimal that never ends?", "right": _f(_over(1, other[0])), "wrong": [_f(_over(1, d)) for d in row],
            "why": f"{other[0]} isn't made only of 2s and 5s. So the rests of the division come again and again."}


def _dcm_repeat(rng: Rng) -> Made:
    two = rng.int(0, 1)
    n = rng.int(1, 98) if two else rng.int(1, 8)
    if two and n % 11 == 0:
        return _dcm_repeat(rng)
    group, low = str(n).zfill(1 + two), 99 if two else 9
    return _part(f"Which fraction is 0.{group * 3}…? Write it as short as possible.", n, low, [(n, low + 1), (n, (low + 1) * 10), (n, 9 if two else 99), (n + 1, low)],
                 f"{'Two digits repeat' if two else 'One digit repeats'}, so it's {n} above {low}.{_shorter(n, low)}")


def _dcm_add(rng: Rng) -> Made:
    a, b = _no_zero_end(rng, 11, 299), _no_zero_end(rng, 101, 1999)
    n = a * 10 + b
    return _decimal_is(f"Work it out: {_f(f'{_decimal(a, 1)} + {_decimal(b, 2)}')}", n, 2, [(a + b, 2), (a + b, 1), (n - 100, 2), (n + 10, 2), (n - 10, 2)], f"Points below each other: {_f(f'{a // 10}.{a % 10}0 + {_decimal(b, 2)}')}.")


def _dcm_tenths(rng: Rng) -> Made:
    a, b = rng.int(3, 9), rng.int(3, 9)
    if a + b < 11:
        return _dcm_tenths(rng)
    return _decimal_is(f"Work it out: {_f(f'0.{a} + 0.{b}')}", a + b, 1, [(a + b, 2), (a + b + 1, 1), (a * b, 1), (a + b, 3)], f"{a} tenths and {b} tenths are {a + b} tenths, and 10 of them are a whole.")


def _dcm_subtract(rng: Rng) -> Made:
    a, b = _no_zero_end(rng, 21, 199), _no_zero_end(rng, 101, 1899)
    n = a * 10 - b
    if n < 11 or n % 10 == 0:
        return _dcm_subtract(rng)
    return _decimal_is(f"Work it out: {_f(f'{_decimal(a, 1)} - {_decimal(b, 2)}')}", n, 2, [(n + 100, 2), (n + 10, 2), (abs(a - b), 2), (n + 2 * (b % 10), 2), (n - 10, 2)], f"Fill up with a zero, so that there's something to take away from: {_f(f'{a // 10}.{a % 10}0 - {_decimal(b, 2)}')}.")


def _dcm_whole(rng: Rng) -> Made:
    k, places = rng.int(1, 20), rng.int(1, 2)
    b = _no_zero_end(rng, 1, k * 10 ** places - 1)
    n = k * 10 ** places - b
    return _decimal_is(f"Work it out: {_f(f'{k} - {_decimal(b, places)}')}", n, places, [(n + 10 ** places, places), (n + 10 ** (places - 1), places), (k * 10 ** places + b, places), (abs(k - b), places), (n + 1, places)],
                       f"Write {k} as {k}.{'0' * places}. Check it: {_f(f'{_decimal(n, places)} + {_decimal(b, places)} = {k}')}.")


def _dcm_change(rng: Rng) -> Made:
    bill = rng.pick((10, 20, 50))
    cents = _no_zero_end(rng, 101, bill * 100 - 101)
    n = bill * 100 - cents
    more, euros = (100 - cents % 100), cents // 100 + 1
    return _decimal_is(f"You buy something for {_money(cents)} euros and pay with a {bill} euro bill. How many euros do you get back?", n, 2, [(n + 100, 2), (n + 10, 2), (n - 100, 2), (bill * 100 + cents, 2), (n + 1, 2)], f"Count up: {more} cent{'' if more == 1 else 's'} to {euros} euros, and {bill - euros} to {bill}.")


def _dcm_missing(rng: Rng) -> Made:
    a, n = _no_zero_end(rng, 11, 99), _no_zero_end(rng, 11, 99)
    return _decimal_is(f"Which number is missing? {_f(f'{BOX} + {_decimal(a, 1)} = {_decimal(a + n, 1)}')}", n, 1, [(2 * a + n, 1), (n + 10, 1), (n - 1, 1), (n, 2)], f"Undo the plus: {_f(f'{_decimal(a + n, 1)} - {_decimal(a, 1)} = {_decimal(n, 1)}')}.")


def _dcm_up(rng: Rng) -> Made:
    n, places, zeros = _no_zero_end(rng, 11, 999), rng.int(1, 3), rng.int(1, 3)
    if n < 10 ** (places - 1):
        return _dcm_up(rng)
    right = n * 10 ** zeros
    return _decimal_is(f"Work it out: {_f(f'{10 ** zeros} {TIMES} {_decimal(n, places)}')}", right, places, [(right * 10, places), (right, places + 1), (n, places), (right, places + 2)], f"The number gets larger, so the point moves {zeros} place{'' if zeros == 1 else 's'} to the right.")


def _dcm_down(rng: Rng) -> Made:
    n, places, zeros = _no_zero_end(rng, 11, 999), rng.int(0, 2), rng.int(1, 3)
    return _decimal_is(f"Work it out: {_f(f'{_decimal(n, places)} {OVER} {10 ** zeros}')}", n, places + zeros, [(n, places + zeros + 1), (n, places + zeros - 1), (n * 10 ** zeros, places), (n, places + zeros + 2)], f"The number gets smaller, so the point moves {zeros} place{'' if zeros == 1 else 's'} to the left.")


def _dcm_times(rng: Rng) -> Made:
    a, b, p, q = _no_zero_end(rng, 2, 29), rng.int(2, 9), rng.int(1, 2), rng.int(1, 2)
    if p + q > 3:
        return _dcm_times(rng)
    return _decimal_is(f"Work it out: {_f(f'{_decimal(a, p)} {TIMES} {_decimal(b, q)}')}", a * b, p + q, [(a * b, p + q - 1), (a * b, p + q + 1), (a + b, p + q), (a * b + a, p + q)], f"{_f(f'{a} {TIMES} {b} = {a * b}')}, and there are {p + q} digits after the points.")


def _dcm_digits(rng: Rng) -> Made:
    a, b, p, q = _no_zero_end(rng, 12, 99), _no_zero_end(rng, 12, 99), rng.int(1, 2), rng.int(0, 2)
    if a * b % 10 == 0:
        return _dcm_digits(rng)
    n, k = a * b, p + q
    return _decimal_is(f"You know that {_f(f'{a} {TIMES} {b} = {n}')}. Use it to work out {_f(f'{_decimal(a, p)} {TIMES} {_decimal(b, q)}')}.", n, k, [(n, k + 1), (n, k - 1), (n, k + 2), (n * 10, 0)], f"There {'is 1 digit' if k == 1 else f'are {k} digits'} after the points together, so the answer has {k}, too.")


def _dcm_kilo(rng: Rng) -> Made:
    price, grams, ware = _no_zero_end(rng, 12, 99), rng.pick((2, 3, 4, 6, 7, 8, 9, 12, 14, 15, 18, 25)), rng.pick(WARES)
    n = price * grams
    return _decimal_is(f"A kilo of {ware} costs {_money(price * 10)} euros. How many euros do {_decimal(grams, 1)} kg cost?", n, 2, [(n, 1), (n, 3), (price + grams, 1), (n + price, 2)], f"{_f(f'{_decimal(grams, 1)} {TIMES} {_decimal(price, 1)} = {_decimal(n, 2)}')}. For {_decimal(grams, 1)} kg, it has to be {'less' if grams < 10 else 'more'} than the price of a kilo.")


def _dcm_units(rng: Rng) -> Made:
    big, small, zeros = rng.pick((("m", "cm", 2), ("km", "m", 3), ("kg", "g", 3), ("liters", "ml", 3), ("cm", "mm", 1), ("m", "mm", 3)))
    n, places, up = _no_zero_end(rng, 11, 999), rng.int(1, 2), rng.int(0, 1)
    if up:
        k = n * 10 ** zeros
        return _decimal_is(f"How many {small} are {_decimal(n, places)} {big}?", k, places, [(k * 10, places), (k, places + 1), (n, places + zeros), (k, places + 2)], f"{'Each liter has' if big == 'liters' else f'1 {big} has'} {10 ** zeros} {small}, and you need more of the smaller unit. So it's times {10 ** zeros}.")
    return _decimal_is(f"How many {big} are {n} {small}?", n, zeros, [(n, zeros + 1), (n, zeros - 1), (n * 10 ** zeros, 0), (n, zeros + 2)], f"{'A liter takes' if big == 'liters' else f'1 {big} takes'} {10 ** zeros} {small}, and you need fewer of the larger unit. So it's divided by {10 ** zeros}.")


def _dcm_share(rng: Rng) -> Made:
    b, n, places = rng.int(2, 9), _no_zero_end(rng, 12, 199), rng.int(1, 2)
    a = b * n
    if a % 10 == 0:
        return _dcm_share(rng)
    return _decimal_is(f"Work it out: {_f(f'{_decimal(a, places)} {OVER} {b}')}", n, places, [(n, places + 1), (n, places - 1), (n + 1, places), (n + 10, places), (n * 10 + 5, places + 1)], f"Divide as always, and write the point when you get to it. Check it: {_f(f'{b} {TIMES} {_decimal(n, places)} = {_decimal(a, places)}')}.")


def _dcm_divisor(rng: Rng) -> Made:
    b, n, p, q = rng.int(2, 12), _no_zero_end(rng, 2, 60), rng.int(1, 2), rng.int(0, 1)
    a = b * n
    if b == 10 or a % 10 == 0:
        return _dcm_divisor(rng)
    one, two = _decimal(a, p + q), _decimal(b, p)
    return _decimal_is(f"Work it out: {_f(f'{one} {OVER} {two}')}", n, q, [(n, q + 1), (n * 10, q), (n, q + 2), (n + 1, q)], f"Move both points by {p} place{'' if p == 1 else 's'}: {_f(f'{_decimal(a, q)} {OVER} {b} = {_decimal(n, q)}')}.")


def _dcm_fits(rng: Rng) -> Made:
    part, whole = rng.pick(((25, "a quarter"), (5, "a twentieth"), (20, "a fifth"), (50, "a half"), (10, "a tenth"))), rng.int(2, 15)
    n = whole * 100 // part[0]
    return _rest_is(f"How often does {_decimal(part[0], 2)} fit into {whole}?", n, [whole * part[0] // 100, n * 10, whole, n + whole, whole + part[0]], f"It's {part[1]}, so it fits {100 // part[0]} times into each whole one: {_f(f'{whole} {TIMES} {100 // part[0]} = {n}')}.")


def _dcm_one(rng: Rng) -> Made:
    count, cents = rng.pick((4, 5, 6, 8, 10, 12)), rng.int(5, 39) * 5
    total = count * cents
    return _decimal_is(f"{count} cans cost {_money(total)} euros. How many euros does one can cost?", cents, 2, [(cents, 1), (cents, 3), (cents + 10, 2), (total * count, 2), (cents - 5, 2)], f"{_f(f'{_decimal(total, 2)} {OVER} {count} = {_decimal(cents, 2)}')}, or {cents} cents.")


def _dcm_cheaper(rng: Rng) -> Made:
    a, b = rng.pick((3, 4, 5, 6)), rng.pick((7, 8, 9, 10, 12))
    one, off, large = rng.int(40, 180), rng.int(2, 15), rng.int(0, 1)
    p, q = (one + off, one) if large else (one, one + off)
    n = min(p, q)
    return _decimal_is(f"{a} rolls cost {_money(a * p)} euros, and {b} rolls of the same kind cost {_money(b * q)} euros. How many euros does one roll cost in the cheaper pack?", n, 2, [(max(p, q), 2), (n, 1), (off, 2), (p + q, 2)],
                       f"One roll costs {_money(p)} euros in the small pack and {_money(q)} euros in the large one.")


def _dcm_million(rng: Rng) -> Made:
    n, places, (word, zeros) = _no_zero_end(rng, 11, 99), rng.int(1, 2), rng.pick((("thousand", 3), ("million", 6), ("billion", 9)))
    right = n * 10 ** (zeros - places)
    return _rest_is(f"Write {_decimal(n, places)} {word} with all its digits.", right, [right * 10, right // 10, right * 100, n], f"One {word} has {zeros} zeros, so the point moves {zeros} places to the right: {_with_comma(right)}.")


def _dcm_exponent(rng: Rng) -> Made:
    n, power, small = _no_zero_end(rng, 11, 99), rng.int(2, 9), rng.int(0, 1)
    if small:
        d = n % 10
        k = min(power, 6)
        return _rest_is(f"Which number is missing? {_f(f'{_decimal(d, k)} = {d} {TIMES} 10^{{-{BOX}}}')}", k, [k - 1, k + 1, k + 2, k + 3], f"The {d} is at place {k} after the point.")
    whole = n * 10 ** (power - 1)
    return _rest_is(f"Which exponent is missing? {_f(f'{whole} = {_decimal(n, 1)} {TIMES} 10^{{{BOX}}}')}", power, [power - 1, power + 1, power + 2, power - 2], f"From behind the {n // 10} to the end, the point moves {power} places.")


def _dcm_minutes(rng: Rng) -> Made:
    tenths, back = _no_zero_end(rng, 1, 49), rng.int(0, 1)
    if back:
        return _decimal_is(f"How many hours are {tenths * 6} minutes? Give a decimal.", tenths, 1, [(tenths * 6, 2), (tenths, 2), (tenths * 6, 1), (tenths + 5, 1)], f"An hour has 60 minutes: {_f(f'{tenths * 6} {OVER} 60 = {_decimal(tenths, 1)}')}.")
    right = tenths * 6
    return _rest_is(f"How many minutes are {_decimal(tenths, 1)} hours?", right, [tenths * 10, tenths, tenths // 10 * 60 + tenths % 10, right + 10], f"An hour has 60 minutes, not 100: {_f(f'{_decimal(tenths, 1)} {TIMES} 60 = {right}')}.")


def _dcm_trip(rng: Rng) -> Made:
    tenths, speed, ask = rng.pick((5, 15, 25, 35, 12, 14, 18, 22)), rng.int(3, 12) * 10, rng.int(0, 1)
    way = tenths * speed // 10
    if ask:
        return _decimal_is(f"A car goes {speed} km in an hour. How many hours does it need for {way} km?", tenths, 1, [(tenths, 2), (tenths + 5, 1), (tenths, 0), (way - speed if way > speed else speed, 1)], f"How often do {speed} km fit into {way} km? {_f(f'{way} {OVER} {speed} = {_decimal(tenths, 1)}')}")
    return _rest_is(f"A car goes {speed} km in an hour. How many km does it go in {_decimal(tenths, 1)} hours?", way, [speed * tenths, speed + tenths, way + speed // 2, way + 10], f"{_f(f'{_decimal(tenths, 1)} {TIMES} {speed} = {way}')}")


def _dcm_shop(rng: Rng) -> Made:
    count, each, pen, bill = rng.int(2, 5), rng.int(11, 39) * 5, rng.int(5, 39) * 10, rng.pick((10, 20))
    cost = count * each + pen
    n = bill * 100 - cost
    if n < 50 or n % 100 == 0:
        return _dcm_shop(rng)
    return _decimal_is(f"You buy {count} notebooks for {_money(each)} euros each and a pen for {_money(pen)} euros. You pay with a {bill} euro bill. How many euros do you get back?", n, 2, [(cost, 2), (bill * 100 - each - pen, 2), (n + pen, 2), (n + 100, 2), (n + 10, 2)],
                       f"The notebooks cost {_money(count * each)} euros, and with the pen it's {_money(cost)} euros.")


def _dcm_fuel(rng: Rng) -> Made:
    use, hundreds = _no_zero_end(rng, 41, 95), _no_zero_end(rng, 12, 59)
    n = use * hundreds
    return _decimal_is(f"A car uses {_decimal(use, 1)} liters of fuel for 100 km. How many liters does it use for {hundreds * 10} km?", n, 2, [(n, 1), (n, 3), (use + hundreds, 1), (n + use * 10, 2)], f"{hundreds * 10} km are {_decimal(hundreds, 1)} times 100 km: {_f(f'{_decimal(hundreds, 1)} {TIMES} {_decimal(use, 1)}')}.")


def _signed_is(ask: str, n: int, wrong: Iterable[int], why: str) -> Made:
    """A question with a whole number as its answer, also below zero."""
    return {"prompt": ask, "right": _f(str(n)), "accept": [str(n)], "match": "math", "wrong": _without((_f(str(w)) for w in wrong), _f(str(n))),
            "more": [_f(str(n + k)) for k in (1, -1, 2, -2, 3)], "why": why}


def _side(n: int) -> str:
    return "left" if n < 0 else "right"


def _neg_colder(rng: Rng) -> Made:
    a, b = rng.int(1, 9), rng.int(3, 20)
    if b <= a:
        return _neg_colder(rng)
    return _signed_is(f"In the evening, it's {a} degree{'' if a == 1 else 's'}. During the night, it gets {b} degrees colder. How many degrees is it then?", a - b, [b - a, -a - b, a + b, a - b - 1], f"{a} down to 0, and the other {b - a} below zero.")


def _neg_level(rng: Rng) -> Made:
    a, b = -rng.int(1, 5), rng.int(1, 9)
    if a + b == 0:
        return _neg_level(rng)
    return _signed_is(f"The ground floor is 0, and parking level 1 is {_f('-1')}. You get into the elevator at {_f(str(a))} and go up {b} floor{'' if b == 1 else 's'}. Where are you?", a + b, [b - a, -a - b, a + b + 1, a - b], f"Up is plus: {_f(f'{a} + {b} = {a + b}')}.")


def _neg_largest(rng: Rng) -> Made:
    row = sorted(-n for n in rng.shuffled(range(1, 31))[:4])
    small = rng.int(0, 1)
    right = row[0] if small else row[-1]
    return {"prompt": f"Which of these numbers is the {'smallest' if small else 'largest'}?", "right": _f(str(right)), "wrong": [_f(str(n)) for n in row if n != right],
            "why": f"It's the one furthest to the {'left' if small else 'right'} on the number line. Think of temperatures: {_f(str(right))} is the {'coldest' if small else 'warmest'}."}


def _neg_next(rng: Rng) -> Made:
    n, up = -rng.int(2, 40), rng.int(0, 1)
    right = n + 1 if up else n - 1
    return _signed_is(f"Which whole number comes right {'after' if up else 'before'} {_f(str(n))} when you count up?", right, [2 * n - right, -right, n + (2 if up else -2), -n], f"{'After is one step to the right' if up else 'Before is one step to the left'}.")


def _neg_middle(rng: Rng) -> Made:
    a, half = -rng.int(1, 20), rng.int(2, 12)
    b = a + 2 * half
    return _signed_is(f"Which number is exactly in the middle between {_f(str(a))} and {_f(str(b))}?", a + half, [half, (b - a), a + half + 1, -a - half, a + b], f"They are {2 * half} apart, so go {half} to the right from {_f(str(a))}.")


def _neg_size(rng: Rng) -> Made:
    a, b = rng.int(1, 15), rng.int(1, 15)
    if a >= b:
        return _neg_size(rng)
    return _signed_is(f"Work it out: {_f(f'|{a} - {b}|')}", b - a, [a - b, a + b, -a - b, b - a + 1], f"Inside the bars, it's {_f(str(a - b))}, and its distance from 0 is {b - a}.")


def _neg_opposite(rng: Rng) -> Made:
    n, shape = rng.int(2, 50), rng.int(0, 2)
    if shape == 0:
        return _signed_is(f"What's the opposite of {_f(str(-n))}?", n, [-n, 0, -n - 1, n + 1], "It's just as far from 0, on the other side.")
    if shape == 1:
        return _signed_is(f"What's the opposite of {n}?", -n, [n, 0, 1 - n, -n - 1], "It's just as far from 0, on the other side.")
    return _signed_is(f"Work it out: {_f(f'-(-(-{n}))')}", -n, [n, -3 * n, 0, 3 * n], f"Every minus turns you around to the other side of 0. After three of them, you're at {_f(str(-n))}.")


def _neg_furthest(rng: Rng) -> Made:
    sizes = rng.shuffled(range(1, 25))[:4]
    row = [n if rng.int(0, 1) else -n for n in sizes]
    right = max(row, key=abs)
    if max(row) < 0 or min(row) > 0:
        return _neg_furthest(rng)
    return {"prompt": "Which of these numbers is the furthest away from 0?", "right": _f(str(right)), "wrong": [_f(str(n)) for n in row if n != right], "why": f"Leave out the signs, and compare the distances. The largest one is {abs(right)}."}


def _neg_add(rng: Rng) -> Made:
    a, b, turn = rng.int(2, 60), rng.int(2, 60), rng.int(0, 1)
    if a == b:
        return _neg_add(rng)
    n = b - a
    ask = f"{b} + (-{a})" if turn else f"-{a} + {b}"
    return _signed_is(f"Work it out: {_f(ask)}", n, [-n, a + b, -a - b, n + 10], f"The signs are different, so take the difference, {abs(n)}. The {'minus' if n < 0 else 'plus'} has the larger amount.")


def _neg_both(rng: Rng) -> Made:
    a, b, turn = rng.int(2, 60), rng.int(2, 60), rng.int(0, 1)
    n = -a - b
    return _signed_is(f"Work it out: {_f(f'-{a} - {b}' if turn else f'-{a} + (-{b})')}", n, [a + b, b - a, a - b, n + 10], f"Both go to the left, so the amounts add up: {_f(f'{a} + {b} = {a + b}')}. The minus stays.")


def _neg_missing(rng: Rng) -> Made:
    a, x = -rng.int(2, 20), rng.int(-20, 20)
    if x in (0, a, -a) or a + x == 0:
        return _neg_missing(rng)
    return _signed_is(f"Which number is missing? {_f(f'{a} + {BOX} = {a + x}')}", x, [-x, 2 * a + x, a + x, x + 1], f"From {_f(str(a))} to {_f(str(a + x))}, it's {abs(x)} to the {_side(x)}.")


def _neg_past(rng: Rng) -> Made:
    a, b = rng.int(1, 60), rng.int(5, 99)
    if a >= b:
        return _neg_past(rng)
    return _signed_is(f"Work it out: {_f(f'{a} - {b}')}", a - b, [b - a, -a - b, a + b, a - b - 1], f"Swap them, subtract, and put a minus in front: {_f(f'{b} - {a} = {b - a}')}.")


def _neg_debt(rng: Rng) -> Made:
    a, b = rng.int(-30, 30), rng.int(2, 30)
    if a in (0, b, -b):
        return _neg_debt(rng)
    return _signed_is(f"Work it out: {_f(f'{a} - (-{b})')}", a + b, [a - b, -a - b, b - a, a + b + 1], f"Taking away a debt is a plus: {_f(f'{a} + {b}')}.")


def _neg_same(rng: Rng) -> Made:
    a, b, shape = rng.int(2, 9), rng.int(2, 9), rng.int(0, 2)
    if a == b:
        return _neg_same(rng)
    plus, minus = _f(f"{a} + {b}"), _f(f"{a} - {b}")
    ask, right, wrong = ((f"{a} - (-{b})", plus, minus), (f"{a} + (-{b})", minus, plus), (f"-{a} - (-{b})", _f(f"-{a} + {b}"), _f(f"-{a} - {b}")))[shape]
    return {"prompt": f"Which calculation is the same as {_f(ask)}?", "right": right, "wrong": [wrong, _f(f"{b} - {a}") if shape < 2 else plus, _f(f"-{a} - {b}") if shape < 2 else minus],
            "why": "Two minus signs next to each other are a plus." if shape != 1 else "Adding a debt is a minus."}


def _neg_apart(rng: Rng) -> Made:
    a, b = -rng.int(1, 30), rng.int(-29, 30)
    if a >= b or not b:
        return _neg_apart(rng)
    why = f"They are on the same side of 0, so take {-b} from {-a}." if b < 0 else f"{-a} to zero, and {b} on the other side."
    return _signed_is(f"How far are {_f(str(a))} and {_f(str(b))} apart on the number line?", b - a, [abs(a + b), a - b, b - a + 1, b - a - 1], why)


def _neg_change(rng: Rng) -> Made:
    old, new = rng.int(-15, 15), rng.int(-15, 15)
    if old == new or min(old, new) >= 0 or not old or not new:
        return _neg_change(rng)
    n = new - old
    return _signed_is(f"The temperature goes from {_f(str(old))} to {_f(str(new))} degrees. How large is the change? Write a minus if it gets colder.", n, [-n, new + old, -new - old, n + 1], f"New minus old: {_f(f'{new} - {_signed(old)} = {n}')}.")


def _neg_row(rng: Rng) -> Made:
    a, b, c, d = rng.int(2, 20), rng.int(2, 20), rng.int(2, 20), rng.int(2, 20)
    n = -a + b - c + d
    if len({a, b, c, d}) < 4:
        return _neg_row(rng)
    return _signed_is(f"Work it out: {_f(f'-{a} + {b} - {c} + {d}')}", n, [-n, a + b - c + d, -a + b - c - d, n + 2 * c, n + 1], f"Plus: {_f(f'{b} + {d} = {b + d}')}. Minus: {_f(f'{a} + {c} = {a + c}')}. Together: {_f(f'{b + d} - {a + c} = {n}')}.")


def _neg_gone(rng: Rng) -> Made:
    a, b, c = rng.int(21, 99), rng.int(2, 20), rng.int(2, 20)
    if b == c:
        return _neg_gone(rng)
    return _signed_is(f"Work it out: {_f(f'{a} - {b} - {a} + {c}')}", c - b, [b - c, -b - c, b + c, 2 * a - b + c], f"The {a} and the {_f(str(-a))} are opposites, so they are gone. What's left is {_f(f'-{b} + {c}')}.")


def _neg_times(rng: Rng) -> Made:
    a, b, turn = rng.int(2, 12), rng.int(2, 12), rng.int(0, 1)
    n = -a * b
    return _signed_is(f"Work it out: {_f(f'(-{a}) {TIMES} {b}' if turn else f'{a} {TIMES} (-{b})')}", n, [-n, -a - b, a - b, n + a], f"Different signs give a minus, and {_f(f'{a} {TIMES} {b} = {a * b}')}.")


def _neg_product(rng: Rng) -> Made:
    a, b = rng.int(2, 12), rng.int(2, 12)
    n = a * b
    return _signed_is(f"Work it out: {_f(f'(-{a}) {TIMES} (-{b})')}", n, [-n, -a - b, a + b, n + a], f"Minus times minus is plus, and {_f(f'{a} {TIMES} {b} = {n}')}.")


def _neg_three(rng: Rng) -> Made:
    row = [rng.int(2, 6) * rng.pick((-1, -1, 1)) for _ in range(3)]
    count = sum(n < 0 for n in row)
    if count < 2:
        return _neg_three(rng)
    n = math.prod(row)
    line = f" {TIMES} ".join(map(_signed, row))
    return _signed_is(f"Work it out: {_f(line)}", n, [-n, sum(row), n + row[0], -n + row[1]], f"There are {count} minus signs, so the result is {'positive' if count == 2 else 'negative'}.")


def _neg_which(rng: Rng) -> Made:
    a, b, c, minus = rng.int(2, 9), rng.int(2, 9), rng.int(2, 9), rng.int(0, 1)
    even = [f"(-{a}) {TIMES} (-{b})", f"(-{c}) {TIMES} {b} {TIMES} (-{a})", f"{b} {TIMES} (-{a}) {TIMES} (-1)"]
    odd = [f"(-{a}) {TIMES} {b}", f"(-{c}) {TIMES} (-{b}) {TIMES} (-{a})", f"{b} {TIMES} {c} {TIMES} (-{a})"]
    right, wrong = (rng.pick(odd), even) if minus else (rng.pick(even), odd)
    return {"prompt": f"Which of these products is {'negative' if minus else 'positive'}?", "right": _f(right), "wrong": [_f(w) for w in wrong], "why": f"It has an {'odd' if minus else 'even'} number of minus signs. You don't have to multiply."}


def _neg_factor(rng: Rng) -> Made:
    a, x = rng.int(2, 12) * rng.pick((-1, 1)), rng.int(2, 12) * rng.pick((-1, 1))
    if a > 0 and x > 0:
        return _neg_factor(rng)
    return _signed_is(f"Which number is missing? {_f(f'{_signed(a)} {TIMES} {BOX} = {a * x}')}", x, [-x, a * x - a, x + 1, x - 1], f"{abs(a * x)} divided by {abs(a)} is {abs(x)}, and {'different signs give a minus' if x < 0 else 'same signs give a plus'}.")


def _neg_divide(rng: Rng) -> Made:
    b, q = rng.int(2, 12), rng.int(2, 12)
    s, t = rng.pick(((-1, 1), (1, -1), (-1, -1)))
    n = q * s * t
    line = f"{_signed(s * b * q)} {OVER} {_signed(t * b)}"
    return _signed_is(f"Work it out: {_f(line)}", n, [-n, n + 1, s * b * q - t * b, -n - 1], f"{_f(f'{b * q} {OVER} {b} = {q}')}, and {'same signs give a plus' if s == t else 'different signs give a minus'}.")


def _neg_mean(rng: Rng) -> Made:
    mean, a, b = rng.int(-8, 3), rng.int(-9, 9), rng.int(-9, 9)
    c = 3 * mean - a - b
    row = [a, b, c]
    if not -12 <= c <= 12 or len(set(row)) < 3 or 0 in row or min(row) > 0 or not mean:
        return _neg_mean(rng)
    size = sum(map(abs, row))
    return _signed_is(f"What's the mean of {_f(str(a))}, {_f(str(b))} and {_f(str(c))}?", mean, [-mean, 3 * mean, size // 3, mean + 1, mean - 1], f"Together, they are {_f(str(3 * mean))}, and there are 3 of them: {_f(f'{_signed(3 * mean)} {OVER} 3 = {mean}')}.")


def _neg_power(rng: Rng) -> Made:
    base, k = rng.pick(((2, 3), (2, 4), (2, 5), (3, 2), (3, 3), (3, 4), (4, 2), (4, 3), (5, 2), (5, 3), (6, 2), (7, 2), (8, 2), (9, 2), (10, 2), (10, 3), (10, 5)))
    n = (-base) ** k
    return _signed_is(f"Work it out: {_f(f'(-{base})^{k}')}", n, [-n, -base * k, base * k, n + base], f"That's {k} minus signs, an {'even' if k % 2 == 0 else 'odd'} number. So the result is {'positive' if n > 0 else 'negative'}.")


def _neg_square(rng: Rng) -> Made:
    a = rng.int(3, 12)
    return _signed_is(f"Work it out: {_f(f'-{a}^2')}", -a * a, [a * a, -2 * a, 2 * a, -a * a + a], f"Without brackets, the exponent belongs only to the {a}. So square first, and then put the minus in front.")


def _neg_ones(rng: Rng) -> Made:
    k, more = rng.int(11, 99), rng.int(2, 9)
    n = (-1) ** k * more
    return _signed_is(f"Work it out: {_f(f'{more} {TIMES} (-1)^{{{k}}}')}", n, [-n, -k * more, 0, k * more], f"{k} is an {'even' if k % 2 == 0 else 'odd'} number, so the power is {_f(str((-1) ** k))}.")


def _neg_order(rng: Rng) -> Made:
    a, b, c = rng.int(2, 15), rng.int(2, 9), rng.int(2, 9)
    n = a + b * c
    return _signed_is(f"Work it out: {_f(f'{a} - {b} {TIMES} (-{c})')}", n, [a - b * c, (a - b) * -c, -n, n + 1], f"Times comes first: {_f(f'{b} {TIMES} (-{c}) = -{b * c}')}. Then {_f(f'{a} - (-{b * c}) = {n}')}.")


def _neg_inside(rng: Rng) -> Made:
    a, b, c = rng.int(1, 9), rng.int(2, 15), rng.int(2, 9)
    if a >= b:
        return _neg_inside(rng)
    n = (a - b) * -c
    return _signed_is(f"Work it out: {_f(f'({a} - {b}) {TIMES} (-{c})')}", n, [-n, a + b * c, a - b - c, n + c], f"The brackets first: {_f(f'{a} - {b} = {a - b}')}. Then minus times minus is plus.")


def _neg_letter(rng: Rng) -> Made:
    x, b = -rng.int(2, 9), rng.int(2, 9)
    n = x * x + b * x
    if x + b == 0:
        return _neg_letter(rng)
    return _signed_is(f"How much is {_f(f'x^2 + {b}x')} if {_f('x')} is {_f(str(x))}?", n, [-x * x + b * x, x * x - b * x, -n, n + 1], f"With brackets: {_f(f'({x})^2 + {b} {TIMES} ({x}) = {x * x} - {-b * x}')}.")


def _neg_bar(rng: Rng) -> Made:
    a, b, q = rng.int(1, 9), rng.int(2, 9), rng.int(2, 6)
    low = rng.int(1, 5)
    top, bottom = -b * q, b * rng.pick((-1, 1))
    n = top // bottom
    line = f"\\frac{{{a} - {a - top}}}{{{low} - {_signed(low - bottom)}}}"
    then = f"\\frac{{{top}}}{{{bottom}}}"
    return _signed_is(f"Work it out: {_f(line)}", n, [-n, n + 1, top - bottom, top + bottom], f"First the top, then the bottom: {_f(then)}.")


def _neg_decimal(rng: Rng) -> Made:
    a, b, minus = _no_zero_end(rng, 2, 99), _no_zero_end(rng, 2, 99), rng.int(0, 1)
    n = -a - b if minus else b - a
    if n >= 0 or n % 10 == 0:
        return _neg_decimal(rng)
    show = [_f("-" + _decimal(abs(w), 1)) if w < 0 else _f(_decimal(w, 1)) for w in (n, -n, *((a - b, b - a) if minus else (-a - b, a + b)), n - 10, n - 1, n - 2, n - 3)]
    why = "Both go to the left, so add the amounts." if minus else "The signs are different, so take the difference. The minus has the larger amount."
    return {"prompt": f"Work it out: {_f(f'''-{_decimal(a, 1)} {'-' if minus else '+'} {_decimal(b, 1)}''')}", "right": show[0], "accept": [show[0].strip("$`")], "match": "math", "wrong": _without(show[1:5], show[0]), "more": show[5:], "why": why}


def _neg_fraction(rng: Rng) -> Made:
    a, b, c, d = _two_parts(rng, 8)
    low = math.lcm(b, d)
    p, q = a * low // b, c * low // d
    if p <= q:
        return _neg_fraction(rng)

    def minus(top: int, below: int) -> str:
        return _f(("-" if top < 0 else "") + _frac(abs(top), below))

    row = [minus(top, below) for top, below in ((q - p, low), (p - q, low), (-p - q, low), (-a - c, b + d), (q - p - 1, low + 1), (q - p, low + 1), (q - p, low + 2))]
    return {"prompt": f"{SHORT} {_f(f'-{_over(a, b)} + {_over(c, d)}')}", "right": row[0], "accept": [f"-{_slash(*_lowest(p - q, low))}"], "match": "math", "form": "simplest", "wrong": _without(row[1:4], row[0]), "more": row[4:],
            "why": f"With the bottom {low}, it's {_f(f'-{_over(p, low)} + {_over(q, low)}')}. The minus is stronger, and the difference is {_f(_over(p - q, low))}."}


def _neg_account(rng: Rng) -> Made:
    a, b, c = rng.int(2, 20) * 5, rng.int(5, 40) * 5, rng.int(5, 40) * 5
    n = -a + b - c
    if b == c or n >= 0 or b <= a:
        return _neg_account(rng)
    return _signed_is(f"Your account shows {_f(str(-a))} euros. You put {b} euros in and pay a bill of {c} euros. What does it show then?", n, [-n, a + b - c, -a - b + c, -a - b - c, n + 10], f"{_f(f'-{a} + {b} - {c} = {n}')}")


def _neg_dive(rng: Rng) -> Made:
    deep, up, down = rng.int(5, 30) * 10, rng.int(1, 20) * 5, rng.int(1, 20) * 5
    if up == down or up >= deep:
        return _neg_dive(rng)
    n = -deep + up - down
    return _signed_is(f"A submarine is at a depth of {deep} m, so at {_f(str(-deep))} m. It rises {up} m and then dives {down} m. At which height is it now? The surface is 0.", n, [-n, -deep - up + down, deep + up - down, -deep - up - down, n + 10], f"Up is plus, and down is minus: {_f(f'-{deep} + {up} - {down} = {n}')}.")


def _neg_points(rng: Rng) -> Made:
    good, bad, plus, minus = rng.int(2, 9), rng.int(3, 12), rng.int(2, 5), rng.int(1, 4)
    n = good * plus - bad * minus
    if not n or good == bad:
        return _neg_points(rng)
    return _signed_is(f"A quiz gives {plus} points for a right answer and takes {minus} point{'' if minus == 1 else 's'} for a wrong one. You have {good} right and {bad} wrong answers. How many points is that?", n, [-n, good * plus + bad * minus, good - bad, bad * plus - good * minus, n + 1],
                      f"{_f(f'{good} {TIMES} {plus} - {bad} {TIMES} {minus} = {good * plus} - {bad * minus}')}")


def _neg_hourly(rng: Rng) -> Made:
    hours, step, start = rng.int(2, 9), rng.int(2, 6), rng.int(1, 15)
    end = start - hours * step
    if end >= 0:
        return _neg_hourly(rng)
    return _signed_is(f"In {hours} hours, the temperature in a freezer falls from {start} to {_f(str(end))} degrees, by the same amount every hour. What's the change in one hour?", -step, [step, end, -step - 1, -hours, 1 - step], f"The change is {_f(f'{end} - {start} = {end - start}')} degrees, and {_f(f'{_signed(end - start)} {OVER} {hours} = -{step}')}.")


SCALES = (25000, 50000, 100000, 200000, 300000)
#: A change in percent, and the one that takes it back.
UNDO = ((25, -20), (-50, 100), (-20, 25), (-60, 150), (-75, 300), (100, -50), (300, -75), (-80, 400), (-90, 900))


def _percent_is(ask: str, n: int, wrong: Iterable[int], why: str) -> Made:
    """A question with whole percents as its answer. Typed with or without the sign, it counts."""
    right = _f(f"{n}\\%")
    return {"prompt": ask, "right": right, "accept": [f"{n}%", str(n)], "match": "math", "wrong": _without((_f(f"{w}\\%") for w in wrong), right),
            "more": [_f(f"{n + k}\\%") for k in (1, -1, 5, 2, 10)], "why": why}


def _ratio_is(ask: str, a: int, b: int, wrong: Iterable[tuple[int, int]], why: str) -> Made:
    """A question with a ratio as its answer."""
    right = _f(f"{a} : {b}")
    return {"prompt": ask, "right": right, "accept": [f"{a}:{b}", f"{a} : {b}", f"{a}: {b}", f"{a} to {b}", f"{a}/{b}"], "wrong": _without((_f(f"{x} : {y}") for x, y in wrong), right),
            "more": [_f(f"{a} : {b + k}") for k in (1, 2, 3, 4)], "why": why}


def _two_in_ratio(rng: Rng, most: int = 9) -> tuple[int, int]:
    """Two different numbers that have no common divisor."""
    a, b = rng.int(1, most), rng.int(1, most)
    return (a, b) if a != b and math.gcd(a, b) == 1 else _two_in_ratio(rng, most)


def _pct_shortest(rng: Rng) -> Made:
    (a, b), k = _two_in_ratio(rng), rng.int(2, 12)
    return _ratio_is(f"Write the ratio {_f(f'{a * k} : {b * k}')} as short as possible.", a, b, [(b, a), (a + 1, b), (a, b + 1)], f"Divide both by {k}.")


def _pct_tidy(rng: Rng) -> Made:
    (a, b), k = _two_in_ratio(rng), rng.int(1, 8)
    ask = f"Write the ratio {_f(f'{_decimal(a * k, 1)} : {_decimal(b * k, 1)}')} with whole numbers, as short as possible."
    return _ratio_is(ask, a, b, [(b, a), (a, 10 * b), (10 * a, b)], f"Multiply both by 10: {_f(f'{a * k} : {b * k}')}. " + (f"Then divide both by {k}." if k > 1 else "That's as short as possible."))


def _pct_piece(rng: Rng) -> Made:
    a, b = _two_in_ratio(rng)
    one, two = rng.shuffled(("red", "blue", "green", "yellow"))[:2]
    return _part(f"In a bag, the ratio of {one} to {two} marbles is {_f(f'{a} : {b}')}, and there are no others. Which part of the marbles is {one}?", a, a + b, [(a, b), (b, a + b), (1, a)], f"There are {_f(f'{a} + {b} = {a + b}')} parts altogether.")


def _pct_same(rng: Rng) -> Made:
    (a, b), k = _two_in_ratio(rng, 7), rng.int(2, 6)
    rows = [(x, y) for x, y in ((a + k, b + k), (b * k, a * k), (a * k + 1, b * k), (a * k, b * k + 1), (a * k + 2, b * k + 1)) if x * b != y * a]
    return {"prompt": f"Which ratio is the same as {_f(f'{a} : {b}')}?", "right": _f(f"{a * k} : {b * k}"), "wrong": [_f(f"{x} : {y}") for x, y in rows], "why": f"Both numbers were multiplied by {k}."}


def _pct_missing(rng: Rng) -> Made:
    (a, b), k = _two_in_ratio(rng), rng.int(2, 9)
    first = rng.int(0, 1)
    ask = f"\\square : {b * k}" if first else f"{a * k} : \\square"
    known, right, other = (b, a * k, b * k) if first else (a, b * k, a * k)
    return _signed_is(f"Which number is missing? {_f(f'{a} : {b} = {ask}')}", right, [right + k, abs(right - k), right // k + other - known, other], f"From {known} to {other} is times {k}, so do the same with the other number.")


def _pct_units(rng: Rng) -> Made:
    big, small, many = rng.pick((("m", "cm", 100), ("kg", "g", 1000), ("km", "m", 1000), ("euros", "cents", 100)))
    n, whole = rng.int(1, 19) * many // 20, rng.int(1, 4)
    a, b = _lowest(n, whole * many)
    if big == "euros" and whole == 1:
        big = "euro"
    return _ratio_is(f"Write the ratio of {n} {small} to {whole} {big} with whole numbers, as short as possible.", a, b, [(b, a), (n, whole), (a, b + a)], f"Use the same unit first: {n} {small} to {whole * many} {small}.")


def _pct_share(rng: Rng) -> Made:
    (a, b), one = _two_in_ratio(rng, 7), rng.int(2, 12)
    total = (a + b) * one
    return _signed_is(f"Mia and Ben share {total} euros in the ratio {_f(f'{a} : {b}')}. How many euros does Mia get?", a * one, [b * one, total // 2, one, a * one + one], f"There are {a + b} parts, and one part is {_f(f'{total} {OVER} {a + b} = {one}')}. Mia gets {a} of them.")


def _pct_other(rng: Rng) -> Made:
    (a, b), one = _two_in_ratio(rng), rng.int(2, 15)
    return _signed_is(f"Two friends share a prize in the ratio {_f(f'{a} : {b}')}. The first one gets {a * one} euros. How many euros does the second one get?", b * one, [(a + b) * one, a * one + b - a, one, b * one + one], f"{a} part{'' if a == 1 else 's'} {'is' if a == 1 else 'are'} {a * one} euros, so one part is {one} euros, and {b} part{'' if b == 1 else 's'} {'is' if b == 1 else 'are'} {b * one}.")


def _pct_gap(rng: Rng) -> Made:
    (a, b), one = _two_in_ratio(rng, 8), rng.int(2, 12)
    more, less = max(a, b), min(a, b)
    if more - less < 2:
        return _pct_gap(rng)
    return _signed_is(f"Two sisters share stickers in the ratio {_f(f'{more} : {less}')}. The older one gets {(more - less) * one} more than the younger one. How many stickers are there altogether?", (a + b) * one, [more * one, (a + b) * (more - less), (a + b) * one + one, less * one], f"The difference is {more - less} parts, so one part is {one}. Altogether, there are {a + b} parts.")


def _pct_three(rng: Rng) -> Made:
    a, b, c = sorted(rng.shuffled(range(1, 8))[:3])
    one = rng.int(2, 12)
    return _signed_is(f"Share {(a + b + c) * one} in the ratio {_f(f'{a} : {b} : {c}')}. What's the largest share?", c * one, [b * one, a * one, one, (c + 1) * one], f"There are {a + b + c} parts, and one part is {one}.")


def _pct_one(rng: Rng) -> Made:
    n, cents = rng.int(3, 9), 5 * rng.int(5, 90)
    ware = rng.pick(("pens", "eggs", "rolls", "tickets", "candles"))
    return _decimal_is(f"{n} {ware} cost {_money(n * cents)} euros. How many euros does one cost?", cents, 2, [(cents + 10, 2), (cents, 1), (cents - 5, 2), (cents, 3)], f"Divide by {n}: {_f(f'{_money(n * cents)} {OVER} {n} = {_money(cents)}')}.")


def _pct_speed(rng: Rng) -> Made:
    hours, pace = rng.int(2, 6), rng.int(8, 26) * 5
    return _signed_is(f"A train goes {hours * pace} km in {hours} hours. How many kilometers per hour is that, on average?", pace, [pace + 5, pace - 5, pace * 2, hours * pace - hours], f"Per hour means for one hour, so divide by {hours}.")


def _pct_cheaper(rng: Rng) -> Made:
    (n, m), p, q = rng.shuffled((2, 3, 4, 5, 6, 8, 10))[:2], rng.int(11, 80), rng.int(11, 80)
    if p == q or n * p == m * q:
        return _pct_cheaper(rng)
    low = min(p, q)
    return _decimal_is(f"{n} rolls cost {_money(n * p)} euros in one shop, and {m} rolls cost {_money(m * q)} euros in another. How many euros does one roll cost where it's cheaper?", low, 2, [(max(p, q), 2), (low, 1), (low + 3, 2), (low - 2, 2)], f"One roll costs {_money(p)} euros in the first shop, and {_money(q)} in the second.")


def _pct_seven(rng: Rng) -> Made:
    a, b, price = rng.int(2, 9), rng.int(2, 12), rng.int(3, 15)
    if a == b:
        return _pct_seven(rng)
    return _signed_is(f"{a} pizzas cost {a * price} euros. How many euros do {b} pizzas cost?", b * price, [a * price + b - a, b * price + price, a * price * b, (b - a) * price if b > a else (a - b) * price], f"One costs {_f(f'{a * price} {OVER} {a} = {price}')} euros, and {b} cost {_f(f'{b} {TIMES} {price}')}.")


def _pct_recipe(rng: Rng) -> Made:
    per, a, b = 5 * rng.int(1, 6), 4 * rng.int(2, 6), 4 * rng.int(2, 12)
    if a == b:
        return _pct_recipe(rng)
    half = _decimal(per * 10 // 2, 1)
    return _signed_is(f"{a * per // 2} g of flour make {a} cookies. How many grams do you need for {b} cookies?", b * per // 2, [abs(a * per // 2 + b - a), b * per, (b + 4) * per // 2, (b - 4) * per // 2], f"One cookie needs {_f(half)} g, or go over 4 cookies with {2 * per} g.")


def _pct_fewer(rng: Rng) -> Made:
    work = rng.pick((12, 18, 20, 24, 30, 36, 40, 48, 60))
    fits = [n for n in range(2, 13) if work % n == 0]
    a, b = rng.shuffled(fits)[:2]
    right = work // b
    return _signed_is(f"{a} painters need {work // a} day{'' if work == a else 's'} for a school. How many days do {b} painters need?", right, [right + 1, right + 2, work // a + a - b if work // a + a - b > 0 else 3 * right, right + 3], f"The work stays the same: {_f(f'{a} {TIMES} {work // a} = {work}')} days for one painter. Then divide by {b}.")


def _pct_faster(rng: Rng) -> Made:
    way = rng.pick((120, 240, 360, 480, 600))
    a, b = rng.shuffled([v for v in (40, 60, 80, 100, 120) if way % v == 0])[:2]
    right = way // b
    return _signed_is(f"At {a} km per hour, a trip takes {way // a} hours. How many hours does it take at {b} km per hour?".replace(" 1 hours", " 1 hour"), right, [right + 1, right + 2, right + 3, 2 * right], f"The way stays the same: {_f(f'{a} {TIMES} {way // a} = {way}')} km. Then divide by {b}.")


def _pct_outside(rng: Rng) -> Made:
    scale, cm = rng.pick(SCALES), rng.int(2, 12)
    n = cm * scale // 1000
    return _decimal_is(f"The scale of a map is {_f(f'1 : {scale}')}. A path is {cm} cm long on the map. How many kilometers is it really?", n, 2, [(n, 1), (n, 3), (n + scale // 1000, 2), (2 * n, 2)], f"1 cm is {_f(str(scale))} cm outside, so {scale // 100} m or {_decimal(scale // 1000, 2)} km.")


def _pct_paper(rng: Rng) -> Made:
    scale, cm = rng.pick(SCALES), rng.int(2, 12)
    km = _decimal(cm * scale // 1000, 2)
    return _signed_is(f"The scale of a map is {_f(f'1 : {scale}')}. A lake is {km} km long. How many centimeters is that on the map?", cm, [cm + 1, 10 * cm, 2 * cm, cm + 2], f"1 cm on the map is {_decimal(scale // 1000, 2)} km, so divide {km} by that.")


def _pct_hundred(rng: Rng) -> Made:
    low = rng.pick((4, 5, 10, 20, 25, 50))
    top, k = rng.int(1, low - 1), 100 // low
    return _percent_is(f"How many percent are {top} out of {low}?", top * k, [top, 100 - top * k, top * k + k, low - top], f"100 is {k} times {low}, so it's {_f(f'{k} {TIMES} {top} = {k * top}')} out of 100.")


def _pct_point(rng: Rng) -> Made:
    n = rng.pick((rng.int(1, 9), rng.int(11, 99), rng.int(101, 250)))
    return _decimal_is(f"Write {n}% as a decimal.", n, 2, [(n, 1), (n, 3), (n, 0), (n + 1, 2)], "Percent means hundredths, so the point moves two places to the left.")


def _pct_back(rng: Rng) -> Made:
    n = rng.pick((rng.int(1, 9), 10 * rng.int(1, 9), rng.int(11, 250)))
    return _percent_is(f"Write {_f(_decimal(n, 2))} as a percentage.", n, [10 * n, n + 10, n + 1, n + 100], "Multiply by 100, so the point moves two places to the right.")


def _pct_fraction(rng: Rng) -> Made:
    n = rng.pick((2, 4, 5, 8, 12, 15, 16, 24, 28, 30, 35, 36, 40, 45, 48, 55, 60, 64, 65, 70, 72, 80, 84, 85, 90, 95))
    top, low = _lowest(n, 100)
    return _part(f"Write {n}% as a fraction, as short as possible.", top, low, [(1, n), (n, 10), (low - top, low), (top + 1, low)], f"It's {_f(_over(n, 100))}, and both can be divided by {100 // low}.")


def _pct_left(rng: Rng) -> Made:
    a, b = rng.int(11, 48), rng.int(11, 48)
    return _percent_is(f"{a}% of the cars in a street are black, {b}% are white, and the rest has other colors. What percentage has other colors?", 100 - a - b, [a + b, 100 - a, 100 - b, 110 - a - b], f"Everything is 100%: {_f(f'100 - {a} - {b}')}.")


def _pct_largest(rng: Rng) -> Made:
    base = rng.int(3, 17)
    a, b, c, d = rng.shuffled((5 * base, 5 * base + 2, 5 * base - 3, 5 * base - 1))
    top, low = _lowest(5 * base, 100)
    told = {5 * base: f"\\frac{{{top}}}{{{low}}}"}
    shown = [(n, told.get(n) or (f"{n}\\%" if i % 2 else _decimal(n, 2))) for i, n in enumerate((a, b, c, d))]
    best = max(a, b, c, d)
    return {"prompt": "Which of these numbers is the largest?", "right": _f(dict(shown)[best]), "wrong": [_f(tex) for n, tex in shown if n != best], "why": f"Write all of them in percent. The largest one is {best}%."}


def _pct_of(rng: Rng) -> Made:
    p, whole = 5 * rng.int(1, 19), 20 * rng.int(2, 25)
    n = p * whole // 100
    return _signed_is(f"How much is {p}% of {whole}?", n, [whole - n, 10 * n, n + whole // 20, abs(whole - p)], f"1% is {_f(_decimal(whole, 2))}, so {p}% are {_f(f'{p} {TIMES} {_decimal(whole, 2)} = {n}')}.")


def _pct_turned(rng: Rng) -> Made:
    whole, k = rng.pick(((25, 4), (50, 2)))
    n = rng.int(3, 24)
    p = n * k
    if p == whole or p == 100:
        return _pct_turned(rng)
    return _signed_is(f"How much is {p}% of {whole}?", n, [2 * n, p, n + 1, n + 5], f"Turn it around: {whole}% of {p} is {'a quarter' if k == 4 else 'half'} of {p}.")


def _pct_tip(rng: Rng) -> Made:
    euros, p = 2 * rng.int(8, 45), rng.pick((5, 10, 15, 20))
    n = euros * (100 + p)
    return _decimal_is(f"A meal costs {euros} euros, and you add a tip of {p}%. How many euros do you pay altogether?", n, 2, [(euros * p, 2), (euros * 100 + p * 100, 2), (euros * (100 - p), 2), (n + 100, 2)], f"The tip is {_f(_decimal(euros * p, 2))} euros.")


def _pct_small(rng: Rng) -> Made:
    p, whole = rng.int(1, 9), 100 * rng.int(2, 20)
    n = p * whole // 100
    return _signed_is(f"{p}% of the {whole} students of a school are ill today. How many are that?", n, [10 * n, whole // p, n + whole // 100, whole - n], f"1% is {whole // 100}, and {p}% are {p} times as many.")


def _pct_which(rng: Rng) -> Made:
    whole = rng.pick((20, 25, 40, 50, 60, 80, 200, 300))
    p = 5 * rng.int(1, 19)
    if p * whole % 100:
        return _pct_which(rng)
    part = p * whole // 100
    return _percent_is(f"You got {part} of {whole} points. How many percent is that?", p, [part, 100 - p, p + 5, whole - part], f"Divide the part by the whole: {_f(f'{part} {OVER} {whole} = {_decimal(p, 2)}')}.")


def _pct_group(rng: Rng) -> Made:
    whole = rng.pick((20, 25, 40, 50))
    a = rng.int(2, whole - 2)
    if a * 100 % whole or 2 * a == whole:
        return _pct_group(rng)
    p = a * 100 // whole
    return _percent_is(f"There are {a} red and {whole - a} blue marbles in a bag. What percentage is red?", p, [100 - p, a, p + 4, p + 10], f"The whole is {_f(f'{a} + {whole - a} = {whole}')} marbles. {_f(f'{a} {OVER} {whole} = {_decimal(p, 2)}')}.")


def _pct_whole(rng: Rng) -> Made:
    p, one = rng.pick((2, 3, 4, 5, 15, 20, 30, 40, 60, 75, 80, 120)), rng.int(1, 9)
    return _signed_is(f"{p}% of a number is {p * one}. What's the number?", 100 * one, [10 * one, p * one + p, 100 * one + 100, p * one * 10 if p != 10 else 1], f"1% is {_f(f'{p * one} {OVER} {p} = {one}')}, and the whole is 100%.")


def _pct_before(rng: Rng) -> Made:
    p, k = rng.pick((10, 20, 25, 30, 40, 50, 60, 75)), rng.int(1, 12)
    old = 20 * k
    if old * p % 100:
        return _pct_before(rng)
    new = old * (100 - p) // 100
    return _signed_is(f"After {p}% off, a jacket costs {new} euros. How many euros did it cost before?", old, [new + new * p // 100, new + p, old + 10, old - 5], f"{new} euros are what's left: {100 - p}% of the old price. {_f(f'{new} {OVER} {_decimal(100 - p, 2)} = {old}')}.")


def _pct_change(rng: Rng) -> Made:
    old, p = 20 * rng.int(1, 20), 5 * rng.int(-15, 20)
    if not p or abs(p) == 5 and old % 40:
        return _pct_change(rng)
    new = old + old * p // 100
    return _percent_is(f"How many percent is the change from {old} to {new}? Write a minus if it gets less.", p, [-p, new - old, p + 5, p - 10], f"The change is {_f(str(new - old))}. Compare it with the old number: {_f(f'{new - old} {OVER} {old} = {_dot(p)}')}.")


def _dot(p: int) -> str:
    """A percentage as a decimal, also below zero."""
    return ("-" if p < 0 else "") + _decimal(abs(p), 2)


def _pct_more(rng: Rng) -> Made:
    n, p, up = 20 * rng.int(2, 30), 5 * rng.int(1, 12), rng.int(0, 1)
    change = n * p // 100
    right = n + change if up else n - change
    word = "more" if up else "less"
    return _signed_is(f"What's {p}% {word} than {n}?", right, [n - change if up else n + change, n + p if up else abs(n - p), change, right + 10], f"{p}% {word} leaves {100 + p if up else 100 - p}%, so multiply by {_f(_decimal(100 + p if up else 100 - p, 2))}.")


def _pct_factor(rng: Rng) -> Made:
    p, up = rng.pick((rng.int(1, 9), 5 * rng.int(2, 18))), rng.int(0, 1)
    n = 100 + p if up else 100 - p
    return _decimal_is(f"A price goes {'up' if up else 'down'} by {p}%. Which number do you multiply it by, to get the new price?", n, 2, [(p, 2), (200 - n, 2), (100 + 10 * p, 2) if up else (p, 1), (100 + p, 1)], f"The old price is 100%, and the new one is {n}%.")


def _pct_row(rng: Rng) -> Made:
    n, p, q = 100 * rng.int(1, 9), 10 * rng.int(1, 5), 10 * rng.int(1, 5)
    middle = n * (100 + p) // 100
    right = middle * (100 - q) // 100
    return _signed_is(f"A price of {n} euros goes up by {p}%, and then down by {q}%. How many euros is it now?", right, [n * (100 + p - q) // 100, middle, n * (100 - q) // 100, right + 10], f"First {_f(f'{n} {TIMES} {_decimal(100 + p, 2)} = {middle}')}, then {_f(f'{middle} {TIMES} {_decimal(100 - q, 2)} = {right}')}.")


def _pct_together(rng: Rng) -> Made:
    p, q = (10 * rng.int(1, 6) * rng.pick((1, -1)) for _ in range(2))
    left = (100 + p) * (100 + q) // 100
    if left == 100:
        return _pct_together(rng)
    first, then = (f"{'up' if v > 0 else 'down'} by {abs(v)}%" for v in (p, q))
    return _percent_is(f"A price goes {first}, and then {then}. How many percent is that altogether? Write a minus if it's less than before.", left - 100, [p + q, 100 - left, left, left - 90], f"{_f(f'{_decimal(100 + p, 2)} {TIMES} {_decimal(100 + q, 2)} = {_decimal(left, 2)}')}, so it's {left}% of the old price.")


def _pct_undo(rng: Rng) -> Made:
    (p, back), euros = rng.pick(UNDO), 100 * rng.int(1, 9)
    now = euros * (100 + p) // 100
    way, home = ("up", "down") if p > 0 else ("down", "up")
    return _percent_is(f"A price goes {way} by {abs(p)}%, from {euros} to {now} euros. By how many percent does it have to go {home}, to be back where it was?", abs(back), [abs(p), abs(back) + 10, 100 - abs(p) if abs(p) < 100 else 100, abs(back) * 2], f"Now {now} euros are the 100%, and the change is {abs(euros - now)} euros.")


def _pct_year(rng: Rng) -> Made:
    euros, p = 100 * rng.int(2, 40), rng.int(1, 6)
    n = euros * p // 100
    return _signed_is(f"You save {euros} euros at {p}% interest a year. How many euros of interest do you get after one year?", n, [10 * n, euros + n, n + euros // 100, 12 * n], f"1% is {euros // 100} euros.")


def _pct_second(rng: Rng) -> Made:
    euros, p = 400 * rng.int(1, 10), rng.pick((5, 10, 20))
    one = euros * (100 + p) // 100
    n = one * (100 + p) // 100
    return _signed_is(f"You save {euros} euros at {p}% a year, with interest on the interest. How many euros do you have after 2 years?", n, [euros + 2 * (one - euros), one, n + 10, euros + n], f"After one year, it's {one} euros. The second year brings {p}% of that: {n - one} euros.")


def _pct_rate(rng: Rng) -> Made:
    euros, p = 100 * rng.int(2, 30), rng.int(1, 8)
    n = euros * p // 100
    return _percent_is(f"After one year, you get {n} euros of interest for {euros} euros. How many percent is that?", p, [n, 10 * p, p + 1, p + 2], f"{_f(f'{n} {OVER} {euros} = {_decimal(p, 2)}')}")


def _pct_points(rng: Rng) -> Made:
    a, more = 10 * rng.int(1, 5), rng.int(1, 5)
    b = a + 2 * more
    return _signed_is(f"A party had {a}% of the votes, and now it has {b}%. How many percentage points more is that?", 2 * more, [200 * more // a if 200 * more % a == 0 else 2 * more + 3, a + b, b, more], "For percentage points, just subtract.")


def _pct_rare(rng: Rng) -> Made:
    n, many = _no_zero_end(rng, 1, 60), rng.pick((1000, 10000))
    places = 1 if many == 1000 else 2
    right = _decimal(n, places)
    wrong = [_f(f"{_decimal(n, k)}\\%") for k in (0, 1, 2, 3)]
    return {"prompt": f"{n} in {many} people have a rare blood type. How many percent is that?", "right": _f(f"{right}\\%"), "accept": [f"{right}%", right], "match": "math", "wrong": _without(wrong, _f(f"{right}\\%")),
            "more": [], "why": f"1% of {many} is {many // 100}, so divide {n} by {many // 100}."}


NABLA = f"{chr(92)}nabla f"
SURFACES = ("bowl", "dome", "saddle", "plane", "trough")


def _of_two(*terms: tuple, letters: str = "xy") -> str:
    """``3x^2y - y`` from (3, 2, 1) and (-1, 0, 1): a number and the power of each letter."""
    out = ""
    for k, *powers in terms:
        name = "".join(letter if n == 1 else f"{letter}^{n}" for letter, n in zip(letters, powers) if n)
        if k:
            size = "" if abs(k) == 1 and name else str(abs(k))
            out += ((" - " if k < 0 else " + ") if out else "-" if k < 0 else "") + size + name
    return out or "0"


def _rule_of_two(*terms: tuple) -> str:
    return _f(f"f(x, y) = {_of_two(*terms)}")


def _formula_is(ask: str, right: str, wrong: Iterable[str], why: str, accept: str = "") -> Made:
    """A question whose answer is a formula, with the formulas of the question in the sentence."""
    return {"prompt": ask, "right": _f(right), "accept": [accept or right], "match": "math", "wrong": [_f(w) for w in _without(wrong, right)], "why": why}


def _signed_decimal(tenths: int) -> str:
    return f"{'-' if tenths < 0 else ''}{_decimal(abs(tenths), 1)}"


def _tenths_is(ask: str, n: int, wrong: Iterable[int], why: str) -> Made:
    """A question with tenths as its answer, also below zero."""
    return {"prompt": ask, "right": _f(_signed_decimal(n)), "accept": [_signed_decimal(n)], "match": "math", "wrong": [_f(_signed_decimal(w)) for w in _without(wrong, n)],
            "more": [_f(_signed_decimal(n + k)) for k in (1, -1, 2, -2, 5)], "why": why}


def _part_is(ask: str, n: int, d: int, wrong: Iterable[tuple[int, int]], why: str) -> Made:
    """A question with a fraction as its answer."""
    right = _frac(n, d)
    return {"prompt": ask, "right": _f(right), "accept": [_slash(n, d)], "match": "math", "form": "simplest", "wrong": [_f(w) for w in _without((_frac(*w) for w in wrong if w[1]), right)],
            "more": [_f(_frac(n + k * d, d)) for k in (1, -1, 2, -2)], "why": why}


def _srf_value(rng: Rng) -> Made:
    a, b, c, p, q = _nonzero(rng, -3, 3), _nonzero(rng, -4, 4), _nonzero(rng, -6, 6), _nonzero(rng, -3, 3), _nonzero(rng, -4, 4)
    right = a * p * p + b * p * q + c * q
    return _signed_is(f"{_rule_of_two((a, 2, 0), (b, 1, 1), (c, 0, 1))}. What's {_f(f'f({p}, {q})')}?", right, [a * q * q + b * p * q + c * p, -a * p * p + b * p * q + c * q, a * p * p - b * p * q + c * q, a * p * p + c * q],
                      f"Put {_f(str(p))} in for {_f('x')} and {_f(str(q))} for {_f(Y)}: {_f(f'{a * p * p}{_tail(b * p * q, str())}{_tail(c * q, str())} = {right}')}.")


def _srf_middle(rng: Rng) -> Made:
    p, q, c, down = _nonzero(rng, -6, 6), _nonzero(rng, -6, 6), _nonzero(rng, -9, 9), rng.int(0, 1)
    if p == q:
        return _srf_middle(rng)
    squares = f"(x{_tail(-p, str())})^2 {'-' if down else '+'} (y{_tail(-q, str())})^2"
    tex = f"z = {c} - {squares}" if down else f"z = {squares}{_tail(c, str())}"
    return _point(f"Above which point does {_f(tex)} have its {'highest' if down else 'lowest'} point?", (p, q), _without([(-p, -q), (q, p), (p, -q), (-p, q)], (p, q)),
                  f"There, both squares are 0. The height is {c}.")


def _srf_cut(rng: Rng) -> Made:
    a, b, c, p = _nonzero(rng, -4, 4), _nonzero(rng, -4, 4), _nonzero(rng, -4, 4), _nonzero(rng, -3, 3)
    last = a * p * p
    return _formula_is(f"You cut {_f(f'z = {_of_two((a, 2, 0), (b, 1, 1), (c, 0, 2))}')} at {_f(f'x = {p}')}. Which curve do you see?", f"z = {_of_two((c, 0, 2), (b * p, 0, 1), (last, 0, 0))}",
                       [f"z = {_of_two((c, 0, 2), (-b * p, 0, 1), (last, 0, 0))}", f"z = {_of_two((c, 0, 2), (b * p, 0, 1), (-last, 0, 0))}", f"z = {_of_two((c, 0, 2), (b, 0, 1), (last, 0, 0))}" if p != 1 else f"z = {_of_two((c, 0, 2), (b, 0, 1))}", f"z = {_of_two((c, 0, 2), (last, 0, 0))}"],
                       f"Put {_f(str(p))} in for {_f('x')}. Only {_f(Y)} and {_f('z')} are left.")


def _srf_ring(rng: Rng) -> Made:
    top, r, up = rng.int(2, 40), rng.int(2, 9), rng.int(0, 1)
    height = top + r * r if up else top - r * r
    rule = f"x^2 + y^2 + {top}" if up else f"{top} - x^2 - y^2"
    return _length(f"The level curve of {_f(f'z = {rule}')} at the height {_f(str(height))} is a circle. What's its radius?", r, _without([r * r, 2 * r, abs(height), top], r), f"{_f(f'x^2 + y^2 = {r * r}')}, and that's the square of the radius.")


def _srf_shape(rng: Rng) -> Made:
    kind, a, b, c = rng.pick(SURFACES), rng.int(1, 5), rng.int(1, 5), rng.int(-9, 9)
    s, x_first = rng.pick((1, -1)), rng.int(0, 1)
    terms = {"bowl": ((a, 2, 0), (b, 0, 2)), "dome": ((-a, 2, 0), (-b, 0, 2)), "saddle": ((s * a, 2, 0), (-s * b, 0, 2)), "plane": ((s * a, 1, 0), (b, 0, 1)), "trough": ((a, 2, 0) if x_first else (a, 0, 2),)}[kind]
    why = {"bowl": "It opens up along both axes.", "dome": "It opens down along both axes.", "saddle": "It opens up along one axis, and down along the other one.", "plane": "There are no powers and no products of the letters.",
           "trough": f"{_f(Y if x_first else 'x')} is missing, so the same parabola runs along that axis."}[kind]
    return {"prompt": f"What does the surface {_f(f'z = {_of_two(*terms, (c, 0, 0))}')} look like?", "right": f"A {kind}", "wrong": [f"A {k}" for k in SURFACES if k != kind], "why": why}


def _srf_path(rng: Rng) -> Made:
    a, b, m = _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), _nonzero(rng, -3, 3)
    if a == b:
        return _srf_path(rng)
    line, bottom = f"y = {_lead(m)}x", 1 + m * m
    top = a + b * m * m
    return _part_is(f"You walk to the origin along the line {_f(line)}. Which value does {_f(_tall(_of_two((a, 2, 0), (b, 0, 2)), 'x^2 + y^2'))} go to?", top, bottom, [(a, 1), (b, 1), (a + b * m, 1 + m), (a + b, 2), (a - b * m * m, bottom)],
                    f"Put in {_f(line)}, and cancel {_f('x^2')}: {_f(_tall(f'{a}{_tail(b * m * m, str())}', bottom))}. Another line gives another number, so there's no limit at the origin.")


def _srf_partial(rng: Rng) -> Made:
    a, b, c, n, m, k, by_x = _nonzero(rng, -6, 6), _nonzero(rng, -9, 9), _nonzero(rng, -9, 9), rng.int(2, 4), rng.int(2, 4), rng.int(2, 4), rng.int(0, 1)
    rule = ((a, n, m), (b, k, 0), (c, 0, k))
    of_x, of_y = _of_two((a * n, n - 1, m), (b * k, k - 1, 0)), _of_two((a * m, n, m - 1), (c * k, 0, k - 1))
    right, other = (of_x, of_y) if by_x else (of_y, of_x)
    all_in = _of_two((a * n, n - 1, m), (b * k, k - 1, 0), (c, 0, k)) if by_x else _of_two((a * m, n, m - 1), (b, k, 0), (c * k, 0, k - 1))
    both = _of_two((a * n * m, n - 1, m - 1), (b * k, k - 1, 0)) if by_x else _of_two((a * n * m, n - 1, m - 1), (c * k, 0, k - 1))
    return _formula_is(f"{_rule_of_two(*rule)}. What's {_f('f_x' if by_x else 'f_y')}?", right, [other, all_in, both], f"{_f(Y if by_x else 'x')} stands still, like a number. {_f(_of_two(rule[2] if by_x else rule[1]))} doesn't change, so it disappears.")


def _srf_slope(rng: Rng) -> Made:
    a, b, c, p, q, by_x = _nonzero(rng, -4, 4), _nonzero(rng, -5, 5), _nonzero(rng, -4, 4), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3), rng.int(0, 1)
    of_x, of_y = 2 * a * p + b * q, b * p + 2 * c * q
    right, other = (of_x, of_y) if by_x else (of_y, of_x)
    name, rule = ("f_x", _of_two((2 * a, 1, 0), (b, 0, 1))) if by_x else ("f_y", _of_two((b, 1, 0), (2 * c, 0, 1)))
    return _signed_is(f"{_rule_of_two((a, 2, 0), (b, 1, 1), (c, 0, 2))}. What's {_f(f'{name}({p}, {q})')}?", right, [other, a * p * p + b * p * q + c * q * q, -right, of_x + of_y], f"{_f(f'{name} = {rule}')}. Then put in the point.")


def _srf_compass(rng: Rng) -> Made:
    a, b, p, q = _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), _nonzero(rng, -4, 4), _nonzero(rng, -4, 4)
    top, way = 10 * rng.int(20, 90), rng.pick(("east", "west", "north", "south"))
    sign = 1 if way in ("east", "north") else -1
    along, across = (2 * a * p, 2 * b * q) if way in ("east", "west") else (2 * b * q, 2 * a * p)
    right = sign * along
    name = "h_x" if way in ("east", "west") else "h_y"
    return _signed_is(f"The height of a hill in meters is {_f(f'h = {_of_two((top, 0, 0), (a, 2, 0), (b, 0, 2))}')}. {_f('x')} points to the east and {_f(Y)} to the north, both in kilometers. How many meters per kilometer does it go up toward the {way} at {_f(f'({p}, {q})')}? (Down is negative.)", right,
                      [-right, across, sign * across, right // 2], f"{_f(f'{name} = {along}')} there" + (f", and toward the {way} it's the opposite." if sign < 0 else "."))


def _srf_growth(rng: Rng) -> Made:
    a, b, k, by_x = _nonzero(rng, -6, 6), _nonzero(rng, -6, 6), rng.int(2, 6), rng.int(0, 1)
    if a in (b, 1) or b == 1:
        return _srf_growth(rng)
    up = _of_two((a, 1, 0), (b, 0, 1))
    power = f"e^{{{up}}}"
    d, other = (a, b) if by_x else (b, a)
    letter = "x" if by_x else "y"
    return _formula_is(f"{_f(f'f(x, y) = {k}{power}')}. What's {_f(f'f_{letter}')}?", f"{k * d}{power}", [f"{k * other}{power}", f"{k}{power}", f"{k * d}e^{{{_of_two((d, by_x, 1 - by_x))}}}", f"{-k * d}{power}"],
                       f"The chain rule: the power stays, and the inside gives the factor {_f(str(d))}.", f"{k * d}e^({up})")


def _srf_wave(rng: Rng) -> Made:
    a, b, cosine, by_x = rng.int(2, 9), _nonzero(rng, -9, 9), rng.int(0, 1), rng.int(0, 1)
    if abs(b) in (1, a):
        return _srf_wave(rng)
    inside = _of_two((a, 1, 0), (b, 0, 1))
    d, other = (a, b) if by_x else (b, a)
    letter, name, slope = "x" if by_x else "y", "cos" if cosine else "sin", "sin" if cosine else "cos"
    k = -1 if cosine else 1
    show = lambda size, wave: f"{_lead(size)}\\{wave}({inside})"  # noqa: E731
    return _formula_is(f"{_f(f'f(x, y) = {show(1, name)}')}. What's {_f(f'f_{letter}')}?", show(k * d, slope), [show(-k * d, slope), show(k * other, slope), show(k, slope), show(d, name)],
                       f"The outside gives {_f(show(k, slope))}, and the inside gives the factor {_f(str(d))}.", f"{k * d}{slope}({inside})")


def _srf_mixed(rng: Rng) -> Made:
    a, n, m, b, c = _nonzero(rng, -5, 5), rng.int(2, 5), rng.int(2, 5), _nonzero(rng, -9, 9), _nonzero(rng, -9, 9)
    right = _of_two((a * n * m, n - 1, m - 1))
    return _formula_is(f"{_rule_of_two((a, n, m), (b, n, 0), (c, 0, m))}. What's {_f('f_{xy}')}?", right, [_of_two((a * n * m, n - 1, m - 1), (b * n, n - 1, 0)), _of_two((a * n * (n - 1), n - 2, m)), _of_two((a * m * (m - 1), n, m - 2)), _of_two((a * n * m, n, m))],
                       f"{_f(f'f_x = {_of_two((a * n, n - 1, m), (b * n, n - 1, 0))}')}. Now {_f('x')} stands still, and {_f(Y)} moves.")


def _srf_second(rng: Rng) -> Made:
    a, n, m, b, by_x = _nonzero(rng, -5, 5), rng.int(3, 5), rng.int(3, 5), _nonzero(rng, -9, 9), rng.int(0, 1)
    of_x, of_y, mixed = (a * n * (n - 1), n - 2, m), (a * m * (m - 1), n, m - 2), (a * n * m, n - 1, m - 1)
    right, other = (of_x, of_y) if by_x else (of_y, of_x)
    first = _of_two((a * n, n - 1, m), (b, 0, 1)) if by_x else _of_two((a * m, n, m - 1), (b, 1, 0))
    letter = "x" if by_x else "y"
    return _formula_is(f"{_rule_of_two((a, n, m), (b, 1, 1))}. What's {_f(f'f_{{{letter}{letter}}}')}?", _of_two(right), [_of_two(other), _of_two(mixed, (b, 0, 0)), first, _of_two(right, (b, 0, 0))],
                       f"{_f(f'f_{letter} = {first}')}. Take the derivative for {_f(letter)} once more.")


def _srf_fits(rng: Rng) -> Made:
    c, n, m = _nonzero(rng, -6, 6), rng.int(2, 5), rng.int(2, 5)
    if n == m:
        return _srf_fits(rng)
    of_x, k = _of_two((c * n, n - 1, m)), c * m
    of_y = "k" + _of_two((1, n, m - 1))
    return _signed_is(f"A function has the slopes {_f(f'f_x = {of_x}')} and {_f(f'f_y = {of_y}')}. Which number is {_f('k')}?", k, [c * n, c * n * m, c, -k],
                      f"Both orders have to give the same: {_f(f'f_{{xy}} = {_of_two((c * n * m, n - 1, m - 1))}')} and {_f(f'f_{{yx}} = {n}k{_of_two((1, n - 1, m - 1))}')}.")


def _srf_touch(rng: Rng) -> Made:
    a, b, p, q = _nonzero(rng, -3, 3), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3)
    h, u, v = a * p * p + b * q * q, 2 * a * p, 2 * b * q
    plane = lambda *n: f"z = {_of_two((n[0], 1, 0), (n[1], 0, 1), (n[2], 0, 0))}"  # noqa: E731
    steps = _tail(u, f"(x{_tail(-p, str())})") + _tail(v, f"(y{_tail(-q, str())})")
    return _formula_is(f"Which plane touches {_f(f'z = {_of_two((a, 2, 0), (b, 0, 2))}')} above {_f(f'({p}, {q})')}?", plane(u, v, -h), [plane(u, v, h), plane(-u, -v, h), plane(a * p, b * q, 0), plane(u, v, 0), plane(-u, v, -h)],
                       f"The height is {h}, and the slopes are {u} and {v}: {_f(f'z = {h}{steps}')}.")


def _srf_plane(rng: Rng) -> Made:
    p, q, h, u, v, i, j = rng.int(-4, 4), rng.int(-4, 4), rng.int(-9, 20), _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3)
    right = h + u * i + v * j
    given = _said(f"f({p}, {q}) = {h}", f"f_x({p}, {q}) = {u}", f"f_y({p}, {q}) = {v}")
    return _signed_is(f"You know {_f(given)}. How high is the tangent plane above {_f(f'({p + i}, {q + j})')}?", right, [h + u * j + v * i, h - u * i - v * j, h + u + v, h + u * (p + i) + v * (q + j)],
                      f"Go {i} in {_f('x')} and {j} in {_f(Y)}: {_f(f'{h} + {_signed(u)} {DOT} {_signed(i)} + {_signed(v)} {DOT} {_signed(j)}')}.")


def _srf_nearby(rng: Rng) -> Made:
    p, q, h, u, v, i, j = rng.int(1, 9), rng.int(1, 9), rng.int(5, 40), _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3)
    change = u * i + v * j
    if change == 0:
        return _srf_nearby(rng)
    right = 10 * h + change
    step = lambda n: _signed_decimal(n) if n > 0 else f"({_signed_decimal(n)})"  # noqa: E731
    given = _said(f"f({p}, {q}) = {h}", f"f_x({p}, {q}) = {u}", f"f_y({p}, {q}) = {v}")
    return _tenths_is(f"You know {_f(given)}. About how large is {_f(f'f({_signed_decimal(10 * p + i)}, {_signed_decimal(10 * q + j)})')}?", right, [10 * h - change, 10 * (h + change), 10 * h + u * j + v * i, 10 * h + u + v],
                      f"The change is about {_f(f'{_signed(u)} {DOT} {step(i)} + {_signed(v)} {DOT} {step(j)} = {_signed_decimal(change)}')}.")


def _srf_error(rng: Rng) -> Made:
    a, b, i, j = rng.int(4, 30), rng.int(4, 30), rng.int(1, 5), rng.int(1, 5)
    if a == b:
        return _srf_error(rng)
    right = b * i + a * j
    return _tenths_is(f"A rectangle is {a} cm long and {b} cm wide. The length can be off by {_decimal(i, 1)} cm, and the width by {_decimal(j, 1)} cm. By about how many cm² can the area be off, at worst?", right, [a * i + b * j, i + j, b * i, a * j, 2 * right],
                      f"Slope times error, for both sides: {_f(f'{b} {DOT} {_decimal(i, 1)} + {a} {DOT} {_decimal(j, 1)}')}.")


def _srf_percent(rng: Rng) -> Made:
    n, m, i, j = rng.int(1, 4), rng.int(1, 3), rng.int(1, 5), rng.int(1, 5)
    if n == m == 1:
        return _srf_percent(rng)
    right = n * i + m * j
    return _signed_is(f"{_f(f'f = {_of_two((1, n, m))}')}. {_f('x')} can be off by {i}%, and {_f(Y)} by {j}%. By about how many percent can {_f('f')} be off, at worst?", right, [i + j, m * i + n * j, i * j, n * i, (n + m) * (i + j)],
                      f"In a product, the errors in percent add up, and each one counts as often as its letter: {_f(f'{n} {DOT} {i} + {m} {DOT} {j}')}.")


def _srf_normal(rng: Rng) -> Made:
    a, b, c, p, q = _nonzero(rng, -3, 3), _nonzero(rng, -4, 4), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3)
    u, v, h = 2 * a * p + b * q, b * p + 2 * c * q, a * p * p + b * p * q + c * q * q
    return _vector(f"An arrow is perpendicular to the surface {_f(f'z = {_of_two((a, 2, 0), (b, 1, 1), (c, 0, 2))}')} above {_f(f'({p}, {q})')}, and its last number is {_f('-1')}. Which arrow is it?", [u, v, -1], _without_rows([[p, q, -1], [v, u, -1], [u, v, h], [-u, -v, -1]], [u, v, -1]),
                   "Its first two numbers are the slopes in both directions.")


def _srf_arrow(rng: Rng) -> Made:
    a, b, c, p, q, down = _nonzero(rng, -4, 4), _nonzero(rng, -4, 4), _nonzero(rng, -4, 4), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3), rng.int(0, 1)
    u, v = 2 * a * p + b * q, b * p + 2 * c * q
    if (u, v) == (0, 0):
        return _srf_arrow(rng)
    rule = _of_two((a, 2, 0), (b, 1, 1), (c, 0, 2))
    why = f"{_f(f'{NABLA} = ({_of_two((2 * a, 1, 0), (b, 0, 1))}, {_of_two((b, 1, 0), (2 * c, 0, 1))})')}"
    if down:
        return _point(f"The height of the ground is {_f(rule)}. At {_f(f'({p}, {q})')}, a ball starts to roll the steepest way down. Which arrow is that, as long as the gradient?", (-u, -v), _without([(u, v), (-v, -u), (-p, -q), (-u, v)], (-u, -v)), f"{why}. The ball rolls against it.")
    return _point(f"{_f(f'f(x, y) = {rule}')}. What's the gradient at {_f(f'({p}, {q})')}?", (u, v), _without([(v, u), (-u, -v), (2 * a * p, 2 * c * q), (u, -v)], (u, v)), f"{why}. Then put in the point.")


def _srf_three(rng: Rng) -> Made:
    a, b, p, q, r = _nonzero(rng, -4, 4), _nonzero(rng, -4, 4), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3)
    right = [a * q, a * p + 2 * b * q * r, b * q * q]
    rule = _of_two((a, 1, 1, 0), (b, 0, 2, 1), letters="xyz")
    slopes = ", ".join((_of_two((a, 0, 1)), _of_two((a, 1, 0, 0), (2 * b, 0, 1, 1), letters="xyz"), _of_two((b, 0, 2))))
    return _vector(f"{_f(f'f(x, y, z) = {rule}')}. What's the gradient at {_f(_places((p, q, r)))}?", right, _without_rows([[a * p, a * q + 2 * b * q * r, b * q * q], [a * q, a * p, b * q * q], [a * q, 2 * b * q * r, b * q * q], [-t for t in right]], right),
                   f"{_f(f'{NABLA} = ({slopes})')}. Then put in the point.")


def _srf_steepest(rng: Rng) -> Made:
    u, v, c = _triple(rng, 60)
    u, v = u * rng.pick((1, -1)), v * rng.pick((1, -1))
    return _length(f"At a point, the slopes are {_f(f'f_x = {u}')} and {_f(f'f_y = {v}')}. How large is the steepest slope there, in any direction?", c, _without([abs(u) + abs(v), max(abs(u), abs(v)), abs(u + v), c * c], c), f"The length of the gradient: {_f(f'{ROOT}{{{u * u} + {v * v}}} = {c}')}.")


def _srf_toward(rng: Rng) -> Made:
    u, v = _nonzero(rng, -9, 9), _nonzero(rng, -9, 9)
    a, b, c = _triple(rng, 13)
    a, b = a * rng.pick((1, -1)), b * rng.pick((1, -1))
    top = u * a + v * b
    return _part_is(f"The gradient at a point is {_f(f'({u}, {v})')}. How steep is it there in the direction {_f(f'({a}, {b})')}?", top, c, [(top, 1), (u * b + v * a, c), (u * a - v * b, c), (top, c * c)],
                    f"The direction is {c} long, so divide by it: {_f(_tall(f'{_signed(u)} {DOT} {_signed(a)} + {_signed(v)} {DOT} {_signed(b)}', c))}.")


def _srf_climb(rng: Rng) -> Made:
    a, b, p, q = _nonzero(rng, -3, 3), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3)
    d, e, c = _triple(rng, 5)
    d, e = d * rng.pick((1, -1)), e * rng.pick((1, -1))
    u, v = 2 * a * p, 2 * b * q
    top = u * d + v * e
    return _part_is(f"{_rule_of_two((a, 2, 0), (b, 0, 2))}. How steep is it at {_f(f'({p}, {q})')} in the direction {_f(f'({d}, {e})')}?", top, c, [(top, 1), (a * p * p + b * q * q, 1), (p * d + q * e, c), (u * e + v * d, c), (-top, c)],
                    f"The gradient is {_f(f'({u}, {v})')}, and the direction is {c} long: {_f(_tall(f'{u * d}{_tail(v * e, str())}' if u * d else str(v * e), c))}.")


def _srf_angle(rng: Rng) -> Made:
    size, angle = 2 * rng.int(1, 20), rng.pick((60, 90, 120, 180))
    right = {60: size // 2, 90: 0, 120: -size // 2, 180: -size}[angle]
    return _signed_is(f"The gradient is {size} long. How steep is it in a direction that's {angle}° away from the gradient?", right, [size, size // 2, -size // 2, 0, -size], f"{_f(f'{size} {DOT} {chr(92)}cos {angle}^{chr(92)}circ')}")


def _srf_flat(rng: Rng) -> Made:
    a, b, p, q, c = _nonzero(rng, -4, 4), _nonzero(rng, -4, 4), _nonzero(rng, -6, 6), _nonzero(rng, -6, 6), rng.int(-9, 9)
    if p == q:
        return _srf_flat(rng)
    return _point(f"At which point is the gradient of {_f(_of_two((a, 2, 0), (b, 0, 2), (-2 * a * p, 1, 0), (-2 * b * q, 0, 1), (c, 0, 0)))} zero?", (p, q), _without([(-p, -q), (q, p), (2 * p, 2 * q), (0, 0)], (p, q)),
                  f"{_f(f'{_of_two((2 * a, 1, 0), (-2 * a * p, 0, 0))} = 0')} and {_f(f'{_of_two((2 * b, 0, 1), (-2 * b * q, 0, 0))} = 0')}")


def _srf_level(rng: Rng) -> Made:
    u, v, k = _nonzero(rng, -7, 7), _nonzero(rng, -7, 7), _nonzero(rng, -3, 3)
    a, b = _lowest(u, v)
    if abs(u) == abs(v):
        return _srf_level(rng)
    first, right = b * k, -a * k
    return _signed_is(f"The gradient at a point is {_f(f'({u}, {v})')}. In the direction {_f(f'({first}, n)')}, it stays level. Which number is {_f('n')}?", right, [-right, u, v, first, -first], f"The dot product has to be 0: {_f(f'{u * first}{_tail(v, chr(110))} = 0')}.")


def _srf_tangent(rng: Rng) -> Made:
    a, b, p, q = rng.int(1, 4), _nonzero(rng, -4, 4), _nonzero(rng, -4, 4), _nonzero(rng, -4, 4)
    c = a * p * p + b * q * q
    if c == 0:
        return _srf_tangent(rng)
    line = lambda u, v, w: f"{_of_two((u, 1, 0), (v, 0, 1))} = {w}"  # noqa: E731
    return _formula_is(f"Which line touches {_f(f'{_of_two((a, 2, 0), (b, 0, 2))} = {c}')} at {_f(f'({p}, {q})')}?", line(a * p, b * q, c), [line(a * p, b * q, 2 * c), line(b * q, a * p, c), line(a * p, -b * q, c), line(a * p, b * q, -c)],
                       f"The gradient {_f(f'({2 * a * p}, {2 * b * q})')} is perpendicular to it, and half of it is enough.")


def _srf_ball(rng: Rng) -> Made:
    p, q, r = _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), _nonzero(rng, -5, 5)
    s = p * p + q * q + r * r
    plane = lambda u, v, w, k: f"{_of_two((u, 1, 0, 0), (v, 0, 1, 0), (w, 0, 0, 1), letters='xyz')} = {k}"  # noqa: E731
    return _formula_is(f"Which plane touches the sphere {_f(f'x^2 + y^2 + z^2 = {s}')} at {_f(_places((p, q, r)))}?", plane(p, q, r, s), [plane(p, q, r, 2 * s), plane(p, q, -r, s), plane(p, q, r, -s), plane(1, 1, 1, p + q + r) if not p == q == r else plane(1, 1, 1, 0)],
                       "The radius is perpendicular to it, so the numbers of the point go in front of the letters.")


def _srf_walk(rng: Rng) -> Made:
    u, v, i, j = _nonzero(rng, -7, 7), _nonzero(rng, -7, 7), _nonzero(rng, -7, 7), _nonzero(rng, -7, 7)
    right = u * i + v * j
    given = _said(f"f_x = {u}", f"f_y = {v}", f"x'(t) = {i}", f"y'(t) = {j}")
    return _signed_is(f"At one moment, {_f(given)}. How fast does {_f('f')} change with {_f('t')}?", right, [u * j + v * i, u * i - v * j, u + v + i + j, (u + v) * (i + j)], f"Multiply along each way, and add: {_f(f'{_signed(u)} {DOT} {_signed(i)} + {_signed(v)} {DOT} {_signed(j)}')}.")


def _srf_time(rng: Rng) -> Made:
    a, b, c, d = _nonzero(rng, -4, 4), _nonzero(rng, -4, 4), rng.int(2, 4), rng.int(1, 3)
    first, last = 2 * a * c * c, 4 * b * d * d
    rule, y = _of_two((a, 2, 0), (b, 0, 2)), f"{_in_front(d)}t^2"
    show = lambda p, q, n=3: _of_two((q, n), (p, 1), letters="t")  # noqa: E731
    return _formula_is(f"{_f(f'z = {rule}')} with {_f(f'x = {c}t')} and {_f(f'y = {y}')}. What's {_f(_tall('dz', 'dt'))}?", show(first, last), [show(first, last // 2), show(first // c, last // d if d > 1 else -last), show(-first, last), show(first, last, 2)],
                       f"{_f(f'{_of_two((2 * a, 1, 0))} {DOT} {c}{_tail(2 * b, Y)} {DOT} {2 * d}t')}, and then put in {_f('x')} and {_f(Y)}.")


def _srf_sides(rng: Rng) -> Made:
    a, b, i, j = rng.int(3, 20), rng.int(3, 20), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3)
    if a == b:
        return _srf_sides(rng)
    right = b * i + a * j
    move = lambda k: f"{'grows' if k > 0 else 'shrinks'} by {abs(k)} cm"  # noqa: E731
    return _signed_is(f"A rectangle is {a} cm long and {b} cm wide. Each minute, the length {move(i)}, and the width {move(j)}. How fast does the area change right now, in cm² per minute?", right, [a * i + b * j, i * j, b * i - a * j, 2 * (i + j)], f"{_f(f'{b} {DOT} {_signed(i)} + {a} {DOT} {_signed(j)}')}")


def _srf_curve(rng: Rng) -> Made:
    a, b, c, p, q = rng.int(1, 4), _nonzero(rng, -4, 4), _nonzero(rng, -4, 4), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3)
    u, v, k = 2 * a * p + b * q, b * p + 2 * c * q, a * p * p + b * p * q + c * q * q
    if v == 0:
        return _srf_curve(rng)
    return _part_is(f"How steep is the curve {_f(f'{_of_two((a, 2, 0), (b, 1, 1), (c, 0, 2))} = {k}')} at {_f(f'({p}, {q})')}?", -u, v, [(u, v), (-v, u), (v, u), (-p, q), (2 * a * p, 2 * c * q)], f"{_f(f'F_x = {u}')} and {_f(f'F_y = {v}')}, so it's {_f(f'-{_tall(u, v)}')}.")


def _srf_implicit(rng: Rng) -> Made:
    a, b, c, p, q, r, by_x = rng.int(1, 4), rng.int(1, 4), rng.int(1, 4), _nonzero(rng, -4, 4), _nonzero(rng, -4, 4), _nonzero(rng, -4, 4), rng.int(0, 1)
    k = a * p * p + b * q * q + c * r * r
    top, other, letter = (a * p, b * q, "x") if by_x else (b * q, a * p, "y")
    rule = _of_two((a, 2, 0, 0), (b, 0, 2, 0), (c, 0, 0, 2), letters="xyz")
    return _part_is(f"{_f(f'{rule} = {k}')} ties {_f('z')} to {_f('x')} and {_f(Y)}. What's {_f(_tall(f'{chr(92)}partial z', f'{chr(92)}partial {letter}'))} at {_f(_places((p, q, r)))}?", -top, c * r, [(top, c * r), (-c * r, top), (-other, c * r), (-top, r)],
                    f"{_f(f'F_{letter} = {2 * top}')} and {_f(f'F_z = {2 * c * r}')}, so it's {_f(f'-{_tall(2 * top, 2 * c * r)}')}.")


def _srf_step(rng: Rng) -> Made:
    a, b, part = rng.int(1, 3), rng.int(1, 3), rng.pick((2, 4, 10))
    p, q = part * _nonzero(rng, -5, 5), part * _nonzero(rng, -5, 5)
    u, v = 2 * a * p // part, 2 * b * q // part
    size = {2: "0.5", 4: "0.25", 10: "0.1"}[part]
    return _point(f"You look for the lowest point of {_f(f'f = {_of_two((a, 2, 0), (b, 0, 2))}')} with small steps against the gradient: {_f(f'(x, y) {chr(92)}to (x, y) - {size} {DOT} {NABLA}')}. Where do you get from {_f(f'({p}, {q})')} with one step?", (p - u, q - v), _without([(p + u, q + v), (u, v), (p - 2 * a * p, q - 2 * b * q), (-u, -v), (p, q)], (p - u, q - v)),
                  f"The gradient is {_f(f'({2 * a * p}, {2 * b * q})')}, so the step is {_f(f'({-u}, {-v})')}.")


LAMBDA = f"{chr(92)}lambda"
XYZ = "xyz"
SQUARED, X_ = "u^2", "x"
#: Three whole numbers and the length of their arrow.
TRIOS = ((1, 2, 2, 3), (2, 3, 6, 7), (1, 4, 8, 9), (4, 4, 7, 9), (2, 6, 9, 11), (2, 1, 2, 3), (6, 2, 3, 7), (8, 1, 4, 9))
PLACES = ("A peak", "A valley", "A pass", "The test can't tell")


def _pks_verdict(d: int, first: int) -> int:
    """Which of the PLACES it is."""
    return 3 if d == 0 else 2 if d < 0 else 1 if first > 0 else 0


def _kind_is(ask: str, right: int, why: str) -> Made:
    return {"prompt": ask, "right": PLACES[right], "wrong": [p for i, p in enumerate(PLACES) if i != right], "why": why}


def _quadratic_at(a: int, b: int, c: int, p: int, q: int, height: int = 0) -> str:
    """``ax^2 + bxy + cy^2`` and more, so that it's level at (p, q). ``height`` is the number at the end."""
    return _of_two((a, 2, 0), (b, 1, 1), (c, 0, 2), (-2 * a * p - b * q, 1, 0), (-b * p - 2 * c * q, 0, 1), (height, 0, 0))


def _pks_coupled(rng: Rng) -> Made:
    a, b, c, p, q = _nonzero(rng, -3, 3), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3), _nonzero(rng, -5, 5), _nonzero(rng, -5, 5)
    if p == q or 4 * a * c == b * b:
        return _pks_coupled(rng)
    u, v = -2 * a * p - b * q, -b * p - 2 * c * q
    return _point(f"Where's the critical point of {_f(_quadratic_at(a, b, c, p, q))}?", (p, q), _without([(q, p), (-p, -q), (p, -q), (u, v)], (p, q)),
                  f"{_f(f'{_of_two((2 * a, 1, 0), (b, 0, 1), (u, 0, 0))} = 0')} and {_f(f'{_of_two((b, 1, 0), (2 * c, 0, 1), (v, 0, 0))} = 0')}")


def _pks_product(rng: Rng) -> Made:
    a, b, k = _nonzero(rng, -9, 9), _nonzero(rng, -9, 9), rng.int(1, 5)
    if a == b:
        return _pks_product(rng)
    return _point(f"Where's the critical point of {_f(_of_two((k, 1, 1), (k * a, 1, 0), (k * b, 0, 1)))}?", (-b, -a), _without([(-a, -b), (a, b), (b, a), (0, 0)], (-b, -a)),
                  f"{_f(f'f_x = {_of_two((k, 0, 1), (k * a, 0, 0))}')} and {_f(f'f_y = {_of_two((k, 1, 0), (k * b, 0, 0))}')}")


def _pks_cubes(rng: Rng) -> Made:
    k, s = rng.int(1, 12), rng.pick((1, -1))
    p = s * k
    return _point(f"{_f(_of_two((1, 3, 0), (1, 0, 3), (-3 * p, 1, 1)))} has two critical points. One of them is the origin. Where's the other one?", (p, p), _without([(-p, -p), (3 * p, 3 * p), (p, -p), (p * p, p * p)], (p, p)),
                  f"{_f(f'x^2 = {_lead(p)}y')} and {_f(f'y^2 = {_lead(p)}x')}. Both letters have to be the same.")


def _pks_count(rng: Rng) -> Made:
    parts = []
    for letter in "xy":
        kind, a, s = rng.int(0, 3), rng.int(1, 5), rng.pick((1, -1))
        size = {0: 2, 1: 2, 2: 1, 3: 3}[kind]
        terms = {0: ((s, 3), (-3 * s * a * a, 1)), 1: ((s, 3), (-3 * s * a, 2)), 2: ((s * a, 2), (2 * s * a * a, 1)), 3: ((s, 4), (-2 * s * a * a, 2))}[kind]
        parts.append((size, [(k, n, 0) if letter == "x" else (k, 0, n) for k, n in terms]))
    (m, first), (n, last) = parts
    right = m * n
    return _length(f"How many critical points does {_f(_of_two(*first, *last))} have?", right, _without([m + n, m, n, right + 1, right + 2], right), f"{_f('f_x = 0')} has {m} solution{'s' if m > 1 else ''} and {_f('f_y = 0')} has {n}. Each {_f('x')} goes with each {_f(Y)}.")


def _pks_height(rng: Rng) -> Made:
    a, b, p, q, c = rng.int(1, 3), rng.int(1, 3), _nonzero(rng, -4, 4), _nonzero(rng, -4, 4), rng.int(-9, 20)
    s = rng.pick((1, -1))
    drop = s * (a * p * p + b * q * q)
    return _signed_is(f"How high is {_f(_quadratic_at(s * a, 0, s * b, p, q, c))} at its critical point?", c - drop, [c, c + drop, -drop, c - drop - 1], f"It's level at {_f(f'({p}, {q})')}. Put this point in.")


def _pks_three(rng: Rng) -> Made:
    p, q, r = _nonzero(rng, -6, 6), _nonzero(rng, -6, 6), _nonzero(rng, -6, 6)
    if len({p, q, r}) == 1:
        return _pks_three(rng)
    rule = _of_two((1, 2, 0, 0), (1, 0, 2, 0), (1, 0, 0, 2), (-2 * p, 1, 0, 0), (-2 * q, 0, 1, 0), (-2 * r, 0, 0, 1), letters="xyz")
    return _vector(f"Where's the critical point of {_f(rule)}?", [p, q, r], _without_rows([[-p, -q, -r], [2 * p, 2 * q, 2 * r], [r, q, p], [q, p, r]], [p, q, r]), "Three letters, three slopes, and each of them has to be 0.")


def _pks_number(rng: Rng) -> Made:
    a, b, c = _nonzero(rng, -9, 9), _nonzero(rng, -9, 9), _nonzero(rng, -9, 9)
    right = a * b - c * c
    given = _said(f"f_{{xx}} = {a}", f"f_{{yy}} = {b}", f"f_{{xy}} = {c}")
    return _signed_is(f"At a critical point, {_f(given)}. How large is {_f('D')}?", right, [a * b + c * c, a * b - c, a * b - 2 * c, c * c - a * b, a + b - c], f"{_f(f'{_signed(a)} {DOT} {_signed(b)} - {_signed(c)}^2')}")


def _pks_verdict_of(rng: Rng) -> Made:
    want, m, n = rng.int(0, 3), rng.int(1, 4), rng.int(1, 4)
    s, c = rng.pick((1, -1)), rng.int(1, 9)
    if want == 3:
        a, b, c = s * m * m, s * n * n, m * n * rng.pick((1, -1))
    elif want == 2:
        a, b = s * m, rng.pick((1, -1)) * n
        c += 4
    else:
        c = rng.int(-3, 3)
        a, b = (m + 3) * (1 if want else -1), (n + 3) * (1 if want else -1)
    d = a * b - c * c
    given = _said(f"f_{{xx}} = {a}", f"f_{{yy}} = {b}", f"f_{{xy}} = {c}")
    bend = f" and {_f(f'f_{{xx}} = {a}')}" if want < 2 else ""
    why = ("It bends the same way in every direction: down.", "It bends the same way in every direction: up.", "It goes up in some directions and down in others.", "Look at the values around the point instead.")[want]
    return _kind_is(f"At a critical point, {_f(given)}. What is it?", _pks_verdict(d, a), f"{_f(f'D = {d}')}{bend}. {why}")


def _pks_quadratic(rng: Rng) -> Made:
    a, c, b = _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), rng.int(-9, 9)
    d = 4 * a * c - b * b
    if d == 0:
        return _pks_quadratic(rng)
    return _kind_is(f"What's at the origin of {_f(f'z = {_of_two((a, 2, 0), (b, 1, 1), (c, 0, 2))}')}?", _pks_verdict(d, a), f"{_f(f'D = {_signed(2 * a)} {DOT} {_signed(2 * c)} - {_signed(b)}^2 = {d}')}" + (f", and {_f(f'f_{{xx}} = {2 * a}')}." if d > 0 else "."))


def _pks_which(rng: Rng) -> Made:
    a, b, top = rng.int(1, 6), rng.int(1, 6), rng.int(0, 1)
    if a == b:
        return _pks_which(rng)
    s = -1 if top else 1
    return _point(f"{_f(_of_two((1, 3, 0), (1, 0, 3), (-3 * a * a, 1, 0), (-3 * b * b, 0, 1)))} has four critical points. Which one is the {'peak' if top else 'valley'}?", (s * a, s * b), [(-s * a, -s * b), (a, -b), (-a, b)],
                  f"{_f('f_{xx} = 6x')} and {_f('f_{yy} = 6y')} both have to be {'below' if top else 'above'} 0.")


def _pks_spot(rng: Rng) -> Made:
    a, b, c, p, q = _nonzero(rng, -3, 3), _nonzero(rng, -5, 5), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3)
    right = 12 * a * p * c - b * b
    return _signed_is(f"{_rule_of_two((a, 3, 0), (b, 1, 1), (c, 0, 2))}. How large is {_f('D')} at {_f(f'({p}, {q})')}?", right, [12 * a * p * c + b * b, 6 * a * p + 2 * c - b * b, 12 * a * p * c - b, 12 * a * q * c - b * b, 6 * a * p * c - b * b],
                      f"{_f(f'f_{{xx}} = {6 * a}x')}, {_f(f'f_{{yy}} = {2 * c}')} and {_f(f'f_{{xy}} = {b}')}.")


def _pks_border(rng: Rng) -> Made:
    m, n = rng.int(1, 7), rng.int(1, 7)
    right = 2 * m * n
    return _length(f"{_f(f'z = {_of_two((m * m, 2, 0))} + kxy{_tail(n * n, Y)}^2')} has a valley at the origin for small {_f('k')}. At which positive {_f('k')} does that end?", right, _without([m * n, m + n, m * m * n * n, m * m + n * n], right),
                   f"There, {_f(f'D = {2 * m * m} {DOT} {2 * n * n} - k^2')} is 0.")


def _pks_diagonal(rng: Rng) -> Made:
    a, c, b, m = _nonzero(rng, -4, 4), _nonzero(rng, -4, 4), _nonzero(rng, -9, 9), _nonzero(rng, -3, 3)
    size = a + b * m + c * m * m
    if size == 0:
        return _pks_diagonal(rng)
    show = lambda k: _of_two((k, 2, 0))  # noqa: E731
    others = _without([a - b * m + c * m * m, a + b * m + c * m, a + b + c, a + c, 2 * size, -size, size + 1, 3 * size], size)
    return _formula_is(f"You walk through the origin along the line {_f(f'y = {_lead(m)}x')}. What does {_f(f'z = {_of_two((a, 2, 0), (b, 1, 1), (c, 0, 2))}')} look like on this way?", f"z = {show(size)}", [f"z = {show(k)}" for k in others if k],
                       f"Put in {_f(f'{_lead(m)}x')} for {_f(Y)}. So it goes {'up' if size > 0 else 'down'} on this line.")


def _pks_leftover(rng: Rng) -> Made:
    b, c = _nonzero(rng, -7, 7), rng.int(-9, 60)
    right = c - b * b
    if c == 0 or right == 0:
        return _pks_leftover(rng)
    square = f"(x{_tail(b, Y)})^2"
    return _signed_is(f"{_f(f'{_of_two((1, 2, 0), (2 * b, 1, 1), (c, 0, 2))} = {square} + ky^2')}. Which number is {_f('k')}?", right, [c, c + b * b, c - 2 * b, -b * b, c - 4 * b * b], f"The square has {_f(_of_two((b * b, 0, 2)))} in it already. What's missing is {_f(f'{c} - {b * b}')}.")


def _pks_lowest(rng: Rng) -> Made:
    b, q, c, down = _nonzero(rng, -4, 4), _nonzero(rng, -6, 6), rng.int(-9, 9), rng.int(0, 1)
    s = -1 if down else 1
    whole = _of_two((s, 2, 0), (s * 2 * b, 1, 1), (s * (b * b + 1), 0, 2), (-2 * s * q, 0, 1), (c + s * q * q, 0, 0))
    first, last = f"(x{_tail(b, Y)})^2", f"(y{_tail(-q, str())})^2"
    return _signed_is(f"What's the {'highest' if down else 'lowest'} value of {_f(whole)}?", c, [c + s * q * q, c - s * q * q, -s * q * q, q], f"With squares, it's {_f(f'-{first} - {last}{_tail(c, str())}' if down else f'{first} + {last}{_tail(c, str())}')}.")


def _pks_zeros(rng: Rng) -> Made:
    b, q, k, c = _nonzero(rng, -5, 5), _nonzero(rng, -6, 6), rng.int(1, 5), rng.int(1, 20)
    p = -b * q
    if p == q:
        return _pks_zeros(rng)
    return _point(f"Where's the lowest point of {_f(f'(x{_tail(b, Y)})^2 + {_in_front(k)}(y{_tail(-q, str())})^2 + {c}')}?", (p, q), _without([(-p, q), (q, p), (0, q), (-p, -q), (-b, q)], (p, q)), f"Both squares have to be 0. First {_f(f'y = {q}')}, and then {_f(f'x = {_lead(-b)}y')}.")


def _pks_standin(rng: Rng) -> Made:
    h, u, v, a, b, c = _nonzero(rng, -9, 9), _nonzero(rng, -6, 6), _nonzero(rng, -6, 6), _nonzero(rng, -4, 4), _nonzero(rng, -6, 6), _nonzero(rng, -4, 4)
    show = lambda p, q, r: _of_two((h, 0, 0), (u, 1, 0), (v, 0, 1), (p, 2, 0), (q, 1, 1), (r, 0, 2))  # noqa: E731
    slopes, bends = _said(f"f = {h}", f"f_x = {u}", f"f_y = {v}"), _said(f"f_{{xx}} = {2 * a}", f"f_{{xy}} = {b}", f"f_{{yy}} = {2 * c}")
    return _formula_is(f"At the origin, {_f(slopes)}, and {_f(bends)}. What's the stand-in of second degree?", show(a, b, c), [show(2 * a, b, 2 * c), show(2 * a, 2 * b, 2 * c), show(a, 2 * b, c), show(c, b, a), show(a, -b, c)],
                       "Half of the pure second derivatives goes with the squares. The mixed one counts in full.")


def _pks_exponential(rng: Rng) -> Made:
    a, b, which = _nonzero(rng, -6, 6), _nonzero(rng, -6, 6), rng.int(0, 2)
    n, d = ((a * a, 2), (a * b, 1), (b * b, 2))[which]
    part = ("x^2", "xy", "y^2")[which]
    power = f"e^{{{_of_two((a, 1, 0), (b, 0, 1))}}}"
    return _part_is(f"Which number stands in front of {_f(part)} in the stand-in of second degree for {_f(power)} at the origin?", n, d, [(n, 3 - d), (-n, d), (a + b, 1), (a, 1), (2 * n, d)],
                    f"{_f('e^u')} is about {_f(f'1 + u + {_tall(SQUARED, 2)}')}, with {_f(f'u = {_of_two((a, 1, 0), (b, 0, 1))}')}.")


def _pks_mean(rng: Rng) -> Made:
    m, i, j = rng.int(3, 20), _nonzero(rng, -7, 7), _nonzero(rng, -7, 7)
    a, b, c = m + i, m + j, m - i - j
    if len({a, b, c}) < 3:
        return _pks_mean(rng)
    squares = " + ".join(f"(c{_tail(-v, str())})^2" if v else "c^2" for v in (a, b, c))
    middle = sorted((a, b, c))[1]
    return _signed_is(f"Which number {_f('c')} makes {_f(squares)} as small as possible?", m, [middle, a + b + c, min(a, b, c), max(a, b, c)], f"It's the mean: {_f(_tall(f'{a}{_tail(b, str())}{_tail(c, str())}', 3))}.")


def _pks_origin(rng: Rng) -> Made:
    p, q, a, b = rng.int(1, 4), rng.int(1, 4), rng.int(1, 12), rng.int(1, 12)
    if p == q or a * q == b * p:
        return _pks_origin(rng)
    top, bottom = p * a + q * b, p * p + q * q
    return _part_is(f"The line {_f('y = mx')} should fit the points {_f(f'({p}, {a})')} and {_f(f'({q}, {b})')} as well as possible. Which {_f('m')} has the smallest sum of squares?", top, bottom, [(a + b, p + q), (b - a, q - p), (p * b + q * a, bottom), (bottom, top)],
                    f"{_f(_tall(f'{p} {DOT} {a} + {q} {DOT} {b}', f'{p}^2 + {q}^2'))}: the sum of {_f('xy')}, divided by the sum of {_f('x^2')}.")


def _pks_line(rng: Rng) -> Made:
    m, b, e = _nonzero(rng, -5, 5), rng.int(-5, 9), _nonzero(rng, -3, 3)
    ys, ask_slope = [b + e, m + b - 2 * e, 2 * m + b + e], rng.int(0, 1)
    points = f"{_f(f'(0, {ys[0]})')}, {_f(f'(1, {ys[1]})')} and {_f(f'(2, {ys[2]})')}"
    n = sum(ys)
    right = m if ask_slope else b
    return _signed_is(f"Which {_f('m' if ask_slope else 'b')} does the line {_f('y = mx + b')} have that fits {points} best?", right, [ys[1] - ys[0], ys[0], ys[2] - ys[1], b if ask_slope else m, ys[2] - ys[0], right + 1],
                      f"{_f(f'5m + 3b = {ys[1] + 2 * ys[2]}')} and {_f(f'3m + 3b = {n}')}")


def _pks_plane(rng: Rng) -> Made:
    a, b, c, t = _nonzero(rng, -4, 4), _nonzero(rng, -4, 4), _nonzero(rng, -4, 4), rng.int(1, 4)
    n = a * a + b * b + c * c
    right = [a * t, b * t, c * t]
    wrong = [[a * (t + 1), b * (t + 1), c * (t + 1)], [-v for v in right], [c * t, b * t, a * t], [a * t, b * t, -c * t], [n * t, 0, 0]]
    return _vector(f"Which point of the plane {_f(f'{_of_two((a, 1, 0, 0), (b, 0, 1, 0), (c, 0, 0, 1), letters=XYZ)} = {n * t}')} is closest to the origin?", right, _without_rows(wrong, right), f"Walk along {_f(_places((a, b, c)))}, straight into the plane. After {t} step{'s' if t > 1 else ''}, you're there.")


def _pks_far(rng: Rng) -> Made:
    a, b, c, n = rng.pick(TRIOS)
    a, b, c, t = a * rng.pick((1, -1)), b * rng.pick((1, -1)), c * rng.pick((1, -1)), rng.int(2, 12)
    return _length(f"How far is the plane {_f(f'{_of_two((a, 1, 0, 0), (b, 0, 1, 0), (c, 0, 0, 1), letters=XYZ)} = {n * t}')} from the origin?", t, _without([n * t, n, n * n, t * t], t), f"The arrow {_f(_places((a, b, c)))} is {n} long, so divide {n * t} by {n}.")


def _pks_houses(rng: Rng) -> Made:
    p, q, i, j, k, m = rng.int(1, 9), rng.int(1, 9), _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), _nonzero(rng, -5, 5)
    if p == q:
        return _pks_houses(rng)
    a, b, c = (p + i, q + k), (p + j, q + m), (p - i - j, q - k - m)
    if len({a, b, c}) < 3:
        return _pks_houses(rng)
    where = f"{_f(_places(a))}, {_f(_places(b))} and {_f(_places(c))}"
    return _point(f"Where's the sum of the squares of the distances to {where} as small as possible?", (p, q), _without([(q, p), (3 * p, 3 * q), a, b], (p, q)), "Take the mean of the x's and the mean of the y's.")


def _pks_share(rng: Rng) -> Made:
    n = rng.int(2, 20)
    return _length(f"Three positive numbers have the sum {3 * n}. How large can their product be?", n ** 3, _without([3 * n, n * n, 3 * n * n, 9 * n], n ** 3), f"All three are {n}: {_f(f'{n}^3')}.")


def _pks_box(rng: Rng) -> Made:
    h, ask = rng.int(1, 9), rng.int(0, 2)
    side, volume, area = 2 * h, 4 * h ** 3, 12 * h * h
    what = ("How long is a side of the bottom, in dm?", "How high is it, in dm?", "How much material does it need, in dm²?")[ask]
    right = (side, h, area)[ask]
    return _length(f"An open box should hold {volume} dm³ with as little material as possible. {what}", right, _without([side, h, area, 4 * h, 6 * h * h, 4 * h * h], right)[:4], f"The best box is {side} by {side}, and {h} high. That's half as high as it's wide.")


def _pks_profit(rng: Rng) -> Made:
    p, q, a, b = rng.int(1, 9), rng.int(1, 9), rng.int(1, 3), rng.int(1, 3)
    right = a * p * p + b * q * q
    if p == q:
        return _pks_profit(rng)
    return _length(f"A shop makes the profit {_f(f'P = {_of_two((2 * a * p, 1, 0), (2 * b * q, 0, 1), (-a, 2, 0), (-b, 0, 2))}')}. How large can it get?", right, _without([p + q, 2 * right, p * p + q * q, a * p + b * q], right), f"Both slopes are 0 at {_f(f'({p}, {q})')}.")


def _pks_corner(rng: Rng) -> Made:
    a, b, c, m, n, low = _nonzero(rng, -6, 6), _nonzero(rng, -6, 6), rng.int(-9, 9), rng.int(1, 8), rng.int(1, 8), rng.int(0, 1)
    corners = [(0, 0), (m, 0), (0, n), (m, n)]
    values = [a * x + b * y + c for x, y in corners]
    right = min(values) if low else max(values)
    x, y = corners[values.index(right)]
    return _signed_is(f"What's the {'smallest' if low else 'largest'} value of {_f(_of_two((a, 1, 0), (b, 0, 1), (c, 0, 0)))} in the rectangle from {_f('(0, 0)')} to {_f(f'({m}, {n})')}?", right, [*values, max(values) if low else min(values)],
                      f"A plane has it at a corner. Here it's {_f(f'({x}, {y})')}.")


def _pks_outside(rng: Rng) -> Made:
    s, i, j, k = rng.int(2, 6), rng.int(1, 6), rng.int(-6, 6), rng.int(0, 1)
    p, q = s + i, j if j < 0 else rng.int(0, s)
    if k:
        p, q = q, p
    near = lambda v: min(max(v, 0), s)  # noqa: E731
    x, y = near(p), near(q)
    right = (p - x) ** 2 + (q - y) ** 2
    square = lambda name, v: f"(x{_tail(-v, str())})^2".replace("x", name) if v else f"{name}^2"  # noqa: E731
    return _length(f"What's the smallest value of {_f(f'{square(X_, p)} + {square(Y, q)}')} in the square from {_f('(0, 0)')} to {_f(f'({s}, {s})')}?", right, _without([0, i, p * p + q * q, right + 1, s * s], right), f"The level place {_f(f'({p}, {q})')} is outside. The closest point of the square is {_f(f'({x}, {y})')}.")


def _pks_dot(rng: Rng) -> Made:
    a, b, c = _triple(rng, 30)
    a, b, r, low = a * rng.pick((1, -1)), b * rng.pick((1, -1)), rng.int(1, 6), rng.int(0, 1)
    right = -c * r if low else c * r
    return _signed_is(f"What's the {'smallest' if low else 'largest'} value of {_f(_of_two((a, 1, 0), (b, 0, 1)))} on the circle {_f(f'x^2 + y^2 = {r * r}')}?", right, [-right, (abs(a) + abs(b)) * r, c, c * r * r, a + b],
                      f"{_f(f'({a}, {b})')} is {c} long, and the radius is {r}. {'The smallest value is where both arrows point in opposite directions' if low else 'The largest value is where both arrows point in the same direction'}.")


def _pks_circle(rng: Rng) -> Made:
    c, k = rng.int(1, 40), rng.int(1, 4)
    right = k * c
    return _length(f"What's the largest value of {_f(f'{_in_front(k)}xy')} on the circle {_f(f'x^2 + y^2 = {2 * c}')}?", right, _without([2 * k * c, 2 * c, k * c * c, 4 * k * c], right), f"There, {_f('x = y')}, so {_f('xy')} is half of {2 * c}.")


def _pks_rim(rng: Rng) -> Made:
    a, r, by_x = _nonzero(rng, -5, 5), rng.int(2, 9), rng.int(0, 1)
    right = r * r + 2 * abs(a) * r
    rule = _of_two((1, 2, 0), (1, 0, 2), (2 * a, by_x, 1 - by_x))
    end = (r if a > 0 else -r) if by_x else 0, 0 if by_x else (r if a > 0 else -r)
    return _signed_is(f"What's the largest value of {_f(rule)} in the disk {_f(f'x^2 + y^2 {chr(92)}le {r * r}')}?", right, [r * r - 2 * abs(a) * r, r * r, -a * a, r * r + abs(a) * r, 2 * r * r], f"It's at the edge, at {_f(f'({end[0]}, {end[1]})')}: {_f(f'{r * r} + {2 * abs(a) * r}')}. The level place inside is a valley.")


def _pks_rope(rng: Rng) -> Made:
    a, b, m = rng.int(1, 5), rng.int(1, 5), rng.int(1, 6)
    x, y, c = b * m, a * m, 2 * a * b * m
    right = x * y
    return _length(f"What's the largest value of {_f('xy')} with {_f(f'{_of_two((a, 1, 0), (b, 0, 1))} = {c}')}?", right, _without([c, c * c, 2 * right, x + y, right + 1], right), f"{_f(f'y = {_lead(a)}{LAMBDA}')} and {_f(f'x = {_lead(b)}{LAMBDA}')} give {_f(f'({x}, {y})')}.")


def _pks_nearest(rng: Rng) -> Made:
    a, b, m = rng.int(1, 5), rng.int(1, 5), _nonzero(rng, -4, 4)
    if a == b or math.gcd(a, b) > 1:
        return _pks_nearest(rng)
    x, y = b * m, a * m
    return _point(f"At which point of the line {_f(f'x + y = {x + y}')} is {_f(_of_two((a, 2, 0), (b, 0, 2)))} as small as possible?", (x, y), _without([(y, x), (-x, -y), (x + y, 0), (0, x + y)], (x, y)), f"{_f(f'{2 * a}x = {LAMBDA}')} and {_f(f'{2 * b}y = {LAMBDA}')}, so {_f(f'{_in_front(a)}x = {_in_front(b)}y')}.")


def _pks_touch(rng: Rng) -> Made:
    a, b, t = _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), rng.int(1, 4)
    if abs(a) == abs(b):
        return _pks_touch(rng)
    return _point(f"Where on the circle {_f(f'x^2 + y^2 = {(a * a + b * b) * t * t}')} does {_f(_of_two((a, 1, 0), (b, 0, 1)))} have its largest value?", (a * t, b * t), _without([(-a * t, -b * t), (b * t, a * t), (a * t, -b * t), (t, t)], (a * t, b * t)),
                  f"There, the point lies in the direction of {_f(f'({a}, {b})')}.")


def _pks_price(rng: Rng) -> Made:
    best, k, more = 10 * rng.int(4, 60), rng.int(2, 12), _nonzero(rng, -5, 5)
    right = best + k * more
    return _signed_is(f"The best value under a rule {_f('g = c')} is {best}, and {_f(f'{LAMBDA} = {k}')}. About how large do you expect it to be if {_f('c')} {'grows' if more > 0 else 'falls'} by {abs(more)}?", right, [best - k * more, best + more, best + k, best * k], f"{_f(LAMBDA)} is the change for each step of 1: {_f(f'{best}{_tail(k * more, str())}')}.")


def _pks_lambda(rng: Rng) -> Made:
    a, b, m = rng.int(1, 5), rng.int(1, 5), rng.int(2, 9)
    c = 2 * a * b * m
    return _length(f"{_f('xy')} should be as large as possible with {_f(f'{_of_two((a, 1, 0), (b, 0, 1))} = {c}')}. How large is the multiplier {_f(LAMBDA)}?", m, _without([a * m, b * m, a * b * m, c, 2 * m, a * b * m * m], m), f"{_f(f'y = {_lead(a)}{LAMBDA}')} and {_f(f'x = {_lead(b)}{LAMBDA}')}. In the rule, that's {_f(f'{2 * a * b}{LAMBDA} = {c}')}.")


def _pks_sphere(rng: Rng) -> Made:
    a, b, c, n = rng.pick(TRIOS)
    a, b, c, r = a * rng.pick((1, -1)), b * rng.pick((1, -1)), c * rng.pick((1, -1)), rng.int(2, 9)
    right = n * r
    return _signed_is(f"What's the largest value of {_f(_of_two((a, 1, 0, 0), (b, 0, 1, 0), (c, 0, 0, 1), letters=XYZ))} on the sphere {_f(f'x^2 + y^2 + z^2 = {r * r}')}?", right, [a + b + c, n * r * r, n, (abs(a) + abs(b) + abs(c)) * r, n * n * r], f"The arrow {_f(_places((a, b, c)))} is {n} long, and the radius is {r}.")


def _pks_equations(rng: Rng) -> Made:
    n, m, ask = rng.int(3, 12), rng.int(1, 5), rng.int(0, 1)
    if m >= n:
        return _pks_equations(rng)
    right = m if ask else n + m
    what = "multipliers do you need" if ask else "equations does it give you in all"
    return _length(f"You use Lagrange's way for a function of {n} letters with {m} rule{'s' if m > 1 else ''}. How many {what}?", right, _without([n, n + m, m, n * m, n - m], right), "One multiplier for each rule." if ask else "One equation for each letter, and the rules themselves.")


def _pks_step(rng: Rng) -> Made:
    a, b, p, q = rng.int(1, 9), rng.int(1, 9), _nonzero(rng, -4, 4), _nonzero(rng, -4, 4)
    if a == b:
        return _pks_step(rng)
    x, y, right = 5 * p, 5 * q, (p * (5 - a), q * (5 - b))
    return _point(f"You go down {_f(f'z = {_of_two((a, 2, 0), (b, 0, 2))}')} with gradient descent, with the step size 0.1. You're at {_f(f'({x}, {y})')}. Where are you after one step?", right, _without([(p * (5 + a), q * (5 + b)), (p * a, q * b), (4 * p, 4 * q), (-right[0], -right[1])], right),
                  f"The gradient is {_f(f'({2 * a * x}, {2 * b * y})')}. Take a tenth of it away.")


def _pks_factor(rng: Rng) -> Made:
    a, s = rng.int(1, 14), rng.pick((1, 2))
    right = 10 - 2 * a * s
    if right == 0:
        return _pks_factor(rng)
    return _tenths_is(f"You go down {_f(f'z = {_in_front(a)}x^2')} with gradient descent, with the step size {_decimal(s, 1)}. By which number does each step multiply {_f('x')}?", right, [10 + 2 * a * s, 2 * a * s, 10 - a * s, -right], f"{_f(f'x - {_decimal(s, 1)} {DOT} {2 * a}x')}" + (". It's below 0, so you jump over the valley." if right < 0 else "."))


def _pks_limit(rng: Rng) -> Made:
    a, b = rng.int(1, 5), rng.int(6, 30)
    return _part_is(f"You go down {_f(f'z = {_of_two((a, 2, 0), (b, 0, 2))}')} with gradient descent. At which step size does {_f(Y)} only jump from side to side, without getting closer to 0?", 1, b, [(1, a), (1, 2 * b), (2, b), (1, a + b)],
                    f"Each step multiplies {_f(Y)} by {_f(f'1 - {2 * b}s')}. That has to be {_f('-1')}.")


def _pks_halves(rng: Rng) -> Made:
    k, n, a, b = rng.int(1, 9), rng.int(2, 5), rng.pick((1, -1)), rng.pick((1, -1))
    m = rng.int(1, 9)
    if k == m:
        return _pks_halves(rng)
    size, right = 2 ** n, (a * k, b * m)
    return _point(f"You go down {_f('z = x^2 + y^2')} from {_f(f'({a * k * size}, {b * m * size})')} with gradient descent, with the step size 0.25. Where are you after {n} steps?", right, _without([(2 * a * k, 2 * b * m), (0, 0), (-a * k, -b * m), (4 * a * k, 4 * b * m)], right), "Each step cuts the way to the middle in half.")


INFTY, THIN, LE, RHO = "\\infty", "\\,", "\\le", "\\rho"
VOLUME_WAYS = ("Polar coordinates", "Cylindrical coordinates", "Spherical coordinates", "The letters x and y, with straight strokes")


def _held(n: int) -> str:
    return f"({n})" if n < 0 else str(n)


def _before(top: int, bottom: int = 1) -> str:
    """A positive number in front of a letter: nothing at all for 1."""
    return "" if top == bottom else _frac(top, bottom)


def _apart(right: tuple[int, int], wrong: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """The wrong fractions in lowest terms, without the right one, and with a few more in case some are the same."""
    n, d = _lowest(*right)
    more = [(2 * n, d), (n, 2 * d), (n + d, d), (3 * n, d), (n + 2 * d, d)]
    return [w for w in dict.fromkeys(_lowest(*w) for w in [*wrong, *more] if w[0] and w[1]) if w != (n, d)][:5]


def _vol_is(ask: str, right: tuple[int, int], wrong: list[tuple[int, int]], why: str) -> Made:
    """A question whose answer is a fraction."""
    return {"prompt": ask, "right": _f(_frac(*right)), "accept": [_slash(*right)], "match": "math", "wrong": [_f(_frac(*w)) for w in _apart(right, wrong)], "why": why}


def _vol_pi(ask: str, right: tuple[int, int], wrong: list[tuple[int, int]], why: str) -> Made:
    """The same with a pi in it."""
    return {"prompt": ask, "right": _f(_of_pi(*right)), "accept": [_typed_pi(*right)], "match": "math", "wrong": [_f(_of_pi(*w)) for w in _apart(right, wrong)], "why": why}


def _vol_formula(ask: str, right: str, accept: str, wrong: list[str], why: str) -> Made:
    return {"prompt": ask, "right": _f(right), "accept": [accept], "match": "math", "wrong": [_f(w) for w in dict.fromkeys(wrong) if w != right], "why": why}


def _int(low: int | str, high: int | str) -> str:
    return f"\\int_{{{low}}}^{{{high}}} "


def _twice(outer: tuple, inner: tuple, tex: str, letters_: str = "yx") -> str:
    """Two integral signs, a function, and the letters with the inner one first."""
    return f"{_int(*outer)}{_int(*inner)}{tex} \\, d{letters_[0]} \\, d{letters_[1]}"


def _vol_box(rng: Rng) -> Made:
    a, b, m, n, c = rng.int(1, 4), rng.int(1, 4), rng.int(1, 3), rng.int(1, 3), rng.int(0, 5)
    height = a * m + b * n + c
    area = 4 * m * n
    return _vol_is(f"One box stands for the space under {_f(f'f = {_of_two((a, 1, 0), (b, 0, 1), (c, 0, 0))}')}, above the rectangle from {_f('(0, 0)')} to {_f(f'({2 * m}, {2 * n})')}. It's as high as the surface above the middle. How large is its volume?",
                   (height * area, 1), [(height, 1), (area * (2 * height - c), 1), (area * c, 1), (height * (m + n), 1)], f"The height at {_f(f'({m}, {n})')} is {height}, and the bottom has the area {area}.")


def _vol_four(rng: Rng) -> Made:
    k, c, s = rng.int(1, 4), rng.int(0, 6), rng.int(1, 3)
    heights = [k * x * y * s * s + c for x in (1, 3) for y in (1, 3)]
    total, area = sum(heights), 4 * s * s
    return _vol_is(f"Four boxes stand for the space under {_f(f'f = {_of_two((k, 1, 1), (c, 0, 0))}')}, above the square from {_f('(0, 0)')} to {_f(f'({4 * s}, {4 * s})')}. Each one is as high as the surface above its middle. How large is their volume together?",
                   (total * area, 1), [(total, 1), (total * area, 4), (4 * total * area, 1), (heights[3] * area, 1)], f"The heights are {heights[0]}, {heights[1]}, {heights[2]} and {heights[3]}, and each bottom has the area {area}.")


def _vol_inner(rng: Rng) -> Made:
    a, b, h = rng.int(1, 9), rng.int(1, 6), rng.int(1, 5)
    first, last = a * h, b * h * h
    line = lambda p, q: _of_two((p, 1, 0), (q, 0, 0))  # noqa: E731
    right = line(first, last)
    return _vol_formula(f"What is {_f(f'{_int(0, h)}({_of_two((a, 1, 0), (2 * b, 0, 1))}) {THIN} dy')}? The letter {_f('x')} is a number here.", right, right,
                        [line(first, 2 * last), line(a, last), line(first, b), line(first + 1, last), line(first, last + 1), line(first + 2, last)], f"{_f(f'{_lead(a)}xy + {_lead(b)}y^2')} at {_f(f'y = {h}')}, minus 0")


def _vol_rect(rng: Rng) -> Made:
    a, b, p, q = rng.int(1, 5), rng.int(1, 5), rng.int(1, 5), rng.int(1, 5)
    top = a * p * p * q + b * p * q * q
    tex = _twice((0, p), (0, q), f"({_of_two((a, 1, 0), (b, 0, 1))})")
    return _vol_is(f"What is {_f(tex)}?", (top, 2), [(top, 1), (a * p + b * q, 1), (a * p + b * q, 2), (p * q, 1)],
                   f"Inside: {_f(f'{_lead(a * q)}x + {_frac(b * q * q, 2)}')}. Then integrate that from 0 to {p}.")


def _vol_powers(rng: Rng) -> Made:
    m, n, p, q = rng.int(1, 3), rng.int(1, 3), rng.int(1, 3), rng.int(1, 3)
    k = rng.pick((1, 2, 3, 6))
    top, bottom = k * p ** (m + 1) * q ** (n + 1), (m + 1) * (n + 1)
    return _vol_is(f"What is {_f(_twice((0, p), (0, q), _of_two((k, m, n))))}?", (top, bottom), [(top, m * n), (top, 1), (k * p ** m * q ** n, 1), (top, m + n + 2)],
                   f"It's a product over a rectangle: {k} times {_f(_frac(p ** (m + 1), m + 1))} times {_f(_frac(q ** (n + 1), n + 1))}.")


def _vol_zero(rng: Rng) -> Made:
    a, b, c, k = rng.int(1, 4), rng.int(1, 4), _nonzero(rng, -5, 5), rng.int(1, 6)
    odd = rng.pick(((3, 0), (1, 0), (0, 1), (0, 3), (1, 2)))
    right = 4 * a * b * c
    return _vol_is(f"What is {_f(_twice((-a, a), (-b, b), f'({_of_two((k, *odd), (c, 0, 0))})'))}?", (right, 1), [(4 * a * b * (c + k), 1), (0, 1), (a * b * c, 1), (-right, 1), (2 * right, 1)],
                   f"{_f(_of_two((k, *odd)))} gives 0, because one half cancels the other. What's left is {c} times the area {4 * a * b}.")


def _vol_split(rng: Rng) -> Made:
    a, b, p, q = rng.int(2, 9), rng.int(2, 9), rng.int(1, 5), rng.int(1, 5)
    return _length(f"{_f(f'{_int(0, p)}g(x) {THIN} dx = {a}')} and {_f(f'{_int(0, q)}h(y) {THIN} dy = {b}')}. What is {_f(_twice((0, p), (0, q), 'g(x) h(y)'))}?", a * b, _without([a + b, a * b * p * q, 2 * a * b, a * b + 1], a * b),
                   "A product over a rectangle: multiply the two integrals.")


def _vol_triangle(rng: Rng) -> Made:
    a, k, c, up = rng.int(1, 4), rng.int(1, 4), rng.int(1, 6), rng.int(0, 1)
    top = c * k * k * a ** 3 if up else c * k * a ** 3
    bottom = 6 if up else 3
    return _vol_is(f"What is {_f(_twice((0, a), (0, f'{_lead(k)}x'), _of_two((c, 0, 1) if up else (c, 1, 0))))}?", (top, bottom), [(top, 1), (top, 2), (top * 2, bottom), (c * k * a * a, 2)],
                   f"Inside, it's {_f(f'{_before(c * k * k, 2) if up else _before(c * k)}x^2')}. Then integrate from 0 to {a}.")


def _vol_between(rng: Rng) -> Made:
    a, k, up = rng.int(1, 4), rng.int(1, 6), rng.int(0, 1)
    top, bottom = (k * a ** 5, 15) if up else (k * a ** 4, 12)
    return _vol_is(f"What is {_f(_twice((0, a), ('x^2', f'{_lead(a)}x'), _of_two((k, 0, 1) if up else (k, 1, 0))))}?", (top, bottom), [(top, bottom // 3), (top, bottom - 5), (top * 7, bottom), (k * a ** 3, 6)],
                   f"Inside: put in {_f(f'{_lead(a)}x')} and {_f('x^2')} for {_f(Y)}, and subtract. Then integrate from 0 to {a}.")


def _vol_area(rng: Rng) -> Made:
    a, k = rng.int(1, 8), rng.int(1, 3)
    return _vol_is(f"How large is the area between {_f(f'y = {_lead(k)}x^2')} and {_f(f'y = {_lead(k * a)}x')}?", (k * a ** 3, 6), [(k * a ** 3, 3), (k * a ** 3, 2), (k * a * a, 2), (5 * k * a ** 3, 6)],
                   f"The curves meet at 0 and {a}. {_f(f'{_int(0, a)}({_lead(k * a)}x - {_lead(k)}x^2) {THIN} dx = {_frac(k * a ** 3, 6)}')}")


def _vol_border(rng: Rng) -> Made:
    down, p = rng.int(1, 6), rng.int(1, 9)
    high = down * p
    line = lambda start, slope: _of_two((start, 0, 0), (slope, 1, 0))  # noqa: E731
    right = line(high, -down)
    return _vol_formula(f"A triangle has the corners {_f('(0, 0)')}, {_f(f'({p}, 0)')} and {_f(f'(0, {high})')}. A stroke goes upward at a fixed {_f('x')}. Where does it leave the triangle?", right, right,
                        [line(high, down), line(2 * high if p == high else p, -down), line(0, down), line(high, -down - 1)], f"The slanted side starts at {high} and goes down by {down} with every step.")


def _vol_pyramid(rng: Rng) -> Made:
    a, b, c = rng.int(1, 4), rng.int(1, 4), rng.int(1, 4)
    size = 12
    p, q, h = size // a, size // b, size // c
    plane = _of_two((a, 1, 0, 0), (b, 0, 1, 0), (c, 0, 0, 1), letters="xyz")
    return _vol_is(f"The plane {_f(f'{plane} = {size}')} cuts a solid off from the corner where {_f('x')}, {_f(Y)} and {_f('z')} are positive. How large is its volume?", (p * q * h, 6), [(p * q * h, 1), (p * q * h, 3), (p * q * h, 2), (p + q + h, 1)],
                   f"It meets the axes at {p}, {q} and {h}: {_f(f'{_frac(1, 6)} {DOT} {p} {DOT} {q} {DOT} {h}')}.")


def _vol_swap_line(rng: Rng) -> Made:
    a, k = rng.int(1, 6), rng.int(2, 9)
    below = rng.int(0, 1)
    inner = (0, f"{k}x") if below else (f"{k}x", k * a)
    side = "lower" if below else "upper"
    return _vol_formula(f"{_f(_twice((0, a), inner, 'f'))} gets turned around, so that {_f('dx')} is inside. What's the {side} limit for {_f('x')}?", f"\\frac{{y}}{{{k}}}", f"y/{k}",
                        [f"{k}y", str(a) if below else "0", f"\\frac{{{k}}}{{y}}", str(k * a), "y"], f"The slanted border is {_f(f'y = {k}x')}. Solve it for {_f('x')}. The other limit is {a if below else 0}.")


def _vol_swap_curve(rng: Rng) -> Made:
    a, n, k = rng.int(1, 4), rng.pick((2, 3)), rng.pick((1, 1, 2, 3))
    inside = "y" if k == 1 else f"\\frac{{y}}{{{k}}}"
    right = f"\\sqrt{{{inside}}}" if n == 2 else f"\\sqrt[3]{{{inside}}}"
    typed = f"{'sqrt' if n == 2 else 'cbrt'}(y{'' if k == 1 else f'/{k}'})"
    return _vol_formula(f"{_f(_twice((0, a), (0, f'{_lead(k)}x^{n}'), 'f'))} gets turned around, so that {_f('dx')} is inside. What's the lower limit for {_f('x')}?", right, typed,
                        [f"{_lead(k)}y^{n}", "0", str(a), f"\\sqrt{{{k + 1}y}}", f"\\frac{{y}}{{{n + k}}}"], f"The border is {_f(f'y = {_lead(k)}x^{n}')}. Solve it for {_f('x')}. The upper limit is {a}.")


def _vol_swap_done(rng: Rng) -> Made:
    a, k = rng.int(1, 3), rng.int(1, 9)
    high = f"e^{{{a * a}}}" if a > 1 else "e"
    typed = f"e^{a * a}" if a > 1 else "e"
    front, bracket = _in_front(k), (lambda s: s if k == 1 else f"({s})")
    return _vol_formula(f"What is {_f(_twice((0, a), ('x', a), f'{2 * k}e^{{y^2}}'))}? Turn it around first.", f"{front}{bracket(f'{high} - 1')}", f"{k}*({typed} - 1)",
                        [f"{front}{high}", f"{2 * k}({high} - 1)", f"{front}{bracket(f'{high} + 1')}", f"{k + 1}({high} - 1)"], f"The strokes to the side have the length {_f(Y)}, so {_f(f'{_int(0, a)}{2 * k}y e^{{y^2}} {THIN} dy')} is left, and {_f(f'{front}e^{{y^2}}')} is an antiderivative.")


def _vol_average(rng: Rng) -> Made:
    p, q, m = rng.int(2, 9), rng.int(2, 9), rng.int(2, 12)
    return _length(f"The double integral of a function over a rectangle of {p} by {q} is {p * q * m}. What's the average of the function?", m, _without([p * q * m, p * q, m * p, m * q, m + 1], m)[:4], f"Divide by the area: {_f(f'{p * q * m} {chr(92)}div {p * q} = {m}')}.")


def _vol_plane(rng: Rng) -> Made:
    a, b, c, m, n = _nonzero(rng, -4, 4), _nonzero(rng, -4, 4), rng.int(-9, 9), rng.int(1, 6), rng.int(1, 6)
    right = a * m + b * n + c
    return _length(f"What's the average of {_f(f'f = {_of_two((a, 1, 0), (b, 0, 1), (c, 0, 0))}')} over the rectangle from {_f('(0, 0)')} to {_f(f'({2 * m}, {2 * n})')}?", right, _without([right + a * m + b * n, c, right - c, 4 * m * n * right], right), f"For a plane, it's the value in the middle, at {_f(f'({m}, {n})')}.")


def _vol_mean_product(rng: Rng) -> Made:
    k, m, n, p, q = rng.int(1, 5), rng.int(1, 2), rng.int(1, 2), rng.int(1, 4), rng.int(1, 4)
    top, bottom = k * p ** m * q ** n, (m + 1) * (n + 1)
    return _vol_is(f"What's the average of {_f(f'f = {_of_two((k, m, n))}')} over the rectangle from {_f('(0, 0)')} to {_f(f'({p}, {q})')}?", (top, bottom), [(top * p * q, bottom), (top, 2 ** (m + n)) if m + n > 2 else (top, 2), (top, 1), (top, bottom + 1)],
                   f"The integral is {_f(_frac(top * p * q, bottom))}, and the area is {p * q}.")


def _vol_mass(rng: Rng) -> Made:
    p, q, a, c, up = rng.int(1, 6), rng.int(1, 6), rng.int(1, 4), rng.int(0, 5), rng.int(0, 1)
    side = q if up else p
    right = (p * q * (a * side + 2 * c), 2)
    rule = _of_two((a, 0, 1) if up else (a, 1, 0), (c, 0, 0))
    return _vol_is(f"A plate covers {_f(f'0 {LE} x {LE} {p}')}, {_f(f'0 {LE} y {LE} {q}')} and has the density {_f(f'{RHO} = {rule}')}. How large is its mass?", right, [(p * q * (a * side + c), 1), (a * side + 2 * c, 2), (p * q, 1), (p * q * a * side + p * q, 2)],
                   f"The average density is the one in the middle, {_f(_frac(a * side + 2 * c, 2))}, and the area is {p * q}.")


def _vol_corners(rng: Rng) -> Made:
    (a, b), (c, d), (x, y) = ((rng.int(-6, 9), rng.int(-6, 9)) for _ in range(3))
    p, q = 3 * x - a - c, 3 * y - b - d
    if (c - a) * (q - b) == (d - b) * (p - a) or max(abs(p), abs(q)) > 20:
        return _vol_corners(rng)
    return _point(f"A triangle has the same density everywhere, and its corners are {_f(f'({a}, {b})')}, {_f(f'({c}, {d})')} and {_f(f'({p}, {q})')}. Where does it balance?", (x, y), _without([(3 * x, 3 * y), (y, x), (x + 1, y), (x, y - 1), (x - 1, y + 1)], (x, y))[:4], "It's the mean of the three corners.")


def _vol_heavy(rng: Rng) -> Made:
    a, b, n = rng.int(1, 9), rng.int(1, 9), rng.int(1, 4)
    rho = f"{RHO} = {'x' if n == 1 else f'x^{n}'}"
    return _vol_is(f"A plate goes from {_f('(0, 0)')} to {_f(f'({a}, {b})')} and has the density {_f(rho)}. What's the {_f('x')} of its center of mass?", (a * (n + 1), n + 2), [(a, 2), (a, n + 2), (a * n, n + 1), (a, 1)],
                   f"The integral of {_f(f'x^{n + 1}')}, divided by the one of {_f('x' if n == 1 else f'x^{n}')}: {_f(f'{_frac(n + 1, n + 2)} {DOT} {a}')}.")


def _vol_spin(rng: Rng) -> Made:
    m, r, ring = rng.int(1, 12), rng.int(1, 9), rng.int(0, 1)
    right = (m * r * r, 1 if ring else 2)
    return _vol_is(f"A {'thin ring' if ring else 'disk, the same everywhere,'} has a mass of {m} kg and a radius of {r} m. What's its moment of inertia around the middle, in kg m²?", right, [(m * r * r, 2 if ring else 1), (m * r, 1), (m * m * r, 1), (m * r * r, 4)],
                   f"It's {_f('MR^2' if ring else f'{_frac(1, 2)}MR^2')}{', because all of its mass is at the edge' if ring else ''}.")


def _vol_axis(rng: Rng) -> Made:
    i, m, d = rng.int(2, 40), rng.int(1, 9), rng.int(1, 9)
    right = i + m * d * d
    return _length(f"A plate with a mass of {m} kg has a moment of inertia of {i} kg m² around its center of mass. How large is it around an axis {d} m next to it, in kg m²?", right, _without([i + m * d, i * d * d, m * d * d, i + d * d], right), f"{_f(f'I + Md^2 = {i} + {m} {DOT} {d * d}')}")


def _vol_polar(rng: Rng) -> Made:
    k, c = _nonzero(rng, -9, 9), _nonzero(rng, -9, 9)
    side = lambda a, n: f"{_lead(a)}r^{n}" if n > 1 else f"{_lead(a)}r"  # noqa: E731
    tail = lambda v: f" + {v}" if v > 0 else f" - {-v}"  # noqa: E731
    right = f"{side(k, 2)}{tail(c)}"
    return _vol_formula(f"What is {_f(_of_two((k, 2, 0), (k, 0, 2), (c, 0, 0)))} in polar coordinates?", right, right, [f"{side(k, 1)}{tail(c)}", f"{side(2 * k, 2)}{tail(c)}", f"{side(-k, 2)}{tail(c)}", f"{side(k, 2)}{tail(-c)}"], f"{_f('x^2 + y^2 = r^2')}")


def _vol_disk(rng: Rng) -> Made:
    k, n, r = rng.int(1, 6), rng.int(1, 4), rng.int(1, 4)
    rule = f"{_lead(k)}r{'' if n == 1 else f'^{n}'}"
    top = 2 * k * r ** (n + 1)
    return _vol_pi(f"What is {_f(_twice((0, f'2{PI_TEX}'), (0, r), rule, 'rt'))}?", (top, n + 1), [(top, 2 * n + 2), (top * r, n + 2), (top, 1), (2 * k * r ** n, 1)],
                   f"Inside, it's {_f(_frac(k * r ** (n + 1), n + 1))}, and that times {_f(f'2{PI_TEX}')}. The factor {_f('r')} is in there already.")


def _vol_hill(rng: Rng) -> Made:
    a, k = rng.int(1, 6), rng.pick((1, 1, 2, 3))
    top = k * a ** 4
    return _vol_pi(f"How much space is between the ground and the hill {_f(f'z = {_of_two((k * a * a, 0, 0), (-k, 2, 0), (-k, 0, 2))}')}?", (top, 2), [(top, 1), (top, 4), (k * a ** 3, 3), (2 * top, 1)],
                   f"It ends at {_f(f'r = {a}')}: {_f(f'2{PI_TEX}{_int(0, a)}({k * a * a} - {_lead(k)}r^2) r {THIN} dr')}.")


def _vol_ring(rng: Rng) -> Made:
    a, k = rng.int(1, 4), rng.int(1, 4)
    b = a + rng.int(1, 3)
    top = k * (b ** 4 - a ** 4)
    return _vol_pi(f"What's the double integral of {_f(_of_two((k, 2, 0), (k, 0, 2)))} over the ring {_f(f'{a} {LE} r {LE} {b}')}?", (top, 2), [(top, 1), (2 * k * (b ** 3 - a ** 3), 3), (k * b ** 4, 2), (k * (b * b - a * a), 1)],
                   f"{_f(f'2{PI_TEX}{_int(a, b)}{_lead(k)}r^3 {THIN} dr')}, with the factor {_f('r')}")


def _vol_slice(rng: Rng) -> Made:
    m, r, k = rng.pick((2, 3, 4, 6)), rng.int(1, 6), rng.int(1, 5)
    return _vol_pi(f"What's the double integral of {_f(str(k))} over the part of a disk with {_f(f'0 {LE} r {LE} {r}')} and {_f(f'0 {LE} t {LE} {_of_pi(1, m)}')}?", (k * r * r, 2 * m), [(k * r * r, m), (k * r, m), (k * r * r, 1), (r * r, 2 * m + 1)],
                   f"{_f(_frac(r * r, 2))} from {_f('r')}, times the angle, times {k}")


def _vol_edge(rng: Rng) -> Made:
    a, up = rng.int(1, 9), rng.int(0, 1)
    wave, other = ("sin", "cos") if up else ("cos", "sin")
    right = f"r = {2 * a}\\{wave} t"
    circle = f"x^2 + y^2 = {2 * a}{'y' if up else 'x'}"
    return _vol_formula(f"What's the edge of the circle {_f(circle)} in polar coordinates?", right, f"r = {2 * a}{wave}(t)", [f"r = {2 * a}\\{other} t", f"r = {_in_front(a)}\\{wave} t", f"r = {2 * a}", f"r = {4 * a * a}\\{wave} t"],
                        f"{_f(f'r^2 = {2 * a}r{chr(92)}{wave} t')}, and then divide by {_f('r')}.")


def _vol_bell(rng: Rng) -> Made:
    k, c, half = rng.int(2, 9), rng.int(0, 5), rng.int(0, 1)
    inside = f"-{k * k}x^2" if c == 0 or half else f"-{k * k}(x - {c})^2"
    bottom = 2 * k if half else k
    low_end = f"-{INFTY}"
    low = "0" if half else low_end
    return _vol_formula(f"What is {_f(f'{_int(low, INFTY)}e^{{{inside}}} {THIN} dx')}? You know that {_f(f'{_int(low_end, INFTY)}e^{{-x^2}} {THIN} dx = {chr(92)}sqrt{{{PI_TEX}}}')}.", f"\\frac{{\\sqrt{{{PI_TEX}}}}}{{{bottom}}}", f"sqrt(pi)/{bottom}",
                        [f"{k}\\sqrt{{{PI_TEX}}}", f"\\frac{{\\sqrt{{{PI_TEX}}}}}{{{k * k}}}", f"\\frac{{{PI_TEX}}}{{{bottom}}}", f"\\sqrt{{{PI_TEX}}}", f"\\frac{{\\sqrt{{{PI_TEX}}}}}{{{k * k + k}}}"], f"The curve is {k} times as narrow{', and this is only its right half' if half else ''}.")


def _vol_petal(rng: Rng) -> Made:
    a, n = rng.int(1, 6), rng.int(2, 6)
    end = _of_pi(1, 2 * n)
    return _vol_pi(f"The curve {_f(f'r = {_in_front(a)}{chr(92)}cos {n}t')} has a petal from {_f(f't = -{end}')} to {_f(f't = {end}')}. How large is its area?", (a * a, 4 * n), [(a * a, 2 * n), (a * a, n), (a * a, 4), (a, 4 * n + 1)],
                   f"{_f(f'{_frac(1, 2)}{chr(92)}int r^2 {THIN} dt')}, and the square of the cosine is {_f(_frac(1, 2))} on average.")


def _vol_brick(rng: Rng) -> Made:
    a, b, c, k = rng.int(1, 4), rng.int(1, 4), rng.int(1, 4), rng.pick((1, 2, 4, 8))
    size = a * a * b * b * c * c
    tex = f"{_int(0, a)}{_int(0, b)}{_int(0, c)}{_in_front(k)}xyz {THIN} dz {THIN} dy {THIN} dx"
    return _vol_is(f"What is {_f(tex)}?", (k * size, 8), [(k * size, 1), (k * a * b * c, 1), (k * size, 4), (k * size, 2)], f"Each letter gives half of the square of its limit: {_f(f'{k} {DOT} {_frac(a * a, 2)} {DOT} {_frac(b * b, 2)} {DOT} {_frac(c * c, 2)}')}.")


def _vol_bowl(rng: Rng) -> Made:
    k, h = rng.int(1, 5), rng.int(1, 5)
    top = k * h ** 4
    return _vol_pi(f"How much fits into the bowl {_f(f'z = {_of_two((k, 2, 0), (k, 0, 2))}')}, up to the height {k * h * h}?", (top, 2), [(top, 1), (top, 4), (top, 3), (k * h ** 3, 1)],
                   f"The lid is a disk with the radius {h}: {_f(f'2{PI_TEX}{_int(0, h)}({k * h * h} - {_lead(k)}r^2) r {THIN} dr')}. It's half of a can.")


def _vol_can(rng: Rng) -> Made:
    a, h, k = rng.int(1, 5), rng.int(1, 6), rng.int(1, 4)
    return _vol_pi(f"A can has a radius of {a} and a height of {h}. Its density is {_f(f'{RHO} = {_in_front(k)}z')}, where {_f('z')} is the height above its bottom. How large is its mass?", (k * a * a * h * h, 2), [(k * a * a * h * h, 1), (k * a * a * h, 1), (k * a * h * h, 1), (k * a * a * h * h, 3)],
                   f"The bottom has the area {_f(f'{_in_front(a * a)}{PI_TEX}')}, and {_f(f'{_int(0, h)}{_in_front(k)}z {THIN} dz = {_frac(k * h * h, 2)}')}.")


def _vol_drill(rng: Rng) -> Made:
    h, r = 2 * rng.int(1, 9), rng.int(2, 30)
    if 2 * r <= h:
        return _vol_drill(rng)
    return _vol_pi(f"A hole is drilled through the middle of a ball with a radius of {r} cm. The ring that's left is {h} cm high. How large is its volume, in cm³?", (h ** 3, 6), [(4 * h ** 3, 3), (h * r * r, 1), (h ** 3, 3), (4 * r ** 3, 3)],
                   f"It's {_f(f'{chr(92)}frac{{{PI_TEX} h^3}}{{6}}')}, no matter how large the ball was.")


def _vol_shell(rng: Rng) -> Made:
    a = rng.int(0, 4)
    b = a + rng.int(1, 4)
    what = f"a ball with a radius of {b}" if a == 0 else f"the space between two spheres around the origin, with the radius {a} and the radius {b}"
    top = 4 * (b ** 3 - a ** 3)
    return _vol_pi(f"How large is {'the volume of ' if a == 0 else ''}{what}?", (top, 3), [(top, 1), (4 * (b - a) ** 3 + 4, 3), (4 * (b * b - a * a), 1), (top, 6)], f"{_f(f'4{PI_TEX}{_int(a, b)}r^2 {THIN} dr')}")


def _vol_layers(rng: Rng) -> Made:
    k, n, r = rng.int(1, 5), rng.pick((-2, -1, 1, 2, 3)), rng.int(1, 3)
    rule = f"{_lead(k)}r{'' if n == 1 else f'^{n}'}" if n > 0 else f"\\frac{{{k}}}{{r{'' if n == -1 else '^2'}}}"
    top, bottom = 4 * k * r ** (n + 3), n + 3
    under = str(k) if n == -2 else f"{_lead(k)}r{'' if n == -1 else f'^{n + 2}'}"
    return _vol_pi(f"A ball has a radius of {r}. At the distance {_f('r')} from its middle, its density is {_f(rule)}. How large is its mass?", (top, bottom), [(top, 2 * bottom), (2 * top, 1), (top * 2, bottom + 2), (4 * k * r ** 3, 3)],
                   f"Layer by layer: {_f(f'4{PI_TEX}{_int(0, r)}{under} {THIN} dr')}.")


def _vol_scoop(rng: Rng) -> Made:
    r, m = rng.int(1, 6), rng.pick((2, 3))
    top = (2 if m == 2 else 1) * r ** 3
    return _vol_pi(f"How large is the part of the ball {_f(f'r {LE} {r}')} where the angle from the z-axis is at most {_f(_of_pi(1, m))}?", (top, 3), [(top, 1), (4 * r ** 3, 3), (2 * top, 3), (top, 6)] if m == 3 else [(top, 1), (4 * r ** 3, 3), (r ** 3, 3), (top, 6)],
                   f"{_f(f'2{PI_TEX} {DOT} {LE}ft(1 - {chr(92)}cos {_of_pi(1, m)}{chr(92)}right) {DOT} {_frac(r ** 3, 3)}')}")


def _vol_far(rng: Rng) -> Made:
    a, b, c, r = rng.pick(TRIOS)
    a, b, c = a * rng.pick((1, -1)), b * rng.pick((1, -1)), c * rng.pick((1, -1))
    flat = a * a + b * b
    return _length(f"How large is {_f('r')} in spherical coordinates, for the point {_f(f'({a}, {b}, {c})')}?", r, _without([r * r, abs(a) + abs(b) + abs(c), flat, abs(c)], r), f"{_f(f'{chr(92)}sqrt{{{a * a} + {b * b} + {c * c}}}')}")


def _vol_jacobian(rng: Rng) -> Made:
    a, b, c, d = _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), _nonzero(rng, -5, 5)
    right = a * d - b * c
    if right == 0:
        return _vol_jacobian(rng)
    line = lambda p, q: _of_two((p, 1, 0), (q, 0, 1), letters="uv")  # noqa: E731
    return _length(f"{_f(f'x = {line(a, b)}')} and {_f(f'y = {line(c, d)}')}. How many times larger does a small area get?", abs(right), _without([abs(a * d + b * c), abs(a * b - c * d), abs(a * d), abs(right) + 3], abs(right)),
                   f"{_f(f'{a} {DOT} {_held(d)} - {_held(b)} {DOT} {_held(c)} = {right}')}{'. An area is never negative, so take away the sign.' if right < 0 else ''}")


def _vol_ellipse(rng: Rng) -> Made:
    a, b = rng.int(2, 12), rng.int(2, 12)
    if a == b:
        return _vol_ellipse(rng)
    ellipse = f"\\frac{{x^2}}{{{a * a}}} + \\frac{{y^2}}{{{b * b}}} {LE} 1"
    return _vol_pi(f"How large is the area of the ellipse {_f(ellipse)}?", (a * b, 1), [(a * a * b * b, 1), (a + b, 1), (2 * a * b, 1), (a * b, 4)], f"It's a disk with the radius 1, stretched by {a} and by {b}.")


def _vol_bent(rng: Rng) -> Made:
    k, m, n = rng.int(1, 5), rng.int(1, 5), rng.pick((2, 3))
    right, slope = f"{n * k * m}u^{n}", f"{n * k}u{'' if n == 2 else '^2'}"
    return _vol_formula(f"{_f(f'x = {_lead(k)}u^{n}')} and {_f(f'y = {_lead(m)}uv')}. What's the determinant for these new letters?", right, right, [f"{_lead(k * m)}u^{n}", f"{n * k * m}uv", f"{n * k * m + 1}u^{n}", f"{n * k * m}u^{n + 1}"],
                        f"{_f(f'{slope} {DOT} {_lead(m)}u - 0 {DOT} {_lead(m)}v')}")


def _vol_undo(rng: Rng) -> Made:
    a, b, c, d = rng.int(1, 5), _nonzero(rng, -4, 4), rng.int(1, 5), _nonzero(rng, -4, 4)
    size = abs(a * d - b * c)
    if size < 2:
        return _vol_undo(rng)
    return _vol_is(f"The new letters are {_f(f'u = {_of_two((a, 1, 0), (b, 0, 1))}')} and {_f(f'v = {_of_two((c, 1, 0), (d, 0, 1))}')}. Then {_f(f'dx {THIN} dy')} is {_f(f'du {THIN} dv')} times which number?", (1, size), [(size, 1), (1, size + 1), (1, size * size), (2, size)],
                   f"The determinant of {_f('u')} and {_f('v')} has the size {size}. That's the way back, so divide by it.")


def _vol_which(rng: Rng) -> Made:
    r, k = rng.int(2, 9), rng.int(2, 9)
    ways = (
        (0, f"the function {_f(f'e^{{{k}x^2 + {k}y^2}}')} over a disk around the origin with the radius {r}", "The function and the region are both round."),
        (0, f"the function {_f(f'x + {k}')} over the ring between the radius {r} and the radius {r + k}", "The ring becomes a rectangle."),
        (1, f"a solid that's above the bowl {_f(f'z = {k}x^2 + {k}y^2')} and below {_f(f'z = {r * k}')}", "It's round around an axis."),
        (1, f"a can with the radius {r} and the height {k}, with a density that depends on the height", "It's round around an axis."),
        (2, f"a ball with the radius {r}, with a density that depends on the distance from the middle", "Only the distance from the middle counts."),
        (2, f"the space between two spheres around the origin, with the radius {r} and the radius {r + k}", "The distance from the middle goes from one number to another."),
        (3, f"the function {_f(f'{k}xy')} over the triangle with the corners {_f('(0, 0)')}, {_f(f'({r}, 0)')} and {_f(f'({r}, {k})')}", "All the sides are straight, and nothing is round."),
        (3, f"the function {_f(f'x + {k}y')} over the region between {_f(f'y = x^2')} and {_f(f'y = {r}x')}", "The borders are graphs of functions."),
    )
    right, what, why = rng.pick(ways)
    start = "You integrate over" if right in (1, 2) else "You integrate"
    return {"prompt": f"{start} {what}. What's the easiest choice?", "right": VOLUME_WAYS[right], "wrong": [w for i, w in enumerate(VOLUME_WAYS) if i != right], "why": why}


COS, SIN, INT, VEC, DEL = "\\cos", "\\sin", "\\int", "\\vec", "\\nabla"
FIELD_LEGS = ((3, 4, 5), (4, 3, 5), (5, 12, 13), (12, 5, 13), (8, 6, 10), (6, 8, 10), (8, 15, 17), (15, 8, 17))
#: (a, b, c) so that the curve (at, bt^2, ct^3) has the speed a + 3ct^2.
FIELD_CUBICS = ((6, 3, 1), (3, 3, 2), (2, 3, 3), (1, 3, 6), (6, 6, 4), (12, 6, 2), (24, 6, 1))
#: A height in meters, and how fast you are after it, with g = 10.
FIELD_DROPS = (("0.2", 2), ("0.8", 4), ("1.8", 6), ("3.2", 8), ("5", 10), ("7.2", 12), ("9.8", 14), ("12.8", 16), ("16.2", 18), ("20", 20), ("45", 30))
FIELD_SIGNS = (("divergence", 1, "A source"), ("divergence", -1, "A sink"), ("curl", 1, "A whirl that turns counterclockwise"), ("curl", -1, "A whirl that turns clockwise"))


def _in_time(*terms: tuple[int, int]) -> str:
    return _of_two(*terms, letters="t")


def _tuple(*parts: object) -> str:
    return "(" + ", ".join(map(str, parts)) + ")"


def _fld_at(ask: str, right: tuple, wrong: list[tuple], why: str) -> Made:
    """A question whose answer is a list of two or three numbers."""
    bumped = [tuple(v + (i == j) for j, v in enumerate(right)) for i in range(len(right))]
    more = [*bumped, tuple(v + 1 for v in right), tuple(v - 1 for v in right)]
    return {"prompt": f"{ask} Answer as {'(x, y)' if len(right) == 2 else '(x, y, z)'}.", "right": _f(_tuple(*right)), "accept": [_tuple(*right)], "match": "math",
            "wrong": [_f(_tuple(*w)) for w in _without(wrong, right)], "more": [_f(_tuple(*w)) for w in more], "why": why}


def _fld_place(rng: Rng) -> Made:
    a, b, c, d, t = rng.int(1, 5), rng.int(2, 9), rng.int(1, 4), rng.int(1, 3), rng.int(2, 4)
    curve = _tuple(_in_time((a, 1)), _in_time((b, 0), (-c, 1)), _in_time((d, 2)))
    return _fld_at(f"A drone is at {_f(curve)}. Where is it at {_f(f't = {t}')}?", (a * t, b - c * t, d * t * t),
                   [(a * t, b - c * t, 2 * d * t), (a, -c, 2 * d * t), (a * t, b + c * t, d * t * t), (a + t, b - c, d * t)], f"You put in {t} for {_f('t')} in all three places.")


def _fld_velocity(rng: Rng) -> Made:
    a, b, c, t = rng.int(1, 4), _nonzero(rng, -6, 6), rng.int(1, 2), rng.int(1, 3)
    curve = _tuple(_in_time((a, 2)), _in_time((b, 1)), _in_time((c, 3)))
    return _fld_at(f"A point is at {_f(curve)}. What's its velocity at {_f(f't = {t}')}?", (2 * a * t, b, 3 * c * t * t),
                   [(a * t * t, b * t, c * t ** 3), (2 * a, 0, 6 * c * t), (2 * a * t, b * t, 3 * c * t * t), (a * t, b, c * t * t)], f"The derivative of each place: {_f(_tuple(_in_time((2 * a, 1)), b, _in_time((3 * c, 2))))}")


def _fld_accel(rng: Rng) -> Made:
    a, b, c, t = rng.int(1, 3), rng.int(1, 6), _nonzero(rng, -7, 7), rng.int(1, 3)
    curve = _tuple(_in_time((a, 3)), _in_time((b, 2)), _in_time((c, 1)))
    return _fld_at(f"A point is at {_f(curve)}. What's its acceleration at {_f(f't = {t}')}?", (6 * a * t, 2 * b, 0),
                   [(3 * a * t * t, 2 * b * t, c), (6 * a * t, 2 * b, c), (3 * a * t, b, 0), (6 * a, 2 * b, 0)], f"You take the derivative twice: {_f(_tuple(_in_time((6 * a, 1)), 2 * b, 0))}")


def _fld_speed(rng: Rng) -> Made:
    *trio, size = rng.pick(TRIOS)
    k = rng.int(1, 3)
    parts = [k * v * rng.pick((1, -1)) for v in trio]
    total = k * sum(trio)
    return _vol_is(f"The velocity of a point is {_f(_tuple(*parts))}. How fast is it?", (k * size, 1), [(total, 1), (k * k * size * size, 1), (k * size + 1, 1), (k * size - 1, 1)],
                   f"{_f(f'{ROOT}{{{parts[0] ** 2} + {parts[1] ** 2} + {parts[2] ** 2}}}')}")


def _fld_helix(rng: Rng) -> Made:
    r, h, s = rng.pick(FIELD_LEGS)
    k = rng.int(1, 3)
    r, h, s = k * r, k * h, k * s
    return _vol_is(f"How fast is a point on the helix {_f(f'({r}{COS} t, {r}{SIN} t, {h}t)')}?", (s, 1), [(r + h, 1), (r, 1), (h, 1), (s * s, 1)],
                   f"{_f(f'{ROOT}{{{r}^2 + {h}^2}}')}, at every time")


def _fld_line(rng: Rng) -> Made:
    n = rng.int(2, 5)
    a = tuple(rng.int(-4, 4) for _ in range(3))
    d = tuple(_nonzero(rng, -3, 3) for _ in range(3))
    b = tuple(p + n * q for p, q in zip(a, d))
    return _fld_at(f"A straight path goes from {_f(_tuple(*a))} at {_f('t = 0')} to {_f(_tuple(*b))} at {_f(f't = {n}')}. Where is it at {_f('t = 1')}?", tuple(p + q for p, q in zip(a, d)),
                   [d, tuple(p - q for p, q in zip(b, d)), tuple(q - p for p, q in zip(a, b)), tuple(p - q for p, q in zip(a, d))], f"One step is {_f(_tuple(*d))}, and it's added to the start.")


def _fld_square(rng: Rng) -> Made:
    t, p, k = rng.int(1, 6), rng.int(1, 6), rng.int(1, 3)
    b = 2 * k * t + p
    curve = _tuple("t", _in_time((k, 2), (-b, 1)))
    return _vol_is(f"A point is at {_f(curve)}. At which time is its velocity at a right angle to the arrow {_f(f'({p}, 1)')}?", (t, 1), [(b, 2 * k), (b + p, 2 * k), (t + 1, 1), (b, k)],
                   f"The dot product has to be 0: {_f(f'{p} + ({2 * k}t - {b}) = 0')}")


def _fld_way(rng: Rng) -> Made:
    *trio, size = rng.pick(TRIOS)
    t = rng.int(2, 9)
    return _vol_is(f"A point has the velocity {_f(_tuple(*trio))} all the time. How long is its path from {_f('t = 0')} to {_f(f't = {t}')}?", (size * t, 1),
                   [(sum(trio) * t, 1), (size, 1), (size + t, 1), (size * size * t, 1)], f"The speed is {size}, and it goes on for {t} units of time.")


def _fld_turns(rng: Rng) -> Made:
    r, h, s = rng.pick(FIELD_LEGS)
    n = rng.int(1, 4)
    return _vol_pi(f"How long is the helix {_f(f'({r}{COS} t, {r}{SIN} t, {h}t)')} from {_f('t = 0')} to {_f(f't = {2 * n}{PI}')}?", (2 * n * s, 1), [(2 * n * r, 1), (n * s, 1), (2 * n * (r + h), 1), (2 * n * h, 1)],
                   f"The speed is {_f(f'{ROOT}{{{r}^2 + {h}^2}} = {s}')} all the time.")


def _fld_cubic(rng: Rng) -> Made:
    a, b, c = rng.pick(FIELD_CUBICS)
    t = rng.int(1, 3)
    curve = _tuple(_in_time((a, 1)), _in_time((b, 2)), _in_time((c, 3)))
    return _vol_is(f"How long is the curve {_f(curve)} from {_f('t = 0')} to {_f(f't = {t}')}?", (a * t + c * t ** 3, 1),
                   [(a + 3 * c * t * t, 1), (a * t + b * t * t + c * t ** 3, 1), (a * t + 3 * c * t ** 3, 1), (a * t, 1)], f"Below the root there's a square, so the speed is {_f(_in_time((a, 0), (3 * c, 2)))}.")


def _fld_thread(rng: Rng) -> Made:
    a, b, c = rng.pick(FIELD_LEGS)
    n, k = rng.int(1, 4), rng.int(1, 3)
    around, up, right = a * k, b * k * n, c * k * n
    turns = "once" if n == 1 else f"{n} times"
    return _vol_is(f"A thread winds around a tube {turns} and climbs {up} cm evenly on the way. The tube has a circumference of {around} cm. How long is the thread, in cm?", (right, 1),
                   [(around * n + up, 1), (around * n, 1), (right + n, 1), (right - 1, 1)], f"You roll it out flat: a right triangle with the sides {around * n} and {up}")


def _fld_circle(rng: Rng) -> Made:
    a, b = rng.int(2, 9), rng.int(1, 6)
    r = _frac(a, b)
    return _vol_is(f"A circle has the radius {_f(r)}. What's its curvature?", (b, a), [(a, b), (2 * b, a), (b * b, a * a), (b, 2 * a)], "It's 1 divided by the radius.")


def _fld_bend(rng: Rng) -> Made:
    a, h, k = _nonzero(rng, -6, 6), _nonzero(rng, -5, 5), rng.int(-5, 5)
    inside = f"(x {'-' if h > 0 else '+'} {abs(h)})^2"
    tail = "" if k == 0 else f" {'-' if k < 0 else '+'} {abs(k)}"
    size = abs(a)
    return _vol_is(f"What's the curvature of {_f(f'y = {_lead(a)}{inside}{tail}')} at the point {_f(_tuple(h, k))}?", (2 * size, 1), [(size, 1), (1, 2 * size), (4 * size, 1), (size, 2)],
                   f"The slope is 0 there, so only {_f(f'|y{chr(39) * 2}| = {2 * size}')} is left.")


def _fld_coil(rng: Rng) -> Made:
    r, h = rng.int(1, 6), rng.int(1, 6)
    below = r * r + h * h
    return _vol_is(f"What's the curvature of the helix {_f(f'({_lead(r)}{COS} t, {_lead(r)}{SIN} t, {_lead(h)}t)')}?", (r, below), [(1, r), (h, below), (1, r + h), (below, r)],
                   f"The acceleration has the length {r} and points to the axis, and the speed squared is {_f(f'{r}^2 + {h}^2 = {below}')}.")


def _fld_side(rng: Rng) -> Made:
    v, a, k = rng.pick((10, 12, 15, 20, 24, 30)), rng.int(2, 9), rng.int(1, 3)
    radius = 10 * a * k
    return _vol_is(f"A car goes through a bend with a radius of {radius} m, at {v} m/s. How large is its acceleration to the side, in m/s²?", (v * v, radius),
                   [(v, radius), (radius, v), (v * v, 2 * radius), (2 * v, radius)], f"{_f(f'{FRAC}{{v^2}}{{R}} = {FRAC}{{{v * v}}}{{{radius}}}')}")


def _fld_along(rng: Rng) -> Made:
    p, q, s = rng.pick(FIELD_LEGS)
    a, b = rng.int(1, 9), rng.int(1, 9)
    dot, cross = p * a + q * b, abs(p * b - q * a)
    return _vol_is(f"At one moment, the velocity is {_f(_tuple(p, q))} and the acceleration is {_f(_tuple(a, b))}. By how much does the speed grow per unit of time?", (dot, s),
                   [(dot, 1), (cross, s), (a + b, 1), (dot, s * s)], f"It's the part along the way: {_f(f'{FRAC}{{{p} {DOT} {a} + {q} {DOT} {b}}}{{{s}}}')}")


def _fld_wire(rng: Rng) -> Made:
    p, q, s = rng.pick(FIELD_LEGS[:6])
    a, b = rng.int(1, 5), rng.int(1, 5)
    end = a * p + b * q
    return _vol_is(f"What is {_f(f'{INT}_C ({_of_two((a, 1, 0), (b, 0, 1))}) {THIN} ds')} along the straight way from {_f('(0, 0)')} to {_f(_tuple(p, q))}?", (end * s, 2),
                   [(end, 2), (end * s, 1), (end, 1), ((a + b) * s, 2)], f"With {_f(f'({p}t, {q}t)')}, it's {_f(f'{_int(0, 1)}{end}t {DOT} {s} {THIN} dt')}.")


def _fld_arch(rng: Rng) -> Made:
    k, r = rng.int(1, 6), rng.int(1, 6)
    return _vol_is(f"C is the upper half of the circle around the origin with the radius {r}. What is {_f(f'{INT}_C {_lead(k)}y {THIN} ds')}?", (2 * k * r * r, 1), [(2 * k * r, 1), (k * r * r, 1), (4 * k * r * r, 1), (k * r, 1)],
                   f"{_f(f'{_int(0, PI)}{_lead(k * r)}{SIN} t {DOT} {r} {THIN} dt')}, and the integral of the sine is 2.")


def _fld_mean(rng: Rng) -> Made:
    a, b, c = _nonzero(rng, -4, 4), rng.int(1, 5), rng.int(12, 25)
    m, n, d, e = rng.int(-2, 2), rng.int(-1, 3), rng.int(1, 3), rng.int(1, 3)
    at = lambda x, y: a * x + b * y + c  # noqa: E731
    start, end = (m - d, n - e), (m + d, n + e)
    return _vol_is(f"A straight wire goes from {_f(_tuple(*start))} to {_f(_tuple(*end))}. Its temperature is {_f(_of_two((a, 1, 0), (b, 0, 1), (c, 0, 0)))}, in degrees. What's the average temperature on the wire?",
                   (at(m, n), 1), [(at(*start), 1), (at(*end), 1), (at(*start) + at(*end), 1), (c, 1)], f"It grows evenly, so it's the value in the middle, at {_f(_tuple(m, n))}.")


def _fld_arrow(rng: Rng) -> Made:
    a, b, x, y = _nonzero(rng, -5, 5), _nonzero(rng, -4, 4), _nonzero(rng, -5, 5), _nonzero(rng, -5, 5)
    field = _tuple(_of_two((1, 1, 1), (a, 0, 0)), _of_two((b, 1, 0), (-1, 0, 1)))
    return _fld_at(f"Which arrow does the field {_f(field)} have at the point {_f(_tuple(x, y))}?", (x * y + a, b * x - y),
                   [(b * x - y, x * y + a), (x + y + a, b * x - y), (x * y + a, b * x + y), (x * y - a, b * y - x)], f"You put in {x} for {_f('x')} and {y} for {_f('y')}.")


def _fld_uphill(rng: Rng) -> Made:
    a, b, x, y = rng.int(1, 4), _nonzero(rng, -4, 4), _nonzero(rng, -4, 4), _nonzero(rng, -4, 4)
    return _fld_at(f"Which arrow does the gradient field of {_f(f'f = {_of_two((a, 2, 0), (b, 1, 1))}')} have at the point {_f(_tuple(x, y))}?", (2 * a * x + b * y, b * x),
                   [(b * x, 2 * a * x + b * y), (2 * a * x, b * x), (2 * a * x + b, b), (a * x * x, b * x * y)], f"{_f(f'({_of_two((2 * a, 1, 0), (b, 0, 1))}, {_lead(b)}x)')}")


def _fld_steady(rng: Rng) -> Made:
    p, q, x, y = _nonzero(rng, -6, 6), rng.int(1, 6), rng.int(-3, 3), rng.int(-3, 3)
    dx = _nonzero(rng, -5, 5)
    dy = rng.int(1, 5) if p * dx > 0 else 7
    work = p * dx + q * dy
    if work == 0:
        dy, work = dy + 1, work + q
    return _vol_is(f"The force is {_f(_tuple(p, q))} everywhere. How much work does it do on the straight way from {_f(_tuple(x, y))} to {_f(_tuple(x + dx, y + dy))}?", (work, 1),
                   [(p * dx - q * dy, 1), (p * dy + q * dx, 1), (p * (x + dx) + q * (y + dy), 1), (dx + dy, 1), (-work, 1)], f"The way is {_f(_tuple(dx, dy))}, so it's {_f(f'{p} {DOT} {_held(dx)} + {q} {DOT} {dy}')}.")


def _fld_curved(rng: Rng) -> Made:
    a, b, t = rng.int(1, 6), rng.int(1, 6), rng.int(1, 3)
    cube = t ** 3
    return _vol_is(f"How much work does the field {_f(f'({_lead(a)}y, {_lead(b)}x)')} do along {_f('(t, t^2)')} from {_f('t = 0')} to {_f(f't = {t}')}?", ((a + 2 * b) * cube, 3),
                   [((a + b) * cube, 3), ((a + b) * cube, 1), ((a + 2 * b) * cube, 1), ((2 * a + b) * cube, 3)], f"The velocity is {_f('(1, 2t)')}, so it's {_f(f'{_int(0, t)}{a + 2 * b}t^2 {THIN} dt')}.")


def _fld_whirl(rng: Rng) -> Made:
    k, r = rng.int(1, 6), rng.int(1, 6)
    way = rng.pick((1, -1))
    word = "counterclockwise" if way > 0 else "clockwise"
    return _vol_pi(f"What does the field {_f(f'(-{_lead(k)}y, {_lead(k)}x)')} give along the circle around the origin with the radius {r}, once {word}?", (way * 2 * k * r * r, 1),
                   [(-way * 2 * k * r * r, 1), (way * 2 * k * r, 1), (way * k * r * r, 1), (way * 4 * k * r * r, 1)],
                   f"The arrows lie along the circle and have the length {k * r}, and the way is {_f(_of_pi(2 * r, 1))} long." + ("" if way > 0 else " You go against them."))


def _fld_corner(rng: Rng) -> Made:
    a, x, y = rng.int(1, 6), rng.int(1, 6), rng.int(1, 6)
    b = a + rng.int(1, 5)
    if rng.int(0, 1):
        a, b = b, a
    first = rng.int(0, 1)
    mid = (x, 0) if first == 0 else (0, y)
    right, other = (b, a) if first == 0 else (a, b)
    return _vol_is(f"What is {_f(f'{INT}_C {_lead(a)}y {THIN} dx + {_lead(b)}x {THIN} dy')}, straight from {_f('(0, 0)')} to {_f(_tuple(*mid))} and then straight to {_f(_tuple(x, y))}?", (right * x * y, 1),
                   [(other * x * y, 1), ((a + b) * x * y, 1), ((a + b) * x * y, 2), (right * (x + y), 1)], f"The first piece gives nothing. On the second one, it's {_f(f'{right} {DOT} {y if first == 0 else x} {DOT} {x if first == 0 else y}')}.")


def _fld_loop(rng: Rng) -> Made:
    a = _nonzero(rng, -9, 12)
    b = _nonzero(rng, -9, 12)
    if a == b:
        b = a + 3 if a != -3 else 2
    return _vol_is(f"A field gives {a} along one way from A to B, and {b} along another one. What does it give if you go to B on the first way and come back on the second one?", (a - b, 1),
                   [(a + b, 1), (b - a, 1), (a * b, 1), (a, 1), (b, 1)], f"Backward, the sign changes: {_f(f'{a} - {_held(b)}')}")


def _fld_ends(rng: Rng) -> Made:
    a, b = rng.int(1, 3), _nonzero(rng, -5, 5)
    x, y, u, v = rng.int(0, 3), rng.int(0, 3), rng.int(1, 4), rng.int(1, 4)
    at = lambda p, q: a * p * p * q + b * p  # noqa: E731
    if at(u, v) == at(x, y):
        x, y = u, v + 1
    start, end = at(x, y), at(u, v)
    return _vol_is(f"The height is {_f(f'f = {_of_two((a, 2, 1), (b, 1, 0))}')}. What is {_f(f'{INT}_C {DEL} f {DOT} d{VEC}{{r}}')} along a winding path from {_f(_tuple(x, y))} to {_f(_tuple(u, v))}?", (end - start, 1),
                   [(start - end, 1), (end + start, 1), (end, 1), (end - start + b, 1)], f"Only the ends count: {_f(f'{end} - {_held(start)}')}")


def _fld_which(rng: Rng) -> Made:
    a, b, c = rng.int(2, 6), rng.int(1, 5), rng.int(1, 5)
    n = rng.int(1, 3)
    good = [_tuple(_of_two((a, 0, 1), (b, 1, 0)), _of_two((a, 1, 0), (c, 0, 1))), _tuple(_of_two((n + 1, n, 1)), _of_two((1, n + 1, 0), (c, 0, 0))), _tuple(_of_two((b, 0, 2)), _of_two((2 * b, 1, 1)))]
    bad = [_tuple(_of_two((-a, 0, 1)), _of_two((a, 1, 0))), _tuple(_of_two((a, 0, 1), (b, 1, 0)), _of_two((a + 1, 1, 0))), _tuple(_of_two((b, 0, 2)), _of_two((b, 1, 1))),
           _tuple(_of_two((c, 1, 1)), _of_two((c, 0, 1)))]
    return {"prompt": "Which of these fields has a potential?", "right": _f(rng.pick(good)), "wrong": [_f(w) for w in bad], "why": f"You compare crosswise: {_f('P_y')} and {_f('Q_x')} have to be the same."}


def _fld_match(rng: Rng) -> Made:
    m, k, c = rng.int(1, 3), rng.int(1, 6), _nonzero(rng, -5, 5)
    a = k * (m + 1)
    field = _tuple(_of_two((a, m, 1)), f"k{_of_two((1, m + 1, 0))} {'-' if c < 0 else '+'} {_of_two((abs(c), 0, 1))}")
    return _vol_is(f"For which {_f('k')} does the field {_f(field)} have a potential?", (k, 1), [(a, 1), (a * (m + 1), 1), (a, m + 2), (k + 1, 1)],
                   f"{_f(f'P_y = {_of_two((a, m, 0))}')} has to be the same as {_f(f'Q_x = {m + 1}k{_of_two((1, m, 0))}')}.")


def _fld_hill(rng: Rng) -> Made:
    a, b, c = _nonzero(rng, -4, 4), _nonzero(rng, -6, 6), _nonzero(rng, -4, 4)
    field = _tuple(_of_two((2 * a, 1, 0), (b, 0, 1)), _of_two((b, 1, 0), (2 * c, 0, 1)))
    hill = lambda p, q, r: _of_two((p, 2, 0), (q, 1, 1), (r, 0, 2))  # noqa: E731
    return _vol_formula(f"Which potential does the field {_f(field)} have, if it's 0 at the origin?", hill(a, b, c), hill(a, b, c), [hill(a, 2 * b, c), hill(2 * a, b, 2 * c), hill(a, -b, c), hill(a, b, 0), hill(a, b, -c)],
                        f"The first part gives {_f(_of_two((a, 2, 0), (b, 1, 1)))}, and {_f(_of_two((c, 0, 2)))} is still missing.")


def _fld_hill_space(rng: Rng) -> Made:
    a, b, c = rng.int(1, 5), _nonzero(rng, -4, 4), _nonzero(rng, -5, 5)
    three = lambda *terms: _of_two(*terms, letters="xyz")  # noqa: E731
    field = _tuple(three((a, 0, 1, 1), (c, 0, 0, 0)), three((a, 1, 0, 1), (2 * b, 0, 1, 0)), three((a, 1, 1, 0)))
    hill = lambda p, q, r: three((p, 1, 1, 1), (q, 0, 2, 0), (r, 1, 0, 0))  # noqa: E731
    return _vol_formula(f"Which potential does the field {_f(field)} have, if it's 0 at the origin?", hill(a, b, c), hill(a, b, c), [hill(3 * a, b, c), hill(a, 2 * b, c), hill(a, b, 0), hill(a, -b, c), hill(a, b, -c)],
                        f"{_f(three((a, 1, 1, 1)))} is behind all three parts, but it counts only once.")


def _fld_slide(rng: Rng) -> Made:
    height, v = rng.pick(FIELD_DROPS)
    word = rng.pick(("slide", "track", "ramp"))
    return _vol_is(f"You start from rest and go down a {word} that's {height} m high, without friction. How fast are you at the bottom, in m/s? Use {_f('g = 10')} m/s².", (v, 1),
                   [(v * v, 2), (v, 2), (v * v, 1), (v + 2, 1)], f"{_f(f'v = {ROOT}{{2gh}} = {ROOT}{{{v * v}}}')}, whatever the {word} looks like")


def _fld_spring(rng: Rng) -> Made:
    k, x = rng.int(1, 12), rng.int(2, 6)
    return _vol_is(f"A spring pulls back with the force {_f(f'-{_lead(k)}x')}, in newtons, with {_f('x')} in meters. How much energy, in joules, is in it at {_f(f'x = {x}')}?", (k * x * x, 2),
                   [(k * x, 1), (k * x * x, 1), (k * x, 2), (k * k * x, 2)], f"{_f(f'{_int(0, x)}{_lead(k)}x {THIN} dx')}")


def _fld_force(rng: Rng) -> Made:
    a, b, x, y = _nonzero(rng, -3, 3), _nonzero(rng, -4, 4), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3)
    p, q = 2 * a * x + b * y, b * x
    return _fld_at(f"The potential energy is {_f(f'U = {_of_two((a, 2, 0), (b, 1, 1))}')}. Which force acts at the point {_f(_tuple(x, y))}?", (-p, -q),
                   [(p, q), (-q, -p), (-p, q), (-2 * a * x, -q)], f"The force is {_f(f'-{DEL} U')}, so it points to where the energy is smaller.")


def _four(rng: Rng) -> tuple[int, int, int, int]:
    a, b = _nonzero(rng, -7, 7), _nonzero(rng, -7, 7)
    c, d = _nonzero(rng, -7, 7), _nonzero(rng, -7, 7)
    return a, b, (c if c != b else c + (1 if c != -1 else 2)), (d if d != -a else d + (1 if d != -1 else 2))


def _fld_div(rng: Rng) -> Made:
    a, b, c, d = _four(rng)
    field = _tuple(_of_two((a, 1, 0), (b, 0, 1)), _of_two((c, 1, 0), (d, 0, 1)))
    return _vol_is(f"What's the divergence of {_f(field)}?", (a + d, 1), [(c - b, 1), (b + c, 1), (a - d, 1), (a + b + c + d, 1), (a * d, 1)], f"{_f('P_x + Q_y')}: {_f(f'{a} + {_held(d)}')}")


def _fld_curl(rng: Rng) -> Made:
    a, b, c, d = _four(rng)
    field = _tuple(_of_two((a, 1, 0), (b, 0, 1)), _of_two((c, 1, 0), (d, 0, 1)))
    return _vol_is(f"What's the curl of {_f(field)}, as a number?", (c - b, 1), [(a + d, 1), (b - c, 1), (b + c, 1), (a - d, 1)], f"{_f('Q_x - P_y')}: {_f(f'{c} - {_held(b)}')}")


def _fld_div_at(rng: Rng) -> Made:
    a, b, c = rng.int(1, 5), rng.int(1, 5), rng.int(1, 5)
    x, y, z = rng.int(1, 5), rng.int(1, 5), rng.int(1, 5)
    three = lambda *term: _of_two(term, letters="xyz")  # noqa: E731
    field = _tuple(three(a, 1, 1, 0), three(b, 0, 1, 1), three(c, 1, 0, 1))
    return _vol_is(f"What's the divergence of {_f(field)} at the point {_f(_tuple(x, y, z))}?", (a * y + b * z + c * x, 1), [(a * x + b * y + c * z, 1), (a * x * y + b * y * z + c * x * z, 1), (a + b + c, 1), (a * y + b * z, 1)],
                   f"{_f(_of_two((a, 0, 1, 0), (b, 0, 0, 1), (c, 1, 0, 0), letters='xyz'))}")


def _fld_div_rule(rng: Rng) -> Made:
    a, b = _nonzero(rng, -5, 5), _nonzero(rng, -5, 5)
    answer = lambda p, q: _of_two((p, 1, 1), (q, 0, 1))  # noqa: E731
    right = answer(2 * a, 2 * b)
    return _vol_formula(f"What's the divergence of {_f(_tuple(_of_two((a, 2, 1)), _of_two((b, 0, 2))))}?", right, right, [answer(a, b), answer(2 * a, b), answer(2 * a, -2 * b), _of_two((-a, 2, 0)), _of_two((a, 2, 0), (2 * b, 0, 1))],
                        f"{_f(_of_two((2 * a, 1, 1)))} from the first part, and {_f(_of_two((2 * b, 0, 1)))} from the second one")


def _fld_curl_at(rng: Rng) -> Made:
    a, b, c = rng.int(1, 6), rng.int(1, 6), rng.int(1, 6)
    if a == b == c:
        c = a + 1
    x, y, z = rng.int(1, 4), rng.int(1, 4), rng.int(1, 4)
    three = lambda *term: _of_two(term, letters="xyz")  # noqa: E731
    field = _tuple(three(a, 0, 1, 1), three(b, 1, 0, 1), three(c, 1, 1, 0))
    right = ((c - b) * x, (a - c) * y, (b - a) * z)
    return _fld_at(f"What's the curl of {_f(field)} at the point {_f(_tuple(x, y, z))}?", right, [tuple(-v for v in right), ((c - b) * x, (c - a) * y, (b - a) * z), ((c + b) * x, (a + c) * y, (b + a) * z), (c - b, a - c, b - a)],
                   f"{_f('(R_y - Q_z, P_z - R_x, Q_x - P_y)')}, where the first part is {_f(f'{c}x - {b}x')}.")


def _fld_wheel(rng: Rng) -> Made:
    w = rng.int(1, 25)
    way = rng.pick((1, -1))
    field = f"(-{_lead(w)}y, {_lead(w)}x)" if way > 0 else f"({_lead(w)}y, -{_lead(w)}x)"
    return _vol_is(f"The velocity field of a turning disk is {_f(field)}. What's its curl, as a number?", (2 * way * w, 1), [(way * w, 1), (-2 * way * w, 1), (w * w, 1), (-way * w, 1)], "It's twice the angular speed, with a minus if it turns clockwise.")


def _fld_sign(rng: Rng) -> Made:
    name, sign, right = rng.pick(FIELD_SIGNS)
    n = sign * rng.int(1, 40)
    why = "The divergence says how much is added there: with a plus it's a source, and with a minus it's a sink." if name == "divergence" else "The curl says how a small wheel turns there: with a plus counterclockwise, and with a minus clockwise."
    return {"prompt": f"The {name} of a field in the plane is {_f(str(n))} at a point. What's there for sure?", "right": right, "wrong": [text for *_, text in FIELD_SIGNS if text != right], "why": why}


OINT = "\\oint"
ANGLE_FIELD = "\\left(\\frac{-y}{x^2 + y^2}, \\frac{x}{x^2 + y^2}\\right)"
#: (a, b, s) so that the plane z = ax + by is s times as large as the floor below it.
FLOW_ROOFS = ((2, 2, 3), (4, 8, 9), (8, 4, 9), (12, 12, 17), (6, 18, 19), (18, 6, 19))
FLOW_THEOREMS = ("Green's theorem", "Stokes' theorem", "Gauss's theorem", "The theorem about gradients")
FLOW_JOBS = (
    (0, "a loop in the plane into an integral over the flat region inside"), (0, "a walk around a flat field on the ground into a sum of all the small wheels in it"), (0, "the area of a flat region into an integral along its edge"),
    (1, "a loop in space into an integral over a surface that has this loop as its edge"), (1, "the flux of a curl through a dome into an integral along the edge of the dome"), (1, "the way around a bent wire into a flux through the soap film in it"),
    (2, "the flux out of a closed surface into an integral over the solid inside"), (2, "the flux through all six sides of a box into one integral over the box"), (2, "a sum of all the sources in a ball into what flows out of the sphere around it"),
    (3, "the way along a curve through the field of a hill into a difference of two heights"), (3, "the work of a field with a potential into the values at the two ends"),
)


def _way_round(rng: Rng) -> tuple[int, str]:
    way = rng.pick((1, 1, -1))
    return way, "counterclockwise" if way > 0 else "clockwise"


def _flw_wind(rng: Rng) -> Made:
    p, q, a, b = _nonzero(rng, -6, 6), _nonzero(rng, -6, 6), rng.int(1, 6), rng.int(0, 6)
    if p * b == q * a:
        b += 1
    return _vol_is(f"The wind is {_f(_tuple(p, q))} everywhere, and you walk along a straight fence from {_f('(0, 0)')} to {_f(_tuple(a, b))}. How much wind crosses it from your left to your right?", (p * b - q * a, 1),
                   [(q * a - p * b, 1), (p * a + q * b, 1), (p * b + q * a, 1), (p + q, 1)], f"{_f(f'P {THIN} dy - Q {THIN} dx = {p} {DOT} {b} - {_held(q)} {DOT} {a}')}")


def _flw_turn(rng: Rng) -> Made:
    a, b = _nonzero(rng, -9, 9), _nonzero(rng, -9, 9)
    side = rng.pick(("right", "left"))
    right = (b, -a) if side == "right" else (-b, a)
    return _fld_at(f"You turn the arrow {_f(_tuple(a, b))} by a quarter to the {side}. What comes out?", right, [(-right[0], -right[1]), (b, a), (-a, -b), (a, -b)],
                   f"To the {side}, {_f('(dx, dy)')} becomes {_f('(dy, -dx)' if side == 'right' else '(-dy, dx)')}.")


def _flw_round(rng: Rng) -> Made:
    k, r = rng.int(1, 6), rng.int(1, 6)
    return _vol_pi(f"How much of the field {_f(f'({_lead(k)}x, {_lead(k)}y)')} flows out of the circle around the origin with the radius {r}?", (2 * k * r * r, 1),
                   [(2 * k * r, 1), (k * r * r, 1), (4 * k * r * r, 1), (k * r, 1)], f"The arrows point straight out and have the length {k * r}, and the circle is {_f(_of_pi(2 * r, 1))} long.")


def _flw_inside(rng: Rng) -> Made:
    a, b, x, y = rng.int(1, 6), rng.int(1, 6), _nonzero(rng, -4, 4), rng.int(1, 4)
    if 2 * b == a:
        b += 1
    return _vol_is(f"Which number does Green's theorem add up at the point {_f(_tuple(x, y))} for the field {_f(_tuple(_of_two((a, 1, 1)), _of_two((b, 2, 0))))}?", ((2 * b - a) * x, 1),
                   [((2 * b + a) * x, 1), ((a - 2 * b) * x, 1), ((b - a) * x, 1), (a * y, 1)], f"{_f(f'Q_x - P_y = {2 * b}x - {_lead(a)}x')}")


def _flw_box(rng: Rng) -> Made:
    a, b, w, h = _nonzero(rng, -6, 6), _nonzero(rng, -6, 6), rng.int(1, 6), rng.int(1, 6)
    if a == b:
        b = -a
    way, word = _way_round(rng)
    total = way * (b - a) * w * h
    return _vol_is(f"What does the field {_f(f'({_lead(a)}y, {_lead(b)}x)')} give once around the rectangle from {_f('(0, 0)')} to {_f(_tuple(w, h))}, {word}?", (total, 1),
                   [(-total, 1), (way * (a + b) * w * h, 1), (way * (b - a) * (w + h), 1), (way * (b - a), 1)], f"The curl is {_f(f'{b} - {_held(a)} = {b - a}')} everywhere, and the area is {w * h}." + ("" if way > 0 else " Clockwise, the sign changes."))


def _flw_disk(rng: Rng) -> Made:
    a, b, r = _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), rng.int(1, 6)
    if a == b:
        b = -a
    way, word = _way_round(rng)
    total = way * (b - a) * r * r
    return _vol_pi(f"What does the field {_f(f'({_lead(a)}y, {_lead(b)}x)')} give along the circle around the origin with the radius {r}, once {word}?", (total, 1),
                   [(-total, 1), (way * (a + b) * r * r, 1), (2 * way * (b - a) * r, 1), (way * (b - a), 1)], f"The curl is {_f(f'{b} - {_held(a)} = {b - a}')} everywhere, and the area is {_f(_of_pi(r * r, 1))}." + ("" if way > 0 else " Clockwise, the sign changes."))


def _flw_ring(rng: Rng) -> Made:
    k, r, d = rng.int(1, 4), rng.int(1, 4), rng.int(1, 3)
    big = r + d
    part = big * big - r * r
    return _vol_pi(f"A ring around the origin has the inner radius {r} and the outer radius {big}. You walk along its whole edge, with the ring always on your left. What does the field {_f(f'(-{_lead(k)}y, {_lead(k)}x)')} give?", (2 * k * part, 1),
                   [(2 * k * (big * big + r * r), 1), (2 * k * big * big, 1), (k * part, 1), (2 * k * d * d, 1)], f"The curl is {2 * k}, and the area of the ring is {_f(f'{big * big}{PI} - {_lead(r * r)}{PI}')}.")


def _flw_winding(rng: Rng) -> Made:
    m, n = rng.int(1, 6), rng.int(1, 6)
    if m == n:
        n = m + 1
    times = lambda k: "once" if k == 1 else f"{k} times"  # noqa: E731
    return _vol_pi(f"A loop runs {times(m)} around the origin counterclockwise and then {times(n)} clockwise. What does the field {_f(ANGLE_FIELD)} give along it?", (2 * (m - n), 1),
                   [(2 * (m + n), 1), (m - n, 1), (2 * (n - m), 1), (2 * m, 1)], f"Each time around gives {_f(_of_pi(2, 1))}, with a minus if it's clockwise.")


def _flw_grow(rng: Rng) -> Made:
    a, b, w, h = rng.int(1, 5), rng.int(1, 5), rng.int(1, 4), rng.int(1, 5)
    if 2 * b == a:
        b += 1
    k = 2 * b - a
    return _vol_is(f"What does the field {_f(_tuple(_of_two((a, 1, 1)), _of_two((b, 2, 0))))} give once around the rectangle from {_f('(0, 0)')} to {_f(_tuple(w, h))}, counterclockwise?", (k * w * w * h, 2),
                   [(k * w * w * h, 1), (k * w * h, 1), ((2 * b + a) * w * w * h, 2), (-k * w * w * h, 2)], f"The curl is {_f(_of_two((k, 1, 0)))}, so it's {_f(f'{h} {DOT} {_int(0, w)}{_of_two((k, 1, 0))} {THIN} dx')}.")


def _flw_corners(rng: Rng) -> Made:
    a, b, c, d = rng.int(1, 8), rng.int(0, 5), rng.int(0, 6), rng.int(2, 8)
    if a * d <= b * c:
        d += b * c
    size = a * d - b * c
    return _vol_is(f"What's the area of the triangle with the corners {_f('(0, 0)')}, {_f(_tuple(a, b))} and {_f(_tuple(c, d))}?", (size, 2), [(size, 1), (a * d + b * c, 2), (a * d, 2), (a * c + b * d, 2)],
                   f"{_f(f'{FRAC}{{1}}{{2}}({a} {DOT} {d} - {c} {DOT} {b})')}")


def _flw_kite(rng: Rng) -> Made:
    a, b, c, d = rng.int(1, 5), rng.int(1, 5), rng.int(1, 5), rng.int(1, 5)
    x, y = rng.int(-2, 3), rng.int(-2, 3)
    area = (a + c) * (b + d)
    points = [_f(_tuple(*p)) for p in ((x - a, y), (x, y - b), (x + c, y), (x, y + d))]
    return _vol_is(f"What's the area of the region with the corners {points[0]}, {points[1]}, {points[2]} and {points[3]}, in this order?", (area, 2), [(area, 1), (a + b + c + d, 1), (area, 4), (a * b + c * d, 1)],
                   "The shoelace formula: from corner to corner, you multiply crosswise, and take half of the sum.")


def _flw_ellipse(rng: Rng) -> Made:
    a, b = rng.int(1, 9), rng.int(1, 9)
    if a == b:
        b = a + 1
    return _vol_pi(f"Which area does the curve {_f(f'({_lead(a)}{COS} t, {_lead(b)}{SIN} t)')} enclose, with {_f('t')} from 0 to {_f(_of_pi(2, 1))}?", (a * b, 1), [(2 * a * b, 1), (a + b, 1), (a * a, 1), (b * b, 1)],
                   f"{_f(f'{OINT} x {THIN} dy = {_lead(a * b)}{_int(0, _of_pi(2, 1))}{COS}^2 t {THIN} dt')}")


def _flw_springs(rng: Rng) -> Made:
    a, b, c, d = _four(rng)
    size = rng.int(2, 12)
    field = _tuple(_of_two((a, 1, 0), (b, 0, 1)), _of_two((c, 1, 0), (d, 0, 1)))
    return _vol_is(f"A region in the plane has the area {size}. How much of the field {_f(field)} flows out of it?", ((a + d) * size, 1), [((c - b) * size, 1), (a + d, 1), ((a - d) * size, 1), (-(a + d) * size, 1)],
                   f"The divergence is {_f(f'{a} + {_held(d)} = {a + d}')} everywhere.")


def _flw_pond(rng: Rng) -> Made:
    a, b, w, h = rng.int(1, 4), rng.int(1, 6), rng.int(1, 4), rng.int(1, 5)
    total = h * (a * w * w + b * w)
    return _vol_is(f"How much of the field {_f(_tuple(_of_two((a, 2, 0)), _of_two((b, 0, 1))))} flows out of the rectangle from {_f('(0, 0)')} to {_f(_tuple(w, h))}?", (total, 1),
                   [(h * (2 * a * w * w + b * w), 1), (h * a * w * w, 1), ((2 * a + b) * w * h, 1), (h * b * w, 1)], f"The divergence is {_f(_of_two((2 * a, 1, 0), (b, 0, 0)))}, so it's {_f(f'{h} {DOT} {_int(0, w)}({_of_two((2 * a, 1, 0), (b, 0, 0))}) {THIN} dx')}.")


def _flw_balance(rng: Rng) -> Made:
    a, b, c = _nonzero(rng, -9, 9), _nonzero(rng, -7, 7), _nonzero(rng, -7, 7)
    field = f"(kx {'-' if b < 0 else '+'} {_of_two((abs(b), 0, 1))}, {_of_two((c, 1, 0), (a, 0, 1))})"
    return _vol_is(f"For which {_f('k')} does the field {_f(field)} flow out of each region as much as in?", (-a, 1), [(a, 1), (-b, 1), (c, 1), (-a - 1, 1)], f"The divergence {_f(f'k + {_held(a)}')} has to be 0.")


def _flw_spot(rng: Rng) -> Made:
    a, b, u, v = rng.int(1, 4), rng.int(1, 4), rng.int(1, 5), rng.int(1, 5)
    surface = f"({_of_two((a, 1, 0), (1, 0, 1), letters='uv')}, {_of_two((1, 1, 0), (-b, 0, 1), letters='uv')}, uv)"
    return _fld_at(f"Which point of the surface {_f(surface)} belongs to {_f(f'u = {u}')} and {_f(f'v = {v}')}?", (a * u + v, u - b * v, u * v), [(a * u + v, u + b * v, u * v), (a * v + u, v - b * u, u * v), (a * u + v, u - b * v, u + v), (a + u + v, u - b - v, u * v)],
                   f"You put in {u} for {_f('u')} and {v} for {_f('v')}.")


def _flw_normal(rng: Rng) -> Made:
    a, b, x, y = _nonzero(rng, -3, 3), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3), _nonzero(rng, -3, 3)
    p, q = 2 * a * x, 2 * b * y
    point = _tuple(x, y, a * x * x + b * y * y)
    return _fld_at(f"Which normal does the graph {_f(f'z = {_of_two((a, 2, 0), (b, 0, 2))}')} have at the point {_f(point)}, if its last number is 1?", (-p, -q, 1), [(p, q, 1), (-q, -p, 1), (-a * x, -b * y, 1), (p, -q, 1)],
                   f"{_f('(-f_x, -f_y, 1)')} with {_f(f'f_x = {_of_two((2 * a, 1, 0))}')} and {_f(f'f_y = {_of_two((2 * b, 0, 1))}')}")


def _flw_cross(rng: Rng) -> Made:
    a, b, u, v = rng.int(1, 4), _nonzero(rng, -5, 5), rng.int(1, 4), rng.int(1, 4)
    along_u, along_v = a * v + b, a * u
    height = _of_two((a, 1, 1), (b, 1, 0), letters="uv")
    return _fld_at(f"A surface is {_f(f'{VEC}{{r}} = (u, v, {height})')}. What's {_f(f'{VEC}{{r}}_u {TIMES} {VEC}{{r}}_v')} at {_f(f'u = {u}')}, {_f(f'v = {v}')}?", (-along_u, -along_v, 1),
                   [(along_u, along_v, 1), (along_u, along_v, -1), (-along_v, -along_u, 1), (0, 0, along_u * along_v)], f"{_f(f'(1, 0, {along_u}) {TIMES} (0, 1, {along_v})')}")


def _flw_ball(rng: Rng) -> Made:
    r = rng.int(1, 15)
    return _vol_pi(f"What's the area of a sphere with the radius {r}?", (4 * r * r, 1), [(r * r, 1), (4 * r ** 3, 3), (2 * r, 1), (2 * r * r, 1)], f"{_f(f'4{PI} R^2 = 4{PI} {DOT} {r * r}')}")


def _flw_roof(rng: Rng) -> Made:
    a, b, s = rng.pick(FLOW_ROOFS)
    w, h = rng.int(1, 6), rng.int(1, 6)
    return _vol_is(f"How large is the part of the plane {_f(f'z = {a}x + {b}y')} above the rectangle from {_f('(0, 0)')} to {_f(_tuple(w, h))}?", (s * w * h, 1), [((a + b) * w * h, 1), (w * h, 1), ((a + b + 1) * w * h, 1), (s * s * w * h, 1)],
                   f"The factor is {_f(f'{ROOT}{{1 + {a * a} + {b * b}}} = {s}')} everywhere.")


def _flw_pipe(rng: Rng) -> Made:
    r, h = rng.int(1, 9), rng.int(2, 12)
    return _vol_pi(f"A tube has the radius {r} cm and the height {h} cm. How large is its side, without the two lids, in cm²?", (2 * r * h, 1), [(r * h, 1), (r * r * h, 1), (2 * r * h + 2 * r * r, 1), (2 * (r + h), 1)],
                   f"Rolled out flat, it's a rectangle with the sides {_f(_of_pi(2 * r, 1))} and {h}.")


def _flw_band(rng: Rng) -> Made:
    r = rng.int(3, 15)
    h = rng.int(1, r - 1)
    return _vol_pi(f"You cut a band with the height {h} out of a sphere with the radius {r}, with two parallel cuts. How large is the area of the band?", (2 * r * h, 1), [(4 * r * h, 1), (r * h, 1), (2 * h * h, 1), (r * r * h, 1)],
                   f"{_f(f'2{PI} R h')}, wherever the band is")


def _flw_coat(rng: Rng) -> Made:
    r, k = rng.int(1, 8), rng.int(2, 9)
    return _vol_pi(f"A thin shell has the shape of a sphere with the radius {r} m, and each square meter weighs {k} kg. How many kilograms does the shell weigh?", (4 * k * r * r, 1), [(4 * k * r ** 3, 3), (k * r * r, 1), (4 * r * r, 1), (2 * k * r, 1)],
                   f"Its area is {_f(_of_pi(4 * r * r, 1))} m².")


def _flw_height(rng: Rng) -> Made:
    r = rng.int(4, 15)
    low = rng.int(-r, r - 2)
    high = rng.int(low + 1, r)
    if low + high == 0:
        low += 1
    return _vol_is(f"S is the part of the sphere around the origin with the radius {r} between {_f(f'z = {low}')} and {_f(f'z = {high}')}. What's the average of {_f('z')} on S?", (low + high, 2), [(low + high, 1), (high - low, 2), (r, 2), (high, 1)],
                   "Bands of the same height have the same area, so the average is in the middle.")


def _flw_net(rng: Rng) -> Made:
    p, q, s, size = _nonzero(rng, -9, 9), _nonzero(rng, -9, 9), _nonzero(rng, -9, 9), rng.int(2, 12)
    way = rng.pick((1, 1, -1))
    return _vol_is(f"A flat net with the area {size} lies on the ground, in a flow of {_f(_tuple(p, q, s))}. How much goes through it, if you count {'up' if way > 0 else 'down'} as positive?", (way * s * size, 1),
                   [(-way * s * size, 1), (way * (p + q + s) * size, 1), (way * s, 1), (way * p * size, 1)], "Only the upright part of the flow goes through the net.")


def _flw_slope(rng: Rng) -> Made:
    a, b, w, h = _nonzero(rng, -3, 3), _nonzero(rng, -3, 3), rng.int(1, 4), rng.int(1, 4)
    p, q, s = _nonzero(rng, -5, 5), _nonzero(rng, -5, 5), rng.int(1, 9)
    if s == a * p + b * q:
        s += 1
    each = s - a * p - b * q
    return _vol_is(f"How much of the steady flow {_f(_tuple(p, q, s))} goes up through the part of the plane {_f(f'z = {_of_two((a, 1, 0), (b, 0, 1))}')} above the rectangle from {_f('(0, 0)')} to {_f(_tuple(w, h))}?", (each * w * h, 1),
                   [((s + a * p + b * q) * w * h, 1), (s * w * h, 1), (each, 1), (-each * w * h, 1)], f"With the normal {_f(_tuple(-a, -b, 1))}, the dot product is {each} everywhere, and the floor has the area {w * h}.")


def _flw_globe(rng: Rng) -> Made:
    k, r = rng.int(1, 6), rng.int(1, 5)
    return _vol_pi(f"How much of the field {_f(f'({_lead(k)}x, {_lead(k)}y, {_lead(k)}z)')} flows out of the sphere around the origin with the radius {r}?", (4 * k * r ** 3, 1), [(4 * k * r * r, 1), (4 * k * r ** 3, 3), (3 * k * r ** 3, 1), (2 * k * r * r, 1)],
                   f"The arrows point straight out and have the length {k * r}, and the area is {_f(_of_pi(4 * r * r, 1))}.")


def _flw_side(rng: Rng) -> Made:
    k, r, h = rng.int(1, 5), rng.int(1, 5), rng.int(1, 6)
    return _vol_pi(f"How much of the field {_f(f'({_lead(k)}x, {_lead(k)}y, 0)')} flows out through the side of the tube around the z-axis with the radius {r} and the height {h}?", (2 * k * r * r * h, 1),
                   [(2 * k * r * h, 1), (k * r * r * h, 1), (4 * k * r * r * h, 1), (2 * k * r * r, 1)], f"The arrows point straight out and have the length {k * r}, and the side has the area {_f(_of_pi(2 * r * h, 1))}.")


def _flw_film(rng: Rng) -> Made:
    a, b, c, r = _nonzero(rng, -7, 7), _nonzero(rng, -7, 7), _nonzero(rng, -7, 7), rng.int(1, 6)
    return _vol_pi(f"The curl of a field is {_f(_tuple(a, b, c))} everywhere. What does the field give along a flat circle on the ground with the radius {r}, once counterclockwise?", (c * r * r, 1),
                   [((a + b + c) * r * r, 1), (2 * c * r, 1), (-c * r * r, 1), (a * r * r, 1)], f"Only the upright part of the curl counts, times the area {_f(_of_pi(r * r, 1))}.")


def _flw_dome(rng: Rng) -> Made:
    k, r = rng.int(1, 6), rng.int(1, 6)
    return _vol_pi(f"How much of the curl of {_f(f'(-{_lead(k)}y, {_lead(k)}x, z)')} flows up through the dome {_f(f'z = {r * r} - x^2 - y^2')} above the ground?", (2 * k * r * r, 1), [(k * r * r, 1), (2 * k * r ** 4, 1), (2 * k * r, 1), (4 * k * r * r, 1)],
                   f"The curl is {_f(f'(0, 0, {2 * k})')}, and the flat disk with the radius {r} has the same edge as the dome.")


def _flw_wire(rng: Rng) -> Made:
    a, b, c = rng.int(1, 5), rng.int(1, 5), rng.int(1, 5)
    p, q, s = rng.int(1, 6), rng.int(1, 6), rng.int(1, 6)
    total = p * b * c + q * c * a + s * a * b
    return _vol_is(f"The curl of a field is {_f(_tuple(p, q, s))} everywhere. What does the field give along the triangle from {_f(_tuple(a, 0, 0))} over {_f(_tuple(0, b, 0))} and {_f(_tuple(0, 0, c))} back to the start?", (total, 2),
                   [(total, 1), (s * a * b, 2), (p * a + q * b + s * c, 2), ((p + q + s) * a * b * c, 6)], f"The dot product of the curl and {_f(f'{FRAC}{{1}}{{2}}{_tuple(b * c, c * a, a * b)}')}, the normal that's as long as the area")


def _flw_source(rng: Rng) -> Made:
    a, b, c = _nonzero(rng, -9, 9), _nonzero(rng, -9, 9), rng.int(1, 6)
    if a + b == 0:
        b += 1 if b != -1 else 2
    field = f"({_of_two((a, 1, 0), (c, 0, 1))}, {_lead(b)}y, kz)"
    return _vol_is(f"For which {_f('k')} can the field {_f(field)} be the curl of another one?", (-a - b, 1), [(a + b, 1), (-a - b - c, 1), (a - b, 1), (-a * b, 1)], f"The divergence {_f(f'{a} + {_held(b)} + k')} has to be 0.")


def _flw_solid(rng: Rng) -> Made:
    a, b, c, size = _nonzero(rng, -6, 6), _nonzero(rng, -6, 6), _nonzero(rng, -6, 6), rng.int(2, 12)
    if a + b + c == 0:
        size, c = size + 1, c + (1 if c != -1 else 2)
    each = a + b + c
    field = f"({_lead(a)}x, {_lead(b)}y, {_lead(c)}z)"
    return _vol_is(f"A stone has the volume {size}. How much of the field {_f(field)} flows out of it?", (each * size, 1), [(-each * size, 1), (each, 1), (3 * size, 1), (a * b * c * size, 1)], f"The divergence is {_f(f'{a} + {_held(b)} + {_held(c)} = {each}')} everywhere.")


def _flw_brick(rng: Rng) -> Made:
    a, b, c = rng.int(1, 4), rng.int(1, 5), rng.int(1, 5)
    x, y, z = rng.int(1, 4), rng.int(1, 4), rng.int(1, 4)
    room = x * y * z
    return _vol_is(f"How much of the field {_f(f'({_of_two((a, 2, 0))}, {_lead(b)}y, {_lead(c)}z)')} flows out of the box from {_f('(0, 0, 0)')} to {_f(_tuple(x, y, z))}?", ((a * x + b + c) * room, 1),
                   [((2 * a * x + b + c) * room, 1), ((2 * a + b + c) * room, 1), ((a + b + c) * room, 1), (a * x * room, 1)], f"The divergence is {_f(_of_two((2 * a, 1, 0), (b + c, 0, 0)))}. On average it's {a * x + b + c}, and the volume is {room}.")


def _flw_cubes(rng: Rng) -> Made:
    k, r = rng.int(1, 6), rng.int(1, 3)
    return _vol_pi(f"How much of the field {_f(f'({_lead(k)}x^3, {_lead(k)}y^3, {_lead(k)}z^3)')} flows out of the sphere around the origin with the radius {r}?", (12 * k * r ** 5, 5),
                   [(4 * k * r ** 5, 1), (12 * k * r ** 4, 4), (4 * k * r ** 5, 5), (12 * k * r ** 5, 1)], f"{_f(f'{_int(0, r)}{3 * k}r^2 {DOT} 4{PI} r^2 {THIN} dr')}")


def _flw_charges(rng: Rng) -> Made:
    a, b, c, d = _nonzero(rng, -9, 9), _nonzero(rng, -9, 9), _nonzero(rng, -9, 9), _nonzero(rng, -9, 9)
    if a + b == 0:
        b += 1 if b != -1 else 2
    return _vol_is(f"Each unit of charge sends a flux of 1 out of a closed surface around it. The charges {a} and {b} are inside, and {c} and {d} are outside. What's the flux out of the surface?", (a + b, 1),
                   [(a + b + c + d, 1), (c + d, 1), (a - b, 1), (a + b - c - d, 1)], "Only what's inside counts.")


def _flw_planet(rng: Rng) -> Made:
    n, k = rng.int(2, 6), rng.int(1, 6)
    if rng.int(0, 1):
        pull = k * n
        return _vol_is(f"A planet has the same density everywhere, and its pull at the surface is {pull} m/s². How strong is it in a tunnel, at {_f(_frac(1, n))} of the radius from the middle, in m/s²?", (k, 1),
                       [(k, n), (pull * n, 1), (pull, 1), (pull * n * n, 1)], f"Only {_f(_frac(1, n ** 3))} of the mass is left below you, but you're {n} times as close.")
    pull = k * n * n
    return _vol_is(f"The pull at the surface of a planet is {pull} m/s². How strong is it at {n} times the distance from the middle, in m/s²?", (k, 1), [(k * n, 1), (pull, 1), (k, n), (pull - n, 1)],
                   f"The same flux goes through a sphere that's {n * n} times as large.")


def _flw_lap(rng: Rng) -> Made:
    a, b, c = _nonzero(rng, -8, 8), _nonzero(rng, -8, 8), _nonzero(rng, -8, 8)
    if a + b == 0:
        b += 1 if b != -1 else 2
    return _vol_is(f"What's the Laplacian of {_f(f'f = {_of_two((a, 2, 0), (c, 1, 1), (b, 0, 2))}')}?", (2 * (a + b), 1), [(a + b, 1), (2 * (a + b) + c, 1), (2 * (a - b), 1), (4 * a * b, 1)], f"{_f('f_{xx} + f_{yy}')}: {_f(f'{2 * a} + {_held(2 * b)}')}")


def _flw_lap_at(rng: Rng) -> Made:
    a, b, x, y = _nonzero(rng, -3, 3), _nonzero(rng, -5, 5), _nonzero(rng, -4, 4), _nonzero(rng, -4, 4)
    if 3 * a + b == 0:
        b += 1
    each = 6 * a + 2 * b
    return _vol_is(f"What's the Laplacian of {_f(f'f = {_of_two((a, 3, 0), (b, 1, 2))}')} at the point {_f(_tuple(x, y))}?", (each * x, 1), [(6 * a * x, 1), (each * y, 1), ((3 * a + b) * x, 1), ((6 * a - 2 * b) * x, 1)],
                   f"{_f(f'f_{{xx}} + f_{{yy}} = {_of_two((6 * a, 1, 0))} + {_held(2 * b)}x')}")


def _flw_theorem(rng: Rng) -> Made:
    which, job = rng.pick(FLOW_JOBS)
    return {"prompt": f"Which theorem turns {job}?", "right": FLOW_THEOREMS[which], "wrong": [name for name in FLOW_THEOREMS if name != FLOW_THEOREMS[which]], "why": "A derivative, added up inside, gives what's on the edge."}


EPSILON = "\\varepsilon"
ROUND_NOUNS = (("A town has {t} people, and a map says {v}."), ("A rope is {t} cm long, and somebody measures {v} cm."), ("A box weighs {t} g, and a scale shows {v} g."), ("A tank holds {t} liters, and its sign says {v}."))
ORDINALS = ("second", "third", "fourth", "fifth", "sixth", "seventh")
CALM_FACTORS, WILD_FACTORS = ("0.5", "-0.9", "0.99", "-0.1", "0.2", "-0.75"), ("1.5", "-2", "-1.01", "1.1", "3", "-1.25")


def _to_digits(n: int, k: int) -> int:
    """A whole number from 0 up, rounded to k digits that count."""
    unit = 10 ** max(0, len(str(n)) - k)
    return (n + unit // 2) // unit * unit


def _in_two(v: int) -> str:
    """So many sixteenths in base 2."""
    tail = f"{v % 16:04b}".rstrip("0")
    return f"{v // 16:b}" + (f".{tail}" if tail else "")


def _rnd_abs(rng: Rng) -> Made:
    true, places, gap, way = rng.int(101, 9999), rng.int(1, 3), rng.int(1, 60), rng.pick((1, -1))
    near = true + way * gap
    return _decimal_is(f"A value is {_decimal(near, places)}, and the true one is {_decimal(true, places)}. What's the absolute error?", gap, places, [(gap, places - 1), (gap, places + 1), (near + true, places), (2 * gap, places)], "It's the distance between the two.")


def _rnd_rel(rng: Rng) -> Made:
    p, true, way = rng.int(1, 12), 100 * rng.int(1, 40), rng.pick((1, -1))
    gap = p * true // 100
    story = rng.pick(ROUND_NOUNS).replace("{t}", str(true)).replace("{v}", str(true + way * gap))
    return _rest_is(f"{story} What's the relative error, in percent?", p, [gap, 10 * p, 100 - p, 2 * p], _f(f"{_over(gap, true)} = {_decimal(p, 2)}"))


def _rnd_bound(rng: Rng) -> Made:
    p, t = rng.int(1, 9), 10 * rng.int(2, 50)
    return _decimal_is(f"A scale is right up to {p}%. It should show {t} g. By how many grams can it be off at most?", p * t, 2, [(p * t, 1), (p * t, 3), (p, 0), (2 * p * t, 2)], _f(f"{_decimal(p, 2)} {DOT} {t}"))


def _rnd_count(rng: Rng) -> Made:
    front, mid, tail = rng.int(0, 3), _no_zero_end(rng, 11, 9999), rng.int(0, 2)
    n = len(str(mid))
    return _rest_is(f"How many significant digits does 0.{'0' * front}{mid}{'0' * tail} have?", n + tail, [n, front + n + tail, front + n + tail + 1, front + n], "Start at the first digit that isn't 0. From there on, each one counts, the zeros at the end as well.")


def _rnd_small(rng: Rng) -> Made:
    n, more, k = _no_zero_end(rng, 10001, 99999), rng.int(0, 3), rng.int(2, 3)
    unit = 10 ** (5 - k)
    right, down = _to_digits(n, k), n // unit * unit
    if right // unit % 10 == 0:
        return _rnd_small(rng)
    digit = n // (unit // 10) % 10
    return _decimal_is(f"Round {_decimal(n, 5 + more)} to {k} significant digits.", right, 5 + more, [(down + unit if right == down else down, 5 + more), (_to_digits(n, k + 1), 5 + more), (_to_digits(n, k - 1), 5 + more), (right, 4 + more)],
                       f"The first {k} digits that count are {n // unit}, and the next one is {'an' if digit == 8 else 'a'} {digit}.")


def _rnd_large(rng: Rng) -> Made:
    n, k = _no_zero_end(rng, 10001, 999999), rng.int(2, 3)
    unit = 10 ** (len(str(n)) - k)
    right, down = _to_digits(n, k), n // unit * unit
    digit = n // (unit // 10) % 10
    return _rest_is(f"Round {n} to {k} significant digits.", right, [down + unit if right == down else down, _to_digits(n, k + 1), _to_digits(n, k - 1), right // unit], f"The first {k} digits are {n // unit}, and the next one is {'an' if digit == 8 else 'a'} {digit}. Fill up with zeros.")


def _rnd_read(rng: Rng) -> Made:
    whole, part = rng.int(1, 15), rng.int(1, 15)
    v = 16 * whole + part
    tail = _in_two(v).split(".")[1]
    return _decimal_is(f"How much is `{_in_two(v)}` in base 2, as a decimal?", v * 625, 4, [(whole * 10000 + int(tail, 2) * 1000, 4), (whole * 10000 + part * 1250, 4), (v * 1250, 4), (v * 625 + 625, 4)],
                       f"In front of the point is {whole}. After it, the places are worth a half, a quarter, an eighth and a sixteenth.")


def _rnd_write(rng: Rng) -> Made:
    v = 16 * rng.int(0, 7) + rng.int(1, 15)
    return {"prompt": f"Write {_decimal(v * 625, 4)} in base 2, with a point.", "right": _f(_in_two(v)), "accept": [_in_two(v)], "match": "math", "wrong": [_f(_in_two(w)) for w in dict.fromkeys((v + 1, 2 * v, v + 16))],
            "more": [_f(_in_two(w)) for w in (v + 2, v + 3)], "why": f"It's {_f(_over(v, 16))}. Double what's after the point, again and again, and take what's in front."}


def _rnd_ends(rng: Rng) -> Made:
    def some(low: int) -> str:
        top = rng.int(1, low - 1)
        while math.gcd(top, low) > 1:
            top = top % (low - 1) + 1
        return _f(_over(top, low))

    low = rng.pick((4, 8, 16, 32, 64))
    right = some(low)
    others = rng.shuffled((3, 5, 6, 7, 9, 10, 12, 20, 24, 40))[:3]
    return {"prompt": "Which of these fractions has digits that end in base 2?", "right": right, "wrong": [some(b) for b in others], "why": f"{low} is a power of 2, and the other bottoms aren't."}


def _rnd_place(rng: Rng) -> Made:
    k = rng.int(2, 7)
    return _part(f"What's the {ORDINALS[k - 2]} place after the point worth in base 2, as a fraction?", 1, 2 ** k, [(1, 2 * k + 1), (1, 2 ** (k - 1)), (1, 2 ** (k + 1)), (1, 10 ** k)], "Each place is worth half as much as the one before, and the first one is a half.")


def _rnd_exponent(rng: Rng) -> Made:
    e = rng.int(1, 10)
    n = rng.int(2 ** e, 2 ** (e + 1) - 1)
    return _rest_is(f"Write {n} as a number from 1 to 2, times a power of two. What's the exponent?", e, [e + 1, e - 1, 2 ** e, e + 2], f"{_f(f'2^{{{e}}} = {2 ** e}')} is the largest power of two that fits into {n}.")


def _rnd_front(rng: Rng) -> Made:
    e, eighths = rng.int(3, 8), rng.int(9, 15)
    n = eighths * 2 ** (e - 3)
    return _decimal_is(f"Write {n} as a number from 1 to 2, times a power of two. What's in front of the power?", eighths * 125, 3, [(eighths * 250, 3), (eighths * 625, 4), (eighths * 125 - 1000, 3), (e, 0)], _f(f"{n} = {_decimal(eighths * 125, 3)} {DOT} {2 ** e}"))


def _rnd_bias(rng: Rng) -> Made:
    e = _nonzero(rng, -60, 60)
    return _rest_is(f"A number in a computer has the exponent {_f(str(e))}. It's stored with 1023 added. Which number is stored?", 1023 + e, [1023 - e, 1024 + e, 1022 + e, abs(e)], _f(f"{e} + 1023"))


def _rnd_gap(rng: Rng) -> Made:
    e = rng.int(1, 9)
    n = rng.int(2 ** e, 2 ** (e + 1) - 1)
    return _rest_is(f"In a computer, the gap after 1 is {_f(EPSILON)}. How many {_f(EPSILON)} is the gap after {n}?", 2 ** e, [2 ** (e + 1), 2 ** (e - 1), n, e], f"The gap doubles at 2, 4, 8 and so on, and {2 ** e} is the last of these numbers up to {n}.")


def _rnd_toy_gap(rng: Rng) -> Made:
    k, d, a = rng.int(2, 5), rng.int(1, 4), rng.int(1, 9)
    right = 10 ** (6 + d - k)
    return _decimal_is(f"A machine keeps {k} significant digits in base 10. How large is the gap after {a * 10 ** (d - 1)}?", right, 6, [(right * 10, 6), (right // 10, 6), (right * 100, 6), (right * 5, 6)], f"The last of the {k} digits goes up by one.")


def _rnd_add(rng: Rng) -> Made:
    a, b = rng.int(100, 999), rng.int(100, 999)
    exact = 10 * a + b
    right = _to_digits(exact, 3)
    unit = 10 ** (len(str(exact)) - 3)
    down = exact // unit * unit
    if right == exact or 2 * (exact - down) == unit:
        return _rnd_add(rng)
    return _decimal_is(f"A machine keeps 3 significant digits. What's {_f(f'{_decimal(a, 1)} + {_decimal(b, 2)}')} for it?", right, 2, [(exact, 2), (down + unit if right == down else down, 2), (_to_digits(exact, 2), 2), (right + 2 * unit, 2)], f"The exact sum is {_decimal(exact, 2)}, and then it's rounded.")


def _rnd_lost(rng: Rng) -> Made:
    big, s, m = 100 * rng.int(1, 9) + rng.int(0, 99), rng.int(1, 4), rng.int(3, 8)
    return _decimal_is(f"A machine keeps 3 significant digits. It starts with {big} and adds 0.{s} to it {m} times, one after the other. What does it get?", big, 0, [(10 * big + s * m, 1), (big + 1, 0), (big + m, 0), (10 * big + s, 1)], f"Each time, {big}.{s} is rounded back to {big}.")


def _rnd_first(rng: Rng) -> Made:
    big, s, m = 100 * rng.int(1, 9) + rng.int(0, 90), rng.int(1, 4), rng.int(3, 8)
    if s * m % 10 == 5:
        m += 1
    small = _decimal(s * m, 1)
    right = big + (s * m + 5) // 10
    return _decimal_is(f"A machine keeps 3 significant digits. It takes 0.{s} {m} times first, and adds {big} at the end. What does it get?", right, 0, [(10 * big + s * m, 1), (big if right != big else big + 1, 0), (right + 1, 0), (big + m, 0)], f"{_f(f'{small} + {big} = {_decimal(10 * big + s * m, 1)}')}, and only now, something is rounded.")


def _rnd_mul(rng: Rng) -> Made:
    a, b = _no_zero_end(rng, 12, 99), _no_zero_end(rng, 12, 99)
    exact = a * b
    right = _to_digits(exact, 2)
    unit = 10 ** (len(str(exact)) - 2)
    down = exact // unit * unit
    if right == exact or 2 * (exact - down) == unit:
        return _rnd_mul(rng)
    return _decimal_is(f"A machine keeps 2 significant digits. What's {_f(f'{_decimal(a, 1)} {DOT} {_decimal(b, 1)}')} for it?", right, 2, [(exact, 2), (down + unit if right == down else down, 2), (right + 2 * unit, 2), (right, 1)], f"The exact product is {_decimal(exact, 2)}, and then it's rounded.")


def _rnd_even(rng: Rng) -> Made:
    n = rng.int(2, 60)
    right = n + n % 2
    return _rest_is(f"A computer rounds halves to the even neighbor. What does it make of {n}.5?", right, [2 * n + 1 - right, n - 1, n + 2, 10 * n], f"{right} is even, and {2 * n + 1 - right} isn't.")


def _rnd_cancel(rng: Rng) -> Made:
    n = rng.int(6, 16)
    same = rng.int(2, n - 2)
    return _rest_is(f"You know two numbers to {n} digits, and their first {same} digits are the same. About how many good digits does their difference have?", n - same, [same, n, n - same + 1, n - same - 1, n + same], "The digits that are the same cancel.")


def _rnd_clever(rng: Rng) -> Made:
    n, c = rng.int(3, 30), rng.int(2, 9)
    root = f"{ROOT}{{{n * n + c}}}"
    why = f"{_f(f'({root} - {n})({root} + {n}) = {n * n + c} - {n * n}')}"
    if rng.int(0, 1):
        return _rest_is(f"{_f(f'{root} - {n} = {FRAC}{{{c}}}{{{root} + a}}')}. What's a?", n, [n * n, c, n + c, n * n + c], why)
    return _rest_is(f"{_f(f'{root} - {n} = {FRAC}{{b}}{{{root} + {n}}}')}. What's b?", c, [n, n * n + c, 1, 2 * n], why)


def _rnd_squares(rng: Rng) -> Made:
    d, a = rng.int(1, 3), rng.int(100, 9999)
    return _rest_is(f"Work this out without squaring: {_f(f'{a + d}^2 - {a}^2')}", d * (2 * a + d), [d * d, 2 * a + d if d > 1 else 2 * a, d * 2 * a, d * (2 * a + d) + d], _f(f"({a + d} - {a})({a + d} + {a})"))


def _rnd_vieta(rng: Rng) -> Made:
    a, p, s = rng.int(1, 5), rng.int(1, 9), 10 * rng.int(3, 9)
    b, c = a * s, a * p
    return _rest_is(f"{_f(f'{_poly(a, -b, c)} = 0')} has one large and one tiny solution. What do you get if you multiply them?", p, [c if a > 1 else c + 1, s, c * a + 2, b], "It's the last number, divided by the first one. With it, you get the tiny solution without any cancellation.")


def _rnd_horner(rng: Rng) -> Made:
    a, b, c, d, x = rng.int(1, 4), _nonzero(rng, -6, 6), _nonzero(rng, -6, 6), _nonzero(rng, -9, 9), rng.int(2, 4)
    second = a * x + b
    third = second * x + c
    last = third * x + d
    return _vol_is(f"What's {_f(_poly(a, b, c, d))} at {_f(f'x = {x}')}?", (last, 1), [(last - 2 * d, 1), (third, 1), (last + x, 1), (last - x, 1)], f"In Horner's way, the sums are {a}, {second}, {third} and {last}.")


def _rnd_horner_step(rng: Rng) -> Made:
    a, b, c, x = rng.int(2, 9), _nonzero(rng, -9, 9), _nonzero(rng, -9, 9), rng.int(2, 6)
    return _vol_is(f"You work out {_f(_poly(a, b, c))} at {_f(f'x = {x}')} in Horner's way. What's the second sum, after the {a}?", (a * x + b, 1), [(a * x, 1), ((a + b) * x, 1), (a * x - b, 1), (a * x + b + c, 1)], _f(f"{a} {DOT} {x} + {_held(b)}"))


def _rnd_work(rng: Rng) -> Made:
    if rng.int(0, 1):
        n = rng.int(5, 90)
        return _rest_is(f"How many multiplications does Horner's way take for a polynomial with the power {n}?", n, [n * (n + 1) // 2, 2 * n, n + 1, n - 1], f"Times {_f('x')}, plus the next number, and that {n} times")
    n = rng.int(4, 20)
    return _rest_is(f"Somebody works out every power on its own. How many multiplications does a polynomial with the power {n} take?", n * (n + 1) // 2, [n, n * n, n * (n - 1) // 2, 2 * n], _f(f"{FRAC}{{{n} {DOT} {n + 1}}}{{2}}"))


def _rnd_bag(rng: Rng) -> Made:
    big, s, t = 100 * rng.int(1, 9), rng.int(1, 4), rng.int(1, 4)
    if s + t == 5:
        t = t % 4 + 1
    right = big + (s + t + 5) // 10
    return _decimal_is(f"A machine keeps 3 significant digits and uses Kahan's trick. The sum is {big}, there's 0.{s} in the bag, and the next number is 0.{t}. What's the new sum?", right, 0, [(2 * big + 1 - right, 0), (10 * big + s + t, 1), (10 * big + t, 1), (big + 2, 0)],
                       f"With the bag, it adds {_decimal(s + t, 1)}, and {_f(f'{big} + {_decimal(s + t, 1)} = {_decimal(10 * big + s + t, 1)}')} is rounded.")


def _rnd_power(rng: Rng) -> Made:
    n = rng.int(3, 12)
    if rng.int(0, 1):
        return _vol_is(f"What's the condition number of {_f(f'x^{{{n}}}')}?", (n, 1), [(1, n), (n - 1, 1), (n + 1, 1), (1, 1)], "For a power, it's the exponent.")
    return _vol_is(f"What's the condition number of {_f(f'{ROOT}[{n}]{{x}}')}?", (1, n), [(n, 1), (n - 1, n), (1, 1), (1, n + 1)], f"It's {_f(f'x^{{1/{n}}}')}, and for a power, the condition number is the exponent.")


def _rnd_diff(rng: Rng) -> Made:
    a, m = rng.int(1, 12), rng.pick((2, 4, 5, 10, 20, 25, 50, 100))
    x = _decimal(100 * a + 100 // m, 2)
    return _rest_is(f"What's the condition number of {_f(f'x - {a}')} at {_f(f'x = {x}')}?", a * m + 1, [a * m, m, (a + 1) * m, a * m - 1], _f(f"{FRAC}{{{x}}}{{{_decimal(100 // m, 2)}}}"))


def _rnd_lose(rng: Rng) -> Made:
    e = rng.int(1, 8)
    n = rng.int(e + 2, 16)
    return _rest_is(f"A question has the condition number {_f(f'10^{e}')}, and you know the input to {n} digits. About how many good digits does the answer have?", n - e, [n, e, n - e + 1, n - e - 1, n + e], f"A condition number of {_f(f'10^{e}')} costs {e} digit{'' if e == 1 else 's'}.")


def _rnd_grow(rng: Rng) -> Made:
    err, places, q, s = rng.int(1, 9), rng.int(3, 6), rng.int(2, 5), rng.int(3, 5)
    right = err * q ** s
    return _decimal_is(f"A method multiplies the error by {q} at each step. It starts with {_decimal(err, places)}. How large is it after {s} steps?", right, places, [(err * q * s, places), (err * q ** (s - 1), places), (right * q, places), (right, places + 1)], _f(f"{_decimal(err, places)} {DOT} {q}^{s}"))


def _rnd_stable(rng: Rng) -> Made:
    right = rng.pick(CALM_FACTORS)
    wrong = rng.shuffled(WILD_FACTORS)[:3]
    return {"prompt": "Four methods multiply the error by a number at each step. Which number belongs to a stable method?", "right": _f(right), "wrong": [_f(w) for w in wrong], "why": "Without its sign, it's below 1, so the error shrinks."}


def _rnd_slope(rng: Rng) -> Made:
    c, a, p = rng.int(1, 4), rng.int(1, 9), rng.int(1, 3)
    unit, true = 10 ** p, 2 * c * a
    return _decimal_is(f"For {_f(f'f(x) = {_poly(c, 0, 0)}')}, what's {_f(f'{FRAC}{{f({a} + h) - f({a})}}{{h}}')} with {_f(f'h = {_decimal(1, p)}')}?", true * unit + c, p, [(true, 0), (true * unit - c, p), (true * unit + 2 * c, p), (true * unit + 10 * c, p)],
                       f"It's {_f(f'{true} + {_in_front(c)}h')}, and the true slope is {true}.")


def _rnd_best(rng: Rng) -> Made:
    m, p = rng.int(1, 9), rng.int(1, 3)
    return _decimal_is(f"A method has the total error {_f(f'h + {FRAC}{{{_decimal(m * m, 2 * p)}}}{{h}}')}. Which step {_f('h')} is best?", m, p, [(m * m, 2 * p), (m, p + 1), (m, p - 1), (2 * m, p)], "The two parts have to be equal, so take the square root of the number on the top.")


def _rnd_order(rng: Rng) -> Made:
    p, err = rng.int(1, 6), rng.int(1, 9)
    return _rest_is(f"With half the step, an error goes from {_decimal(err * 2 ** p, 4)} to {_decimal(err, 4)}. What's the order of the method?", p, [2 ** p, p + 1, p - 1, 2 * p], f"It got {2 ** p} times smaller, and {_f(f'{2 ** p} = 2^{p}')}.")


def _rnd_faster(rng: Rng) -> Made:
    p, k = rng.int(2, 4), rng.int(2, 10)
    return _rest_is(f"A method has order {p}. You make the step {k} times smaller. How many times smaller does the error get?", k ** p, [k * p, k, k ** (p + 1), k + p, k ** (p - 1)], _f(f"{k}^{p}"))


PRIMED = "f'"
KEPT_ROWS = ((5, 2, -1), (-7, 3, 3), (4, -1, 2), (9, 4, -4), (-6, -2, 1), (8, 0, 7), (3, 1, -1))
LOST_ROWS = ((3, 2, -2), (-5, 4, 1), (2, 1, 1), (6, -3, 5), (1, 0, -4), (-4, -4, 2), (7, 5, 3))


def _slv_value(rng: Rng) -> Made:
    a, b, c, k = rng.int(1, 3), _nonzero(rng, -6, 6), _nonzero(rng, -9, 9), rng.int(2, 4)
    v = a * k ** 3 + b * k + c
    return _vol_is(f"You make a table of signs for {_f(f'f(x) = {_poly(a, 0, b, c)}')}. What's {_f(f'f({k})')}?", (v, 1), [(a * k ** 3 - b * k + c, 1), (3 * a * k + b * k + c, 1), (a * k ** 2 + b * k + c, 1), (v - 2 * c, 1)], _f(f"{_in_front(a) + (f' {DOT} ' if a > 1 else '')}{k}^3 {_poly_next_number(b * k)} {_poly_next_number(c)}"))


def _slv_between(rng: Rng) -> Made:
    p, k = rng.int(2, 3), rng.int(2, 9)
    n = rng.int(k ** p + 1, (k + 1) ** p - 1)
    return _rest_is(f"{_f(f'x^{p} = {n}')} has a solution between two neighboring positive whole numbers. What's the smaller one?", k, [k - 1, k + 1, n // p, k + 2], f"{_f(f'{k}^{p} = {k ** p}')} is below {n}, and {_f(f'{k + 1}^{p} = {(k + 1) ** p}')} is above it.")


def _slv_changes(rng: Rng) -> Made:
    ways = [rng.pick((1, -1)) for _ in range(6)]
    values = [w * rng.int(1, 9) for w in ways]
    right = sum(a != b for a, b in zip(ways, ways[1:]))
    return _rest_is(f"A function without jumps has these values at 0, 1, 2, 3, 4 and 5: {', '.join(_f(str(v)) for v in values)}. How many zeros do you find by the changes of the sign?", right, [ways.count(-1), 5 - right, right + 1, right - 1], "Count how often a plus stands next to a minus.")


def _slv_middle(rng: Rng) -> Made:
    a, w = rng.int(1, 80), rng.pick((1, 2, 3, 5, 6))
    right = 2 * a + w
    return _decimal_is(f"A bracket goes from {_decimal(a, 1)} to {_decimal(a + w, 1)}. Where does bisection look next?", 5 * right, 2, [(5 * w, 2), (right, 1), (5 * right + 5, 2), (5 * right - 5, 2)], _f(f"{FRAC}{{{_decimal(a, 1)} + {_decimal(a + w, 1)}}}{{2}}"))


def _slv_half(rng: Rng) -> Made:
    a, w, up, first = rng.int(-6, 6), 2 * rng.int(1, 4), rng.pick((1, -1)), rng.int(0, 1)
    m, b = a + w // 2, a + w
    fa, fb, fm = -up * rng.int(1, 9), up * rng.int(1, 9), (up if first else -up) * rng.int(1, 9)
    parts = [f"From {a} to {m}", f"From {m} to {b}", f"From {a} to {b}", f"From {m} to {m + w}"]
    right = parts.pop(0 if first else 1)
    return {"prompt": f"{_f(f'f({a}) = {fa}')}, {_f(f'f({m}) = {fm}')} and {_f(f'f({b}) = {fb}')}. Which bracket does bisection keep?", "right": right, "wrong": parts, "why": "It keeps the half where the sign changes."}


def _slv_cuts(rng: Rng) -> Made:
    length, m = rng.int(1, 9), rng.pick((10, 20, 50, 100, 200, 500, 1000))
    n = 0
    while length * m > 2 ** n:
        n += 1
    return _rest_is(f"A bracket is {length} long. How often do you have to cut it in half until it's at most {_decimal(1000 // m, 3)} long?", n, [n - 1, n + 1, 2 * n, n + 2], f"{_f(f'2^{{{n}}} = {2 ** n}')} is the first power of 2 that's at least {_f(f'{length} {DOT} {m} = {length * m}' if length > 1 else str(m))}.")


def _slv_length(rng: Rng) -> Made:
    length, n = rng.int(1, 12), rng.int(3, 7)
    return _vol_is(f"A bracket is {length} long. How long is it after {n} cuts in half?", (length, 2 ** n), [(length, 2 * n), (length, 2 ** (n - 1)), (length, 2 ** (n + 1)), (length, n)], _f(_over(length, f"2^{n}")))


def _slv_line(rng: Rng) -> Made:
    a, w, p, q = rng.int(-3, 4), rng.int(1, 4), rng.int(1, 9), rng.int(1, 9)
    b = a + w
    q += a * q + b * p == 0
    return _vol_is(f"{_f(f'f({a}) = {-p}')} and {_f(f'f({b}) = {q}')}. Where does the line through these two points meet the axis?", (a * q + b * p, p + q), [(a * p + b * q, p + q), (a + b, 2), (a * q + b * p, p + q + 1), (b * p - a * q, p + q)],
                   _f(f"{FRAC}{{{_held(a)} {DOT} {q} - {_held(b)} {DOT} ({-p})}}{{{q} - ({-p})}}"))


def _slv_root(rng: Rng) -> Made:
    s = rng.int(2, 9)
    n = rng.int(s * s - s + 1, s * s + s)
    n += n == s * s
    return _vol_is(f"You look for {_f(f'{ROOT}{{{n}}}')} with Newton's method and start at {s}. What's the next guess?", (s * s + n, 2 * s), [(s * s + n, s), (n, s), (s * s + n, 4 * s), (s * s + n + 1, 2 * s)], f"The mean of {s} and {_f(_over(n, s))}")


def _slv_tangent(rng: Rng) -> Made:
    x, v, m = rng.int(-5, 9), _nonzero(rng, -8, 8), _nonzero(rng, -6, 6)
    return _vol_is(f"{_f(f'f({x}) = {v}')} and {_f(PRIMED + f'({x}) = {m}')}. Where does Newton's method go next?", (x * m - v, m), [(x * m + v, m), (x * v - m, v), (v, m), (x * m - 2 * v, m)], _f(f"{x} - {FRAC}{{{v}}}{{{m}}}"))


def _slv_cube(rng: Rng) -> Made:
    s, n = rng.int(1, 4), rng.int(2, 70)
    n += n == s ** 3
    top = 2 * s ** 3 + n
    return _vol_is(f"One step of Newton's method for {_f(f'x^3 - {n} = 0')}, starting at {s}: where does it lead?", (top, 3 * s * s), [(4 * s ** 3 - n, 3 * s * s), (n, s * s), (s ** 3 + n, 2 * s), (top + 1, 3 * s * s)], _f(f"{s} - {FRAC}{{{s}^3 - {n}}}{{3 {DOT} {s}^2}}"))


def _slv_divide(rng: Rng) -> Made:
    n = rng.int(3, 9)
    p = 100 // n + rng.int(-2, 2)
    right = p * (200 - n * p)
    return _decimal_is(f"A chip works out {_f(_frac(1, n))} with the rule {_f(f'x {DOT} (2 - {n}x)')}. It starts at {_decimal(p, 2)}. What comes next?", right, 4, [(p * 200 + n * p * p, 4), (p * (100 - n * p) + 1, 4), (right + 100, 4), (2 * right, 4)], _f(f"{_decimal(p, 2)} {DOT} (2 - {_decimal(n * p, 2)})"))


def _slv_secant(rng: Rng) -> Made:
    a, w, p, d = rng.int(0, 5), rng.int(1, 3), _nonzero(rng, -6, 6), _nonzero(rng, -5, 5)
    b, old = a + w, p + d
    return _vol_is(f"The last two guesses are {a} and {b}, with {_f(f'f({a}) = {old}')} and {_f(f'f({b}) = {p}')}. What's the next guess of the secant method?", (-b * d - p * w, -d), [(-b * d + p * w, -d), (a + b, 2), (-a * d - p * w, -d), (b * d - p, d)],
                   _f(f"{b} - {_held(p)} {DOT} {FRAC}{{{b} - {a}}}{{{p} - {_held(old)}}}"))


def _slv_secant_root(rng: Rng) -> Made:
    a, w = rng.int(1, 6), rng.int(1, 2)
    b = a + w
    n = rng.int(a * a + 1, b * b - 1)
    return _vol_is(f"One step of the secant method for {_f(f'x^2 - {n} = 0')}, with the guesses {a} and {b}: where does it lead?", (a * b + n, a + b), [(a * a + n, 2 * a), (b * b + n, 2 * b), (a * b - n, a + b), (a + b, 2)], f"The values are {_f(str(a * a - n))} and {_f(str(b * b - n))}.")


def _slv_level(rng: Rng) -> Made:
    a, h, c = rng.int(1, 4), _nonzero(rng, -9, 9), _nonzero(rng, -9, 9)
    return _vol_is(f"Newton's method for {_f(f'{_poly(a, -2 * a * h, c)} = 0')} can't start at one place, because the tangent is level there. Which place is it?", (h, 1), [(-h, 1), (2 * h, 1), (a * h, 1), (c, 1)], f"The slope is {_f(_poly(2 * a, -2 * a * h))}, and there it's 0.")


def _slv_double(rng: Rng) -> Made:
    p, gap = rng.int(-5, 6), 2 * _nonzero(rng, -5, 5)
    s = p + gap
    return _vol_is(f"Newton's method looks for the zero of {_f(f'{_bracket(1, -p)}^2' if p else 'x^2')}, and it starts at {s}. What's the next guess?", (p + gap // 2, 1), [(p, 1), (s - 2 * gap, 1), (s + gap // 2, 1), (s - 1, 1)], "At a zero where the curve only touches the axis, it goes only half of the way.")


def _slv_digits(rng: Rng) -> Made:
    d, n = rng.int(1, 5), rng.int(1, 3)
    return _rest_is(f"A guess of Newton's method has {d} good digit{'' if d == 1 else 's'} and is close to a simple zero. About how many does it have after {n} more step{'' if n == 1 else 's'}?", d * 2 ** n, [d + n, 2 * d * n + 1, d ** 2 + n, d * 2 ** (n + 1)], "They double with each step.")


def _slv_square(rng: Rng) -> Made:
    k, n = rng.int(1, 5), rng.int(1, 3)
    return _rest_is(f"Each step squares the error. It's {_f(f'10^{{-{k}}}')} now, and {_f('10^{-m}')} after {n} step{'' if n == 1 else 's'}. What's m?", k * 2 ** n, [k + n, 2 * k * n + 1, k * 2 ** (n + 1), k * 2 ** n + 1], "Squaring doubles the exponent.")


def _slv_order(rng: Rng) -> Made:
    k, p = rng.int(1, 3), rng.int(2, 4)
    return _rest_is(f"Three errors in a row are {_f(f'10^{{-{k}}}')}, {_f(f'10^{{-{k * p}}}')} and {_f(f'10^{{-{k * p * p}}}')}. What's the order of the method?", p, [k, 1, k * p, p + 1, p + 2], f"Each time, the exponent gets {p} times as large.")


def _slv_part(rng: Rng) -> Made:
    e, places, q, n = rng.int(1, 9), rng.int(1, 3), rng.int(2, 9), rng.int(2, 3)
    right = e * q ** n
    return _decimal_is(f"A linear method leaves {_decimal(q, 1)} of the error at each step. The error is {_decimal(e, places)}. How large is it after {n} steps?", right, places + n, [(e * q * n, places + 1), (e * q, places + 1), (right * q, places + n + 1), (right, places + n - 1)], _f(f"{_decimal(e, places)} {DOT} {_decimal(q, 1)}^{n}"))


def _slv_steps(rng: Rng) -> Made:
    q, k = rng.pick((2, 3, 4, 5, 10)), rng.int(1, 5)
    n = 0
    while q ** n < 10 ** k:
        n += 1
    return _rest_is(f"A method leaves {_f(_frac(1, q))} of the error at each step. How many steps make the error at least {10 ** k} times smaller?", n, [n - 1, n + 1, n + 2, 2 * n + 1], f"{_f(f'{q}^{{{n}}} = {q ** n}')} is the first power that's large enough.")


def _slv_round(rng: Rng) -> Made:
    a, b, s = rng.int(2, 5), rng.int(1, 6), rng.int(0, 5)
    return _vol_is(f"You go round and round with {_f(f'g(x) = {FRAC}{{x}}{{{a}}} + {b}')}, starting at {s}. Which number do you have after two rounds?", (s + a * b + a * a * b, a * a), [(s + a * b, a), (s + 2 * a * b, a * a), (s + a * a * b, a * a), (s + a * b + a * a * b, a)], f"After one round, it's {_f(_frac(s + a * b, a))}.")


def _slv_fixed(rng: Rng) -> Made:
    a, top, b = rng.int(2, 6), 1, rng.int(1, 9)
    if a > 2:
        top = rng.int(1, a - 1)
    return _vol_is(f"What's the fixed point of {_f(f'g(x) = {_before(top, a)}x + {b}')}?", (a * b, a - top), [(a * b, a + top), (b, a), (a * b, top), (top * b, a - top)], f"{_f(f'x = {_before(top, a)}x + {b}')} says {_f(f'{_before(a - top, a)}x = {b}')}.")


def _slv_settles(rng: Rng) -> Made:
    calm = rng.int(0, 1) == 1
    right = rng.pick(CALM_FACTORS if calm else WILD_FACTORS)
    wrong = rng.shuffled(WILD_FACTORS if calm else CALM_FACTORS)[:3]
    return {"prompt": f"Four rules have the same fixed point, but different slopes there. With which slope do the steps {'settle' if calm else 'run away'}?", "right": _f(right), "wrong": [_f(w) for w in wrong], "why": "They settle if the slope is between -1 and 1, and they run away if it's outside."}


def _slv_other_way(rng: Rng) -> Made:
    a, b = rng.int(3, 19), rng.int(2, 12)
    way = rng.pick((1, -1))
    a, b = way * max(a, b + 1), b
    return _vol_is(f"A rule runs away, because its slope at the fixed point is {_f(_frac(a, b))}. You use its inverse function instead. Which slope does that one have there?", (way * b, abs(a)), [(-way * b, abs(a)), (-a, b), (a, b * 2), (abs(a) - b, abs(a))], "It's the reciprocal, and now its size is below 1.")


def _slv_damp(rng: Rng) -> Made:
    k = rng.int(11, 29)
    return _vol_is(f"A rule has the slope {_f(f'-{_decimal(k, 1)}')} at its fixed point, so it runs away. You go only half of the way at each step. Which slope does the new rule have? Give a fraction.", (10 - k, 20), [(-k, 20), (10 + k, 20), (k - 10, 20), (10 - k, 10)], f"It's the mean of 1 and {_f(f'-{_decimal(k, 1)}')}.")


def _slv_jump(rng: Rng) -> Made:
    a, s, m, way = rng.int(0, 20), _nonzero(rng, -6, 6), rng.int(2, 5), rng.pick((1, -1))
    b, c = a + s * m, a + s * m + way * s
    return _vol_is(f"A chain goes {_f(str(a))}, {_f(str(b))}, {_f(str(c))}, and each step is the same part of the one before. Where does it end?", (a * (m - way) + s * m * m, m - way), [(c + way * s, 1), (a * (m + way) + s * m * m, m + way), (a + b + c, 3), (c * m + s, m)],
                   f"The steps are {_f(str(s * m))} and {_f(str(way * s))}, so each one is {_f(_frac(way, m))} of the one before.")


def _slv_rest(rng: Rng) -> Made:
    q, s, places = rng.pick((5, 6, 8, 9)), rng.int(1, 9), rng.int(2, 4)
    top, low = {5: (1, 1), 6: (3, 2), 8: (4, 1), 9: (9, 1)}[q]
    n = 10 * s * top // low
    return _decimal_is(f"A slow method leaves {_decimal(q, 1)} of the error at each step. The last step was {_decimal(s, places)} long. About how large is the error that's left?", n, places + 1, [(s * q, places + 1), (10 * s, places), (n * 10, places + 1), (n + 10 * s, places + 1)],
                       _f(f"{FRAC}{{{_decimal(q, 1)}}}{{{_decimal(10 - q, 1)}}} {DOT} {_decimal(s, places)}"))


def _slv_golden(rng: Rng) -> Made:
    b = rng.int(2, 9)
    a = b + rng.int(1, 9)
    return _vol_is(f"You go round and round with {_f(f'x = 1 + {FRAC}{{1}}{{x}}')}, and you're at {_f(_frac(a, b))}. What comes next?", (a + b, a), [(a + b, b), (a, a + b), (b, a), (a + 1, b)], _f(f"1 + {_frac(b, a)}"))


def _slv_deflate(rng: Rng) -> Made:
    r, p, q = _nonzero(rng, -4, 4), _nonzero(rng, -6, 6), _nonzero(rng, -9, 9)
    left = _poly(1, p, q)
    wrong = [_poly(1, -p, q), _poly(1, p, -q), _poly(1, p + r, q), _poly(1, p - r, q), _poly(1, p, q + 1)]
    return _formula_is(f"{_f(_poly(1, p - r, q - r * p, -r * q))} has the zero {_f(str(r))}. Divide by {_f(_bracket(1, -r))}. What's left?", left, wrong, f"The sums in Horner's way are 1, {p}, {q} and 0.")


def _slv_other_zero(rng: Rng) -> Made:
    a, r, s = rng.int(1, 4), _nonzero(rng, -7, 7), _nonzero(rng, -9, 9)
    return _vol_is(f"{_f(_poly(a, -(a * r + s), r * s))} has the zero {_f(str(r))}. What's the other one?", (s, a), [(-s, a), (a, s), (s + r, a), (s, a + 1)], f"What's left after the division is {_f(_poly(a, -s))}.")


def _slv_remainder(rng: Rng) -> Made:
    a, b, c, r = rng.int(1, 5), _nonzero(rng, -9, 9), _nonzero(rng, -9, 9), _nonzero(rng, -4, 4)
    v = a * r * r + b * r + c
    return _vol_is(f"You divide {_f(_poly(a, b, c))} by {_f(_bracket(1, -r))}. What's the remainder?", (v, 1), [(a * r * r - b * r + c, 1), (a * r + b, 1), (c, 1), (v + r, 1)], f"It's the value at {_f(str(r))}.")


def _slv_pivot(rng: Rng) -> Made:
    sizes = rng.shuffled(range(1, 13))[:4]
    column = [v * rng.pick((1, -1)) for v in sizes]
    right = max(column, key=abs)
    column[column.index(right)] = right = -abs(right) if rng.int(0, 2) else abs(right)
    return _formula_is(f"The first column of a system is {', '.join(_f(str(v)) for v in column)}. Which number does partial pivoting take?", str(right), [str(v) for v in column], "It's the one with the largest size, whatever its sign is.")


def _slv_factor(rng: Rng) -> Made:
    a, b = _nonzero(rng, -12, 12), _nonzero(rng, -9, 9)
    return _vol_is(f"The pivot is {_f(str(a))}, and the number below it is {_f(str(b))}. How many times the pivot's row do you take away from the row below?", (b, a), [(a, b), (-b, a), (b, 1), (b, a + 13)], _f(f"{FRAC}{{{b}}}{{{a}}}"))


def _slv_work(rng: Rng) -> Made:
    n, k, t = 100 * rng.int(1, 9), rng.pick((2, 3, 4, 5, 10)), rng.int(1, 9)
    return _rest_is(f"Elimination takes {t} second{'' if t == 1 else 's'} for {n} equations. About how many seconds does it take for {k * n}?", t * k ** 3, [t * k, t * k * k, t + k ** 3, t * k ** 3 + k], f"The work grows with the third power: {_f(f'{k}^3 = {k ** 3}')}")


def _slv_system(rng: Rng) -> tuple[str, tuple]:
    a, b, d, e, c, g = rng.int(3, 9), rng.int(1, 2), rng.int(1, 2), rng.int(3, 9), rng.int(5, 30), rng.int(5, 30)
    return f"{_f(f'{a}x + {_in_front(b)}y = {c}')} and {_f(f'{_in_front(d)}x + {e}y = {g}')}, starting with zeros.", (a, b, c, d, e, g)


def _slv_jacobi(rng: Rng) -> Made:
    said, (a, b, c, _, e, g) = _slv_system(rng)
    return _vol_is(f"Jacobi's method solves {said} What's {_f('x')} after the second round?", (c * e - b * g, a * e), [(c, a), (c * e + b * g, a * e), (c - b * g, a), (c * e - b * g, a * e + 1)], f"After the first round, {_f(f'y = {_frac(g, e)}')}. Put it into the first equation.")


def _slv_seidel(rng: Rng) -> Made:
    said, (a, _, c, d, e, g) = _slv_system(rng)
    return _vol_is(f"The Gauss-Seidel method solves {said} What's {_f('y')} after the first round?", (g * a - d * c, a * e), [(g, e), (g * a + d * c, a * e), (g - d * c, e), (g * a - d * c, a * e + 1)], f"First, {_f(f'x = {_frac(c, a)}')}, and it's used at once.")


def _slv_strong(rng: Rng) -> Made:
    row = lambda r: _f(f"({', '.join(map(str, r))})")  # noqa: E731
    return {"prompt": "In four rows of a system, the first number is the one on the diagonal. Which row passes the test for Jacobi's method?", "right": row(rng.pick(KEPT_ROWS)), "wrong": [row(r) for r in rng.shuffled(LOST_ROWS)[:3]],
            "why": "The size of the number on the diagonal has to be larger than the sizes of all the others together."}


def _slv_tolerance(rng: Rng) -> Made:
    k, n = rng.int(2, 5), rng.int(2, 90) * 10
    return _decimal_is(f"The relative tolerance is {_f(f'10^{{-{k}}}')}, and the solution is near {n}. How short does a step have to be, so that the program stops?", n, k, [(n, k + 1), (n, k - 1), (1, k), (2 * n, k)], _f(f"{n} {DOT} 10^{{-{k}}}"))


def _slv_flat(rng: Rng) -> Made:
    e, places, m = rng.int(1, 9), rng.int(2, 4), rng.pick((2, 3, 4, 5, 20, 30, 50))
    return _decimal_is(f"The value at your guess is {_decimal(e * m, places)}, and the slope there is {m}. About how far are you from the zero?", e, places, [(e * m * m, places), (e * m, places), (e, places + 1), (e, places - 1)], _f(f"{FRAC}{{{_decimal(e * m, places)}}}{{{m}}}"))


def _spot_at(x: int, y: int) -> str:
    return _f(f"({x}, {y})")


def _zero_at(x: int) -> str:
    """The factor that's 0 at x."""
    return "x" if x == 0 else f"(x {_poly_next_number(-x)})"


def _upward(top: int, bottom: int) -> tuple[int, int]:
    return (-top, -bottom) if bottom < 0 else (top, bottom)


def _crv_value(rng: Rng) -> Made:
    a, w, u, d = rng.int(-5, 5), rng.int(2, 6), rng.int(-9, 9), _nonzero(rng, -9, 9)
    k = rng.int(1, w - 1)
    ask = f"A line goes through {_spot_at(a, u)} and {_spot_at(a + w, u + d)}. What's its value at {a + k}?"
    return _vol_is(ask, (u * w + k * d, w), [(u * w - k * d, w), ((u + d) * w - k * d, w), (2 * u + d, 2), (u * w + (k + 1) * d, w)], _f(f"{u} + {_over(k, w)} {DOT} {_held(d)}"))


def _crv_part(rng: Rng) -> Made:
    a, w = rng.int(1, 40), rng.pick((4, 5, 8, 10, 20))
    k = rng.int(1, w - 1)
    return _vol_is(f"How much of the way from {a} to {a + w} is behind you at {a + k}?", (k, w), [(w - k, w), (k, w + 1), (a + k, a + w), (k, w - k)], _f(f"{FRAC}{{{a + k} - {a}}}{{{a + w} - {a}}}"))


def _crv_back(rng: Rng) -> Made:
    a, w, u, d, up = rng.int(0, 9), rng.int(2, 6), rng.int(-9, 9), rng.int(2, 9), rng.pick((1, -1))
    j = rng.int(1, d - 1)
    ask = f"A line goes through {_spot_at(a, u)} and {_spot_at(a + w, u + up * d)}. At which place is its value {u + up * j}?"
    return _vol_is(ask, (a * d + w * j, d), [((a + w) * d - w * j, d), (2 * a + w, 2), (a * d + w * (j + 1), d), (a * w + d * j, w)], f"That's {_f(_over(j, d))} of the way. {_f(f'{a} + {_over(j, d)} {DOT} {w}')}")


def _crv_mix(rng: Rng) -> Made:
    u, d, k = rng.int(10, 20), _nonzero(rng, -9, 9), rng.int(1, 9)
    v = u + d
    ask = f"What's {_f(f'(1 - t) {DOT} {u} + t {DOT} {v}')} for {_f(f't = 0.{k}')}?"
    return _decimal_is(ask, 10 * u + k * d, 1, [(10 * v - k * d, 1), (5 * (u + v), 1), (10 * u + k * v, 1), (10 * u - k * d, 1)], _f(f"{u} + 0.{k} {DOT} {_held(d)}"))


def _three_places(rng: Rng) -> list[int]:
    a = rng.int(-2, 3)
    b = a + rng.int(1, 3)
    return [a, b, b + rng.int(1, 3)]


def _crv_block(rng: Rng) -> Made:
    places, i = _three_places(rng), rng.int(0, 2)
    p = places.pop(i)
    q, r = places
    right = (p - q) * (p - r)
    ask = f"The places are {', '.join(map(str, sorted([p, q, r])))}. Lagrange's block for the place {p} is {_f(_zero_at(q) + _zero_at(r))}, divided by a number. Which number?"
    return _vol_is(ask, (right, 1), [(-right, 1), (2 * p - q - r, 1), (q * r, 1), (right + 1, 1), (right - 1, 1)], f"That's what the product is worth at {p}: {_f(f'{_held(p - q)} {DOT} {_held(p - r)}')}")


def _crv_block_at(rng: Rng) -> Made:
    places, i = _three_places(rng), rng.int(0, 2)
    x = places[2] + rng.int(1, 3)
    p = places.pop(i)
    q, r = places
    top, bottom = (x - q) * (x - r), (p - q) * (p - r)
    ask = f"The places are {', '.join(map(str, sorted([p, q, r])))}. What's Lagrange's block for the place {p} worth at {x}?"
    return _vol_is(ask, _upward(top, bottom), [_upward(-top, bottom), (top, 1), _upward(top, bottom + bottom), _upward(bottom, top), (1, 1)], _f(f"{FRAC}{{{x - q} {DOT} {x - r}}}{{{_held(p - q)} {DOT} {_held(p - r)}}}"))


def _crv_divided(rng: Rng) -> Made:
    a, w, u, d = rng.int(-4, 5), rng.int(2, 6), rng.int(-9, 9), _nonzero(rng, -12, 12)
    ask = f"What's the divided difference of the points {_spot_at(a, u)} and {_spot_at(a + w, u + d)}?"
    return _vol_is(ask, (d, w), [(-d, w), _upward(w, d), (d, 1), (2 * u + d, w), (d, w + 1)], _f(f"{FRAC}{{{u + d} - {_held(u)}}}{{{a + w} - {_held(a)}}}"))


def _crv_second_step(rng: Rng) -> Made:
    a, p, q, s, d = rng.int(-3, 4), rng.int(1, 3), rng.int(1, 3), rng.int(-9, 9), _nonzero(rng, -9, 9)
    ask = f"A table of divided differences has the places {a}, {a + p} and {a + p + q}. The first step has the numbers {s} and {s + d}. Which number is in the second step?"
    return _vol_is(ask, (d, p + q), [(-d, p + q), (d, q), (d, p), (d, 3), (2 * s + d, p + q)], f"{_f(f'{FRAC}{{{s + d} - {_held(s)}}}{{{a + p + q} - {_held(a)}}}')}. Divide by the distance of the outer places.")


def _crv_newton(rng: Rng) -> Made:
    a, w, c, d, k = rng.int(-2, 3), rng.int(1, 3), rng.int(-6, 9), _nonzero(rng, -5, 5), _nonzero(rng, -4, 4)
    b = a + w
    x = b + rng.int(1, 3)
    size = lambda n: _in_front(abs(n))  # noqa: E731
    text = f"{c} {'-' if d < 0 else '+'} {size(d)}{_zero_at(a)} {'-' if k < 0 else '+'} {size(k)}{_zero_at(a)}{_zero_at(b)}"
    one, two = d * (x - a), k * (x - a) * (x - b)
    return _vol_is(f"{_f('p(x) = ' + text)}. What's {_f(f'p({x})')}?", (c + one + two, 1), [(c + one, 1), (c + one - two, 1), (c + one + k * (x - a), 1), (c - one + two, 1), (c + one + two + 1, 1)], _f(f"{c} {_poly_next_number(one)} {_poly_next_number(two)}"))


def _crv_degree(rng: Rng) -> Made:
    n = rng.int(3, 40)
    return _rest_is(f"{n} points have different places. Which degree is always enough for a polynomial through all of them?", n - 1, [n, n + 1, n - 2, 2 * n], "One less than the number of points")


def _crv_neville(rng: Rng) -> Made:
    a, w, s, d = rng.int(-3, 5), rng.int(3, 7), rng.int(-9, 12), _nonzero(rng, -9, 9)
    k = rng.int(1, w - 1)
    ask = f"You're at the place {a + k}. One line starts at {a} and says {s} here. Another line ends at {a + w} and says {s + d} here. What does Neville's mix of the two say?"
    return _vol_is(ask, (s * w + k * d, w), [((s + d) * w - k * d, w), (2 * s + d, 2), (s * w - k * d, w), (2 * s + d, 1)], _f(f"{s} + {_over(k, w)} {DOT} {_held(d)}"))


def _crv_parabola(rng: Rng) -> Made:
    u, v, w, side = rng.int(-5, 9), rng.int(-5, 9), rng.int(-5, 9), rng.int(0, 1)
    w += 2 * v - u == w
    x, right = (3, u - 3 * v + 3 * w) if side else (-1, 3 * u - 3 * v + w)
    line = 2 * w - v if side else 2 * u - v
    ask = f"A parabola goes through {_spot_at(0, u)}, {_spot_at(1, v)} and {_spot_at(2, w)}. What's its value at {x}?"
    return _vol_is(ask, (right, 1), [(line, 1), (2 * line - right, 1), (w if side else u, 1), (right + 1, 1), (right - 1, 1)], f"The steps from place to place are {_f(str(v - u))} and {_f(str(w - v))}. They change by {_f(str(w - 2 * v + u))} each time.")


def _crv_product(rng: Rng) -> Made:
    n, j, a = rng.int(2, 4), rng.int(0, 2), rng.int(0, 6)
    j = min(j, n - 2)
    top = math.prod(abs(2 * j + 1 - 2 * i) for i in range(n))
    ask = f"The places are {', '.join(str(a + i) for i in range(n - 1))} and {a + n - 1}. How large is the product of the distances at {a + j}.5? Leave the sign out."
    return _vol_is(ask, (top, 2 ** n), [(top, 2 ** (n - 1)), (top, 2), (top + 2, 2 ** n), (n, 2), (top, 2 ** (n + 1))], _f(f" {DOT} ".join(_decimal(5 * abs(2 * j + 1 - 2 * i), 1) for i in range(n))))


def _crv_limit(rng: Rng) -> Made:
    n, p, m = rng.int(2, 4), rng.int(1, 9), rng.int(1, 6)
    big, name = math.factorial(n), ("second", "third", "fourth")[n - 2]
    ask = f"A polynomial goes through {n} points of a function. At your place, the product of the distances is 0.{p}, and the {name} derivative is at most {m} in size. What's the limit for the error?"
    return _vol_is(ask, (p * m, 10 * big), [(p * m, 10), (p * m, 10 * n * big), (p * m, 10 * n), (p * m, 10 * (n + 1))], _f(f"{FRAC}{{0.{p} {DOT} {m}}}{{{n}!}}"))


def _crv_table(rng: Rng) -> Made:
    k, m = rng.int(1, 9), rng.int(1, 6)
    ask = f"A table has the step 0.{k}, and the second derivative of its function is at most {m} in size. What's the limit for the error of a line between two neighbors?"
    return _vol_is(ask, (k * k * m, 800), [(k * k * m, 400), (k * k * m, 200), (k * m, 80), (k * k * m, 100)], _f(f"{FRAC}{{0.{k}^2}}{{8}} {DOT} {m}"))


def _crv_step(rng: Rng) -> Made:
    k, m = rng.int(1, 9), rng.int(1, 8)
    room = _decimal(k * k * m * 125, 5)
    ask = f"The second derivative is at most {m} in size. You use lines between the points of a table and allow an error of {room}. What's the largest step?"
    return _decimal_is(ask, k, 1, [(k * k, 2), (2 * k, 1), (k, 2), (5 * k, 2)], _f(f"{FRAC}{{h^2}}{{8}} {DOT} {m} = {room}"))


def _crv_edge(rng: Rng) -> Made:
    n, m, s = rng.int(2, 3), rng.int(1, 9), rng.int(1, 6)
    other, size = 5 - n, _in_front(s)
    ask = f"You stretch the {('two', 'three')[n - 2]} Chebyshev places to the range from {m - 2 * s} to {m + 2 * s}. What's the largest one?"
    why = f"The middle is {m}, and half of the length is {2 * s}. {_f(f'{m} + {2 * s} {DOT} {FRAC}{{{ROOT}{{{n}}}}}{{2}}')}"
    return _formula_is(ask, f"{m} + {size}{ROOT}{{{n}}}", [f"{m} + {size}{ROOT}{{{other}}}", f"{m} + {2 * s}{ROOT}{{{n}}}", f"{m} - {size}{ROOT}{{{n}}}", str(m + 2 * s)], why, f"{m} + {s}*sqrt({n})")


def _crv_smallest(rng: Rng) -> Made:
    n = rng.int(3, 11)
    ask = f"You take the {n} Chebyshev places between {_f('-1')} and {_f('1')}. What's the largest size of the product of the distances?"
    return _vol_is(ask, (1, 2 ** (n - 1)), [(1, 2 ** n), (1, 2 ** (n - 2)), (1, n), (1, 2 * n)], _f(_over(1, f"2^{{{n} - 1}}")))


def _crv_outside(rng: Rng) -> Made:
    n = rng.int(3, 4)
    x = n + rng.int(0, 4)
    right = math.prod(x - i for i in range(n))
    ask = f"The places are {', '.join(str(i) for i in range(n - 1))} and {n - 1}. How large is the product of the distances at {x}?"
    return _rest_is(ask, right, [x ** n, right // x, right * (x + 1), n * x], _f(f" {DOT} ".join(str(x - i) for i in range(n))))


def _crv_forecast(rng: Rng) -> Made:
    what, unit = rng.pick((("A plant is", "cm tall"), ("A pile of snow is", "cm high"), ("A lake is", "cm deeper than usual"), ("A shelf is", "books full")))
    u, d, n = rng.int(3, 30), rng.int(2, 9), rng.int(8, 40)
    ask = f"{what} {u} {unit} in week 1 and {u + d} in week 2. What does the line through these two points say for week {n}?"
    return _rest_is(ask, u + (n - 1) * d, [u + n * d, n * (u + d), u + (n - 2) * d, n * d], f"{_f(f'{u} + {n - 1} {DOT} {d}')}. That's far outside of the points, so don't trust it.")


def _crv_beyond(rng: Rng) -> Made:
    a, n, h = rng.int(0, 5), rng.int(3, 5), rng.int(1, 3)
    end = a + (n - 1) * h
    inside = [a * 10 + rng.int(1, 9), a * 10 + 10 * h + rng.int(1, 9), end * 10 - rng.int(1, 9)]
    right = _decimal(end * 10 + rng.int(1, 9), 1)
    ask = f"You know a curve at the places {', '.join(str(a + i * h) for i in range(n - 1))} and {end}. For which of these places do you need extrapolation?"
    return {"prompt": ask, "right": right, "wrong": _without([_decimal(v, 1) for v in inside], right), "more": [_decimal(a * 10 + 10 * h - 5 + k, 1) for k in range(4)], "why": f"It's beyond the last point, {end}. All others are between known places."}


def _crv_dots(rng: Rng) -> Made:
    widths, ys, i = [rng.int(2, 4) for _ in range(3)], [rng.int(-6, 9) for _ in range(4)], rng.int(0, 2)
    xs = [sum(widths[:k]) for k in range(4)]
    ys[i + 1] += ys[i + 1] == ys[i]
    w, k = widths[i], rng.int(1, widths[i] - 1)
    u, d = ys[i], ys[i + 1] - ys[i]
    ask = f"The points {', '.join(_spot_at(x, y) for x, y in zip(xs[:3], ys))} and {_spot_at(xs[3], ys[3])} are joined by lines. What's the value at {xs[i] + k}?"
    return _vol_is(ask, (u * w + k * d, w), [((u + d) * w - k * d, w), (u, 1), (u + d, 1), (u * w - k * d, w), (sum(ys), 4)], f"It's on the piece from {xs[i]} to {xs[i + 1]}: {_f(f'{u} + {_over(k, w)} {DOT} {_held(d)}')}")


def _crv_finer(rng: Rng) -> Made:
    e, m = rng.int(1, 9), rng.pick((2, 3, 4, 5, 10))
    ask = f"The largest error of a broken line is {_decimal(e * m * m, 4)}. You make the pieces {m} times as short. About how large is the error then?"
    return _decimal_is(ask, e, 4, [(e * m, 4), (e * m * m, 4), (e, 3), (2 * e, 4)], f"It gets {_f(f'{m}^2 = {m * m}')} times smaller.")


def _crv_many(rng: Rng) -> Made:
    m = rng.int(2, 30)
    return _rest_is(f"You want the error of a broken line to be {m * m} times smaller. How many times as many pieces do you need?", m, [m * m, 2 * m, m * m // 2, m + 1], _f(f"{m}^2 = {m * m}"))


def _crv_find(rng: Rng) -> Made:
    size = rng.int(3, 95) * rng.pick((10, 100, 1000))
    n = 0
    while 2 ** n < size:
        n += 1
    return _rest_is(f"A broken line has {size} pieces. A program looks at the middle place and throws half of the pieces away, again and again. How many looks does it need at most to find the right piece?", n, [n - 1, n + 1, size // 2, 2 * n], f"{_f(f'2^{{{n}}} = {2 ** n}')} is the first power of 2 that's at least {size}.")


def _crv_soft(rng: Rng) -> Made:
    m = rng.pick((3, 4, 5, 6, 8, 10))
    k = rng.int(1, m - 1)
    top, cube = 3 * k * k * m - 2 * k ** 3, m ** 3
    where = _frac(k, m)
    ask = f"Something moves gently from 0 to 1 along {_f('s(t) = 3t^2 - 2t^3')}. Where is it at {_f(f't = {where}')}?"
    return _vol_is(ask, (top, cube), [(cube - top, cube), (k * k, m * m), (k ** 3, cube), (3 * k * k, m * m), (k, m)], _f(f"3 {DOT} {_frac(k * k, m * m)} - 2 {DOT} {_frac(k ** 3, cube)}"))


def _crv_slope(rng: Rng) -> Made:
    a, p, q, u, v, w = rng.int(-3, 4), rng.int(1, 3), rng.int(1, 3), rng.int(-6, 9), rng.int(-6, 9), rng.int(-6, 9)
    w += w == u
    ask = f"Guess the slope of a smooth curve at {_spot_at(a + p, v)} from its neighbors {_spot_at(a, u)} and {_spot_at(a + p + q, w)}."
    return _vol_is(ask, (w - u, p + q), [(v - u, p), (w - v, q), (u - w, p + q), (w - u, 1), (w - u, 2)], f"From neighbor to neighbor: {_f(f'{FRAC}{{{w} - {_held(u)}}}{{{a + p + q} - {_held(a)}}}')}")


def _crv_hermite(rng: Rng) -> Made:
    d, m, w, cube = rng.int(-4, 5), rng.int(-4, 5), rng.int(-4, 5), rng.int(0, 1)
    three, two = m + w - 2 * d, 3 * d - 2 * m - w
    right, other = (three, two) if cube else (two, three)
    ask = f"A cubic goes from {_spot_at(0, 0)} to {_spot_at(1, d)}. Its slope is {m} at the start and {w} at the end. Which number stands in front of {_f('x^3' if cube else 'x^2')}?"
    why = _f(f"{m} {_poly_next_number(w)} - 2 {DOT} {_held(d)}" if cube else f"3 {DOT} {_held(d)} - 2 {DOT} {_held(m)} - {_held(w)}")
    return _vol_is(ask, (right, 1), [(other, 1), (-right, 1), (right + 1, 1), (right - 1, 1), (right + 2, 1)], why)


def _crv_unknown(rng: Rng) -> Made:
    n = rng.int(3, 40)
    return _rest_is(f"A cubic spline goes through {n} points. How many numbers do the formulas of all its pieces have together?", 4 * (n - 1), [4 * n, 3 * (n - 1), n - 1, 4 * (n + 1)], f"{n - 1} pieces with 4 numbers each")


def _a_piece(rng: Rng) -> tuple[int, int, int, int, int]:
    return _nonzero(rng, -3, 3), rng.int(-4, 4), rng.int(-5, 5), rng.int(-5, 5), rng.int(1, 2)


def _crv_seam(rng: Rng) -> Made:
    a, b, c, d, x = _a_piece(rng)
    right, bend, value = 3 * a * x * x + 2 * b * x + c, 6 * a * x + 2 * b, a * x ** 3 + b * x * x + c * x + d
    ask = f"A spline has the piece {_f(_poly(a, b, c, d))} from 0 to {x}. With which slope must the next piece start?"
    return _vol_is(ask, (right, 1), [(bend, 1), (value, 1), (right - c, 1), (-right, 1), (right + 1, 1), (right - 1, 1)], f"The slope is {_f(_poly(3 * a, 2 * b, c))}. Put in {x}.")


def _crv_bend(rng: Rng) -> Made:
    a, b, c, d, x = _a_piece(rng)
    right, slope = 6 * a * x + 2 * b, 3 * a * x * x + 2 * b * x + c
    ask = f"A spline has the piece {_f(_poly(a, b, c, d))} from 0 to {x}. Which second derivative must the next piece have at {x}?"
    return _vol_is(ask, (right, 1), [(slope, 1), (3 * a * x + 2 * b, 1), (6 * a * x + b, 1), (-right, 1), (right + 1, 1), (right - 1, 1)], f"The second derivative is {_f(_poly(6 * a, 2 * b))}. Put in {x}.")


def _crv_right_side(rng: Rng) -> Made:
    x, u, v, w = rng.int(0, 6), rng.int(-6, 9), rng.int(-6, 9), rng.int(-6, 9)
    right = 3 * (w - u)
    ask = f"A spline goes through {_spot_at(x, u)}, {_spot_at(x + 1, v)} and {_spot_at(x + 2, w)}, among other points. The equation for its slopes there starts with {_f(f'm_{x} + 4m_{x + 1} + m_{x + 2}')}. What's on the right side?"
    return _vol_is(ask, (right, 1), [(w - u, 1), (3 * (w - 2 * v + u), 1), (-right, 1), (3 * (w - v), 1), (right + 3, 1), (right - 3, 1)], _f(f"3 {DOT} ({v - u} {_poly_next_number(w - v)})"))


def _crv_clamped(rng: Rng) -> Made:
    u, v, w, m, n = rng.int(-4, 6), rng.int(-4, 6), rng.int(-4, 6), rng.int(-3, 4), rng.int(-3, 4)
    top = 3 * (w - u) - m - n
    ask = f"A spline goes through {_spot_at(0, u)}, {_spot_at(1, v)} and {_spot_at(2, w)}. Its slope is {m} at the start and {n} at the end. What's its slope in the middle?"
    return _vol_is(ask, (top, 4), [(w - u, 2), (3 * (w - u), 4), (top, 2), (3 * (w - u) + m + n, 4), (m + n, 2), (-1, 1)], _f(f"{m} + 4m_1 {_poly_next_number(n)} = 3 {DOT} ({v - u} {_poly_next_number(w - v)})"))


def _crv_hill(rng: Rng) -> Made:
    x, y, h, up = rng.int(-5, 6), rng.int(-5, 6), rng.int(1, 12), rng.pick((1, -1))
    ask = f"A natural spline goes through {_spot_at(x, y)}, {_spot_at(x + 1, y + up * h)} and {_spot_at(x + 2, y)}. What's its slope at the start?"
    return _vol_is(ask, (3 * up * h, 2), [(up * h, 1), (3 * up * h, 1), (2 * up * h, 1), (-3 * up * h, 2), (up * h, 2)], f"In the middle, the slope is 0. So {_f(f'2m_0 + 0 = 3 {DOT} {_held(up * h)}')}.")


def _crv_half(rng: Rng) -> Made:
    xs, ys = [rng.int(-3, 9) for _ in range(3)], [rng.int(-6, 9) for _ in range(3)]
    p, q, r = ys
    ask = f"A Bézier curve has the points {_spot_at(xs[0], p)}, {_spot_at(xs[1], q)} and {_spot_at(xs[2], r)}. What's its height at {_f(f't = {FRAC}{{1}}{{2}}')}?"
    return _vol_is(ask, (p + 2 * q + r, 4), [(q, 1), (p + q + r, 3), (p + r, 2), (p + q, 2), (p + 2 * q + r, 2), (-1, 1)], _f(f"{FRAC}{{1}}{{4}} {DOT} {_held(p)} + {FRAC}{{1}}{{2}} {DOT} {_held(q)} + {FRAC}{{1}}{{4}} {DOT} {_held(r)}"))


def _crv_four(rng: Rng) -> Made:
    xs, ys = [rng.int(-3, 9) for _ in range(4)], [rng.int(-6, 9) for _ in range(4)]
    p, q, r, s = ys
    points = ", ".join(_spot_at(x, y) for x, y in zip(xs[:3], ys))
    ask = f"A Bézier curve has the points {points} and {_spot_at(xs[3], s)}. What's its height at {_f(f't = {FRAC}{{1}}{{2}}')}?"
    return _vol_is(ask, (p + 3 * q + 3 * r + s, 8), [(p + q + r + s, 4), (q + r, 2), (p + 2 * q + 2 * r + s, 6), (p + s, 2), (p + 3 * q + 3 * r + s, 4), (-1, 1)], _f(f"{FRAC}{{{p} + 3 {DOT} {_held(q)} + 3 {DOT} {_held(r)} + {_held(s)}}}{{8}}"))


def _crv_weight(rng: Rng) -> Made:
    m, i = rng.int(2, 9), rng.int(0, 2)
    k = rng.int(1, m - 1)
    tops = ((m - k) ** 2, 2 * k * (m - k), k * k)
    ask = f"A Bézier curve has three points. How large is the weight of the {('first', 'second', 'third')[i]} one at {_f(f't = {_frac(k, m)}')}?"
    return _vol_is(ask, (tops[i], m * m), [(tops[(i + 1) % 3], m * m), (tops[(i + 2) % 3], m * m), (k, m), (k * (m - k), m * m), (1, 3)], f"The weights are {_f('(1 - t)^2')}, {_f('2(1 - t)t')} and {_f('t^2')}.")


def _crv_start(rng: Rng) -> Made:
    a, w, u, d, end = rng.int(-4, 5), rng.int(1, 5), rng.int(-6, 7), _nonzero(rng, -9, 9), rng.int(0, 1)
    far, high = a + w + rng.int(1, 4), rng.int(-6, 9)
    points = [(a, u), (a + w, u + d)]
    points = [(a - rng.int(1, 4), high), *points] if end else [*points, (far, high)]
    ask = f"A Bézier curve has the points {', '.join(_spot_at(*p) for p in points[:2])} and {_spot_at(*points[2])}. What's its slope at the {'end' if end else 'start'}?"
    first, last = points[0], points[2]
    why = f"It {'arrives from' if end else 'starts toward'} {_spot_at(*points[1])}."
    return _vol_is(ask, (d, w), [(-d, w), _upward(w, d), (last[1] - first[1], last[0] - first[0]), (d, 1), (d, w + 1)], why)


def _crv_cast(rng: Rng) -> Made:
    a, b, p, d, m = rng.int(-5, 9), rng.int(-5, 9), rng.int(-6, 9), _nonzero(rng, -9, 9), rng.int(2, 5)
    ask = f"De Casteljau's algorithm goes {_f(_over(1, m))} of the way from {_spot_at(a, p)} to {_spot_at(b, p + d)}. How high is the new point?"
    return _vol_is(ask, (p * m + d, m), [(p * m - d, m), ((p + d) * m - d, m), (d, m), (p + d, m), (2 * p + d, 2)], _f(f"{p} + {_over(1, m)} {DOT} {_held(d)}"))


def _crv_joint(rng: Rng) -> Made:
    a, b, c, d = rng.int(-5, 9), rng.int(-5, 9), rng.int(-5, 9), rng.int(-5, 9)
    d += d == b
    ask = f"Two Bézier curves meet at {_spot_at(c, d)} without a corner. The last pulling point of the first one is {_spot_at(a, b)}. The next pulling point is just as far away on the other side. How high is it?"
    return _vol_is(ask, (2 * d - b, 1), [(b, 1), (2 * c - a, 1), (d - b, 1), (2 * b - d, 1), (d + b, 1), (2 * d - b + 1, 1)], _f(f"{d} + ({d} - {_held(b)})"))


def _crv_mixes(rng: Rng) -> Made:
    n = rng.int(3, 20)
    right = n * (n - 1) // 2
    return _rest_is(f"A Bézier curve has {n} points. How many times does de Casteljau's algorithm have to mix two points to find one point of the curve?", right, [n * (n + 1) // 2, n - 1, n * n, right + n - 1], f"{_f(f'{n - 1} + {n - 2}')} and so on, down to 1")


def _crv_hide(rng: Rng) -> Made:
    x, u, d, g, i = rng.int(0, 5), rng.int(-5, 9), rng.int(-5, 5), _nonzero(rng, -6, 6), rng.int(0, 2)
    ys = [u, u + d, u + 2 * d]
    ys[i] += g
    said, points = u + i * d, [_spot_at(x + k, y) for k, y in enumerate(ys)]
    ask = f"The points are {points[0]}, {points[1]} and {points[2]}. Hide the {('first', 'middle', 'last')[i]} one, and guess it with the line through the other two. What's the square of the gap?"
    return _rest_is(ask, g * g, [abs(g), 2 * abs(g), (abs(g) + 1) ** 2, g * g + abs(g)], f"The line says {_f(str(said))}, and the point says {_f(str(ys[i]))}.")


def _crv_choose(rng: Rng) -> Made:
    best = rng.int(0, 3)
    known = [rng.int(60, 90), rng.int(30, 50), rng.int(10, 25), rng.int(1, 8)]
    low = known[best] + rng.int(1, 9)
    unseen = [max(low, known[k]) + rng.int(3, 40) if k != best else low for k in range(4)]
    line = lambda vs: f"{vs[0]}, {vs[1]}, {vs[2]} and {vs[3]}"  # noqa: E731
    ask = f"You fit polynomials of the degrees 0, 1, 2 and 3 to noisy points. The squares of the gaps add up to {line(known)}. With one point hidden each time, they add up to {line(unseen)}. Which degree do you choose?"
    return _rest_is(ask, best, [k for k in range(4) if k != best], "Only the hidden points tell you the truth. The first four numbers always get smaller.")


CURVE_NAMES = ("A broken line", "A cubic spline", "Hermite pieces", "A Bézier curve", "A best fit", "Chebyshev's places")
CURVE_JOBS = (
    ("A tax table has {n} fixed amounts, and between them, the tax grows evenly.", 0), ("You need a quick value between two of {n} lines in a table, and corners don't matter.", 0),
    ("A machine cuts a part along {n} exact points, and the way has to be smooth, without a sudden change of the bending.", 1), ("You have {n} exact values of a smooth curve at fixed places and want a smooth picture.", 1),
    ("A ship has sent its position and its speed {n} times.", 2), ("A camera has to be at {n} places, and you know its speed at each of them.", 2),
    ("A designer draws a letter in size {n} and pulls at it until it looks right.", 3), ("An artist wants a round shape with {n} handles to pull at.", 3),
    ("{n} people told you their age and their income.", 4), ("You've measured the same spring {n} times with a shaky hand.", 4),
    ("A slow function has to be stored as one polynomial. You may work it out at {n} places of your choice.", 5), ("You want one polynomial of degree {n} for a smooth function, with a small error up to both edges, and you choose where to look.", 5))


def _crv_which(rng: Rng) -> Made:
    text, i = rng.pick(CURVE_JOBS)
    others = [name for k, name in enumerate(CURVE_NAMES) if k != i]
    start = rng.int(0, 4)
    why = ("Straight pieces are enough here, and they never swing.", "It goes through all points, and its slope and its bending don't jump.", "They fit a value and a slope at each point.",
           "Its points pull, and you see at once what they do.", "Noisy points aren't there to be hit exactly.", "They keep the error small at the edges, too.")[i]
    return {"prompt": f"{text.replace('{n}', str(rng.int(8, 40)))} What do you take?", "right": CURVE_NAMES[i], "wrong": [others[(start + k) % 5] for k in range(3)], "why": why}


#: Triangles with whole sides a < b, and an angle between them of 60° or 120°: a, b and the side across.
SIXTY = ((3, 8, 7), (5, 8, 7), (7, 15, 13), (8, 15, 13), (5, 21, 19), (16, 21, 19))
WIDE = ((3, 5, 7), (7, 8, 13), (5, 16, 19), (11, 24, 31), (7, 33, 37), (9, 15, 21))
#: Parallelograms with whole diagonals: the sides, then the diagonals.
FRAMES = ((4, 7, 7, 9), (6, 7, 7, 11), (6, 13, 11, 17), (7, 9, 8, 14), (7, 11, 12, 14), (8, 9, 11, 13), (8, 11, 9, 17), (9, 13, 10, 20), (10, 11, 9, 19), (11, 13, 16, 18), (11, 17, 12, 26))
#: Triangles with whole sides and a whole area.
HERONIAN = ((5, 5, 6, 12), (5, 5, 8, 12), (4, 13, 15, 24), (9, 10, 17, 36), (7, 15, 20, 42), (10, 13, 13, 60), (13, 13, 24, 60), (6, 25, 29, 60), (11, 13, 20, 66), (13, 14, 15, 84), (10, 17, 21, 84), (12, 17, 25, 90), (13, 20, 21, 126))
#: Twice the sine of an angle is the root of this number.
SINE_ROOTS = {30: 1, 45: 2, 60: 3, 90: 4, 120: 3, 135: 2, 150: 1}


def _with_root(ask: str, k: int, root: int, wrong: list[tuple[int, int]], why: str) -> Made:
    """A question whose answer is a number times a root. Roots of 1 and 4 are written as numbers."""
    def short(n: int, r: int) -> tuple[int, int]:
        return (n, 1) if r == 1 else (2 * n, 1) if r == 4 else (n, r)

    def tex(n: int, r: int) -> str:
        return str(n) if r == 1 else f"{_in_front(n)}{ROOT}{{{r}}}"

    right = short(k, root)
    near = [short(*w) for w in (*wrong, (k + 1, root), (k + 2, root), (k + 3, root), (k + 4, root))]
    return {"prompt": f"{ask} Give the exact value.", "right": _f(tex(*right)), "accept": [str(right[0]) if right[1] == 1 else f"{_in_front(right[0])}sqrt({right[1]})"], "match": "math", "form": "simplest",
            "wrong": [_f(tex(*w)) for w in near[:len(wrong)] if w != right], "more": [_f(tex(*w)) for w in near[len(wrong):]], "why": why}


def _legs(rng: Rng) -> tuple[int, int, int, bool]:
    """Two sides, the side across, and whether the angle between them is 120° instead of 60°."""
    wide, k = rng.int(0, 1) == 1, rng.int(1, 3)
    a, b, c = rng.pick(WIDE if wide else SIXTY)
    a, b = (b, a) if rng.int(0, 1) else (a, b)
    return a * k, b * k, c * k, wide


def _tri_sines(rng: Rng) -> Made:
    first, second = rng.pick(((30, 45), (30, 60), (30, 90), (30, 120), (30, 135), (45, 30), (45, 60), (45, 90), (45, 120), (60, 30), (60, 45), (60, 90), (120, 30), (120, 45), (135, 30), (90, 45), (90, 60)))
    p, q, m = SINE_ROOTS[first], SINE_ROOTS[second], rng.int(1, 6)
    given = p * m  # b = given * sqrt(q/p) = m * sqrt(p*q)
    k, root = {1: (1, 1), 2: (1, 2), 3: (1, 3), 4: (1, 4), 6: (1, 6), 8: (2, 2), 9: (3, 1), 12: (2, 3)}[p * q]
    return _with_root(f"In a triangle, a = {given}, A = {first}° and B = {second}°. How long is b?", m * k, root, [(given, q), (m, q if q != 4 else 3), (given, 1), (2 * m * k, root)],
                      f"By the law of sines, it's {_f(f'{FRAC}{{{given}{chr(92)}sin {second}^{chr(92)}circ}}{{{chr(92)}sin {first}^{chr(92)}circ}}')}.")


def _tri_sine_of(rng: Rng) -> Made:
    d = rng.int(3, 9)
    n, a, b = rng.int(1, d - 1), rng.int(4, 15), rng.int(2, 12)
    a = max(a, b + 1)
    return _fraction_answer(f"In a triangle, a = {a} and b = {b}. What is {_f(f'{chr(92)}sin B')}?", f"\\sin A = {_frac(n, d)}", n * b, d * a, [(n * a, d * b), (n, d), (b, a), (n * b, d * (a + b))],
                            f"The sines go with the sides: {_f(f'{chr(92)}sin B = {_over(b, a)} {DOT} {_frac(n, d)}')}.")


def _tri_count(rng: Rng) -> Made:
    h, which = rng.int(3, 12), rng.int(0, 4)
    b = 2 * h
    a = (rng.int(1, h - 1), h, rng.int(h + 1, b - 1), rng.int(b, b + 9), rng.int(b, b + 9))[which]
    angle = 150 if which == 4 else 30
    a += which == 4
    count = (0, 1, 2, 1, 1)[which]
    why = (f"The height is {_f(f'{b}{chr(92)}sin 30^{chr(92)}circ = {h}')}, and {a} is too short to reach the third side.", f"The height is {_f(f'{b}{chr(92)}sin 30^{chr(92)}circ = {h}')}, so the side just reaches, at a right angle.",
           f"The height is {_f(f'{b}{chr(92)}sin 30^{chr(92)}circ = {h}')}. {a} is between the height and {b}, so there are two places.", "The side across from the angle isn't the shorter one, so there's only one place.",
           "Across from an obtuse angle is the longest side, and that fits here.")[which]
    return {"prompt": f"How many different triangles have a = {a}, b = {b} and A = {angle}°?", "right": _f(str(count)), "accept": [str(count)], "match": "math", "wrong": [_f(str(n)) for n in (0, 1, 2, 3) if n != count], "why": why}


def _tri_across(rng: Rng) -> Made:
    a, b, c, wide = _legs(rng)
    middle = a * b
    return _length(f"In a triangle, a = {a}, b = {b} and C = {120 if wide else 60}°. How long is c?", c, [w for w in (a + b, max(a, b), abs(a - b), c + 1) if w != c],
                   f"By the law of cosines, {_f(f'{a}^2 + {b}^2 {chr(43) if wide else chr(45)} {middle} = {c * c}')}. The cosine is {_f(_frac(-1 if wide else 1, 2))}.")


def _tri_angle(rng: Rng) -> Made:
    a, b, c, wide = _legs(rng)
    right = 120 if wide else 60
    return _degrees(f"In a triangle, a = {a}, b = {b} and c = {c}. How large is C?", right, [w for w in (30, 45, 60, 90, 120, 150) if w != right],
                    f"{_f(f'{chr(92)}cos C = {FRAC}{{{a}^2 + {b}^2 - {c}^2}}{{2 {DOT} {a} {DOT} {b}}} = {_frac(-1 if wide else 1, 2)}')}")


def _tri_cosine(rng: Rng) -> Made:
    a, b = rng.int(2, 9), rng.int(2, 9)
    c = rng.int(abs(a - b) + 1, a + b - 1)
    n, d = a * a + b * b - c * c, 2 * a * b
    return _fraction_answer("What is the cosine of C?", f"a = {a}, b = {b}, c = {c}", n, d, [(-n, d), (n, a * b), (a * a + c * c - b * b, 2 * a * c), (b * b + c * c - a * a, 2 * b * c)],
                            f"The law of cosines, turned around: {_f(f'{FRAC}{{{a}^2 + {b}^2 - {c}^2}}{{2 {DOT} {a} {DOT} {b}}}')}. The side across from C is subtracted.")


def _tri_area(rng: Rng) -> Made:
    angle, m, n = rng.pick((30, 45, 60, 90, 120, 135, 150)), rng.int(1, 6), rng.int(3, 12)
    a, b, root = 4 * m, n, SINE_ROOTS[angle]
    a, b = (b, a) if rng.int(0, 1) else (a, b)
    return _with_root(f"In a triangle, a = {a}, b = {b} and C = {angle}°. How large is its area?", m * n, root, [(2 * m * n, root), (m * n, {1: 3, 2: 3, 3: 1, 4: 3}[root]), (2 * m * n, 4), (4 * m * n, root)],
                      f"Half the product of the two sides, times the sine of the angle between them: {_f(f'{_frac(1, 2)} {DOT} {a} {DOT} {b} {DOT} {chr(92)}sin {angle}^{chr(92)}circ')}.")


def _tri_heron(rng: Rng) -> Made:
    a, b, c, area = rng.pick(HERONIAN)
    k = rng.int(1, 2)
    a, b, c, area = a * k, b * k, c * k, area * k * k
    s = (a + b + c) // 2
    return _length(f"A triangle has the sides {a}, {b} and {c}. How large is its area?", area, [w for w in (a * b // 2, 2 * area, a + b + c, b * c // 2) if w != area],
                   f"Half of the perimeter is {s}. Heron's formula gives {_f(f'{ROOT}{{{s} {DOT} {s - a} {DOT} {s - b} {DOT} {s - c}}} = {area}')}.")


def _tri_circle(rng: Rng) -> Made:
    angle, r, back = rng.pick((30, 45, 60, 90, 120, 135, 150)), rng.int(2, 15), rng.int(0, 1)
    root = SINE_ROOTS[angle]
    if back and root in (1, 4):
        side = r if root == 1 else 2 * r
        return _length(f"A side of a triangle is {side} long, and the angle across from it is {angle}°. How large is the radius of the circle through the corners?", r, [w for w in (2 * r, side, 4 * r, r + 1) if w != r],
                       f"The side divided by the sine of its angle is the diameter, {2 * r}.")
    return _with_root(f"The circle through the corners of a triangle has the radius {r}. One angle is {angle}°. How long is the side across from it?", r, root, [(2 * r, root), (r, {1: 2, 2: 3, 3: 2, 4: 3}[root]), (r, 1), (r, 4)],
                      f"It's the diameter times the sine: {_f(f'{2 * r}{chr(92)}sin {angle}^{chr(92)}circ')}.")


def _bearing(d: int) -> str:
    return f"{d % 360:03d}°"


def _tri_bearing(rng: Rng) -> Made:
    first, turn = 5 * rng.int(0, 71), 5 * rng.int(3, 33)
    if rng.int(0, 1):
        back = (first + 180) % 360
        return _degrees(f"A ship leaves the harbor on a bearing of {_bearing(first)}. Which bearing leads straight back?", back, [w for w in ((360 - first) % 360, (first + 90) % 360, first, (first + 270) % 360) if w != back],
                        f"Back is half a turn further, {_f(f'{first} {chr(43) if first < 180 else chr(45)} 180 = {back}')}.")
    return _degrees(f"A ship changes its bearing from {_bearing(first)} to {_bearing(first + turn)}. How large is the angle in the triangle at the turning point?", 180 - turn, [w for w in (turn, 360 - turn, 180 + turn, abs(90 - turn)) if w != 180 - turn],
                    f"The ship turns by {turn}°. Straight on would be 180°, so the angle is {_f(f'180 - {turn} = {180 - turn}')} degrees.")


def _tri_course(rng: Rng) -> Made:
    a, b, c, wide = _legs(rng)
    first, turn = 10 * rng.int(0, 35), 60 if wide else 120
    return _length(f"A ship sails {a} km on a bearing of {_bearing(first)}, and then {b} km on a bearing of {_bearing(first + turn)}. How many kilometers is it from the start?", c, [w for w in (a + b, max(a, b), abs(a - b), c + 1) if w != c],
                   f"It turns by {turn}°, so the angle in the triangle is {180 - turn}°. By the law of cosines, {_f(f'{a}^2 + {b}^2 {chr(43) if wide else chr(45)} {a * b} = {c * c}')}.")


def _tri_frame(rng: Rng) -> Made:
    (a, b, e, f), k = rng.pick(FRAMES), rng.int(1, 3)
    if rng.int(0, 1):
        e, f = f, e
    a, b, e, f = a * k, b * k, e * k, f * k
    return _length(f"A parallelogram has the sides {a} and {b}, and one diagonal is {e} long. How long is the other one?", f, [w for w in (e, a + b, abs(b - a), 2 * a, f + 1) if w != f],
                   f"The squares of both diagonals together are {_f(f'2({a}^2 + {b}^2) = {2 * (a * a + b * b)}')}. Take away {_f(f'{e}^2 = {e * e}')}, and {f * f} is left.")


def _angle_letter(rng: Rng) -> Made:
    x, a, b = rng.int(10, 25), rng.int(2, 4), rng.int(2, 20)
    if rng.int(0, 1):
        c = 180 - (a + 1) * x - b
        return _x_is("Two angles make a straight line. Their sizes in degrees are in this equation. Solve for x.",
                     f"({_poly(1, c)}) + ({_poly(a, b)}) = 180", x, 1, [(180, a + 1), (90 - b - c, a + 1), (x + b, 1)],
                     f"Add like terms: {_f(f'{_poly(a + 1, b + c)} = 180')}. {_undo(b + c)} both sides: {_f(f'{_poly(a + 1, 0)} = {180 - b - c}')}. "
                     f"Then divide by {_f(str(a + 1))}: {_f(f'x = {x}')}.")
    d = a + rng.int(1, 4)
    c = b - (d - a) * x
    return _x_is("Two lines cross, and these are the sizes of two opposite angles, in degrees. Solve for x.",
                 f"{_poly(a, b)} = {_poly(d, c)}", x, 1, [(180 - b - c, a + d), (b + c, d - a), (x + b, 1)],
                 f"Opposite angles are equal. Subtract {_f(_poly(a, 0))} from both sides: {_f(f'{b} = {_poly(d - a, c)}')}. "
                 f"{_undo(c)} both sides: {_f(f'{b - c} = {_poly(d - a, 0)}')}. So {_f(f'x = {x}')}.")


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
    "order-ops": Kind("arithmetic", "Order of operations", "entry", _order_ops),
    "negatives": Kind("arithmetic", "Negative numbers", "entry", _negatives),
    "percent-of": Kind("arithmetic", "Percentages", "entry", _percent_of),
    "percent-change": Kind("arithmetic", "Percentages", "intermediate", _percent_change),
    "fraction-add": Kind("arithmetic", "Fractions", "intermediate", _fraction_add),
    "fraction-times": Kind("arithmetic", "Fractions", "intermediate", _fraction_times),
    "signed-power": Kind("arithmetic", "Powers", "intermediate", _signed_power),
    "power-rules": Kind("arithmetic", "Powers", "advanced", _power_rules),
    "eq-one": Kind("equations", "One and two steps", "entry", _eq_one),
    "eq-two": Kind("equations", "One and two steps", "entry", _eq_two),
    "eq-paren": Kind("equations", "Parentheses and fractions", "intermediate", _eq_paren),
    "eq-fraction": Kind("equations", "Parentheses and fractions", "intermediate", _eq_fraction),
    "eq-both": Kind("equations", "Letters on both sides", "intermediate", _eq_both),
    "eq-ratio": Kind("equations", "Letters on both sides", "advanced", _eq_ratio),
    "inequality": Kind("equations", "Inequalities", "advanced", _inequality),
    "system": Kind("equations", "Two equations", "expert", _system),
    "expand-two": Kind("quadratics", "Multiplying out", "entry", _expand_two),
    "factor-common": Kind("quadratics", "Factoring", "entry", _factor_common),
    "factor-quad": Kind("quadratics", "Factoring", "intermediate", _factor_quad),
    "factor-squares": Kind("quadratics", "Factoring", "intermediate", _factor_squares),
    "quad-factor": Kind("quadratics", "Quadratic equations", "intermediate", _quad_factor),
    "quad-square": Kind("quadratics", "Quadratic equations", "intermediate", _quad_square),
    "quad-lead": Kind("quadratics", "Quadratic equations", "advanced", _quad_lead),
    "quad-formula": Kind("quadratics", "Quadratic equations", "expert", _quad_formula),
    "angle-pair": Kind("angles", "Angles that add up", "entry", _angle_pair),
    "angle-around": Kind("angles", "Angles that add up", "intermediate", _angle_around),
    "angle-crossing": Kind("angles", "Lines that cross", "entry", _angle_crossing),
    "angle-parallel": Kind("angles", "Parallel lines", "intermediate", _angle_parallel),
    "angle-triangle": Kind("angles", "Triangles", "entry", _angle_triangle),
    "angle-isosceles": Kind("angles", "Triangles", "intermediate", _angle_isosceles),
    "angle-outside": Kind("angles", "Triangles", "advanced", _angle_outside),
    "angle-polygon": Kind("angles", "Polygons", "advanced", _angle_polygon),
    "right-hypotenuse": Kind("right-triangles", "Pythagoras", "entry", _right_hypotenuse),
    "right-leg": Kind("right-triangles", "Pythagoras", "entry", _right_leg),
    "right-distance": Kind("right-triangles", "Distances", "intermediate", _right_distance),
    "right-altitude": Kind("right-triangles", "The altitude", "advanced", _right_altitude),
    "right-special": Kind("right-triangles", "Special triangles", "intermediate", _right_special),
    "right-ratio": Kind("right-triangles", "Sine, cosine and tangent", "intermediate", _right_ratio),
    "circle-chord": Kind("circles", "Chords", "intermediate", _circle_chord),
    "circle-tangent": Kind("circles", "Tangents", "intermediate", _circle_tangent),
    "circle-inscribed": Kind("circles", "Angles on a circle", "entry", _circle_inscribed),
    "circle-four": Kind("circles", "Angles on a circle", "entry", _circle_four),
    "circle-cross": Kind("circles", "Lines that cross", "advanced", _circle_cross),
    "circle-products": Kind("circles", "Lines that cross", "advanced", _circle_products),
    "circle-arc": Kind("circles", "Lengths with pi", "intermediate", _circle_arc),
    "area-triangle": Kind("area", "Triangles", "entry", _area_triangle),
    "area-trapezoid": Kind("area", "Four sides", "intermediate", _area_trapezoid),
    "area-diagonals": Kind("area", "Four sides", "intermediate", _area_diagonals),
    "area-circle": Kind("area", "Circles", "entry", _area_circle),
    "area-sector": Kind("area", "Circles", "intermediate", _area_sector),
    "solid-box": Kind("area", "Solids", "entry", _solid_box),
    "solid-round": Kind("area", "Solids", "intermediate", _solid_round),
    "solid-sphere": Kind("area", "Solids", "advanced", _solid_sphere),
    "grid-midpoint": Kind("coordinates", "Points on a grid", "entry", _grid_midpoint),
    "grid-slope": Kind("coordinates", "Points on a grid", "entry", _grid_slope),
    "grid-circle": Kind("coordinates", "Points on a grid", "intermediate", _grid_circle),
    "move-slide": Kind("coordinates", "Slides", "entry", _move_slide),
    "move-mirror": Kind("coordinates", "Reflections", "entry", _move_mirror),
    "move-turn": Kind("coordinates", "Turns", "intermediate", _move_turn),
    "move-scale": Kind("coordinates", "Larger and smaller", "entry", _move_scale),
    "fn-value": Kind("functions", "Values", "entry", _fn_value),
    "fn-solve": Kind("functions", "Values", "entry", _fn_solve),
    "fn-domain": Kind("functions", "Domain and range", "intermediate", _fn_domain),
    "fn-range": Kind("functions", "Domain and range", "intermediate", _fn_range),
    "fn-slide": Kind("functions", "Moving graphs", "intermediate", _fn_slide),
    "fn-chain": Kind("functions", "One after another", "entry", _fn_chain),
    "fn-rate": Kind("functions", "Average rate of change", "entry", _fn_rate),
    "fn-inverse": Kind("functions", "Inverse functions", "intermediate", _fn_inverse),
    "cx-sum": Kind("complex", "Adding and subtracting", "entry", _cx_sum),
    "cx-product": Kind("complex", "Multiplying", "entry", _cx_product),
    "cx-power": Kind("complex", "Powers of i", "entry", _cx_power),
    "cx-over": Kind("complex", "Dividing", "intermediate", _cx_over),
    "cx-solve": Kind("complex", "Quadratic equations", "intermediate", _cx_solve),
    "cx-size": Kind("complex", "The complex plane", "entry", _cx_size),
    "cx-turn": Kind("complex", "The complex plane", "intermediate", _cx_turn),
    "zf-remainder": Kind("rational", "Dividing", "entry", _zf_remainder),
    "zf-others": Kind("rational", "Finding zeros", "intermediate", _zf_others),
    "zf-sign": Kind("rational", "Inequalities", "intermediate", _zf_sign),
    "zf-add": Kind("rational", "Adding fractions", "intermediate", _zf_add),
    "zf-solve": Kind("rational", "Equations with fractions", "intermediate", _zf_solve),
    "zf-level": Kind("rational", "Asymptotes", "entry", _zf_level),
    "zf-break": Kind("rational", "Asymptotes", "intermediate", _zf_break),
    "zf-root": Kind("rational", "Equations with roots", "intermediate", _zf_root),
    "lg-value": Kind("logarithms", "Values", "entry", _lg_value),
    "lg-rule": Kind("logarithms", "Rules", "intermediate", _lg_rule),
    "lg-undo": Kind("logarithms", "Equations with logarithms", "entry", _lg_undo),
    "lg-exponent": Kind("logarithms", "Equations with x in the exponent", "intermediate", _lg_exponent),
    "lg-two": Kind("logarithms", "Equations with logarithms", "advanced", _lg_two),
    "lg-domain": Kind("logarithms", "Graphs", "entry", _lg_domain),
    "lg-level": Kind("logarithms", "Graphs", "entry", _lg_level),
    "lg-steps": Kind("logarithms", "Growth", "entry", _lg_steps),
    "sq-next": Kind("sequences", "Rules", "entry", _sq_next),
    "sq-place": Kind("sequences", "Terms", "entry", _sq_place),
    "sq-rule": Kind("sequences", "Rules", "intermediate", _sq_rule),
    "sq-power": Kind("sequences", "Terms", "intermediate", _sq_power),
    "sq-recursive": Kind("sequences", "Terms", "entry", _sq_recursive),
    "sq-sigma": Kind("sequences", "Sums", "entry", _sq_sigma),
    "sq-ends": Kind("sequences", "Sums", "intermediate", _sq_ends),
    "sq-factor": Kind("sequences", "Sums", "advanced", _sq_factor),
    "sq-endless": Kind("sequences", "Sums", "advanced", _sq_endless),
    "sq-choose": Kind("sequences", "Pascal's triangle", "intermediate", _sq_choose),
    "uc-value": Kind("unit-circle", "Exact values", "entry", _uc_value),
    "uc-tangent": Kind("unit-circle", "Exact values", "intermediate", _uc_tangent),
    "uc-radians": Kind("unit-circle", "Radians", "entry", _uc_radians),
    "uc-degrees": Kind("unit-circle", "Radians", "entry", _uc_degrees),
    "uc-coterminal": Kind("unit-circle", "Angles that turn", "entry", _uc_coterminal),
    "uc-reference": Kind("unit-circle", "Angles that turn", "entry", _uc_reference),
    "uc-arc": Kind("unit-circle", "Arcs and sectors", "intermediate", _uc_arc),
    "uc-sector": Kind("unit-circle", "Arcs and sectors", "intermediate", _uc_sector),
    "uc-other": Kind("unit-circle", "One gives the others", "intermediate", _uc_other),
    "uc-back": Kind("unit-circle", "Exact values", "advanced", _uc_back),
    "wv-height": Kind("waves", "Heights", "entry", _wv_height),
    "wv-middle": Kind("waves", "Heights", "entry", _wv_middle),
    "wv-period": Kind("waves", "Length", "entry", _wv_period),
    "wv-factor": Kind("waves", "Length", "intermediate", _wv_factor),
    "wv-shift": Kind("waves", "Shift", "intermediate", _wv_shift),
    "wv-tangent": Kind("waves", "The tangent", "intermediate", _wv_tangent),
    "wv-value": Kind("waves", "Formulas", "intermediate", _wv_value),
    "wv-read": Kind("waves", "Formulas", "advanced", _wv_read),
    "wv-sum": Kind("waves", "Sums and tones", "advanced", _wv_sum),
    "wv-tone": Kind("waves", "Sums and tones", "entry", _wv_tone),
    "id-shorten": Kind("identities", "Short forms", "entry", _id_shorten),
    "id-value": Kind("identities", "Sums of angles", "entry", _id_value),
    "id-join": Kind("identities", "Sums of angles", "intermediate", _id_join),
    "id-tangent": Kind("identities", "Sums of angles", "intermediate", _id_tangent),
    "id-double": Kind("identities", "Double angles", "entry", _id_double),
    "id-double-sine": Kind("identities", "Double angles", "intermediate", _id_double_sine),
    "id-one": Kind("identities", "Double angles", "intermediate", _id_one),
    "id-square": Kind("identities", "Squares and products", "intermediate", _id_square),
    "id-product": Kind("identities", "Squares and products", "advanced", _id_product),
    "id-height": Kind("identities", "Waves together", "advanced", _id_height),
    "id-beats": Kind("identities", "Waves together", "entry", _id_beats),
    "te-inverse": Kind("trig-equations", "Inverse functions", "entry", _te_inverse),
    "te-back": Kind("trig-equations", "Inverse functions", "intermediate", _te_back),
    "te-triangle": Kind("trig-equations", "Inverse functions", "intermediate", _te_triangle),
    "te-turn": Kind("trig-equations", "Solutions", "entry", _te_turn),
    "te-all": Kind("trig-equations", "Solutions", "intermediate", _te_all),
    "te-count": Kind("trig-equations", "Solutions", "intermediate", _te_count),
    "te-linear": Kind("trig-equations", "Algebra first", "entry", _te_linear),
    "te-quadratic": Kind("trig-equations", "Algebra first", "advanced", _te_quadratic),
    "te-tangent": Kind("trig-equations", "With an identity", "intermediate", _te_tangent),
    "te-double": Kind("trig-equations", "With an identity", "advanced", _te_double),
    "te-reach": Kind("trig-equations", "With an identity", "intermediate", _te_reach),
    "te-above": Kind("trig-equations", "Stretches", "intermediate", _te_above),
    "te-time": Kind("trig-equations", "Stretches", "advanced", _te_time),
    "tri-sines": Kind("triangles", "Law of sines", "entry", _tri_sines),
    "tri-sine-of": Kind("triangles", "Law of sines", "intermediate", _tri_sine_of),
    "tri-count": Kind("triangles", "Law of sines", "advanced", _tri_count),
    "tri-across": Kind("triangles", "Law of cosines", "entry", _tri_across),
    "tri-angle": Kind("triangles", "Law of cosines", "intermediate", _tri_angle),
    "tri-cosine": Kind("triangles", "Law of cosines", "intermediate", _tri_cosine),
    "tri-area": Kind("triangles", "Areas and circles", "entry", _tri_area),
    "tri-heron": Kind("triangles", "Areas and circles", "intermediate", _tri_heron),
    "tri-circle": Kind("triangles", "Areas and circles", "intermediate", _tri_circle),
    "tri-bearing": Kind("triangles", "Out in the world", "entry", _tri_bearing),
    "tri-course": Kind("triangles", "Out in the world", "advanced", _tri_course),
    "tri-frame": Kind("triangles", "Out in the world", "advanced", _tri_frame),
    "vec-between": Kind("vectors", "Arrows", "entry", _vec_between),
    "vec-length": Kind("vectors", "Arrows", "entry", _vec_length),
    "vec-mix": Kind("vectors", "Arrows", "intermediate", _vec_mix),
    "vec-dot": Kind("vectors", "The dot product", "entry", _vec_dot),
    "vec-right": Kind("vectors", "The dot product", "intermediate", _vec_right),
    "vec-angle": Kind("vectors", "The dot product", "intermediate", _vec_angle),
    "vec-parts": Kind("vectors", "Polar coordinates", "intermediate", _vec_parts),
    "vec-direction": Kind("vectors", "Polar coordinates", "intermediate", _vec_direction),
    "vec-names": Kind("vectors", "Polar coordinates", "entry", _vec_names),
    "vec-curve": Kind("vectors", "Polar coordinates", "intermediate", _vec_curve),
    "vec-turns": Kind("vectors", "Polar form", "entry", _vec_turns),
    "vec-power": Kind("vectors", "Polar form", "advanced", _vec_power),
    "vec-roots": Kind("vectors", "Polar form", "advanced", _vec_roots),
    "conic-center": Kind("conics", "Circles", "entry", _conic_center),
    "conic-radius": Kind("conics", "Circles", "intermediate", _conic_radius),
    "conic-focus": Kind("conics", "Parabolas", "entry", _conic_focus),
    "conic-directrix": Kind("conics", "Parabolas", "intermediate", _conic_directrix),
    "conic-dish": Kind("conics", "Parabolas", "intermediate", _conic_dish),
    "conic-axis": Kind("conics", "Ellipses", "entry", _conic_axis),
    "conic-ellipse-focus": Kind("conics", "Ellipses", "entry", _conic_ellipse_focus),
    "conic-flatness": Kind("conics", "Ellipses", "intermediate", _conic_flatness),
    "conic-near": Kind("conics", "Ellipses", "intermediate", _conic_near),
    "conic-branch-focus": Kind("conics", "Hyperbolas", "entry", _conic_branch_focus),
    "conic-slope": Kind("conics", "Hyperbolas", "entry", _conic_slope),
    "conic-kind": Kind("conics", "Which curve?", "entry", _conic_kind),
    "conic-meet": Kind("conics", "Where curves meet", "advanced", _conic_meet),
    "space-where": Kind("space", "Curves with a clock", "entry", _space_where),
    "space-clock": Kind("space", "Curves with a clock", "intermediate", _space_clock),
    "space-speed": Kind("space", "Curves with a clock", "entry", _space_speed),
    "space-wheel": Kind("space", "Curves with a clock", "intermediate", _space_wheel),
    "space-throw": Kind("space", "Curves with a clock", "intermediate", _space_throw),
    "space-far": Kind("space", "Points and spheres", "entry", _space_far),
    "space-center": Kind("space", "Points and spheres", "intermediate", _space_center),
    "space-radius": Kind("space", "Points and spheres", "intermediate", _space_radius),
    "space-dot": Kind("space", "Arrows in space", "entry", _space_dot),
    "space-right": Kind("space", "Arrows in space", "intermediate", _space_right),
    "space-cross": Kind("space", "Arrows in space", "intermediate", _space_cross),
    "space-plane": Kind("space", "Planes", "intermediate", _space_plane),
    "space-gap": Kind("space", "Planes", "intermediate", _space_gap),
    "space-hit": Kind("space", "Planes", "advanced", _space_hit),
    "mat-stairs": Kind("matrices", "Systems", "entry", _mat_stairs),
    "mat-three": Kind("matrices", "Systems", "intermediate", _mat_three),
    "mat-free": Kind("matrices", "Systems", "intermediate", _mat_free),
    "mat-add": Kind("matrices", "Matrices", "entry", _mat_add),
    "mat-times": Kind("matrices", "Matrices", "intermediate", _mat_times),
    "mat-move": Kind("matrices", "Matrices", "entry", _mat_move),
    "mat-build": Kind("matrices", "Matrices", "intermediate", _mat_build),
    "mat-det": Kind("matrices", "Determinants and inverses", "entry", _mat_det),
    "mat-det-three": Kind("matrices", "Determinants and inverses", "intermediate", _mat_det_three),
    "mat-area": Kind("matrices", "Determinants and inverses", "intermediate", _mat_area),
    "mat-inverse": Kind("matrices", "Determinants and inverses", "intermediate", _mat_inverse),
    "mat-steady": Kind("matrices", "Chances and fractions", "advanced", _mat_steady),
    "mat-apart": Kind("matrices", "Chances and fractions", "intermediate", _mat_apart),
    "lim-value": Kind("limits", "Limits", "entry", _lim_value),
    "lim-cancel": Kind("limits", "Limits", "entry", _lim_cancel),
    "lim-cancel-two": Kind("limits", "Limits", "intermediate", _lim_cancel_two),
    "lim-root": Kind("limits", "Limits", "intermediate", _lim_root),
    "lim-side": Kind("limits", "Without end", "entry", _lim_side),
    "lim-far": Kind("limits", "Without end", "entry", _lim_far),
    "lim-far-root": Kind("limits", "Without end", "intermediate", _lim_far_root),
    "lim-sine": Kind("limits", "Limits", "intermediate", _lim_sine),
    "lim-meet": Kind("limits", "Gaps", "intermediate", _lim_meet),
    "lim-quotient": Kind("limits", "Slopes and areas", "intermediate", _lim_quotient),
    "lim-rate": Kind("limits", "Slopes and areas", "intermediate", _lim_rate),
    "lim-tangent": Kind("limits", "Slopes and areas", "intermediate", _lim_tangent),
    "lim-area": Kind("limits", "Slopes and areas", "entry", _lim_area),
    "lim-derivative": Kind("limits", "Slopes and areas", "intermediate", _lim_derivative),
    "der-power": Kind("derivatives", "Powers", "entry", _der_power),
    "der-slope": Kind("derivatives", "Powers", "entry", _der_slope),
    "der-level": Kind("derivatives", "Powers", "entry", _der_level),
    "der-root": Kind("derivatives", "Powers", "intermediate", _der_root),
    "der-numbers": Kind("derivatives", "Products and quotients", "entry", _der_numbers),
    "der-product": Kind("derivatives", "Products and quotients", "intermediate", _der_product),
    "der-quotient": Kind("derivatives", "Products and quotients", "intermediate", _der_quotient),
    "der-bracket": Kind("derivatives", "Chain rule", "intermediate", _der_bracket),
    "der-chain": Kind("derivatives", "Chain rule", "intermediate", _der_chain),
    "der-gears": Kind("derivatives", "Chain rule", "entry", _der_gears),
    "der-wave": Kind("derivatives", "Waves", "entry", _der_wave),
    "der-circle": Kind("derivatives", "Curves and inverses", "intermediate", _der_circle),
    "der-inverse": Kind("derivatives", "Curves and inverses", "advanced", _der_inverse),
    "der-second": Kind("derivatives", "Slopes of slopes", "entry", _der_second),
    "der-stop": Kind("derivatives", "Slopes of slopes", "intermediate", _der_stop),
    "ext-slope": Kind("extremes", "Shapes", "entry", _ext_slope),
    "ext-place": Kind("extremes", "Shapes", "entry", _ext_place),
    "ext-height": Kind("extremes", "Shapes", "intermediate", _ext_height),
    "ext-inflection": Kind("extremes", "Shapes", "entry", _ext_inflection),
    "ext-bend": Kind("extremes", "Shapes", "intermediate", _ext_bend),
    "ext-ends": Kind("extremes", "Largest and smallest", "intermediate", _ext_ends),
    "ext-mean": Kind("extremes", "Largest and smallest", "intermediate", _ext_mean),
    "ext-product": Kind("extremes", "Best shapes and prices", "entry", _ext_product),
    "ext-box": Kind("extremes", "Best shapes and prices", "intermediate", _ext_box),
    "ext-price": Kind("extremes", "Best shapes and prices", "entry", _ext_price),
    "ext-grow": Kind("extremes", "Speeds that belong together", "entry", _ext_grow),
    "ext-ladder": Kind("extremes", "Speeds that belong together", "advanced", _ext_ladder),
    "ext-estimate": Kind("extremes", "Tangents at work", "intermediate", _ext_estimate),
    "ext-newton": Kind("extremes", "Tangents at work", "intermediate", _ext_newton),
    "ext-fight": Kind("extremes", "Tangents at work", "entry", _ext_fight),
    "ext-marginal": Kind("extremes", "Money", "entry", _ext_marginal),
    "ext-profit": Kind("extremes", "Money", "intermediate", _ext_profit),
    "int-poly": Kind("integrals", "The way back", "entry", _int_poly),
    "int-power": Kind("integrals", "The way back", "entry", _int_power),
    "int-known": Kind("integrals", "The way back", "entry", _int_known),
    "int-start": Kind("integrals", "Finding C", "entry", _int_start),
    "int-fall": Kind("integrals", "Finding C", "intermediate", _int_fall),
    "int-strips": Kind("integrals", "Rectangles", "entry", _int_strips),
    "int-cut": Kind("integrals", "Rules for integrals", "entry", _int_cut),
    "int-multiple": Kind("integrals", "Rules for integrals", "intermediate", _int_multiple),
    "int-mirror": Kind("integrals", "Rules for integrals", "entry", _int_mirror),
    "int-triangles": Kind("integrals", "Rules for integrals", "intermediate", _int_triangles),
    "int-edge": Kind("integrals", "The growing area", "intermediate", _int_edge),
    "int-value": Kind("integrals", "Two values", "entry", _int_value),
    "int-log": Kind("integrals", "Two values", "intermediate", _int_log),
    "int-inside": Kind("integrals", "Substitution", "entry", _int_inside),
    "int-swap": Kind("integrals", "Substitution", "intermediate", _int_swap),
    "int-limits": Kind("integrals", "Substitution", "intermediate", _int_limits),
    "int-area": Kind("integrals", "Areas and averages", "intermediate", _int_area),
    "int-average": Kind("integrals", "Areas and averages", "entry", _int_average),
    "int-tank": Kind("integrals", "Adding up a rate", "entry", _int_tank),
    "int-walk": Kind("integrals", "Adding up a rate", "intermediate", _int_walk),
    "itg-exp": Kind("integration", "By parts", "entry", _itg_exp),
    "itg-wave": Kind("integration", "By parts", "intermediate", _itg_wave),
    "itg-ln": Kind("integration", "By parts", "intermediate", _itg_ln),
    "itg-twice": Kind("integration", "By parts", "intermediate", _itg_twice),
    "itg-odd": Kind("integration", "Powers of waves", "intermediate", _itg_odd),
    "itg-even": Kind("integration", "Powers of waves", "entry", _itg_even),
    "itg-arc": Kind("integration", "Roots and fractions", "intermediate", _itg_arc),
    "itg-circle": Kind("integration", "Roots and fractions", "entry", _itg_circle),
    "itg-apart": Kind("integration", "Roots and fractions", "intermediate", _itg_apart),
    "itg-trapezoid": Kind("integration", "Without a formula", "entry", _itg_trapezoid),
    "itg-simpson": Kind("integration", "Without a formula", "intermediate", _itg_simpson),
    "itg-endless": Kind("integration", "Areas without end", "entry", _itg_endless),
    "itg-fade": Kind("integration", "Areas without end", "intermediate", _itg_fade),
    "itg-wall": Kind("integration", "Areas without end", "intermediate", _itg_wall),
    "itg-slice": Kind("integration", "Volumes", "entry", _itg_slice),
    "itg-disc": Kind("integration", "Volumes", "entry", _itg_disc),
    "itg-ring": Kind("integration", "Volumes", "intermediate", _itg_ring),
    "itg-shell": Kind("integration", "Volumes", "intermediate", _itg_shell),
    "itg-long": Kind("integration", "Lengths and work", "intermediate", _itg_long),
    "itg-spring": Kind("integration", "Lengths and work", "entry", _itg_spring),
    "itg-rope": Kind("integration", "Lengths and work", "intermediate", _itg_rope),
    "itg-balance": Kind("integration", "Balance and polar areas", "intermediate", _itg_balance),
    "itg-polar": Kind("integration", "Balance and polar areas", "intermediate", _itg_polar),
    "ser-partial": Kind("series", "Sums without an end", "entry", _ser_partial),
    "ser-sums": Kind("series", "Sums without an end", "entry", _ser_sums),
    "ser-geometric": Kind("series", "Sums without an end", "entry", _ser_geometric),
    "ser-telescope": Kind("series", "Sums without an end", "intermediate", _ser_telescope),
    "ser-bounce": Kind("series", "Sums without an end", "intermediate", _ser_bounce),
    "ser-like": Kind("series", "Does it converge?", "entry", _ser_like),
    "ser-ratio": Kind("series", "Does it converge?", "entry", _ser_ratio),
    "ser-root": Kind("series", "Does it converge?", "entry", _ser_root),
    "ser-sure": Kind("series", "Does it converge?", "intermediate", _ser_sure, typed=False),
    "ser-error": Kind("series", "Does it converge?", "intermediate", _ser_error),
    "ser-radius": Kind("series", "Power series", "entry", _ser_radius),
    "ser-interval": Kind("series", "Power series", "intermediate", _ser_interval),
    "ser-function": Kind("series", "Power series", "intermediate", _ser_function),
    "ser-weighted": Kind("series", "Power series", "intermediate", _ser_weighted),
    "ser-copy": Kind("series", "Taylor series", "entry", _ser_copy),
    "ser-center": Kind("series", "Taylor series", "entry", _ser_center),
    "ser-back": Kind("series", "Taylor series", "entry", _ser_back),
    "ser-front": Kind("series", "Taylor series", "intermediate", _ser_front),
    "ser-known": Kind("series", "Taylor series", "intermediate", _ser_known),
    "ser-near": Kind("series", "What series are for", "intermediate", _ser_near),
    "ser-bound": Kind("series", "What series are for", "intermediate", _ser_bound),
    "ser-any": Kind("series", "What series are for", "intermediate", _ser_any),
    "ser-turn": Kind("series", "What series are for", "intermediate", _ser_turn),
    "deq-slope": Kind("differential-equations", "Slopes and steps", "entry", _deq_slope),
    "deq-fits": Kind("differential-equations", "Slopes and steps", "entry", _deq_fits),
    "deq-euler": Kind("differential-equations", "Slopes and steps", "intermediate", _deq_euler),
    "deq-double": Kind("differential-equations", "Growth and places of rest", "entry", _deq_double),
    "deq-half": Kind("differential-equations", "Growth and places of rest", "entry", _deq_half),
    "deq-rest": Kind("differential-equations", "Growth and places of rest", "entry", _deq_rest),
    "deq-stable": Kind("differential-equations", "Growth and places of rest", "entry", _deq_stable),
    "deq-gap": Kind("differential-equations", "Growth and places of rest", "intermediate", _deq_gap),
    "deq-logistic": Kind("differential-equations", "Growth and places of rest", "intermediate", _deq_logistic),
    "deq-apart": Kind("differential-equations", "Each letter to its side", "entry", _deq_apart),
    "deq-square": Kind("differential-equations", "Each letter to its side", "intermediate", _deq_square),
    "deq-root": Kind("differential-equations", "Each letter to its side", "intermediate", _deq_root),
    "deq-factor": Kind("differential-equations", "The helpful factor", "entry", _deq_factor),
    "deq-linear": Kind("differential-equations", "The helpful factor", "intermediate", _deq_linear),
    "deq-tank": Kind("differential-equations", "The helpful factor", "intermediate", _deq_tank),
    "deq-zeros": Kind("differential-equations", "Two derivatives", "entry", _deq_zeros),
    "deq-two": Kind("differential-equations", "Two derivatives", "intermediate", _deq_two),
    "deq-twin": Kind("differential-equations", "Two derivatives", "intermediate", _deq_twin),
    "deq-wave": Kind("differential-equations", "Two derivatives", "intermediate", _deq_wave),
    "deq-fade": Kind("differential-equations", "Two derivatives", "intermediate", _deq_fade, typed=False),
    "deq-door": Kind("differential-equations", "Two derivatives", "entry", _deq_door, typed=False),
    "deq-push": Kind("differential-equations", "Two derivatives", "intermediate", _deq_push),
    "deq-line": Kind("differential-equations", "Two derivatives", "intermediate", _deq_line),
    "deq-rhythm": Kind("differential-equations", "Two derivatives", "entry", _deq_rhythm),
    "dat-share": Kind("data", "Counting and shares", "entry", _dat_share),
    "dat-grow": Kind("data", "Counting and shares", "intermediate", _dat_grow),
    "dat-table": Kind("data", "Counting and shares", "intermediate", _dat_table),
    "dat-mean": Kind("data", "The middle", "entry", _dat_mean),
    "dat-missing": Kind("data", "The middle", "entry", _dat_missing),
    "dat-next": Kind("data", "The middle", "intermediate", _dat_next),
    "dat-join": Kind("data", "The middle", "intermediate", _dat_join),
    "dat-median": Kind("data", "The middle", "entry", _dat_median),
    "dat-mode": Kind("data", "The middle", "entry", _dat_mode),
    "dat-shape": Kind("data", "The middle", "entry", _dat_shape, typed=False),
    "dat-change": Kind("data", "The middle", "entry", _dat_change),
    "dat-geo": Kind("data", "The middle", "intermediate", _dat_geo),
    "dat-speed": Kind("data", "The middle", "intermediate", _dat_speed),
    "dat-range": Kind("data", "Quarters and strangers", "entry", _dat_range),
    "dat-quartile": Kind("data", "Quarters and strangers", "intermediate", _dat_quartile),
    "dat-iqr": Kind("data", "Quarters and strangers", "intermediate", _dat_iqr),
    "dat-fence": Kind("data", "Quarters and strangers", "intermediate", _dat_fence),
    "dat-stranger": Kind("data", "Quarters and strangers", "entry", _dat_stranger),
    "dat-variance": Kind("data", "Spread and z-scores", "intermediate", _dat_variance),
    "dat-sd": Kind("data", "Spread and z-scores", "intermediate", _dat_sd),
    "dat-sample": Kind("data", "Spread and z-scores", "intermediate", _dat_sample),
    "dat-move": Kind("data", "Spread and z-scores", "intermediate", _dat_move),
    "dat-z": Kind("data", "Spread and z-scores", "entry", _dat_z),
    "dat-zback": Kind("data", "Spread and z-scores", "entry", _dat_zback),
    "cha-sum": Kind("chance", "All the results", "entry", _cha_sum),
    "cha-bag": Kind("chance", "All the results", "entry", _cha_bag),
    "cha-or": Kind("chance", "All the results", "intermediate", _cha_or),
    "cha-neither": Kind("chance", "All the results", "entry", _cha_neither),
    "cha-both": Kind("chance", "More than one try", "entry", _cha_both),
    "cha-once": Kind("chance", "More than one try", "intermediate", _cha_once),
    "cha-pair": Kind("chance", "More than one try", "intermediate", _cha_pair),
    "cha-given": Kind("chance", "What you already know", "intermediate", _cha_given),
    "cha-turn": Kind("chance", "What you already know", "intermediate", _cha_turn),
    "cha-orders": Kind("chance", "Counting", "entry", _cha_orders),
    "cha-places": Kind("chance", "Counting", "entry", _cha_places),
    "cha-team": Kind("chance", "Counting", "entry", _cha_team),
    "cha-letters": Kind("chance", "Counting", "intermediate", _cha_letters),
    "cha-heads": Kind("chance", "Counting", "intermediate", _cha_heads),
    "cha-draws": Kind("chance", "Counting", "intermediate", _cha_draws),
    "cha-expect": Kind("chance", "What to expect", "entry", _cha_expect),
    "cha-game": Kind("chance", "What to expect", "intermediate", _cha_game),
    "cha-often": Kind("chance", "What to expect", "entry", _cha_often),
    "cha-var": Kind("chance", "What to expect", "intermediate", _cha_var),
    "cha-spread": Kind("chance", "What to expect", "intermediate", _cha_spread),
    "cha-average": Kind("chance", "What to expect", "intermediate", _cha_average),
    "dis-rest": Kind("distributions", "Lists of chances", "entry", _dis_rest),
    "dis-most": Kind("distributions", "Lists of chances", "entry", _dis_most),
    "dis-between": Kind("distributions", "Lists of chances", "intermediate", _dis_between),
    "dis-exact": Kind("distributions", "Hits and misses", "intermediate", _dis_exact),
    "dis-few": Kind("distributions", "Hits and misses", "intermediate", _dis_few),
    "dis-sd": Kind("distributions", "Hits and misses", "intermediate", _dis_sd),
    "dis-find": Kind("distributions", "Hits and misses", "entry", _dis_find),
    "dis-try": Kind("distributions", "Waiting and rare events", "entry", _dis_try),
    "dis-by": Kind("distributions", "Waiting and rare events", "intermediate", _dis_by),
    "dis-wait": Kind("distributions", "Waiting and rare events", "entry", _dis_wait),
    "dis-rate": Kind("distributions", "Waiting and rare events", "entry", _dis_rate),
    "dis-events": Kind("distributions", "Waiting and rare events", "entry", _dis_events),
    "dis-flat": Kind("distributions", "Chances as areas", "entry", _dis_flat),
    "dis-height": Kind("distributions", "Chances as areas", "entry", _dis_height),
    "dis-falling": Kind("distributions", "Chances as areas", "intermediate", _dis_falling),
    "dis-rule": Kind("distributions", "Bell curves", "entry", _dis_rule),
    "dis-areas": Kind("distributions", "Bell curves", "intermediate", _dis_areas),
    "dis-border": Kind("distributions", "Bell curves", "intermediate", _dis_border),
    "dis-total": Kind("distributions", "Bell curves", "intermediate", _dis_total),
    "dis-load": Kind("distributions", "Bell curves", "intermediate", _dis_load),
    "dis-half": Kind("distributions", "Bell curves", "intermediate", _dis_half),
    "sam-scale": Kind("samples", "Drawing samples", "entry", _sam_scale),
    "sam-strata": Kind("samples", "Drawing samples", "entry", _sam_strata),
    "sam-weight": Kind("samples", "Drawing samples", "intermediate", _sam_weight),
    "sam-means": Kind("samples", "Drawing samples", "entry", _sam_means),
    "sam-error": Kind("samples", "Standard errors", "entry", _sam_error),
    "sam-values": Kind("samples", "Standard errors", "intermediate", _sam_values),
    "sam-factor": Kind("samples", "Standard errors", "entry", _sam_factor),
    "sam-share": Kind("samples", "Standard errors", "intermediate", _sam_share),
    "sam-margin": Kind("samples", "Nets for the truth", "intermediate", _sam_margin),
    "sam-end": Kind("samples", "Nets for the truth", "intermediate", _sam_end),
    "sam-middle": Kind("samples", "Nets for the truth", "entry", _sam_middle),
    "sam-thumb": Kind("samples", "Nets for the truth", "entry", _sam_thumb),
    "sam-need": Kind("samples", "Nets for the truth", "intermediate", _sam_need),
    "sam-miss": Kind("samples", "Nets for the truth", "entry", _sam_miss),
    "sam-small": Kind("samples", "Nets for the truth", "intermediate", _sam_small),
    "sam-gap": Kind("samples", "Two groups and small numbers", "intermediate", _sam_gap),
    "sam-apart": Kind("samples", "Two groups and small numbers", "intermediate", _sam_apart),
    "sam-three": Kind("samples", "Two groups and small numbers", "entry", _sam_three),
    "sam-two": Kind("samples", "Two groups and small numbers", "entry", _sam_two),
    "sam-fish": Kind("samples", "Hidden numbers", "entry", _sam_fish),
    "sam-tanks": Kind("samples", "Hidden numbers", "entry", _sam_tanks),
    "sam-cut": Kind("samples", "Hidden numbers", "intermediate", _sam_cut),
    "tst-guess": Kind("tests", "Could it be luck?", "entry", _tst_guess),
    "tst-most": Kind("tests", "Could it be luck?", "intermediate", _tst_most),
    "tst-sign": Kind("tests", "Could it be luck?", "intermediate", _tst_sign),
    "tst-deal": Kind("tests", "Could it be luck?", "intermediate", _tst_deal),
    "tst-both": Kind("tests", "Could it be luck?", "entry", _tst_both),
    "tst-alarms": Kind("tests", "Lines and errors", "entry", _tst_alarms),
    "tst-share-line": Kind("tests", "Lines and errors", "entry", _tst_share_line),
    "tst-wrong": Kind("tests", "Lines and errors", "intermediate", _tst_wrong),
    "tst-miss": Kind("tests", "Lines and errors", "entry", _tst_miss),
    "tst-line": Kind("tests", "Lines and errors", "intermediate", _tst_line),
    "tst-mean": Kind("tests", "How far off?", "intermediate", _tst_mean),
    "tst-share": Kind("tests", "How far off?", "intermediate", _tst_share),
    "tst-pooled": Kind("tests", "How far off?", "entry", _tst_pooled),
    "tst-two": Kind("tests", "How far off?", "intermediate", _tst_two),
    "tst-free": Kind("tests", "How far off?", "entry", _tst_free),
    "tst-pairs": Kind("tests", "How far off?", "entry", _tst_pairs),
    "tst-fit": Kind("tests", "Counts and tables", "intermediate", _tst_fit),
    "tst-field": Kind("tests", "Counts and tables", "entry", _tst_field),
    "tst-table": Kind("tests", "Counts and tables", "entry", _tst_table),
    "tst-part": Kind("tests", "Counts and tables", "entry", _tst_part),
    "tst-effect": Kind("tests", "Effects and sizes", "entry", _tst_effect),
    "tst-size": Kind("tests", "Effects and sizes", "intermediate", _tst_size),
    "cor-predict": Kind("connections", "Lines and predictions", "entry", _cor_predict),
    "cor-points": Kind("connections", "Lines and predictions", "intermediate", _cor_points),
    "cor-more": Kind("connections", "Lines and predictions", "entry", _cor_more),
    "cor-gap": Kind("connections", "Lines and predictions", "entry", _cor_gap),
    "cor-growth": Kind("connections", "Lines and predictions", "intermediate", _cor_growth),
    "cor-products": Kind("connections", "Covariance and correlation", "intermediate", _cor_products),
    "cor-cov": Kind("connections", "Covariance and correlation", "entry", _cor_cov),
    "cor-r": Kind("connections", "Covariance and correlation", "entry", _cor_r),
    "cor-sums": Kind("connections", "Covariance and correlation", "intermediate", _cor_sums),
    "cor-units": Kind("connections", "Covariance and correlation", "intermediate", _cor_units),
    "cor-ranks": Kind("connections", "Covariance and correlation", "intermediate", _cor_ranks),
    "cor-slope": Kind("connections", "The best line", "entry", _cor_slope),
    "cor-start": Kind("connections", "The best line", "entry", _cor_start),
    "cor-from-r": Kind("connections", "The best line", "intermediate", _cor_from_r),
    "cor-dots": Kind("connections", "The best line", "intermediate", _cor_dots),
    "cor-squares": Kind("connections", "The best line", "intermediate", _cor_squares),
    "cor-explained": Kind("connections", "How well does it fit?", "entry", _cor_explained),
    "cor-share": Kind("connections", "How well does it fit?", "entry", _cor_share),
    "cor-usual": Kind("connections", "How well does it fit?", "intermediate", _cor_usual),
    "cor-middle": Kind("connections", "How well does it fit?", "intermediate", _cor_middle),
    "cor-both": Kind("connections", "How well does it fit?", "intermediate", _cor_both),
    "cor-t": Kind("connections", "Luck and forecasts", "entry", _cor_t),
    "cor-free": Kind("connections", "Luck and forecasts", "entry", _cor_free),
    "cor-error": Kind("connections", "Luck and forecasts", "intermediate", _cor_error),
    "cor-net": Kind("connections", "Luck and forecasts", "entry", _cor_net),
    "lin-mix": Kind("vector-combinations", "Add and stretch", "entry", _lin_mix),
    "lin-solve": Kind("vector-combinations", "Add and stretch", "intermediate", _lin_solve),
    "lin-way": Kind("vector-combinations", "Add and stretch", "entry", _lin_way),
    "lin-parallel": Kind("vector-combinations", "Add and stretch", "entry", _lin_parallel),
    "lin-mean": Kind("vector-combinations", "Add and stretch", "entry", _lin_mean),
    "lin-weights": Kind("vector-combinations", "Weights", "intermediate", _lin_weights),
    "lin-stairs": Kind("vector-combinations", "Weights", "intermediate", _lin_stairs),
    "lin-packs": Kind("vector-combinations", "Weights", "entry", _lin_packs),
    "lin-react": Kind("vector-combinations", "Weights", "intermediate", _lin_react),
    "lin-relation": Kind("vector-combinations", "Weights", "advanced", _lin_relation),
    "lin-dimension": Kind("vector-combinations", "Span and independence", "intermediate", _lin_dimension),
    "lin-inside": Kind("vector-combinations", "Span and independence", "intermediate", _lin_inside),
    "lin-free": Kind("vector-combinations", "Span and independence", "entry", _lin_free),
    "lin-most": Kind("vector-combinations", "Span and independence", "entry", _lin_most),
    "lin-norm": Kind("vector-combinations", "Length and direction", "entry", _lin_norm),
    "lin-distance": Kind("vector-combinations", "Length and direction", "intermediate", _lin_distance),
    "lin-dot": Kind("vector-combinations", "Length and direction", "entry", _lin_dot),
    "lin-perpendicular": Kind("vector-combinations", "Length and direction", "intermediate", _lin_perpendicular),
    "lin-cosine": Kind("vector-combinations", "Length and direction", "intermediate", _lin_cosine),
    "lin-limits": Kind("vector-combinations", "Length and direction", "entry", _lin_limits),
    "lin-sphere": Kind("vector-combinations", "Length and direction", "intermediate", _lin_sphere),
    "lin-part": Kind("vector-combinations", "Points and flows", "intermediate", _lin_part),
    "lin-center": Kind("vector-combinations", "Points and flows", "entry", _lin_center),
    "lin-curve": Kind("vector-combinations", "Points and flows", "intermediate", _lin_curve),
    "lin-flow": Kind("vector-combinations", "Points and flows", "entry", _lin_flow),
    "lin-family": Kind("vector-combinations", "Points and flows", "entry", _lin_family),
    "mac-feed": Kind("matrix-machines", "One machine", "entry", _mac_feed),
    "mac-size": Kind("matrix-machines", "One machine", "entry", _mac_size),
    "mac-rule": Kind("matrix-machines", "One machine", "intermediate", _mac_rule),
    "mac-land": Kind("matrix-machines", "One machine", "entry", _mac_land),
    "mac-other": Kind("matrix-machines", "One machine", "intermediate", _mac_other),
    "mac-shadow": Kind("matrix-machines", "The gallery", "intermediate", _mac_shadow),
    "mac-mirror": Kind("matrix-machines", "The gallery", "intermediate", _mac_mirror),
    "mac-shear": Kind("matrix-machines", "The gallery", "intermediate", _mac_shear),
    "mac-chain": Kind("matrix-machines", "Chains and rows", "intermediate", _mac_chain),
    "mac-chain-size": Kind("matrix-machines", "Chains and rows", "entry", _mac_chain_size),
    "mac-across": Kind("matrix-machines", "Chains and rows", "intermediate", _mac_across),
    "mac-symmetric": Kind("matrix-machines", "Chains and rows", "entry", _mac_symmetric),
    "mac-move": Kind("matrix-machines", "Chains and rows", "intermediate", _mac_move),
    "mac-split": Kind("matrix-machines", "Chains and rows", "intermediate", _mac_split),
    "mac-triangles": Kind("matrix-machines", "Chains and rows", "advanced", _mac_triangles),
    "mac-flat": Kind("matrix-machines", "Undo and enlarge", "intermediate", _mac_flat),
    "mac-back": Kind("matrix-machines", "Undo and enlarge", "entry", _mac_back),
    "mac-product": Kind("matrix-machines", "Undo and enlarge", "entry", _mac_product),
    "mac-stretch": Kind("matrix-machines", "Undo and enlarge", "intermediate", _mac_stretch),
    "mac-rows": Kind("matrix-machines", "Undo and enlarge", "intermediate", _mac_rows),
    "mac-four": Kind("matrix-machines", "Undo and enlarge", "advanced", _mac_four),
    "mac-slide": Kind("matrix-machines", "Pictures and networks", "intermediate", _mac_slide),
    "mac-around": Kind("matrix-machines", "Pictures and networks", "intermediate", _mac_around),
    "mac-screen": Kind("matrix-machines", "Pictures and networks", "entry", _mac_screen),
    "mac-last": Kind("matrix-machines", "Pictures and networks", "entry", _mac_last),
    "mac-network": Kind("matrix-machines", "Pictures and networks", "intermediate", _mac_network),
    "mac-factory": Kind("matrix-machines", "Pictures and networks", "intermediate", _mac_factory),
    "mac-make": Kind("matrix-machines", "Pictures and networks", "intermediate", _mac_make),
    "mac-bend": Kind("matrix-machines", "Pictures and networks", "intermediate", _mac_bend),
    "bas-lost": Kind("spaces-and-bases", "Lost and reached", "intermediate", _bas_lost),
    "bas-gone": Kind("spaces-and-bases", "Lost and reached", "entry", _bas_gone),
    "bas-solutions": Kind("spaces-and-bases", "Lost and reached", "intermediate", _bas_solutions),
    "bas-reach": Kind("spaces-and-bases", "Lost and reached", "intermediate", _bas_reach),
    "bas-rank-one": Kind("spaces-and-bases", "Lost and reached", "entry", _bas_rank_one),
    "bas-free": Kind("spaces-and-bases", "Lost and reached", "intermediate", _bas_free),
    "bas-rooms": Kind("spaces-and-bases", "Lost and reached", "intermediate", _bas_rooms),
    "bas-flat": Kind("spaces-and-bases", "Bases and dimension", "entry", _bas_flat),
    "bas-plane": Kind("spaces-and-bases", "Bases and dimension", "entry", _bas_plane),
    "bas-keep": Kind("spaces-and-bases", "Bases and dimension", "intermediate", _bas_keep),
    "bas-count": Kind("spaces-and-bases", "Bases and dimension", "entry", _bas_count),
    "bas-balance": Kind("spaces-and-bases", "Bases and dimension", "entry", _bas_balance),
    "bas-least": Kind("spaces-and-bases", "Bases and dimension", "entry", _bas_least),
    "bas-coords": Kind("spaces-and-bases", "Your own directions", "intermediate", _bas_coords),
    "bas-usual": Kind("spaces-and-bases", "Your own directions", "entry", _bas_usual),
    "bas-stairs": Kind("spaces-and-bases", "Your own directions", "intermediate", _bas_stairs),
    "bas-dictionary": Kind("spaces-and-bases", "Your own directions", "intermediate", _bas_dictionary),
    "bas-translate": Kind("spaces-and-bases", "Your own directions", "advanced", _bas_translate),
    "bas-same": Kind("spaces-and-bases", "Your own directions", "advanced", _bas_same),
    "bas-trace": Kind("spaces-and-bases", "Your own directions", "intermediate", _bas_trace),
    "bas-powers": Kind("spaces-and-bases", "Your own directions", "advanced", _bas_powers),
    "bas-numbers": Kind("spaces-and-bases", "Functions, squares and codes", "entry", _bas_numbers),
    "bas-near": Kind("spaces-and-bases", "Functions, squares and codes", "intermediate", _bas_near),
    "bas-slope": Kind("spaces-and-bases", "Functions, squares and codes", "entry", _bas_slope),
    "bas-parabola": Kind("spaces-and-bases", "Functions, squares and codes", "intermediate", _bas_parabola),
    "bas-secret": Kind("spaces-and-bases", "Functions, squares and codes", "intermediate", _bas_secret),
    "bas-magic": Kind("spaces-and-bases", "Functions, squares and codes", "entry", _bas_magic),
    "bas-heal": Kind("spaces-and-bases", "Functions, squares and codes", "advanced", _bas_heal),
    "bas-thin": Kind("spaces-and-bases", "Functions, squares and codes", "entry", _bas_thin),
    "prp-angle": Kind("lengths-and-right-angles", "Shadows and nearest points", "entry", _prp_angle),
    "prp-coords": Kind("lengths-and-right-angles", "Shadows and nearest points", "intermediate", _prp_coords),
    "prp-one": Kind("lengths-and-right-angles", "Shadows and nearest points", "intermediate", _prp_one),
    "prp-long": Kind("lengths-and-right-angles", "Shadows and nearest points", "entry", _prp_long),
    "prp-nearest": Kind("lengths-and-right-angles", "Shadows and nearest points", "intermediate", _prp_nearest),
    "prp-nearest-space": Kind("lengths-and-right-angles", "Shadows and nearest points", "intermediate", _prp_nearest_space),
    "prp-distance": Kind("lengths-and-right-angles", "Shadows and nearest points", "intermediate", _prp_distance),
    "prp-beside": Kind("lengths-and-right-angles", "Shadows and nearest points", "advanced", _prp_beside),
    "prp-plane": Kind("lengths-and-right-angles", "Shadows and nearest points", "intermediate", _prp_plane),
    "prp-from-plane": Kind("lengths-and-right-angles", "Shadows and nearest points", "advanced", _prp_from_plane),
    "prp-left": Kind("lengths-and-right-angles", "Straight bases", "intermediate", _prp_left),
    "prp-third": Kind("lengths-and-right-angles", "Straight bases", "advanced", _prp_third),
    "prp-missing": Kind("lengths-and-right-angles", "Straight bases", "entry", _prp_missing),
    "prp-undo": Kind("lengths-and-right-angles", "Straight bases", "entry", _prp_undo),
    "prp-keeps": Kind("lengths-and-right-angles", "Straight bases", "entry", _prp_keeps),
    "prp-triangle": Kind("lengths-and-right-angles", "Straight bases", "advanced", _prp_triangle),
    "prp-solve": Kind("lengths-and-right-angles", "Straight bases", "intermediate", _prp_solve),
    "prp-volume": Kind("lengths-and-right-angles", "Straight bases", "entry", _prp_volume),
    "prp-mean": Kind("lengths-and-right-angles", "The best answer", "entry", _prp_mean),
    "prp-scale": Kind("lengths-and-right-angles", "The best answer", "intermediate", _prp_scale),
    "prp-products": Kind("lengths-and-right-angles", "The best answer", "intermediate", _prp_products),
    "prp-goal": Kind("lengths-and-right-angles", "The best answer", "entry", _prp_goal),
    "prp-line": Kind("lengths-and-right-angles", "The best answer", "intermediate", _prp_line),
    "prp-gaps": Kind("lengths-and-right-angles", "The best answer", "entry", _prp_gaps),
    "prp-origin": Kind("lengths-and-right-angles", "The best answer", "intermediate", _prp_origin),
    "prp-shortest": Kind("lengths-and-right-angles", "The best answer", "intermediate", _prp_shortest),
    "prp-waste": Kind("lengths-and-right-angles", "The best answer", "advanced", _prp_waste),
    "prp-towers": Kind("lengths-and-right-angles", "The best answer", "intermediate", _prp_towers),
    "prp-projector": Kind("lengths-and-right-angles", "Mirrors, waves and pictures", "intermediate", _prp_projector),
    "prp-complement": Kind("lengths-and-right-angles", "Mirrors, waves and pictures", "entry", _prp_complement),
    "prp-flip": Kind("lengths-and-right-angles", "Mirrors, waves and pictures", "intermediate", _prp_flip),
    "prp-aim": Kind("lengths-and-right-angles", "Mirrors, waves and pictures", "entry", _prp_aim),
    "prp-functions": Kind("lengths-and-right-angles", "Mirrors, waves and pictures", "advanced", _prp_functions),
    "prp-waves": Kind("lengths-and-right-angles", "Mirrors, waves and pictures", "intermediate", _prp_waves),
    "prp-blocks": Kind("lengths-and-right-angles", "Mirrors, waves and pictures", "intermediate", _prp_blocks),
    "prp-dots": Kind("lengths-and-right-angles", "Mirrors, waves and pictures", "entry", _prp_dots),
    "prp-error": Kind("lengths-and-right-angles", "Mirrors, waves and pictures", "intermediate", _prp_error),
    "eig-own": Kind("eigenvalues", "Directions and numbers", "entry", _eig_own),
    "eig-mix": Kind("eigenvalues", "Directions and numbers", "intermediate", _eig_mix),
    "eig-poly": Kind("eigenvalues", "Directions and numbers", "intermediate", _eig_poly),
    "eig-larger": Kind("eigenvalues", "Directions and numbers", "intermediate", _eig_larger),
    "eig-other": Kind("eigenvalues", "Directions and numbers", "entry", _eig_other),
    "eig-sum": Kind("eigenvalues", "Directions and numbers", "entry", _eig_sum),
    "eig-triangle": Kind("eigenvalues", "Directions and numbers", "entry", _eig_triangle),
    "eig-second": Kind("eigenvalues", "Directions and numbers", "intermediate", _eig_second),
    "eig-rebuild": Kind("eigenvalues", "Directions and numbers", "advanced", _eig_rebuild),
    "eig-det": Kind("eigenvalues", "Directions and numbers", "entry", _eig_det),
    "eig-again": Kind("eigenvalues", "Directions and numbers", "entry", _eig_again),
    "eig-steps": Kind("eigenvalues", "Steps and motion", "advanced", _eig_steps),
    "eig-sequence": Kind("eigenvalues", "Steps and motion", "intermediate", _eig_sequence),
    "eig-weights": Kind("eigenvalues", "Steps and motion", "intermediate", _eig_weights),
    "eig-settle": Kind("eigenvalues", "Steps and motion", "intermediate", _eig_settle),
    "eig-left": Kind("eigenvalues", "Steps and motion", "intermediate", _eig_left),
    "eig-day": Kind("eigenvalues", "Steps and motion", "entry", _eig_day),
    "eig-votes": Kind("eigenvalues", "Steps and motion", "entry", _eig_votes),
    "eig-stretch": Kind("eigenvalues", "Steps and motion", "intermediate", _eig_stretch),
    "eig-complex": Kind("eigenvalues", "Steps and motion", "intermediate", _eig_complex),
    "eig-spring": Kind("eigenvalues", "Steps and motion", "intermediate", _eig_spring),
    "eig-swing": Kind("eigenvalues", "Steps and motion", "intermediate", _eig_swing),
    "eig-shrink": Kind("eigenvalues", "Steps and motion", "intermediate", _eig_shrink),
    "eig-target": Kind("eigenvalues", "Steps and motion", "advanced", _eig_target),
    "eig-partner": Kind("eigenvalues", "Symmetric matrices", "entry", _eig_partner),
    "eig-symmetric": Kind("eigenvalues", "Symmetric matrices", "intermediate", _eig_symmetric),
    "eig-form": Kind("eigenvalues", "Symmetric matrices", "entry", _eig_form),
    "eig-value": Kind("eigenvalues", "Symmetric matrices", "intermediate", _eig_value),
    "eig-most": Kind("eigenvalues", "Symmetric matrices", "intermediate", _eig_most),
    "eig-floor": Kind("eigenvalues", "Symmetric matrices", "advanced", _eig_floor),
    "eig-axis": Kind("eigenvalues", "Symmetric matrices", "intermediate", _eig_axis),
    "eig-sigma": Kind("eigenvalues", "Singular values and data", "advanced", _eig_sigma),
    "eig-condition": Kind("eigenvalues", "Singular values and data", "entry", _eig_condition),
    "eig-squares": Kind("eigenvalues", "Singular values and data", "entry", _eig_squares),
    "eig-gap": Kind("eigenvalues", "Singular values and data", "intermediate", _eig_gap),
    "eig-share": Kind("eigenvalues", "Singular values and data", "intermediate", _eig_share),
    "eig-pieces": Kind("eigenvalues", "Singular values and data", "entry", _eig_pieces),
    "eig-piece": Kind("eigenvalues", "Singular values and data", "entry", _eig_piece),
    "eig-covariance": Kind("eigenvalues", "Singular values and data", "advanced", _eig_covariance),
    "eig-widest": Kind("eigenvalues", "Singular values and data", "intermediate", _eig_widest),
    "log-rows": Kind("logic", "Statements and tables", "intermediate", _log_rows),
    "log-size": Kind("logic", "Statements and tables", "entry", _log_size),
    "log-which": Kind("logic", "Statements and tables", "entry", _log_which, typed=False),
    "log-column": Kind("logic", "Statements and tables", "intermediate", _log_column),
    "log-binary": Kind("logic", "Statements and tables", "entry", _log_binary),
    "log-island": Kind("logic", "Statements and tables", "intermediate", _log_island, typed=False),
    "log-fits": Kind("logic", "Statements and tables", "advanced", _log_fits),
    "log-negate": Kind("logic", "Same meaning and arguments", "intermediate", _log_negate),
    "log-outside": Kind("logic", "Same meaning and arguments", "entry", _log_outside),
    "log-arrow": Kind("logic", "Same meaning and arguments", "entry", _log_arrow),
    "log-relative": Kind("logic", "Same meaning and arguments", "entry", _log_relative, typed=False),
    "log-short": Kind("logic", "Same meaning and arguments", "intermediate", _log_short, typed=False),
    "log-argument": Kind("logic", "Same meaning and arguments", "entry", _log_argument, typed=False),
    "log-example": Kind("logic", "For all, there is", "entry", _log_example),
    "log-break": Kind("logic", "For all, there is", "intermediate", _log_break),
    "log-turn": Kind("logic", "For all, there is", "intermediate", _log_turn, typed=False),
    "log-inside": Kind("logic", "Proofs", "intermediate", _log_inside),
    "log-remainder": Kind("logic", "Proofs", "intermediate", _log_remainder),
    "log-socks": Kind("logic", "Proofs", "entry", _log_socks),
    "log-partners": Kind("logic", "Proofs", "intermediate", _log_partners),
    "log-odds": Kind("logic", "Induction and invariants", "entry", _log_odds),
    "log-gauss": Kind("logic", "Induction and invariants", "entry", _log_gauss),
    "log-next": Kind("logic", "Induction and invariants", "intermediate", _log_next),
    "log-closed": Kind("logic", "Induction and invariants", "advanced", _log_closed),
    "log-stamps": Kind("logic", "Induction and invariants", "intermediate", _log_stamps),
    "log-tiles": Kind("logic", "Induction and invariants", "entry", _log_tiles),
    "log-breaks": Kind("logic", "Induction and invariants", "entry", _log_breaks),
    "log-subtract": Kind("logic", "Induction and invariants", "entry", _log_subtract),
    "log-reach": Kind("logic", "Induction and invariants", "intermediate", _log_reach, typed=False),
    "log-wipe": Kind("logic", "Induction and invariants", "advanced", _log_wipe),
    "set-members": Kind("sets", "Sets", "entry", _set_members),
    "set-size": Kind("sets", "Sets", "entry", _set_size),
    "set-subsets": Kind("sets", "Sets", "entry", _set_subsets),
    "set-combine": Kind("sets", "Sets", "entry", _set_combine),
    "set-outside": Kind("sets", "Sets", "intermediate", _set_outside),
    "set-same": Kind("sets", "Sets", "intermediate", _set_same, typed=False),
    "set-true": Kind("sets", "Sets", "entry", _set_true, typed=False),
    "set-union": Kind("sets", "Counting with sets", "entry", _set_union),
    "set-neither": Kind("sets", "Counting with sets", "entry", _set_neither),
    "set-divisible": Kind("sets", "Counting with sets", "intermediate", _set_divisible),
    "set-three": Kind("sets", "Counting with sets", "intermediate", _set_three),
    "set-product": Kind("sets", "Counting with sets", "entry", _set_product),
    "set-functions": Kind("sets", "Counting with sets", "intermediate", _set_functions),
    "set-arrows": Kind("sets", "Functions", "entry", _set_arrows, typed=False),
    "set-kind": Kind("sets", "Functions", "intermediate", _set_kind, typed=False),
    "set-image": Kind("sets", "Functions", "entry", _set_image),
    "set-round": Kind("sets", "Functions", "entry", _set_round),
    "set-chain": Kind("sets", "Functions", "entry", _set_chain),
    "set-steps": Kind("sets", "Functions", "intermediate", _set_steps),
    "set-shift": Kind("sets", "Functions", "intermediate", _set_shift),
    "set-property": Kind("sets", "Relations", "intermediate", _set_property, typed=False),
    "set-missing": Kind("sets", "Relations", "intermediate", _set_missing),
    "set-class": Kind("sets", "Relations", "entry", _set_class),
    "set-congruent": Kind("sets", "Relations", "entry", _set_congruent, typed=False),
    "set-weekday": Kind("sets", "Relations", "entry", _set_weekday),
    "set-classes": Kind("sets", "Relations", "intermediate", _set_classes),
    "set-closure": Kind("sets", "Relations", "advanced", _set_closure),
    "set-order": Kind("sets", "Relations", "intermediate", _set_order, typed=False),
    "set-hasse": Kind("sets", "Relations", "advanced", _set_hasse),
    "set-list": Kind("sets", "Endless sets", "intermediate", _set_list),
    "set-diagonal": Kind("sets", "Endless sets", "advanced", _set_diagonal),
    "set-countable": Kind("sets", "Endless sets", "intermediate", _set_countable, typed=False),
    "cnt-menu": Kind("counting", "Multiply and add", "entry", _cnt_menu),
    "cnt-shelf": Kind("counting", "Multiply and add", "entry", _cnt_shelf),
    "cnt-code": Kind("counting", "Multiply and add", "entry", _cnt_code),
    "cnt-roads": Kind("counting", "Multiply and add", "entry", _cnt_roads),
    "cnt-rest": Kind("counting", "Multiply and add", "intermediate", _cnt_rest),
    "cnt-apart": Kind("counting", "Multiply and add", "intermediate", _cnt_apart),
    "cnt-order": Kind("counting", "Orders and doubles", "entry", _cnt_order),
    "cnt-podium": Kind("counting", "Orders and doubles", "entry", _cnt_podium),
    "cnt-glue": Kind("counting", "Orders and doubles", "intermediate", _cnt_glue),
    "cnt-gaps": Kind("counting", "Orders and doubles", "advanced", _cnt_gaps),
    "cnt-word": Kind("counting", "Orders and doubles", "intermediate", _cnt_word),
    "cnt-round": Kind("counting", "Orders and doubles", "intermediate", _cnt_round),
    "cnt-partners": Kind("counting", "Orders and doubles", "intermediate", _cnt_partners),
    "cnt-team": Kind("counting", "Choices", "entry", _cnt_team),
    "cnt-ones": Kind("counting", "Choices", "entry", _cnt_ones),
    "cnt-city": Kind("counting", "Choices", "intermediate", _cnt_city),
    "cnt-committee": Kind("counting", "Choices", "intermediate", _cnt_committee),
    "cnt-one-teacher": Kind("counting", "Choices", "intermediate", _cnt_one_teacher),
    "cnt-two-above": Kind("counting", "Choices", "entry", _cnt_two_above),
    "cnt-front": Kind("counting", "Choices", "intermediate", _cnt_front),
    "cnt-shakes": Kind("counting", "Choices", "entry", _cnt_shakes),
    "cnt-scoops": Kind("counting", "Choices", "intermediate", _cnt_scoops),
    "cnt-equation": Kind("counting", "Choices", "intermediate", _cnt_equation),
    "cnt-socks": Kind("counting", "Boxes and pigeons", "entry", _cnt_socks),
    "cnt-fullest": Kind("counting", "Boxes and pigeons", "entry", _cnt_fullest),
    "cnt-hats": Kind("counting", "Boxes and pigeons", "advanced", _cnt_hats),
    "cnt-nobody-empty": Kind("counting", "Boxes and pigeons", "advanced", _cnt_nobody_empty),
    "cnt-groups": Kind("counting", "Boxes and pigeons", "intermediate", _cnt_groups),
    "cnt-sums": Kind("counting", "Boxes and pigeons", "intermediate", _cnt_sums),
    "cnt-follow": Kind("counting", "Rules and powers", "entry", _cnt_follow),
    "cnt-stairs": Kind("counting", "Rules and powers", "intermediate", _cnt_stairs),
    "cnt-formula": Kind("counting", "Rules and powers", "advanced", _cnt_formula),
    "cnt-growth": Kind("counting", "Rules and powers", "intermediate", _cnt_growth),
    "cnt-coins": Kind("counting", "Rules and powers", "intermediate", _cnt_coins),
    "cnt-bowl": Kind("counting", "Rules and powers", "intermediate", _cnt_bowl),
    "cnt-match": Kind("counting", "Rules and powers", "advanced", _cnt_match),
    "net-lines": Kind("networks", "Dots and lines", "entry", _net_lines),
    "net-degree": Kind("networks", "Dots and lines", "entry", _net_degree),
    "net-regular": Kind("networks", "Dots and lines", "entry", _net_regular),
    "net-missing": Kind("networks", "Dots and lines", "intermediate", _net_missing),
    "net-family": Kind("networks", "Dots and lines", "entry", _net_family),
    "net-matrix": Kind("networks", "Dots and lines", "intermediate", _net_matrix),
    "net-walks": Kind("networks", "Ways", "advanced", _net_walks),
    "net-far": Kind("networks", "Ways", "entry", _net_far),
    "net-parts": Kind("networks", "Ways", "entry", _net_parts),
    "net-bridges": Kind("networks", "Ways", "intermediate", _net_bridges),
    "net-least": Kind("networks", "Ways", "intermediate", _net_least),
    "net-stroke": Kind("networks", "Ways", "intermediate", _net_stroke, typed=False),
    "net-repair": Kind("networks", "Ways", "advanced", _net_repair),
    "net-trips": Kind("networks", "Ways", "intermediate", _net_trips),
    "net-tree": Kind("networks", "Trees", "entry", _net_tree),
    "net-leaves": Kind("networks", "Trees", "advanced", _net_leaves),
    "net-cayley": Kind("networks", "Trees", "intermediate", _net_cayley),
    "net-cheapest": Kind("networks", "Trees", "intermediate", _net_cheapest),
    "net-sides": Kind("networks", "Teams and colors", "intermediate", _net_sides),
    "net-colors": Kind("networks", "Teams and colors", "intermediate", _net_colors),
    "net-chi": Kind("networks", "Teams and colors", "intermediate", _net_chi),
    "net-pairs": Kind("networks", "Teams and colors", "intermediate", _net_pairs),
    "net-route": Kind("networks", "Lengths, limits and faces", "intermediate", _net_route),
    "net-flow": Kind("networks", "Lengths, limits and faces", "advanced", _net_flow),
    "net-faces": Kind("networks", "Lengths, limits and faces", "entry", _net_faces),
    "net-room": Kind("networks", "Lengths, limits and faces", "intermediate", _net_room),
    "whl-rest": Kind("whole-numbers", "Divisors and rests", "entry", _whl_rest),
    "whl-below": Kind("whole-numbers", "Divisors and rests", "entry", _whl_below),
    "whl-day": Kind("whole-numbers", "Divisors and rests", "entry", _whl_day, typed=False),
    "whl-digit": Kind("whole-numbers", "Divisors and rests", "intermediate", _whl_digit),
    "whl-smaller": Kind("whole-numbers", "Divisors and rests", "intermediate", _whl_smaller),
    "whl-from": Kind("whole-numbers", "Bases", "entry", _whl_from),
    "whl-to": Kind("whole-numbers", "Bases", "entry", _whl_to),
    "whl-hex": Kind("whole-numbers", "Bases", "intermediate", _whl_hex),
    "whl-gcd": Kind("whole-numbers", "Euclid", "entry", _whl_gcd),
    "whl-lcm": Kind("whole-numbers", "Euclid", "entry", _whl_lcm),
    "whl-other": Kind("whole-numbers", "Euclid", "intermediate", _whl_other),
    "whl-mix": Kind("whole-numbers", "Euclid", "intermediate", _whl_mix),
    "whl-pay": Kind("whole-numbers", "Euclid", "advanced", _whl_pay),
    "whl-prime": Kind("whole-numbers", "Primes and divisors", "entry", _whl_prime, typed=False),
    "whl-largest": Kind("whole-numbers", "Primes and divisors", "entry", _whl_largest),
    "whl-exponent": Kind("whole-numbers", "Primes and divisors", "entry", _whl_exponent),
    "whl-divisors": Kind("whole-numbers", "Primes and divisors", "intermediate", _whl_divisors),
    "whl-sum": Kind("whole-numbers", "Primes and divisors", "intermediate", _whl_sum),
    "whl-square": Kind("whole-numbers", "Primes and divisors", "intermediate", _whl_square),
    "whl-zeros": Kind("whole-numbers", "Primes and divisors", "advanced", _whl_zeros),
    "whl-product": Kind("whole-numbers", "Around the clock", "entry", _whl_product),
    "whl-power": Kind("whole-numbers", "Around the clock", "intermediate", _whl_power),
    "whl-last": Kind("whole-numbers", "Around the clock", "intermediate", _whl_last),
    "whl-inverse": Kind("whole-numbers", "Around the clock", "intermediate", _whl_inverse),
    "whl-solve": Kind("whole-numbers", "Around the clock", "intermediate", _whl_solve),
    "whl-many": Kind("whole-numbers", "Around the clock", "advanced", _whl_many),
    "whl-clocks": Kind("whole-numbers", "Around the clock", "intermediate", _whl_clocks),
    "whl-check": Kind("whole-numbers", "Around the clock", "intermediate", _whl_check),
    "whl-fermat": Kind("whole-numbers", "Around the clock", "advanced", _whl_fermat),
    "whl-phi": Kind("whole-numbers", "Around the clock", "intermediate", _whl_phi),
    "enc-shift": Kind("encryption", "Secret writing", "entry", _enc_shift, typed=False),
    "enc-affine": Kind("encryption", "Secret writing", "entry", _enc_affine),
    "enc-back": Kind("encryption", "Secret writing", "intermediate", _enc_back),
    "enc-keys": Kind("encryption", "Secret writing", "intermediate", _enc_keys),
    "enc-xor": Kind("encryption", "Secret writing", "entry", _enc_xor),
    "enc-key": Kind("encryption", "Secret writing", "intermediate", _enc_key),
    "enc-odd": Kind("encryption", "Primes and powers", "entry", _enc_odd),
    "enc-start": Kind("encryption", "Primes and powers", "intermediate", _enc_start),
    "enc-order": Kind("encryption", "Primes and powers", "entry", _enc_order),
    "enc-log": Kind("encryption", "Primes and powers", "intermediate", _enc_log),
    "enc-send": Kind("encryption", "Keys in public", "entry", _enc_send),
    "enc-agree": Kind("encryption", "Keys in public", "intermediate", _enc_agree),
    "enc-break": Kind("encryption", "Keys in public", "advanced", _enc_break),
    "enc-secret-size": Kind("encryption", "RSA and signatures", "entry", _enc_secret_size),
    "enc-private": Kind("encryption", "RSA and signatures", "intermediate", _enc_private),
    "enc-lock": Kind("encryption", "RSA and signatures", "entry", _enc_lock),
    "enc-open": Kind("encryption", "RSA and signatures", "advanced", _enc_open),
    "enc-primes": Kind("encryption", "RSA and signatures", "advanced", _enc_primes),
    "enc-signed": Kind("encryption", "RSA and signatures", "intermediate", _enc_signed),
    "enc-hash": Kind("encryption", "RSA and signatures", "entry", _enc_hash),
    "enc-square": Kind("encryption", "Squares and splitting", "intermediate", _enc_square, typed=False),
    "enc-root": Kind("encryption", "Squares and splitting", "intermediate", _enc_root),
    "enc-split": Kind("encryption", "Squares and splitting", "intermediate", _enc_split),
    "enc-runners": Kind("encryption", "Squares and splitting", "intermediate", _enc_runners),
    "enc-group": Kind("encryption", "Groups, curves and pieces", "entry", _enc_group),
    "enc-field": Kind("encryption", "Groups, curves and pieces", "advanced", _enc_field),
    "enc-mirror": Kind("encryption", "Groups, curves and pieces", "entry", _enc_mirror),
    "enc-curve": Kind("encryption", "Groups, curves and pieces", "advanced", _enc_curve),
    "enc-line": Kind("encryption", "Groups, curves and pieces", "entry", _enc_line),
    "enc-pieces": Kind("encryption", "Groups, curves and pieces", "advanced", _enc_pieces),
    "enc-proof": Kind("encryption", "Groups, curves and pieces", "intermediate", _enc_proof),
    "ops-worth": Kind("four-operations", "Places and rounding", "entry", _ops_worth),
    "ops-words": Kind("four-operations", "Places and rounding", "entry", _ops_words),
    "ops-largest": Kind("four-operations", "Places and rounding", "entry", _ops_largest, typed=False),
    "ops-round": Kind("four-operations", "Places and rounding", "entry", _ops_round),
    "ops-smallest": Kind("four-operations", "Places and rounding", "intermediate", _ops_smallest),
    "ops-ten": Kind("four-operations", "Adding and subtracting", "entry", _ops_ten),
    "ops-add": Kind("four-operations", "Adding and subtracting", "entry", _ops_add),
    "ops-friends": Kind("four-operations", "Adding and subtracting", "entry", _ops_friends),
    "ops-gap": Kind("four-operations", "Adding and subtracting", "entry", _ops_gap),
    "ops-close": Kind("four-operations", "Adding and subtracting", "entry", _ops_close),
    "ops-subtract": Kind("four-operations", "Adding and subtracting", "entry", _ops_subtract),
    "ops-missing": Kind("four-operations", "Adding and subtracting", "entry", _ops_missing),
    "ops-digit": Kind("four-operations", "Adding and subtracting", "intermediate", _ops_digit),
    "ops-table": Kind("four-operations", "Multiplying", "entry", _ops_table),
    "ops-neighbor": Kind("four-operations", "Multiplying", "entry", _ops_neighbor),
    "ops-zeros": Kind("four-operations", "Multiplying", "entry", _ops_zeros),
    "ops-almost": Kind("four-operations", "Multiplying", "intermediate", _ops_almost),
    "ops-multiply": Kind("four-operations", "Multiplying", "intermediate", _ops_multiply),
    "ops-box": Kind("four-operations", "Multiplying", "intermediate", _ops_box),
    "ops-divide": Kind("four-operations", "Dividing", "entry", _ops_divide),
    "ops-rest": Kind("four-operations", "Dividing", "entry", _ops_rest),
    "ops-long": Kind("four-operations", "Dividing", "intermediate", _ops_long),
    "ops-groups": Kind("four-operations", "Dividing", "intermediate", _ops_groups),
    "ops-back": Kind("four-operations", "Dividing", "intermediate", _ops_back),
    "ops-order": Kind("four-operations", "What comes first", "entry", _ops_order),
    "ops-brackets": Kind("four-operations", "What comes first", "entry", _ops_brackets),
    "ops-left": Kind("four-operations", "What comes first", "entry", _ops_left),
    "ops-power": Kind("four-operations", "What comes first", "entry", _ops_power),
    "ops-root": Kind("four-operations", "What comes first", "entry", _ops_root),
    "ops-story": Kind("four-operations", "From words to numbers", "intermediate", _ops_story),
    "ops-time": Kind("four-operations", "From words to numbers", "intermediate", _ops_time),
    "ops-posts": Kind("four-operations", "From words to numbers", "intermediate", _ops_posts),
    "ops-two": Kind("four-operations", "From words to numbers", "advanced", _ops_two),
    "fra-left": Kind("fractions", "What a fraction is", "entry", _fra_left),
    "fra-unit": Kind("fractions", "What a fraction is", "entry", _fra_unit, typed=False),
    "fra-share": Kind("fractions", "What a fraction is", "entry", _fra_share),
    "fra-wholes": Kind("fractions", "What a fraction is", "entry", _fra_wholes),
    "fra-mixed": Kind("fractions", "What a fraction is", "entry", _fra_mixed, typed=False),
    "fra-top": Kind("fractions", "What a fraction is", "entry", _fra_top),
    "fra-same": Kind("fractions", "The same amount", "entry", _fra_same),
    "fra-below": Kind("fractions", "The same amount", "entry", _fra_below),
    "fra-shorten": Kind("fractions", "The same amount", "entry", _fra_shorten),
    "fra-divisor": Kind("fractions", "The same amount", "intermediate", _fra_divisor),
    "fra-digits": Kind("fractions", "The same amount", "intermediate", _fra_digits, typed=False),
    "fra-minutes": Kind("fractions", "The same amount", "entry", _fra_minutes),
    "fra-larger": Kind("fractions", "Comparing", "intermediate", _fra_larger, typed=False),
    "fra-half": Kind("fractions", "Comparing", "entry", _fra_half, typed=False),
    "fra-common": Kind("fractions", "Comparing", "entry", _fra_common),
    "fra-together": Kind("fractions", "Comparing", "intermediate", _fra_together),
    "fra-count": Kind("fractions", "Adding and subtracting", "entry", _fra_count),
    "fra-one": Kind("fractions", "Adding and subtracting", "entry", _fra_one),
    "fra-add": Kind("fractions", "Adding and subtracting", "entry", _fra_add),
    "fra-subtract": Kind("fractions", "Adding and subtracting", "entry", _fra_subtract),
    "fra-mixadd": Kind("fractions", "Adding and subtracting", "intermediate", _fra_mixadd),
    "fra-mixsub": Kind("fractions", "Adding and subtracting", "intermediate", _fra_mixsub),
    "fra-of": Kind("fractions", "Multiplying", "entry", _fra_of),
    "fra-times": Kind("fractions", "Multiplying", "entry", _fra_times),
    "fra-whole": Kind("fractions", "Multiplying", "entry", _fra_whole),
    "fra-back": Kind("fractions", "Multiplying", "intermediate", _fra_back),
    "fra-mixtimes": Kind("fractions", "Multiplying", "intermediate", _fra_mixtimes),
    "fra-fits": Kind("fractions", "Dividing", "entry", _fra_fits),
    "fra-divide": Kind("fractions", "Dividing", "entry", _fra_divide),
    "fra-reciprocal": Kind("fractions", "Dividing", "entry", _fra_reciprocal),
    "fra-glasses": Kind("fractions", "Dividing", "intermediate", _fra_glasses),
    "fra-factor": Kind("fractions", "Dividing", "advanced", _fra_factor),
    "fra-rest": Kind("fractions", "Fractions in words", "intermediate", _fra_rest),
    "fra-way": Kind("fractions", "Fractions in words", "intermediate", _fra_way),
    "fra-taps": Kind("fractions", "Fractions in words", "advanced", _fra_taps),
    "fra-amount": Kind("fractions", "Fractions in words", "intermediate", _fra_amount),
    "dcm-worth": Kind("decimals", "What a decimal is", "entry", _dcm_worth),
    "dcm-read": Kind("decimals", "What a decimal is", "entry", _dcm_read),
    "dcm-same": Kind("decimals", "What a decimal is", "entry", _dcm_same, typed=False),
    "dcm-cents": Kind("decimals", "What a decimal is", "entry", _dcm_cents),
    "dcm-join": Kind("decimals", "What a decimal is", "entry", _dcm_join),
    "dcm-parts": Kind("decimals", "What a decimal is", "entry", _dcm_parts),
    "dcm-largest": Kind("decimals", "Comparing and rounding", "entry", _dcm_largest, typed=False),
    "dcm-middle": Kind("decimals", "Comparing and rounding", "entry", _dcm_middle),
    "dcm-round": Kind("decimals", "Comparing and rounding", "entry", _dcm_round),
    "dcm-ribbon": Kind("decimals", "Comparing and rounding", "intermediate", _dcm_ribbon),
    "dcm-fraction": Kind("decimals", "Fractions and decimals", "entry", _dcm_fraction),
    "dcm-point": Kind("decimals", "Fractions and decimals", "intermediate", _dcm_point),
    "dcm-ends": Kind("decimals", "Fractions and decimals", "advanced", _dcm_ends, typed=False),
    "dcm-repeat": Kind("decimals", "Fractions and decimals", "advanced", _dcm_repeat),
    "dcm-add": Kind("decimals", "Adding and subtracting", "entry", _dcm_add),
    "dcm-tenths": Kind("decimals", "Adding and subtracting", "entry", _dcm_tenths),
    "dcm-subtract": Kind("decimals", "Adding and subtracting", "entry", _dcm_subtract),
    "dcm-whole": Kind("decimals", "Adding and subtracting", "entry", _dcm_whole),
    "dcm-change": Kind("decimals", "Adding and subtracting", "entry", _dcm_change),
    "dcm-missing": Kind("decimals", "Adding and subtracting", "entry", _dcm_missing),
    "dcm-up": Kind("decimals", "Multiplying", "entry", _dcm_up),
    "dcm-down": Kind("decimals", "Multiplying", "entry", _dcm_down),
    "dcm-times": Kind("decimals", "Multiplying", "entry", _dcm_times),
    "dcm-digits": Kind("decimals", "Multiplying", "intermediate", _dcm_digits),
    "dcm-kilo": Kind("decimals", "Multiplying", "intermediate", _dcm_kilo),
    "dcm-units": Kind("decimals", "Multiplying", "intermediate", _dcm_units),
    "dcm-share": Kind("decimals", "Dividing", "entry", _dcm_share),
    "dcm-divisor": Kind("decimals", "Dividing", "intermediate", _dcm_divisor),
    "dcm-fits": Kind("decimals", "Dividing", "intermediate", _dcm_fits),
    "dcm-one": Kind("decimals", "Dividing", "entry", _dcm_one),
    "dcm-cheaper": Kind("decimals", "Dividing", "intermediate", _dcm_cheaper),
    "dcm-million": Kind("decimals", "Decimals in real life", "intermediate", _dcm_million),
    "dcm-exponent": Kind("decimals", "Decimals in real life", "intermediate", _dcm_exponent),
    "dcm-minutes": Kind("decimals", "Decimals in real life", "intermediate", _dcm_minutes),
    "dcm-trip": Kind("decimals", "Decimals in real life", "intermediate", _dcm_trip),
    "dcm-shop": Kind("decimals", "Decimals in real life", "intermediate", _dcm_shop),
    "dcm-fuel": Kind("decimals", "Decimals in real life", "intermediate", _dcm_fuel),
    "neg-colder": Kind("negative-numbers", "Below zero", "entry", _neg_colder),
    "neg-level": Kind("negative-numbers", "Below zero", "entry", _neg_level),
    "neg-largest": Kind("negative-numbers", "Below zero", "entry", _neg_largest, typed=False),
    "neg-next": Kind("negative-numbers", "Below zero", "entry", _neg_next),
    "neg-middle": Kind("negative-numbers", "Below zero", "intermediate", _neg_middle),
    "neg-size": Kind("negative-numbers", "Distance and opposite", "entry", _neg_size),
    "neg-opposite": Kind("negative-numbers", "Distance and opposite", "entry", _neg_opposite),
    "neg-furthest": Kind("negative-numbers", "Distance and opposite", "entry", _neg_furthest, typed=False),
    "neg-add": Kind("negative-numbers", "Adding", "entry", _neg_add),
    "neg-both": Kind("negative-numbers", "Adding", "entry", _neg_both),
    "neg-missing": Kind("negative-numbers", "Adding", "entry", _neg_missing),
    "neg-row": Kind("negative-numbers", "Adding", "intermediate", _neg_row),
    "neg-gone": Kind("negative-numbers", "Adding", "intermediate", _neg_gone),
    "neg-past": Kind("negative-numbers", "Subtracting", "entry", _neg_past),
    "neg-debt": Kind("negative-numbers", "Subtracting", "entry", _neg_debt),
    "neg-same": Kind("negative-numbers", "Subtracting", "entry", _neg_same, typed=False),
    "neg-apart": Kind("negative-numbers", "Subtracting", "entry", _neg_apart),
    "neg-change": Kind("negative-numbers", "Subtracting", "intermediate", _neg_change),
    "neg-times": Kind("negative-numbers", "Multiplying", "entry", _neg_times),
    "neg-product": Kind("negative-numbers", "Multiplying", "entry", _neg_product),
    "neg-three": Kind("negative-numbers", "Multiplying", "intermediate", _neg_three),
    "neg-which": Kind("negative-numbers", "Multiplying", "intermediate", _neg_which, typed=False),
    "neg-factor": Kind("negative-numbers", "Multiplying", "intermediate", _neg_factor),
    "neg-divide": Kind("negative-numbers", "Dividing and powers", "entry", _neg_divide),
    "neg-mean": Kind("negative-numbers", "Dividing and powers", "intermediate", _neg_mean),
    "neg-power": Kind("negative-numbers", "Dividing and powers", "intermediate", _neg_power),
    "neg-square": Kind("negative-numbers", "Dividing and powers", "intermediate", _neg_square),
    "neg-ones": Kind("negative-numbers", "Dividing and powers", "intermediate", _neg_ones),
    "neg-order": Kind("negative-numbers", "Several steps", "intermediate", _neg_order),
    "neg-inside": Kind("negative-numbers", "Several steps", "intermediate", _neg_inside),
    "neg-letter": Kind("negative-numbers", "Several steps", "advanced", _neg_letter),
    "neg-bar": Kind("negative-numbers", "Several steps", "advanced", _neg_bar),
    "neg-decimal": Kind("negative-numbers", "Several steps", "intermediate", _neg_decimal),
    "neg-fraction": Kind("negative-numbers", "Several steps", "advanced", _neg_fraction),
    "neg-account": Kind("negative-numbers", "Stories with a minus", "entry", _neg_account),
    "neg-dive": Kind("negative-numbers", "Stories with a minus", "entry", _neg_dive),
    "neg-points": Kind("negative-numbers", "Stories with a minus", "intermediate", _neg_points),
    "neg-hourly": Kind("negative-numbers", "Stories with a minus", "intermediate", _neg_hourly),
    "pct-shortest": Kind("ratios-and-percentages", "Ratios", "entry", _pct_shortest),
    "pct-tidy": Kind("ratios-and-percentages", "Ratios", "intermediate", _pct_tidy),
    "pct-piece": Kind("ratios-and-percentages", "Ratios", "intermediate", _pct_piece),
    "pct-same": Kind("ratios-and-percentages", "Ratios", "entry", _pct_same, typed=False),
    "pct-missing": Kind("ratios-and-percentages", "Ratios", "entry", _pct_missing),
    "pct-units": Kind("ratios-and-percentages", "Ratios", "intermediate", _pct_units),
    "pct-share": Kind("ratios-and-percentages", "Sharing", "entry", _pct_share),
    "pct-other": Kind("ratios-and-percentages", "Sharing", "intermediate", _pct_other),
    "pct-gap": Kind("ratios-and-percentages", "Sharing", "advanced", _pct_gap),
    "pct-three": Kind("ratios-and-percentages", "Sharing", "intermediate", _pct_three),
    "pct-one": Kind("ratios-and-percentages", "For one and for many", "entry", _pct_one),
    "pct-speed": Kind("ratios-and-percentages", "For one and for many", "entry", _pct_speed),
    "pct-cheaper": Kind("ratios-and-percentages", "For one and for many", "intermediate", _pct_cheaper),
    "pct-seven": Kind("ratios-and-percentages", "For one and for many", "entry", _pct_seven),
    "pct-recipe": Kind("ratios-and-percentages", "For one and for many", "intermediate", _pct_recipe),
    "pct-fewer": Kind("ratios-and-percentages", "For one and for many", "intermediate", _pct_fewer),
    "pct-faster": Kind("ratios-and-percentages", "For one and for many", "intermediate", _pct_faster),
    "pct-outside": Kind("ratios-and-percentages", "Maps", "intermediate", _pct_outside),
    "pct-paper": Kind("ratios-and-percentages", "Maps", "intermediate", _pct_paper),
    "pct-hundred": Kind("ratios-and-percentages", "Out of a hundred", "entry", _pct_hundred),
    "pct-point": Kind("ratios-and-percentages", "Out of a hundred", "entry", _pct_point),
    "pct-back": Kind("ratios-and-percentages", "Out of a hundred", "entry", _pct_back),
    "pct-fraction": Kind("ratios-and-percentages", "Out of a hundred", "intermediate", _pct_fraction),
    "pct-left": Kind("ratios-and-percentages", "Out of a hundred", "entry", _pct_left),
    "pct-largest": Kind("ratios-and-percentages", "Out of a hundred", "intermediate", _pct_largest, typed=False),
    "pct-of": Kind("ratios-and-percentages", "Percent of a number", "entry", _pct_of),
    "pct-turned": Kind("ratios-and-percentages", "Percent of a number", "intermediate", _pct_turned),
    "pct-tip": Kind("ratios-and-percentages", "Percent of a number", "intermediate", _pct_tip),
    "pct-small": Kind("ratios-and-percentages", "Percent of a number", "entry", _pct_small),
    "pct-which": Kind("ratios-and-percentages", "Which percent, which whole", "entry", _pct_which),
    "pct-group": Kind("ratios-and-percentages", "Which percent, which whole", "intermediate", _pct_group),
    "pct-whole": Kind("ratios-and-percentages", "Which percent, which whole", "intermediate", _pct_whole),
    "pct-before": Kind("ratios-and-percentages", "Which percent, which whole", "advanced", _pct_before),
    "pct-change": Kind("ratios-and-percentages", "Up and down", "intermediate", _pct_change),
    "pct-more": Kind("ratios-and-percentages", "Up and down", "entry", _pct_more),
    "pct-factor": Kind("ratios-and-percentages", "Up and down", "intermediate", _pct_factor),
    "pct-row": Kind("ratios-and-percentages", "Up and down", "intermediate", _pct_row),
    "pct-together": Kind("ratios-and-percentages", "Up and down", "advanced", _pct_together),
    "pct-undo": Kind("ratios-and-percentages", "Up and down", "advanced", _pct_undo),
    "pct-year": Kind("ratios-and-percentages", "Interest and news", "entry", _pct_year),
    "pct-second": Kind("ratios-and-percentages", "Interest and news", "advanced", _pct_second),
    "pct-rate": Kind("ratios-and-percentages", "Interest and news", "intermediate", _pct_rate),
    "pct-points": Kind("ratios-and-percentages", "Interest and news", "intermediate", _pct_points),
    "pct-rare": Kind("ratios-and-percentages", "Interest and news", "intermediate", _pct_rare),
    "srf-value": Kind("surfaces-and-slopes", "Reading a surface", "entry", _srf_value),
    "srf-middle": Kind("surfaces-and-slopes", "Reading a surface", "entry", _srf_middle),
    "srf-cut": Kind("surfaces-and-slopes", "Reading a surface", "entry", _srf_cut),
    "srf-ring": Kind("surfaces-and-slopes", "Reading a surface", "entry", _srf_ring),
    "srf-shape": Kind("surfaces-and-slopes", "Reading a surface", "entry", _srf_shape, typed=False),
    "srf-path": Kind("surfaces-and-slopes", "Reading a surface", "intermediate", _srf_path),
    "srf-partial": Kind("surfaces-and-slopes", "Partial derivatives", "entry", _srf_partial),
    "srf-slope": Kind("surfaces-and-slopes", "Partial derivatives", "entry", _srf_slope),
    "srf-compass": Kind("surfaces-and-slopes", "Partial derivatives", "intermediate", _srf_compass),
    "srf-growth": Kind("surfaces-and-slopes", "Partial derivatives", "intermediate", _srf_growth),
    "srf-wave": Kind("surfaces-and-slopes", "Partial derivatives", "intermediate", _srf_wave),
    "srf-mixed": Kind("surfaces-and-slopes", "Partial derivatives", "intermediate", _srf_mixed),
    "srf-second": Kind("surfaces-and-slopes", "Partial derivatives", "intermediate", _srf_second),
    "srf-fits": Kind("surfaces-and-slopes", "Partial derivatives", "advanced", _srf_fits),
    "srf-touch": Kind("surfaces-and-slopes", "Planes and errors", "intermediate", _srf_touch),
    "srf-plane": Kind("surfaces-and-slopes", "Planes and errors", "entry", _srf_plane),
    "srf-nearby": Kind("surfaces-and-slopes", "Planes and errors", "intermediate", _srf_nearby),
    "srf-error": Kind("surfaces-and-slopes", "Planes and errors", "intermediate", _srf_error),
    "srf-percent": Kind("surfaces-and-slopes", "Planes and errors", "intermediate", _srf_percent),
    "srf-normal": Kind("surfaces-and-slopes", "Planes and errors", "intermediate", _srf_normal),
    "srf-arrow": Kind("surfaces-and-slopes", "The gradient", "entry", _srf_arrow),
    "srf-three": Kind("surfaces-and-slopes", "The gradient", "intermediate", _srf_three),
    "srf-steepest": Kind("surfaces-and-slopes", "The gradient", "entry", _srf_steepest),
    "srf-toward": Kind("surfaces-and-slopes", "The gradient", "intermediate", _srf_toward),
    "srf-climb": Kind("surfaces-and-slopes", "The gradient", "intermediate", _srf_climb),
    "srf-angle": Kind("surfaces-and-slopes", "The gradient", "entry", _srf_angle),
    "srf-flat": Kind("surfaces-and-slopes", "The gradient", "intermediate", _srf_flat),
    "srf-level": Kind("surfaces-and-slopes", "The gradient", "intermediate", _srf_level),
    "srf-tangent": Kind("surfaces-and-slopes", "The gradient", "intermediate", _srf_tangent),
    "srf-ball": Kind("surfaces-and-slopes", "The gradient", "intermediate", _srf_ball),
    "srf-walk": Kind("surfaces-and-slopes", "Paths and equations", "entry", _srf_walk),
    "srf-time": Kind("surfaces-and-slopes", "Paths and equations", "intermediate", _srf_time),
    "srf-sides": Kind("surfaces-and-slopes", "Paths and equations", "intermediate", _srf_sides),
    "srf-curve": Kind("surfaces-and-slopes", "Paths and equations", "intermediate", _srf_curve),
    "srf-implicit": Kind("surfaces-and-slopes", "Paths and equations", "advanced", _srf_implicit),
    "srf-step": Kind("surfaces-and-slopes", "Paths and equations", "intermediate", _srf_step),
    "pks-coupled": Kind("peaks-and-valleys", "Level places", "intermediate", _pks_coupled),
    "pks-product": Kind("peaks-and-valleys", "Level places", "entry", _pks_product),
    "pks-cubes": Kind("peaks-and-valleys", "Level places", "intermediate", _pks_cubes),
    "pks-count": Kind("peaks-and-valleys", "Level places", "intermediate", _pks_count),
    "pks-height": Kind("peaks-and-valleys", "Level places", "intermediate", _pks_height),
    "pks-three": Kind("peaks-and-valleys", "Level places", "entry", _pks_three),
    "pks-number": Kind("peaks-and-valleys", "Peak, valley or pass", "entry", _pks_number),
    "pks-verdict-of": Kind("peaks-and-valleys", "Peak, valley or pass", "entry", _pks_verdict_of, typed=False),
    "pks-quadratic": Kind("peaks-and-valleys", "Peak, valley or pass", "intermediate", _pks_quadratic, typed=False),
    "pks-which": Kind("peaks-and-valleys", "Peak, valley or pass", "intermediate", _pks_which),
    "pks-spot": Kind("peaks-and-valleys", "Peak, valley or pass", "intermediate", _pks_spot),
    "pks-border": Kind("peaks-and-valleys", "Peak, valley or pass", "advanced", _pks_border),
    "pks-diagonal": Kind("peaks-and-valleys", "Peak, valley or pass", "intermediate", _pks_diagonal),
    "pks-leftover": Kind("peaks-and-valleys", "Squares and stand-ins", "intermediate", _pks_leftover),
    "pks-lowest": Kind("peaks-and-valleys", "Squares and stand-ins", "intermediate", _pks_lowest),
    "pks-zeros": Kind("peaks-and-valleys", "Squares and stand-ins", "entry", _pks_zeros),
    "pks-standin": Kind("peaks-and-valleys", "Squares and stand-ins", "intermediate", _pks_standin),
    "pks-exponential": Kind("peaks-and-valleys", "Squares and stand-ins", "intermediate", _pks_exponential),
    "pks-mean": Kind("peaks-and-valleys", "Closest and best", "entry", _pks_mean),
    "pks-origin": Kind("peaks-and-valleys", "Closest and best", "intermediate", _pks_origin),
    "pks-line": Kind("peaks-and-valleys", "Closest and best", "advanced", _pks_line),
    "pks-plane": Kind("peaks-and-valleys", "Closest and best", "intermediate", _pks_plane),
    "pks-far": Kind("peaks-and-valleys", "Closest and best", "intermediate", _pks_far),
    "pks-houses": Kind("peaks-and-valleys", "Closest and best", "entry", _pks_houses),
    "pks-share": Kind("peaks-and-valleys", "Closest and best", "entry", _pks_share),
    "pks-box": Kind("peaks-and-valleys", "Closest and best", "intermediate", _pks_box),
    "pks-profit": Kind("peaks-and-valleys", "Closest and best", "intermediate", _pks_profit),
    "pks-corner": Kind("peaks-and-valleys", "Regions and rules", "entry", _pks_corner),
    "pks-outside": Kind("peaks-and-valleys", "Regions and rules", "intermediate", _pks_outside),
    "pks-dot": Kind("peaks-and-valleys", "Regions and rules", "intermediate", _pks_dot),
    "pks-circle": Kind("peaks-and-valleys", "Regions and rules", "intermediate", _pks_circle),
    "pks-rim": Kind("peaks-and-valleys", "Regions and rules", "advanced", _pks_rim),
    "pks-rope": Kind("peaks-and-valleys", "Regions and rules", "intermediate", _pks_rope),
    "pks-nearest": Kind("peaks-and-valleys", "Regions and rules", "intermediate", _pks_nearest),
    "pks-touch": Kind("peaks-and-valleys", "Regions and rules", "intermediate", _pks_touch),
    "pks-price": Kind("peaks-and-valleys", "Regions and rules", "entry", _pks_price),
    "pks-lambda": Kind("peaks-and-valleys", "Regions and rules", "advanced", _pks_lambda),
    "pks-sphere": Kind("peaks-and-valleys", "Regions and rules", "advanced", _pks_sphere),
    "pks-equations": Kind("peaks-and-valleys", "Regions and rules", "entry", _pks_equations),
    "pks-step": Kind("peaks-and-valleys", "Small steps down", "entry", _pks_step),
    "pks-factor": Kind("peaks-and-valleys", "Small steps down", "intermediate", _pks_factor),
    "pks-limit": Kind("peaks-and-valleys", "Small steps down", "advanced", _pks_limit),
    "pks-halves": Kind("peaks-and-valleys", "Small steps down", "intermediate", _pks_halves),
    "vol-box": Kind("double-and-triple-integrals", "Boxes and slices", "entry", _vol_box),
    "vol-four": Kind("double-and-triple-integrals", "Boxes and slices", "intermediate", _vol_four),
    "vol-inner": Kind("double-and-triple-integrals", "Boxes and slices", "entry", _vol_inner),
    "vol-rect": Kind("double-and-triple-integrals", "Boxes and slices", "entry", _vol_rect),
    "vol-powers": Kind("double-and-triple-integrals", "Boxes and slices", "intermediate", _vol_powers),
    "vol-zero": Kind("double-and-triple-integrals", "Boxes and slices", "intermediate", _vol_zero),
    "vol-split": Kind("double-and-triple-integrals", "Boxes and slices", "entry", _vol_split),
    "vol-triangle": Kind("double-and-triple-integrals", "Regions and orders", "intermediate", _vol_triangle),
    "vol-between": Kind("double-and-triple-integrals", "Regions and orders", "intermediate", _vol_between),
    "vol-area": Kind("double-and-triple-integrals", "Regions and orders", "intermediate", _vol_area),
    "vol-border": Kind("double-and-triple-integrals", "Regions and orders", "entry", _vol_border),
    "vol-pyramid": Kind("double-and-triple-integrals", "Regions and orders", "intermediate", _vol_pyramid),
    "vol-swap-line": Kind("double-and-triple-integrals", "Regions and orders", "entry", _vol_swap_line),
    "vol-swap-curve": Kind("double-and-triple-integrals", "Regions and orders", "intermediate", _vol_swap_curve),
    "vol-swap-done": Kind("double-and-triple-integrals", "Regions and orders", "advanced", _vol_swap_done),
    "vol-average": Kind("double-and-triple-integrals", "Averages and balance", "entry", _vol_average),
    "vol-plane": Kind("double-and-triple-integrals", "Averages and balance", "entry", _vol_plane),
    "vol-mean-product": Kind("double-and-triple-integrals", "Averages and balance", "intermediate", _vol_mean_product),
    "vol-mass": Kind("double-and-triple-integrals", "Averages and balance", "intermediate", _vol_mass),
    "vol-corners": Kind("double-and-triple-integrals", "Averages and balance", "entry", _vol_corners),
    "vol-heavy": Kind("double-and-triple-integrals", "Averages and balance", "intermediate", _vol_heavy),
    "vol-spin": Kind("double-and-triple-integrals", "Averages and balance", "entry", _vol_spin),
    "vol-axis": Kind("double-and-triple-integrals", "Averages and balance", "intermediate", _vol_axis),
    "vol-polar": Kind("double-and-triple-integrals", "Round regions", "entry", _vol_polar),
    "vol-disk": Kind("double-and-triple-integrals", "Round regions", "intermediate", _vol_disk),
    "vol-hill": Kind("double-and-triple-integrals", "Round regions", "intermediate", _vol_hill),
    "vol-ring": Kind("double-and-triple-integrals", "Round regions", "intermediate", _vol_ring),
    "vol-slice": Kind("double-and-triple-integrals", "Round regions", "intermediate", _vol_slice),
    "vol-edge": Kind("double-and-triple-integrals", "Round regions", "intermediate", _vol_edge),
    "vol-bell": Kind("double-and-triple-integrals", "Round regions", "advanced", _vol_bell),
    "vol-petal": Kind("double-and-triple-integrals", "Round regions", "advanced", _vol_petal),
    "vol-brick": Kind("double-and-triple-integrals", "Solids", "entry", _vol_brick),
    "vol-bowl": Kind("double-and-triple-integrals", "Solids", "intermediate", _vol_bowl),
    "vol-can": Kind("double-and-triple-integrals", "Solids", "intermediate", _vol_can),
    "vol-drill": Kind("double-and-triple-integrals", "Solids", "advanced", _vol_drill),
    "vol-shell": Kind("double-and-triple-integrals", "Solids", "entry", _vol_shell),
    "vol-layers": Kind("double-and-triple-integrals", "Solids", "advanced", _vol_layers),
    "vol-scoop": Kind("double-and-triple-integrals", "Solids", "advanced", _vol_scoop),
    "vol-far": Kind("double-and-triple-integrals", "New coordinates", "entry", _vol_far),
    "vol-jacobian": Kind("double-and-triple-integrals", "New coordinates", "intermediate", _vol_jacobian),
    "vol-ellipse": Kind("double-and-triple-integrals", "New coordinates", "entry", _vol_ellipse),
    "vol-bent": Kind("double-and-triple-integrals", "New coordinates", "advanced", _vol_bent),
    "vol-undo": Kind("double-and-triple-integrals", "New coordinates", "advanced", _vol_undo),
    "vol-which": Kind("double-and-triple-integrals", "New coordinates", "entry", _vol_which, typed=False),
    "fld-place": Kind("curves-and-vector-fields", "Paths in space", "entry", _fld_place),
    "fld-velocity": Kind("curves-and-vector-fields", "Paths in space", "entry", _fld_velocity),
    "fld-accel": Kind("curves-and-vector-fields", "Paths in space", "intermediate", _fld_accel),
    "fld-speed": Kind("curves-and-vector-fields", "Paths in space", "entry", _fld_speed),
    "fld-helix": Kind("curves-and-vector-fields", "Paths in space", "intermediate", _fld_helix),
    "fld-line": Kind("curves-and-vector-fields", "Paths in space", "intermediate", _fld_line),
    "fld-square": Kind("curves-and-vector-fields", "Paths in space", "advanced", _fld_square),
    "fld-way": Kind("curves-and-vector-fields", "Length and bends", "entry", _fld_way),
    "fld-turns": Kind("curves-and-vector-fields", "Length and bends", "intermediate", _fld_turns),
    "fld-cubic": Kind("curves-and-vector-fields", "Length and bends", "advanced", _fld_cubic),
    "fld-thread": Kind("curves-and-vector-fields", "Length and bends", "intermediate", _fld_thread),
    "fld-circle": Kind("curves-and-vector-fields", "Length and bends", "entry", _fld_circle),
    "fld-bend": Kind("curves-and-vector-fields", "Length and bends", "intermediate", _fld_bend),
    "fld-coil": Kind("curves-and-vector-fields", "Length and bends", "advanced", _fld_coil),
    "fld-side": Kind("curves-and-vector-fields", "Length and bends", "intermediate", _fld_side),
    "fld-along": Kind("curves-and-vector-fields", "Length and bends", "advanced", _fld_along),
    "fld-wire": Kind("curves-and-vector-fields", "Along a wire", "intermediate", _fld_wire),
    "fld-arch": Kind("curves-and-vector-fields", "Along a wire", "intermediate", _fld_arch),
    "fld-mean": Kind("curves-and-vector-fields", "Along a wire", "intermediate", _fld_mean),
    "fld-arrow": Kind("curves-and-vector-fields", "Fields and work", "entry", _fld_arrow),
    "fld-uphill": Kind("curves-and-vector-fields", "Fields and work", "intermediate", _fld_uphill),
    "fld-steady": Kind("curves-and-vector-fields", "Fields and work", "entry", _fld_steady),
    "fld-curved": Kind("curves-and-vector-fields", "Fields and work", "intermediate", _fld_curved),
    "fld-whirl": Kind("curves-and-vector-fields", "Fields and work", "intermediate", _fld_whirl),
    "fld-corner": Kind("curves-and-vector-fields", "Fields and work", "intermediate", _fld_corner),
    "fld-loop": Kind("curves-and-vector-fields", "Fields and work", "entry", _fld_loop),
    "fld-ends": Kind("curves-and-vector-fields", "Hidden hills", "entry", _fld_ends),
    "fld-which": Kind("curves-and-vector-fields", "Hidden hills", "intermediate", _fld_which, typed=False),
    "fld-match": Kind("curves-and-vector-fields", "Hidden hills", "intermediate", _fld_match),
    "fld-hill": Kind("curves-and-vector-fields", "Hidden hills", "intermediate", _fld_hill),
    "fld-hill-space": Kind("curves-and-vector-fields", "Hidden hills", "advanced", _fld_hill_space),
    "fld-slide": Kind("curves-and-vector-fields", "Hidden hills", "intermediate", _fld_slide),
    "fld-spring": Kind("curves-and-vector-fields", "Hidden hills", "intermediate", _fld_spring),
    "fld-force": Kind("curves-and-vector-fields", "Hidden hills", "advanced", _fld_force),
    "fld-div": Kind("curves-and-vector-fields", "Sources and whirls", "entry", _fld_div),
    "fld-curl": Kind("curves-and-vector-fields", "Sources and whirls", "entry", _fld_curl),
    "fld-div-at": Kind("curves-and-vector-fields", "Sources and whirls", "intermediate", _fld_div_at),
    "fld-div-rule": Kind("curves-and-vector-fields", "Sources and whirls", "intermediate", _fld_div_rule),
    "fld-curl-at": Kind("curves-and-vector-fields", "Sources and whirls", "advanced", _fld_curl_at),
    "fld-wheel": Kind("curves-and-vector-fields", "Sources and whirls", "intermediate", _fld_wheel),
    "fld-sign": Kind("curves-and-vector-fields", "Sources and whirls", "entry", _fld_sign, typed=False),
    "flw-wind": Kind("flux-and-the-big-theorems", "Across a curve", "entry", _flw_wind),
    "flw-turn": Kind("flux-and-the-big-theorems", "Across a curve", "entry", _flw_turn),
    "flw-round": Kind("flux-and-the-big-theorems", "Across a curve", "intermediate", _flw_round),
    "flw-springs": Kind("flux-and-the-big-theorems", "Across a curve", "entry", _flw_springs),
    "flw-pond": Kind("flux-and-the-big-theorems", "Across a curve", "intermediate", _flw_pond),
    "flw-balance": Kind("flux-and-the-big-theorems", "Across a curve", "intermediate", _flw_balance),
    "flw-inside": Kind("flux-and-the-big-theorems", "Around the edge", "entry", _flw_inside),
    "flw-box": Kind("flux-and-the-big-theorems", "Around the edge", "entry", _flw_box),
    "flw-disk": Kind("flux-and-the-big-theorems", "Around the edge", "intermediate", _flw_disk),
    "flw-ring": Kind("flux-and-the-big-theorems", "Around the edge", "advanced", _flw_ring),
    "flw-winding": Kind("flux-and-the-big-theorems", "Around the edge", "intermediate", _flw_winding),
    "flw-grow": Kind("flux-and-the-big-theorems", "Around the edge", "advanced", _flw_grow),
    "flw-corners": Kind("flux-and-the-big-theorems", "Around the edge", "entry", _flw_corners),
    "flw-kite": Kind("flux-and-the-big-theorems", "Around the edge", "intermediate", _flw_kite),
    "flw-ellipse": Kind("flux-and-the-big-theorems", "Around the edge", "intermediate", _flw_ellipse),
    "flw-spot": Kind("flux-and-the-big-theorems", "Surfaces and normals", "entry", _flw_spot),
    "flw-normal": Kind("flux-and-the-big-theorems", "Surfaces and normals", "intermediate", _flw_normal),
    "flw-cross": Kind("flux-and-the-big-theorems", "Surfaces and normals", "advanced", _flw_cross),
    "flw-ball": Kind("flux-and-the-big-theorems", "Area and weight", "entry", _flw_ball),
    "flw-roof": Kind("flux-and-the-big-theorems", "Area and weight", "intermediate", _flw_roof),
    "flw-pipe": Kind("flux-and-the-big-theorems", "Area and weight", "entry", _flw_pipe),
    "flw-band": Kind("flux-and-the-big-theorems", "Area and weight", "intermediate", _flw_band),
    "flw-coat": Kind("flux-and-the-big-theorems", "Area and weight", "entry", _flw_coat),
    "flw-height": Kind("flux-and-the-big-theorems", "Area and weight", "advanced", _flw_height),
    "flw-net": Kind("flux-and-the-big-theorems", "Through a surface", "entry", _flw_net),
    "flw-slope": Kind("flux-and-the-big-theorems", "Through a surface", "intermediate", _flw_slope),
    "flw-globe": Kind("flux-and-the-big-theorems", "Through a surface", "intermediate", _flw_globe),
    "flw-side": Kind("flux-and-the-big-theorems", "Through a surface", "intermediate", _flw_side),
    "flw-film": Kind("flux-and-the-big-theorems", "Films in a wire", "entry", _flw_film),
    "flw-dome": Kind("flux-and-the-big-theorems", "Films in a wire", "intermediate", _flw_dome),
    "flw-wire": Kind("flux-and-the-big-theorems", "Films in a wire", "advanced", _flw_wire),
    "flw-source": Kind("flux-and-the-big-theorems", "Films in a wire", "intermediate", _flw_source),
    "flw-solid": Kind("flux-and-the-big-theorems", "Closed boxes", "entry", _flw_solid),
    "flw-brick": Kind("flux-and-the-big-theorems", "Closed boxes", "intermediate", _flw_brick),
    "flw-cubes": Kind("flux-and-the-big-theorems", "Closed boxes", "advanced", _flw_cubes),
    "flw-charges": Kind("flux-and-the-big-theorems", "Closed boxes", "entry", _flw_charges),
    "flw-planet": Kind("flux-and-the-big-theorems", "Closed boxes", "intermediate", _flw_planet),
    "flw-lap": Kind("flux-and-the-big-theorems", "Closed boxes", "entry", _flw_lap),
    "flw-lap-at": Kind("flux-and-the-big-theorems", "Closed boxes", "intermediate", _flw_lap_at),
    "flw-theorem": Kind("flux-and-the-big-theorems", "Closed boxes", "entry", _flw_theorem, typed=False),
    "rnd-abs": Kind("rounding-and-errors", "Errors and digits", "entry", _rnd_abs),
    "rnd-rel": Kind("rounding-and-errors", "Errors and digits", "entry", _rnd_rel),
    "rnd-bound": Kind("rounding-and-errors", "Errors and digits", "intermediate", _rnd_bound),
    "rnd-count": Kind("rounding-and-errors", "Errors and digits", "entry", _rnd_count),
    "rnd-small": Kind("rounding-and-errors", "Errors and digits", "intermediate", _rnd_small),
    "rnd-large": Kind("rounding-and-errors", "Errors and digits", "entry", _rnd_large),
    "rnd-read": Kind("rounding-and-errors", "Base two", "entry", _rnd_read),
    "rnd-write": Kind("rounding-and-errors", "Base two", "intermediate", _rnd_write),
    "rnd-ends": Kind("rounding-and-errors", "Base two", "entry", _rnd_ends, typed=False),
    "rnd-place": Kind("rounding-and-errors", "Base two", "entry", _rnd_place),
    "rnd-exponent": Kind("rounding-and-errors", "Numbers in a computer", "entry", _rnd_exponent),
    "rnd-front": Kind("rounding-and-errors", "Numbers in a computer", "intermediate", _rnd_front),
    "rnd-bias": Kind("rounding-and-errors", "Numbers in a computer", "intermediate", _rnd_bias),
    "rnd-gap": Kind("rounding-and-errors", "Numbers in a computer", "intermediate", _rnd_gap),
    "rnd-toy-gap": Kind("rounding-and-errors", "Numbers in a computer", "intermediate", _rnd_toy_gap),
    "rnd-add": Kind("rounding-and-errors", "The small machine", "entry", _rnd_add),
    "rnd-lost": Kind("rounding-and-errors", "The small machine", "intermediate", _rnd_lost),
    "rnd-first": Kind("rounding-and-errors", "The small machine", "intermediate", _rnd_first),
    "rnd-mul": Kind("rounding-and-errors", "The small machine", "intermediate", _rnd_mul),
    "rnd-even": Kind("rounding-and-errors", "The small machine", "entry", _rnd_even),
    "rnd-cancel": Kind("rounding-and-errors", "The small machine", "intermediate", _rnd_cancel),
    "rnd-clever": Kind("rounding-and-errors", "Better ways", "intermediate", _rnd_clever),
    "rnd-squares": Kind("rounding-and-errors", "Better ways", "entry", _rnd_squares),
    "rnd-vieta": Kind("rounding-and-errors", "Better ways", "intermediate", _rnd_vieta),
    "rnd-horner": Kind("rounding-and-errors", "Better ways", "intermediate", _rnd_horner),
    "rnd-horner-step": Kind("rounding-and-errors", "Better ways", "intermediate", _rnd_horner_step),
    "rnd-work": Kind("rounding-and-errors", "Better ways", "entry", _rnd_work),
    "rnd-bag": Kind("rounding-and-errors", "Better ways", "advanced", _rnd_bag),
    "rnd-power": Kind("rounding-and-errors", "How errors grow", "entry", _rnd_power),
    "rnd-diff": Kind("rounding-and-errors", "How errors grow", "intermediate", _rnd_diff),
    "rnd-lose": Kind("rounding-and-errors", "How errors grow", "intermediate", _rnd_lose),
    "rnd-grow": Kind("rounding-and-errors", "How errors grow", "entry", _rnd_grow),
    "rnd-stable": Kind("rounding-and-errors", "How errors grow", "entry", _rnd_stable, typed=False),
    "rnd-slope": Kind("rounding-and-errors", "How errors grow", "intermediate", _rnd_slope),
    "rnd-best": Kind("rounding-and-errors", "How errors grow", "advanced", _rnd_best),
    "rnd-order": Kind("rounding-and-errors", "How errors grow", "intermediate", _rnd_order),
    "rnd-faster": Kind("rounding-and-errors", "How errors grow", "entry", _rnd_faster),
    "slv-value": Kind("solving-step-by-step", "Find the bracket", "entry", _slv_value),
    "slv-between": Kind("solving-step-by-step", "Find the bracket", "entry", _slv_between),
    "slv-changes": Kind("solving-step-by-step", "Find the bracket", "entry", _slv_changes),
    "slv-middle": Kind("solving-step-by-step", "Cut in half", "entry", _slv_middle),
    "slv-half": Kind("solving-step-by-step", "Cut in half", "entry", _slv_half, typed=False),
    "slv-cuts": Kind("solving-step-by-step", "Cut in half", "intermediate", _slv_cuts),
    "slv-length": Kind("solving-step-by-step", "Cut in half", "entry", _slv_length),
    "slv-line": Kind("solving-step-by-step", "Lines and tangents", "intermediate", _slv_line),
    "slv-root": Kind("solving-step-by-step", "Lines and tangents", "entry", _slv_root),
    "slv-tangent": Kind("solving-step-by-step", "Lines and tangents", "entry", _slv_tangent),
    "slv-cube": Kind("solving-step-by-step", "Lines and tangents", "intermediate", _slv_cube),
    "slv-divide": Kind("solving-step-by-step", "Lines and tangents", "intermediate", _slv_divide),
    "slv-secant": Kind("solving-step-by-step", "Lines and tangents", "intermediate", _slv_secant),
    "slv-secant-root": Kind("solving-step-by-step", "Lines and tangents", "intermediate", _slv_secant_root),
    "slv-level": Kind("solving-step-by-step", "Lines and tangents", "intermediate", _slv_level),
    "slv-double": Kind("solving-step-by-step", "Lines and tangents", "intermediate", _slv_double),
    "slv-digits": Kind("solving-step-by-step", "How fast?", "entry", _slv_digits),
    "slv-square": Kind("solving-step-by-step", "How fast?", "intermediate", _slv_square),
    "slv-order": Kind("solving-step-by-step", "How fast?", "intermediate", _slv_order),
    "slv-part": Kind("solving-step-by-step", "How fast?", "intermediate", _slv_part),
    "slv-steps": Kind("solving-step-by-step", "How fast?", "intermediate", _slv_steps),
    "slv-rest": Kind("solving-step-by-step", "How fast?", "advanced", _slv_rest),
    "slv-tolerance": Kind("solving-step-by-step", "How fast?", "entry", _slv_tolerance),
    "slv-flat": Kind("solving-step-by-step", "How fast?", "intermediate", _slv_flat),
    "slv-round": Kind("solving-step-by-step", "Round and round", "entry", _slv_round),
    "slv-fixed": Kind("solving-step-by-step", "Round and round", "intermediate", _slv_fixed),
    "slv-settles": Kind("solving-step-by-step", "Round and round", "entry", _slv_settles, typed=False),
    "slv-other-way": Kind("solving-step-by-step", "Round and round", "intermediate", _slv_other_way),
    "slv-damp": Kind("solving-step-by-step", "Round and round", "advanced", _slv_damp),
    "slv-jump": Kind("solving-step-by-step", "Round and round", "advanced", _slv_jump),
    "slv-golden": Kind("solving-step-by-step", "Round and round", "entry", _slv_golden),
    "slv-deflate": Kind("solving-step-by-step", "Polynomials and systems", "intermediate", _slv_deflate),
    "slv-other-zero": Kind("solving-step-by-step", "Polynomials and systems", "intermediate", _slv_other_zero),
    "slv-remainder": Kind("solving-step-by-step", "Polynomials and systems", "entry", _slv_remainder),
    "slv-pivot": Kind("solving-step-by-step", "Polynomials and systems", "entry", _slv_pivot),
    "slv-factor": Kind("solving-step-by-step", "Polynomials and systems", "entry", _slv_factor),
    "slv-work": Kind("solving-step-by-step", "Polynomials and systems", "intermediate", _slv_work),
    "slv-jacobi": Kind("solving-step-by-step", "Polynomials and systems", "intermediate", _slv_jacobi),
    "slv-seidel": Kind("solving-step-by-step", "Polynomials and systems", "intermediate", _slv_seidel),
    "slv-strong": Kind("solving-step-by-step", "Polynomials and systems", "entry", _slv_strong, typed=False),
    "crv-value": Kind("curves-through-points", "Between two points", "entry", _crv_value),
    "crv-part": Kind("curves-through-points", "Between two points", "entry", _crv_part),
    "crv-back": Kind("curves-through-points", "Between two points", "intermediate", _crv_back),
    "crv-mix": Kind("curves-through-points", "Between two points", "entry", _crv_mix),
    "crv-block": Kind("curves-through-points", "One curve through all", "entry", _crv_block),
    "crv-block-at": Kind("curves-through-points", "One curve through all", "intermediate", _crv_block_at),
    "crv-divided": Kind("curves-through-points", "One curve through all", "entry", _crv_divided),
    "crv-second-step": Kind("curves-through-points", "One curve through all", "intermediate", _crv_second_step),
    "crv-newton": Kind("curves-through-points", "One curve through all", "intermediate", _crv_newton),
    "crv-degree": Kind("curves-through-points", "One curve through all", "entry", _crv_degree),
    "crv-neville": Kind("curves-through-points", "One curve through all", "intermediate", _crv_neville),
    "crv-parabola": Kind("curves-through-points", "One curve through all", "advanced", _crv_parabola),
    "crv-product": Kind("curves-through-points", "How far off?", "entry", _crv_product),
    "crv-limit": Kind("curves-through-points", "How far off?", "intermediate", _crv_limit),
    "crv-table": Kind("curves-through-points", "How far off?", "intermediate", _crv_table),
    "crv-step": Kind("curves-through-points", "How far off?", "advanced", _crv_step),
    "crv-edge": Kind("curves-through-points", "How far off?", "advanced", _crv_edge),
    "crv-smallest": Kind("curves-through-points", "How far off?", "intermediate", _crv_smallest),
    "crv-outside": Kind("curves-through-points", "How far off?", "entry", _crv_outside),
    "crv-forecast": Kind("curves-through-points", "How far off?", "entry", _crv_forecast),
    "crv-beyond": Kind("curves-through-points", "How far off?", "entry", _crv_beyond, typed=False),
    "crv-dots": Kind("curves-through-points", "Pieces", "entry", _crv_dots),
    "crv-finer": Kind("curves-through-points", "Pieces", "intermediate", _crv_finer),
    "crv-many": Kind("curves-through-points", "Pieces", "intermediate", _crv_many),
    "crv-find": Kind("curves-through-points", "Pieces", "intermediate", _crv_find),
    "crv-soft": Kind("curves-through-points", "Pieces", "intermediate", _crv_soft),
    "crv-slope": Kind("curves-through-points", "Pieces", "entry", _crv_slope),
    "crv-hermite": Kind("curves-through-points", "Pieces", "advanced", _crv_hermite),
    "crv-unknown": Kind("curves-through-points", "Splines", "entry", _crv_unknown),
    "crv-seam": Kind("curves-through-points", "Splines", "intermediate", _crv_seam),
    "crv-bend": Kind("curves-through-points", "Splines", "intermediate", _crv_bend),
    "crv-right-side": Kind("curves-through-points", "Splines", "intermediate", _crv_right_side),
    "crv-clamped": Kind("curves-through-points", "Splines", "advanced", _crv_clamped),
    "crv-hill": Kind("curves-through-points", "Splines", "advanced", _crv_hill),
    "crv-half": Kind("curves-through-points", "Pulled curves", "intermediate", _crv_half),
    "crv-four": Kind("curves-through-points", "Pulled curves", "intermediate", _crv_four),
    "crv-weight": Kind("curves-through-points", "Pulled curves", "intermediate", _crv_weight),
    "crv-start": Kind("curves-through-points", "Pulled curves", "entry", _crv_start),
    "crv-cast": Kind("curves-through-points", "Pulled curves", "entry", _crv_cast),
    "crv-joint": Kind("curves-through-points", "Pulled curves", "entry", _crv_joint),
    "crv-mixes": Kind("curves-through-points", "Pulled curves", "intermediate", _crv_mixes),
    "crv-hide": Kind("curves-through-points", "Which curve?", "intermediate", _crv_hide),
    "crv-choose": Kind("curves-through-points", "Which curve?", "entry", _crv_choose),
    "crv-which": Kind("curves-through-points", "Which curve?", "entry", _crv_which, typed=False),
    "angle-letter": Kind("angles", "Angles with a letter", "advanced", _angle_letter),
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
        for key in ("match", "form", "language"):
            if key in made:
                question[key] = made[key]
    else:
        wrong = [w for w in dict.fromkeys(rng.shuffled(made["wrong"]) + made.get("more", [])) if w != made["right"]][:3]
        texts = rng.shuffled([made["right"], *wrong])
        question["choices"] = [{"id": "ABCD"[i], "text": text} for i, text in enumerate(texts)]
        question["answer"] = "ABCD"[texts.index(made["right"])]
    for key in ("code", "graph"):
        if key in made:
            question[key] = made[key]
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
    return Deck(id=f"generated-{about.id}", title=about.title, description=about.about, tags=("generated", about.tag),
                questions=questions)
