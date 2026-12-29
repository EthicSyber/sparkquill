"""Slopes and areas with proof: slopes from both sides, places that a theorem promises, sums from above and from below, and rests of polynomials.

A function gives back its value, the steps in words, a note and a table. Mirrored in web/assets/js/core/math/strict.js.
"""
from __future__ import annotations

import math
from fractions import Fraction as Q

from ..errors import MathDomainError, MathLimitError, MathUnsolvedError
from .algebra import Solutions, between, equation, simplify, solve
from .calculus import diff, limit, nsolve, taylor, without_bars
from .expr import ZERO, Expr, add, compile_real, decimal, div, evalf, has, is_num, is_zero, letters, mul, neg, num, power, same_value, sub, subs, sym, tree_of
from .gaps import _ends, _exists, _letter, _place, _show, _steepest, _value
from .nearness import _error, _say, _simplest
from .shape import _corners, _slope, _stretch, _turning

MAX_CUTS = 40
MAX_POPCORN = 2000
MAX_ORDER = 12
LOOKS = 200             # so many places are tried for an equation without an exact method
LONG = 10 ** 9          # a sum with a longer number below the line is shown as a decimal


def _size(v) -> float:
    return evalf(v) if isinstance(v, Expr) else v


# --- slopes -------------------------------------------------------------------

def _side_slope(e: Expr, x: str, at: Expr, height: Expr, way: int) -> Expr | str:
    """The slope from one side: a number, endless, ``none`` without values, or ``wild``."""
    run, middle = compile_real(e), evalf(at)
    if not any(_exists(run, x, middle + way * 10.0 ** -k) for k in (4, 5, 6)):
        return "none"
    plain = without_bars(e, x, middle, way)
    here, slope = _value(plain, x, at), _value(diff(plain, x), x, at)
    if here is not None and slope is not None and same_value(here, height):
        return slope
    try:
        return limit(div(sub(plain, height), sub(sym(x), at)), x, at, way)
    except MathDomainError:
        return "wild"


def slope_kind(e: Expr, at: Expr) -> tuple:
    """The slope at one place, from both sides: a number, a corner, a tip, an upright tangent, or no slope at all."""
    x = _letter(e)
    _place(at)
    height, steps = _value(e, x, at), []
    if height is None:
        height = limit(e, x, at)
        if has(height, "#inf"):
            raise MathDomainError(f"There's a pole at {x} = {_say(at)}, so there's no slope.")
        steps.append((f"There is no value at {x} = {_say(at)}. The limit there is {_say(height)}, so take that as the value.", None))
    else:
        steps.append((f"At {x} = {_say(at)}, the value is {_say(height)}.", None))
        for way in (-1, 1):
            if any(_exists(compile_real(e), x, evalf(at) + way * 10.0 ** -k) for k in (4, 5, 6)) and not _joins(e, x, at, height, way):
                return ("word", "no slope"), steps, "There's a gap at this place, and where there's a slope, there's no gap.", None
    sides = [_side_slope(e, x, at, height, way) for way in (-1, 1)]
    steps.append(("Look at the slope of the line from this point to a point close by, and let the other point come closer:", ("div", tree_of(sub(e, height)), tree_of(sub(sym(x), at)))))
    words = {"none": "no values", "wild": "no limit"}
    row = [words[s] if isinstance(s, str) else _say(s) for s in sides]
    table = {"head": ["from the left", "from the right"], "rows": [row]}
    real = [s for s in sides if s != "none"]
    if not real:
        raise MathDomainError("The function has no values around this place.")
    if "wild" in real:
        return ("word", "no slope"), steps, "From at least one side, the slopes of these lines never settle down.", table
    if any(has(s, "#inf") for s in real):
        if len(real) == 2 and all(has(s, "#inf") for s in real) and real[0].key != real[1].key:
            return ("word", "a tip"), steps, "The slopes grow without end on both sides, one up and one down.", table
        if all(has(s, "#inf") for s in real):
            return ("word", "an upright tangent"), steps, "The slopes grow without end, so there's no number for the slope.", table
        return ("word", "no slope"), steps, "From one side, the slopes grow without end.", table
    if len(real) == 2 and not same_value(*real):
        return ("word", "a corner"), steps, "Both sides have a slope, but not the same one.", table
    return real[0], steps, "Both sides agree." if len(real) == 2 else "The function only has values on one side, and this is the slope from there.", table


