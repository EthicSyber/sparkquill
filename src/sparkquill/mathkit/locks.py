"""The math behind encryption, step by step, with numbers small enough to follow.

Mirrors ``web/assets/js/core/math/locks.js``. These tools are for learning: they show every secret number, so they protect nothing.
Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
"""
from __future__ import annotations

import math

from ..errors import MathDomainError, MathLimitError
from . import numbers as nt
from .data import _is
from .wholes import MAX_ROWS, NO_SOLUTION, _built, _times, _w, _with_rest

MAX_TRIES = 200_000  # so many steps are tried one after the other
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
MANY = ("word", "probably prime")
NOT_PRIME = ("word", "composite")
FAR = ("word", "O")
FAR_NOTE = "O is the point at infinity, the zero of this addition."


def _prime(p: int, least: int = 2) -> None:
    if p < least or not nt.is_prime(p):
        raise MathDomainError(f"{p} isn't a prime{f' from {least} up' if nt.is_prime(p) else ''}.")


def _small(n: int, most: int, what: str = "The modulus") -> None:
    if n > most:
        raise MathLimitError(f"{what} can be at most {most}.")


# --- secret messages --------------------------------------------------------------

def xor(a: int, b: int) -> tuple:
    """Compare the binary digits of two numbers."""
    if min(a, b) < 0:
        raise MathDomainError("The numbers have to be 0 or more.")
    _small(max(a, b), 2 ** 64, "The numbers")
    out = a ^ b
    size = max(a, b, 1).bit_length()
    rows = [[str(n), f"{n:0{size}b}"] for n in (a, b, out)]
    steps = [("Write both numbers with binary digits, one below the other.", None), ("Compare them place by place. Two different digits give 1, and two equal ones give 0.", None)]
    return out, steps, f"The same again with {b} brings back {a}.", {"head": ["Number", "Binary"], "rows": rows}


def affine(a: int, b: int) -> tuple:
    """What the rule a x + b makes of the alphabet, and the rule that goes back."""
    back = nt.mod_inverse(a, 26)
    rest = -back * b % 26
    steps = [("A is 0, B is 1, up to Z, which is 25. Only the rest for 26 counts.", None), (f"{back} undoes multiplying by {a}, because {a}*{back} leaves the rest 1 for 26.", None),
             (f"To go back, take away {b}, and multiply by {back}. That's {back}x + {rest}.", None)]
    rows = [[LETTERS[x], LETTERS[(a * x + b) % 26]] for x in range(26)]
    return (back, rest), steps, "This is the rule that goes back, modulo 26.", {"head": ["Letter", "Becomes"], "rows": rows}


# --- is it a prime? ----------------------------------------------------------------

def _tested(n: int, a: int, least: int) -> None:
    if n < least or n % 2 == 0:
        raise MathDomainError(f"This tests odd numbers from {least} up.")
    if not 1 < a < n - 1:
        raise MathDomainError(f"Take a number from 2 to {n - 2} for the test.")


def fermat_test(n: int, a: int = 2) -> tuple:
    _tested(n, a, 5)
    r = nt.power_mod(a, n - 1, n)
    steps = [(f"If {n} is a prime, then {a}^{n - 1} leaves the rest 1. That's Fermat's little theorem.", None), (f"It leaves the rest {r}.", None)]
    if r != 1:
        return NOT_PRIME, steps, f"So {n} isn't a prime, although this doesn't show a divisor.", None
    return MANY, steps, "Some composite numbers pass this test, too.", None


def miller_rabin(n: int, a: int = 2) -> tuple:
    _tested(n, a, 5)
    s, d = 0, n - 1
    while d % 2 == 0:
        s, d = s + 1, d // 2
    now, row = nt.power_mod(a, d, n), []
    for _ in range(s):
        row.append(now)
        now = now * now % n
    steps = [("Take out the factors 2.", _is(_w(n - 1), _times(_built([(2, s)]), _w(d)))), (f"Start with {a}^{d}, and square the rest again and again.", None)]
    table = {"head": ["Exponent", "Rest"], "rows": [[str(d * 2 ** k), str(v)] for k, v in enumerate(row)][:MAX_ROWS]}
    if row[0] == 1 or n - 1 in row:
        steps.append((f"The row {'starts with 1' if row[0] == 1 else f'comes to {n - 1}, and that is -1'}. That's how a prime behaves.", None))
        return MANY, steps, "A composite number passes for at most 1 in 4 choices of the second number.", table
    if 1 in row:
        root = row[row.index(1) - 1]
        steps.append((f"{root}^2 leaves the rest 1, but {root} is neither 1 nor -1. For a prime, that can't happen.", None))
    else:
        steps.append((f"The row never comes to {n - 1}, which is -1. For a prime, it would have to, or start with 1.", None))
    return NOT_PRIME, steps, f"So {n} isn't a prime.", table


