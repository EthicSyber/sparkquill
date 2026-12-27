"""Curves with a clock, and points, lines, planes and spheres in space, with the steps.

Mirrors ``web/assets/js/core/math/space.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note
and a table.
"""
from __future__ import annotations

from ..errors import MathDomainError, MathShapeError, MathUnsolvedError
from . import matrix as mx
from .algebra import coefficients, primitive, simplify, solve
from .conics import conic
from .expr import HALF, MINUS, ONE, TWO, ZERO, Expr, add, decimal, div, evalf, expand, fn, has, is_num, is_zero, letters, mul, neg, num, power, sub, subs, sym, tree_of, walk
from .syntax import to_text

NAMES = ("x", "y", "z")
HOW_CLOCK = "Write both parts, such as eliminate(x = 2t + 1, y = t^2)."
HOW_PLANE = "Write an equation such as 2x + 3y + z = 6, three points, or a point and the arrow that is perpendicular to the plane."
HOW_SPHERE = "Write an equation such as x^2 + y^2 + z^2 - 4z = 5, or the center and the radius."


def _say(e: Expr) -> str:
    return to_text(tree_of(e))


def _place(p: list) -> str:
    return f"({', '.join(_say(v) for v in p)})"


def _arrow(p: list) -> str:
    return f"[{', '.join(_say(v) for v in p)}]"


def _list(p: list):
    return ("group", "[", "]", *map(tree_of, p))


def _exact(e: Expr) -> str:
    return _say(e) if is_num(e) else f"{_say(e)} ≈ {decimal(evalf(e), 5)}"


def _equal(left, right):
    return ("rel", "=", left, right)


def _root(e: Expr) -> Expr:
    return simplify(power(simplify(e), HALF))


def _in_space(*points) -> list[list]:
    ps = [mx.vector(p) for p in points]
    if any(len(p) != 3 for p in ps):
        raise MathShapeError("These points need three coordinates each.")
    return ps


# --- a curve without its clock ------------------------------------------------

def _least(e: Expr, t: str) -> str:
    """What the values of ``e`` can't get past: ``never below 3``, or nothing."""
    for what, inside in ((power(sym(t), TWO), None), *((x, x) for x in walk(e) if x.kind == "^" and has(x, t))):
        held = subs(e, {what.key: sym("#a")})
        if has(held, t) or not has(held, "#a"):
            continue
        cs = coefficients(held, "#a")
        if not cs or len(cs) != 2 or letters(add(*cs)):
            continue
        if inside is not None and not letters(inside.args[0]):
            return f"always {'above' if evalf(cs[1]) > 0 else 'below'} {_say(simplify(cs[0]))}"
        if inside is None or inside.args[1].key in ("2", "1/2"):
            return f"never {'below' if evalf(cs[1]) > 0 else 'above'} {_say(simplify(cs[0]))}"
    cs = coefficients(e, t)
    if cs and len(cs) == 3 and not letters(add(*cs)):
        c, b, a = cs
        return f"never {'below' if evalf(a) > 0 else 'above'} {_say(simplify(sub(c, div(mul(b, b), mul(num(4), a)))))}"
    return ""


def _circling(x: Expr, y: Expr) -> tuple[Expr, Expr, Expr] | None:
    """Both parts with ``#c`` and ``#s`` for the cosine and the sine of one angle, and the angle."""
    waves = {w.key: w for e in (x, y) for w in walk(e) if w.kind == "f" and w.name in ("cos", "sin") and letters(w)}
    angles = {w.args[0].key: w.args[0] for w in waves.values()}
    if not angles:
        return None
    angle = next((a for a in angles.values() if all(b.key in (a.key, mul(TWO, a).key) for b in angles.values())), None)
    if angle is None:
        return None
    c, s = sym("#c"), sym("#s")
    changes = {fn("cos", angle).key: c, fn("sin", angle).key: s, fn("cos", mul(TWO, angle)).key: sub(mul(TWO, power(c, TWO)), ONE), fn("sin", mul(TWO, angle)).key: mul(TWO, s, c)}
    x, y = (expand(subs(e, changes)) for e in (x, y))
    t = letters(angle)[0]
    return None if has(x, t) or has(y, t) else (x, y, angle)