def _joins(e: Expr, x: str, at: Expr, height: Expr, way: int) -> bool:
    """Whether the values from one side go to the value at the place."""
    plain = without_bars(e, x, evalf(at), way)
    here = _value(plain, x, at)
    if here is not None:
        return same_value(here, height)
    try:
        return same_value(limit(plain, x, at, way), height)
    except MathDomainError:
        return False


def smooth_glue(left: Expr, right: Expr, at: Expr) -> tuple:
    """The two numbers that make two pieces meet at a place, with the same value and the same slope."""
    _place(at)
    names = sorted({*letters(left), *letters(right)})
    x = "x" if "x" in names else names[0] if names else "x"
    rest = [n for n in names if n != x]
    hint = "An example: smoothglue(x^2, a*x + b, 3)."
    if len(rest) != 2:
        raise MathDomainError("This needs two more letters, for the numbers that you look for.", hint=hint)
    try:
        sides = [[simplify(subs(p, {x: at})) for p in pair] for pair in ((left, right), (diff(left, x), diff(right, x)))]
    except MathDomainError:
        raise MathDomainError(f"One of the pieces has no value or no slope at {x} = {_say(at)}.") from None
    rows = []
    for a, b in sides:
        gap = simplify(sub(a, b))
        parts = [simplify(diff(gap, n)) for n in rest]
        if any(letters(p) for p in parts):
            raise MathUnsolvedError("The two numbers may only be multiplied by something, and added.", hint=hint)
        rows.append((*parts, simplify(neg(subs(gap, {n: ZERO for n in rest})))))
    (a, b, u), (c, d, v) = rows
    steps = [("The two values have to be the same:", ("rel", "=", *map(tree_of, sides[0]))), ("The two slopes have to be the same, too:", ("rel", "=", *map(tree_of, sides[1])))]
    whole = simplify(sub(mul(a, d), mul(b, c)))
    if is_zero(whole):
        raise MathDomainError("These two conditions don't fix the two numbers.", hint=hint)
    out = [simplify(div(sub(mul(u, d), mul(b, v)), whole)), simplify(div(sub(mul(a, v), mul(c, u)), whole))]
    steps.append(("Two equations and two letters: solve them together.", None))
    return out, steps, f"{rest[0]} = {_say(out[0])} and {rest[1]} = {_say(out[1])}. Now there's no gap and no corner.", None


# --- places that a theorem promises -------------------------------------------

def _places(left: Expr, right: Expr, x: str, low: Expr, high: Expr) -> Solutions:
    d = simplify(sub(left, right))
    if not has(d, x):
        return Solutions(x, ranges=[(low, high, False, False)]) if is_zero(d) else Solutions(x)
    try:
        return between(solve(left, right, x), low, high, False, False)
    except MathUnsolvedError:
        run, a, width = compile_real(d), evalf(low), evalf(high) - evalf(low)
        marks = [a + width * (k + 0.5) / LOOKS for k in range(LOOKS)]
        heights = [run({x: v}) if _exists(run, x, v) else 0.0 for v in marks]
        out = Solutions(x)
        out.rounded = [nsolve(d, x, p, q) for p, q, u, v in zip(marks, marks[1:], heights, heights[1:]) if u * v < 0]
        if not out.rounded:
            raise
        return out


def _any(found: Solutions) -> bool:
    return bool(found.exact or found.rounded or found.ranges)


def rolle(e: Expr, low: Expr, high: Expr) -> tuple:
    """Where a function is level between two ends with the same value."""
    x = _letter(e)
    _ends(low, high)
    low, high = _stretch(e, x, low, high)
    values = [_value(e, x, p) for p in (low, high)]
    steps = [(f"At {x} = {_say(low)}, the value is {_say(values[0])}. At {x} = {_say(high)}, it's {_say(values[1])}.", None)]
    if not same_value(*values):
        return ("word", "no promise"), steps, "The two values are different, so Rolle's theorem says nothing. The mean value theorem does: try meanvalue.", None
    d = _slope(e, x)
    found = _places(d, ZERO, x, low, high)
    steps += [("The two values are the same. Take the derivative:", tree_of(d)), ("Where is it 0?", equation(d, ZERO))]
    if found.ranges:
        return found, steps, "The function is level everywhere.", None
    corners = _corners(e, d, x, low, high)
    where = f" There's no slope at {x} = {', '.join(_say(p) for p in corners)}." if corners else ""
    if not _any(found):
        return ("word", "no place"), steps, f"The theorem needs a slope at every place in between.{where}", None
    return found, steps, f"Here it's level, though the theorem promised nothing.{where}" if corners else "Between two places with the same value, a function with a slope everywhere is level somewhere.", None


