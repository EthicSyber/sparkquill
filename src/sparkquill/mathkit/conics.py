"""Circles, ellipses, parabolas and hyperbolas: what an equation in x and y draws, with the steps.

Mirrors ``web/assets/js/core/math/conics.js``. An equation of degree 2 has the form ``Ax^2 + Bxy + Cy^2 + Dx + Ey + F = 0``. Without a
term in xy, every part is exact. With one, the curve is turned, and the two axes are called u and v.
"""
from __future__ import annotations

import math

from ..errors import MathDomainError, MathShapeError, MathUnsolvedError
from . import matrix as mx
from .algebra import coefficients, simplify
from .expr import HALF, ONE, TWO, ZERO, Expr, add, decimal, div, evalf, expand, has, is_num, is_zero, letters, mul, neg, num, power, sub, subs, sym, tree_of
from .syntax import to_text

HOW = "Write an equation in x and y, such as 4x^2 + 9y^2 = 36."
FOUR = num(4)


def _sign(e: Expr) -> int:
    """1, 0 or -1. Exact for fractions, and with a little room for everything else."""
    v = evalf(e)
    return 0 if abs(v) < 1e-10 and not is_num(e) else (v > 0) - (v < 0)


def _say(e: Expr) -> str:
    return to_text(tree_of(e))


def _pair(p) -> str:
    return f"({_say(p[0])}, {_say(p[1])})"


def _root(e: Expr) -> Expr:
    return simplify(power(simplify(e), HALF))


def _exact(e: Expr) -> str:
    """The number, and about how much it is if it is long to read."""
    return _say(e) if is_num(e) else f"{_say(e)} ≈ {decimal(evalf(e), 5)}"


def _equal(left, right):
    return ("rel", "=", left, right)


def _square(name: str, middle: Expr):
    return ("pow", tree_of(sub(sym(name), middle)), ("num", "2"))


def _over(t, size: Expr):
    return t if size.key == "1" else ("div", t, tree_of(size))


def _sum(terms: list[tuple[int, tuple]]):
    """Terms with their signs, the positive ones first."""
    parts = [t if s > 0 else ("neg", t) for s, t in sorted(terms, key=lambda p: -p[0])]
    return parts[0] if len(parts) == 1 else ("add", *parts)


def _line(a: Expr, b: Expr, c: Expr, names=("x", "y")) -> str:
    """The line ax + by = c, solved for one letter."""
    x, y = map(sym, names)
    left, right = (x, div(c, a)) if is_zero(b) else (y, div(sub(c, mul(a, x)), b))
    return f"{_say(left)} = {_say(simplify(expand(right)))}"


def _six(left: Expr, right: Expr) -> list[Expr]:
    """A, B, C, D, E and F of the equation."""
    f = simplify(expand(sub(left, right)))
    if not letters(f) or set(letters(f)) - {"x", "y"} or has(f, "#i"):
        raise MathUnsolvedError("This needs an equation with x and y, and with numbers for everything else.", hint=HOW)
    out = [ZERO] * 6
    places = {(2, 0): 0, (1, 1): 1, (0, 2): 2, (1, 0): 3, (0, 1): 4, (0, 0): 5}
    for i, part in enumerate(coefficients(f, "x") or [None]):
        for j, c in enumerate((coefficients(part, "y") if part is not None else None) or [None]):
            if c is None or (i, j) not in places and not is_zero(c):
                raise MathUnsolvedError("This isn't an equation of degree 2, so its curve is none of the conic sections.", hint=HOW)
            if (i, j) in places:
                out[places[i, j]] = simplify(c)
    if all(is_zero(c) for c in out[:3]):
        raise MathUnsolvedError("There are no squares in this equation, so it's a line.", hint=HOW)
    return out


