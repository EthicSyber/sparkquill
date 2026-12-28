"""The lessons about lengths and right angles are right: every equation, matrix and answer is worked out again.

Like the lessons before them, they're checked with ``texmath`` and a few lines of plain Python, and not with the math tools.
"""
import itertools
import math
import random
import re
from fractions import Fraction as F
from urllib.parse import unquote

import pytest

from sparkquill.mathkit import run
from sparkquill.mathkit.graph import parse_graph

from .test_integral_lessons import size
from .test_machine_lessons import chain, columns, factor, grid, one, shadow, solves, undone, use
from .test_math_lessons import LINEAR_ALGEBRA
from .test_span_lessons import before_practice, check_practice, dot, formulas, is_checked, long, mix, rank
from .texmath import Grid, is_near, value

UNIT = range(48, 64)
LESSONS = {int(p.name[:2]): p for p in LINEAR_ALGEBRA if int(p.name[:2]) in UNIT}
_PICK = random.Random(17)


# --- plain right angles ---------------------------------------------------------

def less(u: tuple, v: tuple) -> tuple:
    return mix((1, -1), u, v)


def straight(*vectors) -> list[tuple]:
    """Each vector without its shadows on the ones before it. Nothing is left of one that depends on them."""
    out = []
    for v in vectors:
        for u in out:
            v = less(v, shadow(v, u))
        if any(v):
            out.append(v)
    return out


def nearest(goal: tuple, *vectors) -> tuple:
    """The nearest point of the span."""
    return mix([1] * len(vectors), *(shadow(goal, u) for u in straight(*vectors))) if len(straight(*vectors)) == len(vectors) else nearest(goal, *straight(*vectors))


def parts(goal: tuple, *vectors) -> tuple:
    """The coordinates in a basis with right angles."""
    assert not any(dot(u, v) for u, v in itertools.combinations(vectors, 2))
    return tuple(F(dot(goal, u), dot(u, u)) for u in vectors)


def flat(m: Grid) -> Grid:
    return Grid(zip(*m))


def best(m: Grid, goal: tuple) -> tuple:
    """The answer with the smallest gap."""
    return solves(chain(flat(m), m), use(flat(m), goal))


def gaps(m: Grid, goal: tuple) -> tuple:
    return less(goal, use(m, best(m, goal)))


def square(v: tuple):
    return dot(v, v)


def smallest(m: Grid, goal: tuple) -> tuple:
    """The shortest answer of a system whose rows are independent."""
    return use(flat(m), solves(chain(m, flat(m)), goal))


def dropping(*vectors) -> Grid:
    return columns(*(nearest(v, *vectors) for v in one(len(vectors[0]))))


def flipping(v: tuple) -> Grid:
    return columns(*(less(u, mix((2,), shadow(u, v))) for u in one(len(v))))


def drops_straight(m: Grid) -> bool:
    return chain(m, m) == m == flat(m)


def keeps_lengths(m: Grid) -> bool:
    return chain(flat(m), m) == one(len(m))


def with_powers(*powers, places) -> Grid:
    return grid(*(tuple(F(x) ** k for k in powers) for x in places))


def under(f, low: float = -1, high: float = 1, steps: int = 2000) -> float:
    """An integral, with Simpson's rule."""
    h = (high - low) / steps
    return h / 3 * sum((1 if k in (0, steps) else 4 if k % 2 else 2) * f(low + k * h) for k in range(steps + 1))


def wave_in(f, n: int) -> float:
    return under(lambda x: f(x) * math.sin(n * x), -math.pi, math.pi) / math.pi


# --- what the letters of each lesson stand for ----------------------------------

FIFTHS = grid((F(3, 5), F(-4, 5)), (F(4, 5), F(3, 5)))
THIRDS = grid(*(tuple(F(x, 3) for x in r) for r in ((2, -1, 2), (2, 2, -1), (-1, 2, 2))))
CROOKED = grid((3, 1), (4, 3))
SCALE = grid((1, 0), (0, 1), (1, 1))
ROD = with_powers(0, 1, places=range(4))
BALL, HEIGHTS = with_powers(0, 1, 2, places=range(-2, 3)), (4, -1, 1, 5, 6)
TALL = grid(*(tuple(_PICK.uniform(-3, 3) for _ in range(2)) for _ in range(4)))
TALL_BEST = tuple(x for x, in flat(TALL).times(TALL).inverse().times(flat(TALL)).times((1, 2, 3, 4)))
FLOOR = dropping((1, 0, 1), (0, 1, 0))
WIDE = grid((1, 1, 0), (0, 1, 1))
MIXED = lambda x: 3 * math.sin(x) - 2 * math.sin(5 * x)  # noqa: E731