def _straight_in(e: Expr, name: str) -> list | None:
    """a and b, if ``e = a + b*name`` with numbers only."""
    cs = coefficients(e, name)
    return cs if cs and len(cs) == 2 and not letters(add(*cs)) else None


def _mixed(e: Expr) -> list | None:
    """a, b and c, if ``e = a + b*cos + c*sin`` with numbers only."""
    cs = coefficients(e, "#c")
    if not cs or len(cs) > 2 or len(cs) == 2 and letters(cs[1]):
        return None
    rest = coefficients(cs[0], "#s")
    if not rest or len(rest) > 2 or letters(add(*rest)):
        return None
    return [rest[0], cs[1] if len(cs) == 2 else ZERO, rest[1] if len(rest) == 2 else ZERO]


def _around(x: Expr, y: Expr, angle: Expr) -> tuple | None:
    """A curve from the cosine and the sine of one angle."""
    c, s = fn("cos", angle), fn("sin", angle)
    for one, other, name, rest in ((x, y, "x", "y"), (y, x, "y", "x")):
        for held, twin, wave in (("#c", "#s", c), ("#s", "#c", s)):
            line = _straight_in(one, held)
            powers = coefficients(other, twin)
            if not line or not powers or any(not is_zero(p) for p in powers[1::2]):
                continue
            left = add(*(mul(p, power(sub(ONE, power(sym(held), TWO)), num(i))) for i, p in enumerate(powers[::2])))
            alone = simplify(div(sub(sym(name), line[0]), line[1]))
            out = _equal(tree_of(sym(rest)), tree_of(simplify(expand(subs(left, {held: alone})))))
            steps = [(f"Get the {'cosine' if held == '#c' else 'sine'} on its own.", _equal(tree_of(wave), tree_of(alone)))]
            if has(other, twin) or any(w.kind == "^" for w in walk(left)):
                steps.append(("Write the other part with it, too, and put it in.", out))
            else:
                steps.append(("Put it into the other equation.", out))
            size = simplify(fn("abs", line[1]))
            return out, steps, f"Only the part with {name} from {_say(simplify(sub(line[0], size)))} to {_say(simplify(add(line[0], size)))} is drawn, back and forth.", None
    one, other = _mixed(x), _mixed(y)
    if not one or not other:
        return None
    whole = simplify(sub(mul(one[1], other[2]), mul(one[2], other[1])))
    if is_zero(whole):
        return None
    to_x, to_y = sub(sym("x"), one[0]), sub(sym("y"), other[0])
    across = div(sub(mul(other[2], to_x), mul(one[2], to_y)), whole)
    up = div(sub(mul(one[1], to_y), mul(other[1], to_x)), whole)
    left = add(power(across, TWO), power(up, TWO))
    steps = [("Get the cosine on its own.", _equal(tree_of(c), tree_of(simplify(across)))), ("Get the sine on its own.", _equal(tree_of(s), tree_of(simplify(up)))),
             ("The squares of cosine and sine always add up to 1.", _equal(("add", ("pow", tree_of(simplify(across)), ("num", "2")), ("pow", tree_of(simplify(up)), ("num", "2"))), ("num", "1")))]
    whole = simplify(expand(left))
    if len(coefficients(coefficients(whole, "x")[1], "y") or []) > 1:
        return _equal(tree_of(whole), ("num", "1")), steps, "A turned ellipse.", None
    value, _, note, table = conic(left, ONE)
    return value, steps, note, table


