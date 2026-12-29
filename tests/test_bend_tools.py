"""The math tools for curves through points, against curves that are built in other ways: from linear systems, weights and known functions."""
import math
import random
from fractions import Fraction as Q

import pytest

from sparkquill.errors import MathDomainError, MathLimitError, MathShapeError
from sparkquill.mathkit import run
from sparkquill.mathkit.syntax import to_text

from .test_bend_lessons import at, cubic, edges, even, fit, four, go, hidden, one_curve, poly, pulled, spline, step

SEEDS = range(25)
X_VALUES = [Q(k, 7) for k in range(-20, 30, 3)]


def points(rng: random.Random, low: int, high: int) -> list:
    """Points with different places, not in order."""
    n = rng.randint(low, high)
    return [(x + Q(rng.randint(0, 3), 4), Q(rng.randint(-20, 20), rng.randint(1, 4))) for x in rng.sample(range(-9, 10), n)]


def text(ps) -> str:
    return ", ".join(f"[{', '.join(map(str, p))}]" for p in ps)


def same(line: str, true, letter: str = "x") -> bool:
    """A formula with fractions, against a function, at more places than a polynomial of this size could be right by luck."""
    return all(Q(run(line.replace(letter, f"({x})")).text) == true(x) for x in X_VALUES[:14])


@pytest.mark.parametrize("seed", SEEDS)
def test_one_curve_in_three_ways(seed):
    rng = random.Random(seed)
    ps = points(rng, 2, 7)
    turns, divided = run(f"turns({text(ps)})"), run(f"divided({text(ps)})")
    assert turns.text == divided.text and same(turns.text, lambda x: at(ps, x))
    assert same(to_text(divided.steps[1][1]), lambda x: at(ps, x))
    rows = divided.table["rows"]
    assert all(Q(rows[i][k + 1]) == step(ps[i:i + k + 1]) for k in range(len(ps)) for i in range(len(ps) - k))
    x = Q(rng.randint(-30, 30), 4)
    table = run(f"neville({x}, {text(ps)})")
    assert Q(table.text) == at(ps, x) and all(Q(table.table["rows"][i][k + 1]) == at(ps[i:i + k + 1], x) for k in range(len(ps)) for i in range(len(ps) - k))
    assert Q(run(f"between({text(ps[:2])}, {x})").text) == at(ps[:2], x)


def number(t: str) -> float:
    return float(t.replace("*10^", "e").replace("(", "").replace(")", "") or "0")


@pytest.mark.parametrize("name, f", [("sin(x)", math.sin), ("e^x", math.exp), ("1/(1 + 25x^2)", lambda x: 1 / (1 + 25 * x * x)), ("abs(x)", abs), ("sqrt(x + 4)", lambda x: math.sqrt(x + 4))])
def test_how_far_a_curve_is_off(name, f):
    for places, x in (((0, 1, 2), 0.5), ((-1, 0, 2, 3), 2.5), ((1,), 3)):
        said = number(run(f"howoff({name}, {list(places)}, {x})").text)
        assert math.isclose(said, abs(f(x) - one_curve(f, places)(x)), rel_tol=1e-5, abs_tol=1e-12)
    for a, b, n in ((-1, 1, 5), (0, 2, 8), (-2, 3, 11)):
        result = run(f"howclose({name}, {a}, {b}, {n})")
        true = four(f, a, b, n)
        for (_, said, _x), v in zip(result.table["rows"], true, strict=True):
            assert math.isclose(number(said), v, rel_tol=6e-3, abs_tol=1e-9), (name, a, b, n)
        assert math.isclose(true[["even points", "points at the edges", "broken line", "spline"].index(result.text)], min(true), rel_tol=1e-9, abs_tol=1e-12)


@pytest.mark.parametrize("n", range(1, 13))
def test_the_places_at_the_edges(n):
    rows = run(f"chebyshev({n}, -3, 5)").table["rows"]
    assert all(math.isclose(number(x), 1 + 4 * c, abs_tol=1e-8) for (_, x), c in zip(rows, sorted(edges(n)), strict=True))
    worst = lambda places: max(abs(math.prod(x / 500 - c for c in places)) for x in range(-500, 501))  # noqa: E731
    assert n < 3 or worst(edges(n)) < worst(even(n))


