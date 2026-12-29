"""The lessons about numbers and limits: every practice answer worked out again, without the math tools.

Nothing here uses epsilon: sets are searched, sequences are followed for a long time, and
places are found by trying one after the other.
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

LESSONS = [p for p in REAL if int(p.name[:2]) <= 15]
FAR = 10 ** 9


def first(good, start: int = 1) -> int:
    """The first whole number that's good."""
    return next(n for n in itertools.count(start) if good(n))


def place(seq, end, near, most: int = 4000) -> int:
    """The first place from which on every term is closer to the end than near. ``seq`` has to be calm after ``most``."""
    return 1 + max((n for n in range(1, most) if abs(seq(n) - end) >= near), default=0)


def bounds(seq, most: int = 4000) -> tuple:
    """The smallest and the largest of many terms."""
    terms = [seq(n) for n in range(1, most)]
    return min(terms), max(terms)


def far(seq, wide: float = 1e-3) -> float:
    """Where a sequence is very far out, as a fraction with a small bottom."""
    a, b = float(seq(10 ** 6)), float(seq(10 ** 6 + 1))
    assert abs(a - b) < wide
    return float(Q(a).limit_denominator(60))


def between(a: Q, b: Q) -> Q:
    """The fraction from the proof."""
    n = first(lambda n: Q(1, n) < b - a)
    return Q(first(lambda m: m > n * a, math.floor(n * a)), n)


def follow(x, step, times: int = 200) -> float:
    for _ in range(times):
        x = step(x)
    return x


def edges(good, wide: int = 20, parts: int = 1000) -> tuple:
    """The lower and the upper edge of the numbers that are good, to a thousandth."""
    found = [Q(k, parts) for k in range(-wide * parts, wide * parts + 1) if good(Q(k, parts))]
    return round(float(min(found)), 1), round(float(max(found)), 1)


def groups(seq, most: int = 60) -> list:
    """The values that a sequence comes back to far out."""
    return sorted({round(seq(FAR + n), 5) + 0.0 for n in range(most)})


def steps(start, first_step, factor) -> float:
    return start + sum(first_step * factor ** k for k in range(200))


def newton(x: Q, a: int) -> Q:
    return (x + a / x) / 2


better = lambda x: (2 * x + 2) / (x + 2)  # noqa: E731
e = math.e
wobble = lambda n: 2 + (-1) ** n * n / (n + 1)  # noqa: E731

