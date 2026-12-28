"""The lessons about eigenvalues are right: every equation, matrix and answer is worked out again.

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

from .test_machine_lessons import chain, columns, factor, grid, one, undone, use
from .test_math_lessons import LINEAR_ALGEBRA
from .test_span_lessons import before_practice, check_practice, dot, formulas, is_checked, mix, rank
from .texmath import Grid, is_near, value

UNIT = range(64, 80)
LESSONS = {int(p.name[:2]): p for p in LINEAR_ALGEBRA if int(p.name[:2]) in UNIT}
_PICK = random.Random(23)
GOLD, OTHER = (1 + math.sqrt(5)) / 2, (1 - math.sqrt(5)) / 2


# --- plain eigenvalues ----------------------------------------------------------

def flat(m: Grid) -> Grid:
    return Grid(zip(*m))


def less(m: Grid, number) -> Grid:
    """The matrix without this number on its diagonal."""
    return Grid(tuple(v - number * (i == j) for j, v in enumerate(r)) for i, r in enumerate(m))


def is_own(m: Grid, number, v: tuple) -> bool:
    """Whether the matrix only stretches this vector, by this number."""
    return any(v) and is_near(use(m, v), mix((number,), v))


def has(m: Grid, *numbers) -> bool:
    """Whether these are eigenvalues: the matrix without them loses a direction."""
    return all(is_near(factor(less(m, x)), 0) for x in numbers)


def trace(m: Grid):
    return sum(m[k][k] for k in range(len(m)))


def both(m: Grid) -> tuple:
    """The two eigenvalues of a 2 by 2 matrix, the larger one first. They can be complex."""
    half, under = trace(m) / 2, (trace(m) / 2) ** 2 - factor(m)
    root = math.sqrt(under) if under >= 0 else math.sqrt(-under) * 1j
    return half + root, half - root


def after(m: Grid, v: tuple, steps: int) -> tuple:
    for _ in range(steps):
        v = use(m, v)
    return v


def diagonal(*values) -> Grid:
    return Grid(tuple(v if i == j else 0 for j in range(len(values))) for i, v in enumerate(values))


def rebuilt(p: Grid, *values) -> Grid:
    return chain(p, diagonal(*values), undone(p))


def unit(*v) -> tuple:
    return tuple(x / math.hypot(*v) for x in v)


def shares(*links) -> Grid:
    """The matrix of a small web. Each entry names the pages that one page links to."""
    return columns(*(tuple(F(k in to, len(to)) for k in range(len(links))) for to in links))


def covariance(*points) -> Grid:
    middle = [F(sum(c), len(points)) for c in zip(*points)]
    moved = grid(*(tuple(x - m for x, m in zip(p, middle)) for p in points))
    return Grid(tuple(v / (len(points) - 1) for v in r) for r in chain(flat(moved), moved))


# --- what the letters of each lesson stand for ----------------------------------

TWINS = grid((2, 1), (1, 2))
FIRST = grid((4, 1), (2, 3))
SPLIT = grid((1, 1), (-2, 4))
SNAILS = grid((0, 2), (1, 1))
BIKES = grid((F(9, 10), F(1, 5)), (F(1, 10), F(4, 5)))
WEB = shares((1, 2), (2,), (0,))
TILTED = grid((6, 2), (2, 3))
BOWL = grid((5, 2), (2, 2))
ROOMS = grid((-2, 1), (1, -2))
SPRINGS = grid((2, -1), (-1, 2))
SHEARED = grid((3, 0), (4, 5))
SMALL = grid((2, 2), (-1, 1))
LINES = {"u>": unit(2, 1), "v>": unit(1, -2)}
STUDENTS = ((1, 1), (2, 3), (3, 2), (4, 4))
Q = columns(unit(2, 1), unit(-1, 2))
#: Names of one letter for the Greek ones, so that texmath can read them.
GREEK = {r"\lambda": "l", r"\mu": "m", r"\sigma": "s", r"\varphi": "f", r"\psi": "h", r"\omega": "w"}

#: An equation has to be true in one of the worlds of its lesson.
WORLDS = {
    64: [{"A": TWINS, "v>": (1, 1), "l": 3}, {"A": TWINS, "l": 0, "z>": (0, 0)}, {"A": FIRST}],
    65: [{"A": FIRST, "I": one(), "l": 5, "v>": (1, 1), "z>": (0, 0)}, {"A": FIRST, "l": 0.7}, {"l": 5}, {"l": 2}, {"x": 1, "y": 1}, {"x": 1, "y": -2}, {"A": FIRST, "v>": (1, -2), "l": 2}],
    66: [{"A": SPLIT, "P": grid((1, 1), (1, 2)), "D": diagonal(2, 3)}, {"S": grid((1, 1), (0, 1))}],
    67: [{"A": SPLIT, "P": grid((1, 1), (1, 2)), "D": diagonal(2, 3), "n": 5}, {"M": SNAILS, "x": 1, "y": 1}],
    68: [{"l": GOLD, "f": GOLD, "h": OTHER}, {"n": 6, "Fn": 8, "f": GOLD, "h": OTHER}, {"F10": 55}, {"l": 2}, {"a0": 0, "a1": 1}, {"p": F(1, 3), "q": F(-1, 3), "n": 5, "an": 11}, {"n": 6, "an": 21}, {"p": F(1, 3), "q": F(-1, 3)}, {"l": 1},
         {"a2": 11, "an": 5, "a0": 3, "b": 1, "c": 2, "l": 2}, {"a2": 7, "an": 5, "a0": 3, "p": 1, "q": 2, "n": 2}],
    69: [{"M": BIKES, "I": one(), "s>": (20, 10)}, {}],
    70: [{"M": WEB, "n": 3, "G": Grid(tuple(F(17, 20) * v + F(1, 20) for v in r) for r in WEB)}],
    71: [{"l": 1j}, {"l": 0.7, "R": grid((0, -1), (1, 0)), "I": one()}, {"R": grid((0, -1), (1, 0)), "A": grid((1, -1), (1, 1))}, {"a": 3, "b": 4, "r": 5}],
    72: [{"S": TILTED, "Q": columns(unit(2, 1), unit(1, -2)), "D": diagonal(7, 2), **LINES}, {"S": TILTED, "l": 7, "m": 2, **LINES}, {"a": 1.3, "b": -0.4, "d": 2.1}],
    73: [{"q": 18, "x": 2, "y": -1 - math.sqrt(6)}, {"q": 5 * 1.44 + 4 * 1.2 * 0.7 + 2 * 0.49, "x": 1.2, "y": 0.7, "S": BOWL, "x>": (1.2, 0.7), "u": dot((1.2, 0.7), unit(2, 1)), "v": dot((1.2, 0.7), unit(1, -2))}, {"u": 1, "v": 0},
         {"x": 2 / math.sqrt(5), "y": 1 / math.sqrt(5)}, {"A": SHEARED, "x>": (0.3, -2)}],
    74: [{"A": ROOMS, "l": -1, "v>": (1, 1)}, {"x": 7, "y": 3, "x'": -11, "y'": 1}, {"t": 0, "x": 10, "y": 0}, {"x'": 6, "a": 2, "x": 3}, {"c": 3, "a": 2, "t": 0.5, "x": 3 * math.e},
         {"l": -3, "t": 0.2, "v>": (1, -1), "x>": mix((math.exp(-0.6),), (1, -1))}, {"l": 2 + 3j, "a": 2, "b": 3, "i": 1j}],
    75: [{"K": SPRINGS, "l": 3, "w": math.sqrt(3)}, {"x": 7, "y": 3, "x''": -11, "y''": 1}, {"w": 1}, {"x''": -18, "w": 3, "x": 2}, {"x": math.cos(0.6), "w": 3, "t": 0.2}],
    76: [{"A": FIRST, "Q": Q, "R": chain(flat(Q), FIRST), "A1": chain(flat(Q), FIRST, Q)}],
    77: [{"A": SHEARED, "v1>": unit(1, 1), "v2>": unit(1, -1), "u1>": unit(1, 3), "u2>": unit(3, -1), "s1": math.sqrt(45), "s2": math.sqrt(5), "I": one(), "V": columns(unit(1, 1), unit(1, -1)),
          "U": columns(unit(1, 3), unit(3, -1)), "S": diagonal(math.sqrt(45), math.sqrt(5))}],
    78: [{"A": SHEARED, "v1>": unit(1, 1), "v2>": unit(1, -1), "u1>": unit(1, 3), "u2>": unit(3, -1), "s1": math.sqrt(45), "s2": math.sqrt(5), "V": columns(unit(1, 1), unit(1, -1)),
          "U": columns(unit(1, 3), unit(3, -1)), "S": diagonal(math.sqrt(45), math.sqrt(5))}],
    79: [{"n": 4, "X": grid(*((a - 2.5, b - 2.5) for a, b in STUDENTS)), "C": covariance(*STUDENTS)}, {"A": FIRST, "I": one(), "l": 5}, {"A": SHEARED, "V": columns(unit(1, 1), unit(1, -1)), "U": columns(unit(1, 3), unit(3, -1)), "S": diagonal(math.sqrt(45), math.sqrt(5))}],
}
#: Two motions of a whole vector. They're checked below.
BY_HAND = {r"\vec{x}\,' = A\vec{x}", r"\vec{x}\,'' = -K\vec{x}"}


def text_of(lesson: int) -> str:
    text = before_practice(LESSONS[lesson]).replace(r"\vec{0}", r"\vec{z}")
    for greek, letter in GREEK.items():
        text = re.sub(re.escape(greek) + r"(?![a-z])", letter, text)
    text = text.replace("a_{n+1}", "a_2").replace("a_{n-1}", "a_0")
    return re.sub(r"\\vec\{(\w)\}_(\w)", r"\\vec{\1_\2}", text)


def plain(v):
    """A row times a column is a number."""
    return v[0][0] if isinstance(v, Grid) and len(v) == len(v[0]) == 1 else v


def is_close(tex: str, world: dict) -> bool:
    """Whether everything before the sign is equal, and what's behind it is right in the last digit that is shown."""
    exact, said = tex.split(r"\approx")
    *_, found = sides = [value(s, world) for s in exact.split("=")]
    room = 0.51 * 10 ** -max(len(m) for m in re.findall(r"\.(\d+)", said))
    return all(is_near(a, b) for a, b in itertools.pairwise(sides)) and is_near(found, value(said, world), room)


