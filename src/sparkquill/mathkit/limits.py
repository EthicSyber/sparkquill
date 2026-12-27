"""Limits with the steps, and what is built from them: values close by, halving, slopes and areas.

Mirrors ``web/assets/js/core/math/limits.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
"""
from __future__ import annotations

import math
from fractions import Fraction as Q

from ..errors import MathDomainError, MathError, MathLimitError, MathUnsolvedError
from . import calculus as ca
from . import series as se
from .algebra import NEG_INF, as_fraction, cancel_steps, coefficients, factor, pick_letter, poly_of, simplify, together
from .expr import (HALF, INF, MINUS, ONE, ZERO, Expr, add, compile_real, decimal, div, evalf, expand, has, is_num, is_zero, letters, mul, num,
                   power, same_value, sub, subs, sym, tree_of, walk)
from .syntax import to_text

SHOWN = 7           # figures of a decimal in a table
MAX_HALVES = 40
MAX_BARS = 1000
MAX_ROWS = 12
SIDES = {-1: "left", 1: "right"}


def _say(e: Expr) -> str:
    return to_text(tree_of(e))


def _over(top, low):
    return ("div", top, tree_of(low))


def _value_at(e: Expr, x: str, at: Expr) -> Expr | None:
    try:
        return simplify(subs(e, {x: at}))
    except (MathDomainError, MathLimitError):
        return None


def _number(run, x: str, v: float) -> str:
    try:
        return decimal(run({x: v}), SHOWN)
    except MathDomainError:
        return "undefined"


# --- limits -------------------------------------------------------------------

def _goes_to(e: Expr) -> str:
    return "grows without end" if e.key == INF.key else "falls without end" if e.key == NEG_INF.key else f"goes to {_say(e)}"


def limit(e: Expr, x: str, at: Expr, side: int = 0) -> tuple:
    """The limit, and how to get there by hand."""
    try:
        out = ca.limit(e, x, at, side)
    except MathDomainError as err:
        if side or err.message != ca.APART:
            raise
        ends = []
        for s in (-1, 1):
            try:
                ends.append(ca.limit(e, x, at, s))
            except MathError:
                raise err from None
        raise MathDomainError(f"There is no limit: from the left it {_goes_to(ends[0])}, and from the right it {_goes_to(ends[1])}.") from None
    if not has(e, x) or letters(at):
        return out, [], "", None
    if letters(e) != [x]:
        short = _without(*as_fraction(together(e)), x) if is_zero(at) else None
        return out, [] if short is None else [(f"Cancel the {x}.", tree_of(short)), (f"Let {x} go to 0.", tree_of(out))], "", None
    steps = _far(e, x, at, out) if has(at, "#inf") else _close(e, x, at, side, out)
    return out, steps or _on_the_way(e, x, at, side), "", None


def _far(e: Expr, x: str, at: Expr, out: Expr) -> list:
    """The steps for a fraction of polynomials far out."""
    top, low = as_fraction(together(e))
    a, b = poly_of(top, x), poly_of(low, x)
    if not a or not b:
        return []
    if len(b) == 1:
        return [("Far out, only the highest power counts.", tree_of(mul(num(a[-1] / b[0]), power(sym(x), num(len(a) - 1)))))]
    n = len(b) - 1
    bottom = power(sym(x), num(n))
    parts = [_fraction_sum([(c, i - n) for i, c in enumerate(p)], x) for p in (a, b)]
    first = (f"Divide everything above and below by {_say(bottom)}, the highest power below.", ("div", *parts))
    if has(out, "#inf"):
        return [first, (f"The bottom goes to {_say(num(b[-1]))}, and the top doesn't stop.", None)]
    return [first, (f"A number divided by a power of {x} goes to 0. This is left:", ("div", tree_of(num(a[n] if len(a) > n else 0)), tree_of(num(b[-1]))))]


