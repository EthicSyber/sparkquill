"""Graphs and shapes, written as a few lines of text. Mirrors ``web/assets/js/core/math/graph.js``.

::

    alt: A line with a slope and a starting height you can change.
    x: -5..5
    y: -5..5
    slider m = 1 (-3..3 step 0.5)
    slider b = 0 (-4..4)
    y = m*x + b
    point (0, b) "start"
    show "Slope" = m

``grid: none`` leaves out the axes and the grid, for shapes, and ``grid: polar`` draws circles and rays around 0. ``r = 1 + cos(t)`` is a curve in polar coordinates. ``slopes x - y`` draws the slopes of ``y' = x - y``, and ``follow x - y from (0, 1)`` the path along them. ``dots 3, 4, 4``, ``boxplot 3, 4, 4, 9 at 1``, ``histogram 3, 4, 4, 9 by 2`` and ``bars 5, 3 "red, blue"`` draw lists of numbers. ``tries 1/6 for 500 from k`` draws the share of hits while something is tried again and again. ``binomial 10, 1/2`` draws the chance of each number of hits as bars, ``bell 100, 15`` a bell curve, and ``from 85 to 115`` at the end fills only that part. ``student 9`` draws the t curve, and ``chisquare 3`` the chi-squared one. ``means 170, 2 for 200 from k`` draws the means of 200 samples as bars, and ``nets 170, 2, 1.96 for 20 from k`` an interval around each of 20 means. ``scatter (1, 2) (2, 4)`` draws pairs of numbers as dots, ``fit (1, 2) (2, 4) (3, 5)`` the line that fits them best, and ``gaps 2x to (1, 2) (2, 5)`` how far they are above or below a line. ``lattice (2, 1) (-1, 1)`` draws the grid that two arrows make, and ``flag (2, 1) (-1, 1)`` a small flag after a matrix with these columns has moved it. ``venn A and not B`` draws two sets as circles and fills the part where this is true. ``levels x*y at 1, 2, 3`` draws level curves, and ``arrows (y, -x)`` an arrow at many places. ``view: 30, 25`` makes a drawing in space, seen from 30 degrees to the side and 25 degrees above: points, segments, arrows, polygons and curves get three coordinates, ``surface x^2 - y^2 for x in -2..2, y in -2..2`` draws a surface, and ``axes 3`` the three axes. ``number line: -5..5`` in place of the two ranges gives a number line, with ``mark x > 2`` or ``mark x < -2 or x >= 3`` on it.

Python reads and checks the lines (:func:`parse_graph`), so a mistake is found by ``sparkquill check``. The website reads
them again and draws. Without scripts, and in the terminal, people get the ``alt`` text, so it is required.
"""
from __future__ import annotations

import math
import re
from fractions import Fraction
from typing import Any

from ..errors import GraphError, MathError, MathSyntaxError
from . import logic
from .expr import HALF, PI, Expr, add, div, evalf, fn, from_tree, letters, mul, neg, num, power, sub, sym
from .syntax import parse

