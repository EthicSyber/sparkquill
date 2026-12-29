"""The lessons about double and triple integrals are right: every practice answer and every example is worked out again.

Nothing here uses SparkQuill's math. An integral is a sum over many small pieces, with the places and weights of Gauss and Legendre, one
letter after the other from the outside to the inside.
"""
import math

import pytest

from .test_math_lessons import MULTIVARIABLE
from .test_surface_lessons import ball, bowl, check_answers, check_examples, e, far, is_right, slope

LESSONS = [p for p in MULTIVARIABLE if 32 <= int(p.name[:2]) <= 47]
PLACES = (0.1252334085114689, 0.2491470458134028), (0.3678314989981802, 0.2334925365383548), (0.5873179542866175, 0.2031674267230659), (0.7699026741943047, 0.1600783285433462), (0.9041172563704749, 0.1069393259953184), (0.9815606342467192, 0.0471753363865118)
PI, sin, cos, sqrt = math.pi, math.sin, math.cos, math.sqrt
FAR = 40.0   # as good as endless for a function that falls like e^(-x^2)


def add_up(f, *ranges, pieces=4) -> float:
    """An integral. The outermost range comes first, a border can be a function of the letters before it, and f takes them all in this order."""
    def part(at: tuple) -> float:
        if len(at) == len(ranges):
            return f(*at)
        a, b = (v(*at) if callable(v) else v for v in ranges[len(at)])
        half = (b - a) / pieces / 2
        return half * sum(w * part((*at, a + half * (2 * k + 1 + s * p))) for k in range(pieces) for s in (-1, 1) for p, w in PLACES)
    return part(())


def around(f, *edges) -> float:
    """Over a disk, or a part of it: f of x and y, with the range of the angle and the one of the distance."""
    return add_up(lambda t, r: f(r * cos(t), r * sin(t)) * r, *edges)


def in_ball(f, down, *distance) -> float:
    """Over a ball or a part of it, from the angle with the z-axis and the distance."""
    return add_up(lambda t, p, r: f(r * sin(p) * cos(t), r * sin(p) * sin(t), r * cos(p)) * r * r * sin(p), (0, 2 * PI), down, *distance, pieces=1)


def factor(x, y, *at) -> float:
    return slope(x, 0, *at) * slope(y, 1, *at) - slope(x, 1, *at) * slope(y, 0, *at)


