"""Functions of several letters: slopes in every direction, tangent planes, level curves, limits in the plane and the chain rule.

Mirrors ``web/assets/js/core/math/surfaces.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
A value that is an equation comes as a pair of its two sides.
"""
from __future__ import annotations

from ..errors import MathDomainError, MathError, MathLimitError, MathShapeError, MathSyntaxError, MathUnsolvedError
from . import calculus as ca
from . import matrix as mx
from .algebra import as_fraction, coefficients, equation, poly_diff, poly_div, poly_gcd, poly_roots, simplify
from .derivatives import derivative
from .expr import ZERO, Expr, add, decimal, div, evalf, expand, fn, has, is_num, is_zero, letters, mul, neg, num, power, same_value, sub, subs, sym, tree_of
from .spans import _row, _say, _table

MAX_LETTERS = 6
STEPS_IN = ("floor", "ceil", "round", "sign")   # these jump, so putting the numbers in proves nothing


def _names(e: Expr, count: int | None = None) -> list[str]:
    """The letters of a function in the order of its coordinates: x and y, x, y and z, or its own ones."""
    own = letters(e)
    for usual in (["x", "y"], ["x", "y", "z"]):
        if (count is None or count == len(usual)) and {*own} <= {*usual}:
            return usual
    if count is not None and len(own) != count:
        raise MathShapeError(f"The function has {len(own)} letter{'s' * (len(own) != 1)}, and the point has {count} coordinate{'s' * (count != 1)}.")
    if len(own) > MAX_LETTERS:
        raise MathLimitError(f"A function can have at most {MAX_LETTERS} letters here.")
    return own


def _place(p: list) -> str:
    return f"({', '.join(map(_say, p))})"


def _numbers(p: list[Expr]) -> list[Expr]:
    if any(letters(v) for v in p):
        raise MathDomainError("The point needs numbers, not letters.")
    return p


def _put(e: Expr, at: dict) -> Expr:
    v = simplify(subs(e, at))
    if has(v, "#inf"):
        raise MathDomainError(f"There is no value at {_place([*at.values()])}.")
    return v


def _slope(e: Expr, x: str) -> Expr:
    return simplify(ca.diff(e, x))


def _others(names: list[str], x: str) -> str:
    rest = [n for n in names if n != x]
    return "" if not rest else f"Treat {rest[0]} like a number." if len(rest) == 1 else f"Treat {', '.join(rest[:-1])} and {rest[-1]} like numbers."


def _is(name: str, t) -> tuple:
    return ("rel", "=", ("sym", name), t)


# --- partial derivatives -----------------------------------------------------------

def partial(e: Expr, names: list[str]) -> tuple:
    """The derivative for one letter after the other, while the rest stay put."""
    if not 1 <= len(names) <= 8:
        raise MathLimitError("From 1 to 8 letters can be used, one for each derivative.")
    if len(names) == 1:
        x = names[0]
        out, steps, _, _ = derivative(e, x)
        words = _others([n for n in letters(e)], x)
        return out, [(words, None), *steps] if words and has(e, x) else steps, "", None
    out, steps = e, []
    for x in names:
        words = _others([n for n in letters(out)], x)
        out = _slope(out, x)
        steps.append((f"The derivative with respect to {x}. {words}".rstrip(" "), tree_of(out)))
    note = ""
    if len({*names}) > 1:
        turned = e
        for x in reversed(names):
            turned = _slope(turned, x)
        if same_value(turned, out):
            note = "In the opposite order, the result is the same."
    return out, steps, note, None


def partial_of_equation(left: Expr, right: Expr, x: str) -> tuple:
    """The slope of z for one letter, where an equation ties z to the others."""
    f = sub(left, right)
    if x == "z" or not has(f, "z") or not has(f, x):
        raise MathUnsolvedError("This needs an equation with z and the letter of the derivative.", hint="An example: partial(x^2 + y^2 + z^2 = 9, x).")
    dx, dz = _slope(f, x), _slope(f, "z")
    if is_zero(dz):
        raise MathDomainError("This equation has no z left, so there is no slope to find.")
    out = simplify(neg(div(dx, dz)))
    return out, [("Bring everything to one side.", ("rel", "=", tree_of(f), ("num", "0"))),
                 (f"The derivative of the left side with respect to {x}, while z stays put:", tree_of(dx)),
                 ("The derivative with respect to z:", tree_of(dz)),
                 ("If the left side stays 0, z has to make up for it: divide, and turn the sign around.", tree_of(out))], "This is the slope of z at a point (x, y, z) of the surface.", None


