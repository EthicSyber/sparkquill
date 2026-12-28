"""Two lists that belong together: how they move, the line that fits best, what it misses, curves that fit, and how sure a forecast is.

Mirrors ``web/assets/js/core/math/connections.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a
note and a table. The first list is always x, and the second one y.
"""
from __future__ import annotations

import math

from ..errors import MathDomainError, MathLimitError, MathShapeError
from . import numbers as nt
from .algebra import simplify
from .chance import _less
from .data import _average, _is, _list, _short, _tree
from .distributions import _numbers
from .expr import HALF, TWO, Expr, add, decimal, div, evalf, is_zero, mul, num, power, sub
from .hypotheses import _t_end
from .samples import _both_ways, _ends, _figure, _inside, _level, _reach, _root, _rounded, _share, _whole
from .syntax import to_text

MAX_PAIRS = 200
MAX_ROWS = 30   # a longer list gets no table


class _Pairs:
    """Both means, and the sums of squares and products around them."""

    def __init__(self, xs: list[Expr], ys: list[Expr], least: int = 2, are_places: bool = False) -> None:
        if len(xs) < least:
            raise MathShapeError(f"This needs at least {'two' if least == 2 else 'three'} pairs.")
        if len(xs) > MAX_PAIRS:
            raise MathLimitError(f"At most {MAX_PAIRS} pairs fit here.")
        self.xs, self.ys, self.n, self.are_places = xs, ys, len(xs), are_places
        self.a, self.b = _average(xs), _average(ys)
        self.dx, self.dy = ([simplify(sub(v, m)) for v in vs] for vs, m in ((xs, self.a), (ys, self.b)))
        self.xx, self.xy, self.yy = (simplify(add(*(mul(p, q) for p, q in zip(u, v)))) for u, v in ((self.dx, self.dx), (self.dx, self.dy), (self.dy, self.dy)))

    def means(self) -> tuple:
        return "The means of both lists.", ("seq", _tree(self.a), _tree(self.b))

    def products(self) -> tuple:
        return f"For each pair, multiply how far {'the places of ' if self.are_places else ''}x and y are from their means. Add all of these.", _tree(self.xy)

    def squares(self, letter: str) -> tuple:
        return f"Square how far each {'place of ' if self.are_places else ''}{letter} is from its mean. Add all of these.", _tree(self.xx if letter == "x" else self.yy)

    def line(self) -> tuple[Expr, Expr]:
        if is_zero(self.xx):
            raise MathDomainError("All the x values are the same, so no line fits.")
        slope = simplify(div(self.xy, self.xx))
        return slope, simplify(sub(self.b, mul(slope, self.a)))

    def table(self) -> dict | None:
        """How far each pair is from the means, and both distances multiplied."""
        if self.n > MAX_ROWS:
            return None
        return {"head": ["x", "y", "x - mean", "y - mean", "product"], "rows": [[*map(_short, row), _short(simplify(mul(row[2], row[3])))] for row in zip(self.xs, self.ys, self.dx, self.dy)]}


def _at(slope: Expr, start: Expr, x: Expr) -> Expr:
    return simplify(add(mul(slope, x), start))


def _line_tree(slope: float, start: float, x=("sym", "x")):
    """``1.5x - 2`` with rounded numbers."""
    size = _figure(abs(slope))
    first = x if size == ("num", "1") and x[0] != "num" else ("mul", size, x)
    first = ("neg", first) if slope < 0 else first
    if _figure(start) == ("num", "0"):
        return first
    return ("add", first, _figure(start)) if start > 0 else _less(first, _figure(-start))


def _rounded_line(slope: Expr, start: Expr) -> str:
    """The note for a line that has fractions in it."""
    if all(decimal(evalf(v), 5) == decimal(evalf(v), 15) for v in (slope, start)):
        return ""
    return f"As decimals, that's about y = {to_text(_line_tree(evalf(slope), evalf(start)))}."


def together(xs: list[Expr], ys: list[Expr]) -> tuple:
    """The covariance: do both lists grow together?"""
    p = _Pairs(xs, ys)
    out = simplify(div(p.xy, num(p.n - 1)))
    return out, [p.means(), p.products(), (f"Divide by one less than the {p.n} pairs.", _is(("div", _tree(p.xy), _whole(p.n - 1)), _tree(out)))], _direction(p.xy), p.table()