def check_equation(tex: str, lesson: int) -> bool:
    if tex in BY_HAND or "=" not in tex and r"\approx" not in tex:
        return False
    if r"\approx" not in tex and "bmatrix}x" not in tex and "^T" not in tex:
        return is_checked(tex, WORLDS[lesson])
    if "ldots" in tex:
        return False
    found = []
    for world in WORLDS[lesson]:
        try:
            found.append(is_close(tex, world) if r"\approx" in tex else all(is_near(plain(a), plain(b)) for a, b in itertools.pairwise(value(s, world) for s in tex.split("="))))
        except KeyError:  # this world doesn't know all the letters
            continue
    assert any(found), tex
    return True


@pytest.mark.parametrize("lesson", UNIT)
def test_every_equation_is_true(lesson):
    assert sum(check_equation(tex, lesson) for tex in formulas(text_of(lesson))) >= 3


# --- the text beside the equations ----------------------------------------------

def test_the_directions_in_the_text():
    assert is_own(TWINS, 3, (1, 1)) and is_own(TWINS, 1, (1, -1)) and is_own(FIRST, 5, (1, 1)) and is_own(FIRST, 2, (1, -2))
    assert is_own(SPLIT, 2, (1, 1)) and is_own(SPLIT, 3, (1, 2)) and is_own(TILTED, 7, (2, 1)) and is_own(TILTED, 2, (1, -2)) and is_own(BOWL, 6, (2, 1)) and is_own(BOWL, 1, (1, -2))
    assert rank(*less(grid((1, 1), (0, 1)), 1)) == 1 and both(grid((1, 1), (0, 1))) == (1, 1)
    assert is_own(grid((0, 1), (1, 1)), GOLD, (1, GOLD)) and is_own(ROOMS, -1, (1, 1)) and is_own(ROOMS, -3, (1, -1)) and is_own(SPRINGS, 1, (1, 1)) and is_own(SPRINGS, 3, (1, -1))
    squares = chain(flat(SHEARED), SHEARED)
    assert is_own(squares, 45, (1, 1)) and is_own(squares, 5, (1, -1)) and use(SHEARED, (1, 1)) == (3, 9) and use(SHEARED, (1, -1)) == (3, -1)
    lazy = both(chain(flat(grid((1, 1), (0, 1))), grid((1, 1), (0, 1))))
    assert [round(math.sqrt(x), 2) for x in lazy] == [1.62, 0.62]


