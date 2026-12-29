"""The lessons about sequences of functions: every practice answer worked out again, without the math tools.

Limits come from far members, distances from many places, and sums from many terms.
"""
import itertools
import math
import re
from fractions import Fraction as Q

import pytest

from .test_math_lessons import REAL
from .test_strict_lessons import area, even, exact, slope, where
from .test_surface_lessons import body, check_answers
from .test_symmetry_lessons import yes

LESSONS = [p for p in REAL if 64 <= int(p.name[:2]) <= 79]
root, sin, cos, pi, exp = math.sqrt, math.sin, math.cos, math.pi, math.exp
half = Q(1, 2)


def goal(f, far: int = 10 ** 7) -> float:
    """What a sequence goes to, from a far member. Two members have to agree."""
    a, b = f(far), f(3 * far + 1)
    assert abs(a - b) < 1e-3
    return round(b, 3)


def size(f, low=0, high=1, n: int = 4000) -> float:
    """The largest size between two ends, from many places."""
    return max(abs(f(low + (high - low) * k / n)) for k in range(n + 1))


def first(good) -> int:
    return next(n for n in range(1, 10 ** 5) if good(n))


def total(f, start: int = 1, count: int = 400) -> float:
    return math.fsum(f(n) for n in range(start, start + count))


def zigzag(x) -> Q:
    return min(x % 1, 1 - x % 1)


def pudding(x: Q, count: int = 60) -> Q:
    return sum((zigzag(2 ** k * x) / 2 ** k for k in range(count)), Q(0))


def coins(f, n: int, x):
    """Bernstein's polynomial at a place: the average of f over n tosses."""
    return sum(f(Q(k, n)) * math.comb(n, k) * x ** k * (1 - x) ** (n - k) for k in range(n + 1))


def rounds(slope_at, start, count: int, end: float, n: int = 400) -> float:
    """Picard's rounds from 0 on, with thin slanted strips."""
    h = end / n
    ys = [float(start)] * (n + 1)
    for _ in range(count):
        heights = [slope_at(k * h, y) for k, y in enumerate(ys)]
        ys = [float(start) + s for s in itertools.accumulate(((a + b) / 2 * h for a, b in itertools.pairwise(heights)), initial=0.0)]
    return ys[-1]


def stays(g, x: float) -> float:
    for _ in range(300):
        x = g(x)
    return x


def shrinks(g, low, high) -> Q:
    return exact(size(lambda x: slope(g, x), low, high, 100), 50)


def entropy(x: float) -> float:
    return -x * math.log(x) if x else 0.0