def _completed(square: Expr, plain: Expr, name: str) -> tuple[Expr, tuple[str, tuple] | None]:
    """The middle of ``square*x^2 + plain*x``, and the step that finds it."""
    middle = simplify(div(neg(plain), mul(TWO, square)))
    if is_zero(plain):
        return middle, None
    x = sym(name)
    size = tree_of(square)
    back = simplify(mul(square, power(middle, TWO)))
    done = _square(name, middle) if square.key == "1" else ("mul", size, _square(name, middle))
    return middle, (f"Complete the square for {name}.", _equal(tree_of(expand(add(mul(square, power(x, TWO)), mul(plain, x)))), ("add", done, ("neg", tree_of(back)))))


def _nothing(what: str, steps: list):
    return ("word", "no points"), steps, what, None


def _central(p: Expr, q: Expr, right: Expr, middle: tuple[Expr, Expr], steps: list, names=("x", "y")) -> tuple:
    """``p(x - h)^2 + q(y - k)^2 = right`` with neither p nor q 0."""
    signs, r = [_sign(p), _sign(q)], _sign(right)
    left = _sum([(s, _square(n, m) if is_num(c) and abs(c.args[0]) == 1 else ("mul", tree_of(c if s > 0 else neg(c)), _square(n, m))) for s, c, n, m in zip(signs, (p, q), names, middle)])
    shown = _equal(left, tree_of(right))
    if not steps or steps[-1][1] != shown:
        steps.append(("Bring the plain numbers to the other side.", shown))
    if signs[0] == signs[1] and r != signs[0]:
        if r:
            return _nothing("The left side can't have the sign of the right side, so no point fits.", steps)
        return ("group", "(", ")", *map(tree_of, middle)), steps, "Only this one point fits, because two squares add up to 0 only if both are 0.", None
    if not r:
        slope = _root(neg(div(p, q)))
        steps.append(("The right side is 0, so both squares are equally large, up to the numbers in front. Take the root.", None))
        lines = [_line(neg(s), ONE, simplify(sub(middle[1], mul(s, middle[0]))), names) for s in (slope, neg(slope))]
        return ("word", " or ".join(lines)), steps, f"Two lines that cross at {_pair(middle)}.", None
    sizes = [simplify(div(right, c)) for c in (p, q)]
    if signs[0] == signs[1] and is_zero(simplify(sub(*sizes))):
        value = _equal(("add", *(_square(n, m) for n, m in zip(names, middle))), tree_of(sizes[0]))
        if right.key != sizes[0].key:
            steps.append((f"Divide by {_say(p)}.", value))
        radius = _root(sizes[0])
        rows = [["center", _pair(middle)], ["radius", _exact(radius)], ["eccentricity", "0"]]
        return value, steps, f"A circle with the center {_pair(middle)} and the radius {_say(radius)}.", rows
    value = _equal(_sum([(_sign(d), _over(_square(n, m), d if _sign(d) > 0 else neg(d))) for n, m, d in zip(names, middle, sizes)]), ("num", "1"))
    if right.key != "1":
        steps.append((f"Divide by {_say(right)}, so that 1 is on the right.", value))
    is_ellipse = signs[0] == signs[1]
    main = (0 if evalf(sizes[0]) > evalf(sizes[1]) else 1) if is_ellipse else (0 if _sign(sizes[0]) > 0 else 1)
    big, small = sizes[main], sizes[1 - main] if is_ellipse else neg(sizes[1 - main])
    a, b = _root(big), _root(small)
    c = _root(sub(big, small) if is_ellipse else add(big, small))

    def along(d: Expr, k: int = main) -> tuple[Expr, Expr]:
        return tuple(simplify(add(m, d)) if i == k else m for i, m in enumerate(middle))

    def both(d: Expr, k: int = main) -> str:
        return f"{_pair(along(neg(d), k))} and {_pair(along(d, k))}"

    say = "c^2 = a^2 - b^2" if is_ellipse else "c^2 = a^2 + b^2"
    steps.append((f"The larger number is a^2, and {say} finds the foci." if is_ellipse else f"a^2 is the number below the positive square, and {say} finds the foci.",
                  _equal(("pow", ("sym", "c"), ("num", "2")), ("add", tree_of(big), ("neg", tree_of(small)) if is_ellipse else tree_of(small)))))
    ends = simplify(div(big, c))
    rows = [["center", _pair(middle)], ["vertices", both(a)]] + ([["co-vertices", both(b, 1 - main)]] if is_ellipse else []) + [["foci", both(c)]]
    if is_ellipse:
        rows += [["long axis", _exact(simplify(mul(TWO, a)))], ["short axis", _exact(simplify(mul(TWO, b)))]]
    else:
        slope = simplify(div(b, a) if main == 0 else div(a, b))
        rows.append(["asymptotes", " and ".join(_line(neg(s), ONE, simplify(sub(middle[1], mul(s, middle[0]))), names) for s in (slope, neg(slope)))])
    rows += [["eccentricity", _exact(simplify(div(c, a)))], ["directrices", " and ".join(f"{names[main]} = {_say(along(d)[main])}" for d in (neg(ends), ends))]]
    kind = "An ellipse" if is_ellipse else "A hyperbola"
    where = ("wider than it is high" if main == 0 else "higher than it is wide") if is_ellipse else ("open to the left and to the right" if main == 0 else "open up and down")
    return value, steps, f"{kind} around {_pair(middle)}" + (f", {where}." if names[0] == "x" else "."), rows