def test_steps_in_the_text():
    assert both(SNAILS) == (2, -1) and [after(SNAILS, (0, 3), k) for k in range(5)] == [(0, 3), (6, 3), (6, 9), (18, 15), (30, 33)] and after(SNAILS, (0, 3), 10) == (2046, 2049)
    assert [tuple(map(float, after(BIKES, (30, 0), k))) for k in range(4)] == [(30, 0), (27, 3), (24.9, 5.1), (23.43, 6.57)] and has(BIKES, 1, F(7, 10))
    clock = grid((0, 1), (1, 0))
    assert after(clock, (1, 0), 2) == (1, 0) and has(clock, 1, -1)
    ways = [after(grid((0, 1), (2, 1)), (0, 1), k)[0] for k in range(8)]
    assert ways == [0, 1, 1, 3, 5, 11, 21, 43] == [F(2 ** k - (-1) ** k, 3) for k in range(8)]
    fibonacci = [after(grid((0, 1), (1, 1)), (0, 1), k)[0] for k in range(13)]
    assert fibonacci[:11] == [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55] and all(round(GOLD ** k / math.sqrt(5)) == v for k, v in enumerate(fibonacci))
    v, rows = (1, 0), []
    for _ in range(4):
        w = use(FIRST, v)
        v = tuple(x / max(w) for x in w)
        rows.append((round(float(v[1]), 3), round(float(max(w)), 3)))
    assert rows == [(0.5, 4), (0.778, 4.5), (0.907, 4.778), (0.962, 4.907)]


