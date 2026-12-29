"""The tools for continuity: delta, gaps, sets, covers, strange functions and fixed points, each checked by trying many places."""
from __future__ import annotations

import math
from fractions import Fraction as F

import pytest

from sparkquill.errors import MathDomainError, MathError, SparkQuillError
from sparkquill.mathkit import run
from sparkquill.mathkit.expr import compile_real, evalf, expr


def number(text: str) -> float:
    return math.inf if text == "inf" else evalf(expr(text))


@pytest.mark.parametrize("f, at, error", [
    ("x^2", "3", "1/10"), ("3x - 1", "2", "1/100"), ("1/x", "1/2", "1/10"), ("sqrt(x)", "4", "1/10"), ("sqrt(x)", "0", "1/10"),
    ("x^3 - x", "1", "1/10"), ("exp(x)", "0", "1/10"), ("sin(x)", "0", "1/2"), ("sin(x/10)", "0", "1/2"), ("abs(x - 2)", "2", "1/7"), ("ln(x)", "1", "1/5")])
def test_delta_is_the_largest_one(f, at, error):
    go, place, eps = compile_real(expr(f)), number(at), number(error)
    size, goal = number(run(f"delta({f}, {at}, {error})").text), go({"x": place})

    def far(x: float) -> float:
        try:
            return abs(go({"x": x}) - goal)
        except MathDomainError:
            return 0.0

    assert all(far(place + way * size * k / 500) < eps for way in (-1, 1) for k in range(500))
    assert max(far(place + way * size * 1.001) for way in (-1, 1)) > eps


def test_delta_where_there_is_none():
    assert run("delta(sin(x), 0, 3)").text == run("delta(7, 2, 1/10)").text == "inf"
    assert run("delta((x^2 - 4)/(x - 2), 2, 1/100)").text == "1/100"
    assert run("delta(sqrt(x), 1, 2)").text == "8"
    for wrong in ("delta(abs(x)/x, 0, 1/2)", "delta(1/x^2, 0, 1)", "delta(x, 1, 0)", "delta(x*y, 0, 1)", "delta(x, y, 1)"):
        with pytest.raises(SparkQuillError) as caught:
            run(wrong)
        assert isinstance(caught.value, MathError)


@pytest.mark.parametrize("f, at, kind", [
    ("abs(x)/x", 0, "a jump"), ("floor(x)", 2, "a jump"), ("(x^2 - 4)/(x - 2)", 2, "a hole"), ("sin(x)/x", 0, "a hole"), ("x*sin(1/x)", 0, "a hole"),
    ("1/x", 0, "a pole"), ("1/(x - 3)^2", 3, "a pole"), ("exp(1/x)", 0, "a pole"), ("sin(1/x)", 0, "a wild gap"), ("sqrt(x)", 0, "no gap"), ("x^2", 5, "no gap")])
def test_kinds_of_gaps(f, at, kind):
    assert run(f"kindofgap({f}, {at})").text == kind


def test_glue():
    assert run("glue(x^2 + c, 3x, 2)").text == "c = 2"
    assert run("glue(c*x + 1, x^2, 3)").text == "c = 8/3"
    assert "can't meet" in run("glue(c*x + 1, x^2, 0)").note
    assert "whatever" in run("glue(c*x, x^2, 0)").note


@pytest.mark.parametrize("text, kind, compact", [
    ("x^2 < 2", "open", "no"), ("x^2 <= 2", "closed", "yes"), ("0 < x and x <= 1", "neither", "no"), ("x >= 3", "closed", "no"), ("x != 2", "open", "no"),
    ("{1, 2, 3}", "closed", "yes"), ("x^2 >= 0", "open and closed", "no"), ("x^2 < 0", "open and closed", "yes"), ("x^2*(x - 5) <= 0 and x > -1", "neither", "no")])
def test_open_and_closed(text, kind, compact):
    found = run(f"openclosed({text})")
    assert found.text == kind and found.table["rows"][0][3] == compact


def test_a_cover_has_no_smaller_one():
    from itertools import combinations
    spans = [(-2, 3), (2, 5), (1, 4), (4, 9), (3, 6), (8, 12), (5, 11), (7, 8)]

    def covers(some) -> bool:
        return all(any(a < x < b for a, b in some) for x in (F(k, 7) for k in range(71)))

    chosen = run(f"subcover([{', '.join(f'[{a}, {b}]' for a, b in spans)}], 0, 10)")
    picked = [spans[int(k) - 1] for k in chosen.text.strip("[]").split(", ")]
    assert covers(picked)
    assert not any(covers(some) for some in combinations(spans, len(picked) - 1))
    assert "1/2 isn't in any" in run("subcover([[-1, 1/2], [1/2, 2]], 0, 1)").note


