"""Vectors, polar coordinates, and complex numbers in polar form, with the steps.

Mirrors ``web/assets/js/core/math/vectors.js``. Angles are exact where they are a neat part of a turn. Every function whose name
doesn't start with ``_`` gives back a value, steps, a note and a table, but for :func:`angle_of`.
"""
from __future__ import annotations

import math

from ..errors import MathDomainError, MathLimitError, MathShapeError, MathUnsolvedError
from . import matrix as mx
from .algebra import Solutions, coefficients, complex_tree, number_tree, simplify
from .expr import HALF, I, PI, TWO, Expr, add, decimal, div, evalf, expand, fn, has, is_int, is_num, is_zero, letters, mul, neg, num, parts_of, power, sub, sym, tree_of
from .syntax import to_text

MAX_ROOTS = 24
MAX_POWER = 200
NO_DIRECTION = "The zero vector has no direction."


def _say(e: Expr) -> str:
    return to_text(tree_of(e))


def _equal(left, right):
    return ("rel", "=", left, right)


def _squared(t):
    return ("pow", t, ("num", "2"))


def _in_degrees(angle: Expr) -> Expr:
    return simplify(div(mul(num(180), angle), PI))


def _degrees(angle: Expr) -> str:
    size = _in_degrees(angle)
    return (_say(size) if is_int(size) else decimal(evalf(size), 8)) + "°"


def _angle_tree(angle: Expr):
    size = _in_degrees(angle)
    t = tree_of(size) if is_num(size) else number_tree(decimal(evalf(size), 8))
    return ("neg", ("deg", t[1])) if t[0] == "neg" else ("deg", t)


def _ordinal(n: int) -> str:
    end = "th" if 10 < n % 100 < 14 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{end}"


# --- vectors ------------------------------------------------------------------

def _length_tree(a: list):
    squares = [_squared(tree_of(v)) for v in a]
    return ("call", "sqrt", ("add", *squares) if len(squares) > 1 else squares[0])


def _length(a: list) -> Expr:
    size = simplify(mx.norm(a))
    if is_zero(size):
        raise MathDomainError(NO_DIRECTION)
    return size


def _real(*vs) -> bool:
    return not any(has(e, "#i") for v in vs for e in v)


def length(a) -> tuple:
    a = mx.vector(a)
    steps = [("Square each part, add the squares and take the root.", _length_tree(a))] if _real(a) else []
    return mx.norm(a), steps, "", None


def unit(a) -> tuple:
    a = mx.vector(a)
    size = _length(a)
    steps = [("This is the length.", _length_tree(a)), (f"Divide each part by {_say(size)}.", None)] if _real(a) else []
    return [simplify(div(v, size)) for v in a], steps, "", None


def _dot_tree(a: list, b: list):
    pairs = [("mul", tree_of(x), tree_of(y)) for x, y in zip(a, b)]
    return ("add", *pairs) if len(pairs) > 1 else pairs[0]


def dot(a, b) -> tuple:
    a, b = mx.vector(a), mx.vector(b)
    out = mx.dot(a, b)
    if letters(add(out, *a, *b)) or not _real(a, b):
        note = ""
    elif is_zero(out):
        note = "" if all(is_zero(v) for v in a) or all(is_zero(v) for v in b) else "It is 0, so the vectors are perpendicular."
    else:
        note = "It is positive, so the angle between them is less than 90°." if evalf(out) > 0 else "It is negative, so the angle between them is more than 90°."
    return out, [("Multiply the parts that belong together, and add.", _dot_tree(a, b))], note, None


def between(a, b) -> tuple:
    """The angle between two vectors."""
    a, b = mx.vector(a), mx.vector(b)
    over = mx.dot(a, b)
    p, q = _length(a), _length(b)
    out = fn("acos", simplify(div(over, mul(p, q))))
    under = [tree_of(e) for e in (p, q) if e.key != "1"] or [("num", "1")]
    if letters(out) or not _real(a, b):
        return out, [], "", None
    steps = [
        ("Multiply the parts that belong together, and add. That is the dot product.", _equal(_dot_tree(a, b), tree_of(over))),
        (f"The lengths are {_say(p)} and {_say(q)}.", None),
        ("The dot product, divided by both lengths, is the cosine of the angle.", ("div", tree_of(over), ("mul", *under) if len(under) > 1 else under[0])),
    ]
    return out, steps, f"In degrees, it is {'' if is_int(_in_degrees(out)) else 'about '}{_degrees(out)}.", None


