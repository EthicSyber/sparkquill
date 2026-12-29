"""The lessons about flux and the theorems of Green, Stokes and Gauss are right: every practice answer and every example is worked out again.

Nothing here uses SparkQuill's math. Normals come from small steps on the surface, and flux is a sum over many small pieces. Where a lesson uses a
theorem, the test takes the other side of it: the edge if the lesson went inside, and the inside if the lesson walked around the edge.
"""
import math

import pytest

from .test_field_lessons import circle, hole, spin, spread, walk, whirl, work
from .test_math_lessons import MULTIVARIABLE
from .test_surface_lessons import check_answers, check_examples, e, far, grad, is_right, slope
from .test_volume_lessons import FULL, HALF, PI, UNIT, add_up, cos, in_ball, sin

LESSONS = [p for p in MULTIVARIABLE if 64 <= int(p.name[:2]) <= 79]


def turned(field):
    """What crosses the way of this field points along the way of the new one."""
    return lambda x, y: (-field(x, y)[1], field(x, y)[0])


def across(field, r, span) -> float:
    return work(turned(field), r, span)


def fence(field, *places) -> float:
    return walk(turned(field), *places)


def ring(r: float, x: float = 0, y: float = 0, way: int = 1):
    return lambda t: (x + r * cos(t), y + way * r * sin(t))


def box(a: float, b: float) -> tuple:
    return (0, 0), (a, 0), (a, b), (0, b), (0, 0)


def normal(surface, *at) -> tuple:
    """Two small steps along the surface, and their cross product."""
    (a, b, c), (p, q, r) = ([slope(lambda *w: surface(*w)[i], k, *at) for i in range(3)] for k in (0, 1))
    return (b * r - c * q, c * p - a * r, a * q - b * p)


def unit(v) -> tuple:
    return tuple(p / far(*v) for p in v)


def over(f, surface, *ranges, pieces=2) -> float:
    """A function on a surface, times the area of each small piece. The first letter of the surface comes first."""
    return add_up(lambda u, v: f(*surface(u, v)) * far(*normal(surface, u, v)), *ranges, pieces=pieces)


def area(surface, *ranges, pieces=2) -> float:
    return over(lambda *p: 1, surface, *ranges, pieces=pieces)


def through(field, surface, *ranges, pieces=2) -> float:
    return add_up(lambda u, v: sum(p * q for p, q in zip(field(*surface(u, v)), normal(surface, u, v))), *ranges, pieces=pieces)


def ball(r: float):
    return lambda p, t: (r * sin(p) * cos(t), r * sin(p) * sin(t), r * cos(p))


def round_graph(f):
    return lambda r, t: (r * cos(t), r * sin(t), f(r))


def swirl(field):
    return lambda *p: spin(field, *p)


def out_of_box(field) -> float:
    """The six sides of the cube with the side 1."""
    side = lambda i, v: add_up(lambda p, q: field(*((v, p, q), (p, v, q), (p, q, v))[i])[i], UNIT, UNIT, pieces=1)  # noqa: E731
    return sum(side(i, 1.0) - side(i, 0.0) for i in range(3))


def out_of_can(field, r: float, low: float, high: float) -> float:
    lid = lambda z: through(field, round_graph(lambda _: z), (0, r), FULL)  # noqa: E731
    return lid(high) - lid(low) + through(field, tube(r), FULL, (low, high))


