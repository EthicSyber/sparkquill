"""Integrals over areas and solids: one after the other, in another order, in round coordinates, and what they're good for.

Mirrors ``web/assets/js/core/math/volumes.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
A range is a letter with its two borders. The inside integral comes first, and its borders may use the letters of the ones after it.
"""
from __future__ import annotations

import itertools
import math

from ..errors import MathConvergenceError, MathDomainError, MathError, MathLimitError, MathShapeError, MathSyntaxError, MathUnsolvedError
from . import calculus as ca
from . import integrals as it
from . import matrix as mx
from .algebra import simplify, solve, walk
from .expr import PI, ZERO, Expr, add, compile_real, decimal, div, evalf, expand, fn, has, is_num, is_zero, letters, mul, neg, num, power, sub, subs, sym, tree_of
from .spans import _say, _table

Range = tuple[str, Expr, Expr]
ONE, TWO = num(1), num(2)
NOT_THERE = "This integral does not exist: the function has no value somewhere in the region, or it grows without end."
MAX_BOXES = 200
#: Places and weights for areas as decimals: Gauss and Legendre, 12 for each piece.
SPOTS = ((0.1252334085114689, 0.2491470458134028), (0.3678314989981802, 0.2334925365383548), (0.5873179542866175, 0.2031674267230659),
         (0.7699026741943047, 0.1600783285433462), (0.9041172563704749, 0.1069393259953184), (0.9815606342467192, 0.0471753363865118))
GAUSS = [(s * p, w) for s in (-1, 1) for p, w in SPOTS]


def _ranges(ranges: list[Range]) -> list[Range]:
    """Checks that every border only needs letters that come later."""
    names = [n for n, _, _ in ranges]
    if len({*names}) < len(names):
        raise MathSyntaxError("Every range needs a letter of its own.")
    for i, (n, a, b) in enumerate(ranges):
        for wrong in names[:i + 1]:
            if has(a, wrong) or has(b, wrong):
                raise MathShapeError(f"The borders of {n} can't use the letter {wrong}.", hint="The inside integral comes first. Its borders may use the letters of the ranges after it, as in (y, 0, x), (x, 0, 2).")
    return ranges


def _spots(low: float, high: float, pieces: int):
    """Places between two borders, with their weights. An endless side is squeezed."""
    if low == -math.inf and high == math.inf:
        for t, w in _spots(-1.0, 1.0, pieces * 2):
            yield t / (1 - t * t), w * (1 + t * t) / (1 - t * t) ** 2
    elif high == math.inf:
        for t, w in _spots(0.0, 1.0, pieces * 2):
            yield low + t / (1 - t), w / (1 - t) ** 2
    elif low == -math.inf:
        for t, w in _spots(0.0, 1.0, pieces * 2):
            yield high - t / (1 - t), w / (1 - t) ** 2
    else:
        half = (high - low) / pieces / 2
        for k in range(pieces):
            for p, w in GAUSS:
                yield low + half * (2 * k + 1 + p), half * w


def _known(e: Expr, ranges: list[Range]) -> bool:
    """Whether a function and its borders have no letters but the ones of the ranges."""
    names = {n for n, _, _ in ranges}
    return all({*letters(p)} <= names for p in (e, *(v for _, a, b in ranges for v in (a, b))))


def _total(e: Expr, ranges: list[Range], pieces: int) -> tuple[float, float]:
    """The whole integral as a decimal, from many places, and the same without any minus."""
    f, borders = compile_real(e), [(n, compile_real(a), compile_real(b)) for n, a, b in reversed(ranges)]

    def part(k: int, at: dict) -> tuple[float, float]:
        if k == len(borders):
            v = f(at)
            if v != v or abs(v) == math.inf:
                raise MathDomainError(NOT_THERE)
            return v, abs(v)
        n, a, b = borders[k]
        out = size = 0.0
        for v, w in _spots(a(at), b(at), pieces):
            one, two = part(k + 1, {**at, n: v})
            out += w * one
            size += abs(w) * two
        return out, size

    return part(0, {})


