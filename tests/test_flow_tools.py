"""The math tools for flux and the theorems of Green, Stokes and Gauss, against sums over many small pieces. Each theorem is checked from its other side."""
import math
import random

import pytest

from sparkquill.errors import MathError
from sparkquill.mathkit import run

from .test_field_lessons import spread, walk, work
from .test_field_tools import close, list_of, rules_of, some_field
from .test_flow_lessons import BALL, across, area, ball, box, fence, normal, out_of_box, over, ring, through
from .test_surface_lessons import grad
from .test_volume_lessons import FULL, UNIT
from .test_volume_tools import number, rule_of

LOOPS = [(lambda a, b: f"({a}cos(t), {b}sin(t))", lambda a, b: math.pi * a * b), (lambda a, b: f"({a} + cos(t), {b} - sin(t))", lambda a, b: math.pi), (lambda a, b: f"({a}cos(t)^3, {b}sin(t)^3)", lambda a, b: 3 * math.pi * a * b / 8)]
#: A surface with the letters u and v, and the ranges of both.
SURFACES = [("(u, v, {a}u + {b}v)", UNIT, (0, 2)), ("(u, v, u^2 - {a}v)", UNIT, UNIT), ("(u + v, u - {a}v, u*v)", UNIT, (0, 2)), ("({a}cos(u), {a}sin(u), v)", FULL, (0, 2)), ("(v*cos(u), v*sin(u), {b}v)", FULL, (0, 2)), ("(v*cos(u), v*sin(u), {a} - v^2)", FULL, UNIT)]


def tool(line: str) -> float:
    return number(run(line).text)


def limits(name: str, span: tuple) -> str:
    return f"({name}, 0, {'2pi' if span == FULL else span[1]})"


def some_surface(rng: random.Random) -> tuple:
    text, u, v = rng.choice(SURFACES)
    text = text.format(a=rng.randint(1, 3), b=rng.randint(1, 3))
    return text, rules_of(text, "uv"), u, v


@pytest.mark.parametrize("seed", range(20))
def test_flux_across_a_curve_is_a_sum(seed):
    rng = random.Random(seed)
    field, curve = some_field(rng, 2), rng.choice(["(t, t^2)", "(cos(t), 2sin(t))", "(2t, 3 - t)", "(t^2, t^3 + t)"])
    assert close([tool(f"fluxacross({field}, {curve}, (t, 0, 1))")], [across(rules_of(field), rules_of(curve, "t"), UNIT)], 1e-6), (field, curve)
    places = rng.sample([(0, 0), (2, 1), (-1, 3), (1, -2), (4, 4)], 3)
    assert close([tool(f"fluxacross({field}, {', '.join(map(str, places))})")], [fence(rules_of(field), *places)], 1e-6), (field, places)


@pytest.mark.parametrize("seed", range(12))
def test_a_loop_encloses_its_area(seed):
    rng = random.Random(seed)
    a, b = rng.randint(1, 5), rng.randint(1, 5)
    text, size = LOOPS[seed % 3]
    assert close([tool(f"enclosed({text(a, b)}, (t, 0, 2pi))")], [size(a, b)], 1e-6)
    points = [(rng.randint(3, 6), 0), (rng.randint(2, 5), rng.randint(3, 6)), (rng.randint(-4, -1), rng.randint(2, 5)), (rng.randint(-5, -2), rng.randint(-4, -1))]
    said = tool(f"enclosed({', '.join(map(str, points))})")
    assert close([said], [walk(lambda x, y: (0, x), *points, points[0])]) and close([said], [tool(f"enclosed({', '.join(map(str, points[::-1]))})")])


@pytest.mark.parametrize("seed", range(20))
def test_the_edge_knows_what_is_inside(seed):
    rng = random.Random(seed)
    field, w, h = some_field(rng, 2), rng.randint(1, 3), rng.randint(1, 3)
    f = rules_of(field)
    assert close([tool(f"circulation({field}, (y, 0, {h}), (x, 0, {w}))")], [walk(f, *box(w, h))]), field
    assert close([tool(f"outflow({field}, (y, 0, {h}), (x, 0, {w}))")], [fence(f, *box(w, h))]), field
    simple = rng.choice(["(-y^3, x^3)", "(x*y, x + y)", "(x^3 - y, y^3 + 2x)", "(y^2, x^2*y)"])
    f = rules_of(simple)
    assert close([tool(f"circulation({simple}, (r, 0, {w}), (t, 0, 2pi))")], [work(f, ring(w), FULL)]), simple
    assert close([tool(f"outflow({simple}, (r, 0, {w}), (t, 0, 2pi))")], [across(f, ring(w), FULL)]), simple


@pytest.mark.parametrize("seed", range(10))
def test_what_leaves_a_solid_comes_from_inside(seed):
    rng = random.Random(seed)
    field = some_field(rng, 3)
    assert close([tool(f"outflow({field}, (z, 0, 1), (y, 0, 1), (x, 0, 1))")], [out_of_box(rules_of(field))]), field
    simple = rng.choice(["(x^3, y^3, z^3)", "(x*z, y, z^2 + z)", "(2x + y, z, 3z)", "(x^3, -y, x*y)"])
    assert close([tool(f"outflow({simple}, (r, 0, 2), (p, 0, pi), (t, 0, 2pi))")], [through(rules_of(simple), ball(2), *BALL)]), simple