def _parabola(p: Expr, d: Expr, e: Expr, f: Expr, k: int, steps: list, names=("x", "y")) -> tuple:
    """``p*x^2 + d*x + e*y + f = 0`` for k = 0, and with x and y swapped for k = 1."""
    x, y = names[k], names[1 - k]
    middle, step = _completed(p, d, x)
    if step:
        steps.append(step)
    rest = simplify(sub(mul(p, power(middle, TWO)), f))
    if is_zero(e):
        size = simplify(div(rest, p))
        steps.append((f"There's no {y} in it, so {y} can be anything.", _equal(_square(x, middle), tree_of(size))))
        if _sign(size) < 0:
            return _nothing("A square is never negative, so no point fits.", steps)
        if not _sign(size):
            return ("word", f"{x} = {_say(middle)}"), steps, "One line, counted twice.", None
        return ("word", " or ".join(f"{x} = {_say(simplify(add(middle, s)))}" for s in (neg(_root(size)), _root(size)))), steps, "Two parallel lines.", None
    four_p = simplify(div(neg(e), p))
    tip = simplify(div(rest, e))
    inner = tree_of(sub(sym(y), tip))
    up = _sign(four_p) > 0
    size = four_p if up else neg(four_p)
    side = inner if size.key == "1" else ("mul", tree_of(size), inner)
    value = _equal(_square(x, middle), side if up else ("neg", side))
    steps.append((f"Leave the square of {x} alone on its side.", value))
    p1 = simplify(div(four_p, FOUR))
    steps.append((f"The number in front of the bracket is 4p, so p is {_say(p1)}.", None))
    place = lambda v: (middle, v) if k == 0 else (v, middle)  # noqa: E731
    way = (("upward" if up else "downward") if k == 0 else ("to the right" if up else "to the left")) if names[0] == "x" else f"toward {'larger' if up else 'smaller'} {y}"
    rows = [["vertex", _pair(place(tip))], ["focus", _pair(place(simplify(add(tip, p1))))], ["directrix", f"{y} = {_say(simplify(sub(tip, p1)))}"], ["axis", f"{x} = {_say(middle)}"], ["eccentricity", "1"]]
    return value, steps, f"A parabola with the vertex {_pair(place(tip))}, open {way}.", rows


def _straight(six: list[Expr], steps: list, names=("x", "y")) -> tuple:
    p, _, q, d, e, f = six
    if is_zero(q):
        return _parabola(p, d, e, f, 0, steps, names)
    if is_zero(p):
        return _parabola(q, e, d, f, 1, steps, names)
    middle, right = [], neg(f)
    for square, plain, name in ((p, d, names[0]), (q, e, names[1])):
        m, step = _completed(square, plain, name)
        middle.append(m)
        right = add(right, mul(square, power(m, TWO)))
        if step:
            steps.append(step)
    return _central(p, q, simplify(right), tuple(middle), steps, names)


