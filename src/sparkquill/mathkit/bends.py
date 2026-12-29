"""Curves through points: polynomials, broken lines, splines and Bézier curves, and how far they are from the truth.

Mirrors ``web/assets/js/core/math/bends.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
The points have fractions as their numbers, so nothing is rounded. Only values of functions are, to about 40 digits.
"""
from __future__ import annotations

from fractions import Fraction as Q

from ..errors import MathDomainError, MathLimitError, MathShapeError
from . import precise as pr
from .algebra import number_tree, poly_expr
from .expr import Expr, letters, num, tree_of
from .rounding import _figures, _short
from .syntax import parse, to_text

MOST_POINTS = 12
MOST_PLACES = 20
GRID = 200    # places where the largest error is looked for
KEPT = 40
EXAMPLE = "[0, 1], [1, 3], [2, 2]"


def _number(e) -> Q:
    if not isinstance(e, Expr) or e.kind != "n":
        raise MathDomainError("This needs numbers such as 2, -0.5 or 3/4.")
    return e.args[0]


def _pairs(points: list, least: int) -> list[tuple[Q, Q]]:
    if not least <= len(points) <= MOST_POINTS or any(not isinstance(p, list) or len(p) != 2 for p in points):
        raise MathShapeError(f"This needs {least} to {MOST_POINTS} points with two numbers each.", hint=f"An example: {EXAMPLE}.")
    found = [(_number(p[0]), _number(p[1])) for p in points]
    if len({x for x, _ in found}) < len(found):
        raise MathDomainError("Two of the points have the same x, and a function has only one value there.")
    return found


def _say(v: Q) -> str:
    return to_text(tree_of(num(v)))


def _held(v: Q) -> str:
    text = _say(v)
    return f"({text})" if v < 0 or v.denominator > 1 else text


def _show(v: Q) -> str:
    return _short(v, 10)


def _small(v: Q) -> str:
    return _short(v, 3)


# --- polynomials, as lists of their numbers from the constant on ------------------------------

def _plus(a: list[Q], b: list[Q]) -> list[Q]:
    n = max(len(a), len(b))
    return [(a[k] if k < len(a) else Q(0)) + (b[k] if k < len(b) else Q(0)) for k in range(n)]


def _times(a: list[Q], b: list[Q]) -> list[Q]:
    out = [Q(0)] * (len(a) + len(b) - 1)
    for i, p in enumerate(a):
        for j, q in enumerate(b):
            out[i + j] += p * q
    return out


def _at(p: list[Q], x: Q) -> Q:
    out = Q(0)
    for c in reversed(p):
        out = out * x + c
    return out


def _curve(p: list[Q], x: str = "x"):
    """The polynomial as a tree."""
    while len(p) > 1 and not p[-1]:
        p = p[:-1]
    return tree_of(poly_expr(p, x))


def _away_from(x: Q) -> str:
    """The factor that is 0 at x."""
    return "x" if not x else f"(x {'+' if x < 0 else '-'} {_say(abs(x))})"


def _differences(points: list) -> list[list[Q]]:
    """The columns of the table of divided differences."""
    xs, columns = [x for x, _ in points], [[y for _, y in points]]
    for k in range(1, len(points)):
        last = columns[-1]
        columns.append([(last[i + 1] - last[i]) / (xs[i + k] - xs[i]) for i in range(len(last) - 1)])
    return columns


def _through(points: list) -> list[Q]:
    """The polynomial through all the points."""
    out, factor = [Q(0)], [Q(1)]
    for (x, _), column in zip(points, _differences(points)):
        out = _plus(out, _times([column[0]], factor))
        factor = _times(factor, [-x, Q(1)])
    return out


# --- one polynomial through all the points ------------------------------------------------------

def between(p, q, x) -> tuple:
    """A straight line between two points."""
    (a, u), (b, v) = _pairs([p, q], 2)
    at = _number(x)
    part = (at - a) / (b - a)
    steps = [(f"From {_say(a)} to {_say(b)}, how far along is {_say(at)}? That's {_say(part)} of the way.", None), (f"Go just as far from {_say(u)} to {_say(v)}.", None)]
    note = "" if 0 <= part <= 1 else "That's outside of the two points, so it's a forecast and not a value in between."
    return num(u + (v - u) * part), steps, note, None


