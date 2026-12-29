"""Peaks, valleys and passes of functions of several letters, on the whole plane, on an edge and inside a region.

Mirrors ``web/assets/js/core/math/peaks.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
"""
from __future__ import annotations

import itertools
import math
from fractions import Fraction as Q

from ..errors import MathConvergenceError, MathError, MathLimitError, MathShapeError, MathUnsolvedError
from . import matrix as mx
from .algebra import as_fraction, coefficients, equation, simplify, solve, solve_system, walk
from .expr import ZERO, Expr, add, compile_real, decimal, div, evalf, expand, has, is_num, is_zero, letters, mul, num, power, sub, subs, sym, tree_of
from .spans import _row, _say, _table
from .surfaces import _is, _names, _numbers, _place, _put, _slope

TWO = num(2)
MAX_STEPS = 200
#: These have corners, edges or jumps, where no slope exists.
STEPS_OR_CORNERS = ("abs", "floor", "ceil", "round", "sign", "min", "max")
ROUGH = "The function has a corner, an edge or a jump. A peak or a valley right there isn't found this way."


def _shared_names(parts: list[Expr]) -> list[str]:
    """The letters of a function and its rules, in the order of the coordinates."""
    own = sorted({n for p in parts for n in letters(p)})
    for usual in (["x", "y"], ["x", "y", "z"]):
        if {*own} <= {*usual}:
            return usual
    if len(own) > 4:
        raise MathLimitError("This works with at most 4 letters.")
    return own


def _top(e: Expr) -> Expr:
    """What has to be 0 so that a fraction is 0."""
    return simplify(expand(as_fraction(e)[0]))


def _is_rough(e: Expr) -> bool:
    """Whether a function can have places without a slope: a root is one, too."""
    return any(p.kind == "f" and p.name in STEPS_OR_CORNERS or p.kind == "^" and is_num(p.args[1]) and p.args[1].args[0].denominator > 1 and letters(p.args[0]) for p in walk(e))


def _level_places(rules: list[Expr], names: list[str], whole: Expr) -> tuple[list[list[Expr]], list]:
    """The points where all the rules are 0 and they and the function have a value, from left to right."""
    tops = [_top(r) for r in rules]
    steps = []
    if any(t.key != r.key for t, r in zip(tops, rules) if as_fraction(r)[1].key != "1"):
        steps.append(("A fraction is 0 if its top is 0.", ("seq", *(equation(t, ZERO) for t in tops)) if len(tops) > 1 else equation(tops[0], ZERO)))
    found, how, _ = solve_system([(t, ZERO) for t in tops], names)
    out = {}
    for answer in found:
        p = [simplify(answer.get(n, sym(n))) for n in names]
        try:
            for part in (whole, *rules):
                _put(part, dict(zip(names, p)))
        except MathError:
            continue
        out[_place(p)] = p
    size = lambda p: tuple(math.inf if letters(v) else round(evalf(v), 9) for v in p)  # noqa: E731
    return sorted(out.values(), key=size), steps + how


# --- places where it's level ---------------------------------------------------------------

def _sort(second: list[list[Expr]]) -> tuple[str, list[Expr]]:
    """Peak, valley or pass from the second derivatives at a level place, and the determinants that say so."""
    small = [simplify(mx.det([row[:k] for row in second[:k]])) for k in range(1, len(second) + 1)]
    if any(letters(v) for v in small):
        return "level all along", small
    signs = [0 if is_zero(v) else 1 if evalf(v) > 0 else -1 for v in small]
    if signs[-1] == 0:
        return "unclear", small
    if all(s > 0 for s in signs):
        return "valley", small
    return "peak" if all(s == (-1) ** (k + 1) for k, s in enumerate(signs)) else "pass", small


def _second(e: Expr, names: list[str]) -> list[list[Expr]]:
    return [[_slope(_slope(e, x), y) for y in names] for x in names]


