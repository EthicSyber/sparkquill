"""Integrals with the steps somebody would take by hand, and what they are good for: areas, average values, functions from their slopes.

Mirrors ``web/assets/js/core/math/integrals.js``. ``_plan`` finds an antiderivative and remembers how, so the steps tell the way that was
really taken. Every other function whose name doesn't start with ``_`` gives back a value, steps, a note and a table, apart from ``integrate``
and ``definite``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from fractions import Fraction as Q

from ..errors import MathConvergenceError, MathDomainError, MathError, MathLimitError, MathUnsolvedError
from . import trig
from .algebra import (Solutions, as_fraction, coefficients, factor_poly, number_tree, pick_letter, poly_diff, poly_div, poly_expr, poly_mul, poly_of, simplify,
                      solve, together)
from .calculus import diff, limit, quad
from .derivatives import MAX_STEPS, _finish, _has_easy_exponents, _is_power, _power_tree, _times
from .expr import (HALF, MINUS, ONE, TWO, ZERO, Expr, add, compile_real, decimal, div, evalf, expand, fn, has, is_int, is_num, is_positive,
                   is_zero, letters, mul, neg, num, power, same_value, split_coef, sub, subs, sym, terms_of, tree_of, walk)
from .syntax import to_text
from .systems import apart

MAX_DEPTH = 5
MAX_TRIES = 60
MULTIPLY_UP_TO = 6    # polynomials up to this degree are multiplied out
NAMES = "uvwpqrsmnk"  # for the inside of a function, one for each level
LOOK, LOOKS = 20, 997    # how far and how closely to look for crossings that have no exact form
FAR = 7                 # and how far out to compare, in powers of 10, when a limit is infinity
NOT_FOUND = "SparkQuill can't find this integral in exact form."
NOT_THERE = "The function has no value somewhere between the limits, so this integral does not exist."


def _say(v: Expr | float) -> str:
    return to_text(tree_of(v)) if isinstance(v, Expr) else decimal(v)


def _tree(v: Expr | float):
    return tree_of(v) if isinstance(v, Expr) else number_tree(decimal(v))


def _size(v: Expr | float) -> float:
    return evalf(v) if isinstance(v, Expr) else v


@dataclass(frozen=True)
class _Found:
    """An antiderivative, the rule that gave it, and what that rule worked with."""

    value: Expr
    how: str
    parts: tuple = ()


@dataclass(frozen=True)
class _Way:
    """How deep the search is, and what it has already tried."""

    depth: int = 0
    seen: dict[str, tuple[int, _Found | None]] = field(default_factory=dict)

    @property
    def letter(self) -> str:
        return f"#{self.depth}"

    def deeper(self) -> _Way:
        return _Way(self.depth + 1, self.seen)


# --- finding an antiderivative ------------------------------------------------

def _linear(e: Expr, x: str) -> Expr | None:
    """``a`` when ``e`` is ``a*x + b``."""
    cs = coefficients(e, x)
    return cs[1] if cs and len(cs) == 2 else None


def _ln(v: Expr) -> Expr:
    return fn("ln", fn("abs", v))


def _of_letter(e: Expr, x: str) -> Expr | None:
    """The formulas for one power or function of the letter itself."""
    u = sym(x)
    if e.key == x:
        return div(power(u, TWO), TWO)
    if e.kind == "^":
        b, p = e.args
        if b.key == x and not has(p, x):
            up = add(p, ONE)
            return _ln(u) if p.key == "-1" else div(power(u, up), up)
        if p.key == x and not has(b, x):
            return div(e, fn("ln", b))
        if b.kind == "f" and b.args[0].key == x and b.name in ("sin", "cos"):
            s, c = fn("sin", u), fn("cos", u)
            if p.key == "-2":
                return fn("tan", u) if b.name == "cos" else neg(power(fn("tan", u), MINUS))
            if p.key == "-1":
                return _ln(div(add(ONE, s), c) if b.name == "cos" else div(sub(ONE, c), s))
        return None
    if e.kind != "f" or e.args[0].key != x:
        return None
    made = {
        "sin": lambda: neg(fn("cos", u)), "cos": lambda: fn("sin", u), "tan": lambda: neg(_ln(fn("cos", u))),
        "sinh": lambda: fn("cosh", u), "cosh": lambda: fn("sinh", u), "tanh": lambda: fn("ln", fn("cosh", u)),
        "abs": lambda: div(mul(u, e), TWO),
    }.get(e.name)
    return made() if made else None


def _with_root(e: Expr, x: str) -> Expr | None:
    """The square root of ``a*x^2 + b``, or 1 over it."""
    if e.kind != "^" or e.args[1].key not in ("1/2", "-1/2"):
        return None
    cs = poly_of(e.args[0], x)
    if not cs or len(cs) != 3 or cs[1] != 0 or (cs[2] < 0 and cs[0] <= 0):
        return None
    r, root = power(num(abs(cs[2])), HALF), power(e.args[0], HALF)
    if cs[2] < 0:
        flat = div(fn("asin", div(mul(sym(x), r), power(num(cs[0]), HALF))), r)
    else:
        flat = div(_ln(add(mul(r, sym(x)), root)), r)
    return flat if e.args[1].key == "-1/2" else add(div(mul(sym(x), root), TWO), mul(num(cs[0] / 2), flat))


def _table(e: Expr, x: str) -> _Found | None:
    """A formula for the letter, or for ``a*x + b`` in its place."""
    done = _of_letter(e, x)
    if done is not None:
        return _Found(done, "power" if _is_power(e, x) else "known")
    u = sym("#in")
    places = [a for a in ((e, *e.args, *(e.args[0].args if e.args[0].kind == "f" else ())) if e.kind in "f^" else ()) if a.kind in "+*"]
    for t in places:
        a = _linear(t, x)
        if a is None:
            continue
        outer = subs(e, {t.key: u})
        done = None if has(outer, x) else _of_letter(outer, "#in")
        if done is not None:
            return _Found(div(subs(done, {"#in": t}), a), "inside", (t, a, outer, done))
    done = _with_root(e, x)
    return None if done is None else _Found(done, "known")


def _waves(e: Expr, x: str, way: _Way) -> _Found | None:
    """Powers and products of sines, cosines and tangents, written in another way first."""
    if e.kind == "^" and e.args[0].kind == "f" and is_int(e.args[1]) and 2 <= e.args[1].args[0] <= 12:
        b, p = e.args
        u, n = b.args[0], int(p.args[0])
        if b.name == "tan":
            less = power(b, num(n - 2))
            return _rewritten(sub(mul(less, power(fn("cos", u), num(-2))), less), "tan(u)^2 is 1/cos(u)^2 - 1.", x, way)
        if b.name in ("sin", "cos") and n % 2:  # one stays for the chain rule, the rest becomes the other one
            other = "cos" if b.name == "sin" else "sin"
            return _rewritten(mul(b, power(sub(ONE, power(fn(other, u), TWO)), num(n // 2))), f"{b.name}(u)^2 is 1 - {other}(u)^2.", x, way)
    fs = [f.args if f.kind == "^" else (f, ONE) for f in (e.args if e.kind == "*" else (e,))]
    if len(fs) > 1 and all(b.kind == "f" and b.name in ("sin", "cos", "tan") and is_int(p) for b, p in fs) and any(b.name == "tan" for b, _ in fs):
        return _rewritten(_without_tangents(e), "tan(u) is sin(u)/cos(u).", x, way)
    if len(fs) == 2 and {b.name for b, _ in fs if b.kind == "f"} == {"sin", "cos"} and fs[0][0].args[0].key == fs[1][0].args[0].key and all(
            is_int(p) and -8 <= p.args[0] < 0 for _, p in fs):
        return _rewritten(add(*(mul(e, power(b, TWO)) for b, _ in fs)), "The 1 on top is sin(u)^2 + cos(u)^2.", x, way)
    if len(fs) == 2 and {b.name for b, _ in fs if b.kind == "f"} == {"sin", "cos"} and fs[0][0].args[0].key == fs[1][0].args[0].key and all(is_int(p) for _, p in fs):
        (b, n), (low, m) = sorted(((b, int(p.args[0])) for b, p in fs), key=lambda f: -f[1])
        if m < 0 < n <= 8 and n % 2 == 0 and m >= -8:
            new = expand(mul(power(sub(ONE, power(low, TWO)), num(n // 2)), power(low, num(m))))
            return _rewritten(new, f"{b.name}(u)^2 is 1 - {low.name}(u)^2.", x, way)
    if all(b.kind == "f" and b.name in ("sin", "cos") and is_int(p) and 0 < p.args[0] <= 12 for b, p in fs):
        odd = next(((b, int(p.args[0])) for b, p in fs if p.args[0] % 2), None)
        if len(fs) == 2 and odd and fs[0][0].args[0].key == fs[1][0].args[0].key:
            b, n = odd
            other, times = next(f for f in fs if f[0] is not b)
            return _rewritten(mul(b, power(other, times), power(sub(ONE, power(other, TWO)), num(n // 2))), f"{b.name}(u)^2 is 1 - {other.name}(u)^2.", x, way)
        flat = trig.put_together(e)[0]
        if flat.kind == "+" or flat.key != e.key and flat.kind != "f":
            return _rewritten(flat, "Write it as a sum of waves, without products.", x, way)
    return None


def _rewritten(new: Expr, words: str, x: str, way: _Way) -> _Found | None:
    inner = _plan(new, x, way.deeper())
    return None if inner is None else _Found(inner.value, "rewrite", (words, new, inner))


def _lower(e: Expr, x: str, way: _Way) -> _Found | None:
    """``1/cos(u)^3`` and the like: integration by parts lowers the power by 2."""
    if e.kind != "^" or e.args[0].kind != "f" or e.args[0].name not in ("sin", "cos") or not is_int(e.args[1]) or not -12 <= e.args[1].args[0] <= -3:
        return None
    b, n = e.args[0], -int(e.args[1].args[0])
    a = _linear(b.args[0], x)
    if a is None:
        return None
    other = fn("sin", b.args[0]) if b.name == "cos" else neg(fn("cos", b.args[0]))
    first, k, rest = div(mul(other, power(b, num(1 - n))), mul(a, num(n - 1))), num(n - 2, n - 1), power(b, num(2 - n))
    inner = _plan(rest, x, way.deeper())
    return None if inner is None else _Found(add(first, mul(k, inner.value)), "lower", (first, k, rest, inner))


def _triangle(e: Expr, x: str, way: _Way) -> _Found | None:
    """``sqrt(a^2 - x^2)`` and the like, times a power of the letter: the root is a side of a right triangle."""
    fs = _factors(e)
    root = next((f for f in fs if f.kind == "^" and is_num(f.args[1]) and f.args[1].args[0].denominator == 2 and f.args[0].kind == "+"), None)
    cs = None if root is None else poly_of(root.args[0], x)
    if not cs or len(cs) != 3 or any(f is not root and coefficients(f, x) is None and not _is_power(f, x) for f in fs):
        return None
    name = way.letter
    w = sym(name)
    if cs[1]:  # complete the square first
        h = num(-cs[1] / (2 * cs[2]))
        moved = expand(mul(power(expand(subs(root.args[0], {x: add(w, h)})), root.args[1]), *(subs(f, {x: add(w, h)}) for f in fs if f is not root)))
        return _put(sub(sym(x), h), moved, x, way)
    if cs[0] <= 0 and cs[2] <= 0:
        return None
    side, front = power(num(abs(cs[0])), HALF), power(num(abs(cs[2])), HALF)
    size = div(side, front)
    s, c, t = fn("sin", w), fn("cos", w), div(mul(front, sym(x)), side)
    plain = power(root.args[0], HALF)
    if cs[2] < 0:
        place, other, step = mul(size, s), mul(side, c), mul(size, c)
        back = {s.key: t, c.key: div(plain, side), name: fn("asin", t)}
    elif cs[0] > 0:
        place, other, step = div(mul(size, s), c), div(side, c), div(size, power(c, TWO))
        back = {s.key: div(mul(front, sym(x)), plain), c.key: div(side, plain), name: fn("atan", t)}
    else:
        place, other, step = div(size, c), div(mul(side, s), c), div(mul(size, s), power(c, TWO))
        back = {s.key: div(plain, mul(front, sym(x))), c.key: power(t, MINUS), name: fn("acos", power(fn("abs", t), MINUS))}
    rest = simplify(mul(power(other, num(root.args[1].args[0] * 2)), step, *(subs(f, {x: place}) for f in fs if f is not root)))
    inner = _plan(rest, name, way.deeper())
    if inner is None:
        return None
    whole = trig.take_apart(inner.value)[0]
    if cs[2] < 0:  # only one cosine, so that everything has the same root
        flat = expand(subs(whole, {t.key: mul(power(sub(ONE, power(s, TWO)), num(t.args[1].args[0] // 2)), power(c, num(t.args[1].args[0] % 2)))
                                   for t in walk(whole) if t.kind == "^" and t.args[0].key == c.key and is_int(t.args[1]) and t.args[1].args[0] > 1}))
    else:  # these logarithms are shorter without a number that goes into C
        flat = subs(trig.take_apart(subs(inner.value, {_ln(div(add(ONE, s), c)).key: sym("#p"), _ln(div(sub(ONE, c), s)).key: sym("#q")}))[0],
                    {"#p": _ln(add(mul(front, sym(x)), plain)), "#q": _ln(div(sub(plain, side), sym(x)))})
    return _Found(subs(_without_tangents(flat), back), "triangle", (place, simplify(step), other, plain, rest, name, inner, simplify(back[s.key]), simplify(back[c.key]), whole))


def _swap(e: Expr, t: Expr, x: str, u: Expr) -> Expr | None:
    """``e`` over the derivative of ``t``, with ``u`` for ``t``, or None if ``x`` doesn't go away."""
    d = together(diff(t, x))
    if is_zero(d):
        return None
    changes, back = {t.key: u}, u
    moving = [s for s in terms_of(t) if has(s, x)]
    if len(moving) == 1 and len(terms_of(t)) > 1:  # with u = x^2 + 1, x^2 is u - 1
        back = div(sub(u, sub(t, moving[0])), mul(*(f for f in _factors(moving[0]) if not has(f, x))))
        moving = [mul(*(f for f in _factors(moving[0]) if has(f, x)))]
        changes[moving[0].key] = back
    if len(moving) == 1 and moving[0].kind == "^":  # e^(2x) is the square of e^x
        for w in walk(e):
            if w.kind == "^" and w.args[0].key == moving[0].args[0].key:
                times = simplify(div(w.args[1], moving[0].args[1]))
                if is_int(times):
                    changes[w.key] = power(back, times)
    for shorten in (lambda v: v, together, _without_tangents):
        rest = subs(shorten(div(e, d)), changes)
        if has(rest, x):
            rest = shorten(div(subs(e, changes), d))
        if not has(rest, x):
            break
    if has(rest, x) and len(moving) == 1 and moving[0].key == x:
        rest = subs(rest, {x: back})
    if has(rest, x):
        return None
    flat = expand(rest)
    return flat if all(_is_power(s, u.key) for s in terms_of(flat)) and len(terms_of(flat)) <= MULTIPLY_UP_TO + 1 else rest


