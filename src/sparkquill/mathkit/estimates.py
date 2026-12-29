"""Slopes and areas from numbers: differences, better and better mixes, Gauss's places, and darts.

Mirrors ``web/assets/js/core/math/estimates.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
Tables of points stay fractions. Values of functions have about 40 digits, and only the darts use the computer's own numbers.
"""
from __future__ import annotations

import math
from fractions import Fraction as Q
from functools import lru_cache

from ..errors import MathConvergenceError, MathDomainError, MathLimitError, MathShapeError
from . import precise as pr
from .algebra import number_tree
from .bends import _number, _pairs, _say
from .calculus import diff
from .expr import Expr, compile_real, evalf, letters, num, tree_of
from .rounding import _figures, _short

KEPT = 40
TINY = pr.ten(-18)
MOST_PIECES = 200
MOST_ROWS = 60
MOST_DARTS = 20000


def _show(v: Q) -> str:
    return "0" if abs(v) < TINY else _short(v, 10)


def _small(v: Q) -> str:
    return "0" if abs(v) < TINY else _short(v, 3)


def _tree(v: Q, figures: int = 12):
    return number_tree("0" if abs(v) < TINY else _figures(v, figures))


def _value(e: Expr) -> Q:
    if letters(e):
        raise MathDomainError("This needs numbers, not letters.")
    return pr.nearest(pr.fine(e), KEPT)


def _rule(e: Expr, constant: bool = False):
    names = letters(e)
    if len(names) > 1 or not names and not constant:
        raise MathDomainError("This needs a function with one letter.", hint="An example: e^(-x^2).")
    x = names[0] if names else "x"
    return x, lambda v: pr.nearest(pr.fine(e, {x: v}), KEPT)


def _ends(low: Expr, high: Expr) -> tuple[Q, Q]:
    a, b = _value(low), _value(high)
    if a >= b:
        raise MathDomainError("The first end has to be smaller than the second one.")
    return a, b


def _count(n: int, least: int, most: int, words: str) -> int:
    if not least <= n <= most:
        raise MathLimitError(f"The number of {words} has to be from {least} to {most}.")
    return n


def _group(trees: list):
    return ("group", "(", ")", *trees)


# --- slopes ----------------------------------------------------------------------------------

def both_sides(e: Expr, at: Expr, step: Expr) -> tuple:
    """The slope from the step ahead, from the step back, and from both."""
    x, f = _rule(e)
    p, h = _value(at), _value(step)
    if h <= 0:
        raise MathDomainError("The step has to be larger than 0.")
    before, here, after = f(p - h), f(p), f(p + h)
    true = pr.nearest(pr.fine(diff(e, x), {x: p}), KEPT)
    ways = [("one step ahead", (after - here) / h), ("one step back", (here - before) / h), ("both sides", (after - before) / (2 * h))]
    steps = [(f"The values at {_show(p - h)}, {_show(p)} and {_show(p + h)} are {_show(before)}, {_show(here)} and {_show(after)}.", None),
             ("For both sides, subtract the first value from the last one, and divide by two steps.", None)]
    return _tree(ways[2][1]), steps, f"The true slope is {_show(true)}.", {"head": ["Way", "Slope", "Error"], "rows": [[way, _show(v), _small(abs(v - true))] for way, v in ways]}


def bend_at(e: Expr, at: Expr, step: Expr) -> tuple:
    """The second derivative from three values."""
    x, f = _rule(e)
    p, h = _value(at), _value(step)
    if h <= 0:
        raise MathDomainError("The step has to be larger than 0.")
    ys = [f(p - h), f(p), f(p + h)]
    said = (ys[0] - 2 * ys[1] + ys[2]) / (h * h)
    true = pr.nearest(pr.fine(diff(diff(e, x), x), {x: p}), KEPT)
    steps = [("Add the two outer values, and take away the one in the middle twice.", None), (f"Divide by the square of the step, {_show(h * h)}.", None)]
    rows = [[_show(p + k * h), _show(y), w] for k, y, w in zip((-1, 0, 1), ys, ("1", "-2", "1"))]
    return _tree(said), steps, f"The true second derivative is {_show(true)}, so this is off by {_small(abs(said - true))}.", {"head": [x, "Value", "Counts"], "rows": rows}


