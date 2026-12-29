"""The math tools for slopes and areas from numbers, against the rules of the lesson test and against known slopes and areas."""
import itertools
import math
import random
from fractions import Fraction as Q

import pytest

from sparkquill.errors import MathConvergenceError, MathDomainError, MathLimitError, MathShapeError
from sparkquill.mathkit import run

from .test_estimate_lessons import ahead, arcs, both, corner, counts, edge, gauss, gauss_places, middle, mix, pieces, slants, slope_in

SEEDS = range(20)
#: What's typed, the function, its slope, its second derivative, and an antiderivative.
CURVES = [
    ("sin(x)", math.sin, math.cos, lambda x: -math.sin(x), lambda x: -math.cos(x)),
    ("e^(-x)", lambda x: math.exp(-x), lambda x: -math.exp(-x), lambda x: math.exp(-x), lambda x: -math.exp(-x)),
    ("1/(1 + x^2)", lambda x: 1 / (1 + x * x), lambda x: -2 * x / (1 + x * x) ** 2, lambda x: (6 * x * x - 2) / (1 + x * x) ** 3, math.atan),
    ("x^3 - 2x", lambda x: x ** 3 - 2 * x, lambda x: 3 * x * x - 2, lambda x: 6 * x, lambda x: x ** 4 / 4 - x * x),
    ("ln(x + 5)", lambda x: math.log(x + 5), lambda x: 1 / (x + 5), lambda x: -1 / (x + 5) ** 2, lambda x: (x + 5) * math.log(x + 5) - x),
]


def number(text: str) -> float:
    return float(text.replace("*10^", "e"))


def near(text: str, true: float, places: float = 1e-8) -> bool:
    return math.isclose(number(text), true, rel_tol=places, abs_tol=places)


def said(result) -> float:
    return number(result.text)


def read(result) -> list:
    return [Q(v) for v in result.text.strip("()").split(", ")]


@pytest.mark.parametrize("seed", SEEDS)
def test_slopes_and_bends(seed):
    rng = random.Random(seed)
    text, f, slope, second, _ = CURVES[seed % 5]
    x, h = rng.randint(-20, 20) / 10, rng.choice((0.5, 0.25, 0.1))
    result = run(f"bothsides({text}, {x}, {h})")
    ways = [ahead(f, x, h), ahead(f, x, -h), both(f, x, h)]
    assert near(result.text, ways[2]) and f"{slope(x):.6f}"[:7] in result.note + "0" * 9 or math.isclose(number(result.note.split()[-1].rstrip(".")), slope(x), abs_tol=1e-8)
    for (_, v, gap), true in zip(result.table["rows"], ways, strict=True):
        assert near(v, true) and math.isclose(number(gap), abs(true - slope(x)), rel_tol=6e-3, abs_tol=1e-9)
    result = run(f"bendat({text}, {x}, {h})")
    assert near(result.text, (f(x + h) - 2 * f(x) + f(x - h)) / h ** 2, 1e-7)
    assert math.isclose(said(result), second(x), abs_tol=2.5 * h * h)


@pytest.mark.parametrize("seed", SEEDS)
def test_stencils(seed):
    rng = random.Random(seed)
    n = rng.randint(2, 6)
    places, order = [Q(p, 2) for p in rng.sample(range(-8, 9), n)], rng.randint(1, n - 1)
    result = run(f"stencil([{', '.join(map(str, places))}], {order})")
    ws = read(result)
    assert ws == counts(places, order)
    free = next(k for k in range(n, 30) if sum(w * p ** k for w, p in zip(ws, places)))
    assert result.note == f"The error shrinks like {'h' if free - order == 1 else f'h^{free - order}'}."


