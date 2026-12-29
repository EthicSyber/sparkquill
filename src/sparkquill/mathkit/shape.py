"""What a derivative says about a curve: where it climbs, bends and turns, its highest and lowest values, and the tools built from tangents.

Mirrors ``web/assets/js/core/math/shape.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
"""
from __future__ import annotations

from math import isinf

from ..errors import MathConvergenceError, MathDomainError, MathError, MathLimitError, MathUnsolvedError
from . import calculus as ca
from . import trig
from .algebra import Solutions, as_fraction, between, borders, equation, factor, pick_letter, range_tree, simplify, solve, solve_inequality
from .expr import (E, INF, ZERO, Expr, add, compile_real, decimal, div, evalf, expand, fn, has, is_zero, letters, mul, neg, num, power,
                   same_value, sub, subs, sym, tree_of, walk)
from .syntax import to_text

SHOWN = 7           # figures of a decimal in a table
MAX_TIMES = 50
MAX_ROUNDS = 8      # so often L'Hôpital's rule is used


def _say(v: Expr | float) -> str:
    return to_text(tree_of(v)) if isinstance(v, Expr) else decimal(v)


def _size(v: Expr | float) -> float:
    return evalf(v) if isinstance(v, Expr) else v


def _slope(e: Expr, x: str) -> Expr:
    return simplify(ca.diff(e, x))


def _value(e: Expr, x: str, at: Expr) -> Expr | None:
    """The value at a place, or None if there is none."""
    try:
        v = simplify(subs(e, {x: at}))
        return None if has(v, "#inf") else v
    except (MathDomainError, MathLimitError):
        return None


def _height(e: Expr, x: str, at: Expr | float) -> Expr | float | None:
    """The same for a place that may be a rounded number."""
    if isinstance(at, Expr):
        return _value(e, x, at)
    try:
        return evalf(e, {x: at})
    except MathDomainError:
        return None


# --- signs --------------------------------------------------------------------

def _joined(ranges: list, e: Expr, x: str) -> list:
    """Two ranges that meet at a place where the curve goes on are one."""
    out: list = []
    for r in ranges:
        if out and out[-1][1].key == r[0].key and not letters(r[0]) and _value(e, x, r[0]) is not None:
            before = out.pop()
            r = (before[0], r[1], before[2], r[3])
        out.append(r)
    return out


def _middle(low: Expr, high: Expr) -> float:
    """A number between two ends. One of them may be infinite."""
    a, b = (evalf(subs(p, {"n": ZERO})) for p in (low, high))
    return 0.0 if a == -b and isinf(b) else b - 1 if isinf(a) else a + 1 if isinf(b) else (a + b) / 2


def _on_curve(ranges: list, curve: Expr, x: str) -> list:
    """The parts of the ranges where the curve has a value: ``1/x`` is below 0 left of 0, but ``ln(x)`` has no slope there."""
    marks = [p for p, _ in borders((curve,), x)]
    run = compile_real(curve)
    out = []
    for low, high, low_in, high_in in ranges if marks else ():
        repeats = letters(low) or letters(high) or any(letters(p) for p in marks)
        cuts = [] if repeats else trig.in_range(marks, low, high, False, False)
        for a, b in zip([low, *cuts], [*cuts, high]):
            try:
                run({x: _middle(a, b)})
            except MathDomainError:
                continue
            out.append((a, b, low_in and a is low, high_in and b is high))
    return out if marks else ranges


def _signs(d: Expr, e: Expr, x: str, curve: Expr) -> tuple[list, list]:
    """Where ``d``, the derivative of ``e``, is above 0, and where it is below, as far as there is a curve."""
    if not has(d, x):
        whole = [(neg(INF), INF, False, False)]
        size = 0 if is_zero(d) else evalf(d)
        return (whole if size > 0 else []), (whole if size < 0 else [])
    up, down = (solve_inequality(d, ZERO, op, x) for op in "><")
    return tuple(_joined(_on_curve(s.ranges, curve, x), e, x) for s in (up, down))


def _range_text(x: str, r: tuple) -> str:
    whole = r[0].key == neg(INF).key and r[1].key == "#inf"
    return "everywhere" if whole else to_text(range_tree(("sym", x), *r))


def _ranges(x: str, ranges: list):
    """The ranges as one line."""
    s = Solutions(x, ranges=ranges)
    s.everything = len(ranges) == 1 and _range_text(x, ranges[0]) == "everywhere"
    return s if ranges else ("word", "nowhere")


def _first(r: tuple) -> float:
    return evalf(subs(r[0], {"n": ZERO}))