def _solve(rows: list[list[Q]]) -> list[Q]:
    n = len(rows)
    for i in range(n):
        p = next(r for r in range(i, n) if rows[r][i])
        rows[i], rows[p] = rows[p], rows[i]
        rows[i] = [v / rows[i][i] for v in rows[i]]
        for r in range(n):
            if r != i and rows[r][i]:
                rows[r] = [v - rows[r][i] * w for v, w in zip(rows[r], rows[i])]
    return [r[n] for r in rows]


def stencil(places: list, order: int) -> tuple:
    """How much each neighbor counts in a formula for a derivative."""
    ps = [_number(p) for p in places]
    n = len(ps)
    if not 2 <= n <= 9 or len(set(ps)) < n:
        raise MathShapeError("This needs 2 to 9 different places, counted in steps.", hint="An example: stencil([-1, 0, 1], 2).")
    if not 1 <= order < n:
        raise MathDomainError(f"With {n} places, the derivative can have the order 1 to {n - 1}.")
    weights = _solve([[p ** k for p in ps] + [Q(math.factorial(order) if k == order else 0)] for k in range(n)])
    free = next(k for k in range(n, 3 * n) if sum(w * p ** k for w, p in zip(weights, ps)))
    power = "h" if order == 1 else f"h^{order}"
    steps = [(f"The formula has to be right for the powers 1, x and so on, up to x^{n - 1}. That's a linear system for the {n} numbers." if n > 2 else "The formula has to be right for 1 and for x. That's a linear system for the 2 numbers.", None),
             (f"Multiply each value by its number, add them up, and divide by {power}.", None)]
    return _group([tree_of(num(w)) for w in weights]), steps, f"The error shrinks like {'h' if free - order == 1 else f'h^{free - order}'}.", {"head": ["Place", "Counts"], "rows": [[_say(p), _say(w)] for p, w in zip(ps, weights)]}


def table_slope(points: list) -> tuple:
    """The slope at each point of a table, from the parabola through it and its neighbors."""
    ps = sorted(_pairs(points, 3))
    rows, slopes = [], []
    for k, (x, y) in enumerate(ps):
        i = min(max(k - 1, 0), len(ps) - 3)
        (a, u), (b, v), (c, w) = ps[i:i + 3]
        one, two = (v - u) / (b - a), (w - v) / (c - b)
        slopes.append(one + (two - one) / (c - a) * (2 * x - a - b))
        rows.append([_say(x), _say(y), _say(slopes[-1]), "both sides" if i == k - 1 else "one side"])
    steps = [("Draw a parabola through each point and its two neighbors, and take its slope at the point.", None), ("The first and the last point only have neighbors on one side. There, the parabola goes through the three points at the edge.", None)]
    return _group([tree_of(num(s)) for s in slopes]), steps, "", {"head": ["x", "y", "Slope", "From"], "rows": rows}


def best_step(noise: Expr, size: Expr) -> tuple:
    """The step for a slope from both sides, if every value can be wrong a little."""
    off, bend = _value(noise), _value(size)
    if off <= 0 or bend <= 0:
        raise MathDomainError("Both numbers have to be larger than 0.")
    h = pr.nearest(pr.root(3 * off / bend, 3), KEPT)
    steps = [(f"If each value is wrong by at most {_show(off)}, the slope can be wrong by {_show(off)}/h. A small step makes that large.", None),
             (f"The method itself is off by at most {_show(bend)}*h^2/6. A large step makes that large.", None),
             ("The sum is smallest where the slopes of both parts cancel: at the third root of 3 times the noise, divided by the third derivative.", None)]
    return _tree(h, 6), steps, f"Even then, the slope can be off by {_small(3 * off / (2 * h))}.", None