def eliminate(x: Expr, y: Expr) -> tuple:
    """One equation in x and y for the curve ``x = x(t), y = y(t)``."""
    x, y = simplify(x), simplify(y)
    names = sorted({*letters(x), *letters(y)})
    if len(names) != 1 or names[0] in NAMES:
        raise MathUnsolvedError("Both parts need the same letter, such as t, and no other one.", hint=HOW_CLOCK)
    t = names[0]
    if not has(x, t) or not has(y, t):
        name, e = ("x", x) if not has(x, t) else ("y", y)
        return _equal(("sym", name), tree_of(e)), [], f"{name} stays the same all the time, so the curve lies on this line.", None
    turning = _circling(x, y)
    if turning:
        found = _around(*turning)
        if found:
            return found
        raise MathUnsolvedError("SparkQuill can't get rid of the letter here.", hint="Draw the curve in a graph instead: curve (cos(3t), sin(2t)) for t in 0..2pi")
    best = None
    for e, other, name, rest in ((x, y, "x", "y"), (y, x, "y", "x")):
        try:
            alone = solve(sym(name), e, t)
        except MathUnsolvedError:
            continue
        if not alone.exact or alone.rounded or alone.periodic or alone.ranges is not None:
            continue
        ends = {(v := simplify(expand(subs(other, {t: way})))).key: v for way in alone.exact}
        if len(ends) == 1 and (best is None or len(alone.exact) < best[0]):
            best = (len(alone.exact), alone, next(iter(ends.values())), e, name, rest)
    if best is None:
        raise MathUnsolvedError("SparkQuill can't get rid of the letter here.", hint="Draw the curve in a graph instead: curve (t^2 - 1, t^3 - t) for t in -2..2")
    count, alone, value, e, name, rest = best
    out = _equal(tree_of(sym(rest)), tree_of(value))
    first = (f"Solve the equation for {name} for {t}.", alone.tree())
    end = _least(e, t)
    return out, [first, ("Put it into the other equation.", out)], f"{name} is {end}, so only this part of the curve is drawn." if end else "", None


# --- space --------------------------------------------------------------------

def _products(a: list, b: list):
    """The three parts of the cross product, before they are worked out."""
    part = lambda i, j: ("add", ("mul", tree_of(a[i]), tree_of(b[j])), ("neg", ("mul", tree_of(a[j]), tree_of(b[i]))))  # noqa: E731
    return ("group", "[", "]", part(1, 2), part(2, 0), part(0, 1))


def cross(a, b) -> tuple:
    a, b = mx.vector(a), mx.vector(b)
    out = mx.cross(a, b)
    if any(letters(v) for v in out):
        note = ""
    elif all(is_zero(v) for v in out):
        note = "It is the zero vector, so the two are parallel."
    else:
        note = f"It is perpendicular to both. Its length, {_exact(_root(mx.dot(out, out)))}, is the area of the parallelogram between them."
    return out, [("Each part leaves out its own row, and multiplies the other two crosswise.", _products(a, b))], note, None


def line(a, b) -> tuple:
    """The line through two points in space, one equation for each coordinate."""
    a, b = _in_space(a, b)
    way = [simplify(sub(q, p)) for p, q in zip(a, b)]
    if all(is_zero(v) for v in way):
        raise MathDomainError("Two different points are needed for a line.")
    rows = [_equal(("sym", n), tree_of(add(p, mul(v, sym("t"))))) for n, p, v in zip(NAMES, a, way)]
    return ("seq", *rows), [("Subtract the points. This arrow leads from the first one to the second one.", _list(way)),
                            ("Start at the first point, and go t times along the arrow.", None)], "At t = 0 you are at the first point, and at t = 1 at the second one.", None


def triangle_area(a, b, c) -> tuple:
    a, b, c = _in_space(a, b, c)
    sides = [[simplify(sub(q, p)) for p, q in zip(a, end)] for end in (b, c)]
    across = mx.cross(*sides)
    size = _root(mx.dot(across, across))
    return simplify(div(size, TWO)), [(f"Two sides are the arrows {_arrow(sides[0])} and {_arrow(sides[1])}. This is their cross product.", _list(across)),
                                      ("Its length is the area of the parallelogram. The triangle is half of it.", ("div", tree_of(size), ("num", "2")))], "", None


