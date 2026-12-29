"""The math tools for peaks and valleys, against places that are found by walking and values that are found by trying."""
import math
import random
import re

import pytest

from sparkquill.errors import MathError
from sparkquill.mathkit import run
from sparkquill.mathkit.expr import compile_real, expr

from .test_peak_lessons import bend, best, kind, level
from .test_surface_lessons import grad


def number(text: str) -> float:
    return compile_real(expr(text))({})


def place(text: str) -> tuple:
    return tuple(number(p) for p in text[1:-1].split(","))


def rule_of(text: str):
    f = compile_real(expr(text))
    return lambda *p: f(dict(zip("xyz", p)))


def some_rule(rng: random.Random) -> str:
    a, b, c = (rng.choice([-3, -2, -1, 1, 2, 3]) for _ in range(3))
    return rng.choice([f"x^3 + y^3 + {3 * a}x*y", f"x^4 + y^4 + {4 * a}x*y", f"x*y*({a} + {b}x + {c}y)", f"x*y + {abs(a) * 8}/x + {abs(b)}/y", f"{a}x*e^(-x^2 - y^2)", f"{a}x^2 + {b}x*y + {c}y^2 + x - {abs(b)}y",
                       f"x^3 - {3 * abs(a)}x + {b}y^2", f"1/(x^2 + {abs(a)}y^2 + {abs(b)})", f"x^2*y + {a}y^2 + {b}x^2"]).replace("+ -", "- ")


@pytest.mark.parametrize("seed", range(25))
def test_level_places_are_all_found(seed):
    text = some_rule(random.Random(seed))
    f, said = rule_of(text), run(f"critical({text})")
    rows = [] if said.text == "none" else said.table["rows"]
    if any(r[3] == "level all along" for r in rows):
        return
    found = [place(r[0]) for r in rows]
    for p, (_, height, d, words) in zip(found, rows):
        assert max(map(abs, grad(f, *p))) < 1e-6 and abs(f(*p) - number(height)) < 1e-9 and abs(bend(f, *p) - number(d)) < 1e-3 * (1 + abs(number(d)))
        assert words == "unclear" or kind(f, *p) == f"A {words}"
        assert run(f"secondtest({text}, {rows[found.index(p)][0]})").text == words
    assert all(any(math.dist(p, q) < 1e-3 for q in found) for p in level(f, (-4, 4))), text


REGIONS = [("x^2 + y^2 <= 4", lambda x, y: x * x + y * y <= 4), ("(0, 0), (3, 2)", lambda x, y: 0 <= x <= 3 and 0 <= y <= 2),
           ("x^2 + 4y^2 <= 4", lambda x, y: x * x + 4 * y * y <= 4), ("4 >= x^2 + y^2", lambda x, y: x * x + y * y <= 4)]


@pytest.mark.parametrize("rule", ["x^2 - 2x*y + 2y", "x^2 + 2y^2 - x", "x*y", "3x - y + 1", "x^2 + y^2 - 6x"])
@pytest.mark.parametrize("region, inside", [r for r in REGIONS])
def test_the_best_value_in_a_region(rule, region, inside):
    if rule.startswith("x^2 - 2x*y") and "^" in region:
        return   # that leads to an equation of degree 4
    found = re.fullmatch(r"smallest (.+), largest (.+)", run(f"within({rule}, {region})").text)
    for sign, text in ((-1, found[1]), (1, found[2])):
        assert abs(best(rule_of(rule), inside, ((-3, 3), (-3, 3)), sign) - number(text)) < 2e-2


@pytest.mark.parametrize("line, text", [
    ("lagrange(x*y, x^2 + 4y^2 = 8)", "smallest -2, largest 2"), ("lagrange(x + 2y, x^2 + y^2 = 5)", "smallest -5, largest 5"), ("lagrange(x*y, x + y = 10)", "largest 25"), ("lagrange(x^2 + y^2, x + 2y = 5)", "smallest 5"),
    ("lagrange(x + y + z, x^2 + y^2 + z^2 = 27)", "smallest -9, largest 9"), ("lagrange(z, x^2 + y^2 = 1, x + y + z = 1)", "smallest 1 - sqrt(2), largest 1 + sqrt(2)"), ("within(sin(x) + y, (0, 0), (3, 1))", "smallest 0, largest 2"),
    ("within(x^2 + y^2, x + y >= 2)", "smallest 2"), ("closeup(e^x*cos(y), (0, 0))", "x^2/2 - y^2/2 + x + 1"), ("square(x^2 + 4x*y + 5y^2 - 6y + 3)", "(y - 3)^2 + (x + 2y)^2 - 6"), ("descend(x^2 + 3y^2, (4, 2), 0.1, 3)", "(2.048, 0.128)"),
    ("critical(sqrt(x^2 + y^2))", "none"), ("secondtest(x^4 + y^4, (0, 0))", "unclear"), ("secondtest(x*y, (1, 2))", "not level"), ("secondtest(-x^2 - y^2 - z^2, (0, 0, 0))", "peak"),
    ("solve(y*(1 - 2x - y) = 0, x*(1 - x - 2y) = 0)", "(x = 0, y = 1) or (x = 1/3, y = 1/3) or (x = 0, y = 0) or (x = 1, y = 0)"), ("solve(x*y = 0, x + y = 2)", "(x = 2, y = 0) or (x = 0, y = 2)"), ("solve(e^(x*y) = 0, x + y = 2)", "no solution"),
])
def test_what_the_tools_say(line, text):
    assert run(line).text == text


def test_the_multiplier_is_the_price_of_the_rule():
    value = lambda c: number(run(f"lagrange(x*y, x + 3y = {c})").text.removeprefix("largest "))  # noqa: E731
    times = number(run("lagrange(x*y, x + 3y = 12)").table["rows"][0][2])
    assert abs((value(13) - value(11)) / 2 - times) < 1e-9


def test_closeup_has_the_same_bends():
    for text, at in (("ln(1 + x*y)", (1, 1)), ("x^3*y - y^2", (2, -1)), ("sqrt(x^2 + y^2)", (3, 4))):
        f, g = rule_of(text), rule_of(run(f"closeup({text}, {at})").text)
        assert abs(f(*at) - g(*at)) < 1e-12 and math.dist(grad(f, *at), grad(g, *at)) < 1e-6 and abs(bend(f, *at) - bend(g, *at)) < 1e-3


@pytest.mark.parametrize("line", ["critical(a*b*c*d + g)", "critical(sin(x) + y^2)", "lagrange(x*y, x < 2)", "lagrange(x^2 + y^2, x^2 + y^2 = 1)", "lagrange(x + y, x + y = 2, x - y = 0)", "within(1/x, (-1, -1), (1, 1))", "within(x*y, (0, 0))",
                                  "within(x*y, (0, 0), (1, 1), (2, 2))", "within(x*y, x = 2)", "within(x*y*z, (0, 0), (1, 1))", "descend(x^2 + 3y^2, (4, 2), 1, 100)", "descend(x*y, (1, 1), 0.1, 0)", "square(x*y)", "secondtest(x*y, (a, 1))"])
def test_what_cant_be_done_is_said(line):
    with pytest.raises(MathError) as caught:
        run(line)
    assert caught.value.code.value.startswith("SQ_MATH") and caught.value.message.endswith((".", "?"))


def test_steps_name_every_case():
    said = [words for words, _ in run("critical(x*y*(1 - x - y))").steps]
    assert sum("product" in w for w in said) >= 2 and said[0] == "At a level place, every slope is 0."