def turns(points: list) -> tuple:
    """Lagrange's way: each point gets a polynomial that is 1 there and 0 at all the others."""
    ps = _pairs(points, 2)
    rows, out = [], [Q(0)]
    for i, (x, y) in enumerate(ps):
        others = [a for k, (a, _) in enumerate(ps) if k != i]
        below, block = Q(1), [Q(1)]
        for a in others:
            below *= x - a
            block = _times(block, [-a, Q(1)])
        rows.append([_say(x), "".join(map(_away_from, others)), _say(below), _say(y)])
        out = _plus(out, _times([y / below], block))
    steps = [("Each point gets a polynomial of its own. It's 0 at all the other places, and after the division, it's 1 at its own.", None), ("Multiply each one by its y, and add them all up.", None)]
    return _curve(out), steps, "", {"head": ["Place", "0 at the others", "Divide by", "Times"], "rows": rows}


def _sum_of(terms: list) -> str:
    """A sum of numbers with factors behind them, as text."""
    out = ""
    for c, factor in terms:
        if c:
            size = "" if abs(c) == 1 and factor else _held(abs(c))
            out += (f" {'-' if c < 0 else '+'} " if out else "-" if c < 0 else "") + size + factor
    return out or "0"


def divided(points: list) -> tuple:
    """Newton's way: a table of differences, and one more term for each point."""
    ps = _pairs(points, 2)
    columns = _differences(ps)
    rows = [[_say(x), *(_say(column[i]) if i < len(column) else "" for column in columns)] for i, (x, _) in enumerate(ps)]
    factors = ["".join(_away_from(x) for x, _ in ps[:k]) for k in range(len(ps))]
    steps = [("Each number is the difference of two neighbors in the column before, divided by the distance of the places that they reach from and to.", None),
             ("The first row has the numbers for the polynomial. Each new point adds one term:", parse(_sum_of([(column[0], factor) for column, factor in zip(columns, factors)])))]
    return _curve(_through(ps)), steps, "", {"head": ["x", "y", *(f"Step {k}" for k in range(1, len(ps)))], "rows": rows}


def neville(x, points: list) -> tuple:
    """The value of the polynomial at one place, without the polynomial."""
    ps, at = _pairs(points, 2), _number(x)
    columns = [[y for _, y in ps]]
    for k in range(1, len(ps)):
        last = columns[-1]
        columns.append([((at - ps[i][0]) * last[i + 1] - (at - ps[i + k][0]) * last[i]) / (ps[i + k][0] - ps[i][0]) for i in range(len(last) - 1)])
    rows = [[_say(a), *(_say(column[i]) if i < len(column) else "" for column in columns)] for i, (a, _) in enumerate(ps)]
    steps = [(f"Two neighbors in a column are the values at {_say(at)} of two polynomials. A line between them gives the value of the one through all their points.", None)]
    change = abs(columns[-1][0] - columns[-2][0])
    note = f"The last point changed the value by {_small(change)}. That's a first idea of how good it is."
    if not min(a for a, _ in ps) <= at <= max(a for a, _ in ps):
        note += " But this place is outside of the points, and there, the curve can run off anywhere."
    return num(columns[-1][0]), steps, note, {"head": ["x", "y", *(f"{k + 1} points" for k in range(1, len(ps)))], "rows": rows}


# --- how far from the truth ----------------------------------------------------------------------

def _rule(e: Expr):
    names = letters(e)
    if len(names) != 1:
        raise MathDomainError("This needs a function with one letter.", hint="An example: 1/(1 + x^2).")
    return names[0], lambda v: pr.nearest(pr.fine(e, {names[0]: v}), KEPT)


def _value(e: Expr) -> Q:
    if letters(e):
        raise MathDomainError("This needs numbers, not letters.")
    return pr.nearest(pr.fine(e), KEPT)


