"""The math tools for numbers below zero, against plain Python, with random numbers from a fixed seed."""
import random
import re
from fractions import Fraction as F

import pytest

from sparkquill.errors import MathDomainError, MathLimitError, MathSyntaxError
from sparkquill.mathkit import run


def number(rng: random.Random, points: bool = False) -> str:
    size = str(rng.randint(0, 30)) + (f".{rng.randint(1, 9)}" if points else "")
    return f"-{size}" if rng.random() < 0.5 and size != "0" else size


def bracket(n: str) -> str:
    return f"({n})" if n.startswith("-") else n


@pytest.mark.parametrize("seed", range(80))
def test_a_sum_two_ways(seed):
    rng = random.Random(seed)
    points = seed % 4 == 0
    terms = [number(rng, points) for _ in range(rng.randint(2, 6))]
    line, right = terms[0], F(terms[0])
    for n in terms[1:]:
        sign = rng.choice("+-")
        line, right = f"{line} {sign} {bracket(n)}", right + (F(n) if sign == "+" else -F(n))
    walked, gathered = run(f"walk({line})"), run(f"gather({line})")
    assert F(walked.text) == F(gathered.text) == right, line
    # Follow the walk: every step starts where the last one ended, and goes as far as it says.
    at = F(re.fullmatch(r"Start at (-?[\d.]+)\.", walked.steps[0][0])[1])
    for words, _ in walked.steps[1:]:
        if "changes nothing" in words:
            continue
        size, way, start, end = re.search(r"Go ([\d.]+) to the (right|left): from (-?[\d.]+) to (-?[\d.]+)\.", words).groups()
        assert F(start) == at and F(end) - at == (F(size) if way == "right" else -F(size)), (line, words)
        assert ("past zero" in words) == (at * F(end) < 0)
        at = F(end)
    assert at == right


@pytest.mark.parametrize("seed", range(80))
def test_the_sign_of_a_product(seed):
    rng = random.Random(seed)
    factors = [rng.choice([-1, 1]) * rng.randint(1, 9) for _ in range(rng.randint(2, 6))]
    right = 1
    for n in factors:
        right *= n
    found = run(f"signs({'*'.join(bracket(str(n)) for n in factors)})")
    assert int(found.text) == right
    minus = sum(n < 0 for n in factors)
    assert ("no minus" if not minus else "one minus" if minus == 1 else f"{minus} minus signs") in found.steps[0][0]
    base, k = rng.randint(2, 6), rng.randint(2, 5)
    assert int(run(f"signs((-{base})^{k})").text) == (-base) ** k and int(run(f"signs(-{base}^{k})").text) == -(base ** k)


@pytest.mark.parametrize("seed", range(60))
def test_opposites_and_distances(seed):
    rng = random.Random(seed)
    a, b = number(rng, seed % 2 == 0), number(rng, seed % 3 == 0)
    assert F(run(f"opposite({a})").text) == -F(a)
    assert F(run(f"howfar({a}, {b})").text) == abs(F(a) - F(b))


@pytest.mark.parametrize("line", ["3 - 8", "-3 + 5", "5 - (-3)", "-3*4", "(-2)^4", "-12/(-4)", "-(-5)"])
def test_a_plain_calculation_shows_its_steps(line):
    found = run(line)
    assert found.steps and int(found.text) == eval(line.replace("^", "**").replace("/", "//"))


def test_what_the_tools_say():
    assert "Taking away -3 is the same as adding 3" in run("walk(5 - (-3))").steps[1][0]
    assert "exactly zero" in run("walk(-4 + 4)").steps[1][0] and "nothing is left" in run("gather(-4 + 4)").steps[-1][0]
    assert "counts 3 times" in run("signs((-2)^3)").steps[0][0] and "result is 0" in run("signs(-3*0)").steps[0][0]
    assert "0 is in between" in run("howfar(-4, 9)").steps[0][0] and "same side" in run("howfar(-4, -9)").steps[0][0]
    assert run("opposite(0)").text == "0" and run("opposite(-3/4)").text == "3/4" and run("words(-7.5)").text == "minus seven point five"


@pytest.mark.parametrize(("line", "error"), [
    ("walk(x + 1)", MathSyntaxError), ("gather(2*3 - 1)", MathSyntaxError), ("signs(3 - 4)", MathSyntaxError), ("signs(-4/0)", MathDomainError),
    ("opposite(sqrt(2))", MathSyntaxError), ("walk(" + " - ".join(["1"] * 25) + ")", MathLimitError), ("signs(-" + "9" * 25 + "*2)", MathLimitError),
])
def test_what_cant_be_done(line, error):
    with pytest.raises(error):
        run(line)