def _without_tangents(e: Expr) -> Expr:
    return subs(e, {t.key: div(fn("sin", t.args[0]), fn("cos", t.args[0])) for t in walk(e) if t.kind == "f" and t.name == "tan"})


def _factors(e: Expr) -> tuple[Expr, ...]:
    return e.args if e.kind == "*" else (e,)


def _insides(e: Expr, x: str) -> list[Expr]:
    """What could be called u: sums first, plain powers of the letter last."""
    out: dict[str, Expr] = {}
    for t in walk(e):
        for a in (t, *(t.args if t.kind in "f^" else ())):
            if has(a, x) and a.key not in (x, e.key) and not (a.kind == "^" and is_num(a.args[1]) and a.args[0].key != x):
                out[a.key] = a
                for smaller in _roots_of(a, x):
                    out[smaller.key] = smaller
    kind = {"+": 0, "^": 2}
    return sorted(out.values(), key=lambda t: (kind.get(t.kind, 1) if t.kind != "^" or is_num(t.args[1]) else 1, len(t.key), t.key))


def _roots_of(t: Expr, x: str) -> list[Expr]:
    """``x^2`` for ``x^4``, and ``e^x`` for ``e^(2x)``."""
    if t.kind != "^":
        return []
    b, p = t.args
    if b.key == x and is_int(p) and p.args[0] > 3:
        return [power(b, num(k)) for k in range(2, int(p.args[0])) if p.args[0] % k == 0]
    times = split_coef(p)[0]
    return [power(b, div(p, num(times)))] if not has(b, x) and times.denominator == 1 and abs(times) > 1 else []