def _clean(v: float) -> float:
    """0 for what's only left over from rounding."""
    return 0.0 if abs(v) < 1e-11 else v


def _decimal(e: Expr, ranges: list[Range]) -> float:
    """The integral as a decimal that two different ways agree on."""
    if not _known(e, ranges):
        raise MathUnsolvedError(it.NOT_FOUND)
    if len(ranges) == 1:
        x, a, b = ranges[0]
        return _clean(ca.quad(compile_real(e), x, evalf(a), evalf(b)))
    (one, small), (two, large) = _total(e, ranges, 2), _total(e, ranges, 3)
    if abs(one - two) > 1e-9 * max(1.0, abs(two)) or abs(small - large) > 0.01 * large:
        raise MathUnsolvedError(it.NOT_FOUND)
    return _clean(two)


def _places(ranges: list[Range]):
    """A few places all over a region."""
    borders = [(n, compile_real(a), compile_real(b)) for n, a, b in reversed(ranges)]
    for parts in itertools.product((0.013, 0.21, 0.39, 0.52, 0.68, 0.83, 0.987), repeat=len(borders)):
        at: dict = {}
        for (n, a, b), t in zip(borders, parts):
            low, high = a(at), b(at)
            if low == -math.inf and high == math.inf:
                at[n] = (2 * t - 1) / (t - t * t)
            elif math.inf in (abs(low), abs(high)):
                at[n] = low + t / (1 - t) if high == math.inf else high - t / (1 - t)
            else:
                at[n] = low + (high - low) * t
        yield at


def _plain(e: Expr, ranges: list[Range]) -> Expr:
    """Without the absolute values whose inside keeps its sign in the whole region."""
    for t in [t for t in walk(e) if t.kind == "f" and t.name == "abs"]:
        u = t.args[0]
        if not _known(u, ranges):
            continue
        try:
            run = compile_real(u)
            values = [run(at) for at in _places(ranges)]
        except (MathError, ArithmeticError, ValueError):
            continue
        if all(v >= -1e-12 for v in values):
            e = subs(e, {t.key: u})
        elif all(v <= 1e-12 for v in values):
            e = subs(e, {t.key: neg(u)})
    return simplify(e)


def _call(e: Expr, r: Range) -> tuple:
    return ("call", "integrate", tree_of(e), ("sym", r[0]), tree_of(r[1]), tree_of(r[2]))


def _still(names: list[str]) -> str:
    return "" if not names else f" Treat {names[0]} like a number." if len(names) == 1 else f" Treat {', '.join(names[:-1])} and {names[-1]} like numbers."


def _one_by_one(e: Expr, ranges: list[Range]) -> tuple[Expr | float, list, str]:
    """The integrals from the inside to the outside: the value, the steps and a note."""
    steps, now = [], e
    for k, r in enumerate(ranges):
        rest = ranges[k + 1:]
        where = "" if len(ranges) == 1 else "First the inside. " if k == 0 else "Now the outside. " if not rest else "Now the next one. "
        used = [n for n in letters(now) if n != r[0]]
        try:
            value, how = it.definite(now, *r)
        except (MathUnsolvedError, MathLimitError):
            out = _decimal(now, ranges[k:])
            return out, [*steps, (f"{where}SparkQuill finds no antiderivative for {r[0]}, so it adds up very many small parts.", _call(now, r))], "This is a decimal. In another order, there may be an exact value."
        value = _plain(value, rest) if rest else simplify(value)
        words, f = f"{where}Integrate for {r[0]}.{_still(used)}", next((t for words, t in reversed(how) if "antiderivative" in words), None)
        if is_num(now) or f is None:
            steps.append((words, ("rel", "=", _call(now, r), tree_of(value))))
        else:
            steps += [(words, _call(now, r)), ("An antiderivative:", f), (f"Put in the borders for {r[0]}, and subtract.", tree_of(value))]
        now = value
    return now, steps, ""