def test_the_small_web():
    assert use(WEB, (F(2, 5), F(1, 5), F(2, 5))) == (F(2, 5), F(1, 5), F(2, 5)) and all(sum(c) == 1 for c in zip(*WEB))
    jumps = WORLDS[70][0]["G"]
    assert all(sum(c) == 1 for c in zip(*jumps)) and 0.85 ** 50 < 0.0003 < 0.85 ** 49


def test_turns_in_the_text():
    a = grid((1, -1), (1, 1))
    assert is_near(a.power(8), diagonal(16, 16)) and all(is_near(x, y) for x, y in zip(both(a), (1 + 1j, 1 - 1j)))


def test_forms_in_the_text():
    for _ in range(50):
        x, y = _PICK.uniform(-3, 3), _PICK.uniform(-3, 3)
        u, v = dot((x, y), unit(2, 1)), dot((x, y), unit(1, -2))
        q = 5 * x * x + 4 * x * y + 2 * y * y
        assert is_near(q, 6 * u * u + v * v) and v * v + u * u - 1e-9 <= q <= 6 * (u * u + v * v) + 1e-9
    assert 1 + 4 * -1 + 1 == -2


def slope(f, t: float, h: float = 1e-4) -> float:
    return (f(t + h) - f(t - h)) / (2 * h)