def _swaps(e: Expr, x: str, u: Expr) -> list[tuple[Expr, Expr]]:
    out = []
    for t in _insides(e, x):
        if t.kind == "*" and _linear(t, x) is not None:  # u = 2x alone helps with nothing
            continue
        try:
            rest = _swap(e, t, x, u)
        except (MathUnsolvedError, MathDomainError, MathLimitError):
            continue
        if rest is not None:
            out.append((t, rest))
    return out


def _is_single(e: Expr, u: str) -> bool:
    """A number times one power or function of ``u``."""
    fs = [f for f in (e.args if e.kind == "*" else (e,)) if has(f, u)]
    return e.kind != "+" and (not fs or len(fs) == 1 and _of_letter(fs[0], u) is not None)


def _put(t: Expr, rest: Expr, x: str, way: _Way) -> _Found | None:
    name = way.letter
    inner = _plan(rest, name, way.deeper())
    return None if inner is None else _Found(subs(inner.value, {name: t}), "swap", (t, rest, name, inner))


def _plan(e: Expr, x: str, way: _Way | None = None) -> _Found | None:
    way = way or _Way()
    before = way.seen.get(e.key)
    if before and before[0] <= way.depth:
        return before[1]
    if way.depth > MAX_DEPTH or len(way.seen) > MAX_TRIES:
        return None
    way.seen[e.key] = (way.depth, None)
    found = _search(e, x, way)
    way.seen[e.key] = (way.depth, found)
    return found


def _search(e: Expr, x: str, way: _Way) -> _Found | None:
    if not has(e, x):
        return _Found(mul(e, sym(x)), "still")
    if e.kind == "+":
        out = []
        for t in e.args:
            out.append(_plan(t, x, way))
            if out[-1] is None:
                return None
        return _Found(add(*(f.value for f in out)), "sum", tuple(zip(e.args, out)))
    front = mul(*(f for f in _factors(e) if not has(f, x)))
    if front.key != "1":
        rest = mul(*(f for f in _factors(e) if has(f, x)))
        found = _easy_swap(front, _swaps(rest, x, sym(way.letter)), x, way) if _table(rest, x) is None else None
        if found is not None:
            return found
        inner = _plan(rest, x, way)
        return None if inner is None else _Found(mul(front, inner.value), "factor", (front, rest, inner))
    found = _triangle(e, x, way) if e.kind == "^" and e.args[1].key == "1/2" else None
    found = found or _table(e, x) or _lower(e, x, way)
    if found is not None:
        return found
    swaps = _swaps(e, x, sym(way.letter))
    found = _easy_swap(ONE, swaps, x, way)
    if found is not None:
        return found
    flat = expand(e)
    if flat.kind == "+" and all(_is_power(t, x) for t in flat.args):
        cs = coefficients(flat, x)
        if cs is None or len(cs) <= MULTIPLY_UP_TO + 1:
            inner = _plan(flat, x, way)
            return None if inner is None else _Found(inner.value, "expand", (flat, inner))
    found = _rational(e, x) or _waves(e, x, way)
    if found is not None:
        return found
    for t, rest in swaps:
        found = _put(t, rest, x, way)
        if found is not None:
            return found
    found = _triangle(e, x, way) or _parts(e, x, way)
    if found is not None or flat.kind != "+":
        return found
    inner = _plan(flat, x, way.deeper())
    return None if inner is None else _Found(inner.value, "expand", (flat, inner))