def gradient(e: Expr, point: list | None = None) -> tuple:
    """All the partial derivatives as one arrow."""
    names = _names(e, None if point is None else len(point))
    parts = [_slope(e, x) for x in names]
    steps = [(f"The derivative with respect to {x}:", tree_of(d)) for x, d in zip(names, parts)]
    if point is None:
        return parts, steps, "It points straight uphill, and its length is the slope in that direction.", None
    at = dict(zip(names, _numbers(point)))
    _put(e, at)
    out = [_put(d, at) for d in parts]
    steps.append((f"Put in the point {_place(point)}.", _row(out)))
    if all(is_zero(v) for v in out):
        return out, steps, "Every slope is 0, so the surface is level there.", None
    return out, steps, f"The steepest slope there is {_say(mx.norm(out))}, in the direction of this arrow.", None


def slope_toward(e: Expr, point: list, way: list) -> tuple:
    """The slope in one direction: the gradient times an arrow of length 1."""
    mx.same_length(point, way)
    if all(is_zero(v) for v in way):
        raise MathDomainError("The zero vector has no direction.")
    g, steps, _, _ = gradient(e, point)
    size = mx.norm(way)
    one = [mx.tidy(div(v, size)) for v in way]
    out = mx.dot(g, one)
    if size.key != "1":
        steps.append((f"The arrow has the length {_say(size)}. Divide by it, so that it has the length 1.", _row(one)))
    steps.append(("Multiply the gradient and this arrow: the dot product is the slope.", tree_of(out)))
    if letters(out):
        return out, steps, "", None
    v = evalf(out)
    return out, steps, "That way, it stays level at first." if abs(v) < 1e-12 else "That way, it goes up." if v > 0 else "That way, it goes down.", None


def steepest(e: Expr, point: list) -> tuple:
    """Which way is up, how steep it is there, and where it stays level."""
    g, steps, _, _ = gradient(e, point)
    if all(is_zero(v) for v in g):
        return ZERO, steps, "Every slope is 0, so the surface is level there.", None
    size = mx.norm(g)
    rows = [["steepest way up", _place(g), _say(size)], ["steepest way down", _place([neg(v) for v in g]), _say(neg(size))]]
    if len(g) == 2:
        rows += [["level", _place([neg(g[1]), g[0]]), "0"], ["level", _place([g[1], neg(g[0])]), "0"]]
    return size, [*steps, ("The steepest slope is the length of the gradient.", tree_of(size))], "", {"head": ["way", "direction", "slope"], "rows": rows}


# --- planes instead of surfaces -------------------------------------------------------

def _moved(names: list[str], point: list, slopes: list, first: Expr):
    """``5 + 2(x - 1) - 3(y - 2)`` without the parts that change nothing."""
    parts = [] if is_zero(first) else [tree_of(first)]
    for n, a, m in zip(names, point, slopes):
        if not is_zero(m):
            way = tree_of(sub(sym(n), a))
            size = simplify(neg(m)) if evalf(m) < 0 else m
            t = way if size.key == "1" else ("mul", tree_of(size), way)
            parts.append(("neg", t) if evalf(m) < 0 else t)
    return ("num", "0") if not parts else parts[0] if len(parts) == 1 else ("add", *parts)


def _flat(e: Expr, point: list) -> tuple:
    """What stands in for a function close to a point, with the steps."""
    names = _names(e, len(point))
    at = dict(zip(names, _numbers(point)))
    height = _put(e, at)
    slopes = [_put(_slope(e, x), at) for x in names]
    flat = simplify(expand(add(height, *(mul(m, sub(sym(n), a)) for n, a, m in zip(names, point, slopes)))))
    steps = [(f"The value at {_place(point)} is {_say(height)}.", None),
             *((f"The derivative with respect to {x} is {_say(_slope(e, x))}, and there it's {_say(m)}.", None) for x, m in zip(names, slopes))]
    return names, slopes, flat, [*steps, ("Start at that value, and add each slope times the way in its direction.", _moved(names, point, slopes, height))]