tube = lambda r: lambda t, z: (r * cos(t), r * sin(t), z)  # noqa: E731
BALL = HALF, FULL
DOME = (0, PI / 2), FULL
SLANT = lambda x, y: (x, y, 1 - x - y)  # noqa: E731
CORNER = UNIT, (0, lambda x: 1 - x)
CONE = round_graph(lambda r: r)
BOWL = lambda x, y: (x, y, x * x + y * y)  # noqa: E731
TORUS = lambda p, t: ((3 + cos(p)) * cos(t), (3 + cos(p)) * sin(t), sin(p))  # noqa: E731
RADIAL = lambda *p: tuple(v / far(*p) ** len(p) for v in p)  # noqa: E731
HERE = lambda *p: p  # noqa: E731
ELLIPSE = lambda t: (3 * cos(t), 2 * sin(t))  # noqa: E731
SPIN_HALF = lambda x, y: (-y / 2, x / 2)  # noqa: E731
CHARGES = lambda x, y, z: tuple(3 * p - q for p, q in zip(RADIAL(x, y, z), RADIAL(x - 1, y, z)))  # noqa: E731
CUBIC = lambda x, y: (-y ** 3, x ** 3)  # noqa: E731
flat_loop = lambda r, z=0: lambda t: (r * cos(t), r * sin(t), z)  # noqa: E731
#: The answers, as in test_surface_lessons.
TRUE = {
    64: [fence(lambda x, y: (2, 3), (0, 0), (0, 4)), fence(lambda x, y: (2, 3), (0, 4), (0, 0)), across(HERE, circle, FULL), across(lambda x, y: (3, 0), circle, FULL), across(lambda x, y: (x, 0), circle, FULL), fence(HERE, *box(1, 1)),
         across(HERE, lambda t: (t, t * t), UNIT), fence(lambda x, y: (y, 0), (1, 0), (1, 2)), across(RADIAL, ring(5), FULL)],
    65: [walk(whirl, *box(1, 1)), work(lambda x, y: (3 * y, 5 * x), circle, FULL), work(lambda x, y: (x * x, y * y), circle, FULL), walk(lambda x, y: (0, x), (0, 0), (4, 0), (0, 3), (0, 0)), walk(lambda x, y: (y * y, 3 * x * y), *box(2, 1)),
         work(CUBIC, circle, FULL), work(whirl, ring(1, way=-1), FULL), work(lambda x, y: (e(x) + y, cos(y)), circle, FULL), 12 / 3],
    66: [walk(SPIN_HALF, (0, 0), (5, 1), (2, 4), (0, 0)), walk(SPIN_HALF, (0, 0), (3, 0), (4, 2), (1, 3), (0, 0)), work(SPIN_HALF, ELLIPSE, FULL), add_up(lambda r: 2 * PI * r, (0, 5)), 3 * 3,
         work(SPIN_HALF, lambda t: (cos(t) ** 3, sin(t) ** 3), FULL), abs(work(SPIN_HALF, lambda t: (t * t - 1, t ** 3 - t), (-1, 1))), walk(SPIN_HALF, (0, 0), (2, 0), (3, 1), (2, 3), (0, 2), (0, 0)),
         walk(lambda x, y: (-2 * y, 3 * x), *box(2, 2))],
    67: [fence(HERE, *box(3.5, 2)), across(lambda x, y: (3 * x, -y), circle, FULL), across(whirl, circle, FULL), fence(lambda x, y: (x * x, 0), *box(1, 1)), across(lambda x, y: (x ** 3, y ** 3), circle, FULL), fence(lambda x, y: (x * y, y), *box(2, 1)),
         across(lambda x, y: (cos(y), sin(x)), circle, FULL), 50 * 0.1, 10 / 4],
    68: [work(hole, ELLIPSE, FULL), work(hole, ring(1, 5), FULL), work(hole, ring(3, way=-1), FULL), work(hole, circle, (0, 4 * PI)), work(whirl, ring(2), FULL) - work(whirl, circle, FULL),
         work(lambda x, y: tuple(p + q for p, q in zip(hole(x, y), whirl(x, y))), ring(2), FULL), across(RADIAL, ELLIPSE, FULL), 3 * walk(hole, (1, 1), (-1, 1), (-1, -1), (1, -1), (1, 1)), 5 - 2],
    69: [round_graph(lambda r: r * r)(2, PI / 2), lambda x, y: round_graph(lambda r: r * r)(far(x, y), 0)[2], (tube(3), "tz"), ball(2)(PI / 2, 0), lambda x, y: (x, y, 4 - x - 2 * y), (CONE, "rt"),
         (lambda u, v: tuple(a + u * (b - a) + v * (c - a) for a, b, c in zip((1, 0, 0), (0, 2, 0), (0, 0, 3))), "uv"), far(*ball(1)(PI / 6, 0.3)[:2]), max(far(*TORUS(p / 50, 0.4)[:2]) for p in range(315))],
    70: [lambda x, y: normal(BOWL, x, y), normal(BOWL, 1, 2), (lambda t, z: normal(tube(1), t, z), "tz"), (lambda r, t: normal(CONE, r, t), "rt"), normal(lambda x, y: (x, y, 4 - x - 2 * y), 0.3, 0.4), normal(lambda u, v: (u + v, u - v, u * v), 1, 2),
         ("touch", lambda x, y, z: x * x + y * y - z, (1, 2, 5)), far(*normal(lambda x, y: (x, y, 2 * x + 2 * y), 0.3, 0.4)), normal(ball(1), PI / 2, 0)],
    71: [area(lambda x, y: (x, y, 2 * x + 2 * y), (0, 3), UNIT), area(tube(3), FULL, (0, 5)), area(CONE, UNIT, FULL), area(ball(3), *BALL), area(ball(1), (0, PI / 3), FULL), far(*normal(lambda x, y: (x, y, x * y), 2, 2)), area(SLANT, *CORNER),
         area(TORUS, FULL, FULL), 50 / cos(PI / 3)],
    72: [area(ball(1), *BALL), 2 * area(tube(1), FULL, (0, 3)), over(lambda x, y, z: z, tube(1), FULL, (0, 2)), over(lambda x, y, z: z, tube(1), FULL, (0, 2)) / area(tube(1), FULL, (0, 2)), over(lambda x, y, z: x, ball(1), *BALL),
         over(lambda x, y, z: x * x + y * y, ball(1), *BALL), over(lambda x, y, z: x + y + z, SLANT, *CORNER), over(lambda x, y, z: z, CONE, UNIT, FULL), over(lambda x, y, z: z, CONE, UNIT, FULL) / area(CONE, UNIT, FULL)],
    73: ["Up", (0, 0, -1), unit(normal(lambda x, y: (x, y, 2 * x + 2 * y), 0.3, 0.4)), "Counterclockwise", "Clockwise", "The outside", 2, 1, ball(1)(PI, 0)],
    74: [through(lambda *p: (0, 0, 3), round_graph(lambda r: 1), (0, 2), FULL), through(HERE, ball(1), *BALL), through(lambda x, y, z: (x, y, 0), tube(1), FULL, (0, 2)), through(lambda *p: (0, 0, 1), tube(1), FULL, (0, 2)),
         through(lambda x, y, z: (0, 0, z), round_graph(lambda r: r * r), UNIT, FULL), through(lambda x, y, z: (y, -x, 0), ball(1), *BALL), -through(lambda *p: (0, 0, -5), ball(1), *DOME), through(lambda x, y, z: (x, 0, 0), ball(1), *BALL),
         through(lambda *p: (1, 2, 3), SLANT, *CORNER)],
    75: [work(lambda x, y, z: (-y, x, 0), flat_loop(1), FULL), work(lambda x, y, z: (2 * x, 2 * y, 2 * z), flat_loop(1), FULL), work(lambda x, y, z: (-y, x, 0), flat_loop(3, 4), FULL), work(lambda x, y, z: (y, z, x), flat_loop(1), FULL),
         work(lambda x, y, z: (-y ** 3, x ** 3, z ** 3), flat_loop(1), FULL), work(lambda x, y, z: (0, 0, x * y), flat_loop(1), FULL), walk(lambda x, y, z: (-2.5 * y, 2.5 * x, 0), (0, 0, 0), (2, 0, 0), (2, 1, 0), (0, 1, 0), (0, 0, 0)),
         walk(lambda x, y, z: (-2.5 * y, 2.5 * x, 0), (0, 0, 0), (2, 0, 0), (2, 0, 1), (0, 0, 1), (0, 0, 0)), walk(lambda x, y, z: (z, x, y), (2, 0, 0), (0, 2, 0), (0, 0, 2), (2, 0, 0))],
    76: [through(swirl(lambda x, y, z: (-y, x, e(z))), round_graph(lambda r: 1 - r * r), UNIT, FULL, pieces=1), through(swirl(lambda x, y, z: (-y, x, e(z))), ball(1), *BALL, pieces=1), "No" if spread(HERE, 1, 2, 3) else "Yes",
         "Yes" if abs(spread(lambda x, y, z: (y, z, x), 1, 2, 3)) < 1e-6 else "No", next(k for k in range(-9, 9) if abs(spread(lambda x, y, z: (k * x, y, z), 1, 2, 3)) < 1e-6), through(lambda *p: (0, 0, 3), round_graph(lambda r: 1 - r), UNIT, FULL), 5, 5 - 5,
         through(HERE, ball(1), *DOME) - through(HERE, round_graph(lambda r: 0), UNIT, FULL)],
    77: [through(HERE, ball(2), *BALL), out_of_box(HERE), through(lambda x, y, z: (-y, x, 5), ball(1), *BALL), out_of_can(lambda x, y, z: (x, y, z * z), 2, 0, 3), through(lambda x, y, z: (0, 0, z), SLANT, *CORNER),
         out_of_box(lambda x, y, z: (x * y, y * z, z * x)), 12 / 3, out_of_can(HERE, 1, 0, 1), through(HERE, tube(1), FULL, UNIT)],
    78: [through(RADIAL, ball(3), *BALL), out_of_box(lambda *p: RADIAL(*(v - 0.4 for v in p))), through(RADIAL, lambda p, t: tuple(a + b for a, b in zip(ball(1)(p, t), (5, 0, 0))), *BALL), through(lambda *p: tuple(5 * a + b for a, b in zip(RADIAL(*p), p)), ball(1), *BALL),
         through(CHARGES, ball(2), *BALL, pieces=4), through(CHARGES, ball(0.5), *BALL, pieces=4), far(*RADIAL(1, 0, 0)) / far(*RADIAL(2, 0, 0)), through(RADIAL, ball(2), *DOME), (1 / 3) ** 3 / (1 / 3) ** 2],
    79: [walk(lambda x, y, z: (y * z, x * z, x * y), (0, 0, 0), (1, 2, 3)), walk(whirl, *box(2.5, 2)), fence(HERE, *box(2.5, 2)), work(lambda x, y, z: (y * z, x * z, x * y), lambda t: (cos(t), 2 * sin(t), cos(t) * sin(t)), FULL),
         through(lambda x, y, z: (x, 2 * y, 3 * z), ball(1), *BALL), through(swirl(lambda x, y, z: (x * x * z, e(y), x * y)), ball(1), *BALL, pieces=1), through(lambda *p: grad(lambda x, y, z: x * x + y * y + z * z, *p), ball(1), *BALL),
         through(lambda *p: (0, 0, 1), ball(3), *DOME), add_up(lambda x: 3 * x * x, (0, 2))],
}
#: What the text says, as it's written, and what it has to be.
SAID = {
    64: [(r"2 \cdot 4\pi = 8\pi", across(HERE, ring(2), FULL))],
    67: [(r"4 + 2 = 6", fence(lambda x, y: (x * x, y), *box(2, 1)))],
    69: [("(1 - u - v, u, v)", (lambda u, v: tuple(a + u * (b - a) + v * (c - a) for a, b, c in zip((1, 0, 0), (0, 1, 0), (0, 0, 1))), "uv"))],
    70: [("(-2, 0, 1)", normal(BOWL, 1, 0)), ("-2x + z = -1", ("touch", lambda x, y, z: x * x + y * y - z, (1, 0, 1)))],
    71: [(r"\approx 5.33", area(round_graph(lambda r: r * r), UNIT, FULL)), (r"\sqrt{1 + 4 + 4} = 3", area(lambda x, y: (x, y, 2 * x + 2 * y), UNIT, UNIT))],
    72: [(r"\frac{1}{2}", over(lambda x, y, z: z, ball(1), *DOME) / area(ball(1), *DOME)), (r"\frac{4\pi}{3}", over(lambda x, y, z: z * z, ball(1), *BALL))],
    74: [(r"2 \cdot 16\pi = 32\pi", through(HERE, ball(2), *BALL)), (r"\frac{1}{2}", through(HERE, SLANT, *CORNER))],
    75: [(r"\frac{3}{2}", walk(lambda x, y, z: (z, x, y), (1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))), (r"2\pi", through(swirl(lambda x, y, z: (-y, x, z)), round_graph(lambda r: 1 - r * r), UNIT, FULL, pieces=1))],
    76: [(r"8\pi", through(swirl(lambda x, y, z: (-y, x, x * z)), ball(2), *DOME, pieces=1)), ("(0, -z, 2)", lambda x, y, z: spin(lambda x, y, z: (-y, x, x * z), x, y, z))],
    77: [(r"4\pi \cdot \frac{3}{5} = \frac{12\pi}{5}", through(lambda x, y, z: (x ** 3, y ** 3, z ** 3), ball(1), *BALL))],
}


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    check_answers(path, TRUE[int(path.name[:2])])


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_example_is_right(path):
    check_examples(path, SAID.get(int(path.name[:2]), ()))


