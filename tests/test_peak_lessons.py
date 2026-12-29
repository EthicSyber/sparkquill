"""The lessons about peaks and valleys are right: every practice answer and every example is worked out again.

Nothing here uses SparkQuill's math. Level places are found by walking there from many starts, a peak or a valley is told by the values on a
small circle, and the best value in a region or on a curve by trying thousands of places.
"""
import itertools
import math

import pytest

from .test_math_lessons import MULTIVARIABLE
from .test_surface_lessons import ball, bowl, check_answers, check_examples, d, e, far, grad, is_right, product, saddle, slope

LESSONS = [p for p in MULTIVARIABLE if 16 <= int(p.name[:2]) <= 31]


def bend(f, *at) -> float:
    """The number D."""
    return d(f, 0, 0)(*at) * d(f, 1, 1)(*at) - d(f, 0, 1)(*at) ** 2


def level(f, box=(-7, 7)) -> list[tuple]:
    """Every level place in a square, from left to right."""
    found = set()
    for start in itertools.product([box[0] + (box[1] - box[0]) * (k + 0.37) / 12 for k in range(12)], repeat=2):
        x, y = start
        for _ in range(60):
            try:
                (p, q), b = grad(f, x, y), bend(f, x, y)
                if abs(b) < 1e-9 or max(abs(x), abs(y)) > 50:
                    break
                xx, yy, xy = d(f, 0, 0)(x, y), d(f, 1, 1)(x, y), d(f, 0, 1)(x, y)
                go = (p * yy - q * xy) / b, (q * xx - p * xy) / b
            except (ZeroDivisionError, ValueError, OverflowError):
                break
            x, y = x - go[0], y - go[1]
            if far(*go) < 1e-9:
                if box[0] <= x <= box[1] and box[0] <= y <= box[1]:
                    found.add((round(x, 4) + 0.0, round(y, 4) + 0.0))
                break
    return sorted(found)


def kind(f, x=0.0, y=0.0) -> str:
    """Peak, valley or pass, from the values around a point."""
    ring = [f(x + 0.02 * math.cos(k / 20), y + 0.02 * math.sin(k / 20)) - f(x, y) for k in range(126)]
    return "A valley" if min(ring) > 0 else "A peak" if max(ring) < 0 else "A pass"


def looks(f) -> str:
    return {"A valley": "Valley", "A peak": "Peak", "A pass": "Neither"}[kind(f)]


def top(g, a: float, b: float) -> tuple[float, float]:
    """The highest value of a function of one letter, and where it is."""
    for _ in range(12):
        at = max((a + (b - a) * k / 200 for k in range(201)), key=g)
        a, b = max(a, at - (b - a) / 100), min(b, at + (b - a) / 100)
    return g(at), at


def low(g, a: float, b: float) -> tuple[float, float]:
    v, at = top(lambda t: -g(t), a, b)
    return -v, at


def best(f, inside, box, sign=1) -> float:
    """The highest value (or the lowest one) in a region, among many places in smaller and smaller squares."""
    (a, b), (c, h) = box
    spots = [(a + (b - a) * i / 120, c + (h - c) * j / 120) for i in range(121) for j in range(121)]
    x, y = max((p for p in spots if inside(*p)), key=lambda p: sign * f(*p))
    step = max(b - a, h - c) / 60
    while step > 1e-9:
        near = [(x + step * i, y + step * j) for i in range(-2, 3) for j in range(-2, 3)]
        now = max((p for p in near if inside(*p)), key=lambda p: sign * f(*p))
        (x, y), step = now, step if now != (x, y) else step / 2
    return f(x, y)


def circle(f, r: float):
    return lambda t: f(r * math.cos(t), r * math.sin(t))


def cubes(k: float):
    return lambda x, y: x ** 3 + y ** 3 - k * x * y


def line_through(points) -> tuple[float, float]:
    """The slope and the height of the line with the smallest sum of squares."""
    return level(lambda m, b: sum((m * x + b - y) ** 2 for x, y in points))[0]


def squares(points):
    return lambda m, b: sum((m * x + b - y) ** 2 for x, y in points)