def bend(f, t: float, h: float = 1e-3) -> float:
    return (f(t + h) - 2 * f(t) + f(t - h)) / (h * h)


def test_motions_in_the_text():
    x, y = (lambda t, s=s: 5 * math.exp(-t) + s * 5 * math.exp(-3 * t) for s in (1, -1))
    assert (x(0), y(0)) == (10, 0)
    for t in (0.1, 0.8, 2):
        assert is_near((slope(x, t), slope(y, t)), use(ROOMS, (x(t), y(t))), 1e-6)
    first, second = (lambda t, s=s: math.cos(t) + s * math.cos(math.sqrt(3) * t) for s in (1, -1))
    for t in (0.1, 0.8, 2):
        assert is_near((bend(first, t), bend(second, t)), mix((-1,), use(SPRINGS, (first(t), second(t)))), 1e-5)


def test_the_best_small_picture():
    kept, lost = grid((1.5, 1.5), (4.5, 4.5)), grid((1.5, -1.5), (-0.5, 0.5))
    assert is_near(kept, chain(SHEARED, columns(unit(1, 1)), flat(columns(unit(1, 1))))) and sum(v * v for r in lost for v in r) == 5

    def gaps(angle: float) -> float:
        u = (math.cos(angle), math.sin(angle))
        return sum(dot(c, c) - dot(c, u) ** 2 for c in zip(*SHEARED))
    best = min(range(1800), key=lambda k: gaps(k / 1800 * math.pi))
    assert abs(math.tan(best / 1800 * math.pi) - 3) < 0.02 and is_near(gaps(math.atan(3)), 5)


# --- the practice problems ------------------------------------------------------