def _easy_swap(front: Expr, swaps: list, x: str, way: _Way) -> _Found | None:
    """The chain rule backwards: the derivative of the inside is there, and only one power or function is left."""
    name = way.letter
    easy = [s for s in swaps if _is_single(s[1], name)]
    best = [s for s in easy if has(s[1], name)]
    for t, rest in [*(s for s in best if _sign(s[1]) > 0), *best, *easy]:
        found = _put(t, mul(front, rest), x, way)
        if found is not None:
            return found
    return None


def _sign(e: Expr) -> int:
    """The sign of the number in front."""
    fs = _factors(e)
    return -1 if is_num(fs[0]) and fs[0].args[0] < 0 else 1


def _parts(e: Expr, x: str, way: _Way) -> _Found | None:
    """A logarithm, an inverse function or a polynomial, times something with a known integral."""
    for first in ("ln", "log", "asin", "acos", "atan", "poly"):
        for f in _factors(e):
            base = f.args[0] if f.kind == "^" and is_int(f.args[1]) and f.args[1].args[0] > 0 else f
            if not coefficients(f, x) if first == "poly" else not (base.kind == "f" and base.name == first):
                continue
            other = mul(*(g for g in _factors(e) if g is not f))
            g = _plan(other, x, way.deeper())
            if g is None or g.value.key == e.key:
                continue
            left = simplify(mul(g.value, diff(f, x)))
            rest = _plan(expand(left), x, way.deeper())
            if rest is not None:
                return _Found(sub(mul(f, g.value), rest.value), "parts", (f, other, g.value, left, rest))
    waves = [f for f in _factors(e) if f.kind == "f" and f.name in ("sin", "cos")]
    rest = mul(*(f for f in _factors(e) if f not in waves))
    if len(waves) == 1 and rest.kind == "^" and not has(rest.args[0], x):  # e^(ax) times a wave
        a, b = _linear(mul(rest.args[1], fn("ln", rest.args[0])), x), _linear(waves[0].args[0], x)
        if a is not None and b is not None:
            s, c = fn("sin", waves[0].args[0]), fn("cos", waves[0].args[0])
            top = sub(mul(a, s), mul(b, c)) if waves[0].name == "sin" else add(mul(a, c), mul(b, s))
            return _Found(div(mul(rest, top), add(mul(a, a), mul(b, b))), "twice")
    return None


def _rational(e: Expr, x: str) -> _Found | None:
    """Partial fractions."""
    top, low = as_fraction(e)
    a, b = poly_of(top, x), poly_of(low, x)
    if not a or not b or len(b) < 2:
        return None
    whole, a = poly_div(a, b)
    out = [mul(num(c / (k + 1)), power(sym(x), num(k + 1))) for k, c in enumerate(whole)]
    if a == [0]:
        return _Found(add(*out), "expand", (poly_expr(whole, x), _plan(poly_expr(whole, x), x)))
    c, fs = factor_poly(b)
    if any(len(f) > 3 for f, _ in fs) or any(len(f) == 3 and k > 1 for f, k in fs):
        return None
    # unknowns: A/(f^j) for first-degree factors, (Ax + B)/f for quadratic ones
    n = len(b) - 1
    columns, made = [], []
    for f, k in fs:
        for j in range(1, k + 1):
            rest = [c]
            for g, m in fs:
                for _ in range(m - j if g is f else m):
                    rest = poly_mul(rest, g)
            columns.append(rest)
            made.append((f, j, 0))
            if len(f) == 3:
                columns.append(poly_mul(rest, [Q(0), Q(1)]))
                made.append((f, j, 1))
    rows = [[(col[i] if i < len(col) else Q(0)) for col in columns] + [a[i] if i < len(a) else Q(0)] for i in range(n)]
    for i in range(n):  # the matrix is always invertible here
        k = next(r for r in range(i, n) if rows[r][i])
        rows[i], rows[k] = rows[k], rows[i]
        rows[i] = [v / rows[i][i] for v in rows[i]]
        for r in range(n):
            if r != i and rows[r][i]:
                rows[r] = [v - rows[r][i] * w for v, w in zip(rows[r], rows[i])]
    found = [row[-1] for row in rows]
    for i, (f, j, up) in enumerate(made):
        if up:
            continue
        fx = poly_expr(f, x)
        if len(f) == 2:
            v = num(found[i] / f[1])
            out.append(mul(v, _ln(fx)) if j == 1 else mul(v, num(1, 1 - j), power(fx, num(1 - j))))
            continue
        q, p = found[i], found[i + 1]
        d = num(4 * f[2] * f[0] - f[1] ** 2)
        out.append(mul(num(p / (2 * f[2])), _ln(fx)))
        if d.args[0] > 0:
            root = power(d, HALF)
            out.append(mul(num(2 * (q - p * f[1] / (2 * f[2]))), power(root, MINUS), fn("atan", div(poly_expr(poly_diff(f), x), root))))
        else:
            root = power(neg(d), HALF)
            s = poly_expr(poly_diff(f), x)
            out.append(mul(num(q - p * f[1] / (2 * f[2])), power(root, MINUS), _ln(div(sub(s, root), add(s, root)))))
    return _Found(add(*out), "apart")


def _is_above_zero(e: Expr, x: str) -> bool:
    """Surely positive for every ``x``: ``x^2 + 1``, ``e^x + 1`` and the like."""
    p = poly_of(e, x)
    if p and len(p) == 3 and p[2] > 0 and p[1] ** 2 < 4 * p[2] * p[0]:
        return True
    level = lambda t: t.kind == "^" and is_num(t.args[1]) and t.args[1].args[0].numerator % 2 == 0 or t.kind == "f" and t.name == "abs"  # noqa: E731
    not_below = lambda t: all(is_positive(f) or level(f) for f in (t.args if t.kind == "*" else (t,)))  # noqa: E731
    ts = terms_of(e)
    return all(map(not_below, ts)) and any(map(is_positive, ts))


def _tidy(value: Expr, e: Expr, x: str) -> Expr:
    """The shortest form: a sum of powers stays a sum, and no absolute value stands around something positive."""
    out = expand(value) if all(_is_power(t, x) for t in terms_of(e)) else simplify(value)
    sure = {t.key: t.args[0] for t in walk(out) if t.kind == "f" and t.name == "abs" and _is_above_zero(t.args[0], x)}
    sure |= {t.key: power(expand(t.args[0]), t.args[1]) for t in walk(out) if t.kind == "^" and is_num(t.args[1]) and t.args[1].args[0].denominator == 2
             and any(p.kind == "^" and p.args[0].kind == "+" for p in (split_coef(v)[1] for v in terms_of(t.args[0]))) and coefficients(t.args[0], x) is not None}
    return subs(out, sure) if sure else out


