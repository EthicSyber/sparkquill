"""The lessons about continuity: every practice answer worked out again, without the math tools.

Deltas are found by walking away from the place, gaps by looking at values close to it, and sets by testing
points around their edges.
"""
import itertools
import math
import re
from fractions import Fraction as Q

import pytest

from .test_math_lessons import REAL
from .test_surface_lessons import body, check_answers
from .test_symmetry_lessons import yes
from .texmath import value

LESSONS = [p for p in REAL if 32 <= int(p.name[:2]) <= 47]
INF = math.inf


def largest_delta(f, at: float, eps: float, goal: float | None = None) -> float:
    """Walk away from the place in both directions until a value is too far off, then look closer."""
    goal = f(at) if goal is None else goal

    def fine(x: float) -> bool:
        try:
            return abs(f(x) - goal) < eps
        except (ValueError, ZeroDivisionError):
            return True

    out = INF
    for way in (-1, 1):
        d = step = min(eps, 1.0) / 200
        while fine(at + way * d) and d < 60:
            d += step
        low, high = d - step, d
        for _ in range(80):
            m = (low + high) / 2
            low, high = (m, high) if fine(at + way * m) else (low, m)
        if d < 60:
            out = min(out, high)
    return out


def limit(f, at: float, way: int = 1, places: int = 4) -> float:
    return round(f(at + way * 1e-7), places)


def kind(f) -> str:
    """The kind of gap at 0, from values close to it."""
    sides = [[f(way / (977.3 * k + 12345.6)) for k in range(1, 400)] for way in (-1, 1)]
    if any(abs(f(way * 1e-7)) > 1e5 for way in (-1, 1)):
        return "a pole"
    if any(max(ys[-200:]) - min(ys[-200:]) > 0.5 for ys in sides):
        return "a wild gap"
    return "a jump" if abs(f(1e-7) - f(-1e-7)) > 0.1 else "a hole"


def thomae(x) -> Q:
    return Q(1, x.denominator) if isinstance(x, Q) else Q(0)


def stairs(x: Q, depth: int = 60) -> Q:
    """The staircase is half as high on the left third, flat in the middle, and starts from 1/2 on the right."""
    if depth == 0:
        return Q(0)
    if x <= Q(1, 3):
        return stairs(3 * x, depth - 1) / 2 if x else Q(0)
    return Q(1, 2) if x < Q(2, 3) else Q(1, 2) + (stairs(3 * x - 2, depth - 1) / 2 if x < 1 else Q(1, 2))


# --- sets ----------------------------------------------------------------------

ROOM = [1e-9]     # two numbers this close count as the same


def _less(a: float, b: float, same: bool) -> bool:
    return a <= b + ROOM[0] if same else a < b - ROOM[0]


def _member(part: str):
    if m := re.fullmatch(r"([(\[])(.+?), (.+?)([)\]])", part):
        low, high = (float(t.replace(r"\infty", "inf")) for t in m.group(2, 3))
        return lambda x: _less(low, x, m[1] == "[") and _less(x, high, m[4] == "]")
    if m := re.fullmatch(r"\\\{x : (.+)\\\}", part):
        words = re.split(r" (<|>|=|\\le|\\ge|\\ne) ", m[1])
        tests = {"<": lambda a, b: _less(a, b, False), ">": lambda a, b: _less(b, a, False), r"\le": lambda a, b: _less(a, b, True),
                 r"\ge": lambda a, b: _less(b, a, True), "=": lambda a, b: abs(a - b) < 1e-9, r"\ne": lambda a, b: abs(a - b) > 1e-9}
        at = lambda t, x: x ** int(t[2:] or 1) if t.startswith("x^") else x if t == "x" else float(t)  # noqa: E731
        return lambda x: all(tests[words[i]](at(words[i - 1], x), at(words[i + 1], x)) for i in range(1, len(words), 2))
    points = {float(t) for t in part.strip("\\{}").split(", ")}
    return lambda x: any(abs(x - p) < 1e-9 for p in points)


