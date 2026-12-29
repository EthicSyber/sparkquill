"""The math tools for sequences of functions, compared with values worked out another way."""
import itertools
import math
import random
from fractions import Fraction as F

import pytest

from sparkquill.errors import SparkQuillError
from sparkquill.mathkit import run

from .test_family_lessons import coins, pudding, size
from .test_strict_lessons import area

FAMILIES = {   # the functions, their limit, and both again in Python
    "x/(1 + n*x^2)": ("0", lambda n, x: x / (1 + n * x * x), lambda x: 0), "n*x*(1 - x)^n": ("0", lambda n, x: n * x * (1 - x) ** n, lambda x: 0),
    "sqrt(x^2 + 1/n)": ("abs(x)", lambda n, x: math.sqrt(x * x + 1 / n), abs), "(1 + x/n)^n": ("e^x", lambda n, x: (1 + x / n) ** n, math.exp),
    "sin(n*x)/n": ("0", lambda n, x: math.sin(n * x) / n, lambda x: 0), "x*e^(-n*x)": ("0", lambda n, x: x * math.exp(-n * x), lambda x: 0),
    "x^n*(1 - x)": ("0", lambda n, x: x ** n * (1 - x), lambda x: 0), "x + 3/n": ("x", lambda n, x: x + 3 / n, lambda x: x)}
SHOWN = (1, 2, 4, 8, 16, 32)


def number(text):
    return float(run(f"decimal({text}, 14)").text.replace("*10^(", "e").rstrip(")"))


def numbers(line):
    return [number(p) for p in run(line).text.strip("[]").split(", ")]


@pytest.mark.parametrize("text", FAMILIES)
def test_distances_and_areas(text):
    goal, f, g = FAMILIES[text]
    far = numbers(f"distances({text}, {goal}, 0, 1)")
    assert far == pytest.approx([size(lambda x, n=n: f(n, x) - g(x)) for n in SHOWN], abs=2e-4)
    assert numbers(f"limitareas({text}, {goal}, 0, 1)") == pytest.approx([area(lambda x, n=n: f(n, x), 0, 1) for n in SHOWN], abs=1e-4)


@pytest.mark.parametrize("text", [t for t in FAMILIES if t != "n*x*(1 - x)^n"])
def test_the_first_function_that_is_close_enough(text):
    goal, f, g = FAMILIES[text]
    n = int(run(f"uniformfrom({text}, {goal}, 0, 1, 1/12)").text)
    assert size(lambda x: f(n, x) - g(x)) < 1 / 12 <= size(lambda x: f(n - 1, x) - g(x)) + 1e-6


def test_no_function_is_close_enough():
    assert run("uniformfrom(x^n, 0, 0, 1, 1/100)").text == "none found"
    assert run("uniformfrom(n*x*(1 - x)^n, 0, 0, 1, 1/5)").text == "none found"


def test_limits_at_places():
    assert run("pointlimit(x^n, [0, 1/2, 1])").text == "[0, 0, 1]"
    assert run("pointlimit(sqrt(x^2 + 1/n), 1/8)").text == "1/8"
    assert run("pointlimit((1 + x/n)^n, 2)").text == "e^2"
    assert "no limit" in run("pointlimit(x^n, 3)").note


def test_largest_distance_of_two_functions():
    assert run("supnorm(x^2, x, 0, 1)").text == "1/4" and run("supnorm(x^2 - 3, 0, 1)").text == "3"
    r = random.Random(5)
    for _ in range(12):
        a, b, c = (r.randint(-5, 5) for _ in range(3))
        assert number(run(f"supnorm(x^3 + {a}x, {b}x^2 + {c}, -1, 2)").text) == pytest.approx(size(lambda x, a=a, b=b, c=c: x ** 3 + a * x - b * x * x - c, -1, 2), abs=1e-4)


def test_small_values_are_compared_exactly():
    """1/2^32 is tiny, but it's not 0."""
    assert run("extremes(x^32, 0, 1/2)").text == "[0, 1/4294967296]"
    assert numbers("distances(x^n, 0, 0, 1/2)")[-1] == pytest.approx(2 ** -32, rel=1e-6)


