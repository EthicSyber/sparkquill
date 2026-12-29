"""Numbers made of roots, and what can be done with them: smallest polynomials, ruler and compass, and formulas for zeros.

A number made of roots is a sum of products such as 3/4 * 2^(1/2) * 5^(1/3), kept as ``{((2, 1/2), (5, 1/3)): 3/4}``. The number i is
(-1)^(1/2). These products are independent: no sum of them with fractions in front is 0, so linear algebra finds the smallest polynomial.
A function gives back its value, the steps in words, a note and a table, as in rings.py. Mirrored in web/assets/js/core/math/roots.js.
"""
from __future__ import annotations

import itertools
import math
from fractions import Fraction as Q

from ..errors import MathDomainError, MathLimitError
from . import insides as gi
from .algebra import factor_poly, poly_expr, primitive
from .expr import Expr
from .numbers import factorize
from .rings import _factors, _say, _trim

MAX_DEGREE = 24         # of a smallest polynomial
MAX_SIDES = 1_000_000   # of a regular polygon
MAX_NUMBER = 1_000_000  # under a root
CLOCKS = [p for p in range(2, 100) if all(p % d for d in range(2, p))]


# --- numbers made of roots ----------------------------------------------------

def _times(a: dict, b: dict) -> dict:
    out: dict = {}
    for (s, u), (t, v) in itertools.product(a.items(), b.items()):
        size, up = u * v, dict(s)
        for p, e in t:
            up[p] = up.get(p, Q(0)) + e
            if up[p] >= 1:
                size, up[p] = size * p, up[p] - 1
        key = tuple(sorted((p, e) for p, e in up.items() if e))
        out[key] = out.get(key, Q(0)) + size
    return {k: v for k, v in out.items() if v}


def _plus(a: dict, b: dict) -> dict:
    out = dict(a)
    for k, v in b.items():
        out[k] = out.get(k, Q(0)) + v
    return {k: v for k, v in out.items() if v}


ONLY = "This works for sums and products of fractions and roots of fractions, such as sqrt(2) + cbrt(5) or (1 + sqrt(5))/2."


def _made_of(e: Expr) -> dict:
    """An expression as a sum of products of roots."""
    if e.kind == "n":
        return {(): e.args[0]} if e.args[0] else {}
    if e.kind == "c" and e.name == "i":
        return {((-1, Q(1, 2)),): Q(1)}
    if e.kind == "+":
        out: dict = {}
        for t in e.args:
            out = _plus(out, _made_of(t))
        return out
    if e.kind == "*":
        out = {(): Q(1)}
        for t in e.args:
            out = _times(out, _made_of(t))
        return out
    if e.kind == "^" and e.args[1].kind == "n":
        base, up = e.args[0], e.args[1].args[0]
        if base.kind == "n" and base.args[0] > 0:
            top, below = base.args[0].numerator, base.args[0].denominator
            if max(top, below) > MAX_NUMBER or abs(up) > 60 or up.denominator > 12:
                raise MathLimitError("The numbers under the roots are too large here.")
            out = {(): Q(1)}
            for n, sign in ((top, 1), (below, -1)):
                for p, k in factorize(n) if n > 1 else []:
                    whole = math.floor(sign * k * up)
                    part = sign * k * up - whole
                    out = _times(out, {((p, part),) if part else (): Q(p) ** whole})
            return out
        if up.denominator == 1 and 0 < up <= 12:
            out, one = {(): Q(1)}, _made_of(base)
            for _ in range(up.numerator):
                out = _times(out, one)
            return out
    raise MathDomainError(ONLY, hint="Bring roots out of the denominator first.")


def _solve(rows: list, goal: list) -> list | None:
    """Numbers that mix the rows to the goal, or nothing."""
    k = len(rows)
    grid = [[r[c] for r in rows] + [goal[c]] for c in range(len(goal))]
    at = 0
    for c in range(k):
        lead = next((i for i in range(at, len(grid)) if grid[i][c]), None)
        if lead is None:
            return None
        grid[at], grid[lead] = grid[lead], grid[at]
        first = grid[at][c]
        grid[at] = [v / first for v in grid[at]]
        for i, row in enumerate(grid):
            if i != at and row[c]:
                grid[i] = [v - row[c] * w for v, w in zip(row, grid[at])]
        at += 1
    return None if any(row[k] for row in grid[at:]) else [grid[i][k] for i in range(k)]