def _derivative_steps(d: Expr, x: str, say: str = "Take the derivative.") -> list:
    steps = [(say, tree_of(d))]
    f = factor(d) if letters(d) == [x] else d
    if f.key != d.key:
        steps.append(("Factor it, to see where it is 0.", tree_of(f)))
    return steps


def _zero_step(d: Expr, x: str, curve: Expr) -> tuple:
    zeros = solve(d, ZERO, x) if has(d, x) else None
    if zeros:
        zeros.exact = [p for p in zeros.exact if letters(p) or _value(curve, x, p) is not None]
    if zeros is None or not (zeros.exact or zeros.rounded or zeros.everything):
        return "It is never 0.", None
    return "It is 0 here:", zeros.tree()


def climbs(e: Expr) -> tuple:
    """Where a curve goes up, and in a table where it goes down."""
    x = pick_letter(e)
    d = _slope(e, x)
    up, down = _signs(d, e, x, e)
    steps = [*_derivative_steps(d, x), _zero_step(d, x, e), ("Between those places the sign stays the same, so test one number in each part.", None)]
    rows = sorted([(_first(r), [_range_text(x, r), sign, does]) for rs, sign, does in ((up, "above 0", "climbs"), (down, "below 0", "falls")) for r in rs])
    if not rows:
        return ("word", "nowhere"), steps[:1], "The curve is level everywhere.", None
    return _ranges(x, up), steps, "The curve climbs there." if up else "The curve never climbs.", {"head": [x, "derivative", "curve"], "rows": [r for _, r in rows]}


def bends(e: Expr) -> tuple:
    """The inflection points, and in a table which way the curve bends."""
    x = pick_letter(e)
    first = _slope(e, x)
    d = _slope(first, x)
    up, down = _signs(d, first, x, e)
    steps = [("Take the derivative.", tree_of(first)), *_derivative_steps(d, x, "Take the derivative once more."), _zero_step(d, x, e), ("Between those places the sign stays the same, so test one number in each part.", None)]
    rows = sorted([(_first(r), [_range_text(x, r), sign, does]) for rs, sign, does in ((up, "above 0", "upward"), (down, "below 0", "downward")) for r in rs])
    if not rows:
        return ("word", "none"), steps[:2], "A line doesn't bend.", None
    table = {"head": [x, "second derivative", "bends"], "rows": [r for _, r in rows]}
    if any(letters(r[0]) or letters(r[1]) for r in up + down):
        return solve(d, ZERO, x), steps, "There the curve changes the way it bends.", table
    ends = {r[1].key for r in up} & {r[0].key for r in down} | {r[1].key for r in down} & {r[0].key for r in up}
    places = {r[0].key: r[0] for r in up + down}
    found = sorted((places[k] for k in ends if _value(e, x, places[k]) is not None), key=evalf)
    if not found:
        return ("word", "none"), steps, "The bending changes only where the curve breaks." if up and down else "The curve never changes the way it bends.", table
    spots = ", ".join(f"({_say(p)}, {_say(_value(e, x, p))})" for p in found)
    return found, steps, f"Inflection point{'s' if len(found) > 1 else ''}: {spots}.", table


# --- highest and lowest --------------------------------------------------------

def _corners(e: Expr, d: Expr, x: str, *ends: Expr) -> list[Expr]:
    """Places where the slope has no value but the curve has one, between two ends if they are given."""
    found = [p for p, _ in borders((d,), x)]
    places = trig.in_range(found, *ends, False, False) if ends else [p for p in found if not letters(p)]
    return [p for p in places if _value(d, x, p) is None and _value(e, x, p) is not None]


def _turning(d: Expr, x: str) -> Solutions:
    found = solve(d, ZERO, x) if has(d, x) else Solutions(x, everything=is_zero(d))
    if found.everything:
        raise MathUnsolvedError("The curve is level everywhere, so every place would count.")
    return found


def extremes(e: Expr, x: str) -> list[tuple[Expr | float, Expr | float, str]]:
    """Hills and valleys: the place, the value there (floats when there is no exact one), and ``minimum``, ``maximum`` or ``flat``."""
    d = _slope(e, x)
    found = _turning(d, x)
    if found.periodic:
        raise MathUnsolvedError("There are endlessly many such points.", hint="Give two ends, such as extremes(sin(x), 0, 2pi).")
    corners = _corners(e, d, x)
    out = []
    run = compile_real(d)
    points = sorted([*((evalf(p), p) for p in [*found.exact, *corners]), *((v, v) for v in found.rounded)], key=lambda t: t[0])
    marks = [at for at, _ in points] + [evalf(p) for p, _ in borders((d, e), x) if not letters(p)]
    for at, p in points:
        gap = min([1.0, *(abs(at - m) for m in marks if m != at)]) / 2
        try:
            a, b = run({x: at - gap}), run({x: at + gap})
        except MathDomainError:
            a = b = 0.0
        kind = "minimum" if a < 0 < b else "maximum" if a > 0 > b else "flat"
        height = _height(e, x, p)
        if height is not None and (kind != "flat" or not any(p is c for c in corners)):
            out.append((p, height, kind))
    return out