@pytest.mark.parametrize("line,roof,word", [
    ("mtest(x^n/n^2, -1, 1)", "1/n^2", "converges uniformly"), ("mtest(sin(n*x)/n^3, 0, 9)", "1/n^3", "converges uniformly"), ("mtest(x^n/n, 0, 1)", "1/n", "says nothing"),
    ("mtest(1/(n^2 + x^2), -3, 3)", "1/n^2", "converges uniformly"), ("mtest((-1)^n*x^n, 0, 1/3)", "(1/3)^n", "converges uniformly"), ("mtest(cos(3^n*x)/2^n, 0, 1)", "1/2^n", "converges uniformly")])
def test_roofs(line, roof, word):
    a = run(line)
    assert a.text == roof and word in a.note


def test_bernstein():
    assert run("bernstein(x^2, 4)").text == "3x^2/4 + x/4"
    for f, text in ((lambda x: x ** 3 - x, "x^3 - x"), (lambda x: abs(x - F(1, 3)), "abs(x - 1/3)")):
        for n in (1, 3, 6):
            said = run(f"bernstein({text}, {n})").text
            for x in (F(0), F(1, 4), F(2, 3), F(1)):
                assert number(f"({said.replace('x', f'({x})')})") == pytest.approx(float(coins(f, n, x)))


def test_contractions():
    assert run("contraction(cos(x), 0, 1)").text == "sin(1)" and run("contraction(x^2, 0, 1)").text == "2"
    n = int(run("contraction(x/2 + 1, 0, 4, 1/100)").text)
    assert 4 / 2 ** n < 0.01 <= 4 / 2 ** (n - 1)
    x, y = 0.0, 1.0
    for _ in range(int(run("contraction(cos(x), 0, 1, 1/1000)").text)):
        x, y = math.cos(x), math.cos(y)
    assert abs(x - y) < 1e-3
    assert run("contraction(2x, 0, 1, 1/10)").text == "no promise"


def test_rounds_and_series():
    assert run("picard(y, 0, 1, 4)").text == "x^4/24 + x^3/6 + x^2/2 + x + 1" == run("seriessolve([1], [1], 4)").text
    assert run("picard(1 + y^2, 0, 0, 2)").text == "x^3/3 + x"
    r = random.Random(3)
    for _ in range(10):   # y'' = p*y + q*y' : put the polynomial back in, up to a small rest
        p, q, a, b = (r.randint(-3, 3) for _ in range(4))
        rows = run(f"seriessolve([{p}, {q}], [{a}, {b}], 9)").table["rows"]
        ds = [F(row[1]) for row in rows]
        assert ds[:2] == [a, b] and all(z == p * x + q * y for x, y, z in zip(ds, ds[1:], ds[2:]))
        assert all(F(row[2]) == d / math.factorial(k) for k, (row, d) in enumerate(zip(rows, ds)))


def test_blancmange():
    for q in range(1, 16):
        for p in range(q + 1):
            assert float(F(run(f"blancmange({p}/{q})").text)) == pytest.approx(float(pudding(F(p, q))))
            assert F(run(f"blancmange({p}/{q}, 5)").text) == pudding(F(p, q), 5)
    assert number(run("blancmange(sqrt(2))").text) == pytest.approx(float(pudding(F(math.sqrt(2)), 45)), abs=1e-9)


@pytest.mark.parametrize("line", ["pointlimit(x + y, 1)", "distances(x^n, n, 0, 1)", "supnorm(1/x, 0, 1)", "bernstein(x, 99)", "bernstein(1/x, 3)", "picard(a*y, 0, 1, 2)", "picard(y, 0, 1, 50)", "seriessolve([1], [1, 2], 3)",
                                  "seriessolve([1], [1], 99)", "blancmange(1/1009)", "blancmange(x)", "blancmange(1/3, 99)", "mtest(x/(n^2 + x^2), 0, 5)", "distances(x/n, 0, 1, 1)", "uniformfrom(x/n, 0, 0, 1, -1)"])
def test_clear_errors(line):
    with pytest.raises(SparkQuillError):
        run(line)


def test_steps_end_with_the_solution():
    trees = [t for _, t in run("picard(2x*y, 0, 1, 3)").steps]
    assert len(trees) == 4 and all(a != b for a, b in itertools.pairwise(trees))
