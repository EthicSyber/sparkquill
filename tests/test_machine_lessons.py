"""The lessons about matrices as machines are right: every equation, matrix and answer is worked out again.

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

from .test_math_lessons import BLOCK, LINEAR_ALGEBRA
from .test_span_lessons import before_practice, check_practice, dot, formulas, is_checked, long, mix, reduced
from .texmath import Grid, is_near, value

UNIT = range(16, 32)
LESSONS = {int(p.name[:2]): p for p in LINEAR_ALGEBRA if int(p.name[:2]) in UNIT}
_PICK = random.Random(11)


def grid(*rows) -> Grid:
    return Grid(map(tuple, rows))


def one(n: int = 2) -> Grid:
    return grid(*(tuple(int(i == j) for j in range(n)) for i in range(n)))


def columns(*vectors) -> Grid:
    return Grid(zip(*vectors))


def use(m: Grid, v: tuple) -> tuple:
    """The mix of the columns."""
    return mix(v, *zip(*m))


def chain(*machines) -> Grid:
    """The machine on the right works first."""
    out = machines[-1]
    for m in reversed(machines[:-1]):
        out = columns(*(use(m, c) for c in zip(*out)))
    return out


def turn(degrees: float) -> Grid:
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return grid((c, -s), (s, c))


def shadow(u: tuple, a: tuple) -> tuple:
    return tuple(F(dot(u, a), dot(a, a)) * x for x in a)


def mirrored(u: tuple, a: tuple) -> tuple:
    return tuple(2 * p - x for p, x in zip(shadow(u, a), u))


def built(machine, n: int = 2) -> Grid:
    """The matrix of a machine: ask it where the unit vectors land."""
    return columns(*(machine(v) for v in one(n)))


def triangles(m) -> tuple[Grid, Grid]:
    """L and U, without swaps."""
    up, low = [list(map(F, r)) for r in m], [list(map(F, r)) for r in one(len(m))]
    for k in range(len(m)):
        for r in range(k + 1, len(m)):
            low[r][k] = up[r][k] / up[k][k]
            up[r] = [a - low[r][k] * b for a, b in zip(up[r], up[k])]
    return grid(*low), grid(*up)


def is_linear(machine, n: int = 2) -> bool:
    """Both rules, tried on a few vectors. That's enough to catch every machine in the lessons."""
    tries = [tuple(_PICK.randint(-5, 5) for _ in range(n)) for _ in range(12)] + [(0,) * n]
    many = lambda v: v if isinstance(v, tuple) else (v,)  # noqa: E731
    f = lambda v: many(machine(*v))  # noqa: E731
    return all(f(mix((1, 1), u, v)) == mix((1, 1), f(u), f(v)) and f(mix((3,), u)) == mix((3,), f(u)) for u, v in itertools.pairwise(tries))


def bend(v: tuple) -> tuple:
    return tuple(max(0, x) for x in v)


# --- what the letters of each lesson stand for ----------------------------------

def _some(rows: int = 2, wide: int = 2) -> Grid:
    return grid(*(tuple(_PICK.uniform(-3, 3) for _ in range(wide)) for _ in range(rows)))


KITCHEN = grid((3, 2), (2, 1), (1, 3))
SMALL = grid((1, 2), (3, 8))
STEPS = {"E1": grid((1, 0, 0), (-2, 1, 0), (0, 0, 1)), "E2": grid((1, 0, 0), (0, 1, 0), (-4, 0, 1)), "E3": grid((1, 0, 0), (0, 1, 0), (0, -3, 1))}
THREE = grid((2, 1, 1), (4, 3, 3), (8, 7, 9))
FRIENDS = grid((0, 1, 1, 0), (1, 0, 1, 0), (1, 1, 0, 1), (0, 0, 1, 0))
TRADE, WANTED = grid((0.2, 0.3), (0.4, 0.1)), (60, 30)
A, B, C = _some(), _some(), _some()
ANY = {"A": A, "B": B, "C": C, "I": one(), "u>": (1.5, -0.5), "v>": (0.25, 2), "c": 1.75, "n": 2}
FOUND = {"A": THREE, "L": triangles(THREE)[0], "U": triangles(THREE)[1], "b>": (3, 7, 13), "y>": (3, 1, -2), "x>": (1, 2, -1), "y1": 3, "y2": 1, "y3": -2, "x1": 1, "x2": 2, "x3": -1}