def how_off(e: Expr, places: list[Expr], where: Expr) -> tuple:
    """The error of the polynomial through some points of a function."""
    x, f = _rule(e)
    xs, at = [_value(v) for v in places], _value(where)
    if not 1 <= len(xs) <= MOST_PLACES or len(set(xs)) < len(xs):
        raise MathShapeError(f"This needs 1 to {MOST_PLACES} different places.", hint="An example: howoff(sin(x), [0, 1, 2], 1.5).")
    points = [(v, f(v)) for v in xs]
    said, true = _newton_at(points, at), f(at)
    product = Q(1)
    for v in xs:
        product *= at - v
    steps = [(f"The polynomial goes through {'one point' if len(xs) == 1 else f'{len(xs)} points'} of the curve. At {x} = {_show(at)}, it says {_show(said)}. The true value is {_show(true)}.", None),
             (f"The product of the distances to the places is {_small(product)}. The error is this product, times a derivative of order {len(xs)}, divided by {len(xs)}!.", None)]
    return _tree_of_decimal(abs(true - said), 6), steps, "", {"head": [x, "Value"], "rows": [[_show(v), _show(y)] for v, y in points]}


def _tree_of_decimal(v: Q, figures: int):
    return number_tree(_figures(v, figures))


def _newton_at(points: list, x: Q) -> Q:
    return _tops_at([x for x, _ in points], _tops(points), x)


def _tops(points: list) -> list[Q]:
    """The first number of each column of differences, rounded a little so that they don't get longer and longer."""
    xs, column, out = [x for x, _ in points], [y for _, y in points], []
    for k in range(1, len(points) + 1):
        out.append(column[0])
        column = [pr.nearest((column[i + 1] - column[i]) / (xs[i + k] - xs[i]), KEPT + 10) for i in range(len(column) - 1)]
    return out


def _tops_at(xs: list[Q], tops: list[Q], x: Q) -> Q:
    out = Q(0)
    for a, c in zip(reversed(xs), reversed(tops)):
        out = pr.nearest(out * (x - a) + c, KEPT + 10)
    return out


def _span(low: Expr, high: Expr) -> tuple[Q, Q]:
    a, b = _value(low), _value(high)
    if a >= b:
        raise MathDomainError("The first end has to be smaller than the second one.")
    return a, b


def _edge_places(n: int, a: Q, b: Q) -> list[Q]:
    turn = pr.pi() / (2 * n)
    return [pr.nearest((a + b) / 2 - (b - a) / 2 * pr.cos(turn * (2 * k + 1)), KEPT) for k in range(n)]


def chebyshev(n: int, low: Expr, high: Expr) -> tuple:
    """The best places for the points of a polynomial: close together at the edges."""
    a, b = _span(low, high)
    if not 1 <= n <= MOST_PLACES:
        raise MathLimitError(f"The number has to be from 1 to {MOST_PLACES}.")
    xs = [Q(0) if abs(x) < pr.ten(-30) else x for x in _edge_places(n, a, b)]
    steps = [(f"Cut a half circle into {n} equal {'arc' if n == 1 else 'arcs'}, and look at the middle of each one from above.", None), (f"Then stretch it to the range from {_show(a)} to {_show(b)}.", None)]
    return ("group", "(", ")", *(_tree_of_decimal(x, 10) for x in xs)) if n > 1 else _tree_of_decimal(xs[0], 10), steps, "They're close together at both ends, where a polynomial likes to swing.", {"head": ["Point", "x"], "rows": [[str(k + 1), _show(x)] for k, x in enumerate(xs)]}


def _pieces(points: list, slopes: list[Q]):
    """The value on a curve of cubic pieces with these slopes at its points."""
    def at(x: Q) -> Q:
        k = next((i for i in range(1, len(points) - 1) if x < points[i][0]), len(points) - 1)
        (a, u), (b, v) = points[k - 1], points[k]
        h = b - a
        t = (x - a) / h
        s = 1 - t
        return pr.nearest(s * s * (1 + 2 * t) * u + t * t * (1 + 2 * s) * v + h * s * t * (s * slopes[k - 1] - t * slopes[k]), KEPT + 10)
    return at


