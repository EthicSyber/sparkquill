"""Sums without an end: whether they settle, for which x, and what they add up to. And functions written as polynomials without an end.

Mirrors ``web/assets/js/core/math/endless.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from fractions import Fraction as Q

from ..errors import MathDomainError, MathError, MathLimitError, MathUnsolvedError
from . import calculus as ca
from .algebra import Solutions, coefficients, factor, factor_poly, poly_div, poly_mul, poly_of, simplify, together, as_fraction
from .expr import (E, HALF, INF, MINUS, ONE, PI, TWO, ZERO, Expr, add, compile_real, decimal, div, evalf, expand, fn, has, is_int, is_num, is_zero, letters,
                   mul, neg, num, power, split_coef, sub, subs, sym, tree_of)
from .integrals import upright
from .syntax import to_text

FIRST = 40              # so many terms are looked at, one by one, for a gap
MAX_TERMS = 200         # in a table of partial sums
MAX_ROWS = 20
MAX_BELOW = 10 ** 9     # exact sums with more than this below the line become decimals
MAX_SHIFT = 60          # so many terms can be taken away from a known sum
MAX_ORDER = 20
LOOKS = 201             # points where the next derivative is measured
#: The sums of 1/k^2, 1/k^4 and so on are these numbers times a power of pi.
ZETA = {2: Q(1, 6), 4: Q(1, 90), 6: Q(1, 945), 8: Q(1, 9450), 10: Q(1, 93555)}
HOW = "The terms need a formula with one counting letter, such as converges(1/n^2, n)."
UNKNOWN = "SparkQuill can't tell whether this series settles."


def _say(e: Expr) -> str:
    return to_text(tree_of(e))


def _in(e: Expr) -> str:
    """In brackets, where it needs them to stand next to something."""
    said = _say(e)
    return f"({said})" if not said.replace("!", "").isalnum() else said


# --- how fast something grows -------------------------------------------------

@dataclass(frozen=True)
class _Size:
    """Far out, the size of a term: ``c * k^p * ln(k)^logs * ratio^k * (k^k)^fast``. ``huge`` is for more than that, such as e^(k^2), or for less, such as e^(-k^2)."""

    c: Expr = ONE
    p: Q = Q(0)
    logs: Q = Q(0)
    ratio: Expr = ONE
    fast: Q = Q(0)
    huge: int = 0

    @property
    def order(self) -> tuple:
        r = evalf(self.ratio)
        return self.huge, self.fast, 0.0 if abs(r - 1) < 1e-12 else math.log(r), self.p, self.logs

    @property
    def direction(self) -> int:
        """1 when it grows without end, -1 when it goes to 0, and 0 when it goes to ``c``."""
        return next((1 if v > 0 else -1 for v in self.order if v), 0)

    @property
    def is_power(self) -> bool:
        return not any(self.order[:3])


def _times(a: _Size, b: _Size) -> _Size | None:
    if a.huge * b.huge < 0:
        return None
    return _Size(mul(a.c, b.c), a.p + b.p, a.logs + b.logs, simplify(mul(a.ratio, b.ratio)), a.fast + b.fast, a.huge or b.huge)


def _to_the(a: _Size, q: Q) -> _Size:
    e = num(q)
    return _Size(power(a.c, e), a.p * q, a.logs * q, power(a.ratio, e), a.fast * q, a.huge * (1 if q > 0 else -1))


def _limit(e: Expr, k: str) -> Expr | None:
    try:
        return ca.limit(e, k, INF)
    except MathError:
        return None


def _linear(e: Expr, k: str) -> tuple[Q, Q] | None:
    """``a`` and ``b`` of ``a*k + b``."""
    cs = coefficients(e, k)
    if cs is None or len(cs) != 2 or not all(is_num(c) for c in cs):
        return None
    return cs[1].args[0], cs[0].args[0]


def _size(e: Expr, k: str) -> _Size | None:
    """How fast ``e`` grows as ``k`` grows, or None when that can't be told."""
    if not has(e, k):
        return None if is_zero(e) else _Size(e)
    if e.kind == "s":
        return _Size(p=Q(1))
    if e.kind == "*":
        out: _Size | None = _Size()
        for f in e.args:
            one = _size(f, k)
            out = None if out is None or one is None else _times(out, one)
        return out
    if e.kind == "+":
        return _size_of_sum(e, k)
    if e.kind == "^":
        return _size_of_power(*e.args, k)
    return _size_of_function(e, k)


def _size_of_sum(e: Expr, k: str) -> _Size | None:
    parts = [_size(t, k) for t in e.args]
    if None in parts:
        return None
    top = max(s.order for s in parts)
    big = [s for s in parts if s.order == top]
    c = simplify(add(*(s.c for s in big)))
    if not is_zero(c):
        return replace(big[0], c=c)
    # The largest parts cancel, so write it another way, or compare it with powers.
    one = together(e)
    made = ca.rationalized(e) if one.kind == "+" or one.key == e.key else None
    other = one if one.kind != "+" and one.key != e.key else div(made[1], made[2]) if made else None
    found = _size(other, k) if other is not None and other.key != e.key and other.kind != "+" else None
    if found:
        return found
    for twice in range(1, 13):
        at = _limit(mul(e, power(sym(k), num(twice, 2))), k)
        if at is None or has(at, "#inf"):
            return None
        if not is_zero(at):
            return _Size(at, Q(-twice, 2))
    return None