def _fraction_sum(terms: list, x: str):
    """``3 + 2/x - 1/x^2``, the highest power first."""
    out = []
    for c, p in reversed(terms):
        if c:
            size = tree_of(num(abs(c))) if p <= 0 else tree_of(mul(num(abs(c)), power(sym(x), num(p))))
            part = size if p >= 0 else _over(size, power(sym(x), num(-p)))
            out.append(("neg", part) if c < 0 else part)
    return out[0] if len(out) == 1 else ("add", *out)


def _close(e: Expr, x: str, at: Expr, side: int, out: Expr) -> list:
    """The steps for a limit at a number."""
    here = _value_at(e, x, at)
    if here is not None and not has(here, "#inf") and same_value(here, out):
        return [(f"The graph has no gap at {x} = {_say(at)}, so put the number in.", tree_of(out))]
    top, low = as_fraction(e)
    steps = []
    if any(k.kind == "+" and any(letters(as_fraction(t)[1]) for t in k.args) for k in walk(e)):
        one = together(e)
        top, low = as_fraction(one)
        steps.append(("Write it as one fraction, and cancel what is the same.", tree_of(one)))
    above, below = _value_at(top, x, at), _value_at(low, x, at)
    if above is None or below is None:
        return []
    if not is_zero(below):
        return [*steps, (f"Now put in {x} = {_say(at)}.", tree_of(out))] if steps and same_value(div(above, below), out) else []
    if not is_zero(above):
        return [*steps, *_grows(x, at, out)]
    steps.append((f"Put in {x} = {_say(at)}, and it says 0/0. That can be anything, so the fraction has to change first.", None))
    short = None
    if poly_of(top, x) and poly_of(low, x):
        found = cancel_steps(div(top, low))[0]
        if found:
            short = simplify(div(top, low))
            steps.append(("Factor above and below.", _over(tree_of(factor(top)), factor(low))))
            steps.append((f"Cancel what is the same. Only {x} = {_say(at)} gets lost, and a limit doesn't look there.", tree_of(short)))
    else:
        made = ca.rationalized(div(top, low))
        if made and poly_of(expand(made[1]), x) or made and poly_of(expand(made[2]), x):
            longer, above, below = made
            steps.append((f"Multiply above and below by {_say(longer)}, so that the root disappears.", _over(tree_of(above), below)))
            short = simplify(div(above, below))
            if _value_at(short, x, at) is not None:
                steps.append(("Cancel what is the same.", tree_of(short)))
    if short is None:
        return []
    end = _value_at(short, x, at)
    if end is None:
        return [*steps, *_grows(x, at, out)] if has(out, "#inf") else []
    return [*steps, (f"Now put in {x} = {_say(at)}.", tree_of(end))] if same_value(end, out) else []


def _grows(x: str, at: Expr, out: Expr) -> list:
    sign = "above" if out.key == INF.key else "below"
    return [(f"At {x} = {_say(at)}, the bottom is 0 and the top isn't, so the values grow without end. Close by, they are {sign} 0.", None)]


def _places(at: float, side: int) -> list[float]:
    """Places on the way to ``at``, from each side that counts."""
    if abs(at) == math.inf:
        return [math.copysign(10.0 ** k, at) for k in (1, 2, 3, 4)]
    left, right = ([at + s * float(Q(1, 10 ** k)) for k in (1, 2, 3)] for s in (-1, 1))
    return left if side < 0 else right if side > 0 else [*left, *reversed(right)]


def _on_the_way(e: Expr, x: str, at: Expr, side: int) -> list:
    run = compile_real(e)
    seen = [(v, y) for v in _places(evalf(at), side or 1) if (y := _number(run, x, v)) != "undefined"]
    return [(f"Values on the way there: {'; '.join(f'{y} at {x} = {decimal(v)}' for v, y in seen)}.", None)] if seen else []


def near(e: Expr, at: Expr) -> tuple:
    """A table of the values close to a place, or far out."""
    x = pick_letter(e)
    run, there = compile_real(e), evalf(at)
    rows = [[decimal(v), _number(run, x, v)] for v in _places(there, 0)]
    if abs(there) != math.inf:
        here = _value_at(e, x, at)
        rows.insert(3, [decimal(there), "undefined" if here is None else decimal(evalf(here), SHOWN)])
    note = ""
    try:
        out = limit(e, x, at)[0]
    except MathDomainError as err:
        out, note = ("word", "none"), err.message
    except MathUnsolvedError:
        out = e
    return out, [], note, {"head": [x, _say(e)], "rows": rows}