def _broken(points: list):
    def at(x: Q) -> Q:
        k = next((i for i in range(1, len(points) - 1) if x < points[i][0]), len(points) - 1)
        (a, u), (b, v) = points[k - 1], points[k]
        return u + (v - u) * (x - a) / (b - a)
    return at


WAYS = ("even points", "points at the edges", "broken line", "spline")


def how_close(e: Expr, low: Expr, high: Expr, n: int) -> tuple:
    """Four curves through n points of a function, and the largest error of each one."""
    _, f = _rule(e)
    a, b = _span(low, high)
    if not 2 <= n <= MOST_PLACES:
        raise MathLimitError(f"The number of points has to be from 2 to {MOST_PLACES}.")
    evenly = [(x, f(x)) for x in (a + (b - a) * k / (n - 1) for k in range(n))]
    edges = [(x, f(x)) for x in _edge_places(n, a, b)]
    one, two = _tops(evenly), _tops(edges)
    ways = [lambda x: _tops_at([p for p, _ in evenly], one, x), lambda x: _tops_at([p for p, _ in edges], two, x), _broken(evenly), _pieces(evenly, _slopes(evenly, None, None, KEPT + 10))]
    worst = [(Q(0), a)] * 4
    for k in range(GRID + 1):
        x = a + (b - a) * k / GRID
        true = f(x)
        for i, way in enumerate(ways):
            gap = abs(way(x) - true)
            if gap > worst[i][0]:
                worst[i] = (gap, x)
    tiny = pr.ten(-30)
    errors = [Q(0) if gap < tiny else gap for gap, _ in worst]
    rows = [[way, "0" if not gap else _small(gap), "" if not gap else _short(at, 4)] for way, gap, (_, at) in zip(WAYS, errors, worst)]
    steps = [(f"Take {n} points of the curve. Draw a polynomial through even points and one through points that are closer together at the edges. Then join the even points with straight lines and with a spline.", None), (f"Compare each curve with the function at {GRID + 1} places, and keep the largest error.", None)]
    best = min(range(4), key=lambda i: errors[i])
    return ("word", WAYS[best]), steps, "That's the one with the smallest error here.", {"head": ["Curve", "Largest error", "Near x"], "rows": rows}


# --- in pieces -------------------------------------------------------------------------------------

def _shifted_cubic(a: Q, u: Q, m: Q, b: Q, v: Q, w: Q) -> list[Q]:
    """The numbers of the cubic from (a, u) with the slope m to (b, v) with the slope w, in powers of x - a."""
    h, d = b - a, (v - u) / (b - a)
    return [u, m, (3 * d - 2 * m - w) / h, (m + w - 2 * d) / h ** 2]


def _cubic(a: Q, u: Q, m: Q, b: Q, v: Q, w: Q) -> list[Q]:
    out = [Q(0)]
    for c in reversed(_shifted_cubic(a, u, m, b, v, w)):
        out = _plus([c], _times([-a, Q(1)], out))
    return out


def hermite(p, m, q, w) -> tuple:
    """The cubic through two points with two given slopes."""
    (a, u), (b, v) = _pairs([p, q], 2)
    one, two = _number(m), _number(w)
    if a > b:
        raise MathDomainError("The first point has to be on the left of the second one.")
    base = _away_from(a)
    shifted = _sum_of(list(zip(_shifted_cubic(a, u, one, b, v, two), ("", base, f"{base}^2", f"{base}^3"))))
    steps = [(f"The straight way from point to point has the slope {_say((v - u) / (b - a))}.", None),
             (f"The curve starts with the slope {_say(one)} and ends with {_say(two)}. With h = {_say(b - a)}, that gives", parse(shifted))]
    return _curve(_cubic(a, u, one, b, v, two)), steps, "", None