#: An equation has to be true in one of the worlds of its lesson.
WORLDS = {
    48: [{"u>": (2, 1), "v>": (-1, 2), "w>": (4, 7), "a": 3, "b": 2}, {"u>": (0.6, 0.8), "v>": (-0.8, 0.6), "w>": (5, 10), "a": 11, "b": 2}, {"u>": (2, 1), "v>": (-1, 2), "a": 0, "b": 0, "z>": (0, 0)}],
    49: [{"w>": (3, 4), "a>": (2, 1), "p>": (4, 2), "q>": (-6, -3)}],
    50: [{"w>": (4, 0, -1), "u>": (1, 1, 0), "v>": (1, -1, 1)}, {"x": 3, "y": 1, "z": 1}],
    51: [{"a>": (3, 1), "b>": (2, 4), "u>": (1, 1, 0), "v>": (1, -1, 1)}],
    52: [{"Q": FIFTHS, "I": one()}, {"Q": THIRDS, "P": flipping((1, 2, 5)), "I": one(3), "x>": (1, -2, 0.5), "y>": (3, 0, 1)}],
    53: [{"A": CROOKED, "Q": FIFTHS, "R": grid((5, 3), (0, 1)), "I": one(), "b>": (5, 10), "x>": (1, 2), "x1": 1, "x2": 2}],
    54: [{"A": SCALE, "b>": (10, 20, 33), "x>": (11, 21), "x": 11, "y": 21, "z>": (0, 0)}, {"A": CROOKED, "Q": FIFTHS, "R": grid((5, 3), (0, 1)), "b>": (5, 10), "x>": (1, 2)}],
    55: [{"A": ROD, "b>": (1, 3, 4, 4), "c": 1.5, "m": 1, "x": 2, "y": 3.5}],
    56: [{"A": BALL, "b>": HEIGHTS, "a": 1, "b": 1, "c": 1, "x": 3, "y": 13}, {"a": 1.5, "b": 0.5, "x": 2, "y": 3}],
    57: [{"A": TALL, "P": TALL.times(flat(TALL).times(TALL).inverse()).times(flat(TALL)), "I": one(4), "b>": (1, 2, 3, 4), "x>": TALL_BEST}, {"P": FLOOR, "I": one(3), "b>": (4, 5, 2)},
         {"a>": (1, 1, 1), "P": dropping((1, 1, 1))}, {"Q": FIFTHS, "P": one(), "I": one()}],
    58: [{"x": 1, "y": 2, "z": 2, "t": 1, "s": 1}, {"x": 1, "y": 2, "z": 1}, {"A": WIDE, "b>": (3, 3), "t>": (1, 1), "x>": (1, 2, 1)}, {"x": 1, "y": 0}, {"x": 0.5, "y": 0}, {"x": 0.12, "y": 0.24}],
    59: [{"a>": (3, 4), "v>": (-2, 4)}, {"v>": (1, -2)}, {"v>": (-2, 2, 2), "H": flipping((1, -1, -1)), "I": one(3)}, {"A": CROOKED, "Q": FIFTHS, "R": grid((5, 3), (0, 1))}],
    60: [{"x": 0, "y": 1.1752}],
    61: [{"f": MIXED, "n": 5, "bn": -2}, {"n": 3, "bn": 4 / (3 * math.pi)}, {"n": 1}, {"n": 2}, {"n": 3}],
    62: [{"w>": (9, 7, 3, 5)}],
    63: [{"x": 3, "y": 4}, {"x": 3, "y": 3.7}, {"x": 2.9, "y": 3.9}, {"A": SCALE, "b>": (3, 4, 6.7), "x>": (2.9, 3.9)}, {"Q": FIFTHS, "I": one()}],
}
#: The definition of the dot product of functions, the mirrors of a larger matrix, and a line of a logarithm. The first and the last are checked below.
BY_HAND = {r"f \cdot g = \int_{-1}^{1} f(x) g(x) \, dx", "f(x) = 1", "g(x) = x", "H_3 H_2 H_1 A = R", "A = H_1 H_2 H_3 R", r"\log_2 y = \log_2 a + bx"}