TRUE = {
    64: [goal(lambda n: 0.9 ** n), goal(lambda n: 1000 / n), goal(lambda n: n / 100 / (1 + n / 100)), goal(lambda n: 5 + 1 / n), goal(lambda n: root(9 + 1 / n)), goal(lambda n: n * n * 0 ** n),
         first(lambda n: half ** n < Q(1, 1000)), yes((-1) ** 10 == (-1) ** 11), goal(lambda n: 1 / (1 + n * 0))],
    65: [yes(size(lambda x: x / 1e6, 0, 50) < 0.001), yes(1e6 / 1e6 < 0.5), yes(0.9 ** 1000 < 0.001), yes((half ** Q(1, 1000)) ** 1000 < 0.4), yes(1 / 1e6 < 0.001),
         first(lambda n: Q(50, n) < Q(1, 10)), first(lambda n: Q(1, n) < Q(1, 8)), root(1 / 4), "Yes"],
    66: [size(lambda x: x * x - 3), abs(0 - 1), size(lambda x: 4 * x * (1 - x)), exact(size(lambda x: x - x / 3)), exact(size(lambda x: x / (1 + 4 * x * x))), exact(size(lambda x: x ** 4, 0, 0.5)),
         exact(size(lambda x: sin(4 * x) / 4, 0, pi)), 3 + 5, yes(goal(lambda n: n / (n + 7)) == 0)],
    67: ["No", "Yes", yes(slope(lambda x: x * x, 1) == 7), yes(all(Q(1, n + 1) <= Q(1, n) for n in range(1, 9))), "No", yes(all(root(0.3 + 1 / (n + 1)) < root(0.3 + 1 / n) for n in range(1, 9))),
         goal(lambda n: (1 - 1e-4) ** n), goal(lambda n: 1 ** n), Q(3, 10) / 3],
    68: [exact(area(lambda x: x + 1e-7, 0, 1), 100), goal(lambda n: 1 / (n + 1)), round(area(lambda x: 50 * x ** 49, 0, 1), 6), goal(lambda n: (1 - cos(n)) / n ** 2), "No", "Yes", 5 * Q(1, 100), 8 * Q(1, 8), goal(lambda n: n / n ** 2)],
    69: [cos(5 * 0), goal(lambda n: 1 / n), slope(lambda x: root(x * x + 1 / 9), 0), exact(size(lambda x: root(x * x + 1 / 25) - abs(x), -1, 1)), exact(size(lambda x: sin(25 * x) / 25, 0, pi, 5000)),
         yes(size(lambda x: x ** 10 ** 6) < 0.5), yes(size(lambda x: cos(1e6 * x) / 1e6) < 0.5), 5 + 3 ** 2, round(slope(lambda x: sin(100 * x) / 10, 0), 2)],
    70: [Q(1, 25), half ** 5, Q(1, 25), Q(2 ** 5, 120), yes(total(lambda n: half ** n) < 2), yes(total(lambda n: 1 / n, count=10 ** 5) < 10), yes(total(lambda n: exp(n * math.log(100) - math.lgamma(n + 1))) < 1e44),
         first(lambda n: Q(1, n) <= Q(1, 20)), 3 * math.log(1.5)],
    71: [round(1 / (1 / 3), 9), round(1 / exp(5 * math.log(1e7) / 1e7), 3), half, 3, Q(1, 3 + 1), yes(4 < 5), "No", 3, Q(6, 2)],
    72: [exact(total(lambda n: n / 3 ** n)), exact(total(lambda n: n / 2 ** (n - 1))), total(lambda n: 1 / (n * 2 ** n)), Q(3, math.factorial(3)), 4 * 1, Q(1, 9), 1, 2 * 7, 1],
    73: [3 * 5, Q(1, 3), 3 ** 3, root(49), 3, round(7 * exp(math.log(2)), 9), Q(1, math.factorial(4)), 2 * Q(3 ** 2, 2), goal(lambda n: exp(100 * math.log(n) - n))],
    74: [exact(root(1 - 9 / 25)), 2 * Q(3, 5) * Q(4, 5), round(sin(pi), 9), cos(pi), round(cos(pi / 2), 9), Q(1, math.factorial(5)), 3 * cos(pi), round(cos(pi / 2) + 2 * sin(pi / 2), 9), -Q(2 ** 3, math.factorial(3))],
    75: [-1 / half ** 2, 0, goal(lambda n: exp(100 * math.log(n) / 2 - n)), goal(lambda n: exp(-1 / n ** 2)), 0, round(cos(pi)), yes(exp(-1 / pi ** 2) == 0), exact(exp(-2) / (exp(-2) + exp(-2))), 0],
    76: [zigzag(Q(7, 10)), pudding(half), pudding(Q(1, 8)), pudding(Q(3, 4)), pudding(Q(5)), half * Q(1, 8), (pudding(Q(1, 8)) - 0) / Q(1, 8), yes(3 in (3 - 1, 3 + 1)), yes(1 in {sum(s) for s in itertools.product((1, -1), repeat=4)})],
    77: [coins(lambda t: t * t, 1, half), coins(lambda t: t * t, 2, half), max(coins(lambda t: t * t, 10, x) - x * x for x in even(0, 1, 20)), first(lambda n: Q(1, 4 * n) <= Q(1, 100)), coins(lambda t: abs(t - half), 2, half),
         coins(lambda t: 3 + t ** 5, 7, Q(0)), yes(6 <= 5), coins(lambda t: 4 * t + 1, 20, half), "No"],
    78: [shrinks(lambda x: x / 3 + 2, 0, 6), shrinks(lambda x: (x * x + 1) / 4, 0, 1), yes(shrinks(lambda x: 1 - x, 0, 1) < 1), stays(lambda x: x / 3 + 2, 0), stays(lambda x: (x + 5 / x) / 2, 1), round(rounds(lambda x, y: 2 * x, 3, 1, 2), 4),
         round(rounds(lambda x, y: y, 1, 2, 1), 4), exact(rounds(lambda x, y: x + y, 0, 2, 1), 20), 5],
    79: [entropy(where(lambda x: -math.log(x) - 1, 0, 0.01, 1)), exact(area(entropy, 0, 1), 20), Q(1, 4 ** 4), goal(lambda n: n ** (-1 / n)), "False", "True", "False", "True", "False"],
}


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    check_answers(path, TRUE[int(path.name[:2])])


def text(n: int) -> str:
    return body(next(p for p in LESSONS if p.name.startswith(f"{n:02d}")))


def test_the_table_of_slow_places():
    rows = re.findall(r"^\| (0\.\d+) \| (\d+) \|$", text(64), re.M)
    assert len(rows) == 4 and all(first(lambda n, x=x: float(x) ** n < 0.01) == int(n) for x, n in rows)