def _check(value: Expr | float, e: Expr, ranges: list[Range]) -> None:
    """Compares an exact value with a decimal from many places."""
    if not isinstance(value, float) and letters(value) or not _known(e, ranges):
        return
    is_open = any(has(v, "#inf") for _, a, b in ranges for v in (a, b))
    try:
        guess, small = _total(e, ranges, 2)
        large = small if is_open else _total(e, ranges, 3)[1]
    except (MathError, ArithmeticError, ValueError):
        raise MathDomainError(NOT_THERE) from None
    if abs(guess - _float(value)) > (0.05 if is_open else 0.02) * max(1.0, abs(guess)) or abs(small - large) > 0.03 * large:
        raise MathDomainError(NOT_THERE)


def _integral(e: Expr, ranges: list[Range]) -> tuple[Expr | float, list, str]:
    try:
        value, steps, note = _one_by_one(e, ranges)
    except (MathUnsolvedError, MathConvergenceError):
        turned = list(reversed(ranges))
        if any(letters(v) for _, a, b in ranges for v in (a, b)) or len(ranges) < 2:
            raise
        value, steps, note = _one_by_one(e, turned)
        steps = [("In this order, there is no antiderivative. All the borders are numbers, so the other order gives the same.", None), *steps]
        ranges = turned
    _check(value, e, ranges)
    return value, steps, note


def _signs(ranges: list[Range]) -> str:
    """A warning if a border is on the wrong side."""
    if not _known(ZERO, ranges):
        return ""
    runs = [(n, compile_real(a), compile_real(b)) for n, a, b in ranges]
    try:
        for at in _places(ranges):
            for n, a, b in runs:
                if a(at) > b(at) + 1e-12:
                    return f"In a part of the region, the lower border of {n} is above the upper one. This part counts with a minus."
    except (MathError, ArithmeticError, ValueError):
        pass
    return ""


def several(e: Expr, ranges: list[Range]) -> tuple:
    """Two or three integrals, one after the other."""
    value, steps, note = _integral(e, _ranges(ranges))
    if note and len(ranges) == 2:
        note += " Try swaporder."
    return value, steps, " ".join(filter(None, [note, _signs(ranges)])), None


# --- round coordinates ---------------------------------------------------------------------------

def _round(names: set[str]) -> tuple[dict, Expr] | None:
    """What x, y and z are in round coordinates, and the factor that comes with them."""
    r, t, p = sym("r"), sym("t"), sym("p")
    if names in ({"r", "t"}, {"r", "t", "z"}):
        return {"x": mul(r, fn("cos", t)), "y": mul(r, fn("sin", t))}, r
    if names == {"r", "p", "t"}:
        flat = mul(r, fn("sin", p))
        return {"x": mul(flat, fn("cos", t)), "y": mul(flat, fn("sin", t)), "z": mul(r, fn("cos", p))}, mul(power(r, TWO), fn("sin", p))
    return None


def _in(e: Expr, new: dict, ranges: list[Range]) -> Expr:
    """A function in the new letters, as short as it gets."""
    out = simplify(subs(e, new))
    for t in [t for t in walk(out) if t.kind == "+"]:
        short = simplify(expand(t))
        if len(short.key) < len(t.key):
            out = subs(out, {t.key: short})
    out = simplify(out)
    other = simplify(expand(out))
    return _plain(other if len(other.key) < len(out.key) else out, ranges)


