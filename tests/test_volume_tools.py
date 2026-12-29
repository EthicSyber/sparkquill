"""The math tools for areas and solids, against sums over thousands of small pieces."""
import math
import random
import re

import pytest

from sparkquill.errors import MathError
from sparkquill.mathkit import run
from sparkquill.mathkit.expr import compile_real, expr

from .test_volume_lessons import FULL, UNIT, add_up, around, in_ball


def number(text: str) -> float:
    return compile_real(expr(text))({})


def rule_of(text: str, names: str = "xyz"):
    f = compile_real(expr(text))
    return lambda *p: f(dict(zip(names, p)))


def some_rule(rng: random.Random) -> str:
    a, b, c = (rng.randint(1, 4) for _ in range(3))
    return rng.choice([f"{a}x + {b}y + {c}", f"{a}x*y^2 + {b}", f"x^{a}*y", f"e^(x + {b}y)", f"cos({a}x) + y", f"{a}x/(y + {b})", f"sqrt(x + {a}y + {b})", f"abs(x - {a}y)", f"x*sin({a}y)"])


def some_borders(rng: random.Random) -> tuple[str, str, str]:
    """The lower and the upper border for y, and the last x. They start at x = 0 and don't cross."""
    k = rng.randint(1, 3)
    return rng.choice([("0", f"{k}x", "2"), (f"{k}x", f"{2 * k}", "2"), ("x^2", "x", "1"), ("0", f"{k}x^2", "1"), (f"x^3/{k}", f"{k}x + {k}", "1"), ("0", "sqrt(x)", "4"), ("-x", "x", "1"), ("0", f"{k}", "3")])


def by_hand(f, low: str, high: str, end: float, pieces: int = 8) -> float:
    a, b = rule_of(low, "x"), rule_of(high, "x")
    return add_up(f, (0, end), (a, b), pieces=pieces)


@pytest.mark.parametrize("seed", range(40))
def test_a_double_integral_is_the_sum_of_its_pieces(seed):
    rng = random.Random(seed)
    text, (low, high, end) = some_rule(rng), some_borders(rng)
    said = number(run(f"double({text}, (y, {low}, {high}), (x, 0, {end}))").text)
    assert abs(said - by_hand(rule_of(text), low, high, float(end))) < 2e-3 * (1 + abs(said)), text


@pytest.mark.parametrize("seed", range(40))
def test_the_other_order_covers_the_same_region(seed):
    rng = random.Random(seed)
    low, high, end = some_borders(rng)
    turned = run(f"swaporder(x + y^2, (y, {low}, {high}), (x, 0, {end}))").text
    parts = re.findall(r"double\(x \+ y\^2, \(x, (.+?)\), \(y, (.+?)\)\)|double\(y\^2 \+ x, \(x, (.+?)\), \(y, (.+?)\)\)", turned)
    assert parts, turned
    total = 0.0
    for a, b, c, d in parts:
        first, last = (a or c).split(", ")
        total += add_up(lambda y, x: x + y * y, tuple(number(v) for v in (b or d).split(", ")), (rule_of(first, "y"), rule_of(last, "y")), pieces=8)
    assert abs(total - by_hand(lambda x, y: x + y * y, low, high, float(end))) < 1e-3, turned


@pytest.mark.parametrize("rule, edge", [("x^2 + y^2", "3"), ("x*y", "2"), ("sqrt(x^2 + y^2)", "1 + cos(t)"), ("x", "2cos(t)"), ("e^(x^2 + y^2)", "1")])
def test_polar_coordinates_bring_the_factor_along(rule, edge):
    low, high = "0", "pi/2"
    said = number(run(f"inpolar({rule}, (r, 0, {edge}), (t, {low}, {high}))").text)
    assert abs(said - around(rule_of(rule), (0, math.pi / 2), (0, rule_of(edge, "t")))) < 1e-8 * (1 + abs(said))


@pytest.mark.parametrize("rule", ["1", "z^2", "x^2 + y^2", "sqrt(x^2 + y^2 + z^2)", "x + 1"])
def test_solids_in_round_coordinates(rule):
    f = rule_of(rule)
    ball = number(run(f"insphere({rule}, (r, 0, 2), (p, 0, pi/2), (t, 0, 2pi))").text)
    assert abs(ball - in_ball(f, (0, math.pi / 2), (0, 2))) < 1e-7
    can = number(run(f"incylinder({rule}, (z, 0, 4 - r^2), (r, 0, 2), (t, 0, 2pi))").text)
    assert abs(can - add_up(lambda t, r, z: f(r * math.cos(t), r * math.sin(t), z) * r, FULL, (0, 2), (0, lambda t, r: 4 - r * r), pieces=2)) < 1e-3