def open_closed(tex: str) -> tuple[int, int, int]:
    """Whether a set is open, closed and bounded, from the points around its edges."""
    parts = [_member(p) for p in tex.split(r" \cup ")]
    has = lambda x: any(p(x) for p in parts)  # noqa: E731
    edges, grid = [], [k / 24 for k in range(-480, 481)]
    for a, b in itertools.pairwise(grid):
        near = [has(a - 1e-4), has(a), has(a + 1e-4)]
        if len(set(near)) > 1:
            edges.append(near[1])
        low, high = a + 1e-4, b - 1e-4
        if has(low) != has(high):
            first = has(low)
            ROOM[0] = 0
            for _ in range(60):
                m = (low + high) / 2
                low, high = (m, high) if has(m) == first else (low, m)
            ROOM[0] = 1e-9
            edges.append(has((low + high) / 2))
    return int(not any(edges)), int(all(edges)), int(not has(-20) and not has(20))


def has_sure_zero(f) -> bool:
    """A change of sign from 0 to 1, and no large step in between."""
    ys = [f(k / 997) for k in range(998)]
    return ys[0] * ys[-1] < 0 and max(abs(b - a) for a, b in itertools.pairwise(ys)) < 0.5


def is_uniform(tex: str, where: str) -> bool:
    """Whether steps of 0.0001 never change the value much, also far out and close to an open end."""
    low, high = (float(t.replace(r"\infty", "inf")) for t in re.fullmatch(r"[(\[](.+), (.+)[)\]]", where).groups())
    tiny = 1e-4
    a, b = max(low, -1e5), min(high, 1e5)
    places = [a + (b - a) * k / 500 for k in range(1, 500)] + [a + tiny * k / 7 for k in range(1, 200)]
    try:
        return max(abs(value(tex, {"x": x + tiny}) - value(tex, {"x": x})) for x in places if x + tiny <= b) < 0.2
    except OverflowError:
        return False


# --- the practice --------------------------------------------------------------

def steepest(f, low: float, high: float) -> Q:
    n = 4000
    ys = [f(low + (high - low) * k / n) for k in range(n + 1)]
    return Q(max(abs(b - a) for a, b in itertools.pairwise(ys)) * n / (high - low)).limit_denominator(9)


def climbs(f, low: float, high: float) -> bool:
    ys = [f(low + (high - low) * k / 997) for k in range(998)]
    return ys == sorted(ys) and len(set(ys)) == 998 or ys == sorted(ys, reverse=True) and len(set(ys)) == 998


exact = lambda x, most=2000: Q(x).limit_denominator(most)  # noqa: E731
high_places = {Q(p, q) for q in range(1, 5) for p in range(q + 1)}
root = math.sqrt
sine, cosine = (lambda x: math.sin(1 / x)), (lambda x: math.cos(1 / x))
fits = lambda ok: "Yes" if ok else "No"  # noqa: E731


def swinging(k: int) -> float:
    return round(math.sin(2 * math.pi * k + 3 * math.pi / 2), 6)


def go(g, x, times: int):
    for _ in range(times):
        x = g(x)
    return x