def _direction(size: Expr) -> str:
    v = evalf(size)
    if is_zero(size):
        return "There's no line in it, neither up nor down. There may still be a curve."
    return "Above 0: where x is large, y tends to be large, too." if v > 0 else "Below 0: where x is large, y tends to be small."


def _never(p: _Pairs) -> None:
    if is_zero(p.xx) or is_zero(p.yy):
        raise MathDomainError("One list never changes, so there is no correlation.")


def _strength(p: _Pairs) -> tuple[Expr, tuple]:
    """The correlation, and the step that finds it."""
    r = simplify(div(p.xy, power(mul(p.xx, p.yy), HALF)))
    return r, ("Divide by the root of both sums of squares, multiplied.", _rounded(("div", _tree(p.xy), _root(("mul", _tree(p.xx), _tree(p.yy)))), evalf(r)))


def correlation(xs: list[Expr], ys: list[Expr]) -> tuple:
    """How closely both lists follow a line, from -1 to 1."""
    p = _Pairs(xs, ys)
    _never(p)
    r, last = _strength(p)
    return r, [p.means(), p.products(), p.squares("x"), p.squares("y"), last], _direction(p.xy), p.table()


def explained(xs: list[Expr], ys: list[Expr]) -> tuple:
    """The share of the spread in y that the line explains."""
    p = _Pairs(xs, ys)
    _never(p)
    out = simplify(div(power(p.xy, TWO), mul(p.xx, p.yy)))
    left = simplify(sub(p.yy, div(power(p.xy, TWO), p.xx)))
    return out, [p.squares("y"), ("Do the same with the gaps between each y and the line.", _tree(left)), ("What's the share that is gone?", _is(_less(_whole(1), ("div", _tree(left), _tree(p.yy))), _tree(out)))], "This is also the square of the correlation.", None


def _gaps(p: _Pairs, slope: Expr, start: Expr) -> tuple[list[Expr], dict | None]:
    on = [_at(slope, start, x) for x in p.xs]
    gaps = [simplify(sub(y, v)) for y, v in zip(p.ys, on)]
    table = {"head": ["x", "y", "on the line", "gap"], "rows": [[*map(_short, row)] for row in zip(p.xs, p.ys, on, gaps)]} if p.n <= MAX_ROWS else None
    return gaps, table


def _line_steps(p: _Pairs, slope: Expr, start: Expr) -> list[tuple]:
    return [p.means(), p.products(), p.squares("x"), ("Divide the first sum by the second one. That's the slope.", _is(("div", _tree(p.xy), _tree(p.xx)), _tree(slope))),
            ("The line goes through the point of both means. Go back from there to x = 0.", _is(_less(_tree(p.b), ("mul", _factor(slope), _factor(p.a))), _tree(start)))]


def _factor(v: Expr):
    """A number in a product: brackets around a negative one."""
    return _inside(_tree(v)) if evalf(v) < 0 else _tree(v)


def best_line(xs: list[Expr], ys: list[Expr]) -> tuple:
    """The line with the smallest sum of squared gaps. The value is its slope and its height at 0."""
    p = _Pairs(xs, ys)
    slope, start = p.line()
    return (slope, start), _line_steps(p, slope, start), _rounded_line(slope, start), _gaps(p, slope, start)[1]


def _line_step(slope: Expr, start: Expr) -> tuple:
    return "The line that fits best.", ("rel", "=" if not _rounded_line(slope, start) else "≈", ("sym", "y"), _line_tree(evalf(slope), evalf(start)))


def residuals(xs: list[Expr], ys: list[Expr]) -> tuple:
    """How far each y is above the line that fits best."""
    p = _Pairs(xs, ys)
    slope, start = p.line()
    gaps, table = _gaps(p, slope, start)
    return gaps, [_line_step(slope, start), ("For each pair, take y, less the height of the line there.", _list(gaps))], "They always add up to 0. Look for a pattern in them: if there is one, a line isn't the right shape.", table


def _outside(p: _Pairs, x: Expr) -> str:
    sizes = [evalf(v) for v in p.xs]
    if min(sizes) <= evalf(x) <= max(sizes):
        return ""
    return "That's outside your data, so nobody knows if the line still holds there."


