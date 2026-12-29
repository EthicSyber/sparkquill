"""The lessons about derivatives and integrals: every practice answer worked out again, without the math tools.

Slopes come from points close by, areas from thin strips, and places from cutting intervals in half.
"""
import itertools
import math
import re
from fractions import Fraction as Q

import pytest

from .test_gap_lessons import thomae
from .test_math_lessons import REAL
from .test_surface_lessons import INLINE, body, check_answers
from .test_symmetry_lessons import yes
from .texmath import value

LESSONS = [p for p in REAL if 48 <= int(p.name[:2]) <= 63]
root, sin, cos, pi = math.sqrt, math.sin, math.cos, math.pi
cbrt = lambda x: math.copysign(abs(x) ** (1 / 3), x)  # noqa: E731
exact = lambda x, most=1000: Q(x).limit_denominator(most)  # noqa: E731


def slope(f, at: float, way: int = 0) -> float:
    """The slope from points close by, on both sides or on one."""
    if not way:
        h = 1e-3 * max(1.0, abs(at)) if at else 1e-3
        return (8 * (f(at + h) - f(at - h)) - (f(at + 2 * h) - f(at - 2 * h))) / (12 * h)
    h = way * 1e-4
    return (4 * f(at + h) - 3 * f(at) - f(at + 2 * h)) / (2 * h)


def kind_of_slope(f) -> str:
    """What a function has at 0: the slopes of the lines from the point at 0 to closer and closer points."""
    left, right = ([(f(way * 10.0 ** -k) - f(0)) / (way * 10.0 ** -k) for k in (4, 6, 8)] for way in (-1, 1))
    if abs(right[2]) > 2 * abs(right[1]) > 4 * abs(right[0]) or abs(right[2]) > abs(right[1]) + 4:
        return "an upright tangent" if left[2] * right[2] > 0 else "a tip"
    return "a slope" if abs(left[2] - right[2]) < 0.1 else "a corner"


def with_roots(tex: str):
    """The rule of a formula, with real odd roots of numbers below 0."""
    root_of = r"\\sqrt\[(\d)\]\{x(?:\^(\d))?\}"
    found = re.search(root_of, tex)
    if not found:
        return lambda x: float(value(tex, {"x": x}))
    n, k = int(found[1]), int(found[2] or 1)
    y = lambda x: math.copysign(1, x) ** k * abs(x) ** (k / n)  # noqa: E731
    return lambda x: float(value(re.sub(root_of, "y", tex), {"x": x, "y": y(x)}))


def where(g, goal: float, low: float, high: float) -> float:
    """The first place between two ends where a function reaches a number."""
    n = 1000
    marks = [low + (high - low) * (k + 0.5) / n for k in range(n)]
    for a, b in itertools.pairwise(marks):
        u, v = g(a) - goal, g(b) - goal
        if u * v <= 0:
            for _ in range(80):
                m = (a + b) / 2
                a, b = (m, b) if (g(m) - goal) * u > 0 else (a, m)
            return (a + b) / 2
    raise AssertionError("The number is never reached.")


def level(f, low: float, high: float) -> float:
    return where(lambda x: slope(f, x), 0, low, high)


def as_on_average(f, low: float, high: float) -> float:
    return where(lambda x: slope(f, x), (f(high) - f(low)) / (high - low), low, high)


def area(f, low: float, high: float, n: int = 4000) -> float:
    """Thin strips, each with three places and Simpson's weights."""
    h = (high - low) / n
    return sum(f(low + k * h) + 4 * f(low + (k + 0.5) * h) + f(low + (k + 1) * h) for k in range(n)) * h / 6


def sums(f, cuts: list) -> tuple:
    """The lower and the upper sum, from many places in each piece."""
    low = high = 0
    for a, b in itertools.pairwise(cuts):
        ys = [f(a + (b - a) * Q(k, 40)) for k in range(41)]
        low, high = low + min(ys) * (b - a), high + max(ys) * (b - a)
    return low, high