MAX_GRAPH = 3000
MAX_LINES = 40
MAX_SLIDERS = 6
HELPERS = ("dist", "angle", "area")
MEASURES = ("mean", "median", "pstdev")   # of a list of numbers
MAX_VALUES = 200
MAX_BARS = 20
_NAME = re.compile(r"^[A-Z][0-9]?$")
_SLIDER = re.compile(r"^([a-z])[ ]*=[ ]*(.+?)[ ]*\((.+?)\.\.(.+?)(?:[ ]+step[ ]+(.+?))?\)$")
_NAMED = re.compile(r"^([A-Z][0-9]?)[ ]*=[ ]*(\(.*\))$")
_LABEL = re.compile(r'^(.*?)[ ]*"([^"]*)"$')
_FOR = re.compile(r"^(.*?)[ ]+for[ ]+(?:([a-z])[ ]+in[ ]+)?(.+?)\.\.(.+)$")
_POLAR = re.compile(r"^r[ ]*=[ ]*(.+)$")
_MARK = re.compile(r"^x[ ]*(<=|>=|=|<|>)[ ]*(.+)$")
_BETWEEN = re.compile(r"^(.+?)[ ]*(<=|<)[ ]*x[ ]*(<=|<)[ ]*(.+)$")
_KEYS = ("alt", "title", "x", "y", "xstep", "ystep", "size", "grid", "view", "number line")
_SHAPES = {"segment": (2, 2), "line": (2, 2), "vector": (2, 2), "polygon": (3, 12), "angle": (3, 3), "ray": (2, 2), "equal": (2, 2), "parallel": (2, 2)}
_FROM = re.compile(r"^(.+)[ ]+from[ ]+(.+)$")
_TRIES = re.compile(r"^(.+?)[ ]+for[ ]+(.+?)[ ]+from[ ]+(.+)$")
MAX_TRIES = 5000
_PART = re.compile(r"^(.+?)[ ]+from[ ]+(.+?)[ ]+to[ ]+(.+)$")
_SPREADS = {"binomial": 2, "geometric": 1, "poisson": 1, "bell": 2, "student": 1, "chisquare": 1}   # distributions, and how many numbers they need
MAX_HITS = 200
MAX_FREEDOM = 1000
_SAMPLES = {"means": 2, "nets": 3}   # many samples, and how many numbers they need
MAX_MEANS = 2000
MAX_NETS = 100
_CLOUDS = {"scatter": 1, "fit": 2, "gaps": 1}   # pairs of numbers as points, and how many they need
MAX_POINTS = 60
_AT = re.compile(r"^(.+)[ ]+at[ ]+(.+)$")
_DASHED = ("segment", "line", "ray", "curve", "r", "follow", "flag")   # what `dashed` can stand in front of
_OF = re.compile(r"^(.*?)[ ]*\bof[ ]+([23])$")
_CIRCLES = "ABC"
_FRAMES = {2: ([-3.4, 3.4], [-2.1, 2.1]), 3: ([-3.4, 3.4], [-3.0, 2.8])}   # what a drawing of 2 or 3 sets shows
MAX_LEVELS = 20
_WALLS = re.compile(r"^(.+?)[ ]+for[ ]+([a-z])[ ]+in[ ]+(.+?)\.\.(.+?),[ ]*([a-z])[ ]+in[ ]+(.+?)\.\.(.+)$")
_IN_SPACE = ("slider", "point", "segment", "line", "ray", "vector", "polygon", "curve", "text", "show", "surface", "axes", "dashed", "hollow")   # what a drawing in space can have
_LISTS = ("dots", "boxplot", "histogram", "bars")
_MARKS = ("angle", "equal", "parallel")   # can start with how many strokes the mark has


class _Reader:
    def __init__(self) -> None:
        self.points: list[str] = []
        self.sliders: list[dict[str, Any]] = []
        self.view: list[Expr] | None = None   # the two angles and the height factor of a drawing in space

    def expr(self, text: str, more: tuple[str, ...] = ()) -> Expr:
        e = from_tree(self._plain(parse(text, HELPERS + MEASURES, lists=MEASURES)))
        known = {*more, *(s["name"] for s in self.sliders), *(f"{p}_{c}" for p in ([] if self.view else self.points) for c in "xy")}
        for name in letters(e):
            if name not in known:
                raise MathSyntaxError(f'"{name}" is not known here.')
        return e

    def _plain(self, t):
        if t[0] == "call" and t[1] in HELPERS:
            if self.view:
                raise MathSyntaxError(f"{t[1]} doesn't work in a drawing in space.")
            ps = []
            for a in t[2:]:
                if a[0] != "sym" or a[1] not in self.points:
                    raise MathSyntaxError(f"{t[1]} needs the names of points.")
                ps.append((sym(a[1] + "_x"), sym(a[1] + "_y")))
            return ("value", _measure(t[1], ps))
        if t[0] == "call" and t[1] in MEASURES:
            return ("value", _of_list(t[1], [from_tree(self._plain(a)) for a in t[2:]]))
        return tuple(self._plain(x) if isinstance(x, tuple) else x for x in t)

    def values(self, text: str, most: int = MAX_VALUES) -> list[Expr]:
        out = [self.expr(p) for p in split_top(text)]
        if len(out) > most:
            raise MathSyntaxError(f"At most {most} numbers fit here.")
        return out

    def number(self, text: str) -> float:
        e = from_tree(parse(text))
        if letters(e):
            raise MathSyntaxError("This needs a plain number.")
        v = evalf(e)
        if v != v or abs(v) > 1e6:
            raise MathSyntaxError("Numbers in a graph go up to 1000000.")
        return v

    def span(self, text: str) -> list[float]:
        a, dots, b = text.partition("..")
        if not dots:
            raise MathSyntaxError("A range is written like -5..5.")
        out = [self.number(a), self.number(b)]
        if out[0] >= out[1]:
            raise MathSyntaxError("The first number of a range must be the smaller one.")
        return out

    def point(self, text: str) -> list[Expr]:
        """A name or ``(a, b)``."""
        text = text.strip(" ")
        if _NAME.match(text):
            if text not in self.points:
                raise MathSyntaxError(f'There is no point called "{text}" above this line.')
            return [sym(text + "_x"), sym(text + "_y")]
        if text[:1] == "(" and text[-1:] == ")":
            parts = split_top(text[1:-1])
            if len(parts) == (3 if self.view else 2):
                return self.seen([self.expr(p) for p in parts])
        if self.view:
            raise MathSyntaxError("A point in space is a name such as A, or three numbers such as (1, 2, 3).")
        raise MathSyntaxError("A point is a name such as A, or two numbers such as (1, 2).")


    def seen(self, place: list[Expr]) -> list[Expr]:
        """Where a place is on the page: in space, this depends on where you look from."""
        if not self.view:
            return place
        (x, y, z), (side, above, tall) = place, self.view
        a, b = (mul(v, PI, num(Fraction(1, 180))) for v in (side, above))
        near = add(mul(x, fn("cos", a)), mul(y, fn("sin", a)))
        return [sub(mul(y, fn("cos", a)), mul(x, fn("sin", a))), sub(mul(z, tall, fn("cos", b)), mul(near, fn("sin", b)))]