def critical(e: Expr) -> tuple:
    """Every place where the surface is level, and what it is."""
    names = _names(e)
    if not 2 <= len(names) <= 4:
        raise MathShapeError("This needs a function of 2 to 4 letters, such as x^2 + y^2.")
    slopes = [_slope(e, x) for x in names]
    steps = [("At a level place, every slope is 0.", ("seq", *(equation(s, ZERO) for s in slopes)))]
    places, how = _level_places(slopes, names, e)
    steps += how
    if not places:
        return "none", [*steps, ("There is no such place.", None)], ROUGH if _is_rough(e) else "This function has no peak, no valley and no pass.", None
    second = _second(e, names)
    rows = []
    for p in places:
        at = dict(zip(names, p))
        kind, small = _sort([[_put(v, at) for v in r] for r in second])
        if kind == "unclear" and any(letters(v) for v in p):
            kind = "level all along"
        rows.append([_place(p), _say(_put(e, at)), _say(small[-1]), kind])
    steps.append(("The second derivatives tell peaks, valleys and passes apart.", _table(second)))
    note = ""
    if any(r[3] == "unclear" for r in rows):
        note = "Where the determinant is 0, the test can't tell. Try secondtest for this point."
    elif any(r[3] == "level all along" for r in rows):
        note = "Here, it's level along a whole curve."
    elif _is_rough(e):
        note = ROUGH
    return " or ".join(r[0] for r in rows), steps, note, {"head": ["point", "value", "determinant", "it's a"], "rows": rows}


def _around(e: Expr, names: list[str], point: list[Expr]) -> str:
    """What the values on a small circle around a point look like."""
    f = compile_real(e)
    a, b = map(evalf, point)
    here, up, down = f({names[0]: a, names[1]: b}), 0, 0
    for k in range(72):
        t = math.pi * k / 36
        try:
            v = f({names[0]: a + 0.1 * math.cos(t), names[1]: b + 0.1 * math.sin(t)})
        except (MathError, ArithmeticError, ValueError):
            return ""
        if v != v:
            return ""
        up += v > here + 1e-13 * (1 + abs(here))
        down += v < here - 1e-13 * (1 + abs(here))
    if up == 72 or down == 72:
        return f"On a small circle around it, all the values are {'higher' if up else 'lower'}. That looks like a {'valley' if up else 'peak'}, but it's no proof."
    if up and down:
        return "On a small circle around it, some values are higher and some are lower, so it's neither a peak nor a valley."
    return f"On a small circle around it, no value is {'lower' if up else 'higher'}, but some are the same." if up or down else "It's level all around."


def second_test(e: Expr, point: list) -> tuple:
    """Peak, valley or pass at one point."""
    names = _names(e, len(point))
    if len(names) < 2:
        raise MathShapeError("This needs a function of at least two letters.")
    at = dict(zip(names, _numbers(point)))
    _put(e, at)
    first = [_slope(e, x) for x in names]
    here = [_put(d, at) for d in first]
    steps = [("The slopes:", _row(first)), (f"At {_place(point)}, they are:", _row(here))]
    if not all(is_zero(v) for v in here):
        return "not level", steps, "Only a level place can be a peak, a valley or a pass.", None
    whole = _second(e, names)
    second = [[_put(v, at) for v in r] for r in whole]
    kind, small = _sort(second)
    steps += [("It's level there. The second derivatives:", _table(whole)), (f"At {_place(point)}:", _table(second))]
    last = small[-1]
    if len(names) == 2:
        (a, b), (_, d) = second
        steps.append(("Multiply the ones for the two axes, and take away the square of the mixed one.", _is("D", ("add", ("mul", tree_of(a), tree_of(d)), ("neg", ("pow", tree_of(b), ("num", "2")))))))
        steps.append((f"D is {_say(last)}.", None))
        words = {"pass": "D is below 0, so it bends up one way and down another way: a pass.", "valley": "D is above 0, so it bends the same way in every direction. The first number is above 0: up, so it's a valley.",
                 "peak": "D is above 0, so it bends the same way in every direction. The first number is below 0: down, so it's a peak.", "unclear": "D is 0, and then this test can't tell."}[kind]
    else:
        steps.append((f"The determinants of the squares in the upper left corner, from small to large: {', '.join(map(_say, small))}.", None))
        words = {"valley": "All of them are above 0: a valley.", "peak": "Their signs take turns, and the first one is below 0: a peak.", "pass": "They fit neither a valley nor a peak: a pass.",
                 "unclear": "The last one is 0, and then this test can't tell."}[kind]
    return kind, [*steps, (words, None)], _around(e, names, point) if kind == "unclear" and len(names) == 2 else "", None


