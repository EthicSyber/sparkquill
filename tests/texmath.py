r"""Work out the TeX of a lesson with numbers for its letters, without SparkQuill's own math, so that both can be compared.

``value(r"\frac{|\vec{a} \times \vec{b}|}{2}", {"a>": (1, 2, 3), "b>": (0, 1, 0)})`` is a number. A letter with an arrow has ``>`` at the end
of its name, an index stands behind it (``x_0`` is ``"x0"``), and a tuple is a point or a vector. A matrix is a :class:`Grid`. The value of
a letter can be a function, so that ``f(x + h)`` and ``f'(x)`` work.
"""
from __future__ import annotations

import math
import re

from sparkquill.errors import MathError

_TOKEN = re.compile(r"\\(?:left|right)|\\vec\{(?P<vec>\w(?:_\w)?)\}|\\[A-Za-z]+|\\[;,]|(?P<num>\d+(?:\.\d+)?)|(?P<name>[A-Za-z]'*(?:_(?:\w|\{\w+\}))?)|\S")


class Grid(tuple):
    """A matrix: a tuple of rows. A vector next to one is a column."""

    def times(self, other) -> Grid:
        other = other if isinstance(other, Grid) else Grid((v,) for v in other)
        return Grid(tuple(sum(p * q for p, q in zip(row, column, strict=True)) for column in zip(*other)) for row in self)

    def det(self) -> float:
        assert all(len(r) == len(self) for r in self), "only a square matrix has a determinant"
        return self[0][0] if len(self) == 1 else sum((-1) ** j * v * Grid(r[:j] + r[j + 1:] for r in self[1:]).det() for j, v in enumerate(self[0]))

    def inverse(self) -> Grid:
        size, d = range(len(self)), self.det()
        small = lambda i, j: Grid(r[:j] + r[j + 1:] for k, r in enumerate(self) if k != i).det() if len(self) > 1 else 1  # noqa: E731
        return Grid(tuple((-1) ** (i + j) * small(i, j) / d for i in size) for j in size)

    def power(self, n: float) -> Grid:
        base, out = self if n > 0 else self.inverse(), Grid(tuple(float(i == j) for j in range(len(self))) for i in range(len(self)))
        for _ in range(round(abs(n))):
            out = out.times(base)
        return out


_FUNCTIONS = {r"\sin": math.sin, r"\cos": math.cos, r"\tan": math.tan, r"\ln": math.log, r"\det": Grid.det, r"\arcsin": math.asin, r"\arccos": math.acos,
              r"\arctan": math.atan}
_SKIP = {r"\left", r"\right", r"\;", r"\,", "&"}
_ENDS = {None, "+", "-", ")", "}", "]", ",", "=", r"\cdot", r"\times", ":", r"\cell", r"\row", r"\close"}
_TABLE = re.compile(r"\\begin\{(b|v)matrix\}(.*?)\\end\{\1matrix\}", re.S)


def _tables(tex: str) -> str:
    """Tables with signs of their own, so that a & outside of them can be left out. The bar before the right side is no column."""
    def one(m) -> str:
        inside = m[2].replace(r"\mid &", "").replace("&", r"\cell ").replace("\\\\", r"\row ")
        return rf"\{m[1]}table {inside}\close "
    return _TABLE.sub(one, tex.replace(r"\dfrac", r"\frac"))


def _alike(a, b) -> tuple:
    """A vector next to a matrix is written as a column."""
    column = lambda v: v if isinstance(v[0], tuple) else Grid((x,) for x in v)  # noqa: E731
    if isinstance(a, tuple) and isinstance(b, tuple) and isinstance(a, Grid) != isinstance(b, Grid):
        return (a, column(b)) if isinstance(a, Grid) else (column(a), b)
    return a, b


def _pairs(a, b, change):
    a, b = _alike(a, b)
    if isinstance(a, Grid) and isinstance(b, Grid):
        return Grid(tuple(change(p, q) for p, q in zip(r, s, strict=True)) for r, s in zip(a, b, strict=True))
    if isinstance(a, tuple) and isinstance(b, tuple) and len(a) == len(b):
        return tuple(change(p, q) for p, q in zip(a, b))
    assert not isinstance(a, tuple) and not isinstance(b, tuple), "a number can't be added to a vector"
    return change(a, b)


