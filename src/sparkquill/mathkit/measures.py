"""What integrals measure: volumes, the length of a curve, surfaces, balance points and areas in polar coordinates, and rules for decimals.

Mirrors ``web/assets/js/core/math/measures.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
"""
from __future__ import annotations

from ..errors import MathConvergenceError, MathDomainError, MathLimitError, MathUnsolvedError
from . import integrals as it
from .algebra import as_fraction, factor, number_tree, pick_letter, simplify, together
from .calculus import diff, quad
from .expr import (HALF, ONE, PI, TWO, ZERO, Expr, add, compile_real, decimal, div, evalf, fn, has, is_num, is_zero, letters, mul, neg, num, power, split_coef,
                   sub, subs, sym, terms_of, tree_of)
from .syntax import to_text

MAX_PIECES = 200
MAX_ROWS = 20
MAX_BELOW = 10**6  # exact fractions with more below the line than this become decimals
LOOKS = 101  # odd, so that the middle is one of them


def _say(v: Expr | float) -> str:
    return to_text(tree_of(v)) if isinstance(v, Expr) else decimal(v)


def _tree(v: Expr | float):
    return tree_of(v) if isinstance(v, Expr) else number_tree(decimal(v))


def _size(v: Expr | float) -> float:
    return evalf(v) if isinstance(v, Expr) else v


def _integral(e: Expr, x: str, a: Expr | float, b: Expr | float):
    return ("call", "integrate", tree_of(e), ("sym", x), _tree(a), _tree(b))


def _letter(*es: Expr) -> str:
    names = sorted({n for e in es for n in letters(e)})
    if len(names) > 1:
        raise MathDomainError(f"There is more than one letter in it: {', '.join(names)}.", hint="Put numbers in place of the others.")
    return names[0] if names else "x"


def _ends(a: Expr, b: Expr, example: str) -> tuple[Expr, Expr]:
    if has(a, "#inf") or has(b, "#inf"):
        raise MathDomainError("Both ends have to be numbers here, not infinity.", hint="Write the integral yourself, such as integrate(pi/x^2, 1, inf).")
    if letters(a) or letters(b) or evalf(a) == evalf(b):
        raise MathDomainError("The two ends have to be different numbers.", hint=f"An example: {example}.")
    return (a, b) if evalf(a) < evalf(b) else (b, a)


def _worked_out(e: Expr, x: str, a: Expr, b: Expr) -> tuple[Expr | float, list]:
    """An integral with its steps, or as a decimal when there is no exact way."""
    try:
        return it.definite(e, x, a, b)
    except MathUnsolvedError:
        return quad(compile_real(e), x, evalf(a), evalf(b)), []


# --- decimals from a few heights ------------------------------------------------

def _heights(e: Expr, a: Expr, b: Expr, n: int, what: str, example: str) -> tuple:
    if letters(a) or letters(b) or evalf(a) >= evalf(b):
        raise MathDomainError("The area needs two numbers, the smaller one first.", hint=f"An example: {example}.")
    if not 1 <= n <= MAX_PIECES:
        raise MathLimitError(f"There can be from 1 to {MAX_PIECES} {what}.")
    x = _letter(e)
    width = simplify(div(sub(b, a), num(n)))
    places = [simplify(add(a, mul(num(k), width))) for k in range(n + 1)]
    exact = [simplify(subs(e, {x: p})) for p in places]
    run = compile_real(e)
    real = [run({x: evalf(p)}) for p in places]  # a height that isn't real raises an error
    return x, width, places, exact if all(map(is_num, [width, *exact])) and add(*exact).args[0].denominator <= MAX_BELOW else real