def predict(xs: list[Expr], ys: list[Expr], x: Expr) -> tuple:
    """The height of the best line at x."""
    _numbers(x)
    p = _Pairs(xs, ys)
    slope, start = p.line()
    out = _at(slope, start, x)
    return out, [_line_step(slope, start), ("Put in the value for x.", _rounded(_line_tree(evalf(slope), evalf(start), _factor(x)), evalf(out)))], _outside(p, x), None


# --- ranks ----------------------------------------------------------------------

def _ranks(vs: list[Expr]) -> list[Expr]:
    """1 for the smallest value, and so on. Equal values share their places."""
    sizes = [evalf(v) for v in vs]
    return [num(2 * sum(b < a - 1e-12 for b in sizes) + sum(abs(b - a) <= 1e-12 for b in sizes) + 1, 2) for a in sizes]


def by_rank(xs: list[Expr], ys: list[Expr]) -> tuple:
    """The correlation of the places, and not of the values: does y always go up when x does?"""
    _Pairs(xs, ys)
    first, second = _ranks(xs), _ranks(ys)
    p = _Pairs(first, second, are_places=True)
    _never(p)
    r, last = _strength(p)
    table = {"head": ["x", "y", "place of x", "place of y"], "rows": [[*map(_short, row)] for row in zip(xs, ys, first, second)]} if p.n <= MAX_ROWS else None
    return r, [("Give each x its place, from the smallest to the largest. Equal ones share their places.", _list(first)), ("Do the same for y.", _list(second)), p.products(), p.squares("x"), p.squares("y"), last], _direction(p.xy), table


# --- could it be luck? ----------------------------------------------------------

def _noise(xs: list[Expr], ys: list[Expr]) -> tuple[_Pairs, Expr, Expr, float, list[tuple]]:
    """The line, and the usual size of a gap."""
    p = _Pairs(xs, ys, 3)
    slope, start = p.line()
    left = simplify(sub(p.yy, div(power(p.xy, TWO), p.xx)))
    if evalf(left) <= 1e-12 * max(1.0, evalf(p.yy)):
        raise MathDomainError("All the points are exactly on a line, so there are no gaps to go by.")
    size = math.sqrt(evalf(left) / (p.n - 2))
    return p, slope, start, size, [_line_step(slope, start), ("The usual size of a gap: add the squares of all the gaps, divide by two less than the number of pairs, and take the root.", _rounded(_root(("div", _figure(evalf(left)), _whole(p.n - 2))), size))]


def _slope_error(p: _Pairs, size: float) -> tuple[float, tuple]:
    error = size / math.sqrt(evalf(p.xx))
    return error, ("The standard error of the slope: divide by the root of the squares in x.", _rounded(("div", _figure(size), _root(_figure(evalf(p.xx)))), error))


def slope_test(xs: list[Expr], ys: list[Expr]) -> tuple:
    """Could this slope be luck, if x and y have nothing to do with each other?"""
    p, slope, _, size, steps = _noise(xs, ys)
    error, second = _slope_error(p, size)
    t = evalf(slope) / error
    return _t_end(t, p.n - 2, [*steps, second, ("How many standard errors is the slope away from 0?", _rounded(("div", _figure(evalf(slope)), _figure(error)), t))])


def _t_far(level: float, df: int) -> tuple[float, tuple]:
    t = nt.t_inverse((1 + level) / 2, df)
    return t, (f"The middle {_share(level)} of the t curve with {df} {'degree' if df == 1 else 'degrees'} of freedom go this many standard errors to each side.", _figure(t))


def slope_interval(xs: list[Expr], ys: list[Expr], level: Expr) -> tuple:
    """Where the true slope is, with this level."""
    sure = _level(level)
    p, slope, _, size, steps = _noise(xs, ys)
    error, second = _slope_error(p, size)
    t, third = _t_far(sure, p.n - 2)
    m = evalf(slope)
    low, high = m - t * error, m + t * error
    note = "0 is inside, so there may be no connection at all." if low <= 0 <= high else "0 is outside, so luck alone hardly explains the slope."
    return _ends(low, high), [*steps, second, third, _reach(t, error), _both_ways(_figure(m), m, t * error)], note, None