def turning_points(e: Expr) -> tuple:
    """Hills and valleys, told step by step."""
    x = pick_letter(e)
    found = extremes(e, x)
    d = _slope(e, x)
    steps = [*_derivative_steps(d, x), _zero_step(d, x, e)]
    if any(isinstance(p, Expr) and _value(d, x, p) is None for p, _, _ in found):
        steps.append(("The curve has a corner or a tip where the derivative has no value. Such a place counts, too.", None))
    if not found:
        return ("word", "none"), steps, "There are no hills and no valleys.", None
    steps.append(("From plus to minus is a hill, and from minus to plus is a valley. Without a change of sign, it's neither.", None))
    return [p for p, _, _ in found], steps, "", {"head": [x, "value", "kind"], "rows": [[_say(p), _say(v), k] for p, v, k in found]}


def _stretch(e: Expr, x: str, a: Expr, b: Expr) -> tuple[Expr, Expr]:
    """Two ends in order, or an error if the curve breaks between them."""
    if letters(a) or letters(b) or has(a, "#inf") or has(b, "#inf"):
        raise MathDomainError("The two ends have to be numbers.", hint="An example: extremes(x^3 - 3x, -3, 2).")
    if same_value(a, b):
        raise MathDomainError("The two ends have to be different.")
    if len(letters(e)) > 1:
        raise MathDomainError(f"The value of {next(v for v in letters(e) if v != x)} is not known.", hint="Put a number in its place.")
    a, b = (a, b) if evalf(a) < evalf(b) else (b, a)
    inside = trig.in_range([p for p, _ in borders((e,), x)], a, b, False, False)
    for p in (a, *inside, b):
        if _value(e, x, p) is None:
            raise MathDomainError(f"The curve has no value at {x} = {_say(p)}, so it breaks there.")
    run = compile_real(e)
    ends = [evalf(p) for p in (a, *inside, b)]
    for p, q in zip(ends, ends[1:]):
        try:
            run({x: (p + q) / 2})
        except MathDomainError:
            raise MathDomainError(f"The curve has no value at {x} = {decimal((p + q) / 2)}, so it breaks between the two ends.") from None
    return a, b


def highest_and_lowest(e: Expr, a: Expr, b: Expr) -> tuple:
    """The smallest and the largest value between two ends."""
    x = pick_letter(e)
    a, b = _stretch(e, x, a, b)
    d = _slope(e, x)
    found = between(_turning(d, x), a, b, False, False)
    corners = _corners(e, d, x, a, b)
    places = [(a, "end"), *((p, "slope 0") for p in [*found.exact, *found.rounded]), *((p, "corner") for p in corners), (b, "end")]
    rows = sorted(((_size(p), p, _height(e, x, p), what) for p, what in places), key=lambda r: r[0])
    sizes = [_size(v) for _, _, v, _ in rows]
    near = 1e-9 * max(1e-6, *(abs(s) for s in sizes))
    small, large = min(sizes), max(sizes)
    is_low, is_high = ([s - small <= near for s in sizes], [large - s <= near for s in sizes])
    where = lambda marks: " and ".join(_say(r[1]) for r, m in zip(rows, marks) if m)  # noqa: E731
    out = [rows[is_low.index(True)][2], rows[is_high.index(True)][2]]
    table = {"head": [x, "value", "what"], "rows": [[_say(p), _say(v), what + (", lowest" if lo else ", highest" if hi else "")] for (_, p, v, what), lo, hi in zip(rows, is_low, is_high)]}
    steps = [*_derivative_steps(d, x), ("Between the ends, the slope is 0 here:", found.tree()) if found.exact or found.rounded else ("Between the ends, the slope is never 0.", None),
             *([("The curve has a corner or a tip where the derivative has no value. Such a place counts, too.", None)] if corners else []),
             ("Work out the value at each of these places and at both ends, and compare.", None)]
    return out, steps, f"The smallest value is {_say(out[0])}, at {x} = {where(is_low)}. The largest is {_say(out[1])}, at {x} = {where(is_high)}.", table