def _view(r: _Reader, text: str) -> list[Expr]:
    parts = split_top(text)
    if len(parts) not in (2, 3):
        raise MathSyntaxError("A view needs two angles in degrees, to the side and above: view: 30, 25. A third number stretches the heights.")
    if r.view or r.points:
        raise MathSyntaxError("There can be only one view, and it comes before the points.")
    return [r.expr(p) for p in parts] + [num(1)] * (3 - len(parts))


def _measure(name: str, ps: list) -> Expr:
    def gap(p, q):
        return sub(q[0], p[0]), sub(q[1], p[1])
    if len(ps) != (2 if name == "dist" else 3) and not (name == "area" and 3 <= len(ps) <= 12):
        raise MathSyntaxError(f"{name} needs {'2 points' if name == 'dist' else '3 points'}.")
    if name == "dist":
        x, y = gap(*ps)
        return power(add(mul(x, x), mul(y, y)), HALF)
    if name == "area":
        return fn("abs", mul(HALF, add(*(sub(mul(p[0], q[1]), mul(q[0], p[1])) for p, q in zip(ps, ps[1:] + ps[:1])))))
    (a, b), (c, d) = gap(ps[1], ps[0]), gap(ps[1], ps[2])
    size = mul(power(add(mul(a, a), mul(b, b)), HALF), power(add(mul(c, c), mul(d, d)), HALF))
    return mul(num(180), power(PI, num(-1)), fn("acos", div(add(mul(a, c), mul(b, d)), size)))


def _of_list(name: str, vs: list[Expr]) -> Expr:
    if not vs:
        raise MathSyntaxError(f"{name} needs a list of numbers.")
    if name == "median":
        return _median(vs)
    m = div(add(*vs), num(len(vs)))
    return m if name == "mean" else power(div(add(*(power(sub(v, m), num(2)) for v in vs)), num(len(vs))), HALF)


def _median(vs: list[Expr]) -> Expr:
    """The middle of a list in which one value can move: it goes along with it, but only from one neighbor to the other."""
    moving = [v for v in vs if letters(v)]
    still = sorted((v for v in vs if not letters(v)), key=evalf)
    if len(moving) > 1:
        raise MathSyntaxError("In a median, only one of the values can move.")
    if not moving:
        half = len(still) // 2
        return still[half] if len(still) % 2 else div(add(still[half - 1], still[half]), num(2))
    if not still:
        return moving[0]
    def held(low: Expr, high: Expr) -> Expr:
        return mul(HALF, add(fn("abs", sub(moving[0], low)), neg(fn("abs", sub(moving[0], high))), low, high))
    half = len(still) // 2
    if len(still) % 2 == 0:
        return held(still[half - 1], still[half])
    if len(still) == 1:
        return div(add(moving[0], still[0]), num(2))
    return mul(HALF, add(still[half], held(still[half - 1], still[half + 1])))


def split_top(text: str) -> list[str]:
    """``text`` at the commas that are outside every bracket."""
    out, cur, depth = [], "", 0
    for ch in text:
        depth += (ch in "([") - (ch in ")]")
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    return [*out, cur]