def close_up(e: Expr, point: list) -> tuple:
    """The best stand-in of second degree close to a point."""
    names = _names(e, len(point))
    at = dict(zip(names, _numbers(point)))
    height = _put(e, at)
    first = [_slope(e, x) for x in names]
    slopes = [_put(d, at) for d in first]
    second = [[_put(_slope(d, y), at) for y in names] for d in first]
    ways = [sub(sym(n), a) for n, a in zip(names, point)]
    parts = [height, *(mul(m, w) for m, w in zip(slopes, ways))]
    bent = []
    for i, j in itertools.combinations_with_replacement(range(len(names)), 2):
        size = second[i][j] if i < j else simplify(div(second[i][j], TWO))
        if not is_zero(size):
            bent.append(("mul", tree_of(size), ("pow", tree_of(ways[i]), ("num", "2"))) if i == j else ("mul", tree_of(size), tree_of(ways[i]), tree_of(ways[j])))
            parts.append(mul(size, ways[i], ways[j]))
    out = simplify(expand(add(*parts)))
    steps = [(f"The value at {_place(point)} is {_say(height)}, and the slopes are {_say(slopes[0])}{''.join(f' and {_say(m)}' for m in slopes[1:])}.", None),
             (f"The second derivatives at {_place(point)}:", _table(second)),
             ("Half of each one on the diagonal goes with a square, and the mixed ones count in full.", ("num", "0") if not bent else bent[0] if len(bent) == 1 else ("add", *bent)),
             ("Add the tangent plane, and tidy up.", tree_of(out))]
    return out, steps, f"It has the same value, the same slopes and the same bends at {_place(point)}.", None


def complete(e: Expr) -> tuple:
    """A quadratic in two letters as squares."""
    names = letters(e)
    if len(names) != 2:
        raise MathUnsolvedError("This needs a quadratic with two letters, such as x^2 + 4x*y + 5y^2.")
    steps, squares, rest, left = [], [], expand(e), list(names)
    while left:
        shapes = {n: coefficients(rest, n) for n in left}
        if any(c is None or len(c) > 3 or len(c) == 3 and not is_num(c[2]) for c in shapes.values()):
            raise MathUnsolvedError("This needs a quadratic with two letters, such as x^2 + 4x*y + 5y^2.")
        x = next((n for n in left if len(shapes[n]) == 3), None)
        if x is None:
            break
        c, b, a = shapes[x]
        half = simplify(div(b, mul(TWO, a)))
        inside = simplify(add(sym(x), half))
        rest = expand(sub(rest, expand(mul(a, power(inside, TWO)))))
        squares.append((a, inside))
        left.remove(x)
        steps.append((f"Everything with {x} goes into one square.", tree_of(mul(a, power(inside, TWO)))))
        steps.append(("What's left over:", tree_of(simplify(rest))))
    if not squares:
        raise MathUnsolvedError("There is no square in it.", hint="A product such as x*y is a pass: ((x + y)/2)^2 - ((x - y)/2)^2.")
    out = add(*(mul(a, power(s, TWO)) for a, s in squares), rest)
    signs = {evalf(a) > 0 for a, _ in squares}
    if letters(rest):
        note = "One letter is left without a square, so it goes up and down without end."
    elif len(signs) == 2:
        note = "One square is added and one is taken away, so it's a pass: there's no lowest and no highest value."
    else:
        note = f"The {'lowest' if True in signs else 'highest'} value is {_say(rest)}, where every square is 0."
    return out, steps, note, None


# --- on an edge -------------------------------------------------------------------------------

def _spread(k: int, n: int) -> float:
    """Places from about -60 to 60, close together in the middle."""
    return math.tan(1.55 * (2 * k - n) / n)


def _further(e: Expr, rules: list[Expr], names: list[str], inside: bool) -> tuple[float, float] | None:
    """The lowest and the highest value that turns up when many places on the edge, or in the region, are tried."""
    if len(rules) != 1 or not 2 <= len(names) <= 3:
        return None
    f, g = compile_real(e), compile_real(rules[0])
    count = 60 if len(names) == 2 else 16
    line = [_spread(k, 160) for k in range(161)] if len(names) == 2 else [_spread(k, 60) for k in range(61)]
    low, high = math.inf, -math.inf

    def value(run, at):
        try:
            v = run(at)
        except (MathError, ArithmeticError, ValueError):
            return None
        return None if v != v or abs(v) > 1e200 else v

    for first in itertools.product([_spread(k, count) + 0.0137 for k in range(count + 1)], repeat=len(names) - 1):
        at, before, was = dict(zip(names, first)), None, 0.0
        for v in line:
            now = value(g, {**at, names[-1]: v})
            goal = None
            if inside:
                goal = v if now is not None and now <= 0 else None
            elif now is not None and before is not None and (now < 0) != (before < 0):
                a, b, down = was, v, before < 0
                for _ in range(40):
                    middle = (a + b) / 2
                    size = value(g, {**at, names[-1]: middle})
                    if size is None:
                        break
                    a, b = (middle, b) if (size < 0) == down else (a, middle)
                size = value(g, {**at, names[-1]: a})
                goal = a if size is not None and abs(size) < 1e-6 * (1 + abs(a)) else None
            if goal is not None and (height := value(f, {**at, names[-1]: goal})) is not None:
                low, high = min(low, height), max(high, height)
            before, was = now, v
    return low, high