def even(low, high, n: int) -> list:
    return [low + (high - low) * Q(k, n) for k in range(n + 1)]


def enough(f, low, high, eps) -> int:
    """The first number of pieces for which the two sums are closer than an error."""
    def gap(n):
        ys = [f(p) for p in even(low, high, n)]
        return sum(abs(b - a) for a, b in itertools.pairwise(ys)) * (high - low) / n
    return next(n for n in range(1, 5000) if gap(n) < eps - 1e-12)


def limit(f, at: float) -> Q:
    return exact((f(at + 1e-3) + f(at - 1e-3)) / 2, 40)


half = Q(1, 2)
TRUE = {
    48: [round(slope(lambda x: 5 * x - 2, 1), 6), round(slope(lambda x: x * x, 7), 6), round(slope(lambda x: x ** 3, 1), 6), exact(slope(lambda x: 1 / x, 2)), round(slope(lambda x: abs(x - 3), 3, -1), 6),
         round(slope(lambda x: 2 * x + abs(x), 0, 1), 6), round(slope(lambda x: x * abs(x), 0, 1), 3) * 0, Q(1, 100), yes(kind_of_slope(lambda x: root(abs(x))) == "a slope")],
    49: [(Q(31, 10) - 3) ** 2, Q(501, 10) ** 2 - 2500 - 100 * Q(1, 10), half ** 3, 7 * 5 + 1 - 15 - 7 * 3, round(slope(lambda x: x * x, 1), 6), 1 - 2, Q(8, 4),
         sum(abs(slope(lambda x: abs(x * x - 4), k, 1) - slope(lambda x: abs(x * x - 4), k, -1)) > 1 for k in range(-9, 10)), 2],
    50: [5 - 1, 5 * 4 + 3 * -1, Q(1, 16), Q(5 * 4 - 3 * -1, 16), 2 * 3 * 5, 5 * 3, next(x for x in range(9) if x ** 3 + x == 2), exact(1 / slope(lambda x: x ** 3 + x, 1)), exact(slope(root, 49))],
    51: [max(x * (4 - x) for x in even(0, 4, 40)), max(x * (4 - x) for x in even(0, 1, 40)), max(x ** 3 - 3 * x for x in even(-2, 1, 30)), max(5 - abs(x - 2) for x in even(0, 6, 60)), max(1 / x for x in even(Q(2), 8, 60)),
         min(x * x + 16 / x for x in even(Q(1), 4, 60)), 0, sum(slope(sin, 0.05 + k / 10) * slope(sin, 0.15 + k / 10) < 0 for k in range(62)), "No"],
    52: [round(level(lambda x: x * x - 6 * x, 0, 6), 6), round(level(lambda x: x * x - 6 * x, 1, 5), 6), round(level(lambda x: x ** 3 - 12 * x, 0, root(12)), 6), level(sin, 0, pi), round(where(lambda x: x * (8 - x) - 16 if x < 4 else 16 - x * (8 - x), 0, 0, 8), 2),
         3 + 1, sum((k ** 3 + k - 5) * ((k + 1) ** 3 + k + 1 - 5) < 0 for k in range(-9, 9)), 6 - 1, 6 - 2],
    53: [round(as_on_average(lambda x: x * x, 2, 8), 6), as_on_average(lambda x: x ** 3, 0, 3), round(as_on_average(lambda x: 1 / x, 1, 9), 6), round(where(lambda x: 1 / (2 * root(x)), root(16) / 16, 1e-6, 16), 6), 5 + 3 * 4, 10 - 2 * 5, Q(1, 10), Q(12) / Q(6, 60), yes(120 > 100)],
    54: [8, round(5 + area(lambda x: 2 * x, 0, 3), 6), 7 - 3, "$`6e^x`$", math.asin(0) + math.acos(0), 2, max(6 * abs(x) * 0 - 3 * x * x for x in range(-3, 4)), 1 + 4 * 3, yes(math.tan(pi / 4) < math.tan(3 * pi / 4))],
    55: [limit(lambda x: sin(5 * x) / x, 0), limit(lambda x: (math.exp(x) - 1) / (2 * x), 0), limit(lambda x: (x ** 5 - 1) / (x * x - 1), 1), limit(lambda x: math.log(x) / (x - 1), 1), limit(lambda x: (x - sin(x)) / x ** 3, 0), limit(lambda x: cos(x) / (x + 4), 0),
         round(2 + cos(1e9) / 1e9, 6), exact(where(lambda x: 3 * x * x / (2 * x), 8 / 4, 0, 2)), round(where(lambda x: 2 * x, 24 / 4, 1, 5), 6)],
    56: [16 - (1 + 2 * 3), 8 - 0, exact(where(lambda c: 6 * c / 2 * 36, 6 ** 3, 0, 6)), exact(where(lambda c: 24 * c / 6 * 8 ** 3, 8 ** 4, 0, 8)), exact(where(lambda c: -3 / c ** 2, Q(1, 4) - 1, 1, 4)), Q(3, 24), Q(1, 24) * Q(1, 10) ** 4,
         next(n for n in range(20) if Q(1, math.factorial(n + 1)) <= Q(1, 5000)), "A peak"],
    57: [sums(lambda x: x, [0, half, 1])[0], sums(lambda x: x * x, [0, 1, 3])[0], sums(lambda x: 1 / Q(x), [1, 2, 4])[0], sums(lambda x: x * x, [-1, 1])[0], sums(lambda x: 7, [0, 2, 5])[0], "$`\\frac{1}{n}`$", max(Q("4.05") - 4, Q("4.1") - Q("4.05")), "No",
         sums(lambda x: x * x, even(0, 1, 10))[1]],
    58: [enough(lambda x: x, 0, 1, Q(1, 10)), enough(lambda x: x * x, 0, 3, 1), enough(lambda x: 1 / x, Q(1), 2, Q(1, 100)), enough(root, 0, 4, half), 4 * Q(1, 50), Q(1, 10) / 5, 3 * 1, 0, "Yes"],
    59: [0, 2 * 5, 0, 0, sum(range(4)), Q(1, 10) / 50, len({Q(p, q) for q in range(1, 4) for p in range(q + 1) if thomae(Q(p, q)) >= Q(1, 3)}), "Yes", "No"],
    60: [5 - 3, 2 * 5 - 4, 5 + 3, 3 * 4, round(area(lambda x: x * x, 0, 3) / 3, 6), root(3), 2 * 1 ** 2 + 1 * 3 ** 2, 1 * 4, "No"],
    61: [round(slope(lambda x: x ** 4 / 4, 2), 6), exact(slope(math.atan, 2)), round(slope(lambda x: (7 ** 3 - x ** 3) / 3, 2), 6), round(slope(lambda x: x ** 4 / 2 + x * x, 2), 6), round(area(lambda x: 3 * x * x - 2, 1, 3), 6), 1 - 4, 2 * 1 + 5 * 2, 6 * half, "Yes"],
    62: [round(slope(lambda x: x ** 3 - x, 2), 6), exact(where(lambda x: slope(lambda t: t ** 3 - t, x), 2, 0, 2)), len(range(-3, 5)), 0, "Yes", "No", 1 + 3, 6, "No"],
    63: ["$`p + q`$", "$`3p`$", "$`q - p`$", "$`\\frac{p}{2}`$", sums(lambda x: 1 / Q(x), even(1, 2, 2))[0], sums(lambda x: 1 / Q(x), even(1, 2, 2))[1], "$`\\frac{1}{2n}`$", "$`\\ln(3)`$", "$`\\ln(2)`$"],
}


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    check_answers(path, TRUE[int(path.name[:2])])