def _flat_parts(left: Expr, right: Expr, names: tuple, hint: str) -> list[Expr]:
    """a, b, (c) and d of ``ax + by + cz = d``."""
    f = simplify(expand(sub(left, right)))
    out = []
    for n in names:
        cs = coefficients(f, n)
        if not cs or len(cs) > 2 or len(cs) == 2 and letters(cs[1]):
            raise MathUnsolvedError("Every letter may only be multiplied by a number here.", hint=hint)
        out.append(simplify(cs[1]) if len(cs) == 2 else ZERO)
        f = cs[0]
    if letters(f) or has(f, "#i"):
        raise MathUnsolvedError(f"This needs an equation in {', '.join(names[:-1])} and {names[-1]}, and with numbers for everything else.", hint=hint)
    if all(is_zero(v) for v in out):
        raise MathUnsolvedError("Every letter cancels out, so this equation draws nothing.", hint=hint)
    return [*out, simplify(neg(f))]


def _sum(parts: list, names=NAMES) -> Expr:
    return add(*(mul(p, sym(n)) for p, n in zip(parts, names)))


def _shorter(parts: list) -> list:
    """The same direction with the smallest whole numbers, the first one positive."""
    if not all(is_num(v) for v in parts):
        return parts
    size, _ = primitive([v.args[0] for v in parts])
    out = [simplify(div(v, num(size))) for v in parts]
    return [neg(v) for v in out] if evalf(next(v for v in out if not is_zero(v))) < 0 else out


def plane(*parts) -> tuple:
    """The plane through three points, or through a point and perpendicular to an arrow."""
    steps = []
    if len(parts) == 3:
        a, b, c = _in_space(*parts)
        sides = [[simplify(sub(q, p)) for p, q in zip(a, end)] for end in (b, c)]
        across = mx.cross(*sides)
        if all(is_zero(v) for v in across):
            raise MathDomainError("Those three points are on one line, so many planes go through them.")
        normal = _shorter(across)
        steps.append((f"Two arrows in the plane are {_arrow(sides[0])} and {_arrow(sides[1])}. Their cross product is perpendicular to the plane.", _list(across)))
        if [v.key for v in normal] != [v.key for v in across]:
            steps.append(("Only its direction counts, so it can be shorter.", _list(normal)))
    else:
        a, normal = _in_space(*parts)
        if all(is_zero(v) for v in normal):
            raise MathDomainError("The zero vector has no direction, so it can't be perpendicular to a plane.")
    far = simplify(mx.dot(normal, a))
    value = _equal(tree_of(_sum(normal)), tree_of(far))
    steps.append((f"The parts of this arrow are the numbers in front of x, y and z. Put in {_place(a)} for the right side.", value))
    _, _, note, table = describe(_sum(normal), far)
    return value, steps, note, table


def describe(left: Expr, right: Expr) -> tuple:
    """What an equation of a plane says: the arrow perpendicular to it, and where it cuts the axes."""
    *normal, far = _flat_parts(left, right, NAMES, HOW_PLANE)
    size = _root(mx.dot(normal, normal))
    rows = [["perpendicular", _arrow(normal)]]
    steps = [("The numbers in front of x, y and z are an arrow perpendicular to the plane.", _list(normal))]
    for i, n in enumerate(NAMES):
        cut = "never" if is_zero(normal[i]) else _place([simplify(div(far, normal[i])) if j == i else ZERO for j in range(3)])
        rows.append([f"cuts the {n}-axis", "everywhere" if is_zero(normal[i]) and is_zero(far) else cut])
    rows.append(["from the origin", _exact(simplify(div(fn("abs", far), size)))])
    return _equal(tree_of(_sum(normal)), tree_of(far)), steps, "A plane.", {"head": ["part", "value"], "rows": rows}