def _slopes(points: list, first, last, figures: int | None = None) -> list[Q]:
    """The slopes at the points for which a curve of cubics has no jump in its bending. Without slopes for its ends, it doesn't bend there."""
    keep = (lambda v: v) if figures is None else lambda v: pr.nearest(v, figures)
    n = len(points)
    hs = [points[k + 1][0] - points[k][0] for k in range(n - 1)]
    ds = [(points[k + 1][1] - points[k][1]) / hs[k] for k in range(n - 1)]
    rows = [(Q(0), Q(2), Q(1), 3 * ds[0]) if first is None else (Q(0), Q(1), Q(0), first)]
    rows += [(hs[k], 2 * (hs[k - 1] + hs[k]), hs[k - 1], 3 * (hs[k] * ds[k - 1] + hs[k - 1] * ds[k])) for k in range(1, n - 1)]
    rows.append((Q(1), Q(2), Q(0), 3 * ds[-1]) if last is None else (Q(0), Q(1), Q(0), last))
    over, right = [], []
    for k, (low, mid, high, r) in enumerate(rows):
        below = mid - low * over[-1] if k else mid
        over.append(keep(high / below))
        right.append(keep((r - low * right[-1]) / below if k else r / below))
    out = [right[-1]]
    for k in range(n - 2, -1, -1):
        out.append(keep(right[k] - over[k] * out[-1]))
    return out[::-1]


def _in_order(points: list, least: int = 2) -> list:
    return sorted(_pairs(points, least))


def spline(points: list, first=None, last=None) -> tuple:
    """Cubic pieces that fit together so well that nobody sees where they meet."""
    ps = _in_order(points)
    ends = [None if v is None else _number(v) for v in (first, last)]
    slopes = _slopes(ps, *ends)
    curves = [_curve(_cubic(a, u, m, b, v, w)) for ((a, u), m), ((b, v), w) in zip(zip(ps, slopes), list(zip(ps, slopes))[1:])]
    natural = first is None
    steps = [("Each piece is a cubic. At every point inside, two pieces have the same slope and the same second derivative.", None),
             ("At both ends, the second derivative is 0: the curve runs out straight." if natural else f"At the ends, the slopes are {_say(ends[0])} and {_say(ends[1])}.", None),
             (f"That's a linear system for the slopes at the points: {', '.join(map(_say, slopes))}", None)]
    rows = [[f"{_say(a)} to {_say(b)}", to_text(c)] for (a, _), (b, _), c in zip(ps, ps[1:], curves)]
    return ("group", "(", ")", *curves) if len(curves) > 1 else curves[0], steps, "One formula for each piece." if len(curves) > 1 else "", {"head": ["x", "Formula"], "rows": rows}


def spline_at(x, points: list) -> tuple:
    """The height of the natural spline at one place."""
    ps, at = _in_order(points), _number(x)
    if not ps[0][0] <= at <= ps[-1][0]:
        raise MathDomainError(f"A spline only knows the way from {_say(ps[0][0])} to {_say(ps[-1][0])}.")
    slopes = _slopes(ps, None, None)
    k = next((i for i in range(1, len(ps) - 1) if at < ps[i][0]), len(ps) - 1)
    (a, u), (b, v) = ps[k - 1], ps[k]
    piece = _cubic(a, u, slopes[k - 1], b, v, slopes[k])
    return num(_at(piece, at)), [(f"{_say(at)} is in the piece from {_say(a)} to {_say(b)}:", _curve(piece)), ("Put it in.", None)], "", None


# --- curves that are pulled ------------------------------------------------------------------------

def _controls(points: list, most: int = 6) -> list[list[Q]]:
    size = len(points[0]) if points and isinstance(points[0], list) else 0
    if not 2 <= len(points) <= most or size not in (2, 3) or any(not isinstance(p, list) or len(p) != size for p in points):
        raise MathShapeError(f"This needs 2 to {most} points with two or three numbers each.", hint="An example: bezier([0, 0], [1, 2], [3, 0]).")
    return [[_number(v) for v in p] for p in points]


def _spot(p: list[Q]) -> str:
    return f"({', '.join(map(_say, p))})"


