"""The math tools for curves and fields, against small steps and sums over thousands of small pieces."""
import random

import pytest

from sparkquill.errors import MathError
from sparkquill.mathkit import run

from .test_field_lessons import along, bend, far, length, push_of, speed_of, spin, spread, walk, work
from .test_surface_lessons import grad
from .test_volume_tools import number, rule_of


def list_of(text: str) -> list[str]:
    """The parts of ``(a, b)``, without the commas inside of brackets."""
    parts, depth = [""], 0
    for char in text[1:-1]:
        depth += (char in "([") - (char in ")]")
        if char == "," and depth == 0:
            parts.append("")
        else:
            parts[-1] += char
    return [p.strip() for p in parts]


def rules_of(text: str, names: str = "xyz"):
    rules = [rule_of(part, names) for part in list_of(text)]
    return lambda *p: tuple(r(*p) for r in rules)


def some_curve(rng: random.Random, n: int) -> str:
    a, b = rng.randint(1, 3), rng.randint(1, 3)
    return "(" + ", ".join(rng.sample([f"{a}t", f"t^2 + {b}t", f"cos({a}t)", f"{b}sin(t)", f"e^t/{a}", f"t^3 - {b}t", f"ln(t + {a})"], n)) + ")"


def some_field(rng: random.Random, n: int) -> str:
    a, b = rng.randint(1, 4), rng.randint(1, 4)
    parts = [f"{a}x*y", f"x^2 - {b}y", f"sin({a}x)", f"{b}x + y", f"y^2*{a}", "e^x*y", "-y"] + ([f"{a}z*x", "y*z", f"z^2 + {b}x"] if n == 3 else [])
    return "(" + ", ".join(rng.sample(parts, n)) + ")"


def close(a, b, room: float = 1e-5) -> bool:
    return all(abs(p - q) < room * (1 + abs(p)) for p, q in zip(a, b, strict=True))


@pytest.mark.parametrize("seed", range(30))
def test_velocity_and_curvature_come_from_small_steps(seed):
    rng = random.Random(seed)
    text = some_curve(rng, rng.choice((2, 3)))
    curve, t = rules_of(text, "t"), rng.randint(1, 3)
    assert close([number(v) for v in list_of(run(f"velocity({text}, {t})").text)], speed_of(curve, t)), text
    assert close([number(run(f"curvature({text}, {t})").text)], [bend(curve, t)], 1e-4), text


@pytest.mark.parametrize("seed", range(30))
def test_lengths_and_integrals_along_a_curve_are_sums(seed):
    rng = random.Random(seed)
    n = rng.choice((2, 3))
    text, f, field = some_curve(rng, n), rng.choice(("x + 2y", "x*y", "x^2 + 1")), some_field(rng, n)
    curve, span = rules_of(text, "t"), (0, rng.randint(1, 2))
    limits = f"(t, 0, {span[1]})"
    assert close([number(run(f"curvelength({text}, {limits})").text)], [length(curve, span)], 1e-6), text
    assert close([number(run(f"alongcurve({f}, {text}, {limits})").text)], [along(rule_of(f), curve, span)], 1e-6), (f, text)
    assert close([number(run(f"work({field}, {text}, {limits})").text)], [work(rules_of(field), curve, span)], 1e-6), (field, text)


@pytest.mark.parametrize("seed", range(20))
def test_work_from_point_to_point(seed):
    rng = random.Random(seed)
    n = rng.choice((2, 3))
    field = some_field(rng, n)
    places = [tuple(rng.randint(-2, 2) for _ in range(n)) for _ in range(3)]
    if places[0] == places[1] or places[1] == places[2]:
        places = [(0,) * n, (1,) * n, (2, *[-1] * (n - 1))]
    assert close([number(run(f"work({field}, {', '.join(map(str, places))})").text)], [walk(rules_of(field), *places)], 1e-6), field


@pytest.mark.parametrize("seed", range(30))
def test_sources_and_whirls_come_from_small_steps(seed):
    rng = random.Random(seed)
    n = rng.choice((2, 3))
    text = some_field(rng, n)
    field, at = rules_of(text), tuple(rng.randint(-2, 2) for _ in range(n))
    assert close([number(run(f"divergence({text}, {at})").text)], [spread(field, *at)]), text
    said, true = run(f"curl({text}, {at})").text, spin(field, *at)
    assert close([number(v) for v in list_of(said)] if n == 3 else [number(said)], true if n == 3 else [true]), text