one = lambda *p: 1  # noqa: E731
FULL, HALF, UNIT = (0, 2 * PI), (0, PI), (0, 1)
TILTED = (-1, 1), (lambda x: abs(x) - 1, lambda x: 1 - abs(x))
CORNER = UNIT, (0, lambda x: 1 - x)
FUNNEL = (0, 2), (lambda r: r, 2)
HEART = lambda t: 1 + cos(t)  # noqa: E731
#: The answers, as in test_surface_lessons.
TRUE = {
    32: [add_up(lambda x, y: 3, (0, 4), (0, 5)), 1 + 1, 4 * (1 + 1), sum(x + y for x in (0.5, 1.5) for y in (0.5, 1.5)), add_up(lambda x, y: x + y, (0, 2), (0, 2)), 8 * 2 * 1, around(one, FULL, (0, 3)), add_up(lambda x, y: x ** 3, (-1, 1), (-1, 1)), 50 * 6],
    33: [lambda x, y: add_up(lambda y: x + 2 * y, (0, 3)), lambda x, y: add_up(lambda y: 6 * x * y * y, UNIT), add_up(lambda x, y: x + 2 * y, (0, 2), (0, 3)), add_up(lambda x, y: x * y, UNIT, (0, 2)), add_up(lambda x, y: 3 * x * x + 4 * y, (1, 2), UNIT), add_up(lambda x, y: e(x + y), UNIT, UNIT),
         add_up(lambda x, y: y * sin(x), HALF, UNIT), add_up(lambda x, y: 6 - x - 2 * y, (0, 2), UNIT), add_up(lambda x, y: y / x, (1, math.e), (0, 4))],
    34: [add_up(lambda y, x: x + y, (0, 2), UNIT), add_up(lambda x, y: x + y, UNIT, (0, 2)), add_up(lambda x, y: x ** 3 * y, UNIT, (0, 2)), add_up(lambda x, y: sin(x) * cos(y), (0, PI / 2), (0, PI / 2)), add_up(lambda x, y: y * cos(x * y), UNIT, HALF), lambda x, y: add_up(lambda x: y * y * e(x * y * y), UNIT), "Yes", "No",
         add_up(lambda x, y: e(x + y), (0, math.log(2)), (0, math.log(3)))],
    35: [add_up(lambda x, y: 6 * y, UNIT, (0, lambda x: x)), add_up(lambda x, y: x, (0, 2), (0, lambda x: x * x)), add_up(lambda y, x: 2 * x, UNIT, (lambda y: y, 1)), "$`-2`$ to $`2`$", add_up(one, (-2, 2), (0, lambda x: 4 - x * x)), lambda x, y: 1 - x, add_up(lambda x, y: x, *CORNER), add_up(lambda x, y: 2 * y, HALF, (0, sin)),
         add_up(lambda x, y: 2 - x - y, (0, 2), (0, lambda x: 2 - x))],
    36: ["$`y`$ to $`2`$", lambda x, y: sqrt(y), lambda x, y: y * y, lambda x, y: e(y), add_up(lambda x, y: cos(y * y), UNIT, (lambda x: x, 1)), add_up(lambda x, y: sin(y) / y, HALF, (lambda x: x, PI)), add_up(lambda y, x: 1 / (y ** 3 + 1), (0, 2), (0, lambda y: y * y)), add_up(lambda y, x: e(x * x), UNIT, (lambda y: 3 * y, 3)), 2],
    37: [30 / 12, 40 * 3, add_up(lambda x, y: x + y, (0, 4), (0, 4)) / 16, add_up(lambda x, y: x * y, (0, 4), (0, 4)) / 16, add_up(bowl, UNIT, UNIT), add_up(lambda x, y: x, (0, 3), (0, lambda x: x)) / 4.5, add_up(lambda x, y: 1000 * (3 - x), (0, 2), (0, 2)), add_up(one, *CORNER), 1 / add_up(lambda x, y: x * y, UNIT, UNIT)],
    38: [around(one, FULL, (0, 3)), around(far, HALF, UNIT), (lambda r: 3 * bowl(r * cos(1), r * sin(1)), "r"), around(bowl, FULL, (0, 2)), around(bowl, FULL, (1, 2)), around(far, FULL, (0, 3)), around(lambda x, y: x * y, (0, PI / 2), UNIT), around(lambda x, y: 9 - bowl(x, y), FULL, (0, 3)), around(far, FULL, (0, 3)) / (9 * PI)],
    39: [3 * around(one, (-PI / 6, PI / 6), (0, lambda t: 2 * cos(3 * t))), (lambda t: 6 * sin(t), "t"), "$`0`$ to $`\\pi`$", (lambda t: 2 / sin(t), "t"), around(one, FULL, (0, HEART)), around(one, (0, PI / 2), (0, sin)), around(one, FULL, (HEART, 3)), around(one, FULL, (0, lambda t: t)), around(lambda x, y: x, (-PI / 2, PI / 2), (0, lambda t: 2 * cos(t)))],
    40: [add_up(lambda x: e(-x * x), (0, FAR), pieces=40), add_up(lambda r: r * e(-r * r / 2), (0, FAR), pieces=40), add_up(lambda x: e(-x * x / 2), (-FAR, FAR), pieces=60), around(lambda x, y: e(-bowl(x, y)), FULL, UNIT), 2 * PI * add_up(lambda r: r * e(-r * r / 4), (0, FAR), pieces=40), add_up(lambda x: e(-x * x / 4), (-FAR, FAR), pieces=60),
         add_up(lambda x: e(-(x - 3) ** 2), (-FAR, FAR), pieces=60), add_up(lambda x: x * e(-x * x), (-FAR, FAR), pieces=60), around(lambda x, y: e(-bowl(x, y)) / PI, FULL, UNIT)],
    41: [add_up(lambda x, y: 1 + x, (0, 2), (0, 2)), add_up(lambda x, y: x * (1 + x), (0, 2), (0, 2)) / 8, add_up(lambda x, y: y * (1 + x), (0, 2), (0, 2)) / 8, tuple(add_up(f, (0, 6), (0, lambda x: 3 - x / 2)) / 9 for f in (lambda x, y: x, lambda x, y: y)), around(far, FULL, (0, 2)), (0, 0), 0,
         add_up(lambda x, y: y, (-1, 1), (lambda x: x * x, 1)) / add_up(one, (-1, 1), (lambda x: x * x, 1)), around(lambda x, y: y, HALF, (0, 3 * PI)) / (PI * (3 * PI) ** 2 / 2)],
    42: [2 * around(bowl, FULL, (0, 3)) / (9 * PI), 2 * 9, add_up(bowl, (-1, 1), (-1, 1)), add_up(lambda x, y: y * y, (-1, 1), (-1.5, 1.5)), add_up(lambda x, y: y * y, (-1.5, 1.5), (-1, 1)), 2 * around(lambda x, y: bowl(x - 3, y), FULL, (0, 3)) / (9 * PI), around(lambda x, y: bowl(x, y) * far(x, y), FULL, UNIT),
         around(lambda x, y: bowl(x, y) * far(x, y), FULL, UNIT) / around(far, FULL, UNIT), "The full one"],
    43: [6, add_up(lambda x, y, z: x + y + z, UNIT, UNIT, UNIT, pieces=1), add_up(lambda x, y, z: x * y * z * z, (0, 2), (0, 3), UNIT, pieces=1), lambda x, y: (6 - x - 2 * y) / 3, add_up(lambda x, y: (6 - x - 2 * y) / 3, (0, 6), (0, lambda x: 3 - x / 2)), add_up(lambda x, y, z: 6, UNIT, (0, lambda x: x), (0, lambda x, y: y), pieces=1),
         add_up(bowl, UNIT, UNIT), add_up(lambda x, y, z: z, (0, 2), (0, 2), (0, 2), pieces=1), add_up(lambda x, y, z: z * z, (0, 2), (0, 2), (0, 2), pieces=1) / 8],
    44: [(lambda r, z: bowl(r * cos(1), r * sin(1)) + z, "rz"), (lambda r: sqrt(9 - r * r), "r"), 2 * PI * add_up(lambda r, z: r, (0, 3), (lambda r: r * r, 9)), 2 * PI * add_up(lambda r, z: r, (0, 3), (lambda r: r * 4 / 3, 4)), 2 * PI * add_up(lambda r, z: r * z, UNIT, (0, 2)), 2 * PI * add_up(lambda r, z: r ** 3, (0, 2), (0, 3)),
         2 * PI * add_up(lambda r, z: r * z, *FUNNEL), add_up(lambda r, z: r * z, *FUNNEL) / add_up(lambda r, z: r, *FUNNEL), 2 * PI * add_up(lambda z, r: r, (-3, 3), (4, lambda z: sqrt(25 - z * z)))],
    45: [far(1, 2, 2), 4 * cos(PI / 3), in_ball(one, HALF, (0, 3)), in_ball(ball, HALF, UNIT), in_ball(one, (0, PI / 2), (0, 2)), in_ball(one, (0, PI / 3), (0, 3)), in_ball(far, HALF, (0, 4)) / in_ball(one, HALF, (0, 4)), in_ball(lambda *p: 1 / ball(*p), HALF, (0, 2)), "The plane $`z = 0`$"],
    46: [factor(lambda u, v: 3 * u, lambda u, v: 4 * v, 1, 1), factor(lambda u, v: u + v, lambda u, v: u - v, 1, 1), add_up(lambda s: 4 * cos(s) * 5 * cos(s), (-PI / 2, PI / 2)), factor(lambda u, v: 2 * u + v, lambda u, v: u + 3 * v, 1, 1),
         (lambda u, v: factor(lambda u, v: u * u - v * v, lambda u, v: 2 * u * v, u, v), "uv"), in_ball(lambda *p: 6, HALF, UNIT), 1 / factor(lambda x, y: 3 * x + y, lambda x, y: x + y, 1, 1), add_up(lambda x, y: (x + y) ** 2 * (x - y) ** 2, *TILTED), (lambda r: factor(lambda r, t: r * cos(t), lambda r, t: 2 * r * sin(t), r, 1), "r")],
    47: [around(lambda x, y: 1 - bowl(x, y), FULL, UNIT), add_up(lambda x, y: y, (0, 2), (0, lambda x: 2 * x)), add_up(lambda y, x: sin(x * x), UNIT, (lambda y: y, 1)), 2 * PI * add_up(lambda r, z: r, (0, 2), (lambda r: r * r, lambda r: 2 * r)), in_ball(one, HALF, (1, 2)), in_ball(far, HALF, UNIT), 0,
         in_ball(lambda x, y, z: z, (0, PI / 2), (0, 4)) / in_ball(one, (0, PI / 2), (0, 4)), around(lambda u, v: 2 * (2 * u) ** 2, FULL, UNIT)],
}
SCOOP = in_ball(one, (0, PI / 4), (0, 2))
ROOF = lambda x, y: 1 + x * y  # noqa: E731
#: What the text says, as it's written, and what it has to be.
SAID = {
    32: [("1 + 2.25 = 3.25", ROOF(1.5, 1.5)), (r"8 \cdot 1 = 8", sum(ROOF(x, y) for x in (0.5, 1.5) for y in (0.5, 1.5)))],
    33: [("2 + 2x", lambda x, y: add_up(lambda y: ROOF(x, y), (0, 2))), ("= 4 + 4 = 8", add_up(ROOF, (0, 2), (0, 2))), ("27x^2 - 3x^2 = 24x^2", lambda x, y: add_up(lambda y: 6 * x * x * y, (1, 3)))],
    34: [(r"\frac{8}{3} \cdot \frac{9}{2} = 12", add_up(lambda x, y: x * x * y, (0, 2), (0, 3))), ("e - 2", add_up(lambda x, y: x * e(x * y), UNIT, UNIT))],
    35: [(r"\frac{x^3}{2} - \frac{x^5}{2}", lambda x, y: add_up(lambda y: x * y, (x * x, x))), (r"\frac{1}{8} - \frac{1}{12} = \frac{1}{24}", add_up(lambda x, y: x * y, UNIT, (lambda x: x * x, lambda x: x))), (r"\frac{9}{2}", add_up(one, (-1, 2), (lambda y: y * y, lambda y: y + 2)))],
    36: [(r"\frac{e - 1}{2}", add_up(lambda x, y: e(y * y), UNIT, (lambda x: x, 1)))],
    37: [("120 + 9 = 129", add_up(lambda x, y: 20 + x * y, (0, 2), (0, 3))), (r"\frac{1}{8}", add_up(one, (0, 0.5), (lambda x: x + 0.5, 1)))],
    38: [("8 - 4 = 4", add_up(lambda r: (4 - r * r) * r, (0, 2))), (r"8\pi", add_up(lambda x, y: 4 - bowl(x, y), (-2, 2), (lambda x: -sqrt(4 - x * x), lambda x: sqrt(4 - x * x)), pieces=20))],
    39: [(r"\frac{8}{3} \cdot \frac{4}{3} = \frac{32}{9}", around(far, (-PI / 2, PI / 2), (0, lambda t: 2 * cos(t)))), (r"\frac{\pi}{3}", around(one, (-PI / 6, PI / 6), (0, lambda t: 2 * cos(3 * t))))],
    40: [(r"\sqrt{\pi} \approx 1.772", add_up(lambda x: e(-x * x), (-FAR, FAR), pieces=60))],
    41: [(r"\frac{81}{4}", add_up(lambda x, y: x * x, (0, 3), (0, lambda x: x))), (r"\frac{9}{4}", add_up(lambda x, y: x * x, (0, 3), (0, lambda x: x)) / 9)],
    43: [(r"\frac{(1-x)^2}{2}", lambda x, y: add_up(lambda y: 1 - x - y, (0, 1 - x))), (r"\frac{1/24}{1/6} = \frac{1}{4}", add_up(lambda x, y, z: z, *CORNER, (0, lambda x, y: 1 - x - y), pieces=1) * 6)],
    44: [(r"2\pi \left( 4 - \frac{8}{3} \right) = \frac{8\pi}{3}", 2 * PI * add_up(lambda r, z: r, *FUNNEL)), (r"2\pi \cdot \frac{2}{3} \cdot 64 = \frac{256\pi}{3}", 2 * PI * add_up(lambda z, r: r, (-4, 4), (3, lambda z: sqrt(25 - z * z))))],
    45: [(r"2\pi \cdot \left( 1 - \frac{\sqrt{2}}{2} \right) \cdot \frac{8}{3} \approx 4.91", SCOOP)],
    46: [(r"2 \cdot 2 - 1 \cdot 1 = 3", 3), (r"\frac{2}{3}", add_up(lambda x, y: (x + y) ** 2, *TILTED))],
    47: [(r"\frac{2\pi(8 - 4\sqrt{2})}{3}", SCOOP), (r"\frac{2\pi(8 - 4\sqrt{2})}{3}", 2 * PI * add_up(lambda r, z: r, (0, sqrt(2)), (lambda r: r, lambda r: sqrt(4 - r * r))))],
}


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    check_answers(path, TRUE[int(path.name[:2])])


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_example_is_right(path):
    check_examples(path, SAID.get(int(path.name[:2]), ()))