def tangent_plane(e: Expr, point: list) -> tuple:
    """The plane that touches ``z = e``."""
    if len(point) != 2:
        raise MathShapeError("The point needs two coordinates, such as (1, 2).", hint="For an equation with x, y and z, the point needs three.")
    names, slopes, flat, steps = _flat(e, point)
    if names != ["x", "y"]:
        raise MathUnsolvedError("This needs a function of x and y.", hint="An example: tangentplane(x^2 + y^2, (1, 2)).")
    return (sym("z"), flat), [*steps, ("Tidy up.", equation(sym("z"), flat))], f"The arrow {_place([*slopes, num(-1)])} is perpendicular to it.", None


def tangent_plane_of_equation(left: Expr, right: Expr, point: list) -> tuple:
    """The plane that touches a surface given by an equation: the gradient is perpendicular to it."""
    if len(point) != 3:
        raise MathShapeError("A point in space needs three coordinates, such as (1, 2, 2).")
    f = sub(left, right)
    if not {*letters(f)} <= {"x", "y", "z"}:
        raise MathUnsolvedError("This needs an equation with x, y and z.", hint="An example: tangentplane(x^2 + y^2 + z^2 = 9, (1, 2, 2)).")
    names = ["x", "y", "z"]
    at = dict(zip(names, _numbers(point)))
    if not same_value(subs(left, at), subs(right, at)):
        raise MathDomainError(f"The point {_place(point)} isn't on this surface.")
    whole = [_slope(f, x) for x in names]
    g = [_put(d, at) for d in whole]
    if all(is_zero(v) for v in g):
        raise MathDomainError(f"The gradient is zero at {_place(point)}, so there may be a tip, and no single plane that touches it.")
    side = simplify(add(*(mul(m, sym(n)) for m, n in zip(g, names))))
    far = mx.dot(g, point)
    return (side, far), [("The gradient of the left side minus the right side:", _row(whole)), (f"At {_place(point)}, this arrow is perpendicular to the surface, and to the plane.", _row(g)),
                         ("Its numbers go in front of x, y and z. Put in the point for the right side.", equation(side, far))], "", None


def nearby(e: Expr, point: list, place: list | None = None) -> tuple:
    """The tangent plane as a stand-in for the function close to a point."""
    names, _, flat, steps = _flat(e, point)
    steps.append(("Tidy up.", tree_of(flat)))
    if place is None:
        return flat, steps, f"A good stand-in for {_say(e)} as long as the point is close to {_place(point)}.", None
    mx.same_length(point, place)
    at = dict(zip(names, _numbers(place)))
    out = _put(flat, at)
    steps.append((f"Put in {_place(place)}.", tree_of(out)))
    true = evalf(_put(e, at))
    return out, steps, f"The true value is about {decimal(true)}, so this is off by {decimal(abs(true - evalf(out)), 3)}.", None


def error_of(e: Expr, point: list, off: list) -> tuple:
    """How far off a result can be, if every value that goes in can be a little off."""
    mx.same_length(point, off)
    names = _names(e, len(point))
    at = dict(zip(names, _numbers(point)))
    if any(evalf(v) < 0 for v in _numbers(off)):
        raise MathDomainError("How far a value can be off is never below zero.")
    height = _put(e, at)
    steps, parts, rows = [(f"The result is {_say(height)}.", None)], [], []
    for x, d in zip(names, off):
        whole = _slope(e, x)
        m = _put(whole, at)
        part = simplify(mul(fn("abs", m), d))
        parts.append(part)
        rows.append([x, _say(m), _say(d), _say(part)])
        steps.append((f"The derivative with respect to {x} is {_say(whole)}, and there it's {_say(m)}. So {_say(d)} more or less makes a difference of about {_say(part)}.", None))
    out = simplify(add(*parts))
    steps.append(("In the worst case, everything goes in the same direction. Add them up.", tree_of(out)))
    share = "" if is_zero(height) else f" That's about {decimal(100 * evalf(out) / abs(evalf(height)), 2)}% of the result."
    return out, steps, f"Off by at most about this much, as long as the errors are small.{share}", {"head": ["letter", "slope", "off by", "makes"], "rows": rows}


def hessian(e: Expr, point: list | None = None) -> tuple:
    """All the second derivatives in a square."""
    names = _names(e, None if point is None else len(point))
    first = [_slope(e, x) for x in names]
    whole = [[_slope(d, y) for y in names] for d in first]
    steps = [("The first derivatives:", _row(first)), ("One row for each of them, with its own derivatives:", _table(whole))]
    if point is None:
        return whole, steps, "The matrix is its own mirror image, because the order of the two derivatives doesn't matter.", None
    at = dict(zip(names, _numbers(point)))
    out = [[_put(v, at) for v in r] for r in whole]
    return out, [*steps, (f"Put in the point {_place(point)}.", _table(out))], "", None