def _weighed(e: Expr, a: Expr, b: Expr, x: str, width: Expr, places: list, heights: list, weights: list[int], share: int, words: str) -> tuple:
    """Width / share, times the heights, each as often as its weight says."""
    n = len(places) - 1
    if isinstance(heights[0], Expr):
        total: Expr | float = add(*(mul(num(w), h) for w, h in zip(weights, heights)))
        out: Expr | float = simplify(mul(div(width, num(share)), total))
    else:
        total = 0.0
        for w, h in zip(weights, heights):
            total += w * h
        out = evalf(width) / share * total
    steps = [(f"Each piece is this wide: ({_say(b)} - {_say(a) if evalf(a) >= 0 else f'({_say(a)})'})/{n}", tree_of(width)),
             (f"{words} Together that makes {_say(total)}.", None),
             (f"Multiply by the width and divide by {share}.", _tree(out))]
    table = {"head": [x, "height", "counts"], "rows": [[_say(p), _say(h), f"{w} times" if w > 1 else "once"] for p, h, w in zip(places, heights, weights)]} if n <= MAX_ROWS else None
    try:
        real = quad(compile_real(e), x, evalf(a), evalf(b))
        off = abs(real - _size(out))
        note = "This is the exact area." if off <= 1e-10 * max(1, abs(real)) else f"The area is {decimal(real)}, so this is off by about {decimal(off, 1)}." if 1e-4 <= off < 1000 else f"The area is {decimal(real)}."
    except (MathDomainError, MathConvergenceError):
        note = ""
    return out, steps, note, table


def trapezoids(e: Expr, a: Expr, b: Expr, n: int) -> tuple:
    """The area under a curve from slanted strips."""
    parts = _heights(e, a, b, n, "trapezoids", "trapezoid(x^2, 0, 3, 6)")
    return _weighed(e, a, b, *parts, [1, *[2] * (n - 1), 1], 2, "Add the heights. The first and the last one count once, the others twice, because they belong to two trapezoids.")


def simpson(e: Expr, a: Expr, b: Expr, n: int) -> tuple:
    """The area under a curve from arcs of parabolas, each over two strips."""
    if n % 2:
        raise MathDomainError("Simpson's rule needs an even number of pieces, because each parabola covers two.", hint="An example: simpson(e^(-x^2), 0, 1, 4).")
    parts = _heights(e, a, b, n, "pieces", "simpson(e^(-x^2), 0, 1, 4)")
    weights = [1, *(4 if k % 2 else 2 for k in range(1, n)), 1]
    return _weighed(e, a, b, *parts, weights, 3, "Add the heights. They count 1, 4, 2, 4, and so on, and 1 at the end.")


# --- volumes ----------------------------------------------------------------------

def _pieces(args: list[Expr], example: str) -> tuple[str, list, bool]:
    """Two curves with or without ends, or one curve above the x-axis with ends."""
    f, g, a, b = args[0], ZERO, None, None
    if len(args) == 3:
        a, b = args[1:]
    elif len(args) == 2:
        g = args[1]
    else:
        g, a, b = args[1:]
    if a is not None:
        a, b = _ends(a, b, example)
    x, pieces = it.pieces_between(f, g, a, b, example)
    return x, pieces, a is not None


def _middle(x: str, p: Expr | float, q: Expr | float, *es: Expr) -> list[float]:
    at = {x: (_size(p) + _size(q)) / 2}
    return [compile_real(e)(at) for e in es]


def _least(e: Expr, x: str, p: Expr | float, q: Expr | float) -> float:
    """The smallest of a row of heights between two ends."""
    run, low, width = compile_real(e), _size(p), _size(q) - _size(p)
    return min(run({x: low + width * (k + 0.5) / LOOKS}) for k in range(LOOKS))


def _add_up(x: str, pieces: list, given: bool, density, name: str = "slices") -> tuple[Expr | float, list]:
    """The steps for each piece. ``density`` gives the words for a slice and what to integrate."""
    steps = it.crossing_steps(pieces, given)
    parts = []
    for p, q, top, low in pieces:
        words, e = density(p, q, top, low)
        steps.append((words, tree_of(e)))
        if isinstance(p, Expr) and isinstance(q, Expr):
            value, more = _worked_out(e, x, p, q)
        else:
            value, more = it.part_between(e, x, p, q), []
        parts.append(value)
        steps.append((f"Add up all the {name} from {_say(p)} to {_say(q)}.", ("rel", "=", _integral(e, x, p, q), _tree(value))))
        if len(pieces) == 1:
            steps += more[:-1]
            steps.append(("So the integral is:", _tree(value)))
    out = it.total_of(parts)
    if len(parts) > 1:
        steps.append(("Add the parts.", _tree(out)))
    return out, steps