def richardson(values: list, order: int) -> tuple:
    """Values for a step, half of it, a quarter of it and so on, mixed so that the largest error cancels."""
    vs = [_value(v) for v in values]
    if not 2 <= len(vs) <= 10:
        raise MathShapeError("This needs 2 to 10 values: one for a step, one for half of it, and so on.", hint="An example: richardson([0.743, 0.7459], 2).")
    _count(order, 1, 12, "the order")
    columns, p, steps = [vs], order, []
    while len(columns[-1]) > 1:
        last = columns[-1]
        columns.append([(2 ** p * b - a) / (2 ** p - 1) for a, b in zip(last, last[1:])])
        steps.append((f"The error shrinks like h^{p}, so half a step leaves 1/{2 ** p} of it. Take {2 ** p} times the better value, minus the other one, and divide by {2 ** p - 1}." if p > 1 else "The error shrinks like h, so half a step leaves 1/2 of it. Take the better value twice, minus the other one.", None))
        p += 2 if order % 2 == 0 else 1
    rows = [["h" if not k else f"h/{2 ** k}", *(_show(c[k - i]) if k >= i else "" for i, c in enumerate(columns))] for k in range(len(vs))]
    return _tree(columns[-1][0]), steps, "", {"head": ["Step", "Value", *(f"Mix {k}" for k in range(1, len(vs)))], "rows": rows}


# --- areas -----------------------------------------------------------------------------------

@lru_cache(maxsize=4)
def _bell(level: int) -> tuple:
    """Places between -1 and 1, crowded at both ends: which end is near, how far it is, and how much the place counts. Each level has the places between the old ones."""
    out, half, parts = [], pr.pi() / 2, 8 * 2 ** level
    for k in range(-29 * 2 ** level, 29 * 2 ** level + 1):
        if level and k % 2 == 0:
            continue
        t = Q(abs(k), parts)
        up = pr.exp(t)
        big = pr.exp(half * (up - 1 / up) / 2)
        out.append((k > 0, pr.nearest(2 / (1 + big * big), KEPT), pr.nearest(half * (up + 1 / up) * 2 / (big + 1 / big) ** 2, KEPT)))
    return tuple(out)


def _truth(f, a: Q, b: Q) -> Q | None:
    """The area to about 20 digits, or None if the function isn't smooth enough inside."""
    half, total, last = (b - a) / 2, Q(0), None
    for level in range(4):
        for right, gap, weight in _bell(level):
            try:
                total += weight * f(b - half * gap if right else a + half * gap)
            except (MathDomainError, MathLimitError):
                return None
        area = pr.nearest(total * half / (8 * 2 ** level), KEPT)
        if last is not None and abs(area - last) <= pr.ten(-10) * (1 + abs(area)):
            return area
        last = area
    return None


def _off(said: Q, true: Q | None) -> str:
    if true is None:
        return ""
    gap = abs(said - true)
    return "This is the true area." if gap < TINY else f"The true area is {_show(true)}, so this is off by {_small(gap)}."


def table_area(points: list) -> tuple:
    """The area under a table of values, with a trapezoid from each point to the next."""
    ps = sorted(_pairs(points, 2))
    areas = [(b - a) * (u + v) / 2 for (a, u), (b, v) in zip(ps, ps[1:])]
    rows = [[f"{_say(a)} to {_say(b)}", _say((u + v) / 2), _say(s)] for (a, u), (b, v), s in zip(ps, ps[1:], areas)]
    return tree_of(num(sum(areas))), [("Each piece is as large as its width times the mean of its two heights.", None), ("Add up all the pieces.", None)], "", {"head": ["From", "Mean height", "Area"], "rows": rows}


def _middles(f, a: Q, b: Q, n: int) -> tuple[Q, list]:
    h = (b - a) / n
    spots = [(p, f(p)) for p in (a + h * (2 * k + 1) / 2 for k in range(n))]
    return h * sum(y for _, y in spots), spots