def mean_value(e: Expr, a: Expr, b: Expr) -> tuple:
    """Where the slope is as large as it is on average between two ends."""
    x = pick_letter(e)
    a, b = _stretch(e, x, a, b)
    low, high = simplify(subs(e, {x: a})), simplify(subs(e, {x: b}))
    m = simplify(div(sub(high, low), sub(b, a)))
    d = _slope(e, x)
    steps = [("The slope from end to end is the change of the value, divided by the change of the letter.", ("rel", "=", ("div", ("add", tree_of(high), ("neg", tree_of(low))), ("add", tree_of(b), ("neg", tree_of(a)))), tree_of(m))),
             ("Take the derivative.", tree_of(d)), ("Where is it equal to that slope?", equation(d, m))]
    found = between(solve(d, m, x), a, b, False, False) if has(d, x) else Solutions(x, ranges=[(a, b, False, False)])
    if not (found.exact or found.rounded or found.ranges):
        raise MathDomainError(f"No place in between has the slope {_say(m)}.", hint="The curve needs a slope everywhere between the ends. Look for a corner or a jump.")
    if found.ranges:
        return found, steps, "On a line, the slope is the same everywhere.", None
    return found, steps, f"There the tangent has the slope {_say(m)}, just like the line from end to end.", None


# --- tangents at work -----------------------------------------------------------

def _line_tree(y: Expr, m: Expr, x: str, at: Expr):
    """``2 + 1/4*(x - 4)`` without the parts that change nothing."""
    way = tree_of(sub(sym(x), at))
    part = way if m.key == "1" else ("mul", tree_of(m), way)
    return tree_of(y) if is_zero(m) else part if is_zero(y) else ("add", tree_of(y), part)


def linearize(e: Expr, at: Expr, value: Expr | None = None) -> tuple:
    """The tangent as a stand-in for the function, and what it says about a place close by."""
    x = pick_letter(e)
    y, d = _value(e, x, at), _slope(e, x)
    m = None if y is None else _value(d, x, at)
    if m is None:
        raise MathDomainError(f"The curve has no tangent with a slope at {x} = {_say(at)}.")
    line = simplify(expand(add(y, mul(m, sub(sym(x), at)))))
    steps = [(f"At {x} = {_say(at)}, the value is {_say(y)} and the slope is {_say(m)}.", None),
             ("Close to that place, the tangent is almost the curve: the value plus the slope times the way you go.", _line_tree(y, m, x, at))]
    if value is None:
        return line, steps, f"A good stand-in for {_say(e)} as long as {x} is close to {_say(at)}.", None
    out = simplify(subs(line, {x: value}))
    steps.append((f"Put in {x} = {_say(value)}.", tree_of(out)))
    true = compile_real(e)({x: evalf(value)})
    guess = evalf(out)
    return out, steps, f"The true value is about {decimal(true)}, so the tangent is off by {decimal(abs(true - guess), 3)}.", None


def newton(e: Expr, start: Expr, times: int) -> tuple:
    """Follow the tangent down to the axis, again and again."""
    x = pick_letter(e)
    if not 1 <= times <= MAX_TIMES:
        raise MathLimitError(f"The number of steps has to be from 1 to {MAX_TIMES}.")
    if letters(start):
        raise MathDomainError("The start has to be a number.", hint="An example: newton(x^2 - 2, 1).")
    d = _slope(e, x)
    run, slope = compile_real(e), compile_real(d)
    at, rows, settled, before, runs = evalf(start), [], False, float("inf"), False
    for k in range(times):
        try:
            y, m = run({x: at}), slope({x: at})
        except MathDomainError:
            raise MathConvergenceError(f"Step {k + 1} leads to {x} = {decimal(at, SHOWN)}, where the curve or its slope has no value.", hint="Start at another place.") from None
        if y == 0:
            settled = True
            break
        if m == 0:
            raise MathConvergenceError(f"The tangent at {x} = {decimal(at, SHOWN)} is level, so it never meets the axis.", hint="Start at another place.")
        new = at - y / m
        if abs(new) > 1e12:
            raise MathConvergenceError("The steps run away without end.", hint="Start closer to the zero.")
        tiny = abs(y) <= 1e-9 * max(1.0, abs(m))  # only what rounding has left over
        rows.append([str(k + 1), decimal(at), "about 0" if tiny else decimal(y, SHOWN), decimal(m, SHOWN), decimal(new)])
        settled, runs, before = abs(new - at) <= 1e-10 * max(1.0, abs(new)), abs(new - at) >= before, abs(new - at)
        at = new
        if settled:
            break
    steps = [("Each step goes down the tangent to the axis: take away the value divided by the slope.", ("add", ("sym", x), ("neg", ("div", tree_of(e), tree_of(d)))))]
    note = "The places have settled, so this is a zero." if settled else "The steps don't get any smaller. Start at another place." if runs else "The places still move a little. Take more steps to get closer."
    return at, steps, note, {"head": ["step", x, "value", "slope", "next"], "rows": rows} if rows else None


