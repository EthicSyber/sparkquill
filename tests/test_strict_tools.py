"""The math tools for slopes and areas with proof, compared with values worked out another way."""
import math
import random
import re
from fractions import Fraction as F

import pytest

from sparkquill.errors import SparkQuillError
from sparkquill.mathkit import run

FUNCTIONS = {
    "x^2 - 3x": lambda x: x * x - 3 * x, "x^3 - 2x": lambda x: x ** 3 - 2 * x, "exp(-x)": lambda x: math.exp(-x), "sin(2x)": lambda x: math.sin(2 * x),
    "1/(x^2 + 1)": lambda x: 1 / (x * x + 1), "abs(x - 1) + 2x": lambda x: abs(x - 1) + 2 * x, "sqrt(x + 4)": lambda x: math.sqrt(x + 4), "x*exp(-x)": lambda x: x * math.exp(-x),
    "x^4 - 2x^2": lambda x: x ** 4 - 2 * x * x}
SLOPES = {
    "x^2 - 3x": lambda x: 2 * x - 3, "x^3 - 2x": lambda x: 3 * x * x - 2, "exp(-x)": lambda x: -math.exp(-x), "sin(2x)": lambda x: 2 * math.cos(2 * x),
    "1/(x^2 + 1)": lambda x: -2 * x / (x * x + 1) ** 2, "sqrt(x + 4)": lambda x: 1 / (2 * math.sqrt(x + 4)), "x*exp(-x)": lambda x: (1 - x) * math.exp(-x), "x^4 - 2x^2": lambda x: 4 * x ** 3 - 4 * x}


def number(text):
    """The value of an answer in words, such as ``2ln(2)``."""
    return float(run(f"decimal({text}, 14)").text)


def places(line):
    """The places in an answer such as ``x = 1 or x = 2``."""
    return [number(p.split("=")[1]) for p in run(line).text.split(" or ")]


@pytest.mark.parametrize("text", FUNCTIONS)
def test_lower_and_upper_sums(text):
    f, r = FUNCTIONS[text], random.Random(text)
    for _ in range(4):
        a, w, n = r.randint(-3, 1), r.randint(1, 4), r.randint(1, 9)
        low, high = (float(number(p)) for p in run(f"darboux({text}, {a}, {a + w}, {n})").text.strip("[]").split(", "))
        grid = [[f(a + w * (k + i / 400) / n) for i in range(401)] for k in range(n)]
        assert low == pytest.approx(sum(map(min, grid)) * w / n, abs=1e-3)
        assert high == pytest.approx(sum(map(max, grid)) * w / n, abs=1e-3)


@pytest.mark.parametrize("text", FUNCTIONS)
def test_enough_pieces_are_enough(text):
    f, r = FUNCTIONS[text], random.Random(text)
    for small in (F(1, 2), F(1, 10)):
        a, w = r.randint(-2, 1), r.randint(1, 3)
        answer = run(f"enoughpieces({text}, {a}, {a + w}, {small})")
        n = int(answer.text)

        def gap(n):
            grid = [[f(a + w * (k + i / 50) / n) for i in range(51)] for k in range(n)]  # noqa: B023
            return sum(max(v) - min(v) for v in grid) * w / n  # noqa: B023
        assert gap(n) < small
        if answer.note.startswith("One less"):
            assert gap(n - 1) >= float(small) - 1e-9


@pytest.mark.parametrize("text", SLOPES)
def test_promised_places(text):
    f, d, r = FUNCTIONS[text], SLOPES[text], random.Random(text)
    seen = 0
    for _ in range(12):
        a, w = r.randint(-3, 1), r.randint(1, 4)
        b = a + w
        m = F(d(a + w * r.random())).limit_denominator(8)
        try:
            found = run(f"whereslope({text}, {m}, {a}, {b})")
        except SparkQuillError:
            continue
        signs = [d(a + w * i / 2000) - float(m) for i in range(1, 2000)]
        if found.text == "no place":
            assert not any(u * v < 0 for u, v in zip(signs, signs[1:]))
            continue
        for p in places(f"whereslope({text}, {m}, {a}, {b})"):
            assert a < p < b and d(p) == pytest.approx(float(m), abs=1e-6)
            seen += 1
        for p in places(f"restplace({text}, {a}, 0, {b})"):
            assert d(p) == pytest.approx((f(b) - f(a)) / w, abs=1e-6)
    assert seen


def test_rest_place():
    for line, third, wanted in [("restplace(e^x, 0, 2, 1)", math.exp, 6 * (math.e - 2.5)), ("restplace(sin(x), 0, 2, 1)", lambda x: -math.cos(x), 6 * (math.sin(1) - 1)),
                                ("restplace(x^4, 0, 2, -1)", lambda x: 24 * x, -6), ("restplace(1/x, 1, 2, 2)", lambda x: -6 / x ** 4, 6 * (0.5 - 1))]:
        for p in places(line):
            assert third(p) == pytest.approx(wanted, abs=1e-8)
    assert run("restplace(x^2, 0, 1, 3)").text == "0 < x < 3"


def test_rolle_and_cauchy():
    assert run("rolle(x^3 - 3x, 0, sqrt(3))").text == "x = 1"
    assert run("rolle(abs(x), -1, 1)").text == "no place" and "x = 0" in run("rolle(abs(x), -1, 1)").note
    assert run("rolle(x^2, 0, 1)").text == "no promise"
    for p, q in ((3, 2), (4, 3), (5, 2)):
        for b in (1, 2, 5):
            [c] = places(f"cauchymean(x^{p}, x^{q}, 0, {b})")
            assert p * c ** (p - 1) * b ** q == pytest.approx(q * c ** (q - 1) * b ** p)