def cauchy_mean(f: Expr, g: Expr, low: Expr, high: Expr) -> tuple:
    """Where the slopes of two functions have the same ratio as their changes from end to end."""
    names = sorted({*letters(f), *letters(g)})
    if len(names) != 1:
        raise MathDomainError("This needs two functions with the same letter.", hint="An example: cauchymean(x^3, x^2, 0, 2).")
    x = names[0]
    _ends(low, high)
    changes = []
    for e in (f, g):
        if letters(e):
            _stretch(e, x, low, high)
        a, b = (_value(e, x, p) for p in (high, low))
        changes.append(simplify(sub(a, b)))
    slopes = [_slope(e, x) for e in (f, g)]
    left, right = simplify(mul(slopes[0], changes[1])), simplify(mul(slopes[1], changes[0]))
    steps = [(f"From end to end, the first function changes by {_say(changes[0])}, and the second one by {_say(changes[1])}.", None),
             ("The derivative of the first one:", tree_of(slopes[0])), ("The derivative of the second one:", tree_of(slopes[1])), ("Now each derivative times the change of the other function:", equation(left, right))]
    found = _places(left, right, x, low, high)
    if not _any(found):
        return ("word", "no place"), steps, "The theorem needs a slope of both functions at every place in between.", None
    if found.ranges:
        return found, steps, "Here it's true everywhere.", None
    ratio = "" if is_zero(changes[1]) else f" The changes have the ratio {_say(simplify(div(*changes)))}."
    return found, steps, f"There, the two slopes have the same ratio as the two changes.{ratio}", None


def where_slope(e: Expr, slope: Expr, low: Expr, high: Expr) -> tuple:
    """The places between two ends where a function has a certain slope."""
    x = _letter(e)
    _place(slope)
    _ends(low, high)
    low, high = _stretch(e, x, low, high)
    d = _slope(e, x)
    ends = [_value(d, x, p) for p in (low, high)]
    steps = [("Take the derivative:", tree_of(d))]
    promised = False
    if None not in ends:
        a, b, m = evalf(ends[0]), evalf(ends[1]), evalf(slope)
        promised = min(a, b) < m < max(a, b) and not _corners(e, d, x, low, high)
        steps.append((f"At the two ends, the slope is {_say(ends[0])} and {_say(ends[1])}. {_say(slope)} is {'' if min(a, b) < m < max(a, b) else 'not '}between them.", None))
    steps.append(("Solve this:", equation(d, slope)))
    found = _places(d, slope, x, low, high)
    if not _any(found):
        return ("word", "no place"), steps, "No theorem promised one.", None
    return found, steps, "A derivative never skips a number, even if it has gaps. That's Darboux's theorem." if promised else "No theorem promised this place, but it's there.", None


def rest_place(e: Expr, at: Expr, order: int, place: Expr) -> tuple:
    """The place in between where the next derivative gives the rest of a Taylor polynomial exactly."""
    x = _letter(e)
    _place(at)
    _place(place)
    if not 0 <= order <= MAX_ORDER:
        raise MathDomainError(f"The degree has to be a whole number from 0 to {MAX_ORDER}.")
    if same_value(at, place):
        raise MathDomainError("The two places have to be different.")
    ends = (at, place) if evalf(at) < evalf(place) else (place, at)
    _stretch(e, x, *ends)
    p, d, n = taylor(e, x, at, order), e, order + 1
    for _ in range(n):
        d = simplify(diff(d, x))
    said, true = (simplify(subs(k, {x: place})) for k in (p, e))
    rest = simplify(sub(true, said))
    goal = simplify(div(mul(rest, num(math.factorial(n))), power(sub(place, at), num(n))))
    steps = [("The Taylor polynomial:", tree_of(p)), (f"At {x} = {_say(place)}, it gives {_say(said)}, and the function gives {_say(true)}. The rest is {_say(rest)}.", None),
             (f"The rest is the derivative number {n} at a place in between, times ({_say(simplify(sub(place, at)))})^{n}/{n}!. So that derivative has to be {_say(goal)} there:", equation(d, goal))]
    found = _places(d, goal, x, *ends)
    if not _any(found):
        return ("word", "no place"), steps, f"The theorem needs a derivative number {n} everywhere in between.", None
    if found.ranges:
        return found, steps, "This derivative is the same everywhere, so every place in between works.", None
    return found, steps, "Taylor's theorem promises such a place between the two.", None