def smallest(e: Expr) -> tuple:
    """The polynomial with whole numbers of the smallest degree that has this number as a zero."""
    z = _made_of(e)
    powers, keys = [{(): Q(1)}], {()}
    while True:
        here = _times(powers[-1], z)
        keys |= set(here)
        order = sorted(keys)
        mix = _solve([[p.get(k, Q(0)) for k in order] for p in powers], [here.get(k, Q(0)) for k in order])
        if mix is not None:
            break
        powers.append(here)
        if len(powers) > MAX_DEGREE:
            raise MathLimitError(f"The degree is more than {MAX_DEGREE}.")
    d = len(powers)
    p = primitive([*(-c for c in mix), Q(1)])[1]
    steps = [_say("Work out the powers 1, z, z^2 and so on. Each one is a sum of products of roots."),
             _say(f"{'The first power is' if d == 1 else f'Power {d} is the first one that is'} a mix of the ones before. That gives the polynomial.")]
    return poly_expr(p, "x"), steps, f"Its degree is {d}{', so the number is a fraction' if d == 1 else ''}."


# --- ruler and compass --------------------------------------------------------

FERMAT = (3, 5, 17, 257, 65537)


def polygon(n: int) -> tuple:
    if not 3 <= n <= MAX_SIDES:
        raise MathLimitError(f"From 3 to {MAX_SIDES} corners.")
    found = factorize(n)
    phi = n
    for p, _ in found:
        phi = phi // p * (p - 1)
    bad = [(p, k) for p, k in found if p > 2 and (k > 1 or p not in FERMAT)]
    steps = [_say(f"{n} = {' * '.join(str(p) if k == 1 else f'{p}^{k}' for p, k in found)}"),
             _say(f"The corner next to 1 has a smallest polynomial of degree phi({n}) = {phi}. With ruler and compass, only powers of 2 can be reached.")]
    if bad:
        p, k = bad[0]
        steps.append(_say(f"{p} comes more than once, so {p} divides {phi}." if k > 1 else f"{p} - 1 = {p - 1} isn't a power of 2."))
    else:
        steps.append(_say(f"{phi} = 2^{phi.bit_length() - 1} is one."))
    return ("word", "impossible" if bad else "possible"), steps, "Gauss found this rule in 1796, starting with 17 corners."


# --- formulas -----------------------------------------------------------------

def _q(v: Q) -> str:
    return str(v) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"


def cardano(p: list) -> tuple:
    """A zero of a polynomial of degree 3, by the old formula."""
    if len(p) != 4:
        raise MathDomainError("This formula is for polynomials of degree 3.")
    d, c, b, a = p
    shift = b / (3 * a)
    up = (3 * a * c - b * b) / (3 * a * a)
    q = (2 * b ** 3 - 9 * a * b * c + 27 * a * a * d) / (27 * a ** 3)
    below = (q / 2) ** 2 + (up / 3) ** 3
    steps = []
    if shift:
        steps.append(_say(f"Put in x = t - {_q(shift)}, and the square goes away." if shift > 0 else f"Put in x = t + {_q(-shift)}, and the square goes away."))
    steps.append(_say(f"t^3 + p t + q = 0 with p = {_q(up)} and q = {_q(q)}"))
    steps.append(_say(f"Under the square root: (q/2)^2 + (p/3)^3 = {_q(below)}"))
    tail = "" if not shift else f" - {_q(shift)}" if shift > 0 else f" + {_q(-shift)}"
    said = f"cbrt({_q(-q / 2)} + sqrt({_q(below)})) + cbrt({_q(-q / 2)} - sqrt({_q(below)})){tail}"
    steps.append(_say(f"The formula: x = {said}"))
    plain = [-f[0] / f[1] for f, _ in factor_poly(p)[1] if len(f) == 2]
    if below and plain:
        steps.append(_say(f"{_q(plain[0])} fits into the equation, so it's {'one of the zeros' if below < 0 else 'what the formula gives, though it looks different'}."))
        said = _q(plain[0])
    if below < 0:
        return ("word", "three real zeros"), steps, "There's a root of a negative number in it, though all three zeros are real. That's how i came into math."
    return said, steps, "It's the only real zero." if below > 0 else "Two zeros are the same here."