def test_the_order_can_matter_for_a_wild_function():
    """Lesson MV34 says so. Inside, the antiderivative is y/(x^2 + y^2), so 1/(1 + x^2) is left, and the other order has a minus."""
    inside = lambda x: add_up(lambda y: (x * x - y * y) / bowl(x, y) ** 2, UNIT)  # noqa: E731
    assert all(abs(inside(x) - 1 / (1 + x * x)) < 1e-6 for x in (0.4, 0.7, 1)) and abs(add_up(lambda x: 1 / (1 + x * x), UNIT) - PI / 4) < 1e-9


def test_boards_are_stiffer_when_they_stand():
    flat, upright = 20 * 4 ** 3 / 12, 4 * 20 ** 3 / 12
    assert round(flat) == 107 and round(upright) == 2667 and round(upright / flat) == 25


def test_a_drilled_ball_only_depends_on_its_height():
    left = lambda big: 2 * PI * add_up(lambda z, r: r, (-3, 3), (sqrt(big * big - 9), lambda z: sqrt(big * big - z * z)))  # noqa: E731
    assert abs(left(4) - 36 * PI) < 1e-9 and abs(left(50) - 36 * PI) < 1e-6


def test_the_checks_can_fail():
    for said, true in [("$`9`$", TRUE[33][2]), ("$`6\\pi`$", TRUE[38][3]), ("$`4\\cos t`$", TRUE[39][1]), ("$`3`$", TRUE[46][3])]:
        assert not is_right(said, true), said
    assert len(LESSONS) == 16