def text_of(lesson: int) -> str:
    return before_practice(LESSONS[lesson]).replace(r"\vec{0}", r"\vec{z}")


def with_numbers(tex: str, world: dict) -> str:
    """The equation with a number in the place of each side that has an integral."""
    return "=".join(f"{size(side, world, {}):.12f}" if r"\int" in side else side for side in tex.split("="))


def check_equation(tex: str, lesson: int) -> bool:
    if tex in BY_HAND or any(rf"\begin{{bmatrix}}{letter} " in tex for letter in "xc"):  # systems that have no solution
        return False
    if r"\int" not in tex:
        return is_checked(tex, WORLDS[lesson])
    if r"\approx" in tex:
        exact, said = tex.split(r"\approx")
        assert abs(size(exact, {}, {}) - float(said)) < 0.6 * 10 ** -len(said.strip().partition(".")[2]), tex
        return True
    if "=" not in tex:
        return False
    found = []
    for world in WORLDS[lesson]:
        try:
            left, right = (value(side, world) for side in with_numbers(tex, world).split("="))
        except KeyError:
            continue
        found.append(is_near(left, right, 1e-6))
    assert any(found), tex
    return True


@pytest.mark.parametrize("lesson", UNIT)
def test_every_equation_is_true(lesson):
    assert sum(check_equation(tex, lesson) for tex in formulas(text_of(lesson))) >= 3


def test_right_angles_in_the_text():
    for vectors in [((1, 1, 1), (1, -1, 0), (1, 1, -2)), tuple(HAAR), tuple(zip(*THIRDS))]:
        assert not any(dot(u, v) for u, v in itertools.combinations(vectors, 2))
    assert parts((4, 0, 2), (1, 1, 1), (1, -1, 0), (1, 1, -2)) == (2, 2, 0)
    assert straight((1, 1, 0), (2, 0, 1), (4, 0, -1)) == [(1, 1, 0), (1, -1, 1), (1, -1, -2)] and straight((1, 2), (3, 6)) == [(1, 2)]
    assert nearest((4, 0, -1), (1, 1, 0), (1, -1, 1)) == (3, 1, 1) and nearest((1, 0), (1, 0), (1, 1)) == (1, 0)
    assert keeps_lengths(THIRDS) and keeps_lengths(FIFTHS) and is_near(factor(THIRDS), 1)


def test_the_best_answers_in_the_text():
    assert (best(SCALE, (10, 20, 33)), gaps(SCALE, (10, 20, 33))) == ((11, 21), (-1, -1, 1))
    assert best(ROD, (1, 3, 4, 4)) == (1.5, 1) and gaps(ROD, (1, 3, 4, 4)) == (-0.5, 0.5, 0.5, -0.5)
    assert best(BALL, HEIGHTS) == (1, 1, 1)
    assert best(SCALE, (3, 4, F(67, 10))) == (F(29, 10), F(39, 10)) and gaps(SCALE, (3, 4, F(67, 10))) == (F(1, 10), F(1, 10), F(-1, 10))
    assert smallest(WIDE, (3, 3)) == (1, 2, 1) and smallest(grid((1, 2, 2)), (9,)) == (1, 2, 2)
    near = min((square(less((1, 1), (k / 100, 2 * k / 100))), k / 100) for k in range(200))
    assert near[1] == 0.6 and smallest(grid((1, 2)), (F(6, 10),)) == (F(12, 100), F(24, 100))


def test_machines_in_the_text():
    assert drops_straight(FLOOR) and use(dropping((1, 1, 1)), (2, 3, 7)) == (4, 4, 4)
    a, b, x = 1.5, 0.75, 3
    assert is_near(math.log2(a * 2 ** (b * x)), math.log2(a) + b * x)
    assert use(flipping((1, -2)), (3, 4)) == (5, 0) and use(flipping((1, -1, -1)), (1, 2, 2)) == (3, 0, 0)