def text(n: int) -> str:
    return body(next(p for p in LESSONS if p.name.startswith(f"{n:02d}")))


def test_the_upper_sums():
    said = re.findall(r"^\d\. (.+)$", text(57).split(":::solution")[1], re.M)
    cuts = [(lambda x: x, [0, half, 1]), (lambda x: x * x, [0, 1, 3]), (lambda x: 1 / Q(x), [1, 2, 4]), (lambda x: x * x, [-1, 1]), (lambda x: 7, [0, 2, 5])]
    for line, (f, at) in zip(said, cuts):
        assert value(INLINE.findall(line)[1][-1] if isinstance(INLINE.findall(line)[1], tuple) else INLINE.findall(line)[1]) == pytest.approx(float(sums(f, at)[1]))


def test_rules_for_logarithms():
    p, q = math.log(2), math.log(3)
    assert [math.log(6), math.log(8), math.log(1.5), math.log(root(2)), math.log(4)] == pytest.approx([p + q, 3 * p, q - p, p / 2, 2 * p])
    for n in (1, 5, 40):
        low, high = sums(lambda x: 1 / Q(x), even(1, 2, n))
        assert low == sum(Q(1, n + k) for k in range(1, n + 1)) and high - low == Q(1, 2 * n) and low < p < high
        assert low == sum(Q((-1) ** (k + 1), k) for k in range(1, 2 * n + 1))
    assert sum(1 / k for k in range(200001, 600001)) == pytest.approx(q, abs=1e-5)
    assert slope(lambda x: 2 ** x, 0) == pytest.approx(p)
    assert all(math.log(n + 1) < sum(1 / k for k in range(1, n + 1)) <= 1 + math.log(n) for n in range(1, 60))