@pytest.mark.parametrize("at, error", [("sqrt(2)", 10), ("1/2", 5), ("pi", 100), ("3", 7), ("1 - sqrt(3)/2", 30)])
def test_thomae(at, error):
    size, x = number(run(f"thomae({at}, 1/{error})").text), number(at)
    away = [abs(p / q - x) for q in range(1, error + 1) for p in range(int(x * q) - 2, int(x * q) + 3)]
    assert min(d for d in away if d > 1e-12) == pytest.approx(size, rel=1e-7)


def test_thomae_values():
    assert [run(f"thomae({x})").text for x in ("6/8", "5", "sqrt(2)", "sqrt(9/4)", "pi")] == ["1/4", "1", "0", "1/2", "0"]
    with pytest.raises(MathDomainError):
        run("thomae(pi + e)")


def test_the_staircase_climbs_and_halves():
    height = {F(k, 81): F(run(f"stairs({k}/81)").text) for k in range(82)}
    rows = [height[F(k, 81)] for k in range(82)]
    assert rows == sorted(rows) and rows[0] == 0 and rows[-1] == 1
    for x, h in height.items():
        assert height[1 - x] == 1 - h
        assert F(run(f"stairs({x / 3})").text) == h / 2
    assert run("stairs(1/4)").text == "1/3" and run("stairs(3/10)").text == "2/5"


@pytest.mark.parametrize("f, low, high", [("x^2", 0, 3), ("x^3 - 3x", -1, 1), ("sin(x)", 0, 1), ("1/x", F(1, 2), 3), ("sqrt(x)", 1, 4), ("5 - 2x", 0, 1)])
def test_one_number_for_all_slopes(f, low, high):
    go, best = compile_real(expr(f)), number(run(f"lipschitz({f}, {low}, {high})").text)
    n = 2000
    ys = [go({"x": float(low + F(high - low) * k / n)}) for k in range(n + 1)]
    steepest = max(abs(b - a) for a, b in zip(ys, ys[1:])) / (float(high - low) / n)
    assert best * 0.99 < steepest <= best * (1 + 1e-9)
    assert number(run(f"onedelta({f}, {low}, {high}, 1/10)").text) == pytest.approx(0.1 / best)


def test_a_root_has_no_such_number():
    with pytest.raises(MathDomainError):
        run("lipschitz(sqrt(x), 0, 1)")
    assert run("onedelta(4, 1, 2, 1/100)").text == "inf"


@pytest.mark.parametrize("f, error, near", [("x^2", "1", "1/100"), ("1/x", "1", "1/100"), ("exp(x)", "1", "1/10"), ("sin(1/x)", "1", "1/10"), ("1/(x - 3)", "5", "1/50"), ("sin(x^2)", "1", "1/10")])
def test_places_that_are_close_with_values_far_apart(f, error, near):
    a, b = (number(t) for t in run(f"farapart({f}, {error}, {near})").text.strip("[]").split(", "))
    go = compile_real(expr(f))
    assert abs(a - b) < number(near) and abs(go({"x": a}) - go({"x": b})) >= number(error)


def test_nothing_is_found_for_calm_functions():
    assert {run(f"farapart({f}, 1/10, 1/100)").text for f in ("2x", "sqrt(x)", "sin(x)", "1/(1 + x^2)")} == {"none found"}


def test_points_that_stay():
    assert run("staysin(x^2, 0, 1)").text == "[0, 1]"
    assert run("staysin((x + 2/x)/2, 1, 2)").text == "[sqrt(2)]"
    assert float(run("staysin(cos(x), 0, 1)").text.strip("[]")) == pytest.approx(0.7390851332)
    assert run("staysin(x + 1, 0, 1)").text == "no"
    assert "promises nothing" in run("staysin(x^3 + 1/4, 0, 1)").note


@pytest.mark.parametrize("line", ["subcover([1, 2], 0, 1)", "subcover([], 0, 1)", "openclosed(x + 1)", "stairs(2)", "staysin(x, 1, 0)", "lipschitz(x, 2, 2)",
                                  "glue(x^2, 3x, 2)", "kindofgap(sqrt(x), -1)", "farapart(x, 0, 1)", "thomae(x)"])
def test_errors_explain_themselves(line):
    with pytest.raises(MathError) as caught:
        run(line)
    assert len(str(caught.value)) > 20
