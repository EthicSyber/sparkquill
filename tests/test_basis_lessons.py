"""The lessons about spaces and bases are right: every equation, matrix and answer is worked out again.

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

from .test_machine_lessons import chain, columns, factor, grid, one, solves, undone, use
from .test_math_lessons import BLOCK, LINEAR_ALGEBRA
from .test_span_lessons import before_practice, check_practice, dot, formulas, free, is_checked, mix, rank, reaches, reduced, solved
from .texmath import Grid, is_near, value

UNIT = range(32, 48)
LESSONS = {int(p.name[:2]): p for p in LINEAR_ALGEBRA if int(p.name[:2]) in UNIT}
_PICK = random.Random(13)


def lost(m) -> list[tuple]:
    """A basis of the nullspace: one free letter is 1, and the others are 0."""
    done, pivots = reduced(m)
    wide = len(m[0])
    out = []
    for k in set(range(wide)) - set(pivots):
        v = [F(int(j == k)) for j in range(wide)]
        for row, p in zip(done, pivots):
            v[p] = -row[k]
        out.append(tuple(v))
    return out


def poly(*numbers):
    """The polynomial with these coordinates in 1, x, x^2 and so on."""
    return lambda x: sum(c * x ** k for k, c in enumerate(numbers))


def through(*points) -> tuple:
    return solves(grid(*(tuple(F(x) ** k for k in range(len(points))) for x, _ in points)), tuple(y for _, y in points))


def in_basis(m: Grid, *basis) -> Grid:
    p = columns(*basis)
    return chain(undone(p), m, p)


def rows_of(m) -> int:
    return rank(*m)


# --- what the letters of each lesson stand for ----------------------------------

def _some(rows: int = 2, wide: int = 2) -> Grid:
    return grid(*(tuple(_PICK.uniform(-3, 3) for _ in range(wide)) for _ in range(rows)))


LOSES = grid((1, 2, 1, 4), (1, 2, 2, 7))
ROOMS = grid((1, 2, 0), (2, 4, 1), (3, 6, 1))
STRETCHES = grid((4, 1), (2, 3))
AT_THE_MIRROR = grid((F(3, 5), F(4, 5)), (F(4, 5), F(-3, 5)))
SLOPE = grid((0, 1, 0, 0), (0, 0, 2, 0), (0, 0, 0, 3), (0, 0, 0, 0))
AREA = grid((0, 0, 0), (1, 0, 0), (0, F(1, 2), 0), (0, 0, F(1, 3)))
CHECKS = grid((0, 0, 0, 1, 1, 1, 1), (0, 1, 1, 0, 0, 1, 1), (1, 0, 1, 0, 1, 0, 1))
_A = _some(3, 4)
_LOST = lost([list(map(F, r)) for r in LOSES])
ANY = {"a": 1.5, "b": -2.25, "c": 0.75, "x": 0.3, "p": lambda x: 0}
ZEROS = {"A": LOSES, "x>": _LOST[0], "u>": mix((1, 1), (1, 2, 3, 4), _LOST[1]), "v>": (1, 2, 3, 4), "p>": (1, 1, 1, 1), "b>": use(LOSES, (1, 1, 1, 1)), "z>": (0, 0)}

#: An equation has to be true in one of the worlds of its lesson.
WORLDS = {
    32: [{**ANY, "ca": ANY["c"] * ANY["a"]}, {"A": _A, "u>": (1, 2, -1, 3), "v>": (0.5, 0, 2, 1)}, {"A": LOSES, "x>": _LOST[0], "b>": (0, 0), "z>": (0, 0)}, {"x": 1, "y": 2}, {"x": 1, "y": 3}, {"x": 1, "y": 2, "z": -3}],
    33: [{**ZEROS, "x1": -2, "x2": 1, "x3": 0, "x4": 0}, {"A": grid((0.3, 0.6, 0.1))}, {"x1": -1, "x2": 0, "x3": -3, "x4": 1}],
    34: [{"A": ROOMS, "x>": (1, 2, 3), "b>": use(ROOMS, (1, 2, 3))}, {"x": 4, "y": -1, "z": 3}],
    35: [{"u>": (1, 2), "v>": (3, 1), "c": 5 - F(1)}, {"x": -5, "y": 2, "z": 3}, {"y": 1, "z": 0}, {"y": 0, "z": 1}],
    36: [ANY, {"x": 1, "y": 2, "z": -3}],
    37: [{}],
    38: [{"A": ROOMS, "x>": (-2, 1, 0), "z>": (0, 0, 0)}, {"A": ROOMS, "x>": (1, 0, 0), "b>": (1, 2, 3)}, {"x": 4, "y": -1, "z": 3}],
    39: [{"u>": (2, 1), "v>": (-1, 2)}, {"a": 3, "b": 2}],
    40: [{}],
    41: [{"A": AT_THE_MIRROR, "B": grid((1, 0), (0, -1)), "P": columns((2, 1), (-1, 2))}, {"A": STRETCHES, "B": grid((5, 0), (0, 2)), "P": columns((1, 1), (1, -2))}],
    42: [ANY, {"x": 1}, {"x": 0, "b": 0}, {"x": math.pi / 2, "a": 0}, {"a": 1, "b": 2, "c": -3}, {"p": poly(1, 2, -3)}],
    43: [{"D": SLOPE, "J": AREA, "C": 0}],
    44: [{"a": 1, "b": -1, "c": 2, "x": 0.7, "p": poly(1, -1, 2)}, {"r": 1.5, "s": -2, "t": 4}, {"x": 0}],
    45: [{"m": 5, "s": 15, "a": 3, "b": 1}],
    46: [{"H": CHECKS, "c>": lost(CHECKS)[0], "e>": (0, 0, 0, 0, 0, 1, 0), "z>": (0, 0, 0)}],
    47: [{"r": 3, "m": 7, "n": 11}, {"A": ROOMS, "C": grid((1, 0), (2, 1), (3, 1)), "R": grid((1, 2, 0), (0, 0, 1))}],
}
#: The rules of calculus are checked with the matrix of the derivative. The next one is the wrong equation that would follow from two ways.
BY_HAND = {r"(f + g)' = f' + g'", r"(cf)' = c \cdot f'", "f' = g", r"2\vec{u} + 5\vec{v} = 3\vec{u} + c\vec{v}"}


def text_of(lesson: int) -> str:
    return before_practice(LESSONS[lesson])


@pytest.mark.parametrize("lesson", UNIT)
def test_every_equation_is_true(lesson):
    text = text_of(lesson).replace(r"\vec{0}", r"\vec{z}")
    assert sum(is_checked(tex, WORLDS[lesson]) for tex in formulas(text) if tex not in BY_HAND) >= 1


def tables_of(lesson: int) -> list[Grid]:
    """The matrices that stand alone in a block."""
    return [value(b) for b in map(str.strip, BLOCK.findall(text_of(lesson))) if re.fullmatch(r"\\begin\{bmatrix\}((?!bmatrix)[^a-z]|\\mid)*\\end\{bmatrix\}", b)]


def test_the_moves_lead_to_the_tables():
    tables = {n: tables_of(n) for n in (33, 34, 35, 38, 42)}
    before, after = tables[33]
    assert before == LOSES and grid(*reduced(before)[0]) == after
    assert {(-2, 1, 0, 0), (-1, 0, -3, 1)} == set(lost(LOSES))
    assert tables[34] == [grid(*reduced(ROOMS)[0])] == tables[38]
    before, after = tables[35]
    assert before == columns((1, 1, 0), (0, 1, 1), (1, 2, 1), (1, 0, -1)) and grid(*reduced(before)[0]) == after
    assert reduced(tables[42][0])[1] == [0, 1]


def test_the_four_rooms():
    assert lost(ROOMS) == [(-2, 1, 0)] and [tuple(map(int, v)) for v in lost(columns(*ROOMS))] == [(-1, -1, 1)]
    for v in zip(*ROOMS):
        assert v[2] == v[0] + v[1]
    assert not reaches((1, 1, 5), *zip(*ROOMS)) and reaches((1, 1, 2), *zip(*ROOMS))


def test_bases_in_the_text():
    assert free((1, 1, 0), (0, 1, 1), (1, 0, 0)) and free((1, 2, 3), (0, 1, 4), (0, 0, 5))
    assert mix((1, -1), (1, 1, 0), (0, 1, 1)) == (1, 0, -1)


def lines(n: int) -> list[list[int]]:
    """The places in each row, column and diagonal of a square."""
    return [*([n * r + c for c in range(n)] for r in range(n)), *([n * r + c for r in range(n)] for c in range(n)), [(n + 1) * k for k in range(n)], [(n - 1) * (k + 1) for k in range(n)]]


def test_magic_squares_have_three_directions():
    def equal(n: int) -> Grid:
        first, *others = lines(n)
        return grid(*(tuple((k in line) - (k in first) for k in range(n * n)) for line in others))

    assert (len(equal(3)), rows_of(equal(3)), len(lost(equal(3))), len(lost(equal(4)))) == (7, 6, 3, 8)
    turtle, form, basis = BLOCK.findall(text_of(45))[0], BLOCK.findall(text_of(45))[2], BLOCK.findall(text_of(45))[3]
    parts = [value(t) for t in basis.split(r"\quad") for t in [t.strip().removesuffix(",")]]
    for weights in [(5, 3, 1), (2, -7, 4)]:
        square = value(form, dict(zip("mab", weights)))
        flat = [x for row in square for x in row]
        assert {sum(flat[k] for k in line) for line in lines(3)} == {3 * weights[0]}
        assert tuple(flat) == mix(weights, *(tuple(x for r in p for x in r) for p in parts))
    assert value(turtle) == value(form, {"m": 5, "a": 3, "b": 1})


def healed(word: str) -> tuple[int, str]:
    """The place that is wrong, or 0, and the word with this digit turned around."""
    place = int("".join(str(dot(row, tuple(map(int, word))) % 2) for row in CHECKS), 2)
    return place, "".join(str(1 - int(d)) if k + 1 == place else d for k, d in enumerate(word))


def coded(message: str) -> str:
    (out,) = (w for w in map("".join, itertools.product("01", repeat=7)) if healed(w)[0] == 0 and w[2] + w[4:] == message)
    return out


def test_the_code_heals_one_mistake():
    words = [coded("".join(m)) for m in itertools.product("01", repeat=4)]
    assert len(set(words)) == 16
    for w in words:
        for k in range(7):
            assert healed(w[:k] + str(1 - int(w[k])) + w[k + 1:]) == (k + 1, w)
    text = text_of(46)
    assert coded("1011") == re.search(r"The code word is \*\*(\d+)\*\*", text)[1]
    arrived = re.search(r"What arrives is (\d+)", text)[1]
    assert healed(arrived) == (6, coded("1011"))
    for places, ones, rest in re.findall(r"^\| ([\d, ]+) \| (\d) \| (\d) \|$", text, flags=re.M):
        count = sum(int(arrived[int(p) - 1]) for p in places.split(", "))
        assert (count, count % 2) == (int(ones), int(rest))


def slope(numbers: tuple) -> tuple:
    return tuple(k * c for k, c in enumerate(numbers))[1:] + (0,)


def test_the_derivative_is_linear():
    f, g = (5, 4, -1, 2), (1, 0, 3, -7)
    assert use(SLOPE, f) == slope(f) and slope(mix((1, 3), f, g)) == mix((1, 3), slope(f), slope(g))
    assert SLOPE == columns(*map(slope, one(4))) and chain(SLOPE, AREA) == grid((1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, 0))
    assert chain(SLOPE, SLOPE, SLOPE, SLOPE) == grid(*[(0,) * 4] * 4)
    (turned,) = tables_of(43)
    for x in (0.3, 2):
        assert is_near(mix(use(turned, (3, 5)), (math.cos(x),), (math.sin(x),))[0], -3 * math.sin(x) + 5 * math.cos(x))


def test_the_lagrange_polynomials_are_made_for_the_places():
    parts = BLOCK.findall(text_of(44))[3].split(r"\quad")
    for k, part in enumerate(parts):
        assert [value(part.strip().removesuffix(","), {"x": x}) for x in range(3)] == [int(j == k) for j in range(3)]


# --- practice -------------------------------------------------------------------

def bits(m: str) -> tuple:
    return tuple(map(int, m))


MIDDLE_AND_SIDE = [(1, 1), (1, -1)]
BEN = [(2, 1), (1, 1)]
NEAR_ONE = [(1, 0, 0), (-1, 1, 0), (1, -2, 1)]
MILD = grid((2, 1), (1, 2))
TALL = grid((1, 0), (0, 1), (2, 3))
#: The answer to every problem, worked out in plain Python. True and False are Yes and No.
PRACTICE = {
    32: [True, False, True, False, True, False, -2 - 5, mix(solved((3, 5), (1, 2), (0, 1)), (1, 2, 0), (0, 1, 1))[2], reaches((7, -3), (1, 0), (1, 1))],
    33: [*(lost(m)[0] for m in [((1, 3),), ((1, 0, 2), (0, 1, -5)), ((1, 1, 3), (1, 2, 5)), ((2, 4), (3, 6))]), len(lost(((1, 2, 3), (0, 0, 0)))), bool(lost(((1, 2), (3, 4)))), (4, 1), mix((1, 2), (3, 1, 1), (1, -1, 2)),
         solves(grid((0.1,)), (-0.3,))[0]],
    34: [2, 3, rank((1, 2), (1, 3)) == 2, reaches((100, -7), (1, 2), (3, 6), (1, 3)), use(TALL, (4, 1))[2], reaches((1, 1, 6), *zip(*TALL)), use(TALL, (5, -2)), 6 - 3, 3],
    35: [free((1, 2), (3, 5)), free((1, 2), (2, 4)), free((1, 0), (0, 1), (1, 1)), False, free((1, 0, 0), (1, 1, 0), (1, 1, 1)), rank((1, 2, 3), (2, 4, 6), (1, 0, 1)), 2, solved((3, 4, 11), (1, 0, 1), (0, 1, 2)), F(6 * 2, 3)],
    36: [7, 1, len(lost(((1, 1, 1),))), 2 * 3, 3 + 3, rank((1, 1, 1), (2, 2, 2), (0, 1, 5)), len(lost(((1, 0, 0, 1),))), False, True],
    37: [9 - 6, 7 - 4, 4, 5 - 5, 5, rank((1, 2, 3), (2, 4, 6)), rank((1, 0, 2), (0, 1, 1), (1, 1, 3)), True, False],
    38: [3, 8 - 3, 5 - 3, lost(((1, 0, 4), (0, 1, 5)))[0], dot(lost(((1, 0, 4), (0, 1, 5)))[0], (1, 0, 4)), 2 - rank((1, 0, 4), (0, 1, 5)), -3, 6, False],
    39: [solved((4, 0), *MIDDLE_AND_SIDE), solved((1, 5), *MIDDLE_AND_SIDE), solved((1, 1), *MIDDLE_AND_SIDE), mix((2, 1), *MIDDLE_AND_SIDE), mix((0, 3), *MIDDLE_AND_SIDE), solved((9, 8), (1, 2), (3, 1)), mix((-1, 2), (1, 2), (3, 1)),
         solved((6, 5, 2), (1, 0, 0), (1, 1, 0), (1, 1, 1)), (0, 0, 0)],
    40: [solved((7, 3), *MIDDLE_AND_SIDE), mix((4, -1), *MIDDLE_AND_SIDE), columns(*BEN), undone(columns(*BEN)), solved((5, 3), *BEN), mix((1, 4), *BEN), solved((30, 70), (10, 0), (0, 10)), solved(mix((1, 1), *MIDDLE_AND_SIDE), *BEN),
         chain(undone(columns(*MIDDLE_AND_SIDE)), columns(*BEN))],
    41: [grid((3, 0), (0, 7)), (5 + 4, factor(((5, 2), (1, 4)))), (6 + 3, factor(((6, 0), (0, 3)))) == (9, 18), factor(((1, 2), (3, 4))) == factor(((1, 0), (0, 4))), use(MILD, (1, 1)), use(MILD, (1, -1)), in_basis(MILD, *MIDDLE_AND_SIDE),
         solved((2, 0), *MIDDLE_AND_SIDE), use(chain(*[MILD] * 4), (2, 0))],
    42: [(5, -4, 1), (-7, 0, 3), poly(1, 0, -2), 6, free((1, 1), (1, -1)), solved((5, 1), (1, 1), (1, -1)), free((1, 0, 1), (-1, 0, 1), (5, 0, 0)), solved((0, 1, 1), *NEAR_ONE), len(lost(((1, 0, 0, 0),)))],
    43: [slope((7, 1, 3, 0)), poly(*slope((7, 1, 3, 0))), len(lost(SLOPE)), chain(SLOPE, SLOPE)[0][2], use(AREA, (4, 6, 3)), grid((1, 2, 4)), (1, 2, 1), False, (5, -3)],
    44: [poly(*through((0, 3), (2, 7))), poly(*through((0, 0), (1, 1), (2, 4))), poly(*through((0, 1), (1, 0), (2, 3))), 6 - 1, poly(*through((0, 1), (1, 3), (2, 5))), through((1, 12), (3, 20))[0],
         factor(((1, 1, 1), (1, 2, 4), (1, 4, 16))), False, poly(*through((0, 1), (1, 0)))],
    45: [F(42, 3), (10 - 1, 10 + 4 + 1, 10 - 4), (10 + 4, 10 - 4 - 1, 10 + 1), F(4 + 3 + 8, 3), 15 - 4 - 5, 12 + 2 * 30, 0, 2, True],
    46: [tuple(a ^ b for a, b in zip(bits("1011"), bits("1101"))), "The zero vector", healed("1110000")[0] == 0, healed("1111111")[0] == 0, coded("1000"), coded("0101"), healed("0010000")[0], healed("1110010")[0], 15 - 4],
    47: [grid(reduced(((2, 6), (1, 3)))[0][0]), chain(grid((1, 0), (0, 1), (1, 1)), grid((1, 0, 4), (0, 1, 2))), rank((1, 0, 4), (0, 1, 2), (1, 1, 6)), 10 * (500 + 200), 500 * 200, rank((1,) * 9, (0,) * 9, (1,) * 9), 4 * (4 + 4), 6, 2 * 4],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_practice_answer_is_right(lesson):
    check_practice(LESSONS[lesson], PRACTICE[lesson])


def test_answers_that_come_from_a_test():
    """The problems about subspaces and unknown numbers, tried with numbers."""
    assert factor(((1, 2), (3, 6))) == 0 == factor(((2, 4), (3, 6))) and dot((1, -3), (3, 1)) == 0
    assert in_basis(grid((7, -2), (0, 3)), (1, 2), (1, 0)) == grid((3, 0), (0, 7)) == in_basis(columns((7, 0), (-2, 3)), (1, 2), (1, 0))
    assert dot((1, 2, -1), (1, 0, 1)) == 0 == dot((1, 2, -1), (0, 1, 2)) and healed("1110010")[1] == "1110000"
    shift = lambda numbers: tuple(sum(c * math.comb(k, j) for k, c in enumerate(numbers)) for j in range(len(numbers)))  # noqa: E731
    assert shift((0, 0, 1)) == PRACTICE[43][6]


def test_every_line_for_the_math_tools_works():
    found = {}
    for lesson, path in LESSONS.items():
        for shown, link in re.findall(r"`([^`\n]+)` \(\[try it\]\(/math#([^)]+)\)\)", path.read_text(encoding="utf-8")):
            assert unquote(link) == shown
            found[lesson] = run(shown).text
    assert found == {33: "[[-2, 1, 0, 0], [-1, 0, -3, 1]]", 34: "[[1, 2, 3], [0, 1, 1]]", 35: "[[1, 1, 0], [0, 1, 1]]", 37: "2", 38: "[[1, 2, 0], [0, 0, 1]]", 39: "[3, 2]", 41: "[[5, 0], [0, 2]]", 44: "2x^2 - x + 1",
                     47: "[[[1, 0], [2, 1], [3, 1]], [[1, 2, 0], [0, 0, 1]]]"}


def test_the_graphs_can_be_drawn():
    blocks = {n: re.findall(r"^```graph\n(.*?)^```", p.read_text(encoding="utf-8"), flags=re.S | re.M) for n, p in LESSONS.items()}
    assert {n: len(b) for n, b in blocks.items() if b} == {32: 1, 33: 1, 39: 1, 40: 1, 44: 1}
    for b in itertools.chain(*blocks.values()):
        parse_graph(b)