def _size_of_power(b: Expr, x: Expr, k: str) -> _Size | None:
    if not has(x, k):
        inner = _size(b, k)
        return _to_the(inner, x.args[0]) if inner and is_num(x) else None
    if not has(b, k):
        if letters(b) or evalf(b) <= 0:
            return None
        ab = _linear(x, k)
        if ab:
            return _Size(power(b, num(ab[1])), ratio=simplify(power(b, num(ab[0]))))
        cs = coefficients(x, k)
        if cs is not None:
            return _Size(huge=1 if (evalf(cs[-1]) > 0) == (evalf(b) > 1) else -1)
        at = _limit(x, k)
        return None if at is None or has(at, "#inf") else _Size(power(b, at))
    ab, base = _linear(x, k), _size(b, k)
    if not base or not base.is_power or base.logs and ab:
        return None
    if not ab:  # (1 + s/k)^(k^2) is like (e^s)^k
        cs = coefficients(x, k)
        s = _limit(mul(sym(k), sub(b, ONE)), k) if cs and len(cs) == 3 and is_num(cs[2]) and not base.p and base.c.key == "1" else None
        if s is not None and not is_zero(s) and not has(s, "#inf"):
            return _Size(ratio=simplify(power(E, mul(cs[2], s))))
        to = _limit(x, k)  # such as k^(1/k), or k^(1/k - 2)
        at = _limit(power(b, sub(x, to)), k) if to is not None and is_num(to) else None
        return None if at is None or is_zero(at) or has(at, "#inf") else _times(_Size(at), _to_the(base, to.args[0]))
    # b is c*k^p*(1 + s/k + ...), and (1 + s/k)^k goes to e^s
    lead = mul(base.c, power(sym(k), num(base.p)))
    s = _limit(mul(sym(k), sub(div(b, lead), ONE)), k)
    if s is None or has(s, "#inf"):
        return None
    a, d = ab
    return _Size(mul(power(base.c, num(d)), power(E, mul(num(a), s))), base.p * d, Q(0), simplify(power(base.c, num(a))), base.p * a)


def _size_of_function(e: Expr, k: str) -> _Size | None:
    u = e.args[0]
    if e.name == "factorial":
        ab = _linear(u, k)
        if not ab or ab[0] <= 0 or ab[0].denominator != 1 or ab[1].denominator != 1:
            return None
        a, b = ab  # Stirling: n! is about sqrt(2*pi*n)*(n/e)^n
        return _Size(mul(power(mul(TWO, PI), HALF), power(num(a), num(b + Q(1, 2)))), b + Q(1, 2), Q(0), power(div(num(a), E), num(a)), a)
    inner = _size(u, k)
    if inner is None:
        return None
    way = inner.direction
    if e.name == "abs":
        return replace(inner, c=fn("abs", inner.c))
    if e.name == "ln":
        if inner.huge:
            return None
        if inner.fast:
            return _Size(num(inner.fast), Q(1), Q(1))
        if inner.order[2]:
            return _Size(fn("ln", inner.ratio), Q(1))
        if inner.p:
            return _Size(num(inner.p), logs=Q(1))
        if inner.logs:
            return None
        return _Size(fn("ln", inner.c)) if inner.c.key != "1" else _size(simplify(sub(u, ONE)), k)
    if e.name in ("sin", "tan", "asin", "atan", "sinh", "tanh") and way < 0:
        return inner
    if e.name == "atan" and way > 0:
        return _Size(PI * HALF * num(1 if evalf(inner.c) > 0 else -1))
    if e.name in ("cos", "cosh") and way < 0:
        return _Size()
    if way == 0 and e.name in ("sin", "cos", "tan", "atan", "asin", "acos", "sinh", "cosh", "tanh"):
        at = fn(e.name, inner.c)
        return None if is_zero(at) else _Size(at)
    return None


# --- whether a series settles -------------------------------------------------

def _factors(e: Expr, k: str) -> list[tuple[Expr, Expr]]:
    """The factors of a term as bases and exponents. ``(2x)^k`` gives 2 and x, because k is a whole number."""
    out = []
    for f in e.args if e.kind == "*" else (e,):
        b, x = f.args if f.kind == "^" else (f, ONE)
        if has(x, k) and b.kind == "*":
            out += [(g.args[0], mul(g.args[1], x)) if g.kind == "^" and is_int(g.args[1]) else (g, x) for g in b.args]
        elif has(x, k) and b.kind == "^" and is_int(b.args[1]):
            out.append((b.args[0], mul(b.args[1], x)))
        else:
            out.append((b, x))
    return out


def _tidy(e: Expr, k: str) -> Expr:
    """A term with its powers taken apart, and with what is above and below cancelled."""
    if e.kind == "+":
        e = together(e)
    r, front, count, out = Q(1), Q(1), 0, []
    for b, x in _factors(e, k):
        ab = _linear(x, k) if is_num(b) else None
        if ab and ab[0].denominator == ab[1].denominator == 1 and max(abs(ab[0]), abs(ab[1])) <= MAX_ORDER:
            r, front, count = r * b.args[0] ** int(ab[0]), front * b.args[0] ** int(ab[1]), count + 1
        else:
            out.append(power(b, x))
    if count < 2 and r != 1 and r.numerator != -1:
        return mul(*(power(b, x) for b, x in _factors(e, k)))
    n = sym(k)
    signs = power(MINUS, n if front > 0 else add(n, ONE)) if r < 0 else num(1 if front > 0 else -1)
    r, front = abs(r), abs(front)
    return mul(num(front), signs, *out, *(power(num(b), x) for b, x in ((r.numerator, n), (r.denominator, neg(n))) if b != 1))


def _signs(e: Expr, k: str) -> tuple[bool, Expr, list[Expr]]:
    """Whether the signs take turns, the term without its sign, and the waves in it, such as ``sin(k)``."""
    turns, rest, waves = False, [], []
    for b, x in _factors(e, k):
        ab = _linear(x, k) if has(x, k) else None
        if ab and is_num(b) and b.args[0] < 0 and ab[0].denominator == ab[1].denominator == 1:
            turns ^= ab[0].numerator % 2 == 1
            if b.key != "-1":
                rest.append(power(num(-b.args[0]), x))
        elif b.kind == "f" and b.name in ("sin", "cos") and has(b, k) and is_int(x) and x.args[0] > 0 and _is_wave(b, k):
            ab = coefficients(b.args[0], k)
            if b.name == "cos" and ab and len(ab) == 2 and is_zero(ab[0]) and ab[1].key == PI.key:
                turns ^= x.args[0].numerator % 2 == 1
            else:
                waves.append(b)
        else:
            rest.append(power(b, x))
    out = mul(*rest)
    return turns, neg(out) if split_coef(out)[0] < 0 else out, waves