def _antiderivative(e: Expr, x: str) -> tuple[Expr, _Found]:
    found = _plan(e, x)
    if found is not None:
        out = _tidy(found.value, e, x)
        out = add(*(t for t in terms_of(out) if has(t, x)))  # any other number is part of C
        if same_value(diff(out, x), e):
            return out, found
    raise MathUnsolvedError(NOT_FOUND, hint="With two limits, nint gives it as a decimal.")


def integrate(e: Expr, x: str) -> Expr:
    """An antiderivative, without the ``+ C``. It is checked by taking its derivative."""
    return _antiderivative(e, x)[0]


# --- telling how ----------------------------------------------------------------

def _shown(e: Expr, names: dict[str, str]) -> Expr:
    """With the letters a reader sees in place of the ones used inside."""
    return subs(e, {k: sym(v) for k, v in names.items()})


def _powers(e: Expr, x: str) -> list:
    out = tree_of(_tidy(_plan(e, x).value, e, x))
    ts = terms_of(e)
    ups = [t for t in ts if not same_value(mul(t, sym(x)), ONE) and has(mul(t, sym(x)), x)]
    logs = [t for t in ts if not has(simplify(mul(t, sym(x))), x)]
    first = [] if _has_easy_exponents(e, x) or not ups else [("Write it with exponents.", _power_tree(e))]
    words = "The exponent gets 1 bigger, and then you divide by the new exponent." if any(has(t, x) for t in ups if t not in logs) else ""
    if not words and not logs:
        return [(f"{_say(e)} is the slope of a straight line.", out)]
    if logs:
        words += f"{' But ' if words else ''}{_say(logs[0])} comes from a logarithm, because the derivative of ln(abs({x})) is 1/{x}."
    return [*first, (f"Go term by term. {words}" if len(ts) > 1 else words, out)]


def _explain(e: Expr, found: _Found, x: str, names: str) -> list:
    """The steps that lead to ``found``. The last one has the result, perhaps not in its shortest form."""
    value = tree_of(_tidy(found.value, e, x))
    if all(_is_power(t, x) for t in terms_of(e)):
        return _powers(e, x)
    how, parts = found.how, found.parts
    if how == "sum":
        plans = {t.key: f for t, f in parts}
        plain = [t for t, _ in parts if _is_power(t, x)]
        steps = []
        if plain:
            easy = add(*plain)
            steps.append((f"Go term by term. {_say(easy)} becomes {_say(_tidy(_plan(easy, x).value, easy, x))}.", None))
        for t in terms_of(e):
            if not _is_power(t, x):
                steps += _explain(t, plans[t.key], x, names)
        return [*steps, ("Put the terms together.", value)]
    if how == "factor":
        front, rest, inner = parts
        return [*_explain(rest, inner, x, names), (f"The factor {_say(front)} in front stays.", value)]
    if how == "inside":
        t, a, outer, done = parts
        seen = {"#in": names[0]}
        same = "so nothing else changes" if a.key == "1" else f"so divide by {_say(a)}"
        return [(f"Inside is {names[0]} = {_say(t)}. An antiderivative of {_say(_shown(outer, seen))} is {_say(_shown(simplify(done), seen))}.", None),
                (f"The slope of the inside is {_say(a)}, {same}.", value)]
    if how == "expand":
        flat, inner = parts
        return [("Multiply out." if as_fraction(e)[1].key == "1" else "Divide first.", tree_of(flat)), *_explain(flat, inner, x, names)]
    if how == "rewrite":
        words, new, inner = parts
        return [(words, tree_of(new)), *_explain(new, inner, x, names)]
    if how == "swap":
        return _tell_swap(e, parts, x, names, value)
    if how == "parts":
        f, other, g, left, rest = parts
        g = simplify(g)
        return [(f"Read this as f*g' with f = {_say(f)} and g' = {_say(other)}. So f' = {_say(simplify(diff(f, x)))} and g = {_say(g)}.", None),
                ("Integration by parts gives f*g minus the integral of f'*g:", ("add", tree_of(mul(f, g)), ("neg", _integral_of(left, x)))),
                *_explain(expand(left), rest, x, names), ("Put it together.", value)]
    if how == "lower":
        first, k, rest, inner = parts
        steps = [("Integration by parts lowers the power by 2:", ("add", tree_of(first), _times(tree_of(k), _integral_of(rest, x)))), *_explain(rest, inner, x, names)]
        return [*steps, ("Put it together.", value)]
    if how == "triangle":
        return _tell_triangle(parts, x, names, value)
    if how == "twice":
        return [("Integration by parts, done twice, brings the same integral back. Solve for it.", value)]
    if how == "apart":
        try:
            pieces, _, note = apart(e)
        except MathError:
            note = "none"
        if not note or pieces.key != e.key and pieces.kind == "+":
            return [("Take the fraction apart into simpler ones.", tree_of(pieces)), ("Go term by term.", value)]
    return [(f"The derivative of {_say(_tidy(found.value, e, x))} is {_say(e)}, so this is the way back.", value)]


def _integral_of(e: Expr, x: str):
    return ("call", "integrate", tree_of(e), ("sym", x))


def _tell_swap(e: Expr, parts: tuple, x: str, names: str, value) -> list:
    t, rest, name, inner = parts
    u = names[0]
    rest = _shown(rest, {name: u})
    found = _renamed(inner, {name: u})
    return [(f"Substitute {u} = {_say(t)}. Its derivative gives {_small_change(t, u, x)}.", _integral_of(rest, u)), *_explain(rest, found, u, names[1:]),
            (f"Put {_say(t)} back in for {u}.", value)]


def _tell_triangle(parts: tuple, x: str, names: str, value) -> list:
    place, step, other, plain, rest, name, inner, sine, cosine, flat = parts
    w = "w" if "w" in names else names[0]
    seen = {name: w}
    show = lambda e: _say(_shown(e, seen))  # noqa: E731
    rest = _shown(rest, seen)
    apart = [] if all(t.args[0].key == name for t in walk(inner.value) if t.kind == "f" and t.name in ("sin", "cos")) else [("Take the double angles apart.", tree_of(_shown(flat, seen)))]
    return [(f"The root is a side of a right triangle. Substitute {x} = {show(place)}. Then d{x} = {show(step)}*d{w}, and {_say(plain)} becomes {show(simplify(other))}.", _integral_of(rest, w)),
            *_explain(rest, _renamed(inner, seen), w, names.replace(w, "")), *apart, (f"In the triangle, sin({w}) = {_say(sine)} and cos({w}) = {_say(cosine)}. Put them back in.", value)]