def bezier(points: list) -> tuple:
    """The formulas of a Bézier curve."""
    ps = _controls(points)
    levels = [[[[v] for v in p] for p in ps]]
    for _ in range(len(ps) - 1):
        last = levels[-1]
        levels.append([[_plus(_times([Q(1), Q(-1)], p), _times([Q(0), Q(1)], q)) for p, q in zip(one, two)] for one, two in zip(last, last[1:])])
    n = len(ps) - 1
    choose, row = 1, []
    for k in range(n + 1):
        row.append(choose)
        choose = choose * (n - k) // (k + 1)
    weights = ", ".join((f"{c}" if c > 1 else "") + ("" if k == n else "(1 - t)" if n - k == 1 else f"(1 - t)^{n - k}") + ("" if not k else "t" if k == 1 else f"t^{k}") for k, c in enumerate(row))
    steps = [(f"Each point pulls with a weight that changes from t = 0 to t = 1: {weights}", None), ("Multiply each point by its weight, and add them up.", None)]
    note = f"It starts at {_spot(ps[0])} and ends at {_spot(ps[-1])}." + (" The points in between only pull." if n > 1 else "")
    return ("group", "(", ")", *(_curve(c, "t") for c in levels[-1][0])), steps, note, None


def bezier_at(t, points: list) -> tuple:
    """De Casteljau's way: line after line until there's only one point left."""
    ps, at = _controls(points), _number(t)
    rows, level = [["0", " ".join(map(_spot, ps))]], ps
    left, right = [ps[0]], [ps[-1]]
    while len(level) > 1:
        level = [[(1 - at) * p + at * q for p, q in zip(one, two)] for one, two in zip(level, level[1:])]
        rows.append([str(len(rows)), " ".join(map(_spot, level))])
        left.append(level[0])
        right.append(level[-1])
    steps = [(f"On each line from one point to the next, go {_say(at)} of the way. Do the same with the new points, until there's only one.", None),
             (f"The curve can be cut here. The first part has the points {' '.join(map(_spot, left))}, and the second one {' '.join(map(_spot, reversed(right)))}.", None)]
    return ("group", "(", ")", *(tree_of(num(v)) for v in level[0])), steps, "" if 0 <= at <= 1 else "The curve itself only goes from t = 0 to t = 1.", {"head": ["Round", "Points"], "rows": rows}


# --- which degree ----------------------------------------------------------------------------------

def _fit(points: list, degree: int) -> list[Q]:
    """The polynomial with the smallest squares of the gaps."""
    size = degree + 1
    sums = [sum((x ** k for x, _ in points), Q(0)) for k in range(2 * degree + 1)]
    m = [[*(sums[i + j] for j in range(size)), sum((y * x ** i for x, y in points), Q(0))] for i in range(size)]
    for i in range(size):
        p = next(r for r in range(i, size) if m[r][i])
        m[i], m[p] = m[p], m[i]
        m[i] = [v / m[i][i] for v in m[i]]
        for r in range(size):
            if r != i and m[r][i]:
                m[r] = [v - m[r][i] * w for v, w in zip(m[r], m[i])]
    return [row[-1] for row in m]


def leave_out(points: list) -> tuple:
    """Which degree guesses best what it hasn't seen."""
    ps = _pairs(points, 4)
    rows, scores = [], []
    for degree in range(min(len(ps) - 2, 5) + 1):
        whole = _fit(ps, degree)
        gaps = sum(((_at(whole, x) - y) ** 2 for x, y in ps), Q(0))
        hidden = Q(0)
        for k, (x, y) in enumerate(ps):
            hidden += (_at(_fit(ps[:k] + ps[k + 1:], degree), x) - y) ** 2
        scores.append(hidden)
        rows.append([str(degree), _short(gaps, 4), _short(hidden, 4)])
    best = min(range(len(scores)), key=lambda k: scores[k])
    steps = [("Hide one point, fit a polynomial to all the others, and look how far it is from the hidden one. Do that for each point, and add up the squares.", None)]
    note = "A higher degree always gets closer to the points that it knows. What counts is how close it gets to the ones that it doesn't know."
    return num(best), steps, note, {"head": ["Degree", "Squares, all points known", "Squares, point hidden"], "rows": rows}
