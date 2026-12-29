"""The lessons about curves and vector fields are right: every practice answer and every example is worked out again.

Nothing here uses SparkQuill's math. Velocities and slopes are measured with small steps, and an integral along a curve is a sum over many
small pieces of it.
"""
import math

import pytest

from .test_math_lessons import MULTIVARIABLE
from .test_surface_lessons import check_answers, check_examples, e, far, grad, is_right, slope
from .test_volume_lessons import FULL, HALF, PI, UNIT, add_up, cos, sin, sqrt

LESSONS = [p for p in MULTIVARIABLE if 48 <= int(p.name[:2]) <= 63]
QUARTER = (0, PI / 2)


def speed_of(r, t: float) -> tuple:
    """The velocity of a point, from two places that are very close."""
    return tuple((a - b) / 2e-4 for a, b in zip(r(t + 1e-4), r(t - 1e-4)))


def push_of(r, t: float) -> tuple:
    return tuple((a - 2 * b + c) / 1e-6 for a, b, c in zip(r(t + 1e-3), r(t), r(t - 1e-3)))


def along(f, r, span, pieces=6) -> float:
    """A function of the place, times the length of each piece."""
    return add_up(lambda t: f(*r(t)) * far(*speed_of(r, t)), span, pieces=pieces)


def work(field, r, span, pieces=6) -> float:
    """A field, with each arrow times the piece of the way."""
    return add_up(lambda t: sum(a * b for a, b in zip(field(*r(t)), speed_of(r, t))), span, pieces=pieces)


def straight(a, b):
    return lambda t: tuple(p + t * (q - p) for p, q in zip(a, b))


def walk(field, *places) -> float:
    """From place to place on straight ways."""
    return sum(work(field, straight(a, b), UNIT, pieces=2) for a, b in zip(places, places[1:]))


def length(r, span) -> float:
    return along(lambda *p: 1, r, span)


def bend(r, t: float) -> float:
    """The curvature: how much the direction changes for each piece of the way."""
    one = lambda s: tuple(v / far(*speed_of(r, s)) for v in speed_of(r, s))  # noqa: E731
    change = lambda h: far(*((a - b) / 2 / h for a, b in zip(one(t + h), one(t - h))))  # noqa: E731
    return (4 * change(1e-3) - change(2e-3)) / 3 / far(*speed_of(r, t))


def spread(field, *at) -> float:
    return sum(slope(lambda *p: field(*p)[i], i, *at) for i in range(len(at)))


def spin(field, *at):
    d = lambda i, j: slope(lambda *p: field(*p)[i], j, *at)  # noqa: E731
    return d(1, 0) - d(0, 1) if len(at) == 2 else (d(2, 1) - d(1, 2), d(0, 2) - d(2, 0), d(1, 0) - d(0, 1))


def is_gradient(field, n: int = 2) -> str:
    """Whether the curl is 0 at a few places."""
    curls = [spin(field, *p[:n]) for p in ((0.7, 1.3, -0.4), (-1.1, 0.6, 0.9), (1.9, -0.8, 1.2))]
    return "Yes" if all(abs(v) < 1e-6 for c in curls for v in (c if isinstance(c, tuple) else (c,))) else "No"


def fits(field):
    """The value of the function behind a field: the work from the origin to a place."""
    return lambda *p: work(field, straight((0,) * len(p), p), UNIT, pieces=2)