# --- powers that are hard to undo -----------------------------------------------------

def discrete_log(g: int, h: int, n: int) -> tuple:
    """The smallest x for which g^x leaves the same rest as h."""
    size = nt.order_mod(g, n)
    h %= n
    rows, now = [], 1
    for x in range(min(size, MAX_TRIES)):
        if x and len(rows) < MAX_ROWS:
            rows.append([str(x), str(now)])
        if now == h:
            steps = [(f"Multiply by {g} again and again, and keep the rest for {n}, until {h} comes up.", None)]
            return x, steps, f"It comes up again every {size} steps.", {"head": ["Exponent", "Rest"], "rows": rows} if rows else None
        now = now * g % n
    if size > MAX_TRIES:
        raise MathLimitError(f"The first {MAX_TRIES} exponents don't work, and there are {size}. That's why it's a good lock.")
    return NO_SOLUTION, [(f"The powers of {g} go around after {size} steps, and {h} isn't one of them.", None)], "", None


def diffie(g: int, p: int, a: int, b: int) -> tuple:
    """How two people agree on a key in public."""
    if p < 3 or min(a, b) < 1:
        raise MathDomainError("The modulus must be 3 or more, and the secrets 1 or more.")
    one, two = nt.power_mod(g, a, p), nt.power_mod(g, b, p)
    key = nt.power_mod(two, a, p)
    steps = [(f"Everybody may know {g} and {p}. One person keeps {a} secret, the other one {b}.", None),
             (f"They send {g}^{a} and {g}^{b}, but only the rests for {p}: {one} and {two}.", None),
             (f"Each one takes what came to the power of their own secret: {two}^{a} and {one}^{b}. Both leave the rest {key}.", None)]
    return key, steps, f"It's {g}^({a}*{b}) for both of them.", {"head": ["Secret", "Sends", "Gets", "Key"], "rows": [[str(a), str(one), str(two), str(key)], [str(b), str(two), str(one), str(key)]]}


def rsa(p: int, q: int, e: int) -> tuple:
    """The number n = p q for everybody, and the secret exponent."""
    _prime(p)
    _prime(q)
    if p == q:
        raise MathDomainError("Take two different primes.")
    n, size = p * q, (p - 1) * (q - 1)
    if e < 2 or math.gcd(e, size) > 1:
        raise MathDomainError(f"The exponent has to be 2 or more, and coprime to {size}.")
    d = nt.mod_inverse(e, size)
    steps = [("Multiply the primes. Everybody may know the result.", _is(_w(n), ("mul", _w(p), _w(q)))),
             (f"Count the numbers that are coprime to {n}: {p - 1}*{q - 1} = {size}. Keep it secret.", None),
             (f"Find the number that undoes multiplying by {e}, modulo {size}. It's {d}.", _with_rest(e * d, size))]
    return [n, d], steps, f"Lock a message m with m^{e} mod {n}, and open it with the power {d}.", None


# --- squares on a clock ------------------------------------------------------------