# --- level curves and cuts -------------------------------------------------------------

def level(e: Expr, height) -> tuple:
    """The curve, or the surface, on which a function has one value. ``height`` is this value, or a point on it."""
    if isinstance(height, Expr):
        return (e, height), [(f"All the points where the value is {_say(height)}:", equation(e, height))], "", None
    names = _names(e, len(height))
    at = dict(zip(names, _numbers(height)))
    c = _put(e, at)
    steps = [(f"The value at {_place(height)} is {_say(c)}.", None), ("All the points with the same value:", equation(e, c))]
    try:
        g = [_put(_slope(e, x), at) for x in names]
    except (MathDomainError, MathLimitError):
        return (e, c), steps, "", None
    if all(is_zero(v) for v in g):
        return (e, c), steps, "The gradient is zero there, so this may be a single point, or a place where the curve crosses itself.", None
    return (e, c), steps, f"The gradient {_place(g)} is perpendicular to it there.", None


def cut(left: Expr, right: Expr | None, name: str, by: Expr) -> tuple:
    """What a surface looks like where one letter has a fixed value, or follows a rule. Without ``right``, the surface is ``z = left``."""
    if right is None:
        if name == "z":
            return (left, by), [(f"Where the height is {_say(by)}:", equation(left, by))], "This is a level curve.", None
        if not has(left, name):
            raise MathDomainError(f"There is no {name} in this function, so every cut looks the same.")
        out = simplify(expand(subs(left, {name: by})))
        return (sym("z"), out), [(f"Put in {name} = {_say(by)}.", equation(sym("z"), subs(left, {name: by}))), ("Tidy up.", equation(sym("z"), out))], "", None
    f = expand(sub(subs(left, {name: by}), subs(right, {name: by})))
    parts = f.args if f.kind == "+" else (f,)
    rest = simplify(add(*(p for p in parts if letters(p))))
    far = simplify(neg(add(*(p for p in parts if not letters(p)))))
    return (rest, far), [(f"Put in {name} = {_say(by)}.", equation(subs(left, {name: by}), subs(right, {name: by}))), ("The numbers go to the right side.", equation(rest, far))], "", None


# --- limits in the plane ------------------------------------------------------------------

def _inner(e: Expr) -> list[Expr]:
    """The parts of an expression that have both letters in them, from the outside in."""
    out = [e] if has(e, "x") and has(e, "y") else []
    return out + [p for a in e.args if isinstance(a, Expr) for p in _inner(a)] if e.kind in ("+", "*", "^", "f") else out


def _spread_out(e: Expr) -> dict | None:
    """A polynomial in x and y as ``{(power of x, power of y): number}``."""
    cs = coefficients(expand(e), "x")
    out = {}
    for i, c in enumerate(cs or []):
        ds = coefficients(expand(c), "y")
        if ds is None or any(not is_num(d) for d in ds):
            return None
        out.update({(i, j): d for j, d in enumerate(ds) if not is_zero(d)})
    return out if cs is not None else None


def _never_zero(e: Expr) -> float | None:
    """The power of r that ``e`` is made of close to the origin, if what stands beside it never gets to 0. None if that isn't clear."""
    if e.kind == "*":
        parts = [_never_zero(a) for a in e.args]
        return None if None in parts else sum(parts)
    if e.kind == "^" and is_num(e.args[1]):
        inside = _never_zero(e.args[0])
        return None if inside is None else inside * float(e.args[1].args[0])
    form = _spread_out(e)
    if not form:
        return None
    least = min(i + j for i, j in form)
    line = [form.get((least - j, j), ZERO) for j in range(least + 1)]
    if is_zero(line[-1]):
        return None if least else 0
    p = [c.args[0] for c in line]
    roots = poly_roots(poly_div(p, poly_gcd(p, poly_diff(p)))[0]) if least else []   # each root once
    return None if any(abs(z.imag) < 1e-6 for z in roots) else least