def _small_change(t: Expr, u: str, x: str) -> str:
    """``du = 2x*dx``"""
    d = simplify(diff(t, x))
    top, low = as_fraction(d)
    sign = "-" if top.key == "-1" else ""
    if top.key in ("1", "-1"):
        below = _say(low)
        return f"d{u} = {sign}d{x}" if low.key == "1" else f"d{u} = {sign}d{x}/{f'({below})' if low.kind in '*+' else below}"
    return f"d{u} = ({_say(d)})*d{x}" if d.kind == "+" else f"d{u} = {_say(d)}*d{x}"


def _renamed(found: _Found, names: dict[str, str]) -> _Found:
    """The same plan with other letters in it."""
    def change(v):
        if isinstance(v, Expr):
            return _shown(v, names)
        if isinstance(v, _Found):
            return _renamed(v, names)
        return tuple(map(change, v)) if isinstance(v, tuple) else v
    return _Found(change(found.value), found.how, change(found.parts))


# --- between two limits ---------------------------------------------------------

def _end(f: Expr, x: str, at: Expr, side: int) -> tuple[Expr, str]:
    """The value of the antiderivative at one limit, and how to say so."""
    try:
        if not has(at, "#inf"):
            v = simplify(subs(f, {x: at}))
            return v, f"at {x} = {_say(at)} it is {_say(v)}"
    except MathDomainError:  # an open end, such as ln(x) at 0
        pass
    v = limit(f, x, at, side)
    return v, f"toward {x} = {_say(at)} it goes to {_say(v)}"


def upright(e: Expr) -> Expr:
    """``ln(2)`` for ``-ln(1/2)``."""
    out = []
    for t in terms_of(e):
        c, log = split_coef(t)
        turn = c < 0 and log.kind == "f" and log.name == "ln" and is_num(log.args[0]) and log.args[0].args[0] < 1
        out.append(mul(num(-c), fn("ln", power(log.args[0], MINUS))) if turn else t)
    return add(*out)


def definite(e: Expr, x: str, a: Expr, b: Expr) -> tuple[Expr, list]:
    """The exact integral from ``a`` to ``b`` with its steps, checked against a numeric one."""
    try:
        f, found = _antiderivative(e, x)
    except MathUnsolvedError:
        cut = _without_abs(e, x, a, b)
        if cut is None:
            raise
        return cut
    (low, one), (high, two) = _end(f, x, a, 1), _end(f, x, b, -1)
    if has(low, "#inf") or has(high, "#inf"):
        raise MathDomainError("This integral does not settle on a value: it grows without end.")
    out = upright(simplify(sub(high, low)))
    if letters(e) in ([], [x]) and not letters(a) and not letters(b) and coefficients(e, x) is None:  # a polynomial has a value everywhere
        try:
            guess = quad(compile_real(e), x, evalf(a), evalf(b))
        except (MathDomainError, MathConvergenceError):
            if not _is_right_inside(e, f, x, a, b):
                raise MathDomainError(NOT_THERE) from None
            guess = evalf(out)
        if abs(guess - evalf(out)) > 1e-4 * max(1, abs(guess)):
            raise MathDomainError(NOT_THERE)
    steps = _how(e, f, found, x)
    first = steps if len(steps) > 1 else []
    return out, [*first, ("This is an antiderivative:" if first else "Find an antiderivative.", tree_of(f)),
                 (f"Put in the limits: {two}, and {one}.", None), ("Subtract the value at the lower limit from the one at the upper limit.", tree_of(out))]


def _is_right_inside(e: Expr, f: Expr, x: str, a: Expr, b: Expr) -> bool:
    """Whether the antiderivative fits everywhere but at the very ends, where a function such as 1/sqrt(1 - x^2) may have no value."""
    low, high = sorted((evalf(a), evalf(b)))
    if low == -math.inf:
        return False
    if high == math.inf:  # a long way, in pieces that get longer
        spots = [low + 1e-4, *(low + 10.0 ** k for k in range(FAR))]
    else:
        spots = [low + (high - low) * 1e-4, high - (high - low) * 1e-4]
    try:
        run, height = compile_real(f), compile_real(e)
        gains = [(run({x: q}) - run({x: p}), quad(height, x, p, q)) for p, q in zip(spots, spots[1:])]
        return all(abs(one - two) <= 1e-6 * max(1, abs(one)) for one, two in gains)
    except (MathDomainError, MathConvergenceError):
        return False


def _without_abs(e: Expr, x: str, a: Expr, b: Expr) -> tuple[Expr, list] | None:
    """Splits the integral where the inside of an absolute value is 0."""
    signs = {t.key: t.args[0] for t in walk(e) if t.kind == "f" and t.name == "abs" and has(t, x)}
    if not signs or letters(e) != [x] or any(letters(v) or has(v, "#inf") for v in (a, b)):
        return None
    if evalf(a) > evalf(b):
        out, steps = definite(e, x, b, a)
        return neg(out), [*steps, ("The limits are the other way around, so the sign changes.", tree_of(neg(out)))]
    places: dict[str, Expr] = {}
    for u in signs.values():
        zeros = solve(u, ZERO, x)
        if zeros.rounded:
            return None
        places.update({p.key: p for p in trig.in_range(zeros.exact, a, b, False, False)})
    spots = [a, *sorted(places.values(), key=evalf), b]
    out, steps = ZERO, [("Split it where the inside of the absolute value is 0:", ("seq", *(tree_of(p) for p in spots[1:-1]))) if places
                        else ("Between the limits, the inside of the absolute value keeps its sign.", None)]
    for p, q in zip(spots, spots[1:]):
        middle = (evalf(p) + evalf(q)) / 2
        plain = subs(e, {k: u if evalf(u, {x: middle}) > 0 else neg(u) for k, u in signs.items()})
        part = definite(plain, x, p, q)[0]
        out = add(out, part)
        steps.append((f"From {_say(p)} to {_say(q)} it is {_say(expand(plain))}, which gives:", tree_of(part)))
    out = simplify(out)
    return out, [*steps, ("Add the parts.", tree_of(out))] if len(spots) > 2 else steps


# --- the tools --------------------------------------------------------------------

def _how(e: Expr, f: Expr, found: _Found, x: str) -> list:
    names = "".join(n for n in NAMES if not has(e, n))
    steps = _finish(_explain(e, found, x, names), f) if len(names) > MAX_DEPTH + 2 else []
    return steps if len(steps) <= MAX_STEPS else []


def antiderivative(e: Expr, x: str) -> tuple:
    f, found = _antiderivative(e, x)
    t = tree_of(f)
    return ("add", *(t[1:] if t[0] == "add" else (t,)), ("sym", "C")), _how(e, f, found, x), "C is any number.", None