def down(f, at: tuple, s: float, steps: int) -> tuple:
    for _ in range(steps):
        at = tuple(v - s * g for v, g in zip(at, grad(f, *at)))
    return at


ROUND = 0, 2 * math.pi
DATA = [(0, 0), (1, 1), (2, 5)]
FOUR = [(0, 1), (1, 3), (2, 4), (3, 4)]
NARROW = lambda x, y: x * x + 4 * y * y  # noqa: E731
LANDSCAPE = lambda x, y: x ** 3 + y ** 3 - 3 * x - 12 * y + 20  # noqa: E731
TRIANGLE = lambda x, y: x >= 0 and y >= 0 and x + y <= 4  # noqa: E731
TILTED = lambda x, y: x * y - x - y  # noqa: E731
MONKEY = lambda x, y: x ** 3 - 3 * x * y * y  # noqa: E731
PEANO = lambda x, y: (y - x * x) * (y - 3 * x * x)  # noqa: E731
OPEN = lambda v: lambda x, y: x * y + 2 * v / x + 2 * v / y  # noqa: E731
BAKERY = lambda x, y: 20 * x + 16 * y - x * x - x * y - y * y  # noqa: E731
POND = lambda x, y: x * x + 2 * y * y - x  # noqa: E731
SECOND = lambda x, y: x * x + y * y - 2 * x  # noqa: E731


def number(v) -> str:
    return f"$`{v}`$"


def points(f, *box) -> str:
    """All the level places as they're written in an answer."""
    return " and ".join(number(f"({x:g}, {y:g})") for x, y in level(f, *box)) or "None"


