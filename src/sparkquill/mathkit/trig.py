"""Formulas for sine, cosine and tangent: angles taken apart and put together, and proofs of identities.

Mirrors ``web/assets/js/core/math/trig.js``. Every formula is reduced to the sine and cosine of the smallest angle that all of it is made
of. There, ``sin^2 = 1 - cos^2`` leaves exactly one way to write a polynomial, so two sides are equal if they look the same.
"""
from __future__ import annotations

from fractions import Fraction as Q
from math import comb, lcm

from ..errors import MathDomainError, MathLimitError
from . import algebra as al
from .expr import (HALF, ONE, PI, ZERO, Expr, add, div, evalf, expand, fn, is_int, letters, mul, neg, num, power, split_coef, sub, subs, sym,
                   terms_of, walk)

CIRCULAR = ("sin", "cos", "tan")
MAX_TIMES = 12    # the largest multiple of an angle that is taken apart
MAX_ANGLES = 4    # different angles in one formula
MAX_SIZE = 240    # characters; a longer expression isn't reduced by simplify

SUMS = {
    "sin": "The sine of a sum: sin(a + b) = sin(a)cos(b) + cos(a)sin(b).",
    "cos": "The cosine of a sum: cos(a + b) = cos(a)cos(b) - sin(a)sin(b).",
    "tan": "The tangent of a sum: tan(a + b) = (tan(a) + tan(b))/(1 - tan(a)tan(b)).",
}
PRODUCTS = {
    "ss": "Two sines: sin(a)sin(b) = (cos(a - b) - cos(a + b))/2.",
    "cc": "Two cosines: cos(a)cos(b) = (cos(a - b) + cos(a + b))/2.",
    "sc": "A sine and a cosine: sin(a)cos(b) = (sin(a + b) + sin(a - b))/2.",
}


def _is_open(e: Expr) -> bool:
    """A sine, cosine or tangent of something with a letter."""
    return e.kind == "f" and e.name in CIRCULAR and bool(letters(e.args[0]))


def has_angles(e: Expr) -> bool:
    return any(_is_open(f) for f in walk(e))


def _parts(angle: Expr) -> list[tuple[Q, Expr]]:
    return [split_coef(t) for t in terms_of(expand(angle))]


def _smallest(*es: Expr) -> dict[str, int]:
    """For each angle, the number of pieces it has to be cut into, such as 2 for x next to x/2."""
    out: dict[str, int] = {}
    for e in es:
        for f in walk(e):
            if _is_open(f):
                for c, rest in _parts(f.args[0]):
                    if rest.key != "#pi":
                        out[rest.key] = lcm(out.get(rest.key, 1), c.denominator)
    if len(out) > MAX_ANGLES:
        raise MathLimitError("There are too many different angles.")
    return out


def _times(base: Expr, n: int) -> tuple[Expr, Expr]:
    """Sine and cosine of n times an angle, from the powers of (cos + i*sin)."""
    if n > MAX_TIMES:
        raise MathLimitError("That is too many times the same angle.", hint=f"Up to {MAX_TIMES} times an angle can be taken apart.")
    s, c = fn("sin", base), fn("cos", base)
    out = [ZERO, ZERO]
    for k in range(n + 1):
        out[k % 2] = add(out[k % 2], mul(num(comb(n, k) * (-1 if k % 4 > 1 else 1)), power(c, num(n - k)), power(s, num(k))))
    return out[1], out[0]


def _sine_and_cosine(angle: Expr, cut: dict[str, int]) -> tuple[Expr, Expr]:
    s, c = ZERO, ONE
    for k, rest in _parts(angle):
        if rest.key == "#pi":
            a, b = fn("sin", mul(num(k), PI)), fn("cos", mul(num(k), PI))
        else:
            pieces = cut.get(rest.key, k.denominator)
            a, b = _times(mul(num(1, pieces), rest), abs(int(k * pieces)))
            a = a if k > 0 else neg(a)
        s, c = expand(add(mul(s, b), mul(c, a))), expand(sub(mul(c, b), mul(s, a)))
    return s, c