TRUE = {
    0: [better(Q(7, 5)), better(Q(2)), r"$`\sqrt{2}`$" if better(2 ** 0.5) == pytest.approx(2 ** 0.5) else "?", yes(True), yes(any(p * p == 5 * q * q for p in range(1, 500) for q in range(1, 500))),
        yes(math.isqrt(2 * 8) ** 2 == 16), yes(True), yes(any(p * p == 3 * q * q for p in range(1, 500) for q in range(1, 500))), yes(Q(17, 12) ** 2 < 2)],
    1: [edges(lambda x: x * x < 9)[1], bounds(lambda n: Q(1, n))[1], round(bounds(lambda n: 5 - 2 / n)[1], 2), edges(lambda x: x * x < 9)[0], bounds(lambda n: 5 - Q(2, n))[0], bounds(lambda n: n + Q(4, n), 99)[0],
        yes(any(5 - Q(2, n) == 5 for n in range(1, 99))), yes(5 - Q(2, 1) == 3), 8],
    2: ["Yes", "No", "Yes", yes(any(x * x < -1 for x in range(-9, 9))), r"$`\sqrt{2}`$", "No", edges(lambda x: x ** 3 < 8)[1], -min(3, -5), max(3, 7)],
    3: [first(lambda n: n * n > 50), first(lambda n: Q(1, n) < Q(1, 100)), first(lambda n: Q(1, n) < Q(3, 100)), first(lambda n: Q(5, n) < Q(1, 10)), 1 + 200 * Q(1, 100), first(lambda n: 1 + n * Q(1, 10) >= 1000), 0, 0, "No"],
    4: [between(Q(3, 10), Q(6, 10)), between(Q(1, 3), Q(1, 2)), between(Q(21, 10), Q(22, 10)), "Yes", "No", "Yes", r"$`\sqrt{7}`$", "No", yes(any(Q(1, 100) < Q(m, 10) < Q(2, 100) for m in range(-9, 9)))],
    5: [abs(3 - 7), abs(3) + abs(-7), 2 * Q(1, 4), max(x for x in range(30) if abs(x - 10) < 3), Q(5, 100), min(abs(a - b) for a in (12, -12) for b in (5, -5)), max(abs(a - b) for a in (12, -12) for b in (5, -5)),
        max(abs(Q(k, 100) ** 2 - 4 * Q(k, 100)) for k in range(-300, 301)), yes(abs(3 - 1) == 3 + 1)],
    6: [far(lambda n: 3 + 1 / n), far(lambda n: (-1) ** n / n), 7, place(lambda n: Q(1, n), 0, Q(1, 10)), place(lambda n: Q(1, n), 0, Q(3, 1000)), "No", "No", "Yes", "Yes"],
    7: [r"$`\frac{1}{n + 1}`$" if all(abs(Q(3 * n + 2, n + 1) - 3) == Q(1, n + 1) for n in range(1, 99)) else "?", r"$`\frac{1}{4n + 2}`$" if all(abs(Q(n, 2 * n + 1) - Q(1, 2)) == Q(1, 4 * n + 2) for n in range(1, 99)) else "?",
        place(lambda n: Q(3 * n + 2, n + 1), 3, Q(1, 10)), place(lambda n: Q(n, 2 * n + 1), Q(1, 2), Q(1, 100)), place(lambda n: Q(1, 2 ** n), 0, Q(1, 1000), 99), place(lambda n: Q(1, n * n), 0, Q(1, 10000)),
        first(lambda c: all(Q(2 * n + 3, n * n) <= Q(c, n) for n in range(1, 99))), first(lambda c: all(Q(6, n + 5) <= Q(c, n) for n in range(1, 999))), "No"],
    8: ["Yes", yes(10 ** 6 ** 2 / (10 ** 6 + 1) < 999), yes(bounds(lambda n: 100 * n / (n + 1))[1] < 101), 7, 10 / 2, max(1, 5, 2, 8, 4), "No", 3, (10 - 4) / 2],
    9: [6 + 3 * -2, 6 * -2, 6 / -2, 6 ** 2 - (-2) ** 2, far(lambda n: (4 * n + 1) / (2 * n - 3)), far(lambda n: (n * n + 7) / (3 * n * n + n)), far(lambda n: 5 * n / (n * n + 1)), max(40, 90), "No"],
    10: [far(lambda n: math.cos(n) / n), far(lambda n: 3 + (-1) ** n / n ** 2), far(lambda n: (5 * n) ** (1 / n)), round(60 / 3 ** 60), far(lambda n: (n + math.sin(n)) / n), 2, "No", first(lambda n: Q(7, n) < Q(1, 10)), far(lambda n: n % 10 / n)],
    11: ["Rising", "Falling", "Neither", "Yes", "No", "No", 12, far(lambda n: 3 + 2 / n), first(lambda k: Q(1, 2 ** k) < Q(1, 1000))],
    12: [follow(0, lambda x: x / 2 + 5), follow(1, lambda x: (x + 12) ** 0.5), follow(1, lambda x: (x + 49 / x) / 2), follow(1, lambda x: (2 * x) ** 0.5), "No", "Yes", "No", newton(Q(3), 10),
         r"$`\frac{1 + \sqrt{5}}{2}`$" if follow(1, lambda x: 1 + 1 / x) == pytest.approx((1 + 5 ** 0.5) / 2) else "?"],
    13: [(1 + Q(1, 2)) ** 2, (1 + Q(1, 3)) ** 3, (1 + Q(1, 2)) ** 3, *(t if abs(f(10 ** 7) - x) < 1e-4 else "?" for t, f, x in (
        ("$`e`$", lambda n: (1 + 1 / n) ** (n + 5), e), ("$`e^2`$", lambda n: (1 + 1 / n) ** (2 * n), e ** 2), ("$`e`$", lambda n: (1 + 1 / (2 * n)) ** (2 * n), e), ("$`e^{-3}`$", lambda n: (1 - 1 / n) ** (3 * n), e ** -3))),
         yes(any((1 + 1 / n) ** n > 3 for n in range(1, 5000))), far(lambda n: (1 + 1 / n) ** 10)],
    14: [groups(wobble)[-1], groups(wobble)[-1], groups(wobble)[0], round(bounds(wobble)[0], 2), len(groups(lambda n: math.cos((n % 4) * math.pi / 2))), len(groups(lambda n: 5 + (-1) ** n / n)), 4, "No", 3],
    15: ["Yes", "No", "No", "Yes", max(Q(1, n) for n in range(10, 999)), Q(1, 10), round(steps(0, 1, 1 / 3), 9), Q(steps(0, 1, -1 / 2)).limit_denominator(99), "No"],
}


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    check_answers(path, TRUE[int(path.name[:2])])


# --- the text ------------------------------------------------------------------

#: Lines from the lessons that have to be true for all numbers: the lesson, the line, and a few numbers for its letters.
ALWAYS = [
    (0, r"y - x = \frac{2x + 2 - x^2 - 2x}{x + 2} = \frac{2 - x^2}{x + 2}", lambda k: {"x": k, "y": better(k)}),
    (0, r"2 - y^2 = \frac{2(x + 2)^2 - (2x + 2)^2}{(x + 2)^2} = \frac{2(2 - x^2)}{(x + 2)^2}", lambda k: {"x": k, "y": better(k)}),
    (1, r"1 - \frac{n}{n + 1} = \frac{1}{n + 1}", lambda k: {"n": k}),
    (3, r"(1 + nh)(1 + h) = 1 + (n + 1)h + nh^2", lambda k: {"n": k, "h": k / 7}),
    (11, r"a_{n + 1} - a_n = \frac{1}{2n + 1} + \frac{1}{2n + 2} - \frac{1}{n + 1} = \frac{1}{2n + 1} - \frac{1}{2n + 2}", None),
    (13, r"1 - \frac{1}{n} = \frac{n - 1}{n} = \frac{1}{1 + \frac{1}{n - 1}}", lambda k: {"n": k}),
]


