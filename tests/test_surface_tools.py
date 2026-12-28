"""The math tools for functions of several variables, and the graph lines that draw them, against slopes that are measured with small steps."""
import math
import random

import pytest

from sparkquill.errors import GraphError, MathError
from sparkquill.mathkit import run
from sparkquill.mathkit.expr import compile_real, expr
from sparkquill.mathkit.graph import parse_graph

STEP = 1e-3


def number(text: str) -> float:
    return compile_real(expr(text))({})


def places(text: str) -> list[float]:
    return [number(p) for p in text[1:-1].split(",")]


def some_rule(rng: random.Random):
    """A smooth function as a line for the tools, and in Python."""
    a, b, c, n, m = rng.choice([-3, -2, -1, 1, 2, 3]), rng.choice([-3, -2, -1, 1, 2, 3]), rng.randint(1, 4), rng.randint(1, 3), rng.randint(1, 3)
    return rng.choice([
        (f"{a}*x^{n}*y^{m} + {b}*x", lambda x, y: a * x ** n * y ** m + b * x),
        (f"{a}*x^2 + {b}*x*y + {c}*y^2", lambda x, y: a * x * x + b * x * y + c * y * y),
        (f"{a}*sin({c}*x + {b}*y)", lambda x, y: a * math.sin(c * x + b * y)),
        (f"e^({a}*x + {b}*y)", lambda x, y: math.exp(a * x + b * y)),
        (f"{a}*sqrt(x^2 + {c}*y^2)", lambda x, y: a * math.sqrt(x * x + c * y * y)),
        (f"{a}*ln(x^2 + {c}*y^2)", lambda x, y: a * math.log(x * x + c * y * y)),
        (f"({a}*x + {b}*y)/(x^2 + {c})", lambda x, y: (a * x + b * y) / (x * x + c)),
    ])


def slope(f, i: int, *at) -> float:
    move = lambda k: f(*(v + k * STEP * (j == i) for j, v in enumerate(at)))  # noqa: E731
    return (8 * (move(1) - move(-1)) - (move(2) - move(-2))) / (12 * STEP)


def near(a: float, b: float) -> bool:
    return abs(a - b) <= 1e-6 * (1 + abs(a) + abs(b))


@pytest.mark.parametrize("seed", range(120))
def test_slopes_in_every_direction(seed):
    rng = random.Random(seed)
    (line, f), p, way = some_rule(rng), (rng.randint(1, 3), rng.randint(1, 3)), rng.choice([(3, 4), (1, 1), (-2, 1), (0, -5)])
    u, v = slope(f, 0, *p), slope(f, 1, *p)
    size, h = math.hypot(u, v), f(*p)
    for letter, true in (("x", u), ("y", v)):
        assert near(compile_real(expr(run(f"partial({line}, {letter})").text))({"x": p[0], "y": p[1]}), true), line
    assert all(map(near, places(run(f"gradient({line}, {p})").text), (u, v))), line
    assert near(number(run(f"slopeto({line}, {p}, {way})").text), (u * way[0] + v * way[1]) / math.hypot(*way)), line
    if size > 1e-6:
        assert near(number(run(f"steepest({line}, {p})").text), size), line
    side = run(f"tangentplane({line}, {p})").text.split(" = ")[1]
    for x, y in (p, (0, 0), (2, -1)):
        assert near(compile_real(expr(side))({"x": x, "y": y}), h + u * (x - p[0]) + v * (y - p[1])), line
    (xx, xy), (yx, yy) = (places(f"[{row}]") for row in run(f"hessian({line}, {p})").text[2:-2].split("], ["))
    assert xy == yx and all(abs(a - b) < 1e-4 * (1 + abs(b)) for a, b in zip((xx, xy, yy), (slope(lambda *q: slope(f, i, *q), j, *p) for i, j in ((0, 0), (0, 1), (1, 1))))), line