def by_parts(e: Expr, f: Expr, a: Expr | None = None, b: Expr | None = None) -> tuple:
    """Integration by parts with the factor to take the derivative of. The rest is read as g'."""
    x = pick_letter(e)
    if not has(f, x):
        raise MathDomainError(f"The part to take the derivative of needs an {x}.", hint="An example: byparts(x*e^x, x).")
    other = simplify(div(e, f))
    inner = _plan(other, x)
    if inner is None:
        raise MathUnsolvedError(f"SparkQuill can't find an antiderivative of the rest, {_say(other)}.", hint="Take the derivative of another part.")
    g = _tidy(inner.value, other, x)
    left = simplify(mul(g, diff(f, x)))
    steps = [(f"Read this as f*g' with f = {_say(f)} and g' = {_say(other)}. So f' = {_say(simplify(diff(f, x)))} and g = {_say(g)}.", None),
             ("Integration by parts gives f*g minus the integral of f'*g:", ("add", tree_of(mul(f, g)), ("neg", _integral_of(left, x))))]
    out, found = _antiderivative(e, x)
    try:
        rest, how = _antiderivative(expand(left), x)
        steps += [*_how(expand(left), rest, how, x), ("Put it together.", tree_of(out))]
    except MathUnsolvedError:
        steps.append(("This choice makes it harder. Another one leads to:", tree_of(out)))
    if a is not None and b is not None:
        value, more = definite(e, x, a, b)
        return value, [*steps, *more[-2:]], "", None
    tree = tree_of(out)
    return ("add", *(tree[1:] if tree[0] == "add" else (tree,)), ("sym", "C")), steps, "C is any number.", None


def substitution(e: Expr, t: Expr | None = None, a: Expr | None = None, b: Expr | None = None) -> tuple:
    """An integral with a new letter for a part of it. With limits, they change as well."""
    x = pick_letter(e)
    name = next(n for n in NAMES if not has(e, n))
    if t is None:
        found = [s for s in [*_straight(e, x, sym(name)), *_swaps(e, x, sym(name))] if _plan(s[1], name) is not None]
        if not found:
            raise MathUnsolvedError("No part of this has a derivative that is there, too.", hint="Name the part yourself: usub(x*e^(x^2), x^2).")
        t, rest = next((s for s in found if _is_single(s[1], name) and has(s[1], name)), found[0])
    else:
        if not has(t, x) or t.key == x:
            raise MathDomainError(f"The new letter has to stand for something with {x} in it.", hint="An example: usub(2x*cos(x^2), x^2).")
        rest = _swap(e, t, x, sym(name))
        if rest is None:
            raise MathUnsolvedError(f"With {name} = {_say(t)}, there is still an {x} left.", hint="Try another part.")
    rest = simplify(rest)
    steps = [(f"Substitute {name} = {_say(t)}. Its derivative gives {_small_change(t, name, x)}.", _integral_of(rest, name))]
    if a is None or b is None:
        f, found = _antiderivative(rest, name)
        out = _tidy(subs(f, {name: t}), e, x)
        tree = tree_of(out)
        return (("add", *(tree[1:] if tree[0] == "add" else (tree,)), ("sym", "C")),
                [*steps, *_finish(_how(rest, f, found, name), f), (f"Put {_say(t)} back in for {name}.", tree_of(out))], "C is any number.", None)
    low, high = simplify(subs(t, {x: a})), simplify(subs(t, {x: b}))
    exact = definite(e, x, a, b)[0]
    out, more = definite(rest, name, low, high)
    if not same_value(out, exact):
        raise MathDomainError(f"{_say(t)} turns around between the limits, so the limits can't change with it.")
    return out, [*steps, (f"The limits change, too: {x} = {_say(a)} gives {name} = {_say(low)}, and {x} = {_say(b)} gives {name} = {_say(high)}.",
                          ("call", "integrate", tree_of(rest), ("sym", name), tree_of(low), tree_of(high))), *more], "", None


def _straight(e: Expr, x: str, u: Expr) -> list[tuple[Expr, Expr]]:
    """The inside of a single function of ``a*x + b``."""
    out = []
    for t in _insides(e, x):
        if _linear(t, x) is not None and t.kind in "+*":
            rest = subs(e, {t.key: u})
            if not has(rest, x):
                out.append((t, div(rest, _linear(t, x))))
    return out


def pieces_between(f: Expr, g: Expr, a: Expr | None, b: Expr | None, example: str) -> tuple[str, list]:
    """The letter, and ``(from, to, upper, lower)`` for each stretch where one curve stays above the other.

    Without ends, it is between the outer places where they cross.
    """
    d = simplify(sub(f, g))
    if is_zero(d):
        raise MathDomainError("Both curves are the same, so there is no area between them.")
    x = pick_letter(add(f, mul(num(2), g)) if has(f, "x") or has(g, "x") else d) if letters(add(f, mul(num(2), g))) else "x"
    if len(letters(d)) > 1:
        raise MathDomainError(f"The value of {next(v for v in letters(d) if v != x)} is not known.", hint="Put a number in its place.")
    zeros = _crossings(d, x, a, b) if has(d, x) else None
    if a is None or b is None:
        spots = [] if zeros is None or zeros.periodic else [*zeros.exact, *zeros.rounded]
        if len(spots) < 2:
            raise MathDomainError("The curves don't enclose anything between two crossings.", hint=f"Give the two ends: {example}.")
        spots = sorted(spots, key=_size)
    else:
        if letters(a) or letters(b) or has(a, "#inf") or has(b, "#inf") or same_value(a, b):
            raise MathDomainError("The two ends have to be different numbers.", hint=f"An example: {example}.")
        a, b = (a, b) if evalf(a) < evalf(b) else (b, a)
        inside = [] if zeros is None else [*trig.in_range(zeros.exact, a, b, False, False), *(v for v in zeros.rounded if evalf(a) < v < evalf(b))]
        spots = sorted([a, *inside, b], key=_size)
    run = compile_real(d)
    try:
        signs = [run({x: (_size(p) + _size(q)) / 2}) > 0 for p, q in zip(spots, spots[1:])]
    except MathDomainError:
        raise MathDomainError(NOT_THERE) from None
    cuts = [spots[0], *(p for p, before, after in zip(spots[1:], signs, signs[1:]) if before != after), spots[-1]]
    ups = [signs[0], *(after for before, after in zip(signs, signs[1:]) if before != after)]
    return x, [(p, q, *((f, g) if up else (g, f))) for p, q, up in zip(cuts, cuts[1:], ups)]


def crossing_steps(pieces: list, given: bool) -> list:
    cuts = [p for p, *_ in pieces][1:] if given else [*(p for p, *_ in pieces), pieces[-1][1]]
    return [("The curves cross at these places:", ("seq", *map(_tree, cuts)))] if cuts else []