def _tangent(angle: Expr) -> Expr:
    """The tangent of a sum, from the tangents of its parts."""
    top, low = ZERO, ONE
    for k, rest in _parts(angle):
        whole = rest.key == "#pi"
        t = fn("tan", mul(num(k), PI) if whole else mul(num(1, k.denominator), rest))
        times = 1 if whole else abs(k.numerator)
        if times > MAX_TIMES:
            raise MathLimitError("That is too many times the same angle.", hint=f"Up to {MAX_TIMES} times an angle can be taken apart.")
        if not whole and k < 0:
            t = neg(t)
        for _ in range(times):
            top, low = expand(add(top, mul(t, low))), expand(sub(low, mul(t, top)))
    return div(top, low)


def take_apart(e: Expr) -> tuple[Expr, list]:
    """``sin(x + y)`` and ``cos(2x)`` with single angles inside."""
    steps: list = []

    def change(f: Expr) -> Expr:
        if not _is_open(f):
            return f
        parts = _parts(f.args[0])
        if len(parts) == 1 and abs(parts[0][0].numerator) == 1:
            return f
        out = _tangent(f.args[0]) if f.name == "tan" else _sine_and_cosine(f.args[0], {})[0 if f.name == "sin" else 1]
        words = SUMS[f.name] if len(parts) > 1 else f"{al._by(f.args[0])} is a sum of equal angles. {SUMS[f.name]}"
        line = (words, al.equation(f, out))
        if line not in steps:
            steps.append(line)
        return out
    out = al._map(e, change)
    flat = expand(out)
    return (out if al._size(out) < al._size(flat) else flat), steps


def _ratio(e: Expr, cut: dict[str, int]) -> tuple[Expr, Expr]:
    """Top and bottom, with only the sine and the cosine of the smallest angles."""
    def change(f: Expr) -> Expr:
        if not _is_open(f):
            return f
        s, c = _sine_and_cosine(f.args[0], cut)
        return s if f.name == "sin" else c if f.name == "cos" else div(s, c)
    top, low = al.as_fraction(al._map(e, change))
    return expand(top), expand(low)


def _reduce(e: Expr) -> Expr:
    """At most one sine in each product."""
    return al.squares(e, "sin", "cos")


def is_nothing(e: Expr) -> bool:
    """Whether ``e`` is 0 for every angle, shown with formulas and not with numbers."""
    try:
        top, low = _ratio(e, _smallest(e))
        return _reduce(top).key == "0" and _reduce(low).key != "0"
    except (MathDomainError, MathLimitError):
        return False


def shorter(e: Expr) -> Expr:
    """One fraction in the sine and cosine of the smallest angle, with what both parts share divided out."""
    if al._size(e) > MAX_SIZE:
        return e
    top, low = _ratio(e, _smallest(e))
    if _reduce(top).key == "0" and _reduce(low).key != "0":
        return ZERO
    best = e
    for one, other in (("sin", "cos"), ("cos", "sin")):
        a, b = (al.squares(k, one, other) for k in (top, low))
        found = sorted({f.key: f for k in (a, b) for f in walk(k) if f.kind == "f" and f.name in ("sin", "cos")}.items())
        names = {f"_{i}": f for i, (_, f) in enumerate(found)}
        hide = {f.key: sym(name) for name, f in names.items()}
        a, b = (al._map(k, lambda f: hide.get(f.key, f)) for k in (a, b))
        out = subs(al.together(div(a, b)), names)
        if al._size(out) < al._size(best):
            best = out
    return best