@pytest.mark.parametrize("seed", range(60))
def test_along_a_path_and_between_values(seed):
    rng = random.Random(seed)
    line, f = some_rule(rng)
    a, b = rng.randint(1, 3), rng.randint(1, 3)
    z = lambda t: f(a * t + 1, b * t * t)  # noqa: E731
    found = compile_real(expr(run(f"chain({line}, x = {a}t + 1, y = {b}t^2)").text))
    assert all(near(found({"t": t}), slope(z, 0, t)) for t in (0.4, 0.9, 1.3)), line
    p, i, j = (rng.randint(1, 5), rng.randint(1, 5)), rng.randint(1, 9), rng.randint(1, 9)
    u, v = abs(slope(f, 0, *p)), abs(slope(f, 1, *p))
    assert abs(number(run(f"errorof({line}, {p}, (0.{i}, 0.{j}))").text.lstrip("±")) - (u * i + v * j) / 10) < 1e-6 * (1 + u + v), line


@pytest.mark.parametrize("line, said", [
    ("partial(x^2 + y^2 + z^2 = 9, x)", "-x/z"), ("gradient(x*y*z, (1, 2, 3))", "[6, 3, 2]"), ("tangentplane(x^2 + y^2 + z^2 = 9, (1, 2, 2))", "2x + 4y + 4z = 18"), ("nearby(sqrt(x^2 + y^2), (3, 4), (3.1, 3.9))", "249/50"),
    ("level(x^2 + 4y^2, (2, 1))", "x^2 + 4y^2 = 8"), ("cut(x^2 + y^2 + z^2 = 25, z = 3)", "x^2 + y^2 = 16"), ("planelimit(x*y/(x^2 + y^2), (0, 0))", "no limit"), ("planelimit(x^2*y/(x^2 + y^2), (0, 0))", "0"),
    ("planelimit(x^2*y/(x^4 + y^2), (0, 0))", "no limit"), ("planelimit(sin(x^2 + y^2)/(x^2 + y^2), (0, 0))", "1"), ("planelimit((x^2 - y^2)/(x - y), (2, 2))", "4"),
])
def test_known_answers(line, said):
    found = run(line)
    assert found.text.strip("()[]") == said.strip("()[]") and found.steps


@pytest.mark.parametrize("line", [
    "partial(x^2)", "partial(x^2*y, 3)", "gradient(1/x + y, (0, 1))", "slopeto(x*y, (1, 2), (0, 0))", "slopeto(x*y, (1, 2), (1, 2, 3))", "steepest(x*y)", "tangentplane(x^2 + y^2, (1, 2, 3))", "tangentplane(x^2 + y^2 + z^2 = 9, (1, 1, 1))",
    "level(x^2 + y^2)", "chain(x*y)", "errorof(x*y, (1, 2))", "planelimit(x*y)",
])
def test_a_mistake_gets_an_explanation(line):
    with pytest.raises(MathError) as caught:
        run(line)
    assert caught.value.message and str(caught.value.code.value).startswith("SQ_MATH"), line


@pytest.mark.parametrize("text", [
    "view: 30, 25\nsurface x^2 - y^2 for x in -2..2, y in -2..2\naxes 3", "slider a = 30 (0..360 step 5)\nview: a, 25\nsurface (cos(u)*sin(v), sin(u)*sin(v), cos(v)) for u in 0..2pi, v in 0..pi",
    "view: 30, 25\npoint (1, 2, 3) \"P\"\nsegment (0, 0, 0) (1, 2, 3)\nvector (0, 0, 0) (1, 0, 0) \"e\"", "x: -3..3\ny: -2..2\nlevels x^2 + 4y^2 at 1, 4\narrows (2x, 8y)",
])
def test_drawings_in_space_and_maps(text):
    assert parse_graph(f"alt: A test.\n{text}")


@pytest.mark.parametrize("text", [
    "surface x^2 for x in 0..1, y in 0..1", "view: 30\npoint (1, 2, 3)", "view: 30, 25\ncircle (0, 0) 1", "view: 30, 25\nsurface x*y for x in 0..1", "view: 30, 25\npoint (1, 2)", "levels x^2 + y^2", "arrows x + y", "levels x^2 at a",
])
def test_a_mistake_in_a_drawing_gets_an_explanation(text):
    with pytest.raises(GraphError) as caught:
        parse_graph(f"alt: A test.\n{text}")
    assert caught.value.message