def test_the_worst_places():
    for n in (3, 10, 50):
        assert size(lambda x, n=n: x / (1 + n * x * x)) == pytest.approx(1 / (2 * root(n)), abs=1e-5)
        assert size(lambda x, n=n: n * x / (1 + n * n * x * x)) == pytest.approx(half, abs=1e-4)
        assert size(lambda x, n=n: n * x * (1 - x) ** n) == pytest.approx((n / (n + 1)) ** (n + 1), abs=1e-4)
        assert area(lambda x, n=n: 2 * n * x * (1 - x * x) ** n, 0, 1) == pytest.approx(n / (n + 1))
        assert max(coins(lambda t: t * t, n, x) - x * x for x in even(0, 1, 20)) == Q(1, 4 * n)


def test_the_radius_of_each_series_in_the_table():
    late = {r"\sum x^n": 1, r"\sum \frac{x^n}{n}": 1, r"\sum \frac{x^n}{n^2}": 1, r"\sum \frac{x^n}{n!}": r"\infty", r"\sum n!\,x^n": 0, r"\sum 5^n x^n": r"\frac{1}{5}"}
    rows = re.findall(r"^\| \$`(.+?)`\$ \| (.+?) \|", text(71), re.M)
    assert {a: b.strip("$`") for a, b in rows if a.startswith(r"\sum")} == {a: str(b) for a, b in late.items()}
    logs = {r"\sum \frac{x^n}{n^2}": lambda n: -2 * math.log(n), r"\sum \frac{x^n}{n!}": lambda n: -math.lgamma(n + 1), r"\sum n!\,x^n": lambda n: math.lgamma(n + 1), r"\sum 5^n x^n": lambda n: n * math.log(5)}
    for series, log in logs.items():
        r = exp(-log(10 ** 6) / 10 ** 6)
        said = {r"\infty": r > 1e5, 0: r < 1e-5, r"\frac{1}{5}": abs(r - 0.2) < 1e-3, 1: abs(r - 1) < 1e-3}
        assert said[late[series]]


def test_the_edges_with_abel():
    for x in (0.999, 0.9999):
        assert abs(math.log(1 + x) - math.log(2)) < 1 - x and abs(math.atan(x) - pi / 4) < 1 - x
    halves = lambda f, n: (total(f, 0, n) + total(f, 0, n + 1)) / 2  # noqa: E731
    assert halves(lambda n: (-1) ** n / (n + 1), 2000) == pytest.approx(math.log(2), abs=1e-6)
    assert halves(lambda n: (-1) ** n / (2 * n + 1), 2000) == pytest.approx(pi / 4, abs=1e-6)


def test_no_slope_for_the_pudding():
    """The lines over smaller and smaller pieces have whole slopes, and each differs from the last by 1."""
    assert pudding(Q(1, 4)) == half and float(pudding(Q(1, 3))) == pytest.approx(2 / 3)
    for x in (Q(1, 3), Q(5, 7), Q(3, 16), Q(355, 1130)):
        steps = []
        for n in range(12):
            u = Q(math.floor(x * 2 ** n), 2 ** n)
            steps.append((pudding(u + Q(1, 2 ** n)) - pudding(u)) * 2 ** n)
        assert all(s.denominator == 1 for s in steps) and all(abs(b - a) == 1 for a, b in itertools.pairwise(steps))


def test_the_sophomores_dream():
    assert total(lambda n: float(n) ** -n, 1, 20) == pytest.approx(area(lambda x: exp(entropy(x)), 0, 1), abs=1e-6)
    assert 1 + Q(1, 4) + Q(1, 27) + Q(1, 256) < Q("1.291") and "1.2909" in text(79) and "1.29128" in text(79)
    for n in range(1, 5):
        assert area(lambda x, n=n: entropy(x) ** n, 0, 1) == pytest.approx(math.factorial(n) / (n + 1) ** (n + 1), abs=1e-5)


def test_numbers_in_the_lessons():
    assert math.sin(1) < 0.8415 and str(round(stays(cos, 0.5), 3)) in text(78)
    assert exp(-1) == pytest.approx(0.37, abs=0.005) and exp(-4) == pytest.approx(0.018, abs=0.0005) and exp(-16) == pytest.approx(1e-7, rel=0.2) and f"{exp(-100):.0e}" == "4e-44"
    y = lambda x: 1 / (1 - x)  # noqa: E731
    assert slope(y, 0.5) == pytest.approx(y(0.5) ** 2) and slope(lambda x: x ** 3, 2) == pytest.approx(3 * 8 ** (2 / 3))
    assert 1 - 2 + Q(16, 24) == -Q(1, 3) > cos(2)
    assert all(total(lambda k: 1 / k ** 2, n + 1, 20000) < 1 / n for n in (1, 5, 30))


def test_the_checks_can_fail():
    with pytest.raises(AssertionError):
        goal(lambda n: (-1) ** n)
    assert size(lambda x: x * x, 0, 2) == 4 and rounds(lambda x, y: y, 1, 1, 1) == pytest.approx(2)