@pytest.mark.parametrize("line, answer", [
    ("abs(x), 0", "a corner"), ("x*abs(x), 0", "0"), ("cbrt(x), 0", "an upright tangent"), ("sqrt(abs(x)), 0", "a tip"), ("x^2*sin(1/x), 0", "0"), ("x*sin(1/x), 0", "no slope"),
    ("abs(x - 2) + 3x, 2", "a corner"), ("sqrt(x), 0", "an upright tangent"), ("x^(3/2), 0", "0"), ("abs(x^2 - 4), 2", "a corner"), ("abs(x)^3, 0", "0"), ("abs(x)*sin(x), 0", "0"),
    ("exp(-1/x^2), 0", "0"), ("sin(x)/x, 0", "0"), ("ln(x), 1/2", "2"), ("abs(sin(x)), pi", "a corner")])
def test_kinds_of_slopes(line, answer):
    assert run(f"slopekind({line})").text == answer


def test_both_sides_of_a_corner():
    r = random.Random(4)
    for _ in range(20):
        a, b, c, d = r.randint(1, 5), r.randint(-5, 5), r.randint(-4, 4), r.randint(-3, 3)
        out = run(f"slopekind({a}*abs(x - {c}) + {b}x + {d}, {c})")
        assert out.text == "a corner" and out.table["rows"] == [[str(b - a), str(b + a)]]


def test_a_limit_at_a_corner():
    """Once, the bars made this one endless."""
    r = random.Random(5)
    for _ in range(30):
        a, b, c = r.randint(1, 5), r.randint(-5, 5), r.randint(-4, 4)
        e = f"({a}*abs(x - {c}) + {b}x - {b}*{c})/(x - {c})"
        assert run(f"limit({e}, x, {c}, 1)").text == str(b + a) and run(f"limit({e}, x, {c}, -1)").text == str(b - a)
        with pytest.raises(SparkQuillError):
            run(f"limit({e}, x, {c})")


def test_smooth_glue():
    r = random.Random(6)
    for _ in range(20):
        a, b, c = (r.randint(-5, 5) for _ in range(3))
        assert run(f"smoothglue(x^2, a*x + b, {c})").text == f"[{2 * c}, {-c * c}]"
        at = r.choice([-2, -1, 1, 3])
        # the right piece is chosen first, and the tool has to find its numbers again
        m, n = 2 * a * at, a * at * at + b
        assert run(f"smoothglue(a*x^2 + b, {m}*x + {n - m * at}, {at})").text == f"[{a}, {b}]"


def test_sums_with_your_own_cuts():
    r = random.Random(7)
    for _ in range(20):
        cuts = sorted(r.sample(range(-5, 9), r.randint(2, 6)))
        tags = [F(r.randint(a * 4, b * 4), 4) for a, b in zip(cuts, cuts[1:])]
        said = run(f"cutsum(x^2 - x, {cuts}, [{', '.join(map(str, tags))}])").text
        assert F(said) == sum((b - a) * (t * t - t) for a, b, t in zip(cuts, cuts[1:], tags))
        low, high = (F(p) for p in run(f"darboux(x^2 + x, {cuts})").text.strip("[]").split(", "))
        assert low <= F((cuts[-1] ** 3 - cuts[0] ** 3), 3) + F(cuts[-1] ** 2 - cuts[0] ** 2, 2) <= high


def test_popcorn():
    for n in (1, 2, 3, 7, 10, 24, 60):
        total = F(0)
        for k in range(n):
            q = 1
            while not any(F(k, n) <= F(p, q) <= F(k + 1, n) for p in range(q + 1)):
                q += 1
            total += F(1, q)
        said = run(f"popcornsum({n})").text
        assert float(F(said)) == pytest.approx(float(total / n), rel=1e-9)
    values = [float(F(re.sub(r"\s", "", run(f"popcornsum({n})").text))) for n in (10, 100, 1000, 2000)]
    assert values == sorted(values, reverse=True) and values[-1] < 0.03


@pytest.mark.parametrize("line", ["slopekind(1/x, 0)", "slopekind(ln(x), -1)", "slopekind(x*y, 0)", "smoothglue(x^2, a*x, 1)", "smoothglue(x^2, a*b*x + b, 3)", "smoothglue(x^2, a + b, 3)",
                                  "rolle(1/x, -1, 1)", "rolle(x^2, 1, 0)", "cauchymean(x, y, 0, 1)", "whereslope(1/x, 1, -1, 1)", "restplace(x^2, 1, 1, 1)", "restplace(e^x, 0, 13, 1)",
                                  "darboux(1/x, 0, 1, 5)", "darboux(x, 0, 1, 41)", "darboux(x, 0, 1)", "darboux(x, [0, 2, 1])", "darboux(x, [0])", "enoughpieces(1/x, 0, 1, 1/10)",
                                  "enoughpieces(x, 0, 1, 0)", "cutsum(x, [0, 1, 3], [1])", "cutsum(x, [0, 1], [2])", "cutsum(1/x, [0, 1], [0])", "popcornsum(0)", "popcornsum(2001)"])
def test_mistakes_have_words(line):
    with pytest.raises(SparkQuillError):
        run(line)