def _summary(e: Expr, rows: list[tuple[list[Expr], Expr]], seen: tuple[float, float] | None, where: str) -> tuple[str, str]:
    """The smallest and the largest of some values in words, unless there are smaller or larger ones further out."""
    ordered = sorted(rows, key=lambda r: evalf(r[1]))
    small, large = ordered[0][1], ordered[-1][1]
    low, high = seen or (math.inf, -math.inf)
    room = lambda v: 1e-6 * (1 + abs(evalf(v)))  # noqa: E731
    has_low, has_high = low >= evalf(small) - room(small), high <= evalf(large) + room(large)
    if not (has_low and has_high) and (_is_rough(e) or where == "inside the corners"):
        raise MathUnsolvedError("Somewhere here, the function has a corner, a jump or no value. SparkQuill can't find the smallest and the largest value then.")
    parts = [f"smallest {_say(small)}"] * has_low + [f"largest {_say(large)}"] * has_high
    if has_low and has_high:
        return ", ".join(parts), ""
    if parts:
        return parts[0], f"There is no {'largest' if has_low else 'smallest'} value: {where}, the values keep {'growing' if has_low else 'falling'}, or come closer and closer to a number without reaching it."
    return " or ".join(f"{_say(v)} at {_place(p)}" for p, v in rows), f"These are only the best places close by. Elsewhere {where}, there are smaller and larger values."


def _edge(e: Expr, rules: list[Expr], names: list[str]) -> tuple[list[tuple], list]:
    """The candidates on the edge: a point, its value and the multiplier, if there is just one rule."""
    f = [_slope(e, x) for x in names]
    gs = [[_slope(g, x) for x in names] for g in rules]
    steps = [("The gradient of the function:", _row(f)), *((f"The gradient of the {'rule' if len(gs) == 1 else 'rules, number ' + str(k + 1)}:", _row(g)) for k, g in enumerate(gs))]
    if len(rules) == 1:
        turns = [simplify(expand(sub(mul(f[i], gs[0][j]), mul(f[j], gs[0][i])))) for i, j in itertools.combinations(range(len(names)), 2)]
        words = "At the best places, both arrows lie on one line. Then multiplying crosswise gives the same."
    elif len(rules) == len(names) - 1:
        turns = [simplify(expand(mx.det([f, *gs])))]
        words = "At the best places, the first arrow is a mix of the others. Then their determinant is 0."
    else:
        raise MathShapeError(f"With {len(names)} letters, this takes one rule{f' or {len(names) - 1}' if len(names) > 2 else ''}.")
    turns = [t for t in turns if not is_zero(t)]
    if not turns:
        raise MathUnsolvedError("The function has the same value everywhere on this edge, or on each of its pieces.")
    steps.append((words, equation(turns[0], ZERO) if len(turns) == 1 else ("seq", *(equation(t, ZERO) for t in turns))))
    steps.append(("Together with the rule:" if len(rules) == 1 else "Together with the rules:", equation(rules[0], ZERO) if len(rules) == 1 else ("seq", *(equation(g, ZERO) for g in rules))))
    places, how = _level_places([*turns, *rules], names, e)
    if any(letters(v) for p in places for v in p):
        raise MathUnsolvedError("The best places form a whole curve here, and SparkQuill can't list them.")
    out = []
    for p in places:
        at = dict(zip(names, p))
        times = ""
        if len(rules) == 1:
            i = next((i for i, d in enumerate(gs[0]) if not is_zero(_put(d, at))), None)
            times = "-" if i is None else _say(simplify(div(_put(f[i], at), _put(gs[0][i], at))))
        out.append((p, _put(e, at), times))
    return out, steps + how