@pytest.mark.parametrize("seed", SEEDS)
def test_tables(seed):
    rng = random.Random(seed)
    ps = [(x + Q(rng.randint(0, 3), 4), Q(rng.randint(-20, 20), rng.randint(1, 4))) for x in rng.sample(range(-9, 10), rng.randint(3, 8))]
    typed, ps = ", ".join(f"[{x}, {y}]" for x, y in ps), sorted(ps)
    assert Q(run(f"tablearea({typed})").text) == slants(ps)
    groups = [ps[:3], *(ps[k - 1:k + 2] for k in range(1, len(ps) - 1)), ps[-3:]]
    assert read(run(f"tableslope({typed})")) == [slope_in(g, x) for g, (x, _) in zip(groups, ps, strict=True)]


@pytest.mark.parametrize("seed", SEEDS)
def test_steps_and_mixes(seed):
    rng = random.Random(seed)
    noise, size = rng.randint(1, 90) / 10000, rng.randint(1, 9)
    result = run(f"beststep({noise}, {size})")
    total = lambda h: noise / h + size * h * h / 6  # noqa: E731
    h = said(result)
    assert total(h) < min(total(h * 0.99), total(h * 1.01)) and math.isclose(number(result.note.split()[-1].rstrip(".")), total(h), rel_tol=6e-3)
    values, order = [Q(rng.randint(-50, 50), 4) for _ in range(rng.randint(2, 5))], rng.randint(1, 4)
    column, p = values, order
    while len(column) > 1:
        column = [mix(a, b, p) for a, b in itertools.pairwise(column)]
        p += 2 if order % 2 == 0 else 1
    assert near(run(f"richardson([{', '.join(map(str, values))}], {order})").text, float(column[0]))


@pytest.mark.parametrize("seed", SEEDS)
def test_areas(seed):
    rng = random.Random(seed)
    text, f, _, _, whole = CURVES[seed % 5]
    a, b, n = rng.randint(-20, 0) / 10, rng.randint(5, 30) / 10, rng.randint(1, 7)
    true = whole(b) - whole(a)
    for line, value in ((f"middles({text}, {a}, {b}, {n})", middle(f, a, b, n)), (f"gaussarea({text}, {a}, {b}, {n})", gauss(f, a, b, n)), (f"romberg({text}, {a}, {b}, {min(n, 4)})", corner(f, a, b, min(n, 4))[-1])):
        result = run(line)
        assert near(result.text, value), line
        assert "This is the true area" in result.note or near(result.note.split("The true area is ")[1].split(",")[0], true), line
    m = rng.choice((3, 5, 7))
    result = run(f"arearace({text}, {a}, {b}, {m})")
    ways = [edge(f, a, b, m - 1), middle(f, a, b, m), arcs(f, a, b, m - 1), gauss(f, a, b, m)]
    assert all(near(v, w) and math.isclose(number(gap), abs(w - true), rel_tol=6e-3, abs_tol=2e-9) for (_, v, gap), w in zip(result.table["rows"], ways, strict=True))
    gaps = [number(r[2]) for r in result.table["rows"]]
    assert result.text == result.table["rows"][gaps.index(min(gaps))][0]
    room = rng.choice((0.01, 0.0001))
    result, found = run(f"adaptive({text}, {a}, {b}, {room})"), pieces(f, a, b, room)
    assert near(result.text, sum(p[2] for p in found)) and len(result.table["rows"]) == len(found) and abs(said(result) - true) < 5 * room


@pytest.mark.parametrize("n", range(1, 9))
def test_gauss_places(n):
    result = run(f"gausspoints({n})")
    for (x, w), (y, v) in zip(result.table["rows"], gauss_places(n), strict=True):
        assert math.isclose(number(x), y, abs_tol=1e-8) and near(w, v, 1e-7)
    typed = [", ".join(f"({r[k]})" for r in result.table["rows"]) for k in (0, 1)]
    assert f"degree {2 * n - 1}" in result.note and typed