@pytest.mark.parametrize("seed", range(24))
def test_surfaces_are_sums_of_small_pieces(seed):
    rng = random.Random(seed)
    text, surface, u, v = some_surface(rng)
    at = (rng.randint(1, 3), rng.randint(1, 3))
    assert close([number(p) for p in list_of(run(f"surfacenormal({text}, {at})").text)], normal(surface, *at)), text
    ranges, f = f"{limits('v', v)}, {limits('u', u)}", rng.choice(("z", "x^2 + y^2", "x + 2z"))
    assert close([tool(f"surfacearea({text}, {ranges})")], [area(surface, u, v, pieces=3)], 1e-4), text
    assert close([tool(f"oversurface({f}, {text}, {ranges})")], [over(rule_of(f), surface, u, v, pieces=3)], 1e-4), (f, text)
    field = rng.choice(["(x, y, z)", "(-y, x, 2)", "(z, x*y, y)", "(x^2, 1, x + z)"])
    assert close([tool(f"flux({field}, {text}, {ranges})")], [through(rules_of(field), surface, u, v)]), (field, text)


@pytest.mark.parametrize("seed", range(12))
def test_the_film_and_its_wire_agree(seed):
    rng = random.Random(seed)
    field = rng.choice(["(-y, x, z)", "(z, x, y)", "(y*z, x, x*y)", "(-y^3, x^3, z^3)", "(z^2, 2x, y)", "(x*y, y*z, z*x)"])
    k = rng.randint(1, 4)
    dome = tool(f"stokes({field}, (r*cos(t), r*sin(t), {k} - r^2), (r, 0, 1), (t, 0, 2pi))")
    assert close([dome], [work(rules_of(field), lambda t: (math.cos(t), math.sin(t), k - 1), FULL)]), field
    slanted = tool(f"stokes({field}, (x, y, {k} - x - y), (y, 0, {k} - x), (x, 0, {k}))")
    assert close([slanted], [walk(rules_of(field), (k, 0, 0), (0, k, 0), (0, 0, k), (k, 0, 0))]), field


@pytest.mark.parametrize("f", ["x^2*y + y^3", "e^x*sin(y)", "ln(x^2 + y^2)", "x*y*z^2", "1/sqrt(x^2 + y^2 + z^2)", "x^3 - z^2 + y"])
def test_the_laplacian_is_the_divergence_of_the_gradient(f):
    at = (2, 1, 3)[:3 if "z" in f else 2]
    assert close([tool(f"laplacian({f}, {at})")], [spread(lambda *p: grad(rule_of(f), *p), *at)], 1e-3), f


@pytest.mark.parametrize("line, text", [
    ("enclosed((a*cos(t), b*sin(t)), (t, 0, 2pi))", "pi*a*b"), ("enclosed((0, 0), (4, 0), (1, 3))", "6"), ("fluxacross((2, 3), (0, 0), (4, 0))", "-12"), ("circulation((-y^3, x^3), (r, 0, 1), (t, 0, 2pi))", "3pi/2"),
    ("outflow((x^3, y^3, z^3), (r, 0, 1), (p, 0, pi), (t, 0, 2pi))", "12pi/5"), ("surfacenormal((x, y, x^2 + y^2))", "[-2x, -2y, 1]"), ("surfacearea((R*sin(p)*cos(t), R*sin(p)*sin(t), R*cos(p)), (p, 0, pi), (t, 0, 2pi))", "4pi*R^2"),
    ("surfacearea((r*cos(t), r*sin(t), r), (r, 0, 1), (t, 0, 2pi))", "sqrt(2)*pi"), ("flux((x, y, z), (x, y, 1 - x - y), (y, 0, 1 - x), (x, 0, 1))", "1/2"), ("stokes((z, x, y), (x, y, 1 - x - y), (y, 0, 1 - x), (x, 0, 1))", "3/2"),
    ("laplacian(x^2*y*z)", "2y*z"), ("laplacian(1/sqrt(x^2 + y^2 + z^2))", "0"),
])
def test_what_the_tools_say(line, text):
    assert run(line).text == text


def test_a_hole_inside_is_mentioned():
    note = run("circulation((-y/(x^2 + y^2), x/(x^2 + y^2)), (r, 1, 2), (t, 0, 2pi))").note
    assert "places without a value" in note


@pytest.mark.parametrize("line", ["fluxacross((x, y, z), (t, t), (t, 0, 1))", "fluxacross((x, z), (t, t), (t, 0, 1))", "enclosed((t, t^2), (t, 0, 1))", "enclosed((0, 0), (1, 1))", "circulation((x, y), (u, 0, 1), (v, 0, 1))",
                                  "outflow((x, y, z), (y, 0, 1), (x, 0, 1))", "surfacenormal((t, t^2, 1))", "surfacenormal((x, y), (1, 2))", "surfacearea((x, y, 1), (y, 0, 1), (y, 0, 1))", "flux((x, y), (x, y, 1), (y, 0, 1), (x, 0, 1))",
                                  "stokes((x, y), (x, y, 1), (y, 0, 1), (x, 0, 1))", "laplacian(x*y*z, (1, 2))", "flux((1/x, 0, 0), (x, y, x), (y, 0, 1), (x, -1, 1))"])
def test_what_cant_be_done_is_said(line):
    with pytest.raises(MathError) as caught:
        run(line)
    assert caught.value.code.value.startswith("SQ_MATH") and caught.value.message.endswith((".", "?"))