def middles(e: Expr, low: Expr, high: Expr, n: int) -> tuple:
    """The area from flat strips that are as high as the curve in their middle."""
    x, f = _rule(e, True)
    a, b = _ends(low, high)
    _count(n, 1, MOST_PIECES, "pieces")
    area, spots = _middles(f, a, b, n)
    steps = [(f"Each strip is {_show((b - a) / n)} wide. Take the height in the middle of each one.", None), (f"Add the heights, that's {_show(area * n / (b - a))}, and multiply by the width.", None)]
    return _tree(area), steps, _off(area, _truth(f, a, b)), {"head": ["Middle", "Height"], "rows": [[_show(p), _show(y)] for p, y in spots[:MOST_ROWS]]}


def _slants(f, a: Q, b: Q, n: int) -> Q:
    h = (b - a) / n
    return h * ((f(a) + f(b)) / 2 + sum(f(a + h * k) for k in range(1, n)))


def romberg(e: Expr, low: Expr, high: Expr, rounds: int) -> tuple:
    """Trapezoids with 1, 2, 4 and so on pieces, and mixes of them in which the errors cancel."""
    _, f = _rule(e, True)
    a, b = _ends(low, high)
    _count(rounds, 1, 7, "rounds")
    rows, last = [], []
    for k in range(rounds + 1):
        n = 2 ** k
        # the old places are still good, only the middles between them are new
        line = [_slants(f, a, b, 1) if not k else (last[0] + _middles(f, a, b, n // 2)[0]) / 2]
        for i in range(k):
            line.append(pr.nearest((4 ** (i + 1) * line[i] - last[i]) / (4 ** (i + 1) - 1), KEPT))
        rows.append([str(n), *map(_show, line), *[""] * (rounds - k)])
        change, last = abs(line[-1] - last[-1]) if k else Q(0), line
    steps = [("The first column has trapezoids with 1, 2, 4 and so on pieces. Each line only needs the new places in the middle.", None),
             ("Half a step leaves a quarter of the error. So 4 times the better value minus the other one, divided by 3, has a much smaller error. In the next columns, it's 16 and 15, then 64 and 63.", None)]
    note = " ".join(filter(None, [f"The last line changed the result by {_small(change)}.", _off(last[-1], _truth(f, a, b))]))
    return _tree(last[-1]), steps, note, {"head": ["Pieces", "Trapezoids", *(f"Mix {k}" for k in range(1, rounds + 1))], "rows": rows}


@lru_cache(maxsize=32)
def _gauss(n: int) -> tuple:
    """Gauss's places between -1 and 1, and how much each one counts."""
    out = []
    for k in range(1, n + 1):
        x = pr.nearest(pr.cos(pr.pi() * (4 * k - 1) / (4 * n + 2)), KEPT)
        for _ in range(8):
            # the Legendre polynomials, one after the other
            p, q = Q(1), x
            for j in range(2, n + 1):
                p, q = q, pr.nearest(((2 * j - 1) * x * q - (j - 1) * p) / j, KEPT + 10)
            slope = n * (x * q - p) / (x * x - 1)
            step = q / slope
            x = pr.nearest(x - step, KEPT + 5)
            if abs(step) < pr.ten(-30):
                break
        x = Q(0) if abs(x) < pr.ten(-30) else x
        out.append((x, pr.nearest(2 / ((1 - x * x) * slope * slope), KEPT)))
    return tuple(reversed(out))


def gauss_points(n: int) -> tuple:
    """Gauss's places and weights for the range from -1 to 1."""
    _count(n, 1, 12, "places")
    found = _gauss(n)
    steps = [(f"The places are the zeros of the Legendre polynomial with the degree {n}.", None), ("The weights are chosen so that the rule is exact for as many powers as possible.", None)]
    return _group([_tree(x, 10) for x, _ in found]) if n > 1 else _tree(found[0][0]), steps, f"With {n} {'place' if n == 1 else 'places'}, the rule is exact for every polynomial up to the degree {2 * n - 1}.", {"head": ["Place", "Counts"], "rows": [[_show(x), _show(w)] for x, w in found]}


def _gauss_area(f, a: Q, b: Q, n: int) -> tuple[Q, list]:
    middle, half = (a + b) / 2, (b - a) / 2
    spots = [(p, f(p), w) for p, w in ((pr.nearest(middle + half * x, KEPT), w) for x, w in _gauss(n))]
    return pr.nearest(half * sum(w * y for _, y, w in spots), KEPT), spots


def gauss_area(e: Expr, low: Expr, high: Expr, n: int) -> tuple:
    """The area from a few heights at Gauss's places."""
    x, f = _rule(e, True)
    a, b = _ends(low, high)
    _count(n, 1, 12, "places")
    area, spots = _gauss_area(f, a, b, n)
    steps = [(f"Stretch the places from the range between -1 and 1 to the range from {_show(a)} to {_show(b)}.", None), (f"Multiply each height by its weight, add them up, and multiply by half of the length, {_show((b - a) / 2)}.", None)]
    return _tree(area), steps, _off(area, _truth(f, a, b)), {"head": [x, "Height", "Counts"], "rows": [[_show(p), _show(y), _show(w)] for p, y, w in spots]}


def adaptive(e: Expr, low: Expr, high: Expr, room: Expr) -> tuple:
    """Arcs of parabolas, with short pieces only where the curve is difficult."""
    _, f = _rule(e, True)
    a, b = _ends(low, high)
    allowed = _value(room)
    if not allowed > 0:
        raise MathDomainError("The error that you allow has to be larger than 0.")
    seen: dict[Q, Q] = {}

    def height(p: Q) -> Q:
        if p not in seen:
            seen[p] = f(p)
        return seen[p]

    def arc(p: Q, q: Q) -> Q:
        return pr.nearest((q - p) / 6 * (height(p) + 4 * height((p + q) / 2) + height(q)), KEPT)

    todo, rows, total = [(a, b, arc(a, b))], [], Q(0)
    while todo:
        p, q, whole = todo.pop()
        m = (p + q) / 2
        left, right = arc(p, m), arc(m, q)
        gap = left + right - whole
        if abs(gap) / 15 <= allowed * (q - p) / (b - a):
            total += left + right + gap / 15
            rows.append([_show(p), _show(q), _show(left + right)])
        else:
            todo += [(m, q, right), (p, m, left)]
        if len(rows) + len(todo) > MOST_PIECES:
            raise MathConvergenceError(f"Even {MOST_PIECES} pieces aren't enough for this error.", hint="Allow a larger error, or cut the range where the curve has a corner or a pole.")
    steps = [("Work out each piece twice: as one arc of a parabola, and as two arcs over its halves.", None), ("If the two are close, 1/15 of their difference says how large the error still is. If that's too much, cut the piece in half and look at both parts.", None)]
    note = " ".join(filter(None, [f"{len(rows)} {'piece' if len(rows) == 1 else 'pieces'} and {len(seen)} heights.", _off(total, _truth(f, a, b))]))
    return _tree(total), steps, note, {"head": ["From", "To", "Area"], "rows": rows[:MOST_ROWS]}


def exact_for(places: list, weights: list, low: Expr, high: Expr) -> tuple:
    """The largest degree for which a rule for areas is always right."""
    a, b = _ends(low, high)
    ps, ws = [_value(p) for p in places], [_value(w) for w in weights]
    if not 1 <= len(ps) <= 12 or len(ps) != len(ws):
        raise MathShapeError("This needs a list of places and a list of weights that's just as long.", hint="An example: exactfor([0, 1, 2], [1/3, 4/3, 1/3], 0, 2).")
    rows, good = [], -1
    for k in range(2 * len(ps) + 2):
        said, true = sum(w * p ** k for p, w in zip(ps, ws)), (b ** (k + 1) - a ** (k + 1)) / (k + 1)
        same = abs(said - true) < pr.ten(-25) * (1 + abs(true))
        rows.append(["1" if not k else "x" if k == 1 else f"x^{k}", _show(said), _show(true)])
        if not same:
            break
        good = k
    steps = [("Try the rule on 1, x, x^2 and so on. A rule that's right for these is right for all their mixes, so for every polynomial.", None)]
    note = "The weights have to add up to the length of the range." if good < 0 else ""
    return ("word", "none") if good < 0 else num(good), steps, note, {"head": ["Power", "The rule says", "True area"], "rows": rows}


def race(e: Expr, low: Expr, high: Expr, n: int) -> tuple:
    """Four rules for an area, all with the same number of heights."""
    _, f = _rule(e, True)
    a, b = _ends(low, high)
    if not 3 <= n <= 11 or n % 2 == 0:
        raise MathLimitError("The number of heights has to be 3, 5, 7, 9 or 11, because arcs of parabolas need an odd number.")
    true = _truth(f, a, b)
    if true is None:
        raise MathConvergenceError("The true area can't be found with enough digits, so there's nothing to compare with.", hint="Cut the range where the curve has a corner or a pole.")
    slants, wide = _slants(f, a, b, n - 1), _slants(f, a, b, (n - 1) // 2)
    ways = [("trapezoids", slants), ("middles", _middles(f, a, b, n)[0]), ("parabolas", (4 * slants - wide) / 3), ("Gauss", _gauss_area(f, a, b, n)[0])]
    gaps = [Q(0) if abs(v - true) < TINY else abs(v - true) for _, v in ways]
    best = min(range(4), key=lambda k: gaps[k])
    rows = [[way, _show(v), _small(gap)] for (way, v), gap in zip(ways, gaps)]
    return ("word", ways[best][0]), [(f"Each rule may look at {n} heights. The true area is {_show(true)}.", None)], "That's the rule with the smallest error here.", {"head": ["Rule", "Area", "Error"], "rows": rows}


# --- darts -----------------------------------------------------------------------------------

def _shot(seed: int) -> int:
    """The next number of a simple random generator, the same on every machine."""
    return seed * 48271 % 2147483647


def darts(e: Expr, spans: list[tuple], n: int) -> tuple:
    """An integral over a box from random points."""
    names = [s[0] for s in spans]
    if not 1 <= len(spans) <= 6 or len(set(names)) < len(names) or any(x not in names for x in letters(e)):
        raise MathShapeError("Each letter needs exactly one range.", hint="An example: darts(x*y, (x, 0, 1), (y, 0, 2), 1000).")
    _count(n, 10, MOST_DARTS, "darts")
    if any(letters(v) for s in spans for v in s[1:]):
        raise MathDomainError("Here, the borders of a range have to be numbers, because the darts fly at a box.")
    borders = [(evalf(s[1]), evalf(s[2])) for s in spans]
    if any(a >= b for a, b in borders):
        raise MathDomainError("The first border has to be smaller than the second one.")
    box = math.prod(b - a for a, b in borders)
    f, seed, total, squares, rows = compile_real(e), 123456789, 0.0, 0.0, []
    for k in range(1, n + 1):
        spot = []
        for a, b in borders:
            seed = _shot(seed)
            spot.append(a + ((b - a) * seed) / 2147483647)
        y = f(dict(zip(names, spot)))
        if not math.isfinite(y):
            raise MathDomainError("The function has no value at one of the darts.")
        total += y
        squares += y * y
        if k == n or k in (10, 100, 1000, 10000):
            spread = math.sqrt(max(squares / k - (total / k) ** 2, 0) / k) * box
            rows.append([str(k), _rough(total / k * box, 5), _rough(spread, 2)])
    size = _rough(box, 5)
    steps = [(f"Throw {n} darts at random places of the box, and take the mean of all the heights: {_rough(total / n, 5)}", None), (f"Multiply it by the size of the box, {size}.", None)]
    return number_tree(rows[-1][1].replace("*10^", "e")), steps, f"The error is usually about {rows[-1][2]}. For one more digit, you need 100 times as many darts.", {"head": ["Darts", "Estimate", "Usual error"], "rows": rows}


def _rough(v: float, figures: int) -> str:
    """A result of the computer's own numbers. The last digits don't count."""
    return _short(Q(f"{v:.12e}") if abs(v) > 1e-14 else Q(0), figures)