def shadow(a, b) -> tuple:
    """The part of one vector along another."""
    a, b = mx.vector(a), mx.vector(b)
    size = mx.dot(b, b)
    if is_zero(size):
        raise MathDomainError(NO_DIRECTION)
    over = mx.dot(a, b)
    c = simplify(div(over, size))
    steps = [
        ("This is the dot product of both.", _equal(_dot_tree(a, b), tree_of(over))),
        ("This is the dot product of the second one with itself.", _equal(_dot_tree(b, b), tree_of(size))),
        (f"Divide them, and multiply the second vector by the result, {_say(c)}.", ("div", tree_of(over), tree_of(size))),
    ]
    return [simplify(mul(c, v)) for v in b], steps, "", None


# --- polar coordinates --------------------------------------------------------

def _neat(angle: Expr) -> Expr:
    """The same angle as a fraction of pi, when it is one. The size of a turn that isn't is never this close to a fraction."""
    part = evalf(angle) / math.pi
    for q in range(1, 361):
        p = math.floor(part * q + 0.5)
        if abs(part - p / q) < 1e-12:
            return mul(num(p), num(1, q), PI)
    return angle


def angle_of(x: Expr, y: Expr) -> Expr:
    """The direction of a point, more than minus half a turn and up to half a turn."""
    if letters(add(x, y)) or has(x, "#i") or has(y, "#i"):
        raise MathDomainError("This needs a number.")
    if is_zero(x) and is_zero(y):
        raise MathDomainError("0 has no angle.")
    if is_zero(x):
        return mul(num(1 if evalf(y) > 0 else -1, 2), PI)
    t = fn("atan", simplify(div(y, x)))
    if evalf(x) < 0:
        t = simplify(add(t, PI if evalf(y) >= 0 or is_zero(y) else neg(PI)))
    return t if is_num(x) and is_num(y) else _neat(t)


def _place(z) -> tuple[Expr, Expr, bool]:
    """Both coordinates of a point or a complex number, and whether it was a number."""
    if isinstance(z, list):
        z = mx.vector(z)
        if len(z) != 2:
            raise MathShapeError("A point in the plane has two coordinates.")
        return simplify(z[0]), simplify(z[1]), False
    if not isinstance(z, Expr):
        raise MathShapeError("This needs a complex number or a point.", hint="Two examples: polar(1 + i) and polar([1, 1]).")
    x, y = (simplify(p) for p in parts_of(z))
    return x, y, True


def _distance(x: Expr, y: Expr) -> Expr:
    size = simplify(power(expand(add(mul(x, x), mul(y, y))), HALF))
    if any(has_trig(v) for v in (x, y)):  # such as sqrt(cos(20°)^2 + sin(20°)^2)
        square = evalf(size) ** 2
        near = num(math.floor(square * 720 + 0.5), 720)
        if abs(evalf(near) - square) < 1e-12 * max(1, square):
            return power(near, HALF)
    return size


def has_trig(e: Expr) -> bool:
    return e.kind == "f" and e.name in ("sin", "cos", "tan") or any(has_trig(a) for a in e.args if isinstance(a, Expr))


def _polar_tree(size: Expr, angle: Expr):
    a = _angle_tree(angle)
    turn = ("add", ("call", "cos", a), ("mul", ("const", "i"), ("call", "sin", a)))
    return turn if size.key == "1" else ("mul", tree_of(size), turn)


def _way(x: Expr, y: Expr, angle: Expr) -> list:
    """The steps to the angle of a point."""
    if is_zero(x) or is_zero(y):
        side = ("to the right of" if evalf(x) > 0 else "to the left of") if is_zero(y) else "straight above" if evalf(y) > 0 else "straight below"
        return [(f"It is {side} 0, so the angle is {_degrees(angle)}.", None)]
    slope = simplify(div(y, x))
    steps = [("The tangent of the angle is the second part, divided by the first.", ("div", tree_of(y), tree_of(x)))]
    first = _degrees(_neat(fn("atan", slope)))
    if evalf(x) > 0:
        return [*steps, (f"The inverse tangent gives {first}. The point is to the right of 0, so that is the angle.", None)]
    turn = "Add" if evalf(y) > 0 else "Take away"
    return [*steps, (f"The inverse tangent gives {first}. But the point is to the left of 0. {turn} 180°: {_degrees(angle)}.", None)]