def in_round(e: Expr, ranges: list[Range], kind: str) -> tuple:
    """An integral in polar, cylindrical or spherical coordinates. The function may use x, y and z."""
    _ranges(ranges)
    wanted = {"polar": ["r", "t"], "cylinder": ["r", "t", "z"], "sphere": ["p", "r", "t"]}[kind]
    if sorted(n for n, _, _ in ranges) != wanted:
        raise MathSyntaxError({"polar": "This needs a range for r, the distance, and one for t, the angle.", "cylinder": "This needs a range for z, one for r, the distance from the z-axis, and one for t, the angle.",
                               "sphere": "This needs a range for r, the distance from the origin, one for p, the angle from the z-axis, and one for t, the angle around it."}[kind])
    new, factor = _round({*wanted})
    turned = _in(e, new, ranges)
    whole = simplify(mul(turned, factor))
    steps = [("Write the coordinates with the new letters.", ("seq", *(("rel", "=", ("sym", n), tree_of(v)) for n, v in new.items())))]
    if turned.key != e.key:
        steps.append(("Then the function is:", tree_of(turned)))
    steps.append(({"polar": "A small piece has the area r dr dt, so multiply by r.", "cylinder": "A small piece has the volume r dz dr dt, so multiply by r.",
                   "sphere": "A small piece has the volume r^2*sin(p) dr dp dt, so multiply by r^2*sin(p)."}[kind], tree_of(whole)))
    value, how, note = _integral(whole, ranges)
    warn = "r goes below 0 in a part of the region. The factor has to be a distance." if _is_below(sym("r"), ranges) else _signs(ranges)
    return value, steps + how, " ".join(filter(None, [note, warn])), None


def _is_below(e: Expr, ranges: list[Range]) -> bool:
    """Whether something is below 0 anywhere in a region."""
    try:
        run = compile_real(e)
        return any(run(at) < -1e-12 for at in _places(ranges))
    except (MathError, ArithmeticError, ValueError):
        return False


def area_factor(places: list[Expr]) -> tuple:
    """How many times larger a small area or volume gets: the determinant of all the slopes."""
    names = sorted({n for e in places for n in letters(e)})
    if len(names) != len(places):
        raise MathShapeError(f"{len(places)} formulas need {len(places)} letters, and here {'is' if len(names) == 1 else 'are'} {len(names)}.", hint="An example: areafactor(r*cos(t), r*sin(t)).")
    m = [[simplify(ca.diff(e, n)) for n in names] for e in places]
    out = simplify(expand(mx.det(m)))
    what = "area" if len(names) == 2 else "volume"
    steps = [(f"All the slopes, with a column for each letter ({', '.join(names)}):", _table(m)), ("The determinant:", tree_of(out))]
    if is_zero(out):
        return out, steps, f"It's 0, so these formulas press every {what} flat. They can't be used as new coordinates.", None
    return out, steps, f"A small {what} gets this many times larger. In an integral, multiply by its absolute value.", None


# --- the other order -------------------------------------------------------------------------------

def _at_end(e: Expr, x: str, v: Expr, side: int) -> Expr:
    if not has(e, x):
        return e
    return ca.limit(e, x, v, side) if has(v, "#inf") else simplify(subs(e, {x: v}))


def _borders(g: Expr, x: str, y: str) -> list[Expr]:
    """Where a curve y = g(x) has the height y: x as formulas of y."""
    if not has(g, x) or has(g, "#inf"):
        return []
    for name in ("sin", "cos"):  # a single wave is turned around by hand
        size = simplify(div(g, fn(name, sym(x))))
        if not letters(size):
            v = fn("a" + name, div(sym(y), size))
            return [v, sub(PI, v), sub(neg(PI), v), add(mul(TWO, PI), v)] if name == "sin" else [v, neg(v), sub(mul(TWO, PI), v)]
    found = solve(g, sym(y), x)
    if found.rounded:
        raise MathUnsolvedError("SparkQuill can't solve this border for the other letter.")
    return [simplify(subs(v, {"n": num(k)})) for v in found.exact for k in range(-2, 3)] if found.periodic else list(found.exact)


