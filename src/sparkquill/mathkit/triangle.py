"""A triangle from any three of its parts: the law of sines, the law of cosines and Heron's formula, with the steps.

Mirrors ``web/assets/js/core/math/triangle.js``. The sides are a, b and c, and the angles A, B and C are across from them. Sides stay
exact, and an angle that has no exact size is given in degrees as a decimal. Every function gives back a value, steps, a note and a table.
"""
from __future__ import annotations

import math

from ..errors import MathDomainError, MathShapeError, MathSyntaxError
from .algebra import simplify
from .expr import HALF, PI, TWO, Expr, add, decimal, div, evalf, expand, fn, has, is_int, is_num, letters, mul, num, power, sub, tree_of
from .syntax import to_text

SIDES = ("a", "b", "c")
ANGLES = ("A", "B", "C")
NO_SIDES = "No triangle has those sides: the two shorter ones must be longer than the third together."
HOW = "Name them, as in triangle(a = 5, b = 7, C = 60°). Angle A is across from side a, and so on."


def _sign(e: Expr) -> int:
    """1, 0 or -1. Exact for fractions, and with a little room for everything else."""
    e = simplify(e)
    v = evalf(e)
    if is_num(e):
        return (v > 0) - (v < 0)
    return 0 if abs(v) < 1e-10 else 1 if v > 0 else -1


def _say(e: Expr) -> str:
    return to_text(tree_of(e))


def _degrees(angle: Expr) -> str:
    size = simplify(div(mul(num(180), angle), PI))
    return (_say(size) if is_int(size) else decimal(evalf(size), 8)) + "°"


def _angle_tree(angle: Expr):
    size = simplify(div(mul(num(180), angle), PI))
    return ("deg", tree_of(size)) if is_num(size) else tree_of(angle)


def _equal(left, right):
    return ("rel", "=", left, right)


def _name(name: str):
    return ("sym", name)


def _call(name: str, angle):
    return ("call", name, angle)


def _squared(t):
    return ("pow", t, ("num", "2"))


def _number(v, what: str) -> Expr:
    if not isinstance(v, Expr) or letters(v) or has(v, "#i") or has(v, "#inf"):
        raise MathDomainError(f"{what} needs a number.")
    return simplify(v)


def _check_side(v, name: str) -> Expr:
    v = _number(v, f"The side {name}" if name else "A side")
    if _sign(v) <= 0:
        raise MathDomainError("A side of a triangle must be longer than 0.")
    return v


def _check_angle(v, name: str) -> Expr:
    v = _number(v, f"The angle {name}")
    if _sign(v) <= 0:
        raise MathDomainError("An angle of a triangle must be larger than 0°.")
    if _sign(sub(PI, v)) <= 0:
        raise MathDomainError("An angle of a triangle must be smaller than 180°.", hint=f"Without the sign °, a number is in radians. Did you mean {name} = {_say(v)}°?" if is_num(v) else None)
    return v


def _check_sides(sides: list[Expr]) -> None:
    big = max(sides, key=evalf)
    if _sign(sub(add(*sides), mul(TWO, big))) <= 0:
        raise MathDomainError(NO_SIDES)


def _others(k: int) -> tuple[int, int]:
    return tuple(i for i in range(3) if i != k)


def _size(sides: list[Expr], k: int) -> Expr:
    """The cosine of the angle across from side k."""
    i, j = _others(k)
    p, q, r = sides[k], sides[i], sides[j]
    return simplify(div(sub(add(power(q, TWO), power(r, TWO)), power(p, TWO)), mul(TWO, q, r)))


def _as_degrees(cosine: Expr) -> str:
    return decimal(math.degrees(math.acos(max(-1.0, min(1.0, evalf(cosine))))), 8) + "°"


def _kind(sides: list[Expr]) -> str:
    big = max(sides, key=evalf)
    square = _sign(sub(add(*(power(x, TWO) for x in sides)), mul(TWO, power(big, TWO))))
    return ("right", "acute", "obtuse")[square]


def _heron(sides: list[Expr]):
    """The area from the sides, and the step."""
    half = simplify(div(add(*sides), TWO))
    area = simplify(power(expand(mul(half, *(sub(half, x) for x in sides))), HALF))
    line = _call("sqrt", ("mul", tree_of(half), *(("add", tree_of(half), ("neg", tree_of(x))) for x in sides)))
    return area, [(f"Half of the perimeter is {_say(half)}. Heron's formula gives the area.", line), ("That is the area.", tree_of(area))]


def _law_of_cosines(sides: list[Expr], k: int):
    i, j = _others(k)
    p, q, r = (tree_of(sides[n]) for n in (k, i, j))
    return _equal(_call("cos", _name(ANGLES[k])), ("div", ("add", _squared(q), _squared(r), ("neg", _squared(p))), ("mul", ("num", "2"), q, r)))