def _operands(text: str) -> list[str]:
    """``A (1, 2) B`` as three pieces."""
    out, cur, depth = [], "", 0
    for ch in text:
        if ch == " " and depth == 0:
            if cur:
                out.append(cur)
            cur = ""
            continue
        depth += (ch == "(") - (ch == ")")
        cur += ch
    return [*out, cur] if cur else out


def _list_item(r: _Reader, word: str, rest: str, label: str) -> dict[str, Any]:
    """Something drawn from a list of numbers."""
    if word == "dots":
        return {"kind": "dots", "values": r.values(rest), "label": label}
    if word == "boxplot":
        text, at, height = rest.partition(" at ")
        values = r.values(text)
        if len(values) < 2:
            raise MathSyntaxError("A box plot needs at least two numbers.")
        return {"kind": "boxplot", "values": values, "height": r.number(height) if at else 1.0, "label": label}
    if word == "histogram":
        text, by, width = rest.partition(" by ")
        if not by:
            raise MathSyntaxError("A histogram needs a width for its groups: histogram 3, 4, 4, 9 by 2.")
        values, size = r.values(text), r.expr(width)
        if not letters(size) and (evalf(size) <= 0 or any(not letters(v) and abs(evalf(v)) / evalf(size) > 1e6 for v in values)):
            raise MathSyntaxError("The width of a group must be above zero, and not too small.")
        return {"kind": "histogram", "values": values, "width": size, "label": label}
    values = r.values(rest, MAX_BARS)
    names = [n.strip(" ") for n in label.split(",")] if label else [""] * len(values)
    if len(names) != len(values):
        raise MathSyntaxError('Bars need one name for each number: bars 5, 3 "red, blue".')
    return {"kind": "bars", "values": values, "names": names, "label": ""}


def _part(r: _Reader, text: str) -> dict[str, Any]:
    """Part of a number line: each end with whether it counts, or None where the part goes on forever."""
    low = high = None
    low_in = high_in = False
    if m := _BETWEEN.match(text):
        low, low_in, high_in, high = r.expr(m.group(1)), m.group(2) == "<=", m.group(3) == "<=", r.expr(m.group(4))
    elif m := _MARK.match(text):
        op, e = m.group(1), r.expr(m.group(2))
        if op == "=" or op[0] == ">":
            low, low_in = e, op != ">"
        if op == "=" or op[0] == "<":
            high, high_in = e, op != "<"
    else:
        raise MathSyntaxError("A mark is written like: mark x > 2, or mark -1 <= x < 3.")
    return {"low": low, "high": high, "lowIn": low_in, "highIn": high_in}


def _spread(r: _Reader, word: str, rest: str, label: str) -> dict[str, Any]:
    """A distribution. With ``from`` and ``to``, only that part is filled, and with a label, its chance stands below the graph."""
    m = _PART.match(rest)
    of = [r.expr(p) for p in split_top(m.group(1) if m else rest)]
    if len(of) != _SPREADS[word]:
        raise MathSyntaxError({"binomial": "binomial needs the number of tries and the chance: binomial 10, 1/2.", "geometric": "geometric needs the chance of a hit: geometric 1/6.",
                               "poisson": "poisson needs the mean: poisson 3.", "bell": "bell needs the mean and the standard deviation: bell 100, 15.",
                               "student": "student needs the degrees of freedom: student 9.",
                               "chisquare": "chisquare needs the degrees of freedom: chisquare 3."}[word])
    first, last = (None if letters(v) else evalf(v) for v in (of[0], of[-1]))
    if word == "binomial" and first is not None and (first != math.floor(first) or not 1 <= first <= MAX_HITS):
        raise MathSyntaxError(f"The number of tries goes from 1 to {MAX_HITS}.")
    if word in ("binomial", "geometric") and last is not None and not 0 <= last <= 1:
        raise MathSyntaxError("A probability must be from 0 to 1.")
    if word == "poisson" and last is not None and not 0 < last <= MAX_HITS:
        raise MathSyntaxError(f"The mean must be above 0, and at most {MAX_HITS}.")
    if word == "bell" and last is not None and not last > 0:
        raise MathSyntaxError("A standard deviation must be above 0.")
    if word in ("student", "chisquare") and last is not None and not 0 < last <= MAX_FREEDOM:
        raise MathSyntaxError(f"The degrees of freedom must be above 0, and at most {MAX_FREEDOM}.")
    return {"kind": "spread", "name": word, "of": of, "part": [r.expr(m.group(2)), r.expr(m.group(3))] if m else None, "label": label}