def test_mirrors_make_a_triangle():
    """What LA59 says about a larger matrix, with numbers."""
    m = [[_PICK.uniform(-3, 3) for _ in range(4)] for _ in range(4)]
    rest, used = m, []
    for k in range(3):
        a = [0.0] * k + [row[k] for row in rest[k:]]
        v = [x - (math.hypot(*a) if i == k else 0) for i, x in enumerate(a)]
        h = Grid(tuple(float(i == j) - 2 * v[i] * v[j] / dot(v, v) for j in range(4)) for i in range(4))
        rest = h.times(Grid(map(tuple, rest)))
        used.append(h)
    assert all(abs(rest[i][j]) < 1e-9 for i in range(4) for j in range(i))
    assert is_near(used[0].times(used[1]).times(used[2]).times(rest), Grid(map(tuple, m)))


def test_functions_and_waves():
    assert abs(under(lambda x: x * (x * x - 1 / 3))) < 1e-9 and abs(under(lambda x: x * x - 1 / 3)) < 1e-9
    for m, n in itertools.product(range(1, 5), repeat=2):
        assert abs(under(lambda x: math.sin(m * x) * math.sin(n * x), -math.pi, math.pi) - math.pi * (m == n)) < 1e-9
        assert abs(under(lambda x: math.sin(m * x) * math.cos(n * x), -math.pi, math.pi)) < 1e-9
    assert [round(2 / math.pi * under(lambda x: math.sin(n * x), 0, math.pi) * math.pi / 4 * n, 6) for n in range(1, 8)] == [1, 0, 1, 0, 1, 0, 1]


HAAR = [(1, 1, 1, 1), (1, 1, -1, -1), (1, -1, 0, 0), (0, 0, 1, -1)]


def test_a_picture_in_blocks():
    assert parts((9, 7, 3, 5), *HAAR) == (6, 2, 1, -1) and mix((6, 2), *HAAR[:2]) == (8, 8, 4, 4)
    assert less((9, 7, 3, 5), (8, 8, 4, 4)) == (1, -1, -1, 1)


def test_the_towers():
    rows = {(int(a), int(b)): int(d) for a, b, d in re.findall(r"^\| \$`\((\d+), (\d+)\)`\$ \| (\d+) \|$", text_of(63), flags=re.M)}
    assert len(rows) == 4
    # Every other tower less the first one: -2ax - 2by + a^2 + b^2 is the difference.
    right = [F(a * a + b * b - d + rows[0, 0], 20) for (a, b), d in rows.items() if (a, b) != (0, 0)]
    assert right == [3, 4, F(67, 10)]


# --- practice -------------------------------------------------------------------

LEVEL = [(1, 0, 1), (0, 1, 0)]
CLOUD, CLOUD_Y = with_powers(0, 1, places=range(3)), (2, 2, 5)
CURVE, CURVE_Y = with_powers(0, 2, places=range(3)), (1, 2, 9)
SLOPED = grid((4, 11), (3, 2))
Q_OF_IT = columns((F(4, 5), F(3, 5)), (F(3, 5), F(-4, 5)))


def near_a_line(w: tuple, start: tuple, along: tuple) -> tuple:
    return mix((1, 1), start, shadow(less(w, start), along))


def place(*squares) -> tuple:
    """Where you are if the towers are at (0, 0), (10, 0) and (0, 10)."""
    return tuple(F(100 - d + squares[0], 20) for d in squares[1:])


def times(f, g):
    return lambda x: f(x) * g(x)