circle = lambda t: (cos(t), sin(t))  # noqa: E731
helix = lambda t: (cos(t), sin(t), t)  # noqa: E731
whirl = lambda x, y: (-y, x)  # noqa: E731
hole = lambda x, y: (-y / (x * x + y * y), x / (x * x + y * y))  # noqa: E731
#: The answers, as in test_surface_lessons.
TRUE = {
    48: [(2, 4, 8), helix(PI), 2 * 2 * PI, (straight((0, 1, 5), (3, 1, 4)), "t"), (lambda t: (5 * cos(t), 5 * sin(t), 2), "t"), 6, (6, 12, 6 - 6), (lambda t: t * t + (2 * t) ** 2, "t"), (4 - 2, 2, 1)],
    49: [(lambda t: speed_of(lambda t: (t * t, t ** 3), t), "t"), far(*speed_of(lambda t: (t * t, t ** 3), 1)), (lambda t: speed_of(lambda t: (3 * t, cos(t), sin(t)), t), "t"), far(*speed_of(lambda t: (3 * t, cos(t), sin(t)), 0.7)),
         (lambda s: tuple(p + s * v for p, v in zip((1, 1, 4), speed_of(lambda t: (t * t, t, 4 * t), 1))), "s"), (lambda t: tuple(round(v, 6) if abs(v) < 1e-6 else v for v in push_of(lambda t: (t ** 3, 2 * t), t)), "t"), (3 / 5, 4 / 5), 1, far(*speed_of(lambda t: (2 * cos(3 * t), 2 * sin(3 * t)), 0.4))],
    50: [length(lambda t: (3 * t, 4 * t), (0, 2)), length(helix, HALF), length(lambda t: (3 * cos(t), 3 * sin(t), 4 * t), FULL), length(lambda t: (t * t, t ** 3), (0, 1)), length(lambda t: (2 * t, t * t, t ** 3 / 3), (0, 3)), length(lambda t: (cos(t) ** 3, sin(t) ** 3), QUARTER),
         (lambda t: length(lambda t: (5 * cos(t), 5 * sin(t), 12 * t), (0, t)), "t"), length(lambda t: (cos(2 * PI * t), sin(2 * PI * t), 3 * t), UNIT), length(lambda t: (30 * t, 40 * t), (0, 0.2))],
    51: [bend(lambda t: (4 * cos(t), 4 * sin(t)), 1), bend(lambda t: (t, t * t), 0), 1 / bend(lambda t: (t, t * t), 0), bend(lambda t: (t, t * t), 1), bend(lambda t: (2 * t, 3 * t + 1), 1), bend(lambda t: (2 * cos(t), sin(t)), 0), bend(lambda t: (2 * cos(t), sin(t)), PI / 2), bend(lambda t: (t, sin(t)), PI / 2),
         bend(lambda t: (t, t * t, t ** 3), 0)],
    52: [20 ** 2 / 100, 40 ** 2 / 100, 0, (3 * 5 + 4 * 0) / 5, sqrt(25 - 3 ** 2), (lambda t: (3 * t, add_up(lambda s: 20 - 10 * s, (0, t))), "t"), 4, (lambda t: (add_up(lambda s: 3 * s * s, (0, t)), add_up(lambda s: 2 * s, (0, t))), "t"), max(30 * t / 100 - 5 * (t / 100) ** 2 for t in range(600))],
    53: [along(lambda x, y: 1, lambda t: (3 * cos(t), 3 * sin(t)), FULL), along(lambda x, y: 2, straight((0, 0), (3, 4)), UNIT), along(lambda x, y: x, straight((0, 0), (3, 4)), UNIT), along(lambda x, y: x * y, circle, QUARTER), along(lambda x, y: x * x + y * y, lambda t: (2 * cos(t), 2 * sin(t)), FULL),
         along(lambda x, y: y, straight((0, 0), (1, 1)), UNIT), along(lambda x, y, z: z, helix, FULL), along(lambda x, y, z: z, helix, FULL) / length(helix, FULL), along(lambda x, y: 2 + x, circle, QUARTER)],
    54: [whirl(3, 1), far(*whirl(3, 4)), (-2, 0), "$`(-x, -y)`$", lambda x, y: grad(lambda x, y: x * x * y, x, y), (-2, 1), (1 * 2, 3, 1), (circle, "t"), 2 * 3],
    55: [walk(lambda x, y: (2, 3), (0, 0), (4, 1)), work(whirl, lambda t: (2 * cos(t), 2 * sin(t)), FULL), work(whirl, lambda t: (2 * cos(t), -2 * sin(t)), FULL), work(lambda x, y: (y, x), lambda t: (t, t * t), UNIT), walk(lambda x, y: (x, y), (0, 0), (1, 2)), walk(lambda x, y: (y, -x), (0, 0), (1, 1)),
         walk(lambda x, y: (0, -10), (0, 0), (3, 4)), work(lambda x, y, z: (x, y, z), helix, FULL), walk(lambda x, y, z: (y, z, x), (0, 0, 0), (1, 1, 1))],
    56: [walk(whirl, (0, 0), (3, 0), (3, 1)), walk(whirl, (0, 0), (0, 1), (3, 1)), walk(whirl, (0, 0), (3, 0), (3, 1), (0, 1), (0, 0)), walk(lambda x, y: (0, x), (0, 0), (3, 0), (3, 2)), walk(lambda x, y: (y, 0), (0, 0), (3, 0), (3, 2)), walk(lambda x, y: (2 * x, 2 * y), (0, 0), (1, 0), (1, 2)),
         work(lambda x, y: (2 * x, 2 * y), lambda t: (t, 2 * t * t), UNIT), walk(whirl, (0, 0), (1, 0), (1, 1), (0, 1), (0, 0)), walk(lambda x, y, z: (z, 0, y), (0, 0, 0), (2, 0, 0), (2, 3, 0), (2, 3, 4))],
    57: [walk(lambda x, y: (2 * x * y, x * x), (0, 0), (2, 3)), walk(lambda x, y: (y, x), (1, 1), (3, 4)), work(lambda x, y: (y, x), circle, FULL), walk(lambda x, y: (2 * x, 2 * y), (1, 0), (0, 2)), walk(lambda x, y: (cos(x), 1), (0, 0), (PI, 2)), walk(lambda x, y, z: (y * z, x * z, x * y), (0, 0, 0), (1, 2, 3)),
         walk(lambda x, y: (y * e(x * y), x * e(x * y)), (0, 5), (1, 2)), 1200 - 300, 7 - 3],
    58: [is_gradient(lambda x, y: (2 * x * y, x * x)), is_gradient(whirl), is_gradient(lambda x, y: (x * x, y * y)), is_gradient(lambda x, y: (y * e(x), e(x))), is_gradient(lambda x, y, z: (y * z, x * z, x * y), 3), is_gradient(lambda x, y, z: (y, x, x), 3),
         next(k for k in range(20) if is_gradient(lambda x, y: (k * x * y, 3 * x * x)) == "Yes"), spin(lambda x, y: (y, 3 * x), 1, 1), work(hole, lambda t: (5 * cos(t), 5 * sin(t)), FULL)],
    59: [fits(lambda x, y: (2 * x, 2 * y)), fits(lambda x, y: (y, x)), fits(lambda x, y: (3 * x * x * y * y, 2 * x ** 3 * y)), fits(lambda x, y: (y, x + 4 * y)), fits(lambda x, y: (y * cos(x), sin(x))), fits(lambda x, y, z: (y * z, x * z, x * y)), fits(lambda x, y, z: (1, 2 * y, 3 * z * z)),
         walk(lambda x, y: (y, x + 4 * y), (0, 0), (3, 1)), walk(lambda x, y, z: (y * z, x * z, x * y), (1, 1, 1), (2, 3, 4))],
    60: [sqrt(2 * 10 * 5), walk(lambda x, y: (0, -20), (0, 0), (0, 3)), 2 * 10 * 3, 2 * 3 ** 2 / 2, sqrt(2 * 10 * (20 - 15)), 0, (lambda x: add_up(lambda s: 4 * s, (0, x)), "x"), walk(lambda *p: tuple(-v / far(*p) ** 3 for v in p), (3, 4, 0), (0, 0, 1)), "No"],
    61: [spread(lambda x, y, z: (x, y, z), 1, 2, 3), spread(whirl, 1, 2), spread(lambda x, y: (3 * x, -5 * y), 1, 2), "A sink", lambda x, y: spread(lambda x, y: (x * x, y), x, y), lambda x, y: spread(lambda x, y: (x ** 3, y ** 3), x, y), spread(lambda x, y, z: (x * y, y * y, z), 1, 2, 3),
         next(k for k in range(-9, 9) if abs(spread(lambda x, y: (2 * x + y, k * x + k * y), 1, 2)) < 1e-6), spread(lambda x, y: (2 * x, 6 * y), 1, 2)],
    62: [spin(whirl, 1, 2), spin(lambda x, y: (3 * y, x), 1, 2), spin(lambda x, y: (x * x, y * y), 1, 2), lambda x, y: spin(lambda x, y: (x * y, x * x), x, y), spin(lambda x, y: (-3 * y, 3 * x), 1, 2), spin(lambda x, y, z: (-y, x, 0), 1, 2, 3), spin(lambda x, y, z: (z, x, y), 1, 2, 3),
         lambda x, y: spin(lambda x, y, z: (0, 0, x * y), x, y, 1), spin(lambda x, y, z: (2 * x * y * z, x * x * z, x * x * y), 1, 2, 3)],
    63: [walk(lambda x, y: (2 * x, 2 * y), (0, 0), (1, 1)), work(whirl, circle, HALF), work(whirl, lambda t: (cos(t), -sin(t)), HALF), fits(lambda x, y: (y * y, 2 * x * y)), spread(lambda x, y: (3 * x, -y), 1, 2), spin(lambda x, y: (3 * x, -y), 1, 2), along(lambda x, y: x, lambda t: (2 * cos(t), 2 * sin(t)), QUARTER),
         length(lambda t: (t, t, t), (0, 2)), walk(lambda x, y, z: (x, y, z), (0, 0, 0), (1, 2, 2))],
}
BOTH = lambda x, y: (2 * x * y, x * x + 3)  # noqa: E731
#: What the text says, as it's written, and what it has to be.
SAID = {
    50: [(r"2\sqrt{2}\pi \approx 8.89", length(helix, FULL)), ("3 + 2 = 5", length(lambda t: (3 * t, 3 * t * t, 2 * t ** 3), UNIT))],
    51: [(r"\frac{\sqrt{2}}{(\sqrt{2})^3} = \frac{1}{2}", bend(helix, 1))],
    52: [(r"\frac{16}{5} + \frac{4}{5} = 4", 4), ("(3t, 2 + 20t - 5t^2)", (lambda t: (3 * t, 2 + add_up(lambda s: 20 - 10 * s, (0, t))), "t"))],
    53: [(r"5 \cdot \left( \frac{3}{2} + 1 \right) = \frac{25}{2}", along(lambda x, y: x + 1, straight((0, 0), (3, 4)), UNIT)), (r"\frac{2}{\pi} \approx 0.64", along(lambda x, y: y, circle, HALF) / PI)],
    55: [(r"\frac{5}{3}", work(lambda x, y: (x * x, x * y), lambda t: (t, 2 * t), UNIT))],
    56: [("4 + 4 = 8", walk(whirl, (0, 0), (2, 0), (2, 2), (0, 2), (0, 0)))],
    59: [("x^2 y + 3y", fits(BOTH)), ("x^2 + yz + z", fits(lambda x, y, z: (2 * x, z, y + 1))), ("2 + 6 = 8", walk(BOTH, (0, 0), (1, 2)))],
    62: [("(0, y - z, 2x - z)", lambda x, y, z: spin(lambda x, y, z: (y * z, x * x, x * z), x, y, z))],
    63: [("0 - 1 = -1", work(lambda x, y: (2 * x + y, x), circle, QUARTER)), (r"\frac{\pi}{2} - 1", work(lambda x, y: (2 * x - y, x), circle, QUARTER))],
}


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    check_answers(path, TRUE[int(path.name[:2])])


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_example_is_right(path):
    check_examples(path, SAID.get(int(path.name[:2]), ()))