# --- a zero between two places ------------------------------------------------

def bisect(e: Expr, low: Expr, high: Expr, times: int) -> tuple:
    """Halve the stretch where the sign changes, again and again."""
    x = pick_letter(e)
    if not is_num(low) or not is_num(high):
        raise MathDomainError("The two places have to be numbers.", hint="An example: bisect(x^2 - 2, 1, 2).")
    a, b = sorted((low.args[0], high.args[0]))
    if not 1 <= times <= MAX_HALVES:
        raise MathLimitError(f"The stretch can be halved from 1 to {MAX_HALVES} times.")
    run = compile_real(e)
    at = lambda q: run({x: evalf(num(q))})  # noqa: E731
    start, end = at(a), at(b)
    if start == 0 or end == 0:
        zero = a if start == 0 else b
        return num(zero), [], f"It is 0 at {x} = {_say(num(zero))} already.", None
    if (start > 0) == (end > 0):
        raise MathDomainError("The values at both ends have the same sign, so there may be no zero between them.", hint="Choose two places where one value is below 0 and the other one above.")
    rows, middle = [], a
    for _ in range(times):
        middle = (a + b) / 2
        y = at(middle)
        rows.append([decimal(evalf(num(q))) for q in (a, b, middle)] + [decimal(y, SHOWN)])
        if y == 0:
            return num(middle), [], f"It is exactly 0 at {x} = {_say(num(middle))}.", {"head": ["from", "to", "middle", "value there"], "rows": rows}
        a, b = (middle, b) if (y > 0) == (start > 0) else (a, middle)
    return evalf(num((a + b) / 2)), [], f"If the graph has no gap, a zero is between {decimal(evalf(num(a)))} and {decimal(evalf(num(b)))}.", {"head": ["from", "to", "middle", "value there"], "rows": rows}


# --- a slope from two places --------------------------------------------------

def _without(top: Expr, low: Expr, h: str) -> Expr | None:
    """A fraction of polynomials in ``h`` without the powers of ``h`` that both have."""
    a, b = coefficients(top, h), coefficients(low, h)
    if a is None or b is None:
        return None
    first = min(next((i for i, c in enumerate(cs) if not is_zero(c)), len(cs)) for cs in (a, b))
    above, below = (add(*(mul(c, power(sym(h), num(i))) for i, c in enumerate(cs[first:]))) for cs in (a, b))
    return div(above, below)


def difference_quotient(e: Expr, at: Expr | None = None) -> tuple:
    """The slope between two places that are ``h`` apart, and what it becomes as ``h`` goes to 0."""
    x = pick_letter(e)
    h = "h" if "h" not in letters(e) else next(n for n in "kdmn" if n not in letters(e))
    place = sym(x) if at is None else at
    if letters(place) not in ([], [x]):
        raise MathDomainError("The place has to be a number.")
    try:
        out = simplify(subs(ca.diff(e, x), {x: place}))
    except MathDomainError:
        raise MathDomainError(f"There is no slope at {x} = {_say(place)}.", hint="Perhaps the graph has a gap or a corner there, or it goes straight up.") from None
    further, here = expand(subs(e, {x: add(place, sym(h))})), simplify(subs(e, {x: place}))
    gap = simplify(expand(sub(further, here)))
    steps = [(f"Go {h} further:", tree_of(further)), (f"Subtract the value at {_say(place)}, and divide by {h}:", _over(tree_of(gap), sym(h)))]
    if is_zero(gap):
        return out, [steps[0], ("The value doesn't change, so the slope is 0.", None)], "", None
    top, low = as_fraction(together(div(gap, sym(h))))
    short = _without(top, low, h)
    why = f"Cancel the {h}."
    if short is None:
        made = ca.rationalized(div(top, low))
        if made:
            steps.append((f"Multiply above and below by {_say(made[0])}, so that the roots disappear above.", _over(tree_of(simplify(made[1])), made[2])))
            short = simplify(div(made[1], made[2]))
    elif letters(as_fraction(gap)[1]):
        why = f"Write it as one fraction, and cancel the {h}."
    end = None if short is None else _value_at(short, h, ZERO)
    if end is None or not same_value(end, out):
        return out, steps, f"Here the {h} can't be canceled with algebra alone. The result comes from the rules of calculus.", None
    return out, [*steps, (why, tree_of(short)), (f"Let {h} go to 0.", tree_of(out))], "", None