def _samples(r: _Reader, word: str, rest: str, label: str) -> dict[str, Any]:
    """Many samples of a bell curve: their means as bars, or an interval around each of them."""
    m = _TRIES.match(rest)
    of = [r.expr(p) for p in split_top(m.group(1))] if m else []
    if len(of) != _SAMPLES[word]:
        raise MathSyntaxError({"means": "means needs the true mean, the standard error, how many samples, and a number for the luck: means 170, 2 for 200 from 1.",
                               "nets": "nets needs the true mean, the standard error, how many errors to go to each side, how many samples, and a number for the luck: nets 170, 2, 1.96 for 20 from 1."}[word])
    count, most = r.number(m.group(2)), {"means": MAX_MEANS, "nets": MAX_NETS}[word]
    if count != int(count) or not 5 <= count <= most:
        raise MathSyntaxError(f"The number of samples goes from 5 to {most}.")
    if any(not letters(v) and evalf(v) <= 0 for v in of[1:]):
        raise MathSyntaxError("A standard error must be above 0.")
    return {"kind": "samples", "name": word, "of": of, "count": int(count), "luck": r.expr(m.group(3)), "label": label}


def _cloud(r: _Reader, word: str, rest: str, label: str) -> dict[str, Any]:
    """Pairs of numbers: as dots, with the line that fits them best, or with their gaps to a line."""
    line = None
    if word == "gaps":
        text, to, rest = rest.partition(" to ")
        if not to:
            raise MathSyntaxError("gaps needs a line and points: gaps 2x + 1 to (1, 2) (2, 6).")
        line = r.expr(text, ("x",))
    ps = [r.point(p) for p in _operands(rest.strip(" "))]
    if not _CLOUDS[word] <= len(ps) <= MAX_POINTS:
        raise MathSyntaxError(f"{word} needs {_CLOUDS[word]} to {MAX_POINTS} points, with spaces between them.")
    return {"kind": word, "points": ps, "label": label, **({"value": line} if line is not None else {})}