#: An equation has to be true in one of the worlds of its lesson.
WORLDS = {
    16: [{"A": KITCHEN, "x>": (4, 5), "b>": (22, 13, 19)}],
    17: [ANY, {"T": lambda v: use(grid((2, 0), (1, 5)), v)}, {"x": 1, "y": 5}, {"x": 1, "y": 2}],
    18: [{"T": lambda v: use(grid((2, 1), (3, -2)), v), "x": 1.5, "y": 0.5, "e1>": (1, 0), "e2>": (0, 1)}],
    19: [{"P": built(lambda v: shadow(v, (2, 1))), "u>": (3, 4), "a>": (2, 1)}],
    20: [ANY, {"S": grid((1, 1), (0, 1)), "R": turn(90), "alpha": 0.7, "beta": 1.9}],
    21: [{"A": KITCHEN, "x>": (4, 5), "p>": (10, 90, 30)}, ANY],
    22: [{"A": SMALL}, {**STEPS, "E": STEPS["E3"].times(STEPS["E2"]).times(STEPS["E1"]), "A": THREE, "U": FOUND["U"]}, {"A": one(), "I": one()}],
    23: [FOUND],
    24: [ANY | {"E": A.inverse(), "b>": (2, 3), "x>": A.inverse().times((2, 3))}],
    25: [ANY, {"A": one(), "B": one(), "I": one()}],
    26: [{"A": grid((1, 2, 1, 0), (2, 5, 3, 1), (0, 1, 3, 2), (1, 2, 3, 4))}],
    27: [{"x": 1.5, "y": 0.5}],
    28: [{"x": 1.5, "y": 0.5, "z": 4, "d": 2}, {"d": 1, "z": 2}, {"z": 200}],
    29: [{"A": FRIENDS, "M": grid((0, 1, 1), (0, 0, 1), (1, 0, 0))}],
    30: [{"A": TRADE, "I": one(), "d>": WANTED, "x>": (105, 80), "x1": 105, "x2": 80}],
    31: [{"T": lambda v: sum(v), "W": grid((1, 1), (1, 1)), "b>": grid((0,), (-1,)), "s": 0}, {"s": 1}, {"s": 2}],
}


def text_of(lesson: int) -> str:
    return before_practice(LESSONS[lesson])


@pytest.mark.parametrize("lesson", UNIT)
def test_every_equation_is_true(lesson):
    assert sum(is_checked(tex, WORLDS[lesson]) for tex in formulas(text_of(lesson))) >= 2


def tables_of(lesson: int) -> list[Grid]:
    """The matrices that stand alone in a block."""
    return [value(b) for b in map(str.strip, BLOCK.findall(text_of(lesson))) if re.fullmatch(r"\\begin\{bmatrix\}((?!bmatrix)[^a-z]|\\mid)*\\end\{bmatrix\}", b)]


def test_the_moves_lead_to_the_tables():
    before, after = tables_of(24)
    assert is_near(grid(*reduced(before)[0]), after) and is_near(grid(*(r[3:] for r in after)).times(grid(*(r[:3] for r in before))), one(3))
    (down,) = tables_of(26)
    assert is_near(triangles(WORLDS[26][0]["A"])[1], down)
    assert is_near(grid(*reduced(columns((1, 1), (1, -1)))[0]), one())


def test_the_kitchen():
    rows = {n: tuple(map(int, r)) for n, *r in re.findall(r"^\| (Flour|Cheese|Tomatoes) \| (\d) \| (\d) \|$", text_of(16), flags=re.M)}
    assert grid(*rows.values()) == KITCHEN and use(KITCHEN, (4, 5)) == (22, 13, 19)


def test_large_determinants_take_a_lifetime():
    assert round(math.factorial(20) / 1e9 / (365.25 * 24 * 3600)) == 77


def test_the_book_lies_differently():
    x, y = built(lambda v: (v[0], -v[2], v[1]), 3), built(lambda v: (v[2], v[1], -v[0]), 3)
    assert chain(x, y) != chain(y, x)