def _is_wave(f: Expr, k: str) -> bool:
    s = _size(f.args[0], k)
    return s is None or s.direction > 0


def _has_values(e: Expr, k: str, a: int) -> None:
    """Every term has to have a value, from the first one on."""
    for v in range(a, a + FIRST):
        try:
            evalf(simplify(subs(e, {k: num(v)})))
        except MathDomainError:
            raise MathDomainError(f"The term for {k} = {v} has no value.", hint=f"Start later, such as converges({_say(e)}, {k}, {v + 1}).") from None


def _next_over(e: Expr, k: str) -> Expr:
    """The next term divided by this one, with factorials and powers cancelled."""
    n, out = sym(k), []
    for b, x in _factors(e, k):
        ab = _linear(x, k) if has(x, k) else None
        if ab and not has(b, k):
            out.append(power(b, num(ab[0])))
        elif not has(b, k) and not has(x, k):
            continue
        elif b.kind == "f" and b.name == "factorial" and (inside := _linear(b.args[0], k)):
            out += [power(add(b.args[0], num(j)), x) for j in range(1, int(inside[0]) + 1)]
        else:
            out += [power(subs(b, {k: add(n, ONE)}), subs(x, {k: add(n, ONE)})), power(b, neg(x))]
    return simplify(mul(*out))


def _reason(e: Expr, k: str, a: int, turns: bool, rest: Expr, s: _Size) -> tuple[bool, list]:
    """Whether the sizes of the terms add up to a number, and why."""
    n, far = sym(k), s.direction
    whose = "The sizes of the terms" if turns else "The terms"
    factors = _factors(rest, k)
    grows = [(b, x) for b, x in factors if has(x, k)]
    if grows and all(not has(b, k) and (_linear(x, k) or not has(x, k)) for b, x in factors):
        r = mul(s.ratio, MINUS) if turns else s.ratio
        inside = "between -1 and 1, so this geometric series settles." if far < 0 else "not between -1 and 1, so this geometric series doesn't settle."
        return far < 0, [(f"Each term is {_say(r)} times the one before. That is {inside}", None)]
    if far >= 0:
        goes = "grow without end" if far else f"go to {_say(simplify(s.c))}"
        return False, [(f"{whose} {goes}. They would have to go to 0, or the sum can't settle.", None)]
    if not s.is_power:
        by_root = grows and not any(b.kind == "f" and b.name == "factorial" for b, _ in factors) and (s.huge or any(has(b, k) for b, _ in grows))
        to = ZERO if s.huge or s.fast else s.ratio
        if by_root:
            tail = f", because {k}^(1/{k}) goes to 1" if to.key != "0" and any(has(b, k) and not has(x, k) for b, x in factors) else ""
            return True, [(f"The root test: take the {k}th root of the size of a term. It goes to {_say(to)}{tail}. That is less than 1, so the series settles.", None)]
        return True, [("The ratio test: divide the size of the next term by the size of this one.", tree_of(_next_over(rest, k))),
                      (f"It goes to {_say(to)}. That is less than 1, so the series settles.", None)]
    p = -s.p
    like = div(ONE, power(n, num(p)))
    size = f"The exponent is {_say(num(p))}{', not larger than 1' if p == 1 else ', larger than 1' if p > 1 else ', smaller than 1'}, so it {'settles' if p > 1 else 'grows without end'}."
    if s.logs and p == 1:
        fine = s.logs < -1
        return fine, [(f"Compare the sum with an area. Far out, the terms are like {_say(mul(s.c, power(n, MINUS), power(fn('ln', n), num(s.logs))))}, and with u = ln({k}), its integral is that of {_say(power(sym('u'), num(s.logs)))}.", None),
                      (f"The area is {'finite, so the series settles' if fine else 'infinite, so the series does not settle'}.", None)]
    if s.logs:
        near = (p + 1) / 2
        side = "smaller" if p > 1 else "larger"
        return p > 1, [(f"A logarithm grows more slowly than any power of {k}. So far out, the terms are {side} than those of {_say(div(ONE, power(n, num(near))))}, and that sum {'settles' if p > 1 else 'grows without end'}.", None)]
    if rest.key == mul(s.c, power(n, num(s.p))).key:
        return p > 1, [(f"This is a p-series{'' if s.c.key == '1' else ', times a number'}. {size}", None)]
    goes = f"Far out, {'the sizes of the terms' if turns else 'the terms'} are like {_say(mul(simplify(s.c), like))}: divided by {_say(like)}, they go to {_say(simplify(s.c))}."
    return p > 1, [(f"{goes} So both sums do the same.", None), (f"The sum of {_say(like)} is a p-series. {size}", None)]