def _item(r: _Reader, line: str) -> dict[str, Any]:
    label = ""
    m = _LABEL.match(line)
    if m and not line.startswith("show "):
        line, label = m.group(1), m.group(2)
        if len(label) > 60:
            raise MathSyntaxError("A label can have at most 60 characters.")
    word, _, rest = line.partition(" ")
    rest = rest.strip(" ")
    if word == "dashed":
        if rest.partition(" ")[0] not in _DASHED:
            raise MathSyntaxError("Only a segment, a line, a ray, a curve or a flag can be dashed.")
        return {**_item(r, rest), "label": label, "dashed": True}
    if word == "hollow":
        if rest.partition(" ")[0] != "point":
            raise MathSyntaxError("Only a point can be hollow.")
        return {**_item(r, rest), "label": label, "hollow": True}
    if r.view and word not in _IN_SPACE:
        raise MathSyntaxError(f'"{word}" does not work in a drawing in space.')
    if word in ("surface", "axes") and not r.view:
        raise MathSyntaxError(f"{word} needs a line such as view: 30, 25 above it.")
    if word == "surface":
        return _surface(r, rest, label)
    if word == "axes":
        size = [r.expr(p) for p in split_top(rest)]
        if len(size) not in (1, 3):
            raise MathSyntaxError("axes needs one length, or three of them: axes 3, 3, 5.")
        ends = [[v if i == k else num(0) for i in range(3)] for k, v in enumerate(size * 3 if len(size) == 1 else size)]
        return {"kind": "axes", "points": [r.seen(p) for p in ends], "label": ""}
    if word == "levels":
        m = _AT.match(rest)
        if not m:
            raise MathSyntaxError("Level curves need a function and its heights: levels x^2 + y^2 at 1, 4, 9.")
        return {"kind": "levels", "value": r.expr(m.group(1), ("x", "y")), "values": r.values(m.group(2), MAX_LEVELS), "label": label}
    if word == "arrows":
        parts = split_top(rest[1:-1]) if rest[:1] == "(" and rest[-1:] == ")" else []
        if len(parts) != 2:
            raise MathSyntaxError("Arrows need two functions of x and y: arrows (y, -x).")
        return {"kind": "arrows", "at": [r.expr(p, ("x", "y")) for p in parts], "label": label}
    if word == "slider":
        m = _SLIDER.match(rest)
        if not m or m.group(1) in "xyte" or m.group(1) == "i":
            raise MathSyntaxError("A slider is written like: slider m = 1 (-3..3 step 0.5), with one small letter that isn't x, y, t, e or i.")
        if len(r.sliders) >= MAX_SLIDERS:
            raise MathSyntaxError(f"At most {MAX_SLIDERS} sliders fit in one graph.")
        if any(s["name"] == m.group(1) for s in r.sliders):
            raise MathSyntaxError(f'There are two sliders called "{m.group(1)}".')
        low, high = r.span(f"{m.group(3)}..{m.group(4)}")
        step = r.number(m.group(5)) if m.group(5) else (high - low) / 100
        value = r.number(m.group(2))
        if not low <= value <= high or step <= 0 or (high - low) / step > 10000:
            raise MathSyntaxError("A slider starts inside its range, and its step is above zero.")
        r.sliders.append({"name": m.group(1), "value": value, "min": low, "max": high, "step": step})
        return {"kind": "slider", "name": m.group(1)}
    if word in ("point", "drag"):
        step = None
        if word == "drag" and " step " in rest:
            rest, _, s = rest.rpartition(" step ")
            step = r.number(s)
            if step <= 0:
                raise MathSyntaxError("A step must be above zero.")
        m = _NAMED.match(rest.strip(" "))
        if word == "drag" and not m:
            raise MathSyntaxError("A point to drag needs a name: drag A = (1, 2).")
        at = r.point(m.group(2) if m else rest)
        name = m.group(1) if m else ""
        if name:
            if name in r.points:
                raise MathSyntaxError(f'There are two points called "{name}".')
            r.points.append(name)
        if word == "drag" and any(letters(c) for c in at):
            raise MathSyntaxError("A point to drag starts at plain numbers.")
        return {"kind": word, "name": name, "at": at, "label": label, **({"step": step} if step else {})}
    if word == "mark":
        return {"kind": "mark", "parts": [_part(r, p) for p in rest.split(" or ")], "label": label}
    if word in _LISTS:
        return _list_item(r, word, rest, label)
    if word in _SHAPES:
        parts = _operands(rest)
        count = int(parts.pop(0)) if word in _MARKS and parts and parts[0] in ("1", "2", "3") else 1
        ps = [r.point(p) for p in parts]
        low, high = _SHAPES[word]
        if not low <= len(ps) <= high:
            raise MathSyntaxError(f"{word} needs {low if low == high else f'{low} to {high}'} points, with spaces between them.")
        return {"kind": word, "points": ps, "label": label, **({"count": count} if word in _MARKS else {})}
    if word == "circle":
        parts = _operands(rest)
        if len(parts) < 2:
            raise MathSyntaxError("A circle is written like: circle (0, 0) 2.")
        return {"kind": "circle", "at": r.point(parts[0]), "radius": r.expr(" ".join(parts[1:])), "label": label}
    if word == "slopes":
        return {"kind": "slopes", "value": r.expr(rest, ("x", "y")), "label": label}
    if word in _SPREADS:
        return _spread(r, word, rest, label)
    if word == "lattice":
        ps = [r.point(p) for p in _operands(rest.strip(" "))]
        if len(ps) != 2:
            raise MathSyntaxError("lattice needs two arrows, with a space between them: lattice (2, 1) (-1, 1).")
        return {"kind": word, "points": ps, "label": ""}
    if word == "flag":
        m = _AT.match(rest)
        ps = [r.point(p) for p in _operands((m.group(1) if m else rest).strip(" "))]
        if len(ps) != 2:
            raise MathSyntaxError("flag needs the places where (1, 0) and (0, 1) go: flag (2, 1) (-1, 1).")
        return {"kind": word, "points": ps, "label": label, **({"at": r.point(m.group(2))} if m else {})}
    if word == "venn":
        return _venn(rest.strip(" "), label)
    if word in _CLOUDS:
        return _cloud(r, word, rest, label)
    if word in _SAMPLES:
        return _samples(r, word, rest, label)
    if word == "tries":
        m = _TRIES.match(rest)
        if not m:
            raise MathSyntaxError("tries needs a chance, how many tries, and a number for the luck: tries 1/6 for 500 from 1.")
        count = r.number(m.group(2))
        if count != int(count) or not 10 <= count <= MAX_TRIES:
            raise MathSyntaxError(f"The number of tries goes from 10 to {MAX_TRIES}.")
        return {"kind": "tries", "chance": r.expr(m.group(1)), "count": int(count), "luck": r.expr(m.group(3)), "label": label}
    if word == "follow":
        m = _FROM.match(rest)
        if not m:
            raise MathSyntaxError("A path along slopes is written like: follow x - y from (0, 1).")
        return {"kind": "follow", "value": r.expr(m.group(1), ("x", "y")), "at": r.point(m.group(2)), "label": label}
    if word == "text":
        if not label:
            raise MathSyntaxError('Text is written like: text (1, 2) "words".')
        return {"kind": "text", "at": r.point(rest), "label": label}
    if word == "show":
        m = re.match(r'^"([^"]{1,60})"[ ]*=[ ]*(.+)$', rest)
        if not m:
            raise MathSyntaxError('A value to show is written like: show "Slope" = m.')
        return {"kind": "show", "label": m.group(1), "value": r.expr(m.group(2))}
    m = _FOR.match(line)
    span = None
    var = "x"
    if m:
        line, var = m.group(1), m.group(2) or "x"
        span = [r.expr(m.group(3)), r.expr(m.group(4))]
    if word == "curve":
        parts = split_top(line[5:].strip(" ")[1:-1]) if line[5:].strip(" ")[:1] == "(" else []
        if len(parts) != (3 if r.view else 2) or not span or var not in ("t", "x"):
            raise MathSyntaxError("A curve is written like: curve (cos(t), sin(t), t) for t in 0..2pi." if r.view else "A curve is written like: curve (cos(t), sin(t)) for t in 0..2pi.")
        return {"kind": "curve", "letter": var, "at": r.seen([r.expr(p, (var,)) for p in parts]), "span": span, "label": label}
    m = _POLAR.match(line)
    if m:
        if var not in ("t", "x"):
            raise MathSyntaxError("A curve around 0 is written like: r = 1 + cos(t) for t in 0..2pi.")
        size = r.expr(m.group(1), ("t",))
        at = [mul(size, fn(name, sym("t"))) for name in ("cos", "sin")]
        return {"kind": "curve", "letter": "t", "at": at, "span": span or [num(0), mul(num(2), PI)], "label": label}
    if word == "area":
        if not span:
            raise MathSyntaxError("An area is written like: area x^2 for 0..2.")
        return {"kind": "area", "value": r.expr(line[5:], ("x",)), "span": span, "label": label}
    m = re.match(r"^([xy])[ ]*(<=|>=|=|<|>)[ ]*(.+)$", line)
    if m:
        e = r.expr(m.group(3), ("x",) if m.group(1) == "y" else ())
        if m.group(2) == "=":
            return {"kind": "function" if m.group(1) == "y" else "vertical", "value": e, "label": label, **({"span": span} if span else {})}
        return {"kind": "shade", "axis": m.group(1), "op": m.group(2), "value": e, "label": label}
    raise MathSyntaxError(f'"{word}" does not start any line of a graph.')