# --- sums from above and from below -------------------------------------------

def _summed(parts: list) -> Expr | float:
    """A sum, exact as long as all parts are fractions."""
    if all(isinstance(p, Expr) and is_num(p) for p in parts):
        total = sum((p.args[0] for p in parts), Q(0))
        return num(total) if total.denominator < LONG else float(decimal(float(total)))
    out = 0.0
    for p in parts:
        out += _size(p)
    return 0.0 if abs(out) < 1e-12 else float(decimal(out))


def _height(e: Expr, x: str, at) -> Expr | float:
    return _value(e, x, at) if isinstance(at, Expr) else compile_real(e)({x: at})


def _cuts(low: Expr, high: Expr, n: int) -> list[Expr]:
    if not 1 <= n <= MAX_CUTS:
        raise MathLimitError(f"The number of pieces has to be from 1 to {MAX_CUTS}.")
    _ends(low, high)
    return [simplify(add(low, mul(sub(high, low), num(Q(k, n))))) for k in range(n + 1)]


def _increasing(points: list[Expr]) -> list[Expr]:
    if not 2 <= len(points) <= MAX_CUTS + 1:
        raise MathLimitError(f"This needs a list of 2 to {MAX_CUTS + 1} places.")
    for p in points:
        _place(p)
    if any(evalf(a) >= evalf(b) for a, b in zip(points, points[1:])):
        raise MathDomainError("The places have to get larger from left to right.")
    return points


def _times(v, width: Expr) -> Expr | float:
    return simplify(mul(v, width)) if isinstance(v, Expr) else v * evalf(width)


def darboux(e: Expr, points: list[Expr]) -> tuple:
    """The lower and the upper sum: in each piece, the lowest and the highest value times the width."""
    x, points = _letter(e), _increasing(points)
    marks = []
    if letters(e):
        low, high = _stretch(e, x, points[0], points[-1])
        d = _slope(e, x)
        found = Solutions(x) if is_zero(d) else between(_turning(d, x), low, high, False, False)
        marks = [*found.exact, *found.rounded, *_corners(e, d, x, low, high)]
    rows, lows, highs = [], [], []
    for a, b in zip(points, points[1:]):
        inside = [p for p in marks if evalf(a) < _size(p) < evalf(b)]
        values = sorted((_height(e, x, p) for p in (a, *inside, b)), key=_size)
        width = simplify(sub(b, a))
        lows.append(_times(values[0], width))
        highs.append(_times(values[-1], width))
        rows.append([_say(a), _say(b), _show(values[0]), _show(values[-1])])
    out = [_summed(lows), _summed(highs)]
    gap = _summed([*highs, *(simplify(neg(v)) if isinstance(v, Expr) else -v for v in lows)])
    n = len(rows)
    steps = [("In each piece, find the lowest and the highest value.", None), ("Add up width times value, once with all the lowest and once with all the highest ones.", None)]
    say = lambda v: _show(v) if isinstance(v, Expr) else decimal(v)  # noqa: E731
    note = f"With {n} piece{'' if n == 1 else 's'}, the integral is from {say(out[0])} to {say(out[1])}. The two sums are {say(gap)} apart."
    return out, steps, note, {"head": ["from", "to", "lowest", "highest"], "rows": rows}


def darboux_even(e: Expr, low: Expr, high: Expr, n: int) -> tuple:
    return darboux(e, _cuts(low, high, n))