#: The answers, as in test_surface_lessons.
TRUE = {
    16: [points(lambda x, y: bowl(x, y) - 6 * x + 2 * y), points(lambda x, y: bowl(x, y) + x * y - 3 * x), points(lambda x, y: x * y - 2 * x + 5 * y), points(lambda x, y: x ** 3 - 12 * x + y * y - 4 * y), points(cubes(12)), points(lambda x, y: 3 * x + 2 * y),
         (0, 0), len(level(lambda x, y: x * y * (6 - x - 2 * y))), best(lambda x, y: 8 * x + 2 * y - bowl(x, y), lambda x, y: True, ((-9, 9), (-9, 9)))],
    17: [kind(lambda x, y: bowl(x, y) + 5), kind(lambda x, y: 7 - x * x - 3 * y * y), kind(lambda x, y: x * x - 4 * y * y), kind(product), bowl(1, 1) - 3, kind(lambda x, y: bowl(x, y) - 3 * x * y), "A peak", "A pass", (2 - 2) ** 2 + (-1 + 1) ** 2 - 4],
    18: [bend(lambda x, y: bowl(x, y) + 3 * x * y, 0, 0), kind(lambda x, y: bowl(x, y) + 3 * x * y), bend(lambda x, y: bowl(x, y) + x * y + x * x, 0, 0), kind(lambda x, y: bowl(x, y) + x * y + x * x), kind(lambda x, y: x * y - bowl(x, y)), kind(lambda x, y: x ** 3 - 3 * x + y * y, -1, 0),
         bend(lambda x, y: x ** 4 + y ** 4 - 4 * x * y, 1, 1), *(((x, y), f(x, y)) for f in [lambda x, y: x ** 3 - 12 * x + y ** 3 - 3 * y] for x, y in level(f) if kind(f, x, y) == "A valley")],
    19: [3 - 1, 1 - 16, kind(lambda x, y: bowl(x, y) + 8 * x * y), 5 - 2, 0, 0, 6, best(lambda x, y: bowl(x, y) + 2 * x * y + y * y - 4 * y, lambda x, y: True, ((-5, 5), (-5, 5)), -1), points(lambda x, y: bowl(x, y) + 2 * x * y + y * y - 4 * y)],
    20: [d(lambda x, y: e(x + y), 0, 1)(0, 0), d(lambda x, y: e(x + y), 0, 0)(0, 0) / 2, d(lambda x, y: math.log(1 + x + y), 0, 1)(0, 0), lambda x, y: 1 - x * x / 2 - y * y / 2, 1 - 0.2 ** 2 / 2 - 0.1 ** 2 / 2, product, d(lambda x, y: x * y * y, 1, 1)(1, 1) / 2, lambda x, y: x * x + 3 * x * y, lambda x, y: 1 + x * y],
    21: [bend(lambda x, y: x ** 4 + y ** 4, 0, 0), looks(lambda x, y: x ** 4 + 5 * y * y), looks(lambda x, y: x ** 3 + y * y), looks(lambda x, y: -x ** 4 - y ** 6), MONKEY(1, 0), MONKEY(-1, 0), lambda x, y: PEANO(0, y), lambda x, y: PEANO(x, 4 * x * x), 2],
    22: [sum(x * x for x, _ in DATA), sum(x * y for x, y in DATA), *line_through(DATA), line_through(DATA)[0] * 3 + line_through(DATA)[1], bend(squares(DATA), 0, 0), low(lambda c: sum((c - v) ** 2 for v in (2, 3, 7)), 0, 9)[1], low(lambda c: sum((c - v) ** 2 for v in (2, 3, 7)), 0, 9)[0],
         low(lambda m: (m - 2) ** 2 + (2 * m - 3) ** 2, 0, 9)[1]],
    23: [(1, 2), low(lambda y: far(5 - 2 * y, y), -9, 9)[0], (1, 2, 1), math.sqrt(best(lambda x, y: ball(x, y, 6 - x - 2 * y), lambda x, y: True, ((-9, 9), (-9, 9)), -1)), points(lambda x, y: sum((x - a) ** 2 + (y - b) ** 2 for a, b in ((0, 0), (6, 0), (0, 3)))),
         best(lambda x, y: sum((x - a) ** 2 + (y - b) ** 2 for a, b in ((0, 0), (6, 0), (0, 3))), lambda x, y: True, ((-9, 9), (-9, 9)), -1), math.sqrt(best(lambda x, y: bowl(x, y) + x * y + 9, lambda x, y: x * y + 9 >= 0, ((-4, 4), (-4, 4)), -1)), (3, 4, 5),
         best(lambda x, y: ball(x - 1, y - 2, 9 - x - y), lambda x, y: True, ((-9, 9), (-9, 9)), -1)],
    24: [4, best(lambda x, y: x * y * (12 - x - y), lambda x, y: x > 0 and y > 0 and x + y < 12, ((0, 12), (0, 12))), 3, best(lambda x, y: 2 * (x * y + 27 / x + 27 / y), lambda x, y: x > 0 and y > 0, ((0, 9), (0, 9)), -1), 6, 108 / 36, best(OPEN(108), lambda x, y: x > 0 and y > 0, ((0, 15), (0, 15)), -1),
         best(BAKERY, lambda x, y: True, ((0, 15), (0, 15))), best(lambda x, y: 10 * x + 12 * y - bowl(x, y), lambda x, y: True, ((0, 15), (0, 15)))],
    25: [points(TILTED), TILTED(1, 1), top(lambda x: TILTED(x, 4 - x), 0, 4)[0], best(TILTED, TRIANGLE, ((0, 4), (0, 4)), -1), best(TILTED, TRIANGLE, ((0, 4), (0, 4))), 2 + 3, best(bowl, lambda x, y: -1 <= x <= 2 and 0 <= y <= 1, ((-1, 2), (0, 1))),
         best(bowl, lambda x, y: -1 <= x <= 2 and 0 <= y <= 1, ((-1, 2), (0, 1)), -1), best(lambda x, y: (x - 5) ** 2 + y * y, lambda x, y: 0 <= x <= 3 and 0 <= y <= 3, ((0, 3), (0, 3)), -1)],
    26: [top(circle(product, 1), *ROUND)[0], top(circle(lambda x, y: x + y, 1), *ROUND)[0], top(circle(lambda x, y: 3 * x + 4 * y, 1), *ROUND)[0], low(circle(saddle, 1), *ROUND)[0], SECOND(1, 0), (circle(SECOND, 2), "t"), best(SECOND, lambda x, y: bowl(x, y) <= 4, ((-2, 2), (-2, 2))),
         best(SECOND, lambda x, y: bowl(x, y) <= 4, ((-2, 2), (-2, 2)), -1), circle(bowl, 3)(1)],
    27: [top(circle(lambda x, y: x + 2 * y, math.sqrt(5)), *ROUND)[0], tuple(math.sqrt(5) * w(top(circle(lambda x, y: x + 2 * y, math.sqrt(5)), *ROUND)[1]) for w in (math.cos, math.sin)), top(lambda x: x * (10 - x), 0, 10)[0], low(lambda x: bowl(x, 10 - 2 * x), 0, 10)[0], (4, 10 - 2 * low(lambda x: bowl(x, 10 - 2 * x), 0, 10)[1]),
         top(circle(lambda x, y: 4 * x + 3 * y, 5), *ROUND)[0], top(circle(lambda x, y: x * x * y, math.sqrt(3)), *ROUND)[0], best(lambda x, y: x + y + math.sqrt(27 - bowl(x, y)), lambda x, y: bowl(x, y) <= 27, ((-5, 5), (-5, 5))), "No"],
    28: [(top(lambda x: x * (20.001 - x), 0, 20)[0] - top(lambda x: x * (19.999 - x), 0, 20)[0]) / 0.002, top(lambda x: x * (20 - x), 0, 20)[0], 110, top(lambda x: x * (21 - x), 0, 21)[0], 40 + 2, top(lambda x: x * (41 - 2 * x) / 5, 0, 20)[0],
         (top(circle(lambda x, y: x + 2 * y, math.sqrt(5.001)), *ROUND)[0] - top(circle(lambda x, y: x + 2 * y, math.sqrt(4.999)), *ROUND)[0]) / 0.002, 0, 300 - 2 * 4],
    29: [3, 3 + 2, top(circle(lambda x, y: 3 - x, 2), *ROUND)[0], top(circle(lambda x, y: x + y, math.sqrt(2)), *ROUND)[0], top(circle(lambda x, y: x + y + 1, math.sqrt(2)), *ROUND)[0], top(lambda x: 2 * x * (4 - x), -9, 9)[0], low(lambda x: ball(x, 3 - x, 3), -9, 9)[0], (1, 3, 1), "No"],
    30: [grad(NARROW, 2, 1), down(NARROW, (2, 1), 0.1, 1), down(NARROW, (2, 1), 0.1, 2), NARROW(2, 1), NARROW(*down(NARROW, (2, 1), 0.1, 1)), down(NARROW, (2, 1), 0.1, 1)[1], 0.25, down(lambda x: x * x, (6,), 0.5, 1)[0], down(lambda x: x * x, (6,), 1, 1)[0]],
    31: [len(level(LANDSCAPE)), next(p for p in level(LANDSCAPE) if kind(LANDSCAPE, *p) == "A valley"), next(LANDSCAPE(*p) for p in level(LANDSCAPE) if kind(LANDSCAPE, *p) == "A peak"), bend(LANDSCAPE, 1, -2), best(LANDSCAPE, lambda x, y: 0 <= x <= 3 and 0 <= y <= 3, ((0, 3), (0, 3)), -1),
         best(LANDSCAPE, lambda x, y: 0 <= x <= 3 and 0 <= y <= 3, ((0, 3), (0, 3))), top(circle(lambda x, y: x + y, math.sqrt(8)), *ROUND)[0], 1 / 4, 4 + 1 / 4],
}
TRUE[18] = [v for w in TRUE[18] for v in (w if isinstance(w, tuple) else (w,))]
#: What the text says, as it's written, and what it has to be.
SAID = {
    16: [("(1, 2)", level(lambda x, y: bowl(x, y) - 2 * x - 4 * y + 8)[0]), ("1 + 4 - 2 - 8 + 8 = 3", bowl(1, 2) - 2)],
    17: [("x^2 + x^2 - 3x^2 = -x^2", lambda x, y: bowl(x, -x) - 3 * x * x)],
    18: [("36xy - 9", lambda x, y: bend(cubes(3), x, y)), ("1 + 1 - 3 = -1", cubes(3)(1, 1))],
    19: [("(x + 2y)^2 + y^2", lambda x, y: x * x + 4 * x * y + 5 * y * y), ("(x + 3y)^2 - 8y^2", lambda x, y: bowl(x, y) + 6 * x * y), ("(x + 2y)^2 + (y - 3)^2 - 6", lambda x, y: x * x + 4 * x * y + 5 * y * y - 6 * y + 3)],
    20: [("1.1 + 0.005 - 0.02 = 1.085", 1 + 0.1 + 0.1 ** 2 / 2 - 0.2 ** 2 / 2)],
    21: [("(-x^2)(-3x^2) = 3x^4", lambda x, y: PEANO(x, 0)), ("(2x^2 - x^2)(2x^2 - 3x^2) = -x^4", lambda x, y: PEANO(x, 2 * x * x))],
    22: [("x + 1.5", lambda x, y: line_through(FOUR)[0] * x + line_through(FOUR)[1]), (r"4 \cdot 0.25 = 1", squares(FOUR)(1, 1.5)), (r"28 \cdot 8 - 12^2 = 80", bend(squares(FOUR), 0, 0))],
    23: [("(1, 2, 2)", (9 - 4 - 4, *level(lambda y, z: ball(9 - 2 * y - 2 * z, y, z))[0])), (r"\sqrt{1 + 4 + 4} = 3", far(1, 2, 2))],
    24: [("16 + 16 + 16 = 48", best(OPEN(32), lambda x, y: x > 0 and y > 0, ((0, 9), (0, 9)), -1)), ("4 - 1 = 3", bend(OPEN(32), 4, 4))],
    26: [(r"2 - \cos^2 t - \cos t", (circle(POND, 1), "t")), (r"2 - \frac{1}{4} + \frac{1}{2} = \frac{9}{4}", top(circle(POND, 1), *ROUND)[0]), (r"\frac{1}{4} - \frac{1}{2} = -\frac{1}{4}", POND(*level(POND)[0]))],
    28: [(r"5.5 \cdot 5.5 = 30.25", top(lambda x: x * (11 - x), 0, 11)[0]), ("62.5", top(lambda x: x * (50 - 2 * x) / 5, 0, 25)[0])],
    29: [(r"1 + \sqrt{2} \approx 2.41", top(circle(lambda x, y: 1 - x - y, 1), *ROUND)[0]), (r"1 - \sqrt{2} \approx -0.41", low(circle(lambda x, y: 1 - x - y, 1), *ROUND)[0]), ("(0, 1, 1)", tuple(w - low(lambda y: ball(1 - y, y, 2 - y), -9, 9)[1] if i != 1 else 1 for i, w in enumerate((1, 0, 2))))],
    30: [("(2.048, 0.128)", down(lambda x, y: x * x + 3 * y * y, (4, 2), 0.1, 3))],
}


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    check_answers(path, TRUE[int(path.name[:2])])


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_example_is_right(path):
    check_examples(path, SAID.get(int(path.name[:2]), ()))


def test_the_table_of_the_landscape_is_right():
    for x, y, height, number_d, words in ((1, 2, 2, 72, "A valley"), (-1, -2, 38, 72, "A peak"), (1, -2, 34, -72, "A pass"), (-1, 2, 6, -72, "A pass")):
        assert (x, y) in level(LANDSCAPE) and LANDSCAPE(x, y) == height and abs(bend(LANDSCAPE, x, y) - number_d) < 1e-3 and kind(LANDSCAPE, x, y) == words


def test_the_checks_can_fail():
    for said, true in [("$`(1, 1)`$", TRUE[16][0]), ("$`(0, 0)`$", TRUE[16][4]), ("A pass.", TRUE[17][0]), ("$`26`$", TRUE[27][2]), ("$`2.6`$", TRUE[30][4])]:
        assert not is_right(said, true), said
    assert len(LESSONS) == 16 and abs(slope(bowl, 0, 3, 1) - 6) < 1e-6