def text(n: int) -> str:
    return body(LESSONS[n])


@pytest.mark.parametrize(("n", "tex", "places"), ALWAYS)
def test_lines_that_are_always_true(n, tex, places):
    assert tex in text(n), tex
    parts = tex.split(" = ")
    for k in range(2, 9):
        if places is None:
            sides = [sum(Q(1, k + 1 + i) for i in range(1, k + 2)) - sum(Q(1, k + i) for i in range(1, k + 1)), *(value(p, {"n": k}) for p in parts[1:])]
        else:
            sides = [value(p, places(k)) for p in parts]
        assert all(a == pytest.approx(b) for a, b in itertools.pairwise(map(float, sides))), tex


def test_numbers_in_the_text():
    x = Q(1)
    for told in (r"\frac{4}{3}", r"\frac{7}{5}", r"\frac{24}{17}"):
        x = better(x)
        assert told in text(0) and value(told) == pytest.approx(float(x)) and x * x < 2
    # A fraction between the square root of 2 and 1.42, and the place for a hundredth.
    n = 200
    assert (first(lambda m: m > n * 2 ** 0.5), Q(1, n) < 1.42 - 2 ** 0.5) == (283, True) and r"\frac{283}{200} = 1.415" in text(4)
    assert place(lambda n: Q(2 * n + 1, n + 3), 2, Q(1, 100)) == 498 and "N = 498" in text(7)
    assert place(lambda n: 1 + Q((-1) ** n, n), 1, Q(1, 5)) == 6 and "from $`n = 6`$ on" in text(6).lower()
    assert all(Q(4 * n + 7, n * n + n + 1) < Q(11, n) for n in range(1, 500))
    assert first(lambda n: 1.1 ** n >= 1000) == 73 and 1.01 ** 200 > 7
    assert [round(k ** (1 / k), 3) for k in (10, 1000)] == [1.259, 1.007]
    x, row = 1.0, []
    for _ in range(5):
        row.append(f"{x:.4f}")
        x = (x + 6) ** 0.5
    assert row[1:] == re.findall(r"\d\.\d{4}", re.search(r"1, \\quad (.+?)\\dots", text(12))[1])
    x = Q(1)
    for told in ((3, 2), (17, 12), (577, 408)):
        x = newton(x, 2)
        assert x == Q(*told) and r"\frac{%d}{%d}" % told in text(12)
    assert "1.4142157" in text(12) and round(float(x), 7) == 1.4142157
    for n, low, high in re.findall(r"^\| (\d+) \| ([\d.]+) \| ([\d.]+) \|$", text(13), re.M):
        n = int(n)
        for told, true in ((low, (1 + 1 / n) ** n), (high, (1 + 1 / n) ** (n + 1))):
            assert abs(float(told) - true) <= 0.51 * 10 ** -len(told.partition(".")[2]), n
    assert round((1 + 1 / 12) ** 12, 3) == 2.613 and round(0.99 ** 100, 2) == 0.37
    a, b = Q(0), Q(1)
    row = [a, b]
    while len(row) < 6:
        row.append((row[-1] + row[-2]) / 2)
    assert ", ".join(str(v) if v.denominator == 1 else rf"\frac{{{v.numerator}}}{{{v.denominator}}}" for v in row) + r", \dots" in text(15)
    sums = [sum(Q(1, k + i) for i in range(1, k + 1)) for k in (1, 2, 3, 100000)]
    assert sums[:3] == [Q(1, 2), Q(7, 12), Q(37, 60)] and abs(float(sums[3]) - math.log(2)) < 1e-5


def test_the_powers_beat_n():
    for q in (1.1, 1.5, 2, 3):
        h = q - 1
        for n in range(2, 60):
            assert q ** n >= 1 + n * h and q ** n >= n * (n - 1) / 2 * h * h and n / q ** n <= 2 / ((n - 1) * h * h) + 1e-12
    for n in range(2, 500):
        assert 0 <= n ** (1 / n) - 1 <= (2 / (n - 1)) ** 0.5
        assert (1 + Q(1, n)) ** n > (1 + Q(1, n - 1)) ** (n - 1) if n < 40 else True
        assert (1 + Q(1, n)) ** (n + 1) < (1 + Q(1, n - 1)) ** n if n < 40 else True


def test_the_checks_can_fail():
    with pytest.raises(AssertionError):
        check_answers(LESSONS[3], [0] * 9)