def volume(*args: Expr) -> tuple:
    """The solid that a flat shape sweeps out when it spins around the x-axis, from thin slices."""
    x, pieces, given = _pieces(list(args), "volume(sqrt(x), 0, 4)")

    def slice_of(p, q, top, low):
        high, deep = _middle(x, p, q, top, low)
        if _least(mul(top, low), x, p, q) < -1e-12:
            raise MathDomainError("The x-axis runs through the shape, so parts of the solid would overlap.", hint="Use one side at a time.")
        outer, inner = (top, low) if abs(high) >= abs(deep) else (low, top)
        area = simplify(mul(PI, sub(power(outer, TWO), power(inner, TWO))))
        if is_zero(inner):
            return f"A slice is a disc with the radius {_say(outer)}. Its area is:", area
        return f"A slice is a ring, with the radius {_say(outer)} outside and {_say(inner)} inside. Its area is:", area
    out, steps = _add_up(x, pieces, given, slice_of)
    return out, steps, "", None


def shells(*args: Expr) -> tuple:
    """The solid that a flat shape sweeps out when it spins around the y-axis, from thin shells."""
    x, pieces, given = _pieces(list(args), "shells(x^2, 0, 2)")
    first, last = _size(pieces[0][0]), _size(pieces[-1][1])
    if first < -1e-12 and last > 1e-12:
        raise MathDomainError("The y-axis runs through the shape, so parts of the solid would overlap.", hint="Use one side at a time.")
    radius = sym(x) if last > 1e-12 else neg(sym(x))

    def shell_of(p, q, top, low):
        height = simplify(sub(top, low))
        return f"A shell has the radius {_say(radius)} and the height {_say(height)}. Cut it open and roll it out: 2pi times the radius, times the height.", simplify(mul(TWO, PI, radius, height))
    out, steps = _add_up(x, pieces, given, shell_of, "shells")
    return out, steps, "", None


# --- lengths and surfaces ---------------------------------------------------------

def _root(e: Expr) -> Expr:
    """The square root of a sum of squares, without the root where a square is under it."""
    e = simplify(e)
    for t in terms_of(e) if len(terms_of(e)) == 2 else ():  # a - a*cos(u) is 2a*sin(u/2)^2
        c, wave = split_coef(t)
        rest = simplify(sub(e, t))
        if wave.kind == "f" and wave.name == "cos" and is_num(rest) and rest.args[0] == abs(c):
            half = div(wave.args[0], TWO)
            return simplify(mul(power(num(2 * abs(c)), HALF), fn("abs", fn("sin" if c < 0 else "cos", half))))
        if wave.kind == "^" and wave.args[0].kind == "f" and wave.args[0].name == "sinh" and wave.args[1].key == "2" and rest.key == num(c).key and c > 0:
            return mul(power(rest, HALF), fn("cosh", wave.args[0].args[0]))  # 1 + sinh(u)^2 is cosh(u)^2
    top, low = as_fraction(together(e))
    if is_num(top) and top.args[0] < 0:  # -1/(x^2 - 1) is 1/(1 - x^2)
        top, low = neg(top), neg(low)
    return simplify(div(power(factor(top), HALF), power(factor(low), HALF)))


def _speed_steps(x: str, slopes: list[tuple[str, Expr]], inside: Expr, root: Expr) -> list:
    steps = [("Take the derivative." if len(slopes) == 1 else "Take both derivatives.", ("seq", *(("rel", "=", ("sym", n), tree_of(d)) for n, d in slopes)) if len(slopes) > 1 else tree_of(slopes[0][1]))]
    words = f"A tiny piece of the curve is the long side of a right triangle, sqrt(1 + (y')^2)*d{x} long." if len(slopes) == 1 else f"A tiny piece of the curve is the long side of a right triangle, sqrt((x')^2 + (y')^2)*d{x} long."
    plain = power(inside, HALF)
    steps.append((words, tree_of(plain)))
    if root.key != plain.key:
        steps.append(("Simplify it.", tree_of(root)))
    return steps


def _measured(e: Expr, x: str, a: Expr, b: Expr, steps: list, words: str) -> tuple:
    value, more = _worked_out(e, x, a, b)
    steps.append((words, ("rel", "=", _integral(e, x, a, b), _tree(value))))
    steps += more[:-1]
    steps.append(("So the integral is:", _tree(value)))
    return value, steps, "" if isinstance(value, Expr) else "SparkQuill has no exact formula for this integral, so this is a decimal.", None