#: The answer to every problem, worked out in plain Python. True and False are Yes and No.
PRACTICE = {
    48: [dot((3, -2), (4, 6)) == 0, dot((1, 2, 3), (3, 0, 1)) == 0, parts((9, 5), (1, 1), (1, -1)), parts((0, 6), (1, 1), (1, -1)), parts((9, 0, 0), (2, 1, 2), (1, 2, -2), (2, -2, -1))[0], parts((3, 3, 0), (2, 1, 2), (1, 2, -2), (2, -2, -1)),
         next(k for k in range(99) if dot((k, 4), (2, -3)) == 0), long((3, 4)), parts((5, 10), (F(3, 5), F(4, 5)), (F(-4, 5), F(3, 5)))],
    49: [shadow((5, 5), (1, 3)), shadow((6, 2), (1, 1)), shadow((1, 2, 6), (1, 1, 1)), long(less((6, 2), shadow((6, 2), (1, 1)))), long(less((0, 10), shadow((0, 10), (3, 4)))), long(less((4, 2), shadow((4, 2), (2, 1)))),
         near_a_line((2, 6), (2, 0), (1, 1)), less((5, 5), shadow((5, 5), (1, 3))), long((3, 4))],
    50: [nearest((4, 5, 2), *LEVEL), nearest((1, 7, -1), *LEVEL), nearest((3, 2, 3), *LEVEL), long(less((4, 5, 2), nearest((4, 5, 2), *LEVEL))), less((1, 2, 6), shadow((1, 2, 6), (1, 1, 1))), long(shadow((1, 2, 6), (1, 1, 1))),
         solves(grid((1, 0, 2), (0, 1, -3), (0, 0, 1)), (0, 0, 1)), 5 - 2, nearest((8, 4, 1, 3), (1, 1, 1, 1), (1, 1, -1, -1))],
    51: [straight((1, 1), (4, 2))[1], straight((1, 2), (5, 0))[1], straight((1, 0, 1), (3, 5, 1))[1], less((6, 3), shadow((6, 3), (2, 1))), *straight((1, 1, 1), (3, 0, 0), (0, 0, 4))[1:], mix((F(1, 3),), (1, -2, 2)), 5 - 2, straight((4, 2), (1, 1))[1]],
    52: [keeps_lengths(grid((0, 1), (1, 0))), keeps_lengths(grid((1, 1), (0, 1))), keeps_lengths(grid((2, 0), (0, F(1, 2)))), undone(grid((F(5, 13), F(-12, 13)), (F(12, 13), F(5, 13)))), F(-6 * 8, 60), long((2, -1, 2)), 7,
         factor(grid((F(3, 5), F(4, 5)), (F(4, 5), F(-3, 5)))), long(use(chain(grid((1, -1), (1, 1)), grid((1, -1), (1, 1))), (1, 0)))],
    53: [long((4, 3)), (F(4, 5), F(3, 5)), dot((F(4, 5), F(3, 5)), (11, 2)), straight((4, 3), (11, 2))[1], chain(flat(Q_OF_IT), SLOPED), solves(grid((2, 1), (0, 3)), (7, 9)), solves(grid((2, 1), (0, 2)), (8, 6)), 2 * 5 * 3, 4],
    54: [best(grid((1,), (1,), (1,)), (12, 15, 12))[0], "The mean", chain(flat(CLOUD), CLOUD), use(flat(CLOUD), (1, 0, 5)), best(CLOUD, (1, 0, 5)), gaps(CLOUD, (1, 0, 5)), square(gaps(CLOUD, (1, 0, 5))), best(SCALE, (5, 9, 17)), True],
    55: [chain(flat(CLOUD), CLOUD), use(flat(CLOUD), CLOUD_Y), best(CLOUD, CLOUD_Y), gaps(CLOUD, CLOUD_Y), sum(gaps(CLOUD, CLOUD_Y)), 10 - 2 * 4, 2, 0, F(dot((1, 2, 3), (2, 3, 7)), square((1, 2, 3)))],
    56: [(1, 3, 3 ** 2), 3, gaps(BALL, HEIGHTS)[3], square(gaps(BALL, HEIGHTS)), chain(flat(CURVE), CURVE), use(flat(CURVE), CURVE_Y), True, False, True],
    57: [drops_straight(grid((1, 0), (0, 0))), drops_straight(grid((2, 0), (0, 0))), drops_straight(grid((1, 1), (0, 0))), drops_straight(grid((F(4, 5), F(2, 5)), (F(2, 5), F(1, 5)))), dropping((1, 3)), dropping((3, -1)), 8 - 3,
         use(dropping((1, 1, 1)), (1, 5, 9)), (2, 0, 1)],
    58: [smallest(grid((1, 1)), (6,)), smallest(grid((3, 4)), (50,)), smallest(grid((2, -1, 2)), (18,)), smallest(grid((1, 1, 1, 1)), (20,)), long(smallest(grid((3, 4)), (50,))), less((5, 1, 0), shadow((5, 1, 0), (1, -1, 0))),
         smallest(grid((1, 0, 1), (0, 1, 0)), (4, 3)), 1, smallest(grid((1, 2, 3)), (12,)) == (2, 2, 2)],
    59: [flipping((1, 0)), flipping((1, 1)), flipping((0, 0, 1)), (long((5, 12)), 0), (long((2, 1, 2)), 0, 0), less((5, 12), (13, 0)), less((2, 1, 2), (3, 0, 0)), chain(flipping((2, 7)), flipping((2, 7))), factor(flipping((2, 7)))],
    60: [0, F(2, 3), F(2, 5), 0, F(2, 5) / F(2, 3), lambda x: x ** 3 - 0.6 * x, F(1, 3), F(1, 2), F(1, 2)],
    61: [0, math.pi, 0, wave_in(MIXED, 5), 0, 0, 4 / (5 * math.pi), sum((-1) ** k / (2 * k + 1) for k in range(10 ** 5)) + 1 / (4 * 10 ** 5), under(times(MIXED, MIXED), -math.pi, math.pi)],
    62: [parts((5, 5, 5, 5), *HAAR), parts((8, 8, 2, 2), *HAAR), parts((10, 6, 1, 3), *HAAR), mix((4, 1, 0, 0), *HAAR), mix((3, 0, 2, -1), *HAAR), nearest((10, 6, 1, 3), *HAAR[:2]), square(less((10, 6, 1, 3), nearest((10, 6, 1, 3), *HAAR[:2]))),
         min(range(4), key=lambda k: (6, 2, 1, -3)[k] ** 2 * square(HAAR[k])) + 1, F(64, 8)],
    63: [place(50, 90, 30)[0], place(50, 90, 30)[1], square(place(50, 90, 30)) == 50, (F(36, 12), F(64, 16)), F(36 - 8 + 20, 12), 12 - 1, 3 + 1, best(SCALE, (5, 1, 9)), 2 + 1],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_practice_answer_is_right(lesson):
    check_practice(LESSONS[lesson], PRACTICE[lesson])


def test_answers_with_integrals():
    x, xx = (lambda v: v), (lambda v: v * v)
    found = [under(times(x, xx)), under(times(x, x)), under(times(xx, xx)), under(lambda v: 3 * v * v - 1), under(lambda v: v ** 4) / under(xx), None, under(lambda v: v * v + v) / 2, under(x, 0, 1), under(x, 0, 1)]
    assert all(is_near(float(a), b) for a, b in zip(PRACTICE[60], found) if b is not None)
    assert not any(is_near(under(times(math.sin, lambda v: math.sin(1.5 * v)), -math.pi, math.pi), 0) for _ in [0])


def test_every_line_for_the_math_tools_works():
    found = {}
    for lesson, path in LESSONS.items():
        for shown, link in re.findall(r"`([^`\n]+)` \(\[try it\]\(/math#([^)]+)\)\)", path.read_text(encoding="utf-8")):
            assert unquote(link) == shown
            found[lesson] = run(shown).text
    assert found == {48: "0", 49: "[4, 2]", 50: "[3, 1, 1]", 51: "[[1, 1, 0], [1, -1, 1], [1, -1, -2]]", 52: "[[1, 0], [0, 1]]", 53: "[[[3/5, -4/5], [4/5, 3/5]], [[5, 3], [0, 1]]]", 54: "[11, 21]", 55: "x + 3/2",
                     56: "x^2 + x + 1", 57: "[[1/2, 0, 1/2], [0, 1, 0], [1/2, 0, 1/2]]", 58: "[1, 2, 2]", 59: "[[1/3, 2/3, 2/3], [2/3, 1/3, -2/3], [2/3, -2/3, 1/3]]", 60: "0", 61: "0", 62: "[6, 2, 1, -1]", 63: "[29/10, 39/10]"}


def test_the_graphs_can_be_drawn():
    blocks = {n: re.findall(r"^```graph\n(.*?)^```", p.read_text(encoding="utf-8"), flags=re.S | re.M) for n, p in LESSONS.items()}
    assert [n for n, b in blocks.items() for _ in b] == [48, 49, 51, 55, 56, 59, 60, 61, 63]
    for b in itertools.chain(*blocks.values()):
        parse_graph(b)


def test_the_checks_can_fail():
    for lesson, tex in [(52, "Q^T = I"), (57, r"P = \frac{\vec{a}\vec{a}^T}{2}"), (60, r"\int_{-1}^{1} x \cdot x \, dx = 0"), (60, r"\frac{1}{2} \int_{-1}^{1} e^x \, dx \approx 1.1762"), (54, r"A^T \vec{b} = \vec{x}")]:
        with pytest.raises(AssertionError):
            check_equation(tex, lesson)
    assert rank(*FLOOR) == 2 == sum(FLOOR[k][k] for k in range(3))