TRUE = {
    32: [limit(lambda x: (x * x - 9) / (x - 3), 3), limit(lambda x: (x * x + 5 * x) / x, 0), limit(lambda x: abs(x) / x, 0), limit(lambda x: abs(x) / x, 0, -1), exact(largest_delta(lambda x: 5 * x, 2, 0.1)),
         exact(largest_delta(lambda x: (x * x - 4) / (x - 2), 2, 0.01, 4)), min(0.3, 0.2), limit(lambda x: x, 0), "No"],
    33: [exact(largest_delta(lambda x: 4 * x + 1, 2, 0.1)), exact(largest_delta(lambda x: x / 2 - 3, 2, 0.1)), exact(largest_delta(lambda x: 7 - 5 * x, 2, 1)), "True", "False", "False", "True",
         fits(all(abs(y - 0) < 3 for y in (1, -1))), "Any one" if largest_delta(lambda x: 10, 1, 1e-9 + 0.1) == INF else "?"],
    34: [5 + 1 + 5, 0 + 1 + 1, 10 + 1 + 10, min(Q(1), Q(1, 10) / 11), min(Q(1), Q(22, 11)), 3 * Q(1, 10), Q(1, 4 * 2), yes(largest_delta(lambda x: x * x, 30, 0.1) < largest_delta(lambda x: x * x, 3, 0.1)), exact(largest_delta(root, 0, 0.1))],
    35: [limit(lambda x: (x * x - 25) / (x - 5), 5), limit(lambda x: x ** 3 / x, 0), exact(limit(lambda x: (root(x) - 1) / (x - 1), 1)), 4 - 1, Q(9, 3), round(math.cos(0)), Q(10, 2), "Yes", "Yes"],
    36: [round((3 + 1e-9) ** 2 + 1, 6), round(root(9 + 1e-9), 6), round(math.cos(1e-9), 6), swinging(5), 1, -1, "No", "No", round(go(lambda x: root(x + 6), 1, 99), 9)],
    37: ["Yes", "Yes", yes(abs(1 / ((1 + 1e-7) ** 2 - 1)) < 100), "Yes", "Yes", next(x for x in range(1, 20) if x * x == 9), Q(1, 10) / 2, Q(1, 10) / 2 / 3, (3 + 8 + abs(3 - 8)) // 2],
    38: [kind(lambda x: x * x / x).capitalize(), kind(lambda x: 1 / x ** 2).capitalize(), {"a wild gap": "Wild"}[kind(cosine)], kind(lambda x: x * x * cosine(x)).capitalize(), kind(lambda x: (x + abs(x)) / x).capitalize(),
         limit(lambda x: (x + abs(x)) / x, 0) - limit(lambda x: (x + abs(x)) / x, 0, -1), 10 // 1, "No", "No"],
    39: [thomae(Q(4, 6)), thomae(Q("0.35")), thomae(math.pi), thomae(Q(5)), sum(thomae(x) >= Q(1, 4) for x in high_places), 0, "Yes", "No", "Yes"],
    40: ["Open", "Neither", "Closed", "Closed", "Open", "Neither", Q("0.8") if Q("0.8") < Q("0.2") else Q("0.2"), 0, "Yes"],
    41: [yes(open_closed("[2, 7]")[1:] == (1, 1)), yes(open_closed("(2, 7]")[1:] == (1, 1)), yes(open_closed(r"\{x : x \ge 0\}")[1:] == (1, 1)), "Yes", "No", "Yes",
         next(n for n in range(1, 5) if any(all(any(a < x / 100 < b for a, b in some) for x in range(101)) for some in itertools.combinations([(-0.1, 0.4), (0.3, 0.6), (0.2, 0.7), (0.5, 1.2)], n))), Q(1, 50), "No"],
    42: [yes((1 - 1 - 1) * (8 - 2 - 1) < 0), "No", yes((4 - 1) * (4 - 1) < 0), yes(math.cos(0) * (math.cos(1) - 1) < 0), Q(3, 2) if Q(27, 8) - Q(3, 2) - 1 > 0 else 2, Q(1, 2 ** 10), len(range(-4, 4)), Q(1, 2), "No"],
    43: ["Yes", "No", "No", "No", max(x * (4 - x) for x in (Q(k, 8) for k in range(25))), 9, "No", max(ys := [x * x - 4 * x for x in (Q(k, 8) for k in range(41))]) - min(ys), min(x * x + Q(1, 2) for x in (Q(k, 8) for k in range(-8, 9)))],
    45: [steepest(lambda x: 4 * x - 7, -5, 5), round(steepest(lambda x: x * x, 0, 5), 1), round(steepest(lambda x: 1 / x, 1, 10), 1), steepest(math.sin, -7, 7), steepest(lambda x: abs(x) + 2 * x, -1, 1),
         Q(1, 10) / 20, 5 + 3 * 4, yes(steepest(root, 1, 4) <= 1), Q(1, 10) ** 2],
    46: [yes(climbs(lambda x: x ** 3, -9, 9)), yes(climbs(lambda x: x * x, -1, 1)), yes(climbs(math.cos, 0, math.pi)), yes(climbs(lambda x: x + math.sin(x), -20, 20)), stairs(Q(1, 2)), stairs(Q(1, 9)), stairs(Q(8, 9)), exact(stairs(Q(3, 4))),
         next(x for x in range(9) if x ** 3 + x == 10)],
    47: ["Yes", yes(0 + 0.5 >= 0 and 1 + 0.5 <= 1), "No", yes(all(0 <= (x * x + 3) / 4 <= 2 for x in (0, 1, 2))), round(go(lambda x: x / 2 + 3, 0, 99), 9), Q(1, 2), round(go(lambda x: (x * x + 3) / 4, 0.0, 999), 6), round(go(lambda x: (x + 9 / x) / 2, 1, 50), 9), go(lambda x: 1 - x, Q(1, 4), 2)],
}
TRUE[44] = [yes(is_uniform(f, s)) for f, s in (("x^2/20", "[0, 1000]"), ("x^2", r"(-\infty, \infty)"), ("5x - 2", r"(-\infty, \infty)"), (r"\frac{1}{x}", "[1, 2]"), (r"\frac{1}{x}", "(0, 1)"),
                                               (r"\cos(x)", r"(-\infty, \infty)"), (r"\sin(\frac{1}{x})", "(0, 1)"))] + [Q(1, 10) / 6, abs(100 - 101)]


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    check_answers(path, TRUE[int(path.name[:2])])


# --- the text ------------------------------------------------------------------

#: Lines from the lessons that have to be true for all numbers.
ALWAYS = [
    (34, r"|x^2 - 9| = |x + 3| \cdot |x - 3|", lambda k: {"x": k - 7}),
    (34, r"\left|\frac{1}{x} - \frac{1}{2}\right| = \frac{|2 - x|}{2|x|}", lambda k: {"x": k}),
    (37, r"\max(u, v) = \frac{u + v + |u - v|}{2}", None),
    (44, r"\left(x + \frac{\delta}{2}\right)^2 - x^2 = x\delta + \frac{\delta^2}{4}", None),
]


def raw(n: int) -> str:
    """The lesson with its drawings."""
    return next(p for p in LESSONS if p.name.startswith(f"{n:02d}")).read_text(encoding="utf-8")


def text(n: int) -> str:
    return body(next(p for p in LESSONS if p.name.startswith(f"{n:02d}")))


@pytest.mark.parametrize("n, tex, places", ALWAYS)
def test_lines_that_are_always_true(n, tex, places):
    assert tex in text(n)
    for k in range(1, 12):
        if places:
            left, *right = (value(t, places(k)) for t in tex.split(" = "))
            assert all(r == pytest.approx(left) for r in right)
        else:
            u, v = k * 0.7 - 4, 3 - k * 0.4
            assert max(u, v) == pytest.approx((u + v + abs(u - v)) / 2) and (u + v / 2) ** 2 - u * u == pytest.approx(u * v + v * v / 4)


def test_deltas_of_the_proofs():
    for eps in (5, 1, 0.1, 0.003):
        assert largest_delta(lambda x: x * x, 3, eps) >= min(1, eps / 7) * (1 - 1e-9)
        assert largest_delta(lambda x: 1 / x, 2, eps) >= min(1, 2 * eps) * (1 - 1e-9)
        assert largest_delta(root, 4, eps) >= min(4, 2 * eps) * (1 - 1e-9)
    assert largest_delta(lambda x: 1 / x, 0.1, 0.5) >= 0.5 / 200


def test_the_staircase():
    assert [stairs(Q(k, 9)) for k in (1, 2, 3, 6, 7, 8)] == [Q(1, 4), Q(1, 4), Q(1, 2), Q(1, 2), Q(3, 4), Q(3, 4)]
    assert exact(stairs(Q(1, 4))) == Q(1, 3)
    drawn = [[Q(t) for t in re.findall(r"\d+(?:/\d+)?", line)] for line in re.findall(r"^segment .*$", raw(46), re.M)]
    assert len(drawn) == 15 and all(stairs(x) == y for row in drawn for x, y in (row[:2], row[2:]))


def test_thomaes_points():
    drawn = [Q(a) for a in re.findall(r"^point \((\S+), ", raw(39), re.M)]
    assert len(drawn) == len(set(drawn)) >= 25 and all(f"point ({x}, {thomae(x)})" in raw(39) for x in drawn)


def test_the_checks_can_fail():
    assert kind(sine) == "a wild gap" and kind(lambda x: math.sin(x) / x) == "a hole" and kind(lambda x: 1 / x) == "a pole" and kind(lambda x: abs(x) / x) == "a jump"
    assert open_closed("(0, 1)") == (1, 0, 1) and open_closed("[0, 1)") == (0, 0, 1) and open_closed(r"\{x : x \ne 2\}") == (1, 0, 0) and open_closed(r"\{x : x^2 \le 5\}") == (0, 1, 1)
    assert not is_uniform("x^2", r"(-\infty, \infty)") and is_uniform(r"\sqrt{x}", "[0, 1]") and not is_uniform("2^x", r"[0, \infty)")
    assert has_sure_zero(lambda x: math.cos(x) - x) and not has_sure_zero(lambda x: 1 / (2 * x - 1)) and not has_sure_zero(lambda x: x * x + 1)