@pytest.mark.parametrize("line, text", [
    ("double(x*y, (y, 0, x), (x, 0, 2))", "2"), ("double(x*y, (y, 0, a), (x, 0, b))", "a^2*b^2/4"), ("double(x, (y, x, 0), (x, 0, 1))", "-1/3"), ("double(1/(x + y)^2, (y, 1, 2), (x, 0, 1))", "ln(4/3)"),
    ("double(1, (y, -sqrt(1 - x^2), sqrt(1 - x^2)), (x, -1, 1))", "pi"), ("triple(x, (z, 0, 1 - x - y), (y, 0, 1 - x), (x, 0, 1))", "1/24"), ("inpolar(e^(-x^2 - y^2), (r, 0, inf), (t, 0, 2pi))", "pi"),
    ("inpolar(1, (r, 0, 2cos(3t)), (t, -pi/6, pi/6))", "pi/3"), ("swaporder(e^(y^2), (y, x, 1), (x, 0, 1))", "double(e^(y^2), (x, 0, y), (y, 0, 1))"),
    ("swaporder(x, (y, 0, 4 - x^2), (x, -1, 2))", "double(x, (x, -1, sqrt(4 - y)), (y, 0, 3)) + double(x, (x, -sqrt(4 - y), sqrt(4 - y)), (y, 3, 4))"), ("swaporder(1, (y, x^3, 8), (x, 0, 2))", "double(1, (x, 0, cbrt(y)), (y, 0, 8))"),
    ("areafactor(r*cos(t), r*sin(t))", "r"), ("areafactor(r*sin(p)*cos(t), r*sin(p)*sin(t), r*cos(p))", "-r^2*sin(p)"), ("averageover(x*y, (y, 0, 3), (x, 0, 2))", "3/2"), ("averageover(sqrt(x^2 + y^2), (r, 0, 1), (t, 0, 2pi))", "2/3"),
    ("balance(1, (y, 0, x), (x, 0, 3))", "(2, 1)"), ("balance(1, (r, 0, 1), (p, 0, pi/2), (t, 0, 2pi))", "(0, 0, 3/8)"), ("balance(k*z, (z, 0, h), (r, 0, R), (t, 0, 2pi))", "(0, 0, 2h/3)"),
    ("inertia(1, (r, 0, a), (p, 0, pi), (t, 0, 2pi))", "8pi*a^5/15"), ("gridsum(x*y, (x, 0, 2, 2), (y, 0, 4, 2))", "16"), ("integrate(k*cos(t), t, 0, 2pi)", "0"),
])
def test_what_the_tools_say(line, text):
    assert run(line).text == text


def test_a_plate_balances_where_all_the_turning_cancels():
    f = rule_of("x + 2y + 1")
    x, y = (number(v) for v in run("balance(x + 2y + 1, (y, 0, 4 - x^2), (x, 0, 2))").text[1:-1].split(", "))
    over = lambda g: add_up(g, (0, 2), (0, lambda x: 4 - x * x))  # noqa: E731
    assert abs(over(lambda u, v: (u - x) * f(u, v))) < 1e-9 and abs(over(lambda u, v: (v - y) * f(u, v))) < 1e-9


def test_more_boxes_come_closer():
    true = add_up(lambda x, y: math.exp(x * y), UNIT, UNIT)
    gaps = [abs(number(run(f"gridsum(e^(x*y), (x, 0, 1, {n}), (y, 0, 1, {n}))").text) - true) for n in (2, 8, 32)]
    assert gaps[0] > 10 * gaps[1] > 100 * gaps[2] > 0


def test_steps_go_from_the_inside_to_the_outside():
    said = run("double(x*y, (y, 0, x), (x, 0, 2))").steps
    assert len(said) >= 2 and "y" in said[0][0]


@pytest.mark.parametrize("line", ["double(1/(x + y)^2, (y, 0, 1), (x, 0, 1))", "double(1/(x - y), (y, 0, 1), (x, 0, 1))", "double(1, (y, x, 1), (y, 0, 1))", "triple(x, (z, 0, 1), (y, 0, z), (x, 0, 1))", "inpolar(1, (r, 0, 1), (x, 0, 1))",
                                  "inpolar(1/(x^2 + y^2), (r, 0, 1), (t, 0, 2pi))", "swaporder(1, (y, 0, x - 1), (x, 0, 2))", "swaporder(1, (y, 0, 0), (x, 0, 2))", "gridsum(x*y, (x, 0, 2, 0), (y, 0, 4, 2))", "gridsum(x*y, (x, 0, 2, 999), (y, 0, 4, 2))",
                                  "gridsum(a*x, (x, 0, 2, 2), (y, 0, 4, 2))", "areafactor(u*v, u + v + w)", "balance(x, (y, -1, 1), (x, -1, 1))", "averageover(x, (y, 0, 0), (x, 0, 1))", "double(x*y, (y, 0, x))"])
def test_what_cant_be_done_is_said(line):
    with pytest.raises(MathError) as caught:
        run(line)
    assert caught.value.code.value.startswith("SQ_MATH") and caught.value.message.endswith((".", "?"))