def to_polar(z) -> tuple:
    x, y, is_number = _place(z)
    angle = angle_of(x, y)
    size = _distance(x, y)
    steps = [("The distance from 0 comes from the theorem of Pythagoras.", _length_tree([x, y])), *_way(x, y, angle)]
    if is_number:
        steps.append(("This is the number in polar form.", _polar_tree(size, angle)))
    more = f" The same direction is {_degrees(add(angle, mul(TWO, PI)))}." if evalf(angle) < 0 else ""
    return [size, angle], steps, f"The distance from 0, then the angle in radians. In degrees, it is {'' if is_int(_in_degrees(angle)) else 'about '}{_degrees(angle)}.{more}", None


def from_polar(size, angle) -> tuple:
    if not isinstance(size, Expr) or not isinstance(angle, Expr) or has(size, "#i") or has(angle, "#i"):
        raise MathShapeError("This needs a distance and an angle.", hint="An example: frompolar(2, 60°).")
    size, angle = simplify(size), simplify(angle)
    a = tree_of(angle) if letters(angle) else _angle_tree(angle)
    steps = [(f"{words} is the distance times the {long} of the angle.", ("mul", tree_of(size), ("call", name, a)))
             for words, long, name in (("The way across", "cosine", "cos"), ("The way up", "sine", "sin"))]
    notes = []
    if not letters(size) and evalf(size) < 0:
        notes.append("The distance is negative, so the point is on the other side of 0.")
    if is_num(angle) and not is_zero(angle):
        notes.append(f"Without the sign °, the angle is in radians: {_say(angle)} is about {_degrees(angle)}.")
    return [simplify(mul(size, fn(name, angle))) for name in ("cos", "sin")], steps, " ".join(notes), None


# --- powers and roots of complex numbers --------------------------------------

def _turned(size: Expr, angle: Expr) -> Expr:
    return simplify(add(mul(size, fn("cos", angle)), mul(size, fn("sin", angle), I)))


def _start(z) -> tuple[Expr, Expr, Expr, Expr, tuple]:
    if not isinstance(z, Expr):
        raise MathShapeError("This needs a complex number.")
    x, y, _ = _place(z)
    angle, size = angle_of(x, y), _distance(x, y)
    return x, y, size, angle, (f"The size is {_say(size)} and the angle is {_degrees(angle)}.", _polar_tree(size, angle))


def _is_neat(angle: Expr) -> bool:
    return is_num(simplify(div(angle, PI)))


def _whole(n, low: int, high: int, what: str) -> int:
    if not isinstance(n, Expr) or not is_int(n):
        raise MathDomainError("This needs a whole number.", hint="Only whole numbers work here.")
    k = n.args[0].numerator
    if not low <= k <= high:
        raise MathLimitError(f"{what} goes from {low} to {high} here.")
    return k


def _less_turns(angle: Expr) -> Expr:
    """The same direction from 0 up to a full turn."""
    turns = simplify(div(angle, mul(TWO, PI)))
    whole = math.floor(turns.args[0]) if is_num(turns) else math.floor(evalf(turns))
    return simplify(sub(angle, mul(num(2 * whole), PI)))


def to_power(z, n) -> tuple:
    """De Moivre's formula."""
    x, y, size, angle, first = _start(z)
    k = _whole(n, -MAX_POWER, MAX_POWER, "The power")
    big, far = simplify(power(size, num(k))), simplify(mul(num(k), angle))
    rest = _less_turns(far)
    same = "" if rest.key == far.key else f" That is the same direction as {_degrees(rest)}."
    value = _turned(big, rest) if _is_neat(angle) else simplify(expand(power(add(x, mul(y, I)), num(k))))
    steps = [first, (f"The size gets the power {k}.", _equal(("pow", tree_of(size), tree_of(num(k))), tree_of(big))),
             (f"The angle is taken {k} times: {_degrees(far)}.{same}", _polar_tree(big, rest))]
    return value, steps, "", None