def from_sides(values) -> tuple:
    """The area and the angles of a triangle from its three sides."""
    sides = [_check_side(v, "") for v in values]
    _check_sides(sides)
    sizes = [_as_degrees(_size(sides, k)) for k in range(3)]
    big = max(range(3), key=lambda k: (evalf(sides[k]), -k))
    i, j = _others(big)
    steps = [(f"The largest angle is across from the longest side. The law of cosines gives {ANGLES[big]} = {sizes[big]}.", _law_of_cosines(sides, big)),
             (f"In the same way, {ANGLES[i]} = {sizes[i]}.", _law_of_cosines(sides, i)),
             (f"The angles make 180° together, so {ANGLES[j]} = {sizes[j]}.", None)]
    area, more = _heron(sides)
    return (area, steps + more, f"That is the area. The triangle is {_kind(sides)}. Angle A is across from the first side.",
            {"head": ["angle", "size"], "rows": [list(row) for row in zip(ANGLES, sizes)]})


def _ruled(p: str, known: Expr, top, bottom):
    """``p = known * sin(top) / sin(bottom)``, the law of sines as a line."""
    return _equal(_name(p), ("div", ("mul", tree_of(known), _call("sin", _angle_tree(top))), _call("sin", _angle_tree(bottom))))


def _about(e: Expr) -> str:
    return decimal(evalf(e), 8)


def _table(found: list[dict]) -> dict:
    rows = [[name, *(_about(t["sides"][k]) for t in found)] for k, name in enumerate(SIDES)]
    rows += [[name, *(t["angles"][k] for t in found)] for k, name in enumerate(ANGLES)]
    rows.append(["area", *(_about(t["area"]) for t in found)])
    return {"head": ["part", "size"] if len(found) == 1 else ["part", "first triangle", "second triangle"], "rows": rows}


def _two_sides_and_between(sides, angles, k):
    """Two sides and the angle between them."""
    i, j = _others(k)
    p, q = sides[i], sides[j]
    square = simplify(sub(add(power(p, TWO), power(q, TWO)), mul(TWO, p, q, fn("cos", angles[k]))))
    sides[k] = simplify(power(square, HALF))
    tp, tq = tree_of(p), tree_of(q)
    line = ("add", _squared(tp), _squared(tq), ("neg", ("mul", ("num", "2"), tp, tq, _call("cos", _angle_tree(angles[k])))))
    sizes = [_degrees(angles[k]) if n == k else _as_degrees(_size(sides, n)) for n in range(3)]
    small, last = (i, j) if evalf(p) <= evalf(q) else (j, i)
    steps = [(f"You know two sides and the angle between them. The law of cosines gives {SIDES[k]}.", _equal(_squared(_name(SIDES[k])), line)),
             (f"Take the root. {SIDES[k]} is about {_about(sides[k])}." if not is_num(sides[k]) else "Take the root.", _equal(_name(SIDES[k]), tree_of(sides[k]))),
             (f"The law of sines gives the smaller one of the other angles, which can't be obtuse: {ANGLES[small]} = {sizes[small]}.",
              _equal(_call("sin", _name(ANGLES[small])), ("div", ("mul", tree_of(sides[small]), _call("sin", _angle_tree(angles[k]))), tree_of(sides[k])))),
             (f"The angles make 180° together, so {ANGLES[last]} = {sizes[last]}.", None)]
    return [{"sides": sides, "angles": sizes, "area": _area(sides, angles, k)}], steps


def _area(sides, angles, k):
    i, j = _others(k)
    return simplify(mul(HALF, sides[i], sides[j], fn("sin", angles[k])))


def _one_side(sides, angles, k):
    """Two angles and one side."""
    missing = next(n for n in range(3) if angles[n] is None)
    i, j = _others(missing)
    angles[missing] = simplify(sub(PI, add(angles[i], angles[j])))
    if _sign(angles[missing]) <= 0:
        raise MathDomainError("No triangle has those angles: together, two of them must be less than 180°.")
    steps = [(f"The angles make 180° together, so {ANGLES[missing]} = {_degrees(angles[missing])}.", None)]
    for n in _others(k):
        sides[n] = simplify(div(mul(sides[k], fn("sin", angles[n])), fn("sin", angles[k])))
        steps.append((f"The law of sines gives {SIDES[n]} = {_about(sides[n])}.", _ruled(SIDES[n], sides[k], angles[n], angles[k])))
    return [{"sides": sides, "angles": [_degrees(x) for x in angles], "area": _area(sides, angles, k)}], steps