# --- an area from rectangles --------------------------------------------------

SHIFT = {-1: ZERO, 0: HALF, 1: ONE}  # where in its strip a rectangle takes its height: left, middle, right


def rectangles(e: Expr, a: Expr, b: Expr, n: Expr, side: int = 1) -> tuple:
    """The area under a curve with ``n`` rectangles of the same width, each as high as the curve at its left end, middle or right end."""
    names = letters(e)
    x = pick_letter(e) if names else "x"
    if letters(a) or letters(b) or evalf(a) >= evalf(b):
        raise MathDomainError("The area needs two numbers, the smaller one first.", hint="An example: rectangles(x^2, 0, 3, 6).")
    where = {-1: "left end", 0: "middle", 1: "right end"}[side]
    width = simplify(div(sub(b, a), n))
    if letters(n):
        return _any_number(e, x, a, n, width, side, where)
    if not is_num(n) or n.args[0].denominator != 1 or not 1 <= n.args[0] <= MAX_BARS:
        raise MathLimitError(f"There can be from 1 to {MAX_BARS} rectangles, or a letter such as n for any number of them.")
    count = int(n.args[0])
    places = [simplify(add(a, mul(add(num(k), SHIFT[side]), width))) for k in range(count)]
    poly = coefficients(e, x) is not None
    run = compile_real(e)
    real = [run({x: evalf(p)}) for p in places]  # a height that isn't real raises an error
    if poly or count <= MAX_ROWS:
        heights = [simplify(subs(e, {x: p})) for p in places]
        out = simplify(mul(width, add(*heights)))
    else:
        total = size = 0.0  # one by one: sum() rounds in another way from Python 3.12 on
        for y in real:
            total, size = total + y, size + abs(y)
        out = evalf(width) * total if abs(total) > 1e-12 * size else 0.0
    steps = [(f"Each rectangle is this wide: ({_say(b)} - {_say(a) if evalf(a) >= 0 else f'({_say(a)})'})/{count}", tree_of(width)),
             (f"Take each height at the {where}, add the heights, and multiply by the width.", tree_of(out) if isinstance(out, Expr) else None)]
    table = {"head": [x, "height"], "rows": [[_say(p), _say(v)] for p, v in zip(places, heights)]} if count <= MAX_ROWS else None
    return out, steps, "", table


def _any_number(e: Expr, x: str, a: Expr, n: Expr, width: Expr, side: int, where: str) -> tuple:
    k = next(c for c in "kjm" if c not in letters(n) and c != x)
    if coefficients(e, x) is None or n.kind != "s" or n.name == x or letters(e) not in ([], [x]):
        raise MathUnsolvedError("A formula for any number of rectangles needs a polynomial.", hint="An example: rectangles(x^2, 0, 3, n).")
    place = expand(add(a, mul(add(sym(k), MINUS, SHIFT[side]), width)))
    term = expand(mul(subs(e, {x: place}), width))
    out = se.closed_sum(term, k, 1, n)[0]
    end = ca.limit(out, n.name, INF)
    return out, [("Each rectangle is this wide:", tree_of(width)), (f"The {where} of rectangle number {k}:", tree_of(place)),
                 (f"The height there times the width is the area of rectangle number {k}:", tree_of(term)),
                 (f"Add them up for {k} from 1 to {_say(n)}.", tree_of(out))], f"As {_say(n)} grows without end, this goes to {_say(end)}, the exact area.", None


__all__ = ["SIDES", "bisect", "difference_quotient", "limit", "near", "rectangles"]