def legendre(a: int, p: int) -> tuple:
    """1 if a is a square modulo p, -1 if it isn't, and 0 for a multiple of p."""
    _prime(p, 3)
    r = nt.power_mod(a, (p - 1) // 2, p)
    out = -1 if r == p - 1 else r
    said = f"{a} is a multiple of {p}." if not out else f"So {a} {'is' if out == 1 else 'is not'} a square modulo {p}."
    return out, [(f"Take {a} to the power of half of {p - 1}: {a}^{(p - 1) // 2} leaves the rest {r}{f', and that is -1' if out < 0 else ''}.", None)], said, None


def square_roots(a: int, n: int) -> tuple:
    """Every x from 0 to n - 1 with a square that leaves the same rest as a."""
    if n < 1:
        raise MathDomainError("The modulus must be 1 or more.")
    _small(n, 100_000)
    found = [x for x in range(n) if (x * x - a) % n == 0]
    if len(found) > 60:
        raise MathLimitError("There are more than 60 solutions.")
    if not found:
        return NO_SOLUTION, [(f"No square of a number from 0 to {n // 2} leaves the rest {a % n} for {n}, and the others only repeat these squares.", None)], "", None
    return found, [(f"Try the numbers from 0 to {n // 2}. The other half has the same squares, because x and {n} - x are the same apart from the sign.", None)], "", None


def square_rests(n: int) -> tuple:
    """The rests that the squares leave, without 0."""
    if n < 2:
        raise MathDomainError("The modulus must be 2 or more.")
    _small(n, 200)
    out = sorted({x * x % n for x in range(1, n)} - {0})
    return out, [(f"Square the numbers from 1 to {n // 2}, and keep the rests for {n}. The other half only repeats them.", None)], f"{len(out)} of the {n - 1} rests are squares.", None


# --- splitting numbers -------------------------------------------------------------

def fermat_split(n: int) -> tuple:
    """Split an odd number as a difference of two squares."""
    if n < 3 or n % 2 == 0:
        raise MathDomainError("This splits odd numbers from 3 up.")
    x = math.isqrt(n - 1) + 1
    rows = []
    for _ in range(MAX_TRIES):
        gap = x * x - n
        y = math.isqrt(gap)
        fits = y * y == gap
        if len(rows) < MAX_ROWS:
            rows.append([str(x), str(gap), f"{y}^2" if fits else "no square"])
        if fits:
            steps = [(f"Look for a square that is {n} more than another square. Start with the first one from {n} up.", None),
                     (f"{x}^2 - {n} = {gap} is the square of {y}.", _is(_w(n), ("mul", ("group", "(", ")", ("add", _w(x), ("neg", _w(y)))), ("group", "(", ")", ("add", _w(x), _w(y))))))]
            return [x - y, x + y], steps, f"{n} is a prime, so there's no better way." if x - y == 1 else "", {"head": ["x", f"x^2 - {n}", "Square?"], "rows": rows}
        x += 1
    raise MathLimitError(f"The first {MAX_TRIES} tries don't work. The two factors are too far apart.")


def rho(n: int, c: int = 1) -> tuple:
    """Pollard's rho method: a runner and one who is twice as fast."""
    if n < 4:
        raise MathDomainError("This splits numbers from 4 up.")
    if nt.is_prime(n):
        raise MathDomainError(f"{n} is a prime, so it can't be split.")
    slow = fast = 2
    rows = []
    for _ in range(MAX_TRIES):
        slow = (slow * slow + c) % n
        fast = (fast * fast + c) % n
        fast = (fast * fast + c) % n
        g = math.gcd(slow - fast, n)
        if len(rows) < MAX_ROWS:
            rows.append([str(slow), str(fast), str(g)])
        if g == n:
            raise MathDomainError(f"Both runners meet without a factor. Try another number than {c} at the end.")
        if g > 1:
            steps = [(f"Two runners start at 2. In each step, a number x becomes x^2 + {c}, and only the rest for {n} counts. The second one takes two steps at a time.", None),
                     (f"After each step, take the gcd of their difference and {n}. As soon as it's more than 1, it's a factor.", _is(_w(n), ("mul", _w(g), _w(n // g))))]
            return g, steps, "", {"head": ["Slow", "Fast", "gcd"], "rows": rows}
    raise MathLimitError(f"The first {MAX_TRIES} steps don't work.")


# --- curves and fields ----------------------------------------------------------------

def _curve(a: int, b: int, p: int) -> None:
    _prime(p, 5)
    if (4 * a ** 3 + 27 * b * b) % p == 0:
        raise MathDomainError("This curve has a corner or crosses itself, so points can't be added on it.")


def _on(a: int, b: int, p: int, point: tuple[int, int]) -> tuple[int, int]:
    x, y = point
    if (y * y - x ** 3 - a * x - b) % p:
        raise MathDomainError(f"({x}, {y}) isn't on the curve.")
    return x % p, y % p


def _sum(a: int, p: int, one: tuple | None, two: tuple | None) -> tuple | None:
    """Two points added. None stands for the point at infinity."""
    if one is None or two is None:
        return one or two
    (x1, y1), (x2, y2) = one, two
    if x1 == x2 and (y1 + y2) % p == 0:
        return None
    m = ((3 * x1 * x1 + a) * nt.mod_inverse(2 * y1, p) if one == two else (y2 - y1) * nt.mod_inverse(x2 - x1, p)) % p
    x = (m * m - x1 - x2) % p
    return x, (m * (x1 - x) - y1) % p


def curve_points(a: int, b: int, p: int) -> tuple:
    _curve(a, b, p)
    _small(p, 200)
    found = [(x, y) for x in range(p) for y in range(p) if (y * y - x ** 3 - a * x - b) % p == 0]
    steps = [(f"For each x from 0 to {p - 1}, take the rest of x^3 + {a}x + {b} for {p}, and look for every y with this square.", None)]
    return found, steps, f"With the point at infinity, there are {len(found) + 1}.", None


def curve_add(a: int, b: int, p: int, one: tuple[int, int], two: tuple[int, int]) -> tuple:
    _curve(a, b, p)
    one, two = _on(a, b, p, one), _on(a, b, p, two)
    out = _sum(a, p, one, two)
    if out is None:
        return FAR, [("The two points lie right above each other, so the line through them meets the curve nowhere else.", None)], FAR_NOTE, None
    (x1, y1), (x2, y2) = one, two
    top, under = ((3 * x1 * x1 + a) % p, 2 * y1 % p) if one == two else ((y2 - y1) % p, (x2 - x1) % p)
    m = top * nt.mod_inverse(under, p) % p
    how = f"It's the same point twice, so take the tangent. Its slope is (3x^2 + {a})/(2y), and that is {top}/{under}" if one == two else f"The slope of the line through both points is {top}/{under}"
    steps = [(f"{how}, modulo {p}. {nt.mod_inverse(under, p)} undoes {under}, so the slope is {m}.", None), (f"x = {m}^2 - {x1} - {x2}, with the rest {out[0]}.", None),
             (f"y = {m}*({x1} - {out[0]}) - {y1}, with the rest {out[1]}.", None)]
    return [*out], steps, "", None


def curve_times(a: int, b: int, p: int, point: tuple[int, int], k: int) -> tuple:
    """A point added to itself again and again."""
    _curve(a, b, p)
    point = _on(a, b, p, point)
    if k < 0:
        raise MathDomainError("Take a number from 0 up.")
    out, now, used = None, point, []
    for bit in range(k.bit_length()):
        if k >> bit & 1:
            out = _sum(a, p, out, now)
            used.append(2 ** bit)
        now = _sum(a, p, now, now)
    rows, step = [], None
    for i in range(1, min(k, MAX_ROWS) + 1):
        step = _sum(a, p, step, point)
        rows.append([str(i), f"({step[0]}, {step[1]})" if step else "O"])
    steps = [(f"Double the point again and again, and add up the ones you need: {k} = {' + '.join(map(str, used[::-1]))}.", None)] if k > 1 else []
    table = {"head": ["Times", "Point"], "rows": rows} if rows else None
    return ([*out], steps, "", table) if out else (FAR, steps, FAR_NOTE, table)


def _letters(n: int) -> str:
    """The binary digits of a number as a polynomial."""
    parts = [("1", "x")[k] if k < 2 else f"x^{k}" for k in range(n.bit_length() - 1, -1, -1) if n >> k & 1]
    return " + ".join(parts) or "0"


def field_times(a: int, b: int, m: int) -> tuple:
    """Two rows of bits as polynomials, multiplied modulo a third one."""
    size = m.bit_length() - 1
    if m < 2 or min(a, b) < 0:
        raise MathDomainError("The modulus must be 2 or more, and the other numbers 0 or more.")
    _small(m, 2 ** 33)
    if max(a, b) >= 2 ** size:
        raise MathDomainError(f"With this modulus, the numbers go from 0 to {2 ** size - 1}.")
    out, now, rows = 0, a, []
    for k in range(b.bit_length()):
        used = b >> k & 1
        rows.append([("1", "x")[k] if k < 2 else f"x^{k}", _letters(now), "yes" if used else ""])
        out ^= now if used else 0
        now <<= 1
        now ^= m if now >> size & 1 else 0
    steps = [(f"Read the binary digits as polynomials: {_letters(a)} and {_letters(b)}. The modulus is {_letters(m)}.", None),
             (f"Multiply the first one by x again and again. As soon as x^{size} comes up, add the modulus, where 1 + 1 = 0.", None),
             (f"Add the ones that the second one needs: {_letters(out)}.", None)]
    return out, steps, f"In binary, that's {out:0{max(size, 1)}b}.", {"head": ["Times", "Gives", "Needed"], "rows": rows} if rows else None


def shared_secret(p: int, points: list[tuple[int, int]]) -> tuple:
    """The value at 0 of the polynomial through these points, modulo p."""
    _prime(p)
    xs = [x % p for x, _ in points]
    if 0 in xs or len(set(xs)) < len(xs):
        raise MathDomainError("Each piece needs its own number, and none of them may be 0.")
    weights = []
    for x in xs:
        w = 1
        for other in xs:
            if other != x:
                w = w * other * nt.mod_inverse(other - x, p) % p
        weights.append(w)
    total = sum(w * (y % p) for w, (_, y) in zip(weights, points))
    steps = [(f"{len(xs)} points fix one polynomial with a degree of at most {len(xs) - 1}. The secret is its value at 0.", None),
             ("Each piece gets a weight that depends only on the numbers of the pieces.", None),
             (f"Multiply each piece by its weight, and add them up: {total}. The rest for {p} is {total % p}.", None)]
    return total % p, steps, "", {"head": ["Number", "Piece", "Weight"], "rows": [[str(x), str(y % p), str(w)] for x, (_, y), w in zip(xs, points, weights)]}