def _turned(inner: Range, outer: Range) -> list[tuple[Range, Range]]:
    """The same region with the two letters in the other order, in as many pieces as it takes."""
    (y, g, h), (x, a, b) = inner, outer
    if any(letters(v) for v in (a, b)) or {*letters(g), *letters(h)} - {x}:
        raise MathShapeError("The borders outside have to be numbers, and the inside ones can only use the outside letter.")
    if not evalf(a) < evalf(b):
        raise MathDomainError("The lower border has to come first.")
    if any(low > high + 1e-12 for low, high in ((compile_real(g)(at), compile_real(h)(at)) for at in _places([outer]))):
        raise MathDomainError("The two borders cross inside the region.", hint="Split the region where they cross.")
    levels = {}
    for c in (g, h):
        spots = [_at_end(c, x, a, 1), _at_end(c, x, b, -1)]
        if has(c, x):
            slope = simplify(ca.diff(c, x))
            zeros = solve(slope, ZERO, x) if has(slope, x) else None
            if zeros and zeros.rounded:
                raise MathUnsolvedError("SparkQuill can't find where this border turns.")
            turns = [] if not zeros else [simplify(subs(v, {"n": num(k)})) for v in zeros.exact for k in range(-9, 10)] if zeros.periodic else zeros.exact
            spots += [_at_end(c, x, v, 1) for v in turns if not letters(v) and not has(v, "#i") and evalf(a) < evalf(v) < evalf(b)]
        levels.update({v.key: v for v in spots})
    order = sorted(levels.values(), key=evalf)
    order = [v for k, v in enumerate(order) if k == 0 or evalf(v) - evalf(order[k - 1]) > 1e-12]
    if len(order) > 12:
        raise MathLimitError("The other order would need too many pieces.")
    low, high = compile_real(g), compile_real(h)
    edges = [a, b, *_borders(g, x, y), *_borders(h, x, y)]
    pieces: list[list] = []
    for c, d in zip(order, order[1:]):
        p, q = evalf(c), evalf(d)
        m = 0.37 if p == -math.inf and q == math.inf else p + 1.37 if q == math.inf else q - 1.37 if p == -math.inf else p + 0.4371 * (q - p)
        ends: dict[float, Expr] = {}
        for v in edges:
            try:
                size = evalf(v) if not letters(v) else compile_real(v)({y: m})
            except (MathError, ArithmeticError, ValueError):
                continue
            if size == size and evalf(a) - 1e-12 <= size <= evalf(b) + 1e-12 and not any(abs(size - k) < 1e-12 for k in ends):
                ends[size] = v
        line, run = sorted(ends), []
        for s, t in zip(line, line[1:]):
            middle = 0.0 if s == -math.inf and t == math.inf else s + 1 if t == math.inf else t - 1 if s == -math.inf else (s + t) / 2
            if low({x: middle}) <= m <= high({x: middle}):
                if run and run[-1][1] == s:
                    run[-1][1] = t
                else:
                    run.append([s, t])
        for s, t in run:
            new = [ends[s], ends[t], c, d]
            old = next((k for k in pieces if k[0].key == new[0].key and k[1].key == new[1].key and k[3].key == c.key), None)
            if old:
                old[3] = d
            else:
                pieces.append(new)
    return [((x, s, t), (y, c, d)) for s, t, c, d in pieces]


def _written(e: Expr, pieces: list) -> str:
    return " + ".join(f"double({_say(e)}, {', '.join(f'({n}, {_say(a)}, {_say(b)})' for n, a, b in p)})" for p in pieces)