def test_powers_count_walks():
    def walks(m, start: int, end: int, n: int) -> int:
        return sum(all(m[a][b] for a, b in itertools.pairwise((start, *way, end))) for way in itertools.product(range(len(m)), repeat=n - 1))

    squared, cubed = (value(re.search(rf"A\^{n} = (\\begin\{{bmatrix\}}.*?\\end\{{bmatrix\}})", text_of(29), re.S)[1]) for n in (2, 3))
    for n, said in ((2, squared), (3, cubed)):
        assert said == grid(*(tuple(walks(FRIENDS, i, j, n) for j in range(4)) for i in range(4)))
    assert sum(cubed[k][k] for k in range(4)) == 6 * sum(all(FRIENDS[i][j] for i, j in itertools.combinations(t, 2)) for t in itertools.combinations(range(4), 3))


def test_the_rounds_of_the_economy():
    said = [tuple(map(float, p)) for p in re.findall(r"^point \((\d), ([\d.]+)\)$", LESSONS[30].read_text(encoding="utf-8"), flags=re.M)]
    step = lambda v: tuple(d + a for d, a in zip(WANTED, use(TRADE, v)))  # noqa: E731
    made = WANTED
    for n in range(1, 10):
        assert {(n, round(float(v), 2)) for v in made} == {p for p in said if p[0] == n}
        made = step(made)
    for _ in range(99):
        made = step(made)
    assert is_near(made, (105, 80))


def lamp(x: tuple, last: tuple = (1, -2)) -> float:
    return dot(bend(mix((1, 1), use(grid((1, 1), (1, 1)), x), (0, -1))), last)


def test_the_network_switches_the_lamp():
    rows = re.findall(r"^\| \$`(.+?)`\$ \| \$`(.+?)`\$ \| \$`(.+?)`\$ \| (\d) \|$", text_of(31), flags=re.M)
    assert len(rows) == 4
    for x, slid, bent, out in rows:
        x = tuple(map(int, value(x)))
        assert is_near(value(slid), mix((1, 1), use(grid((1, 1), (1, 1)), x), (0, -1))) and is_near(value(bent), bend(value(slid)))
        assert lamp(x) == int(out) == (sum(x) == 1)


# --- practice -------------------------------------------------------------------

def solves(m: Grid, goal: tuple) -> tuple:
    done, pivots = reduced([[*r, g] for r, g in zip(m, goal)])
    assert len(pivots) == len(m[0]) and len(m[0]) not in pivots
    return tuple(r[-1] for r in done[:len(pivots)])


def undone(m: Grid) -> Grid:
    return columns(*(solves(m, e) for e in one(len(m))))


def factor(m) -> F:
    """A determinant from all ways to pick one entry in each row and column."""
    sign = lambda p: (-1) ** sum(a > b for a, b in itertools.combinations(p, 2))  # noqa: E731
    return sum(sign(p) * math.prod(m[i][j] for i, j in enumerate(p)) for p in itertools.permutations(range(len(m))))


def moved(m: Grid, v: tuple) -> tuple:
    return use(m, (*v, 1))[:-1]


def slide(*v) -> Grid:
    return grid(*(tuple(int(i == j) if j < len(v) else (*v, 1)[i] for j in range(len(v) + 1)) for i in range(len(v) + 1)))


def around(center: tuple, m: Grid) -> Grid:
    return chain(slide(*center), grid(*((*r, 0) for r in m), (0, 0, 1)), slide(*(-x for x in center)))


