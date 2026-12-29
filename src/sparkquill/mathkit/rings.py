"""Rings: clocks that add and multiply, whole numbers with i in them, and polynomials over a clock.

A Gaussian whole number is a pair, 3 + 2i is ``(3, 2)``. A polynomial over a clock is a list of numbers from 0 to n - 1, the constant first.
A function gives back its value, the steps in words, a note and a table. The value is a text that is read as math, a list of such texts,
``("set", [...])`` or ``("word", "...")``. Mirrored in web/assets/js/core/math/rings.js.
"""
from __future__ import annotations

import itertools
import math

from ..errors import MathDomainError, MathLimitError
from .numbers import factorize
from .symmetry import _listed, _s

MAX_CLOCK = 200         # numbers of a clock that adds and multiplies
MAX_PRIME = 100         # of a clock for polynomials
MAX_POWER = 60          # of a polynomial
MAX_PART = 1_000_000    # of a Gaussian whole number
MAX_LIST = 2000         # polynomials that are tried one by one
MAX_TABLE = 16          # members of a ring whose table is written down
MAX_SHOWN = 40

Poly = list
Gauss = tuple


def _say(text: str) -> tuple:
    return text, None


def _some(xs, most: int = MAX_SHOWN) -> str:
    xs = [str(x) for x in xs]
    return ", ".join(xs[:most]) + (", ..." if len(xs) > most else "")


def _is_prime(n: int) -> bool:
    return n > 1 and all(n % d for d in range(2, math.isqrt(n) + 1))


# --- clocks -------------------------------------------------------------------

def _clock(n: int) -> None:
    if not 2 <= n <= MAX_CLOCK:
        raise MathLimitError(f"The clock can have from 2 to {MAX_CLOCK} numbers here.")


def _split(n: int) -> str:
    return " * ".join(str(p) if k == 1 else f"{p}^{k}" for p, k in factorize(n))


def ring(n: int) -> tuple:
    _clock(n)
    kinds = [
        ("units", [a for a in range(n) if math.gcd(a, n) == 1]),
        ("zero divisors", [a for a in range(1, n) if math.gcd(a, n) > 1]),
        ("a power is 0", [a for a in range(n) if pow(a, 8, n) == 0]),
        ("its own square", [a for a in range(n) if a * a % n == a]),
    ]
    table = {"head": ["Members", "How many", "Which"], "rows": [[what, str(len(xs)), _some(xs) or "none"] for what, xs in kinds]}
    if _is_prime(n):
        return ("word", "a field"), [_say(f"{n} is a prime number. So every number except 0 shares no factor with it, and has a partner that makes 1.")], "", table
    p = factorize(n)[0][0]
    return ("word", "not a field"), [_say(f"{n} = {p} * {n // p}. So {p} times {n // p} is 0 on this clock, though neither of them is 0.")], "", table