def _turned(six: list[Expr]) -> tuple:
    """Turn the axes until the term in xy is gone."""
    a, b, c, d, e, f = six
    disc = simplify(sub(power(b, TWO), mul(FOUR, a, c)))
    kind = {-1: "less than 0, as for an ellipse", 0: "0, as for a parabola", 1: "more than 0, as for a hyperbola"}[_sign(disc)]
    long = _root(add(power(sub(a, c), TWO), power(b, TWO)))
    double = simplify(div(sub(a, c), long))
    cosine = _root(div(add(ONE, double), TWO))
    sine = _root(div(sub(ONE, double), TWO))
    sine = neg(sine) if _sign(b) < 0 else sine
    angle = decimal(math.degrees(math.atan2(evalf(sine), evalf(cosine))), 8)
    new = [simplify(div(add(a, c, long), TWO)), ZERO, simplify(div(sub(add(a, c), long), TWO)),
           simplify(expand(add(mul(d, cosine), mul(e, sine)))), simplify(expand(sub(mul(e, cosine), mul(d, sine)))), f]
    new = [ZERO if not _sign(v) else v for v in new]
    u, v = sym("u"), sym("v")
    after = expand(add(mul(new[0], power(u, TWO)), mul(new[2], power(v, TWO)), mul(new[3], u), mul(new[4], v), new[5]))
    steps = [(f"B^2 - 4AC = {_say(disc)}. That is {kind}.", None),
             (f"Turn the axes by {angle}°, and the term in xy is gone.", _equal(tree_of(after), ("num", "0")))]
    value, steps, note, rows = _straight(new, steps, ("u", "v"))
    return value, steps, f"{note} The u-axis is the x-axis, turned by {angle}°, and every point below is written as (u, v).", [["turned by", f"{angle}°"], *rows] if rows else None


def conic(left: Expr, right: Expr) -> tuple:
    """What the equation draws: its standard form, the steps, what it is, and a table of its parts."""
    six = _six(left, right)
    value, steps, note, rows = _straight(six, []) if is_zero(six[1]) else _turned(six)
    return value, steps, note, {"head": ["part", "value"], "rows": rows} if rows else None


def from_focus(focus, line: tuple[Expr, Expr], ratio: Expr) -> tuple:
    """The conic with this focus, directrix and eccentricity."""
    focus = mx.vector(focus)
    if len(focus) != 2:
        raise MathShapeError("The focus needs two coordinates.")
    if letters(ratio) or evalf(ratio) <= 0:
        raise MathDomainError("The eccentricity must be a number larger than 0.")
    f = simplify(expand(sub(*line)))
    x, y = sym("x"), sym("y")
    size = [(coefficients(f, n) or [])[1:] for n in ("x", "y")]
    if set(letters(f)) - {"x", "y"} or any(len(s) > 1 or s and letters(s[0]) for s in size) or not any(size) or coefficients(f, "x") is None or coefficients(f, "y") is None:
        raise MathUnsolvedError("The directrix must be a line, such as y = -1.", hint="Write the focus, the directrix and the eccentricity, as in conic((0, 1), y = -1, 1).")
    if is_zero(simplify(f if not letters(f) else subs(f, {"x": focus[0], "y": focus[1]}))):
        raise MathDomainError("The focus can't lie on the directrix.")
    squares = add(*(power(s[0], TWO) for s in size if s))
    far = expand(add(*(power(sub(n, p), TWO) for n, p in zip((x, y), focus))))
    near = expand(div(mul(power(ratio, TWO), power(f, TWO)), squares))
    value, steps, note, table = conic(far, near)
    times = "" if _say(ratio) == "1" else f"{_say(ratio)} times "
    first = (f"Every point is {times}as far from the focus as from the directrix. Square both distances.", _equal(tree_of(far), tree_of(simplify(near))))
    return value, [first, *steps], note, table


__all__ = ["conic", "from_focus"]