def test_the_edge_knows_the_inside():
    """All three theorems, with fields that have nothing special about them."""
    field = lambda x, y: (sin(x * y) + y * y, x * x * y - cos(x))  # noqa: E731
    inside = lambda f: add_up(lambda t, r: f(r * cos(t), r * sin(t)) * r, FULL, (0, 1.5))  # noqa: E731
    assert abs(work(field, ring(1.5), FULL) - inside(lambda x, y: spin(field, x, y))) < 1e-6
    assert abs(across(field, ring(1.5), FULL) - inside(lambda x, y: spread(field, x, y))) < 1e-6
    field = lambda x, y, z: (y * z + x * x, sin(x) * y, x * y + z * z * z)  # noqa: E731
    assert abs(work(field, flat_loop(1), FULL) - through(swirl(field), ball(1), *DOME, pieces=1)) < 1e-6
    assert abs(through(field, ball(1), *BALL) - in_ball(lambda *p: spread(field, *p), HALF, UNIT)) < 1e-6


def test_bands_of_the_same_height_have_the_same_area():
    bands = [area(ball(2), (math.acos((k + 1) / 5), math.acos(k / 5)), FULL) for k in range(5)]
    assert max(bands) - min(bands) < 1e-6 and abs(bands[0] - 2 * PI * 2 * 0.4) < 1e-6