# --- L'Hôpital's rule -------------------------------------------------------------

def _end(e: Expr, x: str, at: Expr, side: int) -> Expr | None:
    try:
        return ca.limit(e, x, at, side)
    except MathError:
        return None


def _is_big(v: Expr | None) -> bool:
    return v is not None and has(v, "#inf")


def _undecided(top: Expr, low: Expr, x: str, at: Expr, side: int) -> str:
    """``0/0`` or ``inf/inf``, or nothing if the fraction can be decided."""
    a, b = _end(top, x, at, side), _end(low, x, at, side)
    if a is None or b is None:
        return ""
    return "0/0" if is_zero(a) and is_zero(b) else "infinity over infinity" if _is_big(a) and _is_big(b) else ""


def _as_quotient(e: Expr, x: str, at: Expr, side: int, steps: list) -> tuple[Expr, Expr]:
    """A product of something that goes to 0 and something that grows without end is a fraction, too."""
    top, low = as_fraction(e)
    if has(low, x) or e.kind != "*":
        return top, low
    ends = [(f, _end(f, x, at, side)) for f in e.args]
    small = mul(*(f for f, v in ends if v is not None and is_zero(v)))
    rest = mul(*(f for f, v in ends if v is None or not is_zero(v)))
    if small.key == "1" or not _is_big(_end(rest, x, at, side)):
        return top, low
    if any(k.kind == "f" for k in walk(small)):  # what is turned upside down should be the simpler one
        small, rest = rest, small
    top, low = rest, simplify(power(small, num(-1)))
    steps.append(("One factor goes to 0 and the other one grows without end. Write the product as a fraction.", ("div", tree_of(top), tree_of(low))))
    return top, low


def lhopital(e: Expr, x: str, at: Expr, side: int = 0) -> tuple:
    """A limit with derivatives above and below."""
    if has(at, "#inf"):
        side = 0
    steps: list = []
    if e.kind == "^" and has(e.args[0], x) and has(e.args[1], x):
        inner = simplify(mul(e.args[1], fn("ln", e.args[0])))
        steps.append((f"{x} is below and above. Take the logarithm first, and find the limit of that.", tree_of(inner)))
        found, more, _, _ = lhopital(inner, x, at, side)
        out = ca.limit(e, x, at, side)
        steps += more
        steps.append((f"The logarithm goes to {_say(found)}, so take e to that power.", tree_of(out) if has(found, "#inf") else ("rel", "=", ("pow", tree_of(E), tree_of(found)), tree_of(out))))
        return out, steps, "", None
    top, low = _as_quotient(e, x, at, side, steps)
    out = ca.limit(e, x, at, side)
    kind = _undecided(top, low, x, at, side) if has(low, x) else ""
    if not kind:
        raise MathDomainError(f"This isn't 0/0 or infinity over infinity, so the rule doesn't fit. The limit is {_say(out)}.", hint="An example: lhopital(sin(x)/x, x, 0).")
    for _ in range(MAX_ROUNDS):
        a, b = _slope(top, x), _slope(low, x)
        now = tree_of(a) if b.key == "1" else ("div", tree_of(a), tree_of(b))
        steps.append((f"It goes to {kind}. Take the derivative above and below, each on its own.", now))
        e = simplify(div(a, b))
        top, low = as_fraction(e)
        if not has(low, x):
            top, low = _as_quotient(e, x, at, side, [])
        if has(e, x) and to_text(tree_of(e)) != to_text(now):
            steps.append(("Simplify.", tree_of(e)))
        kind = _undecided(top, low, x, at, side) if has(low, x) else ""
        if not kind:
            steps.append((f"Now it can be decided: let {x} go to {_say(at)}.", tree_of(out)))
            return out, steps, "", None
    raise MathUnsolvedError("The rule goes around in circles here.", hint="Try limit, which knows other ways.")


__all__ = ["bends", "climbs", "extremes", "highest_and_lowest", "lhopital", "linearize", "mean_value", "newton", "turning_points"]