def lagrange(e: Expr, rules: list[tuple[Expr, Expr]]) -> tuple:
    """The smallest and the largest value on a curve or a surface."""
    gs = [expand(sub(a, b)) for a, b in rules]
    names = _shared_names([e, *gs])
    if len(names) < 2 or any(not letters(g) for g in gs):
        raise MathShapeError("This needs a function and a rule with its letters, such as x + y = 10.")
    found, steps = _edge(e, gs, names)
    if not found:
        return "none", [*steps, ("There is no such place.", None)], "", None
    steps.append(("Compare the values at these places.", None))
    value, note = _summary(e, [(p, v) for p, v, _ in found], _further(e, gs, names, False), "on the curve" if len(names) == 2 else "on the surface")
    if len(gs) == 1:
        table = {"head": ["point", "value", "multiplier"], "rows": [[_place(p), _say(v), t] for p, v, t in found]}
    else:
        table = {"head": ["point", "value"], "rows": [[_place(p), _say(v)] for p, v, _ in found]}
        note = "This is right as long as the curve is closed." if len(names) == 3 else note
    return value, steps, note, table


# --- inside a region ----------------------------------------------------------------------------

def _is_inside(p: tuple[float, float], corners: list[tuple[float, float]]) -> bool:
    """Whether a point is really inside a polygon, and not on its edge."""
    inside = False
    for (a, b), (c, d) in zip(corners, [*corners[1:], corners[0]]):
        turn = (c - a) * (p[1] - b) - (d - b) * (p[0] - a)
        if abs(turn) < 1e-9 and min(a, c) - 1e-9 <= p[0] <= max(a, c) + 1e-9 and min(b, d) - 1e-9 <= p[1] <= max(b, d) + 1e-9:
            return False
        if (b > p[1]) != (d > p[1]) and p[0] < (c - a) * (p[1] - b) / (d - b) + a:
            inside = not inside
    return inside


def _level_inside(e: Expr, names: list[str]) -> tuple[list[list[Expr]], list]:
    slopes = [_slope(e, x) for x in names]
    steps = [("First the inside. At a level place, every slope is 0.", ("seq", *(equation(s, ZERO) for s in slopes)))]
    places, how = _level_places(slopes, names, e)
    if any(letters(v) for p in places for v in p):
        raise MathUnsolvedError("The function is level along a whole curve here, and SparkQuill can't list these places.")
    return places, steps + how


def _sampled(e: Expr, names: list[str], corners: list[tuple[float, float]]) -> tuple[float, float]:
    """The lowest and the highest value on a grid of points inside a polygon."""
    f, low, high = compile_real(e), math.inf, -math.inf
    (left, right), (bottom, top) = [(min(c), max(c)) for c in zip(*corners)]
    for i, j in itertools.product(range(40), repeat=2):
        p = (left + (right - left) * (i + 0.4871) / 40, bottom + (top - bottom) * (j + 0.5113) / 40)
        if not _is_inside(p, corners):
            continue
        try:
            v = f(dict(zip(names, p)))
        except (MathError, ArithmeticError, ValueError):
            v = math.nan
        if v != v:
            return -math.inf, math.inf
        low, high = min(low, v), max(high, v)
    return low, high


def _best(e: Expr, rows: list[tuple[str, list[Expr], Expr]], steps: list, seen: tuple[float, float] | None, where: str) -> tuple:
    if not rows:
        return "none", [*steps, ("There is no such place.", None)], "", None
    value, note = _summary(e, [(p, v) for _, p, v in rows], seen, where)
    return value, [*steps, ("Compare the values at all these places.", None)], note, {"head": ["where", "point", "value"], "rows": [[w, _place(p), _say(v)] for w, p, v in rows]}


def within_rule(e: Expr, left: Expr, right: Expr) -> tuple:
    """The smallest and the largest value where ``left <= right``."""
    rule = expand(sub(left, right))
    names = _shared_names([e, rule])
    places, steps = _level_inside(e, names)
    size = compile_real(rule)
    inner = [p for p in places if size({n: evalf(v) for n, v in zip(names, p)}) < -1e-12]
    steps.append((f"{len(inner) or 'None'} of these places {'is' if len(inner) == 1 else 'are'} inside the region." if places else "There is no such place.", None))
    outer, more = _edge(e, [rule], names)
    rows = [("inside", p, _put(e, dict(zip(names, p)))) for p in inner] + [("edge", p, v) for p, v, _ in outer]
    return _best(e, rows, [*steps, ("Now the edge.", equation(left, right)), *more], _further(e, [rule], names, True), "in the region")