def _at_most(e: Expr) -> float:
    """A power of r that ``e`` stays below, times some number, close to the origin."""
    if e.kind == "+":
        return min(map(_at_most, e.args))
    if e.kind == "*":
        return sum(map(_at_most, e.args))
    if e.kind == "s":
        return 1
    if e.kind == "^" and is_num(e.args[1]):
        p = float(e.args[1].args[0])
        inside = _at_most(e.args[0]) if p > 0 else _never_zero(e.args[0])
        return float("-inf") if inside is None else inside * p
    if e.kind == "f" and e.name in ("sin", "tan", "asin", "atan", "abs") and _at_most(e.args[0]) > 0:
        return _at_most(e.args[0])
    if e.kind == "n" or not letters(e):
        return 0
    return 0 if e.kind == "f" and e.name in ("sin", "cos", "atan") else float("-inf")


def _along(f: Expr, words: str, moves: dict, x: str) -> list[tuple]:
    """Where the values go on one path to the origin, from both sides."""
    found = []
    try:
        on = simplify(subs(f, moves))
    except MathError:
        return []
    for side in (1, -1):
        try:
            found.append(simplify(ca.limit(on, x, ZERO, side)))
        except MathError:
            found.append(None)
    a, b = found
    if a is not None and b is not None and a.key != b.key:
        return [(f"{words}, from {x} > 0", a), (f"{words}, from {x} < 0", b)]
    one = a if a is not None else b
    return [] if one is None else [(words, one)]


NO_LIMIT = "no limit"


def plane_limit(e: Expr, point: list) -> tuple:
    """What a function of x and y gets close to, whichever way you come."""
    if len(point) != 2 or _names(e, 2) != ["x", "y"]:
        raise MathShapeError("This needs a function of x and y, and a point such as (0, 0).")
    a, b = _numbers(point)
    try:
        v = _put(e, {"x": a, "y": b})
        if not any(f"{n}(" in _say(e) for n in STEPS_IN):
            return v, [(f"The function has a value at {_place(point)} and doesn't jump there. Put in the numbers.", tree_of(v))], "", None
    except (MathDomainError, MathLimitError):
        pass
    steps, f = [(f"At {_place(point)} itself, there is no value. Try different ways to get there.", None)], e
    if not (is_zero(a) and is_zero(b)):
        f = simplify(subs(e, {"x": add(sym("x"), a), "y": add(sym("y"), b)}))
        steps.append((f"Move the point to the origin: x is {_say(a)} plus a small step, and y is {_say(b)} plus a small step.", tree_of(f)))
    x, y, m = sym("x"), sym("y"), sym("m")
    two = num(2)
    rows = [*_along(f, "y = 0", {"y": ZERO}, "x"), *_along(f, "x = 0", {"x": ZERO}, "y"), *_along(f, "y = m*x", {"y": mul(m, x)}, "x")]
    if not any(w.startswith("y = m*x") for w, _ in rows):
        rows += [*_along(f, "y = x", {"y": x}, "x"), *_along(f, "y = -x", {"y": neg(x)}, "x")]
    if len({v.key for _, v in rows}) < 2:
        rows += [*_along(f, "y = x^2", {"y": power(x, two)}, "x"), *_along(f, "x = y^2", {"x": power(y, two)}, "y"), *_along(f, "y = x^3", {"y": power(x, num(3))}, "x")]
        rows += [*_along(f, "y = x + x^3", {"y": add(x, power(x, num(3)))}, "x"), *_along(f, "y = x^3 - x", {"y": sub(power(x, num(3)), x)}, "x")]
    table = {"head": ["path", "goes to"], "rows": [[w, _say(v)] for w, v in rows]} if rows else None
    if not rows:
        raise MathUnsolvedError("SparkQuill can't work out this limit.", hint="Put in points close by, or draw level curves.")
    if len({v.key for _, v in rows}) > 1:
        way = next((v for w, v in rows if letters(v)), None)
        steps.append(("The result depends on the direction m." if way is not None else "Two paths go to different numbers.", None if way is None else tree_of(way)))
        return NO_LIMIT, steps, "If two paths disagree, there is no limit.", table
    out = rows[0][1]
    if has(out, "#inf"):
        return NO_LIMIT, steps, "The values grow without end, so they don't get close to a number.", table
    steps.append((f"Every one of these paths goes to {_say(out)}. That's no proof yet, because there are endlessly many others.", None))
    rest = as_fraction(simplify(sub(f, out)))
    low = _never_zero(rest[1])
    top = _at_most(rest[0]) if low is not None else 0
    if low is not None and top > low:
        steps += [("Here's one. This is the distance from the limit:", tree_of(div(*rest))),
                  (f"Write x = r*cos(t) and y = r*sin(t). The top has at least {_of_r(top)} as a factor, and the bottom {'' if low else 'none: it '}{_of_r(low) + ', next to something that ' if low else ''}never gets to 0. "
                   f"So the distance is at most a number times {_of_r(top - low)}, and it goes to 0, whatever t is.", None)]
        return out, steps, "", table
    for part, u in _together(f):
        if not has(u, "x") and not has(u, "y"):
            try:
                goal = _put(part, {"x": ZERO, "y": ZERO})
                side = 1 if is_zero(goal) and _never_zero(part) else 0   # a sum of squares comes from above
                found = simplify(ca.limit(u, "u", goal, side))
            except MathError:
                continue
            if same_value(found, out):
                steps.append((f"Here's one: x and y only show up together, as u = {_say(part)}. On every path, u goes to {_say(goal)}, so this is a limit with one letter.", tree_of(u)))
                return out, steps, "", table
    return f"probably {_say(out)}", steps, "Every path that was tried goes to this number. That's a good sign, but not a proof.", table