HALF = grid((-1, 0), (0, -1))
SWAP = grid((0, 1), (1, 0))
E1, SMALL2 = grid((1, 0), (-2, 1)), grid((1, 4), (2, 11))
LINE = grid((0, 1, 0), (1, 0, 1), (0, 1, 0))
FLIGHTS = WORLDS[29][0]["M"]
NEED = grid((F(1, 2), F(1, 5)), (F(1, 10), F(2, 5)))
LEFT = grid(*(mix((1, -1), a, b) for a, b in zip(one(), NEED)))
FIT = grid((1, 2), (0, 1))
#: The answer to every problem, worked out in plain Python. True and False are Yes and No.
PRACTICE = {
    16: [use(grid((2, 1), (0, 3)), (4, 1)), use(grid((1, 0, 2), (3, 1, 0)), (1, 5, 2)), use(grid((4, 7), (5, 8), (6, 9)), (0, 1)), use(KITCHEN, (1, 6)), (3, 5), use(grid((3,) * 7, (1,) * 7), (0,) * 7),
         solves(grid((1, 2), (3, 4)), (5, 11)), built(lambda v: (v[0] + v[1], v[2]), 3)[0], len(reduced([(1, 2, 3), (2, 4, 5)])[1]) == 1],
    17: [is_linear(lambda x, y: (3 * x, -y)), is_linear(lambda x, y: (x + 2, y + 2)), is_linear(lambda x, y: (y, x)), is_linear(lambda x, y: (x * y, y)), is_linear(lambda x, y, z: x + y + z, 3),
         mix((2, 3), (1, 4), (2, 0)), mix((F(1, 2),), (10, 2)), mix((5, 2), (1, 1), (-2, 3)), (0, 0)],
    18: [columns((3, 1), (-2, 4)), built(lambda v: (v[1], v[0])), built(lambda v: (v[0] + v[1], v[0] - v[1])), built(lambda v: (v[2], v[0]), 3), mix((1, -1), (4, 3), (1, 2)), columns((1, 2), (3, 1)),
         columns(mix((F(1, 2),), (6, 2)), mix((F(1, 3),), (3, 9))), mix((3,), (5, 0)), 6],
    19: [HALF, use(built(lambda v: (-v[1], v[0])), (5, 2)), use(grid((1, 2), (0, 1)), (1, 3)), built(lambda v: shadow(v, (1, 1))), shadow((1, 7), (1, 1)), built(lambda v: mirrored(v, (1, 1))),
         built(lambda v: shadow(v, (3, 4))), mirrored((5, 0), (1, 2)), use(chain(*[built(lambda v: shadow(v, (2, 1)))] * 10), (3, 4))],
    20: [chain(grid((1, 1), (0, 1)), grid((2, 0), (0, 1))), chain(grid((2, 0), (0, 1)), grid((1, 1), (0, 1))), turn(20 + 70), chain(SWAP, SWAP), F(360, 120), (5, 4), chain(*[grid((1, 1), (0, 1))] * 7),
         chain(grid((-1, 0), (0, 1)), grid((1, 0), (0, -1))), 180],
    21: [columns((1, 2), (3, 4), (5, 6)), (2, 7), 6, use(columns(*KITCHEN), (20, 50, 10)), chain(columns(*FIT), FIT), chain(FIT, columns(*FIT)), FIT, 12, one()],
    22: [E1, chain(E1, SMALL2), undone(E1), chain(grid((1, 0), (0, 5)), SMALL2), chain(SMALL2, grid((1, -4), (0, 1))), grid(*reversed(one(3))), chain(grid((1, 0), (2, 1)), grid((1, 0), (3, 1))), chain(*[grid((1, 0), (3, 1))] * 10), 3 + 2 + 1],
    23: [triangles(((1, 2), (3, 10)))[0], triangles(((1, 2), (3, 10)))[1], solves(grid((1, 0), (3, 1)), (2, 10)), solves(grid((1, 2), (3, 10)), (2, 10)), chain(grid((1, 0), (2, 1)), grid((3, 1), (0, 5))), triangles(((2, 1), (6, 8)))[1],
         triangles(((2, 1), (6, 8)))[0][1][0], False, 300 ** 2],
    24: [undone(grid((1, 3), (0, 1))), undone(grid((2, 0), (0, 5))), undone(SWAP), undone(grid((1, 0, 0), (0, 1, 0), (4, 0, 1))), 360 - 30, factor(((1, 2), (2, 4))) != 0, next(k for k in range(99) if factor(((3, k), (2, 4))) == 0),
         use(grid((2, 1), (1, 1)), (3, 5)), 5],
    25: [5 * abs(-3), factor(((5, 0), (0, 2))), 4 * -2, F(1, 4), 7 * factor(((2, 0), (0, 2))), 7 * factor(((2, 0, 0), (0, 2, 0), (0, 0, 2))), factor(built(lambda v: shadow(v, (2, 1)))), factor(((1, 5), (0, 1))) ** 20, F(factor(((2, 1), (1, 3))), 2)],
    26: [-5, 5 * 3, 5, 5, factor(((3, 8, 9), (0, 2, 7), (0, 0, 5))), factor(((0, 0, 2), (0, 3, 0), (4, 0, 0))), factor(((1, 1, 1), (1, 2, 3), (1, 3, 6))), factor(((1, 0, 0, 2), (0, 1, 0, 0), (0, 0, 1, 0), (3, 0, 0, 1))),
         factor(((1, 2, 3), (4, 5, 6), (1, 2, 3)))],
    27: [slide(5, -2), moved(slide(5, -2), (4, 4)), undone(slide(5, -2)), moved(chain(slide(1, 3), slide(5, -2)), (0, 0)), moved(around((3, 1), HALF), (4, 4)), around((3, 1), HALF), around((1, 1), grid((2, 0), (0, 2))), factor(slide(5, -2)), (4, 4)],
    28: [(-4, 1, 7), (1, -2, -3), built(lambda v: (v[0], v[2]), 3), (F(2 * 6, 4), F(2 * 4, 4)), (F(2 * 6, 8), F(2 * 4, 8)), F(2, 10), F(2, 20) / F(2, 10), (F(8, 2), F(2, 2), F(6, 2)), (0, 0)],
    29: [LINE, chain(LINE, LINE), chain(LINE, LINE)[0][2], chain(LINE, LINE, LINE)[0][2], sum(FRIENDS[0][k] * FRIENDS[1][k] for k in range(4)), chain(FLIGHTS, FLIGHTS)[0][2],
         next(i + 1 for i in range(3) if not FLIGHTS[i][1] + chain(FLIGHTS, FLIGHTS)[i][1]), True, 5 - 2],
    30: [LEFT, use(NEED, (10, 20)), use(LEFT, (10, 20)), factor(LEFT), solves(LEFT, (8, 4)), 40 / 0.8, 1 / (1 - 0.2), False, solves(grid((1, F(-1, 2)), (F(-1, 2), 1)), (3, 3))],
    31: [bend((-3, 5, 0)), mix((1, 1), use(grid((1, -1), (2, 0)), (2, 5)), (1, -3)), bend((-2, 1)), lamp((1, 1), (1, -1)), 4 * 10 + 4, 100 * 784, chain(grid((1, 1), (0, 1)), grid((2, 0), (0, 3))), is_linear(lambda x: max(0, x), 1), 4 + 4],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_practice_answer_is_right(lesson):
    check_practice(LESSONS[lesson], PRACTICE[lesson])


def test_every_line_for_the_math_tools_works():
    found = {}
    for lesson, path in LESSONS.items():
        for shown, link in re.findall(r"`([^`\n]+)` \(\[try it\]\(/math#([^)]+)\)\)", path.read_text(encoding="utf-8")):
            assert unquote(link) == shown
            found[lesson] = run(shown).text
    assert found == {
        16: "[22, 13, 19]", 18: "[[2, 1], [3, -2]]", 19: "[[3/5, 4/5], [4/5, -3/5]]", 21: "[[3, 2, 1], [2, 1, 3]]", 23: "[[[1, 0, 0], [2, 1, 0], [4, 3, 1]], [[2, 1, 1], [0, 1, 1], [0, 0, 2]]]",
        24: "[[1, -1, 1], [0, 1, -1], [0, 0, 1]]", 25: "5", 26: "6", 27: "[[0, -1, 3], [1, 0, -1], [0, 0, 1]]", 28: "[-3, 2, 5]", 29: "[[2, 3, 4, 1], [3, 2, 4, 1], [4, 4, 2, 3], [1, 1, 3, 0]]", 30: "[105, 80]"}


def test_the_graphs_can_be_drawn():
    blocks = {n: re.findall(r"^```graph\n(.*?)^```", p.read_text(encoding="utf-8"), flags=re.S | re.M) for n, p in LESSONS.items()}
    assert {n: len(b) for n, b in blocks.items() if b} == {17: 1, 19: 2, 20: 1, 25: 1, 27: 1, 28: 1, 29: 1, 30: 1, 31: 2}
    for b in itertools.chain(*blocks.values()):
        parse_graph(b)
    first, last = (columns(*(tuple(map(int, p)) for p in re.findall(r"\((-?\d+), (-?\d+)\)", re.search(rf'^flag (.+) "{n} first"', blocks[20][0], re.M)[1]))) for n in ("shear", "turn"))
    shear, quarter = grid((1, 1), (0, 1)), grid((0, -1), (1, 0))
    assert first == chain(quarter, shear) and last == chain(shear, quarter)
    assert long((1, 1)) > 1