def _surface(r: _Reader, rest: str, label: str) -> dict[str, Any]:
    """``z = f(x, y)``, or a surface given by three functions of u and v. The second range can use the first letter."""
    m = _WALLS.match(rest)
    if not m:
        raise MathSyntaxError("A surface is written like: surface x^2 - y^2 for x in -2..2, y in -2..2.")
    text, one, low, high, other, bottom, top = m.groups()
    parts = split_top(text[1:-1]) if text[0] == "(" and text[-1] == ")" else [text]
    if len(parts) == 1:
        parts = [text]   # a formula such as (x + y)(x - y)
    pair = ("x", "y") if len(parts) == 1 else ("u", "v")
    if len(parts) not in (1, 3) or {one, other} != {*pair}:
        raise MathSyntaxError("A surface is one function of x and y, or three functions of u and v: surface (cos(u), sin(u), v) for u in 0..2pi, v in 0..3.")
    at = [r.expr(p, pair) for p in parts]
    if len(parts) == 1:
        at = [sym("x"), sym("y"), at[0]]
    return {"kind": "surface", "letters": [one, other], "at": at, "span": [r.expr(low), r.expr(high)], "across": [r.expr(bottom, (one,)), r.expr(top, (one,))], "label": label}


def _venn(rest: str, label: str) -> dict[str, Any]:
    """Two or three sets as circles, and for each part whether it is filled. Part 5 = 1 + 4 is inside A and C, and part 0 is outside."""
    m = _OF.match(rest)
    words, count = (m.group(1), int(m.group(2))) if m else (rest, 0)
    if not words and not m:
        raise MathSyntaxError("venn needs what to fill, with the letters A, B and C: venn A and not B.")
    t = parse(words) if words else logic.FALSE
    names = logic.names_in(t)
    count = count or (3 if "C" in names else 2)
    if not names <= set(_CIRCLES[:count]):
        raise MathSyntaxError(f"The sets of this drawing are {'A and B' if count == 2 else 'A, B and C'}.")
    cells = [logic.truth(t, {name: bool(k >> i & 1) for i, name in enumerate(_CIRCLES)}) for k in range(2 ** count)]
    return {"kind": "venn", "count": count, "cells": cells, "label": label}