def _verdict(e: Expr, k: str, a: int) -> tuple[bool, bool, list]:
    """Whether the series settles, whether it does so absolutely, and the steps."""
    e = _tidy(e, k)
    if is_zero(e):
        return True, True, [("Every term is 0.", None)]
    turns, rest, waves = _signs(e, k)
    s = _size(rest, k)
    if s is None:
        raise MathUnsolvedError(UNKNOWN, hint="Look at some partial sums, such as partialsums(1/n^2, n, 1, 10).")
    if waves:
        fine, steps = _reason(rest, k, a, True, rest, s)
        if not fine:
            raise MathUnsolvedError(UNKNOWN, hint="Look at some partial sums, such as partialsums(1/n^2, n, 1, 10).")
        said = " and ".join(_say(w) for w in waves)
        return True, True, [(f"{said} {'is' if len(waves) == 1 else 'are'} never larger than 1. So the sizes of the terms are at most these:", tree_of(rest)), *steps]
    fine, steps = _reason(e, k, a, turns, rest, s)
    if turns and s.is_power and s.direction < 0:
        if fine:
            return True, True, [("Look at the sizes first, without the signs.", tree_of(rest)), *steps, ("When the sizes add up to a number, the series with its signs settles, too.", None)]
        return True, False, [("The signs take turns, and the sizes get smaller and go to 0. So the series settles.", tree_of(rest)), ("But without the signs, it doesn't. " + steps[0][0], steps[0][1]), *steps[1:]]
    return fine, fine, steps


RACE = "Far out, powers beat logarithms, b^{k} beats every power of {k}, {k}! beats every b^{k}, and {k}^{k} beats {k}!"


def far_out(e: Expr, k: str) -> tuple | None:
    """Where ``e`` goes when ``k`` grows without end, from how fast its parts grow. None when that can't be told."""
    if not has(e, k) or letters(e) != [k]:
        return None
    try:
        turns, rest, waves = _signs(_tidy(e, k), k)
        size = _size(rest, k)
        near = [evalf(subs(rest, {k: num(v)})) for v in (12, 30)]
        if size is None or waves or any(isinstance(v, complex) for v in near) or (turns and size.direction >= 0):
            return None
        if size.direction < 0:
            out = ZERO
        else:
            out = simplify(size.c) if size.direction == 0 else INF if evalf(size.c) > 0 else neg(INF)
            if near[1] * evalf(size.c) <= 0:
                return None
            if evalf(subs(e, {k: num(30)})) * near[1] < 0:  # the size has lost its minus sign
                out = neg(out)
    except (MathError, OverflowError, TypeError):
        return None
    return out, [(RACE.format(k=k), None)], ""


def converges(e: Expr, k: str, a: int = 1) -> tuple:
    """Whether the terms add up to a number when they go on without end."""
    if letters(e) not in ([k], []):
        raise MathDomainError("There is another letter in the terms, so it depends.", hint="interval(x^n/n, n, x) finds the x for which a series settles.")
    _has_values(e, k, a)
    fine, whole, steps = _verdict(e, k, a)
    if not fine:
        return "diverges", steps, "", None
    turns = _signs(_tidy(e, k), k)
    note = "" if not turns[0] and not turns[2] else "It converges absolutely: it does so without the signs, too." if whole else "It converges conditionally: it needs its signs."
    try:
        found = known_sum(e, k, a)
        if found:
            note += f"{' ' if note else ''}The sum is {_say(found[0])}."
    except MathError:
        pass
    return "converges", steps, note, None


# --- for which x --------------------------------------------------------------

def interval(e: Expr, k: str, x: str, a: int = 1) -> tuple:
    """The x for which a power series settles."""
    if k == x or not has(e, x) or any(v not in (k, x) for v in letters(e)):
        raise MathDomainError("This needs the terms of a power series, with a counting letter and an x.", hint="An example: interval(x^n/n, n, x).")
    base, up, rest = None, ZERO, []
    for b, p in _factors(e, k):
        if not has(b, x) and not has(p, x):
            rest.append(power(b, p))
            continue
        cs = coefficients(b, x)
        if has(p, x) or cs is None or len(cs) != 2 or not all(is_num(c) for c in cs):
            raise MathUnsolvedError("Only powers of x, or of x minus a number, can be in a power series.", hint="An example: interval((x - 2)^n/n, n, x).")
        lead = cs[1]
        inside = simplify(div(b, lead))
        if base is not None and base.key != inside.key:
            raise MathUnsolvedError("Only powers of x, or of x minus a number, can be in a power series.", hint="An example: interval((x - 2)^n/n, n, x).")
        base, up = inside, add(up, p)
        rest.append(power(lead, p))
    step = _linear(up, k)
    if not step or step[0] <= 0 or step[0].denominator != 1 or step[1].denominator != 1:
        raise MathDomainError(f"The exponent of {x} has to grow with {k}, such as {x}^{k} or {x}^(2{k} + 1).")
    front = mul(*rest)
    middle = simplify(neg(subs(base, {x: ZERO})))
    _has_values(front, k, a)
    turns, plain, waves = _signs(_tidy(front, k), k)
    s = None if waves else _size(plain, k)
    if s is None:
        raise MathUnsolvedError("SparkQuill can't tell how fast the numbers in front of the powers grow.")
    out = Solutions(x)
    m = num(step[0])
    size = power(fn("abs", base), m)
    if s.huge or s.fast:
        small = s.huge < 0 or not s.huge and s.fast < 0
        steps = [("The ratio test: divide the size of the next term by the size of this one.", tree_of(mul(size, _next_over(plain, k))) if not s.huge else None)]
        if small:
            out.everything, out.ranges = True, [(neg(INF), INF, False, False)]
            return out, [*steps, (f"This goes to 0, whatever {x} is. So the series settles everywhere.", None)], "The radius of convergence is infinite.", None
        out.exact = [middle]
        return out, [*steps, (f"This grows without end, unless {x} is {_say(middle)}.", None)], "The radius of convergence is 0.", None
    radius = simplify(power(s.ratio, num(-1 / step[0])))
    steps = [("The ratio test: divide the size of the next term by the size of this one.", tree_of(mul(size, _next_over(plain, k)))),
             (f"Far out, that goes to {_say(mul(s.ratio, size))}, and it has to be less than 1. So {_say(fn('abs', base))} has to be less than {_say(radius)}.", None)]
    ends, open_at = [], []
    for sign in (-1, 1):
        end = simplify(add(middle, mul(num(sign), radius)))
        here = mul(front, power(mul(num(sign), radius), up))
        fine, _, why = _verdict(here, k, a)
        shown = _tidy(here, k)
        reason = why[0][0] if len(why) == 1 or fine and why[0][0].startswith("The signs") else why[-1][0]
        steps.append((f"At {x} = {_say(end)}, the terms are {_say(shown)}. {reason} The number {_say(end)} {'is part of the interval' if fine else 'is left out'}.", None))
        ends.append(end)
        open_at.append(fine)
    out.ranges = [(ends[0], ends[1], open_at[0], open_at[1])]
    return out, steps, f"The radius of convergence is {_say(radius)}.", None