def enough_pieces(e: Expr, low: Expr, high: Expr, error: Expr) -> tuple:
    """How many pieces of the same width bring the upper and the lower sum closer together than the error."""
    x, small = _letter(e), _error(error)
    _ends(low, high)
    width = simplify(sub(high, low))
    if not letters(e):
        return num(1), [("The function is level, so the two sums are the same.", None)], "", None
    low, high = _stretch(e, x, low, high)
    d = _slope(e, x)
    found = Solutions(x) if is_zero(d) else between(_turning(d, x), low, high, False, False)
    values = [_value(e, x, p) for p in (low, high)]
    run = compile_real(e)
    turns = sorted(_size(p) for p in [*found.exact, *found.rounded, *_corners(e, d, x, low, high)])
    heights = [evalf(values[0]), *(run({x: t}) for t in turns), evalf(values[1])]
    climbs = [b - a for a, b in zip(heights, heights[1:])]
    if all(c >= -1e-12 for c in climbs) or all(c <= 1e-12 for c in climbs):
        change = simplify(sub(values[1], values[0]))
        change = change if evalf(change) >= 0 else simplify(neg(change))
        room = simplify(mul(change, width))
        steps = [(f"The function only goes one way. In each piece, the lowest and the highest value are at the ends, so the differences add up to the whole change, {_say(change)}.", None),
                 (f"With n pieces, the two sums are ({_say(room)})/n apart. That has to be below {_say(small)}.", None)]
        note = "One less isn't enough."
    else:
        most, _, _, more = _steepest(e, low, high)
        room = simplify(mul(most, power(width, num(2)))) if isinstance(most, Expr) else most * evalf(width) ** 2
        steps = [*more, (f"The slope never has a larger size than {_show(most)}. So in a piece of the width w, the lowest and the highest value are at most ({_show(most)})*w apart.", None),
                 (f"With n pieces, the two sums are at most ({_show(room)})/n apart. That has to be below {_say(small)}.", None)]
        note = "That's enough for sure. Often, fewer pieces do it, too."
    if isinstance(room, Expr) and is_num(room):
        n = math.floor(room.args[0] / small) + 1
    else:
        n = math.floor(_size(room) / float(small)) + 1
    return num(n), steps, note if n > 1 else "", None


def cut_sum(e: Expr, points: list[Expr], tags: list[Expr]) -> tuple:
    """A Riemann sum with your own cuts and your own place in each piece."""
    x, points = _letter(e), _increasing(points)
    if len(tags) != len(points) - 1:
        raise MathDomainError(f"{len(points)} cuts make {len(points) - 1} pieces, so this needs {len(points) - 1} places to look at.")
    rows, parts, widths = [], [], []
    for a, b, t in zip(points, points[1:], tags):
        _place(t)
        if not evalf(a) - 1e-12 <= evalf(t) <= evalf(b) + 1e-12:
            raise MathDomainError(f"{_say(t)} isn't between {_say(a)} and {_say(b)}.")
        v, width = _value(e, x, t), simplify(sub(b, a))
        if v is None:
            raise MathDomainError(f"There's no value at {x} = {_say(t)}.")
        widths.append(width)
        parts.append(_times(v, width))
        rows.append([_say(a), _say(b), _say(t), _show(v)])
    out, widest = _summed(parts), max(widths, key=evalf)
    steps = [("In each piece, take the width times the value at the place that you chose.", None), ("Add them up.", None)]
    return out, steps, f"The widest piece has the width {_say(widest)}. If the widest piece goes to 0, such sums go to the integral.", {"head": ["from", "to", "place", "value"], "rows": rows}


def popcorn_sum(n: int) -> tuple:
    """The upper sum of Thomae's function from 0 to 1 with n pieces of the same width."""
    if not 1 <= n <= MAX_POPCORN:
        raise MathLimitError(f"The number of pieces has to be from 1 to {MAX_POPCORN}.")
    counts: dict[int, int] = {}
    for k in range(n):
        a, b = Q(k, n), Q(k + 1, n)
        q = 1 if k in (0, n - 1) else min(a.denominator, b.denominator, _simplest(a, b).denominator)
        counts[q] = counts.get(q, 0) + 1
    total = sum((Q(c, q) for q, c in counts.items()), Q(0)) / n
    ordered = sorted(counts.items())
    table = {"head": ["highest value", "pieces"], "rows": [[_say(Q(1, q)), str(c)] for q, c in ordered[:8]]}
    steps = [("In each piece, the highest value is 1/q, where q is the smallest number below the line of all fractions in the piece.", None), (f"Add up these values, and divide by {n}.", None)]
    out = num(total) if total.denominator < LONG else float(decimal(float(total)))
    return out, steps, "The lower sum is always 0, because each piece has irrational numbers in it. The upper sum goes to 0, too, so the integral is 0.", table