def test_a_moebius_strip_turns_the_normal_around():
    strip = lambda u, v: ((2 + v * cos(u / 2)) * cos(u), (2 + v * cos(u / 2)) * sin(u), v * sin(u / 2))  # noqa: E731
    start, once, twice = (unit(normal(strip, u, 0.0)) for u in (0, 2 * PI, 4 * PI))
    assert all(abs(p + q) < 1e-6 and abs(p - r) < 1e-6 for p, q, r in zip(start, once, twice))
    b = 1.1   # the arrow in the drawing
    arrow, out = (-sin(b / 2) * cos(b), -sin(b / 2) * sin(b), cos(b / 2)), unit(normal(strip, b, 0.0))
    assert abs(abs(sum(p * q for p, q in zip(arrow, out))) - 1) < 1e-6


def test_the_flux_in_the_drawing_of_the_taps():
    for b in (0.7, 2, 2.9):
        assert abs(fence(lambda x, y: (x * x / 2 - 0.5, y / 2), (0, -1), (b, -1), (b, 1), (0, 1), (0, -1)) - b * b - b) < 1e-9


def test_the_checks_can_fail():
    for said, true in [("$`-8`$", TRUE[64][0]), ("$`2\\pi`$", TRUE[65][6]), ("$`(2, -4, 1)`$", TRUE[70][1]), ("$`(3\\cos t, 3\\sin t, 1)`$", TRUE[69][2]), ("$`3\\pi`$", TRUE[77][8]), ("Yes", TRUE[76][2])]:
        assert not is_right(said, true), said
    assert len(LESSONS) == 16