WAVES = grid((1, -2), (1, -1))
SECOND = shares((1,), (0, 2), (0,))
#: The answer to every problem, worked out in plain Python. True and False are Yes and No.
PRACTICE = {
    64: [use(FIRST, (1, 1)), use(FIRST, (1, 1))[0], is_own(FIRST, use(FIRST, (1, 0))[0], (1, 0)), F(use(FIRST, (3, 3))[0], 3), use(grid((1, 0), (0, -1)), (0, 1))[1], 1, 0, 3 ** 2, F(-1, 2)],
    65: [lambda x: (1 - x) * (2 - x) - 6, both(grid((1, 2), (3, 2)))[0], both(grid((1, 2), (3, 2)))[1], (2, 3), (1, -1), next(x for x in range(99, 0, -1) if x * (9 - x) == 20), trace(TILTED) - 7, max(2, 3, 8), 0],
    66: [3, undone(grid((1, 1), (1, -1))), rebuilt(grid((1, 1), (1, -1)), 5, 3), use(undone(grid((1, 1), (1, -1))), (6, 2)), use(rebuilt(grid((1, 1), (1, -1)), 5, 3), (6, 2)), True, rank(*less(grid((3, 1), (0, 3)), 3)) == 0, diagonal(7, 7), 2 * 3 * 4],
    67: [use(SNAILS, (6, 9)), sum(after(SNAILS, (0, 3), 5)), after(SNAILS, (5, 5), 4)[0], 1, after(FIRST, (1, 1), 3), F(1, 5), after(FIRST, (3, 0), 2), "It dies out", 2],
    68: [use(grid((0, 1), (1, 1)), (13, 21)), 1, -1, round(GOLD ** 2, 3), round(GOLD ** 12 / math.sqrt(5)), after(grid((0, 1), (-2, 3)), (0, 1), 3)[0], both(grid((0, 1), (-2, 3)))[0], lambda n: 2 ** n - 1, both(grid((0, 1), (6, 1)))[0]],
    69: [use(BIKES, (0, 30)), use(BIKES, (20, 10)), round(float(after(BIKES, (30, 0), 3)[0]), 2), F(3, 2) - 1, (F(2, 5), F(3, 5)), F(2, 3), 1 - F(1, 2) - F(1, 5), (1, 0), "The one with 0"],
    70: [F(1, 4), after(WEB, (1, 0, 0), 1), after(WEB, (1, 0, 0), 2), tuple(r[1] for r in SECOND), (F(2, 5), F(2, 5), F(1, 5)), "C", 0.15 / 100, 0, next(n for n in range(99) if 0.85 ** n < 0.01)],
    71: [both(grid((2, -3), (3, 2)))[0], math.hypot(3, 4), both(grid((0, 1), (-5, 2)))[0], math.hypot(0.6, 0.8), 4 - 1j, chain(WAVES, WAVES), next(n for n in range(1, 99) if WAVES.power(n) == one()), "In", True],
    72: [4, (1, -2), trace(grid((3, 2), (2, 0))) - 4, isinstance(both(grid((5, 7), (7, 1)))[0], complex), True, 0, rebuilt(grid((1, 1), (1, -1)), 6, 2), (1, -1, 0), "The identity"],
    73: [grid((1, 3), (3, 2)), factor(grid((1, 3), (3, 2))), "A saddle", both(TWINS)[0], both(TWINS)[1], 1, both(BOWL)[0], next(k for k in range(1, 99) if 4 == F(k, 2) ** 2), "A maximum"],
    74: [lambda t: 4 * math.exp(-3 * t), lambda t: 4 * math.exp(-t), lambda t: 4 * math.exp(-3 * t), use(undone(grid((1, 1), (1, -1))), (6, 2)), lambda t: 4 * math.exp(-t) + 2 * math.exp(-3 * t), False, "A spiral into zero", grid((0, 1), (-2, -3)), both(grid((0, 1), (-2, -3)))[0]],
    75: [use(SPRINGS, (1, -1)), 2, 2 * math.pi / 3, lambda t: math.cos(t) + math.cos(math.sqrt(3) * t), both(grid((5, -2), (-2, 5)))[1], (1, 1), both(grid((5, -2), (-2, 5)))[0], F(1, 2), round(math.sqrt(40), 1)],
    76: [use(TWINS, (1, 0)), (1, F(1, 2)), use(TWINS, (1, F(1, 2))), max(use(TWINS, (1, F(1, 2)))), both(TWINS)[0], F(9, 10), F(1, 2), max((5, 2), key=lambda x: abs(x - 6)), False],
    77: [chain(flat(SMALL), SMALL), both(chain(flat(SMALL), SMALL))[0], math.sqrt(8), math.sqrt(both(chain(flat(SMALL), SMALL))[1]), use(SMALL, (1, 1)), 2, 2, 1, F(100) / F(1, 2)],
    78: [chain(SMALL, columns(unit(1, 1)), flat(columns(unit(1, 1)))), 2, 80, 10 ** 2 + 5 ** 2 + 1, 1, round(100 * 100 / 126, 1), Grid(tuple(a * b for b in (3, 4)) for a in (1, 2)), 20 * (600 + 400 + 1), 0],
    79: [(2, 2), covariance((0, 1), (2, 3), (4, 2))[0][0], covariance((0, 1), (2, 3), (4, 2))[0][1], (2, 1), both(BOWL)[0], round(600 / 7, 1), 95, 0, 3000],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_practice_answer_is_right(lesson):
    check_practice(LESSONS[lesson], PRACTICE[lesson])


def test_answers_that_are_directions():
    assert is_own(grid((1, 2), (3, 2)), 4, (2, 3)) and is_own(grid((1, 2), (3, 2)), -1, (1, -1)) and is_own(grid((3, 2), (2, 0)), 4, (2, 1)) and is_own(grid((3, 2), (2, 0)), -1, (1, -2))
    assert is_own(grid((F(7, 10), F(1, 5)), (F(3, 10), F(4, 5))), 1, PRACTICE[69][4]) and is_own(grid((F(4, 5), F(2, 5)), (F(1, 5), F(3, 5))), 1, (2, 1)) and is_own(SECOND, 1, PRACTICE[70][4])
    assert is_own(grid((1, F(1, 10)), (0, F(9, 10))), 1, (1, 0)) and is_own(grid((5, -2), (-2, 5)), 3, (1, 1)) and is_own(BOWL, 6, (2, 1))
    assert not any(dot((1, -1, 0), v) for v in [(1, 1, 0), (0, 0, 1)]) and has(FIRST, 5, 2)


def test_every_line_for_the_math_tools_works():
    """The steps of a lesson and the tools find the same, and the link opens the line that is shown."""
    found = {}
    for lesson, path in LESSONS.items():
        for shown, link in re.findall(r"`([^`\n]+)` \(\[try it\]\(/math#([^)]+)\)\)", path.read_text(encoding="utf-8")):
            assert unquote(link) == shown
            found.setdefault(lesson, []).append(run(shown).text)
    assert found == {
        64: ["[1, 3]"],
        65: ["x^2 - 7x + 10", "[2, 5]"],
        66: ["[[1, 1], [1, 2]], [[2, 0], [0, 3]]"],
        67: ["[[2(-1)^n/3 + 2^n/3, 2*2^n/3 - 2(-1)^n/3], [2^n/3 - (-1)^n/3, (-1)^n/3 + 2*2^n/3]]"],
        68: ["[[2(-1)^n/3 + 2^n/3, 2^n/3 - (-1)^n/3], [2*2^n/3 - 2(-1)^n/3, (-1)^n/3 + 2*2^n/3]]", "[0, 1, 1, 2, 3, 5, 8, 13, 21, 34]"],
        69: ["[2/3, 1/3]"],
        70: ["[2/5, 1/5, 2/5]"],
        71: ["none"],
        72: ["[[sqrt(5)/5, 2sqrt(5)/5], [-2sqrt(5)/5, sqrt(5)/5]], [[2, 0], [0, 7]]"],
        73: ["[[5, 2], [2, 2]]"],
        74: ["[5/e^t + 5/e^(3t), 5/e^t - 5/e^(3t)]"],
        75: ["[1, 3]"],
        76: ["4.999606836"],
        77: ["[[sqrt(10)/10, 3sqrt(10)/10], [3sqrt(10)/10, -sqrt(10)/10]], [[3sqrt(5), 0], [0, sqrt(5)]], [[sqrt(2)/2, sqrt(2)/2], [sqrt(2)/2, -sqrt(2)/2]]"],
        78: ["[[3/2, 3/2], [9/2, 9/2]]"],
        79: ["[[sqrt(2)/2, sqrt(2)/2], [sqrt(2)/2, -sqrt(2)/2]]"],
    }


def test_the_graphs_can_be_drawn():
    blocks = {n: re.findall(r"^```graph\n(.*?)^```", p.read_text(encoding="utf-8"), flags=re.S | re.M) for n, p in LESSONS.items()}
    assert [n for n, b in blocks.items() for _ in b] == [*UNIT]
    for b in itertools.chain(*blocks.values()):
        parse_graph(b)


def test_the_checks_can_fail():
    for lesson, tex in [(64, r"A\vec{v} = 2\vec{v}"), (66, "A = PD"), (72, "S = QD"), (73, "q = 6u^2 + 2v^2"), (68, r"f = \frac{1 + \sqrt{5}}{2} \approx 1.628"), (77, "A = UV^T")]:
        with pytest.raises(AssertionError):
            check_equation(tex, lesson)