def arc_length(*args: Expr) -> tuple:
    """How long a curve is: ``y = f(x)`` between two ends, or ``x(t), y(t)``."""
    if len(args) == 3:
        f, a, b = args
        a, b = _ends(a, b, "arclength(x^(3/2), 0, 4)")
        x = _letter(f)
        d = simplify(diff(f, x))
        inside = simplify(add(ONE, power(d, TWO)))
        slopes = [("y'", d)]
    else:
        f, g, a, b = args
        a, b = _ends(a, b, "arclength(cos(t), sin(t), 0, pi)")
        x = _letter(f, g)
        slopes = [(n, simplify(diff(e, x))) for n, e in (("x'", f), ("y'", g))]
        inside = simplify(add(*(power(d, TWO) for _, d in slopes)))
    root = _root(inside)
    return _measured(root, x, a, b, _speed_steps(x, slopes, inside, root), f"Add up the pieces from {_say(a)} to {_say(b)}.")


def surface(f: Expr, a: Expr, b: Expr) -> tuple:
    """The outside of the solid that a curve sweeps out when it spins around the x-axis."""
    a, b = _ends(a, b, "surface(sqrt(x), 0, 2)")
    x = _letter(f)
    if _middle(x, a, b, f)[0] < 0:
        f = simplify(neg(f))
    if _least(f, x, a, b) < -1e-12:
        raise MathDomainError("The curve crosses the x-axis between the ends.", hint="Take the part on each side alone, and add the two surfaces.")
    d = simplify(diff(f, x))
    inside = simplify(add(ONE, power(d, TWO)))
    root = _root(inside)
    ring = _root(simplify(mul(power(f, TWO), inside)))  # sqrt(x)*sqrt(1 + 1/(4x)) is sqrt(x + 1/4)
    e = simplify(mul(TWO, PI, ring if len(ring.key) <= len(simplify(mul(f, root)).key) else mul(f, root)))
    steps = _speed_steps(x, [("y'", d)], inside, root)
    steps.append((f"It sweeps out a ring with the radius {_say(f)}. Multiply by 2pi times the radius.", tree_of(e)))
    return _measured(e, x, a, b, steps, f"Add up the rings from {_say(a)} to {_say(b)}.")


def balance_point(*args: Expr) -> tuple:
    """Where a flat shape of even thickness balances on a fingertip."""
    x, pieces, _ = _pieces(list(args), "centroid(x^2, 0, 2)")
    area, side, up = [], [], []
    for p, q, top, low in pieces:
        height = simplify(sub(top, low))
        area.append(it.part_between(height, x, p, q))
        side.append(it.part_between(simplify(mul(sym(x), height)), x, p, q))
        up.append(it.part_between(simplify(div(sub(power(top, TWO), power(low, TWO)), TWO)), x, p, q))
    whole, m, n = (it.total_of(v) for v in (area, side, up))
    share = lambda v: simplify(div(v, whole)) if isinstance(v, Expr) and isinstance(whole, Expr) else _size(v) / _size(whole)  # noqa: E731
    out = ("group", "(", ")", _tree(share(m)), _tree(share(n)))
    return out, [("The area comes from upper minus lower:", _tree(whole)),
                 (f"Give every strip its distance from the y-axis, {x}, as a weight:", _tree(m)),
                 ("The middle of a strip is at (upper + lower)/2. With that as the weight you get half of upper^2 - lower^2:", _tree(n)),
                 ("Divide both by the area.", out)], "", None


def polar_area(r: Expr, a: Expr, b: Expr) -> tuple:
    """The area that a curve in polar coordinates sweeps over, seen from the origin."""
    a, b = _ends(a, b, "polararea(1 + cos(t), 0, 2pi)")
    x = pick_letter(r) if letters(r) else "t"
    _letter(r)
    e = simplify(div(power(r, TWO), TWO))
    return _measured(e, x, a, b, [(f"A thin slice is a triangle with the long sides r = {_say(r)} and a tiny arc, r*d{x}. So its area is r^2/2, times d{x}:", tree_of(e))],
                     f"Add up the slices from {_say(a)} to {_say(b)}.")


__all__ = ["arc_length", "balance_point", "polar_area", "shells", "simpson", "surface", "trapezoids", "volume"]