def parse_graph(text: str) -> dict[str, Any]:
    """The graph as data. Raises :class:`GraphError` with every line that has a problem."""
    if not isinstance(text, str) or len(text) > MAX_GRAPH:
        raise GraphError(f"A graph is text of at most {MAX_GRAPH} characters.")
    issues: list[dict[str, str]] = []
    out: dict[str, Any] = {"alt": "", "title": "", "x": [-10.0, 10.0], "y": [-10.0, 10.0], "equal": False, "line": False, "bare": False, "polar": False, "xstep": None, "ystep": None, "items": []}
    r = _Reader()
    lines = text.replace("\r\n", "\n").split("\n")
    count = 0
    for n, raw in enumerate(lines, 1):
        line = re.sub(r"[ \t]+", " ", raw).strip(" ")
        if not line or line[0] == "#":
            continue
        count += 1
        if count > MAX_LINES:
            issues.append({"path": f"line {n}", "message": f"a graph has at most {MAX_LINES} lines"})
            break
        try:
            key, colon, value = line.partition(":")
            if colon and key in _KEYS:
                value = value.strip(" ")
                if key in ("alt", "title"):
                    if len(value) > (500 if key == "alt" else 80):
                        raise MathSyntaxError("That is too long.")
                    out[key] = value
                elif key == "number line":
                    out["x"], out["y"], out["line"] = r.span(value), [-1.0, 1.0], True
                elif key in ("x", "y"):
                    out[key] = r.span(value)
                elif key == "view":
                    r.view = _view(r, value)
                    out["bare"] = out["equal"] = True
                elif key == "size":
                    if value != "equal":
                        raise MathSyntaxError("The only size is equal, for the same scale on both axes.")
                    out["equal"] = True
                elif key == "grid":
                    if value not in ("none", "polar"):
                        raise MathSyntaxError("The grid is none, for a drawing without axes, or polar, for circles and rays.")
                    out["bare" if value == "none" else "polar"] = out["equal"] = True
                else:
                    out[key] = r.expr(value)
                    if letters(out[key]) or evalf(out[key]) <= 0:
                        raise MathSyntaxError("A step must be a number above zero.")
                    if re.fullmatch(r"[0-9]*\.[0-9]+", value):  # written as a decimal, so the labels are decimals, too
                        out["decimal"] = [*out.get("decimal", []), key[0]]
                continue
            item = _item(r, line)
            if item["kind"] != "slider":
                out["items"].append(item)
        except MathError as err:
            issues.append({"path": f"line {n}", "message": f"{err.message}"})
    if any(i["kind"] == "mark" for i in out["items"]) and not out["line"]:
        issues.append({"path": "graph", "message": "needs a line such as number line: -5..5 for its marks"})
    if not out["alt"]:
        issues.append({"path": "alt", "message": "is missing: say in words what the graph shows"})
    if not out["items"]:
        issues.append({"path": "graph", "message": "has nothing to draw"})
    counts = {i["count"] for i in out["items"] if i["kind"] == "venn"}
    if len(counts) > 1:
        issues.append({"path": "graph", "message": "has two sets in one venn line and three in another: write of 3 after the shorter one"})
    elif counts:
        (out["x"], out["y"]), out["bare"], out["equal"] = map(list, _FRAMES[counts.pop()]), True, True
    if issues:
        raise GraphError("This graph can't be drawn.", issues)
    if r.view:
        out["view"] = r.view
    out["sliders"] = r.sliders
    out["points"] = r.points
    return out


def graph_problem(text: Any) -> str | None:
    """Why a graph can't be drawn, or None. The same words in Python and JavaScript."""
    try:
        parse_graph(text)
    except GraphError as err:
        if not err.issues:
            return err.message
        return "; ".join(f"{i['path']}: {i['message']}" for i in err.issues[:3])
    return None


def graph_data(g: dict[str, Any]) -> dict[str, Any]:
    """The graph with its expressions as text, for tests."""
    def plain(v: Any) -> Any:
        if isinstance(v, Expr):
            return str(v)
        if isinstance(v, list):
            return [plain(x) for x in v]
        if isinstance(v, dict):
            return {k: plain(x) for k, x in v.items()}
        return v
    return plain(g)


__all__ = ["graph_data", "graph_problem", "parse_graph"]