@pytest.mark.parametrize("hill", ["x^2*y + y", "x*y - 3x", "e^x*y", "x*y*z + z^2", "sin(x)*y + x", "ln(x^2 + y^2)", "x^2 + y^2 + z^2", "x/y"])
def test_the_potential_of_a_gradient_is_the_hill(hill):
    n = 3 if "z" in hill else 2
    field = run(f"gradient({hill})").text.replace("[", "(").replace("]", ")")
    found = rule_of(run(f"potential({field})").text)
    for at in ((0.7, 1.3, -0.4)[:n], (-1.1, 0.6, 0.9)[:n]):
        assert close(grad(found, *at), rules_of(field)(*at)), hill


@pytest.mark.parametrize("field", ["(-y, x)", "(0, x)", "(x*y, x*y)", "(y, z, x)", "(y*z, x*z, 2x*y)"])
def test_a_field_with_a_whirl_has_no_potential(field):
    assert run(f"potential({field})").text == "none"


def test_a_throw_keeps_its_push():
    path = rules_of(run("motion((0, -10), (3, 20), (1, 2))").text, "t")
    assert close(path(0), (1, 2)) and close(speed_of(path, 0), (3, 20)) and close(push_of(path, 1.5), (0, -10), 1e-4)


def test_a_tangent_line_touches():
    line, curve = rules_of(run("tangentline((t, t^2, t^3), 1)").text, "t"), rules_of("(t, t^2, t^3)", "t")
    assert close(line(0), curve(1)) and close(speed_of(line, 0), speed_of(curve, 1))


def test_smaller_steps_stay_closer_to_the_circle():
    gaps = [abs(far(*(number(v) for v in list_of(run(f"drift((-y, x), (1, 0), {1 / n}, {n})").text))) - 1) for n in (5, 20, 100)]
    assert gaps[0] > gaps[1] >= gaps[2]


@pytest.mark.parametrize("line, text", [
    ("velocity((a*cos(w*t), a*sin(w*t)))", "[-a*w*sin(t*w), a*w*cos(t*w)]"), ("curvelength((cos(t), sin(t), t), (t, 0, 2pi))", "2sqrt(2)*pi"), ("curvelength((t - sin(t), 1 - cos(t)), (t, 0, 2pi))", "8"),
    ("curvelength((t^2, t^3), (t, 0, 1))", "(13sqrt(13) - 8)/27"), ("curvature((t, t^2))", "2/(4t^2 + 1)^(3/2)"), ("curvature((2t, 3t + 1))", "0"), ("motion((0, -g), (a, b), (0, h))", "(a*t, -g*t^2/2 + b*t + h)"),
    ("alongcurve(z, (cos(t), sin(t), t), (t, 0, 2pi))", "2sqrt(2)*pi^2"), ("work((-y/(x^2 + y^2), x/(x^2 + y^2)), (cos(t), sin(t)), (t, 0, 2pi))", "2pi"), ("potential((y*z + 1, x*z, x*y + 2z))", "x*y*z + z^2 + x"),
    ("divergence((x*y, y^2, z))", "3y + 1"), ("curl((y*z, x^2, z*x))", "[0, y - z, 2x - z]"),
])
def test_what_the_tools_say(line, text):
    assert run(line).text == text


@pytest.mark.parametrize("line", ["tangentline((t^2, t^3), 0)", "curvature((t^2, t^3), 0)", "velocity((1, 2))", "velocity((x*y, y))", "curl((y*z, x^2))", "work((y, x, z), (t, t), (t, 0, 1))", "work((1/x, 0), (t, 0), (t, -1, 1))",
                                  "drift((1/x, 0), (0, 0), 0.1, 4)", "drift((x, y), (1, 1), 0.1, 0)", "potential((-y/(x^2 + y^2), x/(x^2 + y^2)))"])
def test_what_cant_be_done_is_said(line):
    with pytest.raises(MathError) as caught:
        run(line)
    assert caught.value.code.value.startswith("SQ_MATH") and caught.value.message.endswith((".", "?"))