def area_between(f: Expr, g: Expr, a: Expr | None = None, b: Expr | None = None) -> tuple:
    """The area between two curves, always counted as positive. Without ends, it is between the outer places where they cross."""
    x, pieces = pieces_between(f, g, a, b, "areabetween(x^2, 0, 0, 3)")
    called = lambda e: "the x-axis" if is_zero(e) else _say(e)  # noqa: E731
    steps, rows, parts = crossing_steps(pieces, a is not None), [], []
    for p, q, top, low in pieces:
        height = simplify(sub(top, low))
        parts.append(part_between(height, x, p, q))
        rows.append([_say(p), _say(q), called(top), _say(parts[-1])])
        steps.append((f"From {_say(p)} to {_say(q)}, {called(top)} is above {called(low)}. Integrate the upper one minus the lower one, {_say(height)}.", _tree(parts[-1])))
    out = total_of(parts)
    note = ""
    if len(parts) > 1:
        steps.append(("Add the parts.", _tree(out)))
        if isinstance(out, Expr):
            signed = simplify(add(*(v if top is f else neg(v) for v, (_, _, top, _) in zip(parts, pieces))))
            note = f"The integral of {_say(f)}{'' if is_zero(g) else f' - ({_say(g)})' if g.kind == '+' else f' - {_say(g)}'} counts what is below as negative, so it is {_say(signed)}."
    return out, steps, note, {"head": ["from", "to", "on top", "area"], "rows": rows}


def _crossings(d: Expr, x: str, a: Expr | None, b: Expr | None) -> Solutions:
    """Where two curves cross, as decimals if there is no exact way."""
    try:
        return solve(d, ZERO, x)
    except MathUnsolvedError:
        low, high = (-LOOK, LOOK) if a is None or b is None else (evalf(a), evalf(b))
    run, out = compile_real(d), Solutions(x)

    def height(v: float) -> float:
        try:
            return run({x: v})
        except MathDomainError:
            return 0.0
    before = low
    for k in range(1, LOOKS + 1):
        here = low + (high - low) * k / LOOKS
        p, q = before, here
        one, two = height(p), height(q)
        if one * two < 0:
            for _ in range(60):
                mid = (p + q) / 2
                p, q = (mid, q) if height(mid) * one > 0 else (p, mid)
            out.rounded.append((p + q) / 2)
        before = here
    return out


def total_of(parts: list) -> Expr | float:
    if all(isinstance(p, Expr) for p in parts):
        return simplify(add(*parts))
    total = 0.0
    for p in parts:
        total += _size(p)
    return total


def part_between(d: Expr, x: str, p: Expr | float, q: Expr | float) -> Expr | float:
    if isinstance(p, Expr) and isinstance(q, Expr):
        try:
            return definite(d, x, p, q)[0]
        except MathUnsolvedError:
            pass
    return quad(compile_real(d), x, _size(p), _size(q))


def average_value(e: Expr, a: Expr, b: Expr) -> tuple:
    """How high a function is on average between two ends."""
    x = pick_letter(e) if letters(e) else "x"
    if letters(a) or letters(b) or has(a, "#inf") or has(b, "#inf") or same_value(a, b):
        raise MathDomainError("The two ends have to be different numbers.", hint="An example: avgvalue(x^2, 0, 3).")
    whole = definite(e, x, a, b)[0]
    wide = simplify(sub(b, a))
    out = simplify(div(whole, wide))
    note = ""
    if letters(e) == [x] and not letters(out):
        try:
            low, high = (a, b) if evalf(a) < evalf(b) else (b, a)
            same = solve(e, out, x)
            spots = [] if same.everything or same.ranges is not None else sorted(
                [*trig.in_range(same.exact, low, high, True, True), *(v for v in same.rounded if evalf(low) < v < evalf(high))], key=_size)
            if spots and len(spots) <= 4:
                note = f"The function has exactly this value at {x} = {' and '.join(map(_say, spots))}."
        except (MathUnsolvedError, MathLimitError, MathConvergenceError):
            pass
    return out, [("Integrate from one end to the other.", ("rel", "=", ("call", "integrate", tree_of(e), ("sym", x), tree_of(a), tree_of(b)), tree_of(whole))),
                 (f"Divide by the width, {_say(wide)}.", tree_of(out))], note, None


def from_slope(d: Expr, at: Expr, value: Expr) -> tuple:
    """The one function with this derivative and this value."""
    x = pick_letter(d) if letters(d) else "x"
    f, found = _antiderivative(d, x)
    here = simplify(subs(f, {x: at}))
    c = simplify(sub(value, here))
    t = tree_of(f)
    general = ("add", *(t[1:] if t[0] == "add" else (t,)), ("sym", "C"))
    out = _tidy(add(f, c), d, x)
    return out, [("Every function with this derivative looks like this:", general),
                 (f"At {x} = {_say(at)}, it has to be {_say(value)}.", ("rel", "=", ("add", tree_of(here), ("sym", "C")), tree_of(value))),
                 ("Solve for C.", ("rel", "=", ("sym", "C"), tree_of(c))), ("Put it in.", tree_of(out))], "", None


def slope_of_integral(e: Expr, t: str, a: Expr, b: Expr) -> tuple:
    """The derivative of an integral with respect to a letter in its limits, by the fundamental theorem."""
    names = letters(add(mul(sym("#a"), a), b))
    names = [n for n in names if n != "#a"]
    if len(names) != 1 or names[0] == t:
        raise MathUnsolvedError("One of the limits needs a letter of its own, such as x.", hint="An example: diffint(sin(t^2), t, 0, x).")
    x = names[0]
    if has(e, x):
        raise MathUnsolvedError(f"The function can't have an {x} in it, only the limits can.")
    f = lambda v: simplify(subs(e, {t: v}))  # noqa: E731
    da, db = simplify(diff(a, x)), simplify(diff(b, x))
    steps = [(f"Call an antiderivative of {_say(e)} F. The integral is F({_say(b)}) - F({_say(a)}).", None),
             (f"F' is the function itself. Put {_say(b)} into it{'' if db.key == '1' else ', and multiply by the derivative of ' + _say(b) + ', the chain rule'}.",
              _times(tree_of(f(b)), tree_of(db)))]
    if is_zero(db):
        steps.pop()
    if not is_zero(da):
        steps.append((f"The lower limit has a letter, too, so the same for {_say(a)} is subtracted.", ("neg", _times(tree_of(f(a)), tree_of(da)))))
    else:
        steps.append((f"The lower limit {_say(a)} doesn't change, so F({_say(a)}) is only a number, and its derivative is 0.", None))
    out = simplify(sub(ZERO if is_zero(db) else mul(f(b), db), ZERO if is_zero(da) else mul(f(a), da)))
    return out, _finish(steps, out), "No antiderivative was needed.", None


__all__ = ["antiderivative", "area_between", "average_value", "by_parts", "crossing_steps", "definite", "from_slope", "integrate", "part_between", "pieces_between",
           "slope_of_integral", "substitution", "total_of"]