@pytest.mark.parametrize("places, weights, ends, degree", [
    ("0, 1, 2", "1/3, 4/3, 1/3", "0, 2", "3"), ("-1/sqrt(3), 1/sqrt(3)", "1, 1", "-1, 1", "3"), ("1", "2", "0, 2", "1"), ("0", "2", "0, 2", "0"), ("0", "1", "0, 2", "none"),
    ("0, 1", "1/2, 1/2", "0, 1", "1"), ("-sqrt(3/5), 0, sqrt(3/5)", "5/9, 8/9, 5/9", "-1, 1", "5"), ("0, 1, 2, 3, 4", "14/45, 64/45, 24/45, 64/45, 14/45", "0, 4", "5")])
def test_how_exact_a_rule_is(places, weights, ends, degree):
    assert run(f"exactfor([{places}], [{weights}], {ends})").text == degree


def test_areas_with_walls_and_corners():
    assert "The true area is 2," in run("middles(1/sqrt(x), 0, 1, 10)").note and run("gaussarea(abs(x), -1, 2, 3)").note == ""
    assert "The true area is 3.141592654," in run("gaussarea(2sqrt(1 - x^2), -1, 1, 3)").note
    assert run("middles(3, 0, 2, 2)").text == "6" and run("gaussarea(x^5, 0, 2, 3)").note == "This is the true area."


@pytest.mark.parametrize("line, true", [("darts(x*y, (x, 0, 1), (y, 0, 2), 5000)", 1), ("darts(4sqrt(1 - x^2), (x, 0, 1), 5000)", math.pi), ("darts(x + y + z + w, (x, 0, 1), (y, 0, 1), (z, 0, 1), (w, 0, 1), 2000)", 2), ("darts(e^x, (x, -1, 1), 3000)", math.e - 1 / math.e)])
def test_darts_come_close(line, true):
    result = run(line)
    assert abs(said(result) - true) < 4 * number(result.table["rows"][-1][2]) and run(line).text == result.text
    rows = [number(r[2]) for r in result.table["rows"]]
    assert rows[-1] < rows[1]


@pytest.mark.parametrize("line, kind", [
    ("bothsides(sin(x), 1, 0)", MathDomainError), ("bothsides(5, 1, 0.1)", MathDomainError), ("bothsides(x*y, 1, 0.1)", MathDomainError), ("bendat(ln(x), 0.1, 0.1)", MathDomainError), ("stencil([1, 1], 1)", MathShapeError), ("stencil([0, 1], 2)", MathDomainError),
    ("tableslope([0, 1], [0, 2], [1, 3])", MathDomainError), ("beststep(0, 1)", MathDomainError), ("richardson([1], 2)", MathShapeError), ("richardson([1, 2], 0)", MathLimitError), ("tablearea([0, 1], [0, 2])", MathDomainError),
    ("middles(x, 1, 0, 3)", MathDomainError), ("middles(x, 0, 1, 201)", MathLimitError), ("romberg(1/x, 0, 1, 2)", MathDomainError), ("romberg(x, 0, 1, 8)", MathLimitError), ("gausspoints(13)", MathLimitError), ("gaussarea(x, 0, a, 2)", MathDomainError),
    ("adaptive(x, 0, 1, 0)", MathDomainError), ("adaptive(sin(1000x), 0, 10, 10^-9)", MathConvergenceError), ("exactfor([0, 1], [1], 0, 1)", MathShapeError), ("arearace(x, 0, 1, 4)", MathLimitError), ("arearace(abs(x), -1, 2, 5)", MathConvergenceError),
    ("darts(x*y, (x, 0, 1), 100)", MathShapeError), ("darts(x, (x, 1, 0), 100)", MathDomainError), ("darts(1/(x - x), (x, 0, 1), 100)", MathDomainError), ("darts(x, (x, 0, 1), 5)", MathLimitError), ("darts(y, (x, 0, 1), (y, 0, x), 50)", MathDomainError)])
def test_what_cannot_be_worked_out_says_why(line, kind):
    with pytest.raises(kind) as found:
        run(line)
    assert found.value.message