def swap_order(e: Expr, ranges: list[Range]) -> tuple:
    """The same double integral with the two letters in the other order."""
    if len(ranges) != 2:
        raise MathShapeError("This turns a double integral around, so it needs two ranges.")
    inner, outer = _ranges(ranges)
    pieces = _turned(inner, outer)
    if not pieces:
        raise MathDomainError("This region has no area.")
    (y, g, h), (x, a, b) = inner, outer
    steps = [(f"The region: {x} goes from {_say(a)} to {_say(b)}, and {y} from {_say(g)} to {_say(h)}.", None),
             (f"Now {y} comes first. {'It goes' if len(pieces) == 1 else 'The region has to be cut, and it goes'} {' and '.join(f'from {_say(p[1][1])} to {_say(p[1][2])}' for p in pieces)}.", None)]
    steps += [(f"For a fixed {y} from {_say(q[1])} to {_say(q[2])}, {x} goes from {_say(p[1])} to {_say(p[2])}.", None) for p, q in pieces]
    note = ""
    try:
        values = [_integral(e, list(p))[0] for p in pieces]
        if not any(isinstance(v, float) for v in values):
            note = f"The value is {_say(simplify(add(*values)))}."
        else:
            note = f"The value is about {decimal(sum(v if isinstance(v, float) else evalf(v) for v in values), 8)}."
    except (MathError, ArithmeticError, ValueError):
        pass
    return _written(e, pieces), steps, note, None


# --- averages, masses and balance -------------------------------------------------------------------

def _space(ranges: list[Range]) -> tuple[dict, Expr, list[str], list]:
    """The coordinates x, y and z in the letters of the ranges, the factor, and which of them there are."""
    names = {n for n, _, _ in _ranges(ranges)}
    if names <= {"x", "y", "z"}:
        return {}, ONE, sorted(names), []
    found = _round(names)
    if not found:
        raise MathSyntaxError("The ranges need x and y, x, y and z, or round coordinates: r and t, r, t and z, or r, p and t.")
    new, factor = found
    return new, factor, ["x", "y"] if len(names) == 2 else ["x", "y", "z"], [("In round coordinates, a small piece comes with this factor:", tree_of(factor))]


def _float(v: Expr | float) -> float:
    return v if isinstance(v, float) else evalf(v)


def _over(top: Expr | float, low: Expr | float) -> Expr | float:
    return _float(top) / _float(low) if isinstance(top, float) or isinstance(low, float) else simplify(div(top, low))


def _show(v: Expr | float) -> str:
    return decimal(0.0 if abs(v) < 1e-12 else v, 8) if isinstance(v, float) else _say(v)


def _is_nothing(v: Expr | float) -> bool:
    return abs(v) < 1e-12 if isinstance(v, float) else is_zero(v)


def _result(e: Expr, ranges: list[Range], name: str) -> tuple[Expr | float, tuple]:
    value = _integral(simplify(e), ranges)[0]
    return value, (f"{name}: integrate {_say(simplify(e))}. That gives {_show(value)}.", None)


def average_over(e: Expr, ranges: list[Range]) -> tuple:
    """The average of a function over a region."""
    new, factor, names, steps = _space(ranges)
    what = "volume" if len(ranges) == 3 else "area"
    whole, one = _result(mul(_in(e, new, ranges), factor), ranges, "All the values together")
    size, two = _result(factor, ranges, f"The {what} of the region")
    if _is_nothing(size):
        raise MathDomainError(f"This region has no {what}.")
    out = _over(whole, size)
    return out, [*steps, one, two, (f"Divide by the {what}.", None if isinstance(out, float) else tree_of(out))], "", None


def balance(e: Expr, ranges: list[Range]) -> tuple:
    """The mass and the point where a region balances, from its density."""
    new, factor, names, steps = _space(ranges)
    e = mul(_in(e, new, ranges), factor)
    mass, how = _result(e, ranges, "The mass")
    if _is_nothing(mass):
        raise MathDomainError("The mass is 0, so there is no point where it balances.")
    steps.append(how)
    rows, out = [["mass", _show(mass)]], []
    for n in names:
        turn, how = _result(mul(new.get(n, sym(n)), e), ranges, f"With {n} as an extra factor")
        out.append(_over(turn, mass))
        steps.append(how)
        rows.append([f"integral with {n}", _show(turn)])
    steps.append(("Divide each of them by the mass.", None))
    return f"({', '.join(map(_show, out))})", steps, "", {"head": ["what", "value"], "rows": rows}