def within_corners(e: Expr, corners: list[list[Expr]]) -> tuple:
    """The same in a rectangle, from two opposite corners, or in a shape with straight edges."""
    names = _shared_names([e])
    if len(names) != 2 or any(len(p) != 2 for p in corners):
        raise MathShapeError("Corners need a function of two letters, and two coordinates each.")
    for p in corners:
        _numbers(p)
    if len(corners) == 2:
        (a, b), (c, d) = corners
        corners = [[a, b], [c, b], [c, d], [a, d]]
    if len(corners) > 12:
        raise MathLimitError("A region can have at most 12 corners.")
    flat = [(evalf(a), evalf(b)) for a, b in corners]
    if abs(sum(a * d - b * c for (a, b), (c, d) in zip(flat, [*flat[1:], flat[0]]))) < 1e-12:
        raise MathShapeError("These corners don't make a region.")
    places, steps = _level_inside(e, names)
    inner = [p for p in places if _is_inside((evalf(p[0]), evalf(p[1])), flat)]
    steps.append((f"{len(inner) or 'None'} of these places {'is' if len(inner) == 1 else 'are'} inside the region." if places else "There is no such place.", None))
    rows = [("inside", p, _put(e, dict(zip(names, p)))) for p in inner]
    t = sym("t")
    for p, q in zip(corners, [*corners[1:], corners[0]]):
        way = [simplify(sub(b, a)) for a, b in zip(p, q)]
        flat_way = next((i for i in (0, 1) if is_zero(way[i])), None)
        if flat_way is None:
            letter, line, low, high = "t", {n: simplify(add(a, mul(t, w))) for n, a, w in zip(names, p, way)}, 0.0, 1.0
            words = f"The edge from {_place(p)} to {_place(q)}, with t from 0 to 1:"
        else:
            letter = names[1 - flat_way]
            line = {names[flat_way]: p[flat_way]}
            low, high = sorted((evalf(p[1 - flat_way]), evalf(q[1 - flat_way])))
            words = f"The edge where {names[flat_way]} = {_say(p[flat_way])}:"
        on = simplify(expand(subs(e, line)))
        steps.append((words, tree_of(on)))
        rise = _slope(on, letter)
        if is_zero(rise):
            continue
        found = solve(rise, ZERO, letter)
        turns = [simplify(subs(v, {"n": num(k)})) for v in found.exact for k in range(-40, 41)] if found.periodic else found.exact
        for v in [*turns, *(num(Q(decimal(r))) for r in found.rounded)]:
            if letters(v) or has(v, "#i") or not low + 1e-12 < evalf(v) < high - 1e-12:
                continue
            at = {n: simplify(subs(line[n], {letter: v})) if n in line else v for n in names}
            rows.append(("edge", [at[n] for n in names], _put(e, at)))
            steps.append((f"It's level at {letter} = {_say(v)}.", equation(rise, ZERO)))
    rows += [("corner", p, _put(e, dict(zip(names, p)))) for p in corners]
    return _best(e, rows, steps, _sampled(e, names, flat), "inside the corners")


# --- downhill in small steps -----------------------------------------------------------------------

def _shown(v: float) -> str:
    """Six digits, and 0 for what's only left over from rounding."""
    return "0" if abs(v) < 1e-9 else decimal(v, 6)


def descend(e: Expr, start: list, size: Expr, count: int) -> tuple:
    """Steps against the gradient, with a table."""
    names = _names(e, len(start))
    _numbers([*start, size])
    if not 1 <= count <= MAX_STEPS:
        raise MathLimitError(f"The number of steps is a whole number from 1 to {MAX_STEPS}.")
    slopes = [_slope(e, x) for x in names]
    f, runs = compile_real(e), [compile_real(d) for d in slopes]
    p, h, rows = [evalf(v) for v in start], evalf(size), []
    show = {*range(count + 1)} if count <= 12 else {(2 * k * count + 10) // 20 for k in range(11)}
    for k in range(count + 1):
        at = dict(zip(names, p))
        height = f(at)
        if height != height or max(map(abs, [*p, height])) > 1e12:
            raise MathConvergenceError("The steps jump further and further away.", hint="Take a smaller step size.")
        if k in show:
            rows.append([str(k), *map(_shown, p), _shown(height)])
        if k < count:
            p = [v - h * run(at) for v, run in zip(p, runs)]
    steps = [("The gradient points uphill:", _row(slopes)), (f"So go against it. Each new point is the old one minus {_say(size)} times the gradient there.", None)]
    return f"({', '.join(map(_shown, p))})", steps, "These are decimals, rounded to 6 digits.", {"head": ["step", *names, "value"], "rows": rows}


__all__ = ["close_up", "complete", "critical", "descend", "lagrange", "second_test", "within_corners", "within_rule"]