def _of_r(v: float) -> str:
    """A power of r. Its exponent is whole, or has a half or a third in it."""
    return _say(power(sym("r"), div(num(round(v * 12)), num(12))))


def _together(f: Expr) -> list[tuple]:
    """Parts of a function that may hold all of its x and y, and the function with u in their place."""
    x, y, u = sym("x"), sym("y"), sym("u")
    x2, y2 = power(x, num(2)), power(y, num(2))
    tries = [(add(x2, y2), lambda: subs(f, {x2.key: sub(u, y2)})), (mul(x, y), lambda: subs(f, {"y": div(u, x)}))]
    tries += [(p, lambda p=p: subs(f, {p.key: u})) for p in _inner(f) if p.key != f.key]
    out = []
    for part, make in tries:
        try:
            out.append((part, simplify(expand(make()))))
        except MathError:
            continue
    return out


# --- the chain rule ------------------------------------------------------------------------

def chain(e: Expr, inside: list[tuple[str, Expr]]) -> tuple:
    """The derivative of a function whose letters depend on others. One value for each of the letters at the end."""
    names = [n for n, _ in inside]
    if len({*names}) < len(names):
        raise MathSyntaxError("Every letter can have only one rule.")
    ends = sorted({n for _, v in inside for n in letters(v)})
    if not ends:
        raise MathUnsolvedError("The rules need a letter that they depend on.", hint="An example: chain(x^2*y, x = t^2, y = t^3).")
    if {*ends} & {*names}:
        raise MathSyntaxError("A letter can't be inside and outside at the same time.")
    if missing := next((n for n in letters(e) if n not in names and n not in ends), None):
        raise MathSyntaxError(f'There is no rule for "{missing}".', hint=f"Add one, such as {missing} = t^2.")
    all_in = dict(inside)
    outer = [(n, _slope(e, n)) for n in names]
    steps = [(f"The derivative with respect to {n}:", tree_of(d)) for n, d in outer]
    out = []
    for t in ends:
        ways = [(n, d, _slope(all_in[n], t)) for n, d in outer]
        steps += [(f"{n} = {_say(all_in[n])}, so its derivative with respect to {t} is {_say(w)}.", None) for n, _, w in ways]
        parts = [("mul", tree_of(d), tree_of(w)) for _, d, w in ways if not is_zero(d) and not is_zero(w)]
        straight = _slope(e, t)
        if not is_zero(straight):
            parts.append(tree_of(straight))
        total = simplify(expand(subs(add(straight, *(mul(d, w) for _, d, w in ways)), all_in)))
        steps.append((f"Multiply along each way to {t}, and add the ways.", ("num", "0") if not parts else parts[0] if len(parts) == 1 else ("add", *parts)))
        steps.append((f"Put in the rules, so that only {t} is left." if len(ends) == 1 else "Put in the rules.", tree_of(total)))
        out.append(total)
    return out[0] if len(out) == 1 else out, steps, "" if len(ends) == 1 else f"The derivatives with respect to {' and '.join(ends)}, in this order.", None


__all__ = ["chain", "cut", "error_of", "gradient", "hessian", "level", "nearby", "partial", "partial_of_equation", "plane_limit", "slope_toward", "steepest", "tangent_plane", "tangent_plane_of_equation"]