def _side_across(sides, angles, k):
    """Two sides and an angle that is across from one of them: none, one or two triangles."""
    q = next(n for n in _others(k) if sides[n] is not None)
    r = 3 - k - q
    p, other, angle = sides[k], sides[q], angles[k]
    height = simplify(mul(other, fn("sin", angle)))
    first = (f"The angle {ANGLES[k]} is across from {SIDES[k]}. The law of sines gives the sine of {ANGLES[q]}.",
             _equal(_call("sin", _name(ANGLES[q])), ("div", ("mul", tree_of(other), _call("sin", _angle_tree(angle))), tree_of(p))))
    room = _sign(sub(p, height))
    if room < 0:
        raise MathDomainError(f"There is no such triangle: the sine of {ANGLES[q]} would be {_about(div(height, p))}, and no sine is more than 1.")
    foot = mul(other, fn("cos", angle))
    gap = power(simplify(sub(power(p, TWO), power(height, TWO))), HALF)
    thirds = [simplify(foot)] if room == 0 else [simplify(add(foot, gap)), simplify(sub(foot, gap))]
    thirds = [x for x in thirds if _sign(x) > 0]
    if not thirds:
        raise MathDomainError(f"There is no such triangle: across from an angle of {_degrees(angle)}, {SIDES[k]} must be the longest side.")
    found, steps = [], [first]
    for x in thirds:
        mine = [p if n == k else other if n == q else x for n in range(3)]
        sizes = [_degrees(angle) if n == k else _as_degrees(_size(mine, n)) for n in range(3)]
        found.append({"sides": mine, "angles": sizes, "area": _area(mine, angles, k)})
    if len(found) == 2:
        steps.append((f"Two angles have this sine: {found[0]['angles'][q]} and {found[1]['angles'][q]}. Both leave room for {ANGLES[r]}, so there are two triangles.", None))
    elif room == 0:
        steps.append((f"The sine is 1, so {ANGLES[q]} is a right angle.", None))
    else:
        steps.append((f"So {ANGLES[q]} = {found[0]['angles'][q]}. The other angle with this sine, 180° minus this one, leaves no room for {ANGLES[r]}.", None))
    for t in found:
        steps.append((f"The rest of 180° is {ANGLES[r]} = {t['angles'][r]}, and {SIDES[r]} is about {_about(t['sides'][r])}.", _equal(_name(SIDES[r]), tree_of(t["sides"][r]))))
    return found, steps


def from_parts(given: list[tuple[str, Expr]]) -> tuple:
    """A triangle from three named parts, such as ``a = 5``, ``b = 7`` and ``C = pi/3``."""
    known: dict[str, Expr] = {}
    for name, v in given:
        if name in known:
            raise MathSyntaxError(f"{name} is given twice.")
        known[name] = _check_side(v, name) if name in SIDES else _check_angle(v, name)
    if len(known) != 3:
        raise MathShapeError("A triangle needs three parts.", hint=HOW)
    sides, angles = [known.get(n) for n in SIDES], [known.get(n) for n in ANGLES]
    count = sum(x is not None for x in sides)
    if not count:
        raise MathDomainError("Three angles only give the shape of a triangle, and not its size.", hint="Give at least one side.")
    if count == 3:
        return from_sides(sides)
    if count == 1:
        found, steps = _one_side(sides, angles, next(n for n in range(3) if sides[n] is not None))
    else:
        k = next(n for n in range(3) if angles[n] is not None)
        found, steps = (_two_sides_and_between if sides[k] is None else _side_across)(sides, angles, k)
    values = [list(t["sides"]) for t in found]
    if len(found) == 1:
        return values[0], steps, f"Those are the sides a, b and c. The triangle is {_kind(values[0])}.", _table(found)
    return values, steps, "Two triangles have these parts. Those are the sides a, b and c of each.", _table(found)


def around(values) -> tuple:
    """The radius of the circle through the three corners."""
    sides = [_check_side(v, "") for v in values]
    _check_sides(sides)
    area, steps = _heron(sides)
    out = simplify(div(mul(*sides), mul(num(4), area)))
    steps.append(("Multiply the sides, and divide by four times the area.", ("div", ("mul", *(tree_of(x) for x in sides)), ("mul", ("num", "4"), tree_of(area)))))
    return out, steps, "Each side, divided by the sine of the angle across from it, is twice this radius.", None


def inside(values) -> tuple:
    """The radius of the circle that touches the three sides from inside."""
    sides = [_check_side(v, "") for v in values]
    _check_sides(sides)
    area, steps = _heron(sides)
    half = simplify(div(add(*sides), TWO))
    steps.append(("Divide the area by half of the perimeter.", ("div", tree_of(area), tree_of(half))))
    return simplify(div(area, half)), steps, "The center of this circle is where the lines that halve the angles meet.", None