def _determinant(m: list) -> int:
    """Bareiss: whole numbers all the way."""
    m, sign, before = [list(r) for r in m], 1, 1
    for k in range(len(m) - 1):
        if not m[k][k]:
            lead = next((i for i in range(k + 1, len(m)) if m[i][k]), None)
            if lead is None:
                return 0
            m[k], m[lead], sign = m[lead], m[k], -sign
        for i in range(k + 1, len(m)):
            for j in range(k + 1, len(m)):
                m[i][j] = (m[i][j] * m[k][k] - m[i][k] * m[k][j]) // before
        before = m[k][k]
    return sign * m[-1][-1]


def _discriminant(p: list) -> int:
    """Of a polynomial with whole numbers and degree 1 or more."""
    n = len(p) - 1
    if n == 1:
        return 1
    a, b = p[::-1], [c * k for k, c in enumerate(p)][:0:-1]
    size = 2 * n - 1
    rows = [[0] * i + a + [0] * (size - n - 1 - i) for i in range(n - 1)] + [[0] * i + b + [0] * (size - n - i) for i in range(n)]
    return (-1) ** (n * (n - 1) // 2) * _determinant(rows) // p[-1]


def _is_square(n: int) -> bool:
    return n >= 0 and math.isqrt(n) ** 2 == n


def _whole(p: list) -> list:
    return [int(c) for c in primitive(p)[1]]


def _types(p: list) -> list:
    """How the polynomial splits on the clocks where nothing goes wrong: pairs of a prime and the degrees, the largest first."""
    d = _discriminant(p)
    out = []
    for n in CLOCKS:
        if p[-1] % n and d % n:
            found = _factors(_trim([c % n for c in p]), n)
            out.append((n, sorted((len(f) - 1 for f, k in found for _ in range(k)), reverse=True)))
    return out


def split_types(p: list) -> tuple:
    p = _whole(p)
    if not 2 <= len(p) - 1 <= 8:
        raise MathLimitError("The degree can go from 2 to 8.")
    if not _discriminant(p):
        raise MathDomainError("A zero comes more than once here.", hint="Factor it, and take each factor once.")
    kinds: dict = {}
    for n, ds in _types(p):
        kinds.setdefault(tuple(ds), []).append(n)
    if not kinds:
        raise MathLimitError("No clock up to Z_97 works for this polynomial.")
    order = sorted(kinds, reverse=True)
    table = {"head": ["Degrees of the factors", "How many clocks", "Clocks"], "rows": [[" + ".join(map(str, k)), str(len(kinds[k])), ", ".join(f"Z_{n}" for n in kinds[k][:6]) + (", ..." if len(kinds[k]) > 6 else "")] for k in order]}
    many = sum(map(len, kinds.values()))
    return str(len(kinds)), [_say(f"Factor it on the {many} clocks up to Z_97 where the first number isn't 0 and no zero comes twice.")], "For each line, the group of the polynomial has a member with loops of these lengths.", table


def _group_of_cubic(p: list) -> tuple:
    d = _discriminant(p)
    if _is_square(d):
        return "Z_3", 3, _say(f"The discriminant {d} is a square, so only even permutations of the three zeros are left.")
    return "S_3", 6, _say(f"The discriminant {d} isn't a square, so all permutations of the three zeros are possible.")


HOW_MANY = ("no zero that is a fraction", "one zero that is a fraction", "three zeros that are fractions")


def _group_of_quartic(p: list) -> tuple:
    a = p[-1]
    d, c, b, up = (p[i] * a ** (3 - i) for i in range(4))     # the same with 1 in front, for a times the zeros
    disc = _discriminant([d, c, b, up, 1])
    helper = [Q(-(up * up * d - 4 * b * d + c * c)), Q(up * c - 4 * d), Q(-b), Q(1)]
    zeros = [int(-f[0] / f[1]) for f, k in factor_poly(helper)[1] if len(f) == 2 for _ in range(k)]
    say = _say(f"The helper x^3 - b x^2 + (a c - 4d) x - (a^2 d - 4 b d + c^2) of degree 3 has {HOW_MANY[min(len(zeros), 2)]}.")
    square = _is_square(disc)
    if not zeros:
        return ("A_4", 12, say) if square else ("S_4", 24, say)
    if len(zeros) > 1:
        return "Z_2*Z_2", 4, say
    r = zeros[0]
    fits = all(_is_square(v) or _is_square(v * disc) for v in (r * r - 4 * d, up * up - 4 * (b - r)))
    return ("Z_4", 4, say) if fits else ("D_4", 8, say)


def _group_of_quintic(p: list) -> tuple:
    kinds = _types(p)
    if not any(p[1:5]):
        return "F_20", 20, _say("The zeros are one root of degree 5, times the fifth roots of 1. Moves send a to a * w^k and w to w^m, and that's 5 * 4 of them.")
    three = next((n for n, ds in kinds if 3 in ds), None)
    if three is None:
        raise MathLimitError("The clocks up to Z_97 can't tell which group this is.")
    d = _discriminant(p)
    say = _say(f"It's irreducible, so 5 divides the size of the group. On Z_{three} it has a factor of degree 3, so there's a loop of three. Together, these make all even permutations.")
    return ("A_5", 60, say) if _is_square(d) else ("S_5", 120, say)


NOTES = {"S_5": "S_5 isn't solvable. So no formula with roots gives the zeros.", "A_5": "A_5 isn't solvable. So no formula with roots gives the zeros."}


def galois(p: list) -> tuple:
    if not 2 <= len(p) <= 6:
        raise MathLimitError("The degree can go from 1 to 5.")
    parts = [_whole(f) for f, _ in factor_poly(p)[1]]
    hard = [f for f in parts if len(f) > 2]
    if not hard:
        return ("word", "Z_1"), [_say("All zeros are fractions, so nothing can move.")], "It has 1 member."
    steps = []
    if len(hard) < len(factor_poly(p)[1]) or len(hard) > 1:
        steps.append(_say(f"Over the fractions, {'one factor has' if len(hard) == 1 else f'{len(hard)} factors have'} a degree above 1."))
    twos, big = [f for f in hard if len(f) == 3], [f for f in hard if len(f) > 3]
    ds = [_discriminant(f) for f in twos]
    if big:
        f = big[0]
        name, size, say = (_group_of_cubic if len(f) == 4 else _group_of_quartic if len(f) == 5 else _group_of_quintic)(f)
        steps.append(say)
        if twos:
            if _is_square(ds[0] * _discriminant(f)):
                steps.append(_say("The square root from the other factor is already there."))
            else:
                steps.append(_say("The square root from the other factor is new, and it can change its sign alone."))
                name, size = ("Z_6" if name == "Z_3" else "D_6"), size * 2
    elif len(twos) == 2 and not _is_square(ds[0] * ds[1]):
        name, size = "Z_2*Z_2", 4
        steps.append(_say(f"The discriminants {ds[0]} and {ds[1]} give two different square roots. Each can change its sign."))
    else:
        name, size = "Z_2", 2
        steps.append(_say(f"The discriminant {ds[0]} isn't a square, so there's one new square root, and it can change its sign."))
    return ("word", name), steps, f"It has {size} members. {NOTES.get(name, 'It is solvable, so a formula with roots gives the zeros.')}"


# --- solvable groups ----------------------------------------------------------

def solvable(g: gi.Group) -> tuple:
    """Take all commutators, then the ones of what's left, until nothing changes."""
    here, rows, steps = list(range(g.size)), [], []
    while len(here) > 1:
        backs = {a: gi.back(g, a) for a in here}
        after = gi.closure(g, sorted({g.t[g.t[a][b]][g.t[backs[a]][backs[b]]] for a in here for b in here}))
        name = gi.kind_of(gi._part(g, sorted(here))) or (g.title if len(here) == g.size else "")
        if len(after) == len(here):
            rows.append([name or "no short name", str(len(here)), "the same again"])
            steps.append(_say(f"The commutators of {name or 'this part'} make all of it again. So it never gets down to 1."))
            break
        rows.append([name or "no short name", str(len(here)), str(len(after))])
        steps.append(_say(f"The commutators of the part with {len(here)} members make a part with {len(after)}. Without them, {len(here)}/{len(after)} = {len(here) // len(after)} cosets are left, and they commute."))
        here = after
    done = len(here) == 1
    table = {"head": ["Group", "Members", "Its commutators make"], "rows": rows} if rows else None
    return ("word", "solvable" if done else "not solvable"), steps, "It comes down to 1 in steps that commute." if done else "", table