def put_together(e: Expr) -> tuple[Expr, list]:
    """Products and powers of sines and cosines as a sum without products."""
    used: list[str] = []
    out = []
    for t in terms_of(expand(e)):
        front, waves = [], []
        for f in t.args if t.kind == "*" else (t,):
            base, n = (f.args[0], f.args[1]) if f.kind == "^" else (f, ONE)
            if base.kind == "f" and base.name in ("sin", "cos") and is_int(n) and n.args[0] > 0:
                if n.args[0] > MAX_TIMES:
                    raise MathLimitError("That power is too large.")
                waves += [(base.name[0], base.args[0])] * n.args[0].numerator
            else:
                front.append(f)
        if len(waves) < 2:
            out.append(t)
            continue
        made = [(mul(*front), *waves[0])]
        for kind, b in waves[1:]:
            more = []
            for size, first, a in made:
                size = mul(size, HALF)
                both, apart = add(a, b), sub(a, b)
                name = first + kind if first == kind else "sc"
                if name not in used:
                    used.append(name)
                if first == kind:
                    more += [(size, "c", apart), (size if kind == "c" else neg(size), "c", both)]
                else:  # sin(a)cos(b), or cos(a)sin(b)
                    more += [(size, "s", both), (size if first == "s" else neg(size), "s", apart)]
            made = more
            if len(made) > 512:
                raise MathLimitError("That product is too long.")
        out += [mul(size, fn("sin" if kind == "s" else "cos", expand(a))) for size, kind, a in made]
    return expand(add(*out)), [(PRODUCTS[name], None) for name in used]


def proof(left: Expr, right: Expr) -> list | None:
    """The steps that make both sides the same, or None."""
    cut = _smallest(left, right)
    (a, b), (c, d) = _ratio(left, cut), _ratio(right, cut)
    open_angles = has_angles(left) or has_angles(right)
    steps: list = []
    last = al.equation(left, right)

    def show(words: str, one: Expr, other: Expr) -> None:
        nonlocal last
        line = al.equation(one, other)
        if line != last:
            steps.append((words, line))
        last = line
    show("Write everything with the sine and the cosine of the same angle, and multiply out." if open_angles else "Write each side as one fraction, and multiply out.", div(a, b), div(c, d))
    a, b, c, d = (_reduce(k) for k in (a, b, c, d))
    if b.key == "0" or d.key == "0":
        return None
    show("Use sin(a)^2 = 1 - cos(a)^2.", div(a, b), div(c, d))
    if last[2] == last[3]:
        return steps
    p, q = _reduce(mul(a, d)), _reduce(mul(c, b))
    show("Multiply both sides by both denominators, and do the same again.", p, q)
    return steps if p.key == q.key else None


def different_at(left: Expr, right: Expr) -> tuple[dict[str, Expr], Expr, Expr] | None:
    """A place where the two sides have different values."""
    names = sorted({*letters(left), *letters(right)})
    sizes = [div(PI, num(k)) for k in (6, 4, 3)] if has_angles(left) or has_angles(right) else []
    tries = [*sizes, *(num(k) for k in (1, 2, 3, -1, 5)), HALF]
    for i in range(len(tries)):
        env = {name: tries[(i + j) % len(tries)] for j, name in enumerate(names)}
        try:
            a, b = (al.simplify(subs(side, env)) for side in (left, right))
            if abs(evalf(a) - evalf(b)) > 1e-9 * max(1, abs(evalf(a))):
                return env, a, b
        except (MathDomainError, MathLimitError):
            continue
    return None


def may_break(e: Expr) -> bool:
    """Whether there can be places without a value: a tangent, or a letter below a line."""
    return any(f.kind == "f" and f.name not in ("sin", "cos") or f.kind == "^" and bool(letters(f.args[0])) and (not is_int(f.args[1]) or f.args[1].args[0] < 0)
               for f in walk(e) if letters(f))


def one_wave(a: Expr, b: Expr) -> tuple[Expr, Expr]:
    """``a*sin(x) + b*cos(x)`` as ``size*sin(x + angle)``."""
    size = al.simplify(power(add(mul(a, a), mul(b, b)), HALF))
    if a.key == "0":
        return size, mul(num(1 if evalf(b) > 0 else -1, 2), PI)
    angle = fn("atan", al.simplify(div(b, a)))
    if evalf(a) < 0:
        angle = add(angle, PI if evalf(b) >= 0 else neg(PI))
    return size, al.simplify(angle)