def distance(point, left: Expr, right: Expr) -> tuple:
    """From a point to a line in the plane, or to a plane in space."""
    p = mx.vector(point)
    if len(p) not in (2, 3):
        raise MathShapeError("The point needs two coordinates for a line, and three for a plane.")
    names = NAMES[:len(p)]
    *normal, far = _flat_parts(left, right, names, "Write a point and an equation, such as dist((1, 2, 3), 2x + 2y + z = 1).")
    gap = simplify(sub(mx.dot(normal, p), far))
    size = _root(mx.dot(normal, normal))
    what = "line" if len(p) == 2 else "plane"
    zero = " It is 0, so the point lies on it." if is_zero(gap) else ""
    return simplify(div(fn("abs", gap), size)), [
        (f"Put the point into the equation, left side minus right side.{zero}", tree_of(gap)),
        (f"Divide by the length of the arrow {_arrow(normal)}, which is perpendicular to the {what}.", ("div", ("call", "abs", tree_of(gap)), tree_of(size)))], "", None


def sphere(left: Expr, right: Expr) -> tuple:
    """Center and radius from an equation in x, y and z."""
    f = simplify(expand(sub(left, right)))
    rest, plain, size = f, [], None
    for n in NAMES:
        cs = coefficients(rest, n)
        if not cs or len(cs) != 3 or letters(cs[1]) or letters(cs[2]) or size is not None and not is_zero(simplify(sub(cs[2], size))):
            raise MathDomainError("This is no sphere. It needs x^2, y^2 and z^2, all with the same number in front, and no products of letters.", hint=HOW_SPHERE)
        rest, size = cs[0], simplify(cs[2])
        plain.append(cs[1])
    if letters(rest) or has(f, "#i"):
        raise MathUnsolvedError("This needs an equation in x, y and z, and with numbers for everything else.", hint=HOW_SPHERE)
    steps = []
    if size.key != "1":
        plain, rest = [simplify(div(v, size)) for v in plain], simplify(div(rest, size))
        steps.append((f"Divide by {_say(size)}.", _equal(tree_of(add(*(add(power(sym(n), TWO), mul(v, sym(n))) for n, v in zip(NAMES, plain)))), tree_of(neg(rest)))))
    center = [simplify(mul(MINUS, HALF, v)) for v in plain]
    for n, v, c in zip(NAMES, plain, center):
        if not is_zero(v):
            steps.append((f"Complete the square for {n}.", _equal(tree_of(add(power(sym(n), TWO), mul(v, sym(n)))), ("add", ("pow", tree_of(sub(sym(n), c)), ("num", "2")), ("neg", tree_of(simplify(power(c, TWO))))))))
    square = simplify(sub(add(*(power(c, TWO) for c in center)), rest))
    value = _equal(("add", *(("pow", tree_of(sub(sym(n), c)), ("num", "2")) for n, c in zip(NAMES, center))), tree_of(square))
    steps.append(("Bring the plain numbers to the other side.", value))
    if evalf(square) < 0:
        return ("word", "no points"), steps, "Three squares never add up to a negative number, so no point fits.", None
    if is_zero(square):
        return ("group", "(", ")", *map(tree_of, center)), steps, "Only this one point fits, because the squares add up to 0 only if all of them are 0.", None
    radius = _root(square)
    return value, steps, f"A sphere with the center {_place(center)} and the radius {_say(radius)}.", {"head": ["part", "value"], "rows": [["center", _place(center)], ["radius", _exact(radius)]]}


def sphere_of(center, radius: Expr) -> tuple:
    c = _in_space(center)[0]
    if letters(radius) or evalf(radius) <= 0:
        raise MathDomainError("The radius must be a number above 0.")
    left = ("add", *(("pow", tree_of(sub(sym(n), v)), ("num", "2")) for n, v in zip(NAMES, c)))
    return _equal(left, tree_of(simplify(power(radius, TWO)))), [("Every point is as far from the center as the radius. Square the distance.", None)], "", None