def test_the_circle_in_the_drawing_touches_the_parabola():
    """Lesson MV51 draws it with the middle (-b^3, 1 + 1.5b^2)."""
    for b in (-1.2, 0, 0.7):
        middle, r = (-b ** 3, 1 + 1.5 * b * b), 1 / bend(lambda t: (t, t * t / 2), b)
        assert abs(math.dist(middle, (b, b * b / 2)) - r) < 1e-4 and abs((middle[0] - b) + b * (middle[1] - b * b / 2)) < 1e-9


def test_a_loop_around_the_hole_and_one_next_to_it():
    assert abs(work(hole, circle, FULL) - 2 * PI) < 1e-6 and abs(work(hole, lambda t: (2.4 + 0.6 * cos(t), 1.5 + 0.6 * sin(t)), FULL)) < 1e-6
    assert abs(spin(hole, 0.6, -1.1)) < 1e-6


def test_only_the_start_and_the_end_of_the_spiral_count():
    assert abs(work(lambda x, y: (y, x), lambda t: (t * cos(t), t * sin(t)), FULL)) < 1e-6


def test_the_checks_can_fail():
    for said, true in [("$`(2, 4, 9)`$", TRUE[48][0]), ("$`4\\pi`$", TRUE[55][1]), ("$`(1, 1, -1)`$", TRUE[62][6]), ("$`x^2 y^2`$", TRUE[59][2]), ("Yes", TRUE[58][1])]:
        assert not is_right(said, true), said
    assert len(LESSONS) == 16