def forecast(xs: list[Expr], ys: list[Expr], x: Expr, level: Expr) -> tuple:
    """Where one new y will be at this x, and where the mean of all of them is."""
    _numbers(x)
    sure = _level(level)
    p, slope, start, size, steps = _noise(xs, ys)
    away = evalf(x) - evalf(p.a)
    share = 1 / p.n + away * away / evalf(p.xx)
    middle = evalf(_at(slope, start, x))
    mean_error, error = size * math.sqrt(share), size * math.sqrt(1 + share)
    t, third = _t_far(sure, p.n - 2)
    far = ("div", ("pow", _figure(away) if away >= 0 else _inside(_figure(away)), ("num", "2")), _figure(evalf(p.xx)))
    rows = [[words, *(decimal(v, 5) for v in (middle - t * e, middle + t * e))] for words, e in (("one new value", error), ("the mean there", mean_error))]
    return _ends(middle - t * error, middle + t * error), [
        *steps, ("The height of the line there.", _rounded(_line_tree(evalf(slope), evalf(start), _factor(x)), middle)),
        ("A new value has a gap of its own, and the line isn't sure either. It's less sure the further you go from the mean of x.", _rounded(("mul", _figure(size), _root(("add", _whole(1), ("div", _whole(1), _whole(p.n)), far))), error)),
        third, _reach(t, error), _both_ways(_figure(middle), middle, t * error)], _outside(p, x), {"head": ["Interval for", "from", "to"], "rows": rows}


# --- curves ---------------------------------------------------------------------

def _logs(vs: list[Expr], letter: str) -> list[float]:
    sizes = [evalf(v) for v in vs]
    if min(sizes) <= 0:
        raise MathDomainError(f"Every {letter} must be above 0, because this takes its logarithm.")
    return [math.log(v) for v in sizes]


def _fit(xs: list[float], ys: list[float]) -> tuple[float, float]:
    a, b = sum(xs) / len(xs), sum(ys) / len(ys)
    wide = sum((x - a) ** 2 for x in xs)
    if wide <= 1e-12 * max(1.0, a * a):
        raise MathDomainError("All the x values are the same, so no curve fits.")
    slope = sum((x - a) * (y - b) for x, y in zip(xs, ys)) / wide
    return slope, b - slope * a


def _in_list(vs: list[float]):
    return ("group", "[", "]", *map(_figure, vs))


def _ln(letter: str):
    return ("call", "ln", ("sym", letter))


def _power_of_e(v: float, out: float) -> tuple:
    return _rounded(("pow", ("const", "e"), _figure(v)), out)


def growth(xs: list[Expr], ys: list[Expr]) -> tuple:
    """The curve y = a·b^x: a straight line for the logarithms of y."""
    _Pairs(xs, ys)
    logs = _logs(ys, "y")
    slope, start = _fit([evalf(x) for x in xs], logs)
    a, b = math.exp(start), math.exp(slope)
    percent = decimal(abs(100 * (b - 1)), 4)
    note = f"With each step of 1 in x, y {'grows' if b >= 1 else 'shrinks'} by about {percent}%."
    return ("rel", "=", ("sym", "y"), ("mul", _figure(a), ("pow", _figure(b), ("sym", "x")))), [
        ("Take the logarithm of each y.", _in_list(logs)), ("The line that fits best for these logarithms.", ("rel", "≈", _ln("y"), _line_tree(slope, start))),
        ("Undo the logarithm.", ("seq", _power_of_e(start, a), _power_of_e(slope, b)))], note, None


def power_law(xs: list[Expr], ys: list[Expr]) -> tuple:
    """The curve y = a·x^b: a straight line for the logarithms of both."""
    _Pairs(xs, ys)
    first, second = _logs(xs, "x"), _logs(ys, "y")
    slope, start = _fit(first, second)
    a = math.exp(start)
    return ("rel", "=", ("sym", "y"), ("mul", _figure(a), ("pow", ("sym", "x"), _figure(slope)))), [
        ("Take the logarithm of each x, and of each y.", ("seq", _in_list(first), _in_list(second))), ("The line that fits best for these logarithms.", ("rel", "≈", _ln("y"), _line_tree(slope, start, _ln("x")))),
        ("Undo the logarithm. The slope becomes the exponent.", _power_of_e(start, a))], f"Twice the x gives about {decimal(2 ** slope, 4)} times the y.", None