def test_numbers_in_the_lessons():
    assert 10.0497 < root(101) < 10.05 and "10.0497" in text(53)
    for n in (1, 2, 7, 30):
        low, high = sums(lambda x: x * x, even(0, 1, n))
        assert low == Q((n - 1) * (2 * n - 1), 6 * n * n) and high == Q((n + 1) * (2 * n + 1), 6 * n * n)
    assert all(x / (1 + x) < math.log(1 + x) < x for x in (0.01, 0.5, 3, 80))
    assert abs(sin(0.5) - (0.5 - 0.5 ** 3 / 6)) <= 1 / 3840 and r"\frac{1}{3840}" in text(56)
    assert abs(area(lambda x: sin(x ** 3) / (x * x + 4), 0, 2)) < 0.5
    assert [slope(lambda x: x ** 3 - 3 * x, x) for x in (1, -1)] == pytest.approx([0, 0], abs=1e-6)
    assert root(5) > 2 and sum(sin(k * pi + pi / 2) ** 2 > 0.99 for k in range(10)) == 10


def test_the_wild_slope():
    """x^2 sin(1/x) is level at 0, and its slopes close by go on swinging."""
    g = lambda x: x * x * sin(1 / x) if x else 0.0  # noqa: E731
    assert all(abs(g(h) / h) <= abs(h) for h in (0.1, -0.01, 1e-5))
    said = lambda x: 2 * x * sin(1 / x) - cos(1 / x)  # noqa: E731
    for k in (3, 10, 20):
        x = 1 / (k * pi)
        assert said(x) == pytest.approx(-((-1) ** k)) and (g(x + 1e-8) - g(x - 1e-8)) / 2e-8 == pytest.approx(said(x), abs=1e-4)


def test_the_checks_can_fail():
    kinds = [kind_of_slope(f) for f in (abs, cbrt, lambda x: cbrt(x) ** 2, lambda x: x * x + 3 * x, lambda x: x * abs(x), lambda x: root(abs(x)))]
    assert kinds == ["a corner", "an upright tangent", "a tip", "a slope", "a slope", "a tip"]
    with pytest.raises(AssertionError):
        where(lambda x: x, 5, 0, 1)
    assert enough(lambda x: x, 0, 1, Q(1, 10)) == 11