def zero_divisors(n: int) -> tuple:
    _clock(n)
    found = [a for a in range(1, n) if math.gcd(a, n) > 1]
    if not found:
        return ("word", "none"), [_say(f"{n} is a prime number. If it divides a product, it divides one of the factors.")], ""
    rows = [[str(a), str(n // math.gcd(a, n)), str(a * n // math.gcd(a, n))] for a in found[:MAX_SHOWN]]
    return ("set", found), [_say(f"These are the numbers from 1 to {n - 1} that share a factor with {n}."), _say(f"To make 0 with a, divide {n} by the factor that they share.")], \
        f"There are {len(found)}." if len(found) > 1 else "There's only one.", {"head": ["a", "b", "a * b"], "rows": rows}


def idempotents(n: int) -> tuple:
    _clock(n)
    found = [a for a in range(n) if a * a % n == a]
    parts = [p ** k for p, k in factorize(n)]
    if len(parts) == 1:
        return ("set", found), [_say(f"{n} is a power of a prime. a and a - 1 share no factor, so {n} divides a * (a - 1) only if it divides one of the two.")], "Only 0 and 1 are their own squares."
    rows = [[str(a), *(str(a % q) for q in parts)] for a in found]
    return ("set", found), [_say(f"Split the clock: {n} = {' * '.join(map(str, parts))}."), _say("On each small clock, only 0 and 1 are their own squares. Any mix of them gives one number on the large clock.")], \
        f"{_s(len(parts), 'part')} with 2 choices each make {len(found)}.", {"head": ["a", *(f"on Z_{q}" for q in parts)], "rows": rows}


# --- whole numbers with i -----------------------------------------------------

def _written(z: Gauss) -> str:
    a, b = z
    if not b:
        return str(a)
    with_i = {1: "i", -1: "-i"}.get(b, f"{b}i")
    return with_i if not a else f"{a} + {with_i}" if b > 0 else f"{a} - {with_i[1:]}"


def _norm(z: Gauss) -> int:
    return z[0] * z[0] + z[1] * z[1]


def _times(a: Gauss, b: Gauss) -> Gauss:
    return a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0]


def _nearest(a: int, n: int) -> int:
    return (2 * a + n) // (2 * n)


def _share(a: Gauss, b: Gauss) -> tuple[Gauss, Gauss]:
    """The nearest quotient and the rest."""
    top, n = _times(a, (b[0], -b[1])), _norm(b)
    q = _nearest(top[0], n), _nearest(top[1], n)
    back = _times(q, b)
    return q, (a[0] - back[0], a[1] - back[1])


def _first_quarter(z: Gauss) -> Gauss:
    """The one of z, iz, -z and -iz that has a positive real part and no negative imaginary part."""
    while z != (0, 0) and not (z[0] > 0 and z[1] >= 0):
        z = -z[1], z[0]
    return z


def _allowed(*zs: Gauss) -> None:
    if any(abs(x) > MAX_PART for z in zs for x in z):
        raise MathLimitError(f"The parts can go up to {MAX_PART} here.")


def _bracket(z: Gauss) -> str:
    return f"({_written(z)})"


def gauss_divide(a: Gauss, b: Gauss) -> tuple:
    _allowed(a, b)
    if b == (0, 0):
        raise MathDomainError("You can't divide by zero.")
    q, r = _share(a, b)
    n = _norm(b)
    top = _times(a, (b[0], -b[1]))
    steps = [_say(f"Make the bottom real: multiply top and bottom by {_written((b[0], -b[1]))}. That gives {_bracket(top)} / {n}."),
             _say(f"Round both parts to the nearest whole number: {_written(q)}."),
             _say(f"The rest is {_bracket(a)} - {_bracket(q)} * {_bracket(b)} = {_written(r)}.")]
    note = "It divides evenly." if r == (0, 0) else f"The norm of the rest is {_norm(r)}, less than {n}, the norm of {_written(b)}."
    return [_written(q), _written(r)], steps, f"The quotient, then the rest. {note}"


def gauss_gcd(a: Gauss, b: Gauss) -> tuple:
    _allowed(a, b)
    if a == b == (0, 0):
        raise MathDomainError("Everything divides 0, so there's no greatest common divisor.")
    steps = []
    while b != (0, 0):
        q, r = _share(a, b)
        steps.append(_say(f"{_written(a)} = {_bracket(q)} * {_bracket(b)} + {_bracket(r)}"))
        a, b = b, r
    g = _first_quarter(a)
    if g != a:
        steps.append(_say(f"The last rest that isn't 0 is {_written(a)}. Up to a unit, that's {_written(g)}."))
    return _written(g), steps, "They share no factor except the units." if g == (1, 0) else "1, i, -1 and -i divide everything. So the answer is only fixed up to these four."


def _two_parts(p: int) -> Gauss:
    """p = a^2 + b^2 with a >= b, for a prime that leaves the rest 1, divided by 4."""
    if p == 2:
        return 1, 1
    k = next(pow(c, (p - 1) // 4, p) for c in range(2, p) if pow(c, (p - 1) // 2, p) == p - 1)
    a, b = p, k     # k^2 + 1 is a multiple of p, and Euclid's way down passes the two parts.
    while b * b > p:
        a, b = b, a % b
    return max(b, a % b), min(b, a % b)


def _gauss_primes(z: Gauss) -> tuple[Gauss, list[tuple[Gauss, int]]]:
    found: list[tuple[Gauss, int]] = []
    for p, _ in factorize(_norm(z)):
        if p % 4 == 3:
            tries = [(p, 0)]
        else:
            a, b = _two_parts(p)
            tries = [(a, b)] if p == 2 else [(a, b), (b, a)]
        for q in tries:
            k = 0
            while _share(z, q)[1] == (0, 0):
                z, k = _share(z, q)[0], k + 1
            if k:
                found.append((q, k))
    return z, found


def gauss_factor(z: Gauss) -> tuple:
    _allowed(z)
    if z == (0, 0):
        raise MathDomainError("0 can't be written as a product of primes.")
    n = _norm(z)
    if n == 1:
        return _written(z), [_say("Its norm is 1. So it's a unit, and it has no prime factors.")], ""
    unit, found = _gauss_primes(z)
    found.sort(key=lambda f: f[0][1] > 0)     # whole numbers first
    parts = [(_bracket(q) if q[1] else str(q[0])) + (f"^{k}" if k > 1 else "") for q, k in found]
    front = {(1, 0): "", (-1, 0): "-"}.get(unit, _written(unit) + "*")
    steps = [_say(f"The norm is {n} = {_split(n)}. The norms of the prime factors multiply to it.")]
    for p, _ in factorize(n):
        some = [q for q, _ in found if _norm(q) in (p, p * p)]
        steps.append(_say(f"{p} leaves the rest 3, divided by 4. So it stays a prime number." if p % 4 == 3 else f"{p} = {_two_parts(p)[0]}^2 + {_two_parts(p)[1]}^2, so it splits. Here is {_listed([_written(q) for q in some])}."))
    prime = len(found) == 1 and found[0][1] == 1
    return front + "*".join(parts), steps, "It's a prime among these numbers." if prime else ""


def two_squares(n: int) -> tuple:
    if not 0 <= n <= MAX_PART:
        raise MathLimitError(f"From 0 to {MAX_PART}.")
    found = [(a, math.isqrt(n - a * a)) for a in range(math.isqrt(n // 2) + 1) if math.isqrt(n - a * a) ** 2 == n - a * a]
    steps = [] if n < 2 else [_say(f"{n} = {_split(n)}")]
    bad = [p for p, k in (factorize(n) if n > 1 else []) if p % 4 == 3 and k % 2]
    if bad:
        return ("word", "impossible"), [*steps, _say(f"{bad[0]} leaves the rest 3, divided by 4, and it's there an odd number of times. So it can't be done.")], ""
    steps.append(_say("Every prime number that leaves the rest 3, divided by 4, is there an even number of times. So it can be done."))
    return ("set", found), steps, "There's one way." if len(found) == 1 else f"There are {len(found)} ways."


# --- polynomials over a clock -------------------------------------------------

def _trim(p: Poly) -> Poly:
    p = list(p)
    while len(p) > 1 and p[-1] == 0:
        p.pop()
    return p


def _text(p: Poly, x: str) -> str:
    out = []
    for k in range(len(p) - 1, -1, -1):
        c = p[k]
        if c:
            power = "" if k == 0 else x if k == 1 else f"{x}^{k}"
            out.append(str(c) if not power else power if c == 1 else f"{c}{power}")
    return " + ".join(out) or "0"


def _mul(a: Poly, b: Poly, n: int) -> Poly:
    out = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        if x:
            for j, y in enumerate(b):
                out[i + j] = (out[i + j] + x * y) % n
    return _trim(out)


def _add(a: Poly, b: Poly, n: int, c: int = 1) -> Poly:
    """a + c * b"""
    return _trim([((a[i] if i < len(a) else 0) + c * (b[i] if i < len(b) else 0)) % n for i in range(max(len(a), len(b)))])


def _divide(a: Poly, b: Poly, n: int) -> tuple[Poly, Poly]:
    turn = pow(b[-1], -1, n)
    rest, out = list(a), [0] * max(1, len(a) - len(b) + 1)
    while len(rest) >= len(b) and rest != [0]:
        k = len(rest) - len(b)
        c = rest[-1] * turn % n
        out[k] = c
        for i, y in enumerate(b):
            rest[i + k] = (rest[i + k] - c * y) % n
        rest = _trim(rest)
    return _trim(out), rest


def _monic(p: Poly, n: int) -> Poly:
    turn = pow(p[-1], -1, n)
    return [c * turn % n for c in p]


def _common(a: Poly, b: Poly, n: int) -> Poly:
    while b != [0]:
        a, b = b, _divide(a, b, n)[1]
    return _monic(a, n) if a != [0] else a


def _fits(*ps: Poly) -> None:
    if any(len(p) > MAX_POWER + 1 for p in ps):
        raise MathLimitError(f"The powers can go up to {MAX_POWER} here.")


def _prime_clock(n: int, why: str) -> None:
    if not 2 <= n <= MAX_PRIME:
        raise MathLimitError(f"The clock can have from 2 to {MAX_PRIME} numbers here.")
    if not _is_prime(n):
        raise MathDomainError(f"{why}, so the clock needs a prime number of hours, and {n} isn't one.")


def poly_on_clock(p: Poly, n: int, x: str) -> tuple:
    _clock(n)
    _fits(p)
    out = _trim([c % n for c in p])
    return _text(out, x), [_say(f"Multiply everything out, and keep only the rests of the numbers, divided by {n}.")], \
        "Every number is 0 on this clock." if out == [0] else f"The degree is {len(out) - 1}."


def poly_divide(a: Poly, b: Poly, n: int, x: str) -> tuple:
    _fits(a, b)
    _prime_clock(n, "To divide, every number except 0 needs a partner")
    if b == [0]:
        raise MathDomainError("On this clock, the second polynomial is 0. You can't divide by it.")
    q, r = _divide(a, b, n)
    steps, rest = [], a
    while len(rest) >= len(b) and rest != [0]:
        k = len(rest) - len(b)
        one = [0] * k + [rest[-1] * pow(b[-1], -1, n) % n]
        rest = _add(rest, _mul(one, b, n), n, -1)
        steps.append(_say(f"Take away {_text(one, x)} times {_text(b, x)}. {_text(rest, x)} is left."))
    return [_text(q, x), _text(r, x)], steps[:12], f"The quotient, then the rest, with the numbers of Z_{n}." + (" It divides evenly." if r == [0] else "")


def poly_common(a: Poly, b: Poly, n: int, x: str) -> tuple:
    _fits(a, b)
    _prime_clock(n, "To divide, every number except 0 needs a partner")
    if a == b == [0]:
        raise MathDomainError("Everything divides 0, so there's no greatest common divisor.")
    f, g = a, b
    steps = []
    s, t = ([1], [0]), ([0], [1])   # s[0]*f + s[1]*g is a, and t[0]*f + t[1]*g is b
    while b != [0]:
        q, r = _divide(a, b, n)
        steps.append(_say(f"{_text(a, x)} = ({_text(q, x)}) * ({_text(b, x)}) + {_text(r, x)}"))
        a, b = b, r
        s, t = t, tuple(_add(u, _mul(q, v, n), n, -1) for u, v in zip(s, t))
    turn = [pow(a[-1], -1, n)]
    out, u, v = _mul(a, turn, n), _mul(s[0], turn, n), _mul(s[1], turn, n)
    if turn != [1]:
        steps.append(_say(f"Multiply by {turn[0]}, so that the first number is 1."))
    steps.append(_say(f"Going back up: {_text(out, x)} = ({_text(u, x)}) * ({_text(f, x)}) + ({_text(v, x)}) * ({_text(g, x)})"))
    return _text(out, x), steps, "They share no factor." if out == [1] else ""


def _halves(p: Poly, n: int) -> list[Poly]:
    """The factors of a monic polynomial in which no factor comes twice, found with Berlekamp's method."""
    d = len(p) - 1
    if d < 2:
        return [p] if d else []
    # The polynomials v with v^n = v, up to multiples of p: the null space of a matrix.
    rows, up = [], [1]
    step = _divide([0] * n + [1], p, n)[1]
    for i in range(d):
        row = [*up, *[0] * (d - len(up))]
        row[i] = (row[i] - 1) % n
        rows.append(row)
        up = _divide(_mul(up, step, n), p, n)[1]
    ways = [[int(i == j) for j in range(d)] for i in range(d)]
    done = 0
    for c in range(d):
        k = next((i for i in range(done, d) if rows[i][c]), None)
        if k is None:
            continue
        rows[done], rows[k], ways[done], ways[k] = rows[k], rows[done], ways[k], ways[done]
        turn = pow(rows[done][c], -1, n)
        for i in range(done + 1, d):
            m = rows[i][c] * turn % n
            if m:
                rows[i] = [(a - m * b) % n for a, b in zip(rows[i], rows[done])]
                ways[i] = [(a - m * b) % n for a, b in zip(ways[i], ways[done])]
        done += 1
    parts = [p]
    for v in ways[done:]:
        v = _trim(v)
        if len(v) == 1:
            continue
        new = []
        for q in parts:
            for c in range(n):
                g = _common(q, _add(v, [c], n, -1), n)
                if len(g) > 1:
                    new.append(g)
        parts = new
        if len(parts) == d - done:
            break
    return parts


def _factors(p: Poly, n: int) -> list[tuple[Poly, int]]:
    """The monic irreducible factors over a clock with a prime number of hours, the small ones first."""
    p = _monic(p, n)
    out: list[tuple[Poly, int]] = []
    if len(p) > 1:
        slope = _trim([c * k % n for k, c in enumerate(p)][1:])
        shared = p if slope == [0] else _common(p, slope, n)
        for q in _halves(_divide(p, shared, n)[0], n):
            k = 0
            while _divide(p, q, n)[1] == [0]:
                p, k = _divide(p, q, n)[0], k + 1
            out.append((q, k))
        if len(p) > 1:      # what's left is an n-th power
            out += [(q, k * n) for q, k in _factors(p[::n], n)]
    return sorted(out, key=lambda f: (len(f[0]), f[0][::-1]))


def _product(front: int, found: list[tuple[Poly, int]], x: str) -> str:
    parts = [(x if q == [0, 1] else f"({_text(q, x)})") + (f"^{k}" if k > 1 else "") for q, k in found]
    if len(found) == 1 and found[0][1] == 1 and front == 1:
        return _text(found[0][0], x)
    return " ".join(([str(front)] if front > 1 or not found else []) + parts)


def _zeros(p: Poly, n: int) -> list[int]:
    out = []
    for a in range(n):
        v = 0
        for c in reversed(p):
            v = (v * a + c) % n
        if v == 0:
            out.append(a)
    return out


def poly_factor(p: Poly, n: int, x: str) -> tuple:
    _fits(p)
    _prime_clock(n, "Factors are only clear if every number except 0 has a partner")
    if p == [0]:
        raise MathDomainError("On this clock, the polynomial is 0. It has no factors.")
    found = _factors(p, n)
    steps = []
    zeros = _zeros(p, n)
    if zeros and len(p) > 1:
        steps.append(_say(f"Try all {n} numbers. {'The zero is' if len(zeros) == 1 else 'The zeros are'} {_listed(zeros)}, and each zero a gives a factor {x} - a. On this clock, {x} - a is {x} + {n} - a."))
    elif len(p) > 1:
        steps.append(_say(f"Try all {n} numbers. None is a zero, so there's no factor of degree 1."))
    many = sum(k for _, k in found)
    if many == 1 and len(p) > 1:
        steps.append(_say("No smaller polynomial divides it."))
    elif many > 1:
        steps.append(_say(f"There are {many} factors, and none of them can be split again."))
    return _product(p[-1], found, x), steps, "It's irreducible." if many == 1 else ""


def poly_zeros(p: Poly, n: int, x: str) -> tuple:
    _clock(n)
    _fits(p)
    found = _zeros(p, n)
    steps = [_say(f"Put in every number from 0 to {n - 1}, and look at the rest, divided by {n}.")]
    note = ""
    if p != [0] and len(found) > len(p) - 1:
        note = f"That's more than the degree, {len(p) - 1}. It can happen because {n} isn't a prime number, so there are zero divisors."
    elif p == [0]:
        note = "On this clock, the polynomial is 0 everywhere."
    elif len(found) == n:
        note = "Every number is a zero, though the polynomial isn't 0. As functions, the two are the same."
    if not found:
        return ("word", "no zeros"), steps, note
    return ("set", found), steps, note


# --- irreducible --------------------------------------------------------------

def _eisenstein(p: Poly) -> int:
    """A prime that shows that a polynomial with whole numbers can't be factored, or 0."""
    g = 0
    for c in p[:-1]:
        g = math.gcd(g, c)
    if g < 2 or g > 10 ** 12:
        return 0
    return next((q for q, _ in factorize(g) if p[-1] % q and p[0] % (q * q)), 0)


def _moved(p: Poly, a: int) -> Poly:
    """p(x + a)"""
    out: Poly = [0]
    for c in reversed(p):
        out = [(out[i - 1] if i else 0) + a * (out[i] if i < len(out) else 0) for i in range(len(out) + 1)]
        out[0] += c
    return _trim(out)


def _said(p: Poly, x: str) -> str:
    """With numbers below zero, too."""
    out = ""
    for k in range(len(p) - 1, -1, -1):
        c = p[k]
        if c:
            size = _text([0] * k + [abs(c)], x)
            out += ("-" if c < 0 else "") + size if not out else (" - " if c < 0 else " + ") + size
    return out or "0"


def why_irreducible(p: Poly, x: str) -> list[tuple]:
    """Steps that show that a polynomial with whole numbers and no common factor is irreducible over the fractions."""
    if len(p) == 2:
        return [_say("Its degree is 1, so it can't be a product of two smaller ones.")]
    for a in (0, 1, -1, 2, -2, 3, -3):
        q = _moved(p, a)
        prime = _eisenstein(q)
        if prime:
            first = [] if not a else [_say(f"Put in {x} {'+' if a > 0 else '-'} {abs(a)} for {x}: {_said(q, x)}. If one of the two can be factored, so can the other.")]
            return [*first, _say(f"Eisenstein with the prime number {prime}: it divides every number except the first one, and {prime * prime} doesn't divide the last one.")]
    if len(p) < 5:
        return [_say("A factor would have the degree 1, and so there would be a zero."), _say("Only fractions made of a divisor of the last number over a divisor of the first one could be zeros. None of them is.")]
    for n in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31):
        if p[-1] % n:
            q = [c % n for c in p]
            if sum(k for _, k in _factors(q, n)) == 1:
                return [_say(f"Look at it on the clock Z_{n}: {_text(q, x)}. There, no smaller polynomial divides it."), _say("If it had factors with whole numbers, they would be factors on every clock, too.")]
    return [_say("All polynomials with whole numbers that could be a factor were tried. None divides it.")]


def irreducible_on_clock(p: Poly, n: int, x: str) -> tuple:
    _fits(p)
    _prime_clock(n, "Factors are only clear if every number except 0 has a partner")
    if len(p) < 2:
        raise MathDomainError("On this clock, only a number is left. The question is for polynomials of degree 1 and up.")
    found = _factors(p, n)
    if sum(k for _, k in found) == 1:
        why = "Its degree is 1, so it can't be a product of two smaller ones." if len(p) == 2 else "It has no zeros, and a factor of a polynomial of degree 2 or 3 always gives a zero." if len(p) < 5 else "No smaller polynomial divides it."
        return ("word", "irreducible"), [_say(why)], ""
    return ("word", "not irreducible"), [_say(f"{_text(p, x)} = {_product(p[-1], found, x)}")], ""


def _all_monic(n: int, d: int):
    for low in itertools.product(range(n), repeat=d):
        yield [*low[::-1], 1]


def _divisors(n: int) -> list[int]:
    return [d for d in range(1, n + 1) if n % d == 0]


def _sign(n: int) -> int:
    fs = factorize(n) if n > 1 else []
    return 0 if any(k > 1 for _, k in fs) else (-1) ** len(fs)


def irreducibles(n: int, d: int, x: str = "x") -> tuple:
    _prime_clock(n, "Factors are only clear if every number except 0 has a partner")
    if not 1 <= d <= 20:
        raise MathLimitError("From degree 1 to degree 20.")
    parts = [(_sign(d // e), e) for e in _divisors(d)[::-1] if _sign(d // e)]
    many = sum(s * n ** e for s, e in parts) // d
    said = "".join((" - " if s < 0 else " + ") * bool(i) + f"{n}^{e}" for i, (s, e) in enumerate(parts))
    steps = [_say(f"There are {n}^{d} = {n ** d} polynomials of degree {d} that start with 1 times the highest power."), _say(f"({said}) / {d} = {many} of them are irreducible." if d > 1 else "All of them are irreducible.")]
    if n ** d > MAX_LIST:
        return str(many), steps, "These are too many to list."
    found = [_text(p, x) for p in _all_monic(n, d) if len(_zeros(p, n)) == 0 or d == 1 if d < 4 or sum(k for _, k in _factors(p, n)) == 1]
    return str(many), steps, "", {"head": ["Number", "Polynomial"], "rows": [[str(i), t] for i, t in enumerate(found[:MAX_SHOWN], 1)]}


# --- rests of polynomials -----------------------------------------------------

def rest_ring(f: Poly, n: int, x: str) -> tuple:
    _fits(f)
    _prime_clock(n, "To divide, every number except 0 needs a partner")
    if len(f) < 2:
        raise MathDomainError("The polynomial needs a degree of 1 or more.")
    d = len(f) - 1
    found = _factors(f, n)
    size = n ** d
    field = sum(k for _, k in found) == 1
    steps = [_say(f"Every polynomial leaves a rest with a degree below {d}, divided by {_text(f, x)}. That makes {n}^{d} = {size} members."),
             _say(f"Calculate with {_text([0] * d + [1], x)} = {_text(_divide([0] * d + [1], f, n)[1], x)}.")]
    if field:
        steps.append(_say(f"{_text(f, x)} is irreducible. So every rest except 0 shares no factor with it, and has a partner that makes 1."))
    else:
        a = found[0][0]
        b = _divide(f, a, n)[0]
        steps.append(_say(f"{_text(f, x)} = ({_text(a, x)}) * ({_text(b, x)}). So these two make 0, though neither of them is 0."))
    table = None
    if size <= MAX_TABLE:
        members = [_trim(list(low[::-1])) for low in itertools.product(range(n), repeat=d)]
        table = {"head": ["*", *(_text(b, x) for b in members[1:])], "rows": [[_text(a, x), *(_text(_divide(_mul(a, b, n), f, n)[1], x) for b in members[1:])] for a in members[1:]]}
    return ("word", "a field" if field else "not a field"), steps, f"It has {size} members.", table


def rest_inverse(g: Poly, f: Poly, n: int, x: str) -> tuple:
    _fits(f, g)
    _prime_clock(n, "To divide, every number except 0 needs a partner")
    if len(f) < 2:
        raise MathDomainError("The polynomial that you divide by needs a degree of 1 or more.")
    start = _divide(g, f, n)[1]
    a, b, s, t = f, start, [0], [1]     # t * g leaves the rest b
    steps = []
    while b != [0]:
        q, r = _divide(a, b, n)
        steps.append(_say(f"{_text(a, x)} = ({_text(q, x)}) * ({_text(b, x)}) + {_text(r, x)}"))
        a, b, s, t = b, r, t, _add(s, _mul(q, t, n), n, -1)
    if len(a) > 1:
        raise MathDomainError(f"{_text(start, x)} has no inverse here, because both share the factor {_text(_monic(a, n), x)}.")
    out = _divide(_mul(s, [pow(a[0], -1, n)], n), f, n)[1]
    steps.append(_say(f"Going back up: ({_text(out, x)}) * ({_text(start, x)}) leaves the rest 1."))
    return _text(out, x), steps, ""