def _short_root(x: Expr, y: Expr, size: Expr, angle: Expr, n: int) -> Expr | None:
    """One root without an angle in it, if there is one: a square root, or one with fractions as its parts."""
    if is_num(x) and is_num(y):
        r, t = evalf(size) ** (1 / n), evalf(angle) / n
        for d in range(1, 13):
            w = add(num(math.floor(r * math.cos(t) * d + 0.5), d), mul(num(math.floor(r * math.sin(t) * d + 0.5), d), I))
            if expand(power(w, num(n))).key == expand(add(x, mul(y, I))).key:
                return w
    if n > 2:
        return None
    a, b = (simplify(power(simplify(div(e, TWO)), HALF)) for e in (add(size, x), sub(size, x)))
    return add(mul(num(-1 if evalf(angle) > math.pi else 1), a), mul(b, I))


def roots(z, n) -> tuple:
    """Every solution of ``w^n = z``."""
    if isinstance(z, Expr) and not letters(z) and is_zero(z):
        return Solutions("z", exact=[num(0)], every=True), [], "0 is the only number with one root.", None
    x, y, size, angle, _ = _start(z)
    k = _whole(n, 2, MAX_ROOTS, "The order of a root")
    angle = _less_turns(angle)
    small, part = simplify(power(size, num(1, k))), simplify(div(angle, num(k)))
    step = div(mul(TWO, PI), num(k))
    angles = [simplify(add(part, mul(num(j), step))) for j in range(k)]
    out = Solutions("z", every=True)
    if _is_neat(angle):
        out.exact = [_turned(small, a) for a in angles]
    elif (short := _short_root(x, y, size, angle, k)) is not None:
        out.exact = [simplify(expand(mul(short, _turned(num(1), mul(num(j), step))))) for j in range(k)]
    r = evalf(small)
    spots = [(r * math.cos(evalf(a)), r * math.sin(evalf(a))) for a in angles]
    spots = [(0.0 if abs(a) < 1e-12 * r else a, 0.0 if abs(b) < 1e-12 * r else b) for a, b in spots]
    if not out.exact:
        out.complex = spots
    steps = [(f"The size is {_say(size)} and the angle is {_degrees(angle)}.", _polar_tree(size, angle)),
             (f"The {_ordinal(k)} root of the size is the size of every root.", tree_of(small)),
             (f"Divide the angle by {k}: {_degrees(part)}. That is the angle of the first root.", None),
             (f"The next ones follow at equal steps of 360°/{k} = {_degrees(step)}.", None)]
    table = {"head": ["angle", "root"], "rows": [[_degrees(a), to_text(complex_tree(*v) if v[1] else number_tree(decimal(v[0], 8)))] for a, v in zip(angles, spots)]}
    note = "They lie opposite each other." if k == 2 else f"They are the corners of a regular shape with {k} sides, around 0."
    return out, steps, note, table



def solve_complex(left: Expr, right: Expr, letter: str | None) -> tuple | None:
    """The solutions of ``z^n = c`` with an ``i`` in it. None for an equation without ``i``, which :func:`solve` takes."""
    f = simplify(sub(left, right))
    if not has(f, "#i"):
        return None
    x = letter or next(iter(letters(f)), "")
    p = coefficients(f, x) if list(letters(f)) == [x] else None
    if not p or len(p) < 2 or any(not is_zero(c) for c in p[1:-1]):
        raise MathUnsolvedError("SparkQuill solves an equation with i in it only if there is one power of one letter.", hint="Write it as a power of one letter, such as z^3 = 8i, or use roots, as in roots(3 + 4i, 2).")
    n = len(p) - 1
    value = simplify(div(neg(p[0]), p[-1]))
    alone = _equal(tree_of(power(sym(x), num(n))), tree_of(value))
    first = [] if alone == _equal(tree_of(left), tree_of(right)) else [(f"Get {_say(power(sym(x), num(n)))} on its own.", alone)]
    if n == 1:
        return Solutions(x, exact=[value], every=True), first, "", None
    out, steps, note, table = roots(value, num(n))
    out.letter = x
    return out, first + steps, note, table


__all__ = ["angle_of", "between", "dot", "from_polar", "length", "roots", "shadow", "solve_complex", "to_polar", "to_power", "unit"]