def inertia(e: Expr, ranges: list[Range]) -> tuple:
    """How hard it is to turn something around the origin, or around the z-axis."""
    new, factor, names, steps = _space(ranges)
    far = _in(add(power(sym("x"), TWO), power(sym("y"), TWO)), new, ranges)
    axis = "origin" if len(names) == 2 else "z-axis"
    steps.append((f"The square of the distance from the {axis}:", tree_of(far)))
    if not {"x", "y"} <= {*names}:
        raise MathSyntaxError("This needs ranges for x and y.")
    e = mul(_in(e, new, ranges), factor)
    out, how = _result(mul(far, e), ranges, "Times the density")
    mass, more = _result(e, ranges, "The mass")
    note, ratio = "", ZERO if _is_nothing(mass) else _over(out, mass)
    if isinstance(ratio, float) or not letters(ratio) and evalf(ratio) > 0:
        note = f"The mass is {_show(mass)}. A ring with this mass turns just as hard if its radius is {_show(math.sqrt(ratio) if isinstance(ratio, float) else simplify(fn('sqrt', ratio)))}."
    return out, [*steps, how, more], note, None


# --- boxes ----------------------------------------------------------------------------------------------

def grid_sum(e: Expr, ranges: list[tuple[str, Expr, Expr, int]]) -> tuple:
    """The volume under a surface from boxes. Each box is as high as the surface in its middle."""
    (x, a, b, n), (y, c, d, m) = ranges
    if x == y:
        raise MathSyntaxError("Every range needs a letter of its own.")
    if any(letters(v) or has(v, "#inf") for v in (a, b, c, d)):
        raise MathDomainError("Boxes need a rectangle, with numbers for its borders.")
    if not (1 <= n <= MAX_BOXES and 1 <= m <= MAX_BOXES):
        raise MathLimitError(f"The number of parts goes from 1 to {MAX_BOXES}.")
    if {*letters(e)} - {x, y}:
        raise MathDomainError("The function can only use the letters of the two ranges.")
    wide, deep = simplify(div(sub(b, a), num(n))), simplify(div(sub(d, c), num(m)))
    ground = simplify(mul(wide, deep))
    steps = [(f"{n} times {m} parts make {n * m} boxes. Each one is {_say(wide)} by {_say(deep)}, so its bottom has the area {_say(ground)}.", None)]
    if n * m > 36:
        f, p, q, u, v = compile_real(e), evalf(a), evalf(c), evalf(wide), evalf(deep)
        out = sum(f({x: p + u * (i + 0.5), y: q + v * (j + 0.5)}) for i in range(n) for j in range(m)) * u * v
        if out != out:
            raise MathDomainError("The function has no value in the middle of one of the boxes.")
        return out, [*steps, ("Add the heights in the middle of all the boxes, and multiply by the area.", None)], "This is a decimal, and only close to the real volume.", None
    middles = lambda s, w, k: [simplify(add(s, mul(w, num(2 * i + 1), power(TWO, num(-1))))) for i in range(k)]  # noqa: E731
    xs, ys = middles(a, wide, n), middles(c, deep, m)
    heights = [[simplify(subs(e, {x: p, y: q})) for q in ys] for p in xs]
    total = simplify(add(*(h for row in heights for h in row)))
    out = simplify(mul(total, ground))
    steps += [(f"The heights in the middle of the boxes add up to {_say(total)}.", None), ("Multiply by the area of the bottom.", tree_of(out))]
    return out, steps, "This is only close to the real volume. More boxes come closer.", {"head": [f"{x} and {y}", *map(_say, ys)], "rows": [[_say(p), *map(_say, row)] for p, row in zip(xs, heights)]}


__all__ = ["area_factor", "average_over", "balance", "grid_sum", "in_round", "inertia", "several", "swap_order"]