def _times(a, b, sign: str):
    if sign == r"\cdot" and isinstance(a, tuple) and isinstance(b, tuple) and isinstance(a, Grid) != isinstance(b, Grid):  # A times x, dot p
        a, b = (tuple(x for x, in v) if isinstance(v, Grid) else v for v in (a, b))
    elif sign == r"\cdot" and all(isinstance(v, Grid) and len(v) > 1 == len(v[0]) for v in (a, b)):  # A times x, dot A times y
        a, b = (tuple(x for x, in v) for v in (a, b))
    if isinstance(a, Grid) and isinstance(b, tuple):
        return a.times(b)
    if isinstance(b, Grid) and isinstance(a, tuple):  # a column times a row
        return Grid((v,) for v in a).times(b)
    if isinstance(b, Grid):
        return Grid(tuple(a * v for v in r) for r in b)
    if isinstance(a, Grid):
        return _times(b, a, sign)
    if isinstance(a, tuple) and isinstance(b, tuple):
        if sign == r"\times":
            return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
        assert sign == r"\cdot", "two vectors need a sign between them"
        return sum(p * q for p, q in zip(a, b, strict=True))
    if isinstance(a, tuple):
        a, b = b, a
    return tuple(a * v for v in b) if isinstance(b, tuple) else a * b


_SIGNS = (r"\cdot", r"\times", ":", "/")


class _Reader:
    def __init__(self, tex: str, places: dict):
        self.tokens = [(m[0], m) for m in _TOKEN.finditer(_tables(tex).replace("^{\\circ}", "^\\circ")) if m[0] not in _SKIP]
        self.at, self.places, self.bars = 0, places, 0

    def next(self) -> str | None:
        return self.tokens[self.at][0] if self.at < len(self.tokens) else None

    def take(self, wanted: str | None = None):
        assert self.next() is not None and wanted in (None, self.next()), f"{wanted} is missing before {self.next()}"
        self.at += 1
        return self.tokens[self.at - 1][1]

    def total(self):
        out = self.product()
        while self.next() in ("+", "-"):
            sign = 1 if self.take()[0] == "+" else -1
            out = _pairs(out, self.product(), lambda p, q, sign=sign: p + sign * q)
        return out

    def is_end(self) -> bool:
        return self.next() in _ENDS or self.next() == "|" and self.bars > 0

    def product(self):
        out = self.signed()
        while self.next() in _SIGNS or not self.is_end():
            sign = self.take()[0] if self.next() in _SIGNS else ""
            other = self.signed() if sign else self.power()
            out = _times(out, 1 / other if sign in (":", "/") else other, sign)
        return out

    def signed(self):
        if self.next() == "-":
            self.take()
            return _times(-1, self.signed(), "")
        return self.power()

    def power(self):
        out = self.atom()
        while self.next() in ("^", "!"):
            if self.take()[0] == "!":
                out = math.gamma(out + 1)
            elif self.next() == r"\circ":
                self.take()
                out = math.radians(out)
            elif isinstance(out, tuple) and self.next() == "T":
                self.take()
                out = Grid(zip(*out)) if isinstance(out, Grid) else Grid([out])
            else:
                n = self.atom()
                out = out.power(n) if isinstance(out, Grid) else out ** n
        return out

    def table(self) -> Grid:
        rows = [[self.total()]]
        while self.next() != r"\close":
            if self.take()[0] == r"\row":
                rows.append([])
            rows[-1].append(self.total())
        self.take()
        assert len({len(r) for r in rows}) == 1, "the rows aren't equally long"
        return Grid(map(tuple, rows))

    def braces(self):
        self.take("{")
        bars, self.bars = self.bars, 0
        out = self.total()
        self.bars = bars
        self.take("}")
        return out

    def atom(self):
        if self.next() == "{":
            return self.braces()
        m = self.take()
        if m["num"]:
            return float(m[0])
        if m["vec"]:
            return self.places[m["vec"].replace("_", "") + ">"]
        if m[0] in (r"\alpha", r"\beta", r"\theta"):
            return self.places[m[0][1:]]
        if m[0] == r"\pi":
            return math.pi
        if m["name"]:
            name = re.sub(r"[_{}]", "", m[0])
            found = math.e if name == "e" and "e" not in self.places else self.places[name]
            return found(self.atom()) if callable(found) else found
        if m[0] in (r"\btable", r"\vtable"):
            bars, self.bars = self.bars, 0
            out = self.table()
            self.bars = bars
            return out if m[0] == r"\btable" else out.det()
        if m[0] == r"\frac":
            above, below = self.braces(), self.braces()
            below = below[0][0] if isinstance(below, Grid) and len(below) == len(below[0]) == 1 else below  # a row times a column
            return _times(1 / below, above, "") if isinstance(above, tuple) else above / below
        if m[0] == r"\binom":
            above, below = self.braces(), round(self.braces())
            return math.prod(above - j for j in range(below)) / math.factorial(below)
        if m[0] == r"\sqrt":
            if self.next() == "[":
                self.take()
                order = self.atom()
                self.take("]")
                return self.braces() ** (1 / order)
            return math.sqrt(self.braces())
        if m[0] in _FUNCTIONS:
            return self.function(_FUNCTIONS[m[0]])
        if m[0] == "|":
            self.bars += 1
            out = self.total()
            self.bars -= 1
            self.take("|")
            out = tuple(x for x, in out) if isinstance(out, Grid) else out  # A times x is a column
            return math.hypot(*out) if isinstance(out, tuple) else abs(out)
        assert m[0] == "(", f"{m[0]} isn't expected here"
        bars, self.bars = self.bars, 0
        parts = [self.total()]
        while self.next() == ",":
            self.take()
            parts.append(self.total())
        self.bars = bars
        self.take(")")
        return tuple(parts) if len(parts) > 1 else parts[0]

    def function(self, f):
        raised = 1.0
        if self.next() == "^":
            self.take()
            raised = self.atom()
        if self.next() == "(":
            return f(self.atom()) ** raised
        inside = self.power()
        while not self.is_end() and self.next() not in (*_FUNCTIONS, "("):
            inside *= self.power()
        return f(inside) ** raised