@pytest.mark.parametrize("seed", SEEDS)
def test_pieces(seed):
    rng = random.Random(seed)
    ps = sorted(points(rng, 2, 6))
    m, w = (Q(rng.randint(-9, 9), rng.randint(1, 3)) for _ in range(2))
    (a, u), (b, v) = ps[:2]
    assert same(run(f"hermite([{a}, {u}], {m}, [{b}, {v}], {w})").text, poly(cubic(a, u, m, b, v, w)))
    mixed = rng.sample(ps, len(ps))
    for line, true in ((f"spline({text(mixed)})", spline(ps)), (f"clamped({m}, {w}, {text(mixed)})", spline(ps, (m, w)))):
        rows = run(line).table["rows"]
        assert len(rows) == len(ps) - 1
        for (_, formula), cs in zip(rows, true, strict=True):
            assert same(formula, poly(cs)), line
    x = ps[0][0] + (ps[-1][0] - ps[0][0]) * Q(rng.randint(0, 16), 16)
    k = next(k for k in range(len(ps) - 1) if x <= ps[k + 1][0])
    assert Q(run(f"splineat({x}, {text(mixed)})").text) == poly(spline(ps)[k])(x)


@pytest.mark.parametrize("seed", SEEDS)
def test_pulled_curves(seed):
    rng = random.Random(seed)
    size = rng.randint(2, 3)
    ps = [tuple(Q(rng.randint(-9, 9), rng.randint(1, 2)) for _ in range(size)) for _ in range(rng.randint(2, 6))]
    t = Q(rng.randint(0, 6), 6)
    read = lambda s: tuple(Q(v) for v in s.strip("()").split(", "))  # noqa: E731
    result = run(f"bezierat({t}, {text(ps)})")
    assert read(result.text) == pulled(ps, t)
    first = result.table["rows"][1][1]
    assert [read(s) for s in first.replace(") (", ")|(").split("|")] == [go(p, q, t) for p, q in zip(ps, ps[1:])]
    for i, formula in enumerate(run(f"bezier({text(ps)})").text[1:-1].split(", ")):
        assert all(Q(run(formula.replace("t", f"({s})")).text) == pulled(ps, s)[i] for s in (Q(0), Q(1), Q(1, 3), Q(5, 7), Q(-2), Q(3)))


@pytest.mark.parametrize("seed", SEEDS)
def test_hide_and_seek(seed):
    rng = random.Random(seed)
    ps = points(rng, 4, 7)
    result = run(f"leaveout({text(ps)})")
    true = [hidden(ps, d) for d in range(min(len(ps) - 2, 5) + 1)]
    for (d, known, unseen), h in zip(result.table["rows"], true, strict=True):
        gaps = sum((poly(fit(ps, int(d)))(x) - y) ** 2 for x, y in ps)
        assert math.isclose(number(known), gaps, rel_tol=6e-4, abs_tol=1e-12) and math.isclose(number(unseen), h, rel_tol=6e-4, abs_tol=1e-12)
    assert int(result.text) == true.index(min(true))


@pytest.mark.parametrize("line, kind", [
    ("between([1, 2], [1, 3], 1)", MathDomainError), ("turns([1, 2], [1, 3])", MathDomainError), ("turns([1, 2, 3], [2, 3, 4])", MathShapeError), ("divided([a, 2], [1, 3])", MathDomainError), ("neville(pi, [0, 1], [1, 2])", MathDomainError),
    ("howoff(sin(x), [1, 1], 2)", MathShapeError), ("howoff(x*y, [1, 2], 2)", MathDomainError), ("howoff(ln(x), [0, 1], 2)", MathDomainError), ("chebyshev(0, -1, 1)", MathLimitError), ("chebyshev(3, 1, 1)", MathDomainError),
    ("howclose(x, 0, 1, 21)", MathLimitError), ("howclose(1/x, -1, 1, 3)", MathDomainError), ("hermite([1, 0], 1, [0, 0], 1)", MathDomainError), ("spline([0, 0], [0, 1])", MathDomainError), ("splineat(3, [0, 0], [1, 1])", MathDomainError),
    ("bezier([0, 0], [1, 2, 3])", MathShapeError), ("bezier(1, 2)", MathShapeError), ("bezierat(t, [0, 0], [1, 1])", MathDomainError), ("leaveout([0, 0], [1, 1], [2, 2], 3)", MathShapeError)])
def test_what_cannot_be_worked_out_says_why(line, kind):
    with pytest.raises(kind) as found:
        run(line)
    assert found.value.message