# --- partial sums -------------------------------------------------------------

def partial_sums(e: Expr, k: str, a: int, count: int) -> tuple:
    """A table of the first sums."""
    if not 1 <= count <= MAX_TERMS:
        raise MathLimitError(f"There can be from 1 to {MAX_TERMS} terms.")
    if any(v != k for v in letters(e)):
        raise MathDomainError("There is another letter in the terms. Put a number in its place.")
    ts = [simplify(subs(e, {k: num(a + i)})) for i in range(count)]
    total: Expr | float = ZERO
    rows = []
    for i, t in enumerate(ts):
        if isinstance(total, Expr) and is_num(t):
            total = add(total, t)
            if total.args[0].denominator > MAX_BELOW:
                total = evalf(total)
        else:
            total = (evalf(total) if isinstance(total, Expr) else total) + evalf(t)
        if count <= MAX_ROWS or i < 5 or i >= count - 5 or (i + 1) % (count // 10) == 0:
            rows.append([str(a + i), _say(t) if is_num(t) and t.args[0].denominator <= MAX_BELOW else decimal(evalf(t), 8), decimal(evalf(total) if isinstance(total, Expr) else total, 8)])
    return total, [], "", {"head": [k, "term", "sum so far"], "rows": rows}


# --- what a series adds up to -------------------------------------------------

def _apart(top: list[Q], low: list[Q]) -> tuple[list[Q], list[tuple[Q, int, Q]]] | None:
    """A polynomial, and ``c/(k + h)^j`` as (h, j, c). None when the bottom has other factors."""
    whole, top = poly_div(top, low)
    lead, factors = factor_poly(low)
    if any(len(f) != 2 for f, _ in factors):
        return None
    out = []
    for f, m in factors:
        h = f[0] / f[1]
        other = low
        for _ in range(m):
            other = poly_div(other, [h, Q(1)])[0]
        # top/other as powers of (k + h)
        up, down = (_shifted(p, -h) + [Q(0)] * m for p in (top, other))
        cs: list[Q] = []
        for i in range(m):
            cs.append((up[i] - sum((cs[j] * down[i - j] for j in range(i)), Q(0))) / down[0])
        out += [(h, m - i, c) for i, c in enumerate(cs) if c]
    return whole, out


def _shifted(p: list[Q], by: Q) -> list[Q]:
    """The polynomial ``p(k + by)``."""
    out = [Q(0)]
    for c in reversed(p):
        out = poly_mul(out, [by, Q(1)])
        out[0] += c
    return out


def _value(p: list[Q], at: int) -> Q:
    return sum((c * Q(at) ** i for i, c in enumerate(p)), Q(0))


def _polynomial_times_power(p: list[Q], r: Expr, a: int, named: bool = False) -> Expr:
    """The sum of ``p(k)*r^k`` from ``a`` on, for ``r`` between -1 and 1."""
    if not is_num(r) and not named:  # with a letter first, so that it can be factored
        q = sym("q")
        turned = not letters(r)  # e^(-k) looks better with e than with 1/e
        return subs(factor(together(_polynomial_times_power(p, div(ONE, q) if turned else q, a, True))), {"q": div(ONE, r) if turned else r})
    p = _shifted(p, Q(a))
    found: list[Expr] = []
    for j in range(len(p)):
        found.append(div(ONE, sub(ONE, r)) if j == 0 else mul(div(r, sub(ONE, r)), add(*(mul(num(math.comb(j, i)), v) for i, v in enumerate(found)))))
    return mul(power(r, num(a)) if a else ONE, add(*(mul(num(c), v) for c, v in zip(p, found))))


def _whole_or_half(h: Q, a: int) -> bool:
    return h.denominator <= 2 and 0 < h + a <= MAX_SHIFT


def _plain_poles(poles: list, a: int) -> Expr | None:
    """The sum of ``c/(k + h)^j`` from ``a`` on, added up over all of ``poles``."""
    if sum((c for _, j, c in poles if j == 1), Q(0)) or any(not _whole_or_half(h, a) or j > 1 and j not in ZETA for h, j, _ in poles):
        return None
    out = []
    for h, j, c in poles:
        first = h + a
        half = first.denominator == 2
        gone = sum((1 / (first - i) ** j for i in range(1, math.ceil(first))), Q(0))
        if j == 1:
            out.append(mul(num(-c), sub(num(gone), mul(TWO, fn("ln", TWO)) if half else ZERO)))
        else:
            out.append(mul(num(c), sub(mul(num(ZETA[j] * (2 ** j - 1 if half else 1)), power(PI, num(j))), num(gone))))
    return add(*out)


def _root_of(r: Expr) -> tuple[Expr, bool]:
    """The square root of the size of ``r``, and whether ``r`` is negative."""
    below = split_coef(r)[0] < 0
    s = power(neg(r) if below else r, HALF)
    parts = [f.args[0] if f.kind == "f" and f.name == "abs" else f for f in (s.args if s.kind == "*" else (s,))]
    return mul(*parts), below


def _poles_times_power(poles: list, r: Expr, a: int) -> Expr | None:
    """The sum of ``r^k*c/(k + h)^j`` from ``a`` on."""
    out = []
    for h, j, c in poles:
        if not _whole_or_half(h, a) or j > 1 and (r.key != "-1" or h.denominator == 2 or j not in ZETA):
            return None
        first = h + a
        if h.denominator == 2:  # 1/(k + h) is 2/odd, and r^k is a power of the root
            s, below = _root_of(r)
            all_odd = fn("atan", s) if below else mul(HALF, fn("ln", div(add(ONE, s), sub(ONE, s))))
            odd = int(2 * first)
            gone = add(*(mul(num((-1 if below and n % 4 == 3 else 1), n), power(s, num(n))) for n in range(1, odd, 2)))
            turn = (-1) ** (((odd - 1) // 2 - a) % 2) if below else 1
            out.append(mul(num(2 * c * turn), power(s, num(2 * a - odd)), sub(all_odd, gone)))
            continue
        all_of = neg(fn("ln", sub(ONE, r))) if j == 1 else mul(num(ZETA[j] * (Q(2) ** (1 - j) - 1)), power(PI, num(j)))
        gone = add(*(mul(num(1, n ** j), power(r, num(n))) for n in range(1, int(first))))
        out.append(mul(num(c), power(r, num(-h)), sub(all_of, gone)))
    return add(*out)


def _over_factorial(p: list[Q], r: Expr, step: int, b: int, a: int) -> Expr | None:
    """The sum of ``p(k)*r^k/(step*k + b)!`` from ``a`` on, for a step of 1 or 2."""
    if step == 1:
        start = a + b
        if not 0 <= start <= MAX_SHIFT:
            return None
        p = _shifted(p, Q(-b))  # now it's p(n)*r^(n - b)/n!
        out: list = []
        for j in range(len(p)):  # n(n - 1)...(n - j + 1) turns r^n/n! into r^j*e^r
            c = _value(p, j)
            for i, (_, part) in enumerate(out):
                c -= part * math.perm(j, i)
            out.append((j, c / math.factorial(j)))
        whole = mul(power(E, r), add(*(mul(num(c), power(r, num(j)) if j else ONE) for j, c in out)))
        gone = add(*(mul(num(_value(p, n) / math.factorial(n)), power(r, num(n)) if n else ONE) for n in range(start)))
        return mul(power(r, num(-b)) if b else ONE, sub(whole, gone))
    if step != 2 or len(p) != 1:
        return None
    s, below = _root_of(r)
    odd, first = b % 2, 2 * a + b
    if not 0 <= first <= MAX_SHIFT:
        return None
    all_of = fn(("sin" if odd else "cos") if below else ("sinh" if odd else "cosh"), s)
    gone = add(*(mul(num((-1 if below and (n - odd) // 2 % 2 else 1), math.factorial(n)), power(s, num(n)) if n else ONE) for n in range(odd, first, 2)))
    turn = (-1) ** ((b - odd) // 2 % 2) if below else 1
    return mul(num(p[0] * turn), power(s, num(-b)) if b else ONE, sub(all_of, gone))


def _where(r: Expr) -> str:
    """For which letters a geometric series with the ratio ``r`` settles."""
    names = letters(r)
    c, rest = split_coef(r)
    if len(names) == 1 and (rest.key == names[0] or rest.kind == "^" and rest.args[0].key == names[0] and is_int(rest.args[1]) and rest.args[1].args[0] > 0):
        m = ONE if rest.kind == "s" else rest.args[1]
        return f"This is true when abs({names[0]}) is less than {_say(simplify(power(num(abs(c)), neg(div(ONE, m)))))}."
    return f"This is true when {_say(r)} is between -1 and 1."


def known_sum(e: Expr, k: str, a: int) -> tuple | None:
    """What a series adds up to, when it belongs to one of the families with a known sum: a value, steps and a note. None when it doesn't."""
    r, front, rational, below = ONE, [], [], None
    e = _tidy(e, k)
    for b, x in _factors(e, k):
        if has(x, k):
            ab = _linear(x, k)
            if has(b, k) or not ab or ab[0].denominator != 1:
                return None
            r, front = mul(r, power(b, num(ab[0]))), [*front, power(b, num(ab[1]))]
        elif b.kind == "f" and b.name == "factorial" and has(b, k):
            ab = _linear(b.args[0], k)
            if below or not ab or x.key != "-1" or ab[0] not in (1, 2) or ab[1].denominator != 1:
                return None
            below = (int(ab[0]), int(ab[1]))
        elif has(b, k):
            rational.append(power(b, x))
        else:
            front.append(power(b, x))
    top, low = (poly_of(p, k) for p in as_fraction(together(mul(*rational))))
    if not top or not low:
        return None
    if is_num(r) and not below and (abs(r.args[0]) > 1 or r.key == "1" and len(top) >= len(low)):
        return None
    note = "" if not letters(r) or below else _where(r)
    parts = _apart(top, low)
    if parts is None:
        return None
    whole, poles = parts
    if below:
        out = None if poles else _over_factorial(whole, r, *below, a)
        said = "The series of e^x, x^k/k!, is behind this one." if below[0] == 1 else "The series of a sine and a cosine, with every other factorial, are behind this one."
        steps = [(said, None)]
    elif r.key == "1":
        out = _plain_poles(poles, a)
        steps = []
        if len(poles) > 1:
            steps = [("Take the fraction apart.", tree_of(add(*(mul(num(c), power(add(sym(k), num(h)), num(-j))) for h, j, c in poles))))]
        top_power = max(j for _, j, _ in poles)
        if top_power == 1 and len({h.denominator for h, _, _ in poles}) == 1:
            steps.append(("Each part turns up again some terms later with the other sign, so nearly everything cancels.", None))
        elif top_power == 1:
            steps.append(("The even and the odd parts together are the series of ln(2).", None))
        elif top_power in ZETA:
            steps.append((f"The sum of {_say(power(sym(k), num(-top_power)))} from 1 on is known. Euler found it.", tree_of(mul(num(ZETA[top_power]), power(PI, num(top_power))))))
    else:
        if r.key == "-1" and any(whole):
            return None
        first = _polynomial_times_power(whole, r, a) if any(whole) else ZERO
        rest = _poles_times_power(poles, r, a) if poles else ZERO
        out = None if rest is None else add(first, rest)
        steps = []
        if any(whole):
            steps.append(("The derivative of the geometric series brings the powers of the counting letter down in front." if len(whole) > 1 else "This is a geometric series.", None))
        if any(j > 1 for _, j, _ in poles):
            steps.append(("Without the signs, this sum is known. Take every second term away twice, and the signs are there.", None))
        elif poles:
            steps.append(("This belongs to the series of a logarithm, x + x^2/2 + x^3/3 + ... = -ln(1 - x)." if all(h.denominator == 1 for h, _, _ in poles) else "This belongs to the series of the arctangent, x - x^3/3 + x^5/5 - ..., or to its twin without the signs.", None))
    if out is None:
        return None
    value = upright(simplify(mul(*front, out)))
    return value, steps, note


# --- functions as polynomials without an end ----------------------------------

def taylor(e: Expr, x: str, at: Expr, order: int) -> tuple:
    """The Taylor polynomial, with a table of the derivatives."""
    value = ca.taylor(e, x, at, order)
    rows, d, k = [], e, 1
    for n in range(order + 1):
        if n:
            d, k = simplify(ca.diff(d, x)), k * n
        here = simplify(subs(d, {x: at}))
        rows.append([str(n), _say(d), _say(here), _say(div(here, num(k)))])
    by = _say(sym(x) if is_zero(at) else sub(sym(x), at))
    steps = [(f"Take the derivatives, put in {x} = {_say(at)}, and divide by {'0!, 1!, 2! and so on' if order > 1 else '0! and 1!'}. The table shows them.", None),
             (f"The last column gives the numbers in front of the powers of {by}.", tree_of(value))] if order else []
    return value, steps, "", {"head": ["n", "derivative", f"at {_say(at)}", "divided by n!"], "rows": rows}


def taylor_error(e: Expr, x: str, at: Expr, order: int, place: Expr) -> tuple:
    """How far a Taylor polynomial is from the function at one place, and how far it can be at most."""
    if letters(e) not in ([x], []) or letters(at) or letters(place):
        raise MathDomainError("Only x can be a letter here.", hint="An example: taylorerror(sin(x), 0, 5, 1).")
    p = ca.taylor(e, x, at, order)
    d = e
    for _ in range(order + 1):
        d = simplify(ca.diff(d, x))
    run, a, b = compile_real(d), evalf(at), evalf(place)
    real, guess = compile_real(e)({x: b}), compile_real(p)({x: b})
    most = max(abs(run({x: a + (b - a) * i / (LOOKS - 1)})) for i in range(LOOKS))
    limit = most * abs(b - a) ** (order + 1) / math.factorial(order + 1)
    off = abs(real - guess)
    n = order + 1
    steps = [("The Taylor polynomial:", tree_of(p)),
             (f"At {x} = {_say(place)}, it gives {decimal(guess)}. The function gives {decimal(real)}.", None),
             (f"The next derivative, number {n}, is at most {decimal(most, 4)} in size between {_say(at)} and {_say(place)}.", tree_of(d)),
             (f"So the error is at most {decimal(most, 4)}*{decimal(abs(b - a), 6)}^{n}/{n}!, which is {decimal(limit, 4)}.", None)]
    return (0.0 if off < 1e-15 * max(1.0, abs(real)) else float(decimal(off, 4))), steps, "This is how far the polynomial is from the function there.", None


def _general(u: Expr, name: str, k: Expr) -> tuple[Expr, int]:
    """The general term of a well-known series, and where it starts."""
    two = mul(TWO, k)
    sign = power(MINUS, k)
    if name == "exp":
        return div(power(u, k), fn("factorial", k)), 0
    if name in ("sin", "sinh"):
        return mul(sign if name == "sin" else ONE, div(power(u, add(two, ONE)), fn("factorial", add(two, ONE)))), 0
    if name in ("cos", "cosh"):
        return mul(sign if name == "cos" else ONE, div(power(u, two), fn("factorial", two))), 0
    if name == "atan":
        return mul(sign, div(power(u, add(two, ONE)), add(two, ONE))), 0
    if name == "ln":  # of 1 - u
        return neg(div(power(u, k), k)), 1
    if name == "once":  # 1/(1 - u)
        return power(u, k), 0
    return mul(add(k, ONE), power(u, k)), 0  # 1/(1 - u)^2


SOURCES = {"exp": "e^u is the sum of u^k/k!.", "sin": "sin(u) is u - u^3/3! + u^5/5! - ...", "cos": "cos(u) is 1 - u^2/2! + u^4/4! - ...", "sinh": "sinh(u) is u + u^3/3! + u^5/5! + ...",
           "cosh": "cosh(u) is 1 + u^2/2! + u^4/4! + ...", "atan": "arctan(u) is u - u^3/3 + u^5/5 - ...", "ln": "ln(1 - u) is -u - u^2/2 - u^3/3 - ...", "once": "1/(1 - u) is 1 + u + u^2 + u^3 + ...",
           "twice": "1/(1 - u)^2 is 1 + 2u + 3u^2 + 4u^3 + ..., the derivative of the geometric series."}
HOW_SERIES = "It knows e^x, sines, cosines, arctangents, logarithms and fractions, such as powerseries(x*e^(-x^2), 0)."


def _monomial(e: Expr, x: str) -> bool:
    cs = coefficients(e, x)
    return cs is not None and len(cs) > 1 and all(is_zero(c) for c in cs[:-1])


def _one_minus(b: Expr, x: str) -> tuple[Expr, Expr] | None:
    """``c`` and ``u`` with ``b = c*(1 - u)``, where ``u`` is a number times a power."""
    cs = coefficients(b, x)
    if cs is None or len(cs) < 2 or is_zero(cs[0]) or any(not is_zero(c) for c in cs[1:-1]):
        return None
    return cs[0], simplify(neg(mul(div(cs[-1], cs[0]), power(sym(x), num(len(cs) - 1)))))


def _term_tree(e: Expr, x: str, k: str, back: Expr):
    """The general term in the usual order: ``(-1)^k*x^(2k + 1)/(2k + 1)!``, with ``back`` in place of ``x``."""
    up, r, front, turns, rest = ZERO, Q(1), Q(1), [], []
    for f in e.args if e.kind == "*" else (e,):
        b, p = f.args if f.kind == "^" else (f, ONE)
        for g in b.args if b.kind == "*" else (b,):
            h, q = (g.args[0], mul(g.args[1], p)) if g.kind == "^" else (g, p)
            ab = _linear(q, k) if is_num(h) else None
            if h.key == x:
                up = add(up, expand(q))
            elif ab:
                r, front = r * h.args[0] ** int(ab[0]), front * h.args[0] ** int(ab[1])
            elif is_num(h) and is_int(q):
                front *= h.args[0] ** int(q.args[0])
            else:
                rest.append(power(h, q))
    n = sym(k)
    if r < 0:
        turns = [tree_of(power(MINUS, n if front > 0 else add(n, ONE)))]
        r, front = -r, abs(front)
    plain = mul(num(front), *rest, *(power(num(b), q) for b, q in ((r.numerator, n), (r.denominator, neg(n))) if b != 1), power(sym(x), up) if not is_zero(up) else ONE)
    t = tree_of(subs(plain, {x: back}))
    if not turns:
        return t
    top = t[1] if t[0] == "div" else t
    top = turns[0] if top == ("num", "1") else ("mul", turns[0], *(top[1:] if top[0] == "mul" else (top,)))
    return ("div", top, t[2]) if t[0] == "div" else top


def power_series(e: Expr, x: str, at: Expr) -> tuple:
    """A function as a power series: its general term, for sums without an end that are made from the well-known ones."""
    if letters(e) != [x] or letters(at):
        raise MathDomainError("This needs a function of one letter, and a number.", hint="An example: powerseries(sin(x)/x, 0).")
    k = "k" if x != "k" else "n"
    n = sym(k)
    f = e if is_zero(at) else subs(e, {x: add(sym(x), at)})
    front, found, extra = [], None, ZERO
    for g in f.args if f.kind == "*" else (f,):
        b, p = g.args if g.kind == "^" else (g, ONE)
        if not has(g, x) or g.key == x or b.key == x and is_int(p):
            front.append(g)
            continue
        hit = None
        if b.key == E.key:
            cs = coefficients(p, x)
            if cs is not None and _monomial(sub(p, cs[0]), x):
                front.append(power(E, cs[0]))
                hit = "exp", simplify(sub(p, cs[0]))
        elif p.key == "1" and b.kind == "f" and b.name in ("sin", "cos", "sinh", "cosh", "atan") and _monomial(b.args[0], x):
            hit = b.name, b.args[0]
        elif p.key == "1" and b.kind == "f" and b.name == "ln" and (made := _one_minus(b.args[0], x)):
            hit = "ln", made[1]
            extra = fn("ln", made[0])
        elif p.key in ("-1", "-2") and (made := _one_minus(b, x)):
            front.append(power(made[0], p))
            hit = ("once" if p.key == "-1" else "twice"), made[1]
        if hit is None or found is not None:
            raise MathUnsolvedError("SparkQuill can't find the pattern behind this series.", hint=HOW_SERIES + " taylor(e^x*sin(x), 0, 5) gives the first powers of any function.")
        found = hit
    if found is None:
        raise MathUnsolvedError("This is a polynomial already, or it has no series there.", hint=HOW_SERIES)
    name, u = found
    if not is_zero(extra) and front:
        raise MathUnsolvedError("SparkQuill can't find the pattern behind this series.", hint="Take the logarithm of the number out of it first.")
    term, start = _general(u, name, n)
    term = mul(*front, term)
    steps = [(f"The series behind it: {SOURCES[name]}", None)]
    if u.key != x or not is_zero(at):
        steps.append((f"Put in u = {_say(u if is_zero(at) else subs(u, {x: sym('h')}))}.", None))
    if front and mul(*front).key != "1":
        steps.append((f"Multiply every term by {_say(mul(*front) if is_zero(at) else subs(mul(*front), {x: sym('h')}))}.", None))
    back = sub(sym(x), at)
    shown = [simplify(subs(term, {k: num(start + i)})) for i in range(4)]
    if not is_zero(at):
        steps.insert(0, (f"Write {x} as {_say(at)} + h, and use h = {_say(back)}.", None))
        shown = [subs(t, {x: back}) for t in shown]
    trees = [tree_of(t) for t in ([extra] if not is_zero(extra) else []) + shown]
    steps.append(("The first terms:", ("add", *trees)))
    if name in ("ln", "once", "twice", "atan"):
        cs = coefficients(u, x)
        c, m = cs[-1], len(cs) - 1
        radius = simplify(power(fn("abs", c), num(-1, m)))
        note = f"This is true when {_say(fn('abs', back))} is less than {_say(radius)}."
    else:
        note = f"This is true for every {x}."
    series = ("call", "sum", _term_tree(term, x, k, back), ("sym", k), ("num", str(start)), ("const", "inf"))
    return (series if is_zero(extra) else ("add", tree_of(extra), series)), steps, note, None