def value(tex: str, places: dict | None = None):
    """What one side of an equation comes to."""
    reader = _Reader(tex, places or {})
    out = reader.total()
    assert reader.next() is None, f"{reader.next()} is left over in {tex}"
    return out


def letters(tex: str) -> set[str]:
    """The names of everything that needs a value."""
    found = set()
    for m in _TOKEN.finditer(_tables(tex).replace("^T", "")):
        if m["vec"]:
            found.add(m["vec"].replace("_", "") + ">")
        elif m[0] in (r"\alpha", r"\beta", r"\theta"):
            found.add(m[0][1:])
        elif m["name"] and m[0] != "e":
            found.add(re.sub(r"[_{}]", "", m[0]))
    return found


def is_near(a, b, room: float = 1e-7) -> bool:
    if isinstance(a, tuple) or isinstance(b, tuple):
        a, b = _alike(a, b)
        return isinstance(a, tuple) and isinstance(b, tuple) and len(a) == len(b) and all(is_near(p, q, room) for p, q in zip(a, b))
    return abs(a - b) <= room * max(1, abs(a), abs(b))


def zeros(gap, low: float = -20, high: float = 20, steps: int = 1601) -> list[float]:
    """Where a function changes its sign or touches 0. ``steps`` is odd, so that whole numbers aren't hit exactly."""
    def safe(x: float) -> float:
        try:
            return gap(x)
        except (MathError, ValueError, ZeroDivisionError, OverflowError):
            return math.nan

    out, places = [], [low + (high - low) * i / steps for i in range(steps + 1)]
    ys = [None if math.isnan(y) else y for y in map(safe, places)]
    for i, (a, b) in enumerate(zip(ys, ys[1:])):
        if a is None or b is None or a * b > 0:
            continue
        lo, hi = places[i], places[i + 1]
        for _ in range(50):
            middle = (lo + hi) / 2
            lo, hi = (middle, hi) if safe(middle) * a > 0 else (lo, middle)
        if abs(safe(lo)) < 1e-6 * max(1, abs(a), abs(b)):
            out.append(lo)
    for i in range(1, len(places) - 1):  # it touches 0 without crossing
        a, y, b = ys[i - 1:i + 2]
        if None in (a, y, b) or a * y <= 0 or y * b <= 0 or not abs(y) <= min(abs(a), abs(b)):
            continue
        lo, hi = places[i - 1], places[i + 1]
        for _ in range(80):
            p, q = lo + (hi - lo) / 3, hi - (hi - lo) / 3
            lo, hi = (lo, q) if abs(safe(p)) < abs(safe(q)) else (p, hi)
        if abs(safe(lo)) < 1e-9 * max(1, abs(a), abs(b)):
            out.append(lo)
    return sorted(out)
