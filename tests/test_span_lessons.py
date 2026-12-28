"""The lessons about vectors and their combinations are right: every equation, table and answer is worked out again.

``texmath`` works out the TeX without SparkQuill, in worlds where the letters of a lesson have values. The answers to the practice problems
come from a few lines of plain Python with fractions, not from the math tools, so a mistake in a tool can't hide a mistake in a lesson.
"""
import itertools
import math
import random
import re
from fractions import Fraction as F
from urllib.parse import unquote

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.mathkit import run
from sparkquill.mathkit.graph import parse_graph

from .test_math_lessons import ANSWERS, BLOCK, INLINE, ITEM, LINEAR_ALGEBRA
from .texmath import Grid, is_near, value

UNIT = range(16)
LESSONS = {int(p.name[:2]): p for p in LINEAR_ALGEBRA if int(p.name[:2]) in UNIT}
_PICK = random.Random(7)


# --- plain linear algebra -------------------------------------------------------

def mix(weights, *vectors) -> tuple:
    return tuple(sum(F(c) * F(x) for c, x in zip(weights, column, strict=True)) for column in zip(*vectors, strict=True))


def reduced(rows) -> tuple[list[list[F]], list[int]]:
    """The reduced form of a table, and its columns with a leading 1."""
    m, pivots = [list(map(F, r)) for r in rows], []
    for col in range(len(m[0])):
        at = len(pivots)
        k = next((r for r in range(at, len(m)) if m[r][col]), None)
        if k is None:
            continue
        m[at], m[k] = m[k], m[at]
        m[at] = [v / m[at][col] for v in m[at]]
        for r in range(len(m)):
            if r != at:
                m[r] = [v - m[r][col] * w for v, w in zip(m[r], m[at])]
        pivots.append(col)
    return m, pivots


def rank(*vectors) -> int:
    return len(reduced(vectors)[1])


def solved(goal, *vectors) -> tuple:
    """The only weights that mix the goal."""
    m, pivots = reduced([*zip(*vectors, goal)])
    assert pivots == [*range(len(vectors))], "there isn't exactly one mix"
    return tuple(m[r][-1] for r in range(len(vectors)))


def reaches(goal, *vectors) -> bool:
    return rank(*vectors) == rank(*vectors, goal)


def free(*vectors) -> bool:
    return rank(*vectors) == len(vectors)


def dot(u, v):
    return sum(a * b for a, b in zip(u, v, strict=True))


def long(v) -> float:
    return math.hypot(*v)


def alike(u, v) -> float:
    return dot(u, v) / (long(u) * long(v))


def balanced(taken: int, *molecules) -> tuple:
    """The smallest whole numbers of molecules, if the first ones go in and the others come out."""
    for total in itertools.count(1):
        for ns in itertools.product(range(1, total + 1), repeat=len(molecules)):
            if max(ns) == total and not any(mix([n if k < taken else -n for k, n in enumerate(ns)], *molecules)):
                return ns


# --- what the letters of each lesson stand for ----------------------------------

def _some(size: int = 3) -> tuple:
    return tuple(_PICK.uniform(-4, 4) for _ in range(size))


def _unit(size: int = 5) -> tuple:
    v = _some(size)
    return tuple(x / long(v) for x in v)


def _angle_world() -> dict:
    u, v = _some(6), _some(6)
    return {"u>": u, "v>": v, "theta": math.acos(alike(u, v))}


def _triangle(t: float) -> dict:
    return {"A": (1, 1), "B": (7, 4), "C": (2, 9), "t": t}


#: An equation has to be true in one of the worlds of its lesson.
WORLDS = {
    0: [{"x": 3, "y": 5}, {"v>": (2, 0, 5)}],
    1: [{"u>": _some(), "v>": _some(), "w>": _some(), "a": 1.7, "b": -0.6, "x>": (3, -2)}, {"u>": (12, 7, 3), "v>": (8, 10, 4)}],
    2: [{"u>": (3, 1), "v>": (-1, 2), "0>": (0, 0)}],
    3: [{"u>": (20, 10), "v>": (10, 30)}, {"u>": (2, 1), "v>": (-1, 1)}, {"a": 0.5}],
    4: [{"a": 3, "b": 2, "u>": (2, 1), "v>": (1, 3)}, {"a": 2, "b": 1, "c": 3}],
    5: [{"x": 3, "y": 2}],
    6: [{"u>": (1, 0, 2), "v>": (0, 1, -1), "a": 0.7, "b": -0.4, "x": 0.7, "y": -0.4, "z": 1.8}],
    7: [{"u>": (1, 1, 2), "v>": (1, -1, 0), "a": 3, "b": 2, "x": 5, "y": 1, "z": 6}],
    8: [{"u>": (1, 2, 3), "v>": (2, 1, 0), "w>": (5, 4, 3), "0>": (0, 0, 0)}],
    9: [{"u>": (1, 0, 1), "v>": (2, 1, 0), "w>": (1, 1, -1), "a": 1, "b": -1, "c": 1, "0>": (0, 0, 0)}, {"a": 0, "b": 0, "c": 0, "w>": (1, 1, 1)}],
    10: [{"a": 1, "b": 5, "c": 3, "d": 4}, {"a": 1, "b": 3.5, "c": 2, "d": 3}],
    11: [{}],
    12: [_angle_world()],
    13: [{"a>": _unit(), "b>": _unit(), "u>": _some(5), "v>": _some(5), "x": 0.6, "y": 0.8}],
    14: [_triangle(0.37), _triangle(0), _triangle(1), _triangle(0.5), _triangle(1.25), {"A": (0, 0), "B": (6, 0), "C": (0, 6), "b": 1 / 2, "c": 1 / 3}],
    15: [{"w": 420, "x": 320, "y": 70, "z": 120}, {"z": 0}],
}
#: A row and a column can't be compared in texmath, and "0 = 1" is what a table says about a goal that's out of reach.
OTHERS = {0: {r"\vec{v} = (2, 0, 5) = \begin{bmatrix}2 \\ 0 \\ 5\end{bmatrix}"}, 7: {"0 = 1"}}


def before_practice(path) -> str:
    """The text before the practice problems, without graphs."""
    return re.sub(r"^```(?!math)\w+.*?^```$", "", path.read_text(encoding="utf-8"), flags=re.S | re.M).split("## Practice")[0]


def text_of(lesson: int) -> str:
    return before_practice(LESSONS[lesson])


TABLE = re.compile(r"\\begin\{bmatrix\}.*?\\end\{bmatrix\}", re.S)


def split(block: str) -> list[str]:
    """The lines of a block. The rows of a matrix aren't lines."""
    tables = iter(TABLE.findall(block))
    bare = TABLE.sub("@", re.sub(r"\\(begin|end)\{aligned\}", "", block)).replace("&", "")
    lines = [re.sub("@", lambda _: next(tables), t) for t in re.split(r"\\\\|\\quad", bare)]
    return [t.strip().removesuffix(",") for t in lines]


def formulas(text: str) -> list[str]:
    return [*(t for b in BLOCK.findall(text) for t in split(b)), *INLINE.findall(BLOCK.sub("", text))]


def is_true(tex: str, world: dict) -> bool:
    sides = [value(re.split(r"\\le(?![a-z])", s)[-1], world) for s in tex.split("=")]
    return all(is_near(a, b) for a, b in itertools.pairwise(sides))


def is_checked(tex: str, worlds: list[dict]) -> bool:
    """Whether there was something to check. An equation has to be true in one of the worlds."""
    if "\\text{" in tex or "mathbb" in tex or "ldots" in tex:
        return False
    if r"\approx" in tex:
        exact, said = tex.split(r"\approx")
        assert is_near(round(value(exact), len(said.strip().partition(".")[2])), float(said)), tex
        return True
    if "=" not in tex:
        return False
    found = []
    for world in worlds:
        try:
            found.append(is_true(tex, world))
        except KeyError:  # this world doesn't know all the letters
            continue
    assert any(found), tex
    return True


def check_equation(tex: str, lesson: int) -> bool:
    return tex not in OTHERS.get(lesson, ()) and is_checked(tex, WORLDS[lesson])


@pytest.mark.parametrize("lesson", UNIT)
def test_every_equation_is_true(lesson):
    assert sum(check_equation(tex, lesson) for tex in formulas(text_of(lesson))) >= 2


def tables_of(lesson: int, world: dict | None = None) -> list:
    return [value(b, world) for b in BLOCK.findall(text_of(lesson)) if b.startswith(r"\begin{bmatrix}")]


def test_row_moves_keep_the_solutions():
    same = lambda *tables: len({str(reduced([[F(v).limit_denominator(99) for v in r] for r in t])) for t in tables}) == 1  # noqa: E731
    (first,), (yes, yes_done, no_done, general), (dependent, done, changed) = tables_of(4), tables_of(7, {"x": 5, "y": 1, "z": 7}), tables_of(9)
    assert same(first, [*zip((1, 0, 1), (0, 1, 1), (1, 1, 0), (5, 4, 3))]) and same(yes, yes_done)
    assert same(no_done, [(1, 1, 5), (1, -1, 1), (2, 0, 7)]) and general == no_done
    assert same(dependent, done, [*zip((1, 0, 1), (2, 1, 0), (1, 1, -1))]) and same(changed, [*zip((1, 0, 1), (2, 1, 0), (1, 1, 1))])
    assert reduced(done)[1] == [0, 1] and reduced(changed)[1] == [0, 1, 2]


def test_the_town_and_the_movies():
    for z in (50, 120, 999):
        w, x, y = z + 300, z + 200, z - 50
        assert z + 300 == w and w == x + 100 and x == y + 250 and y + 50 == z
    rows = {n: tuple(map(int, r.split(" | "))) for n, r in re.findall(r"^\| (You|Ana|Ben|Search|Text [ABC]) \| ([\d |]+) \|$", text_of(11) + text_of(12), flags=re.M)}
    apart = lambda a, b: long(mix((1, -1), rows[a], rows[b]))  # noqa: E731
    assert is_near(apart("You", "Ana"), math.sqrt(3)) and apart("You", "Ben") == 7
    assert [round(alike(rows["Search"], rows[f"Text {t}"]), 2) for t in "ABC"] == [0.98, 0.11, 0.98]
    assert apart("Search", "Text C") > apart("Search", "Text B")


def test_a_correlation_is_a_cosine():
    import statistics
    xs, ys = _some(9), _some(9)
    a, b = ([v - statistics.fmean(vs) for v in vs] for vs in (xs, ys))
    assert is_near(alike(a, b), statistics.correlation(xs, ys))


# --- practice -------------------------------------------------------------------

E3 = (1, 0, 0), (0, 1, 0), (0, 0, 1)
YOU, ANA, BEN = (5, 1, 4, 2, 5), (4, 1, 5, 2, 4), (1, 5, 2, 5, 3)
#: The answer to every problem, worked out in plain Python. True and False are Yes and No.
PRACTICE = {
    0: [5, (9, -2, 6, 1)[2], (1, 2, 3) == (3, 2, 1), 5, F(12, 3), 40 * 30 * 3, (0, 0, 0), (250, 3, 0), next(t for t in range(-9, 9) if (t * t, t) == (9, -3))],
    1: [mix((1, 1), (1, 5, -2), (4, -3, 6)), mix((4,), (2, 0, -1, 3)), mix((1, -1), (5, 1, 0), (2, 6, -4)), mix((2, 3), (1, 2, 3), (1, 0, -1)), mix((F(1, 2), F(1, 2)), (2, 8), (6, -4)),
        mix((F(1, 3), F(1, 3)), (9, 0), (3, 6)), mix((1, -1), (4, -7), (4, -7)), mix((F(10, 4),), (200, 2, 300)), mix((F(1, 2), F(1, 2)), (250, 0, 0), (50, 100, 200))],
    2: [mix((1, -1), (6, -1), (1, 2)), mix((1, 1), (4, 4), (-6, 1)), mix((1, -1), (3, 3, 3), (1, 0, 2)), not free((2, -4), (-3, 6)), not free((1, 2, 3), (3, 6, 8)), next(k for k in range(99) if not free((6, k), (2, 5))),
        mix((1, 1), (5, 1), (2, 4)), mix((F(1, 2), F(1, 2)), (1, 7), (5, -3)), mix((-1, -1), (3, 1), (-5, 2))],
    3: [mix((2, 1), (1, 2), (3, -1)), mix((1, -2), (1, 2), (3, -1)), mix((0, 4), (1, 2), (3, -1)), mix((F(1, 2), F(1, 2)), (1, 2), (3, -1)), mix((3, -2), (1, 0, 2), (0, 1, 1)), mix((2, 3, -4), (1, 1), (1, 0), (0, 1)),
        solved((7, -2, 5), *E3)[0], mix((4, 1), (10, 50), (40, 20)), mix((-1, 2), (2, 1), (-1, 1))],
    4: [solved((6, -5), (1, 0), (0, 1)), solved((7, 3), (1, 1), (1, -1)), solved((9, 8), (1, 2), (3, 1)), solved((1, 0), (2, 3), (1, 2)), solved((3, 2), (4, 1), (2, 3)),
        solved((72, 28), (F(9, 10), F(1, 10)), (F(6, 10), F(4, 10))), solved((6, 5, 2), (1, 0, 0), (1, 1, 0), (1, 1, 1)), (5, 3)],
    5: [(-1, 4), (2, 15), 5, solved((5, 6), (1, 4), (2, 1)), int(reaches((4, 7), (3, 6), (1, 2))), reaches((4, 8), (3, 6), (1, 2)) and not free((3, 6), (1, 2)), free((3, 6), (1, 3)),
        next(k for k in range(99) if reaches((6, k), (2, 5), (4, 10))), (7, 4)],
    6: [rank((1, 2), (2, 4)), rank((1, 2), (2, 1)), rank((1, 1, 0), (0, 1, 1)), rank((1, 0, 0), (0, 1, 0), (1, 1, 0)), rank((2, 0, 0), (0, 3, 0), (1, 1, 4)), rank((1, -1, 2), (-2, 2, -4), (3, -3, 6)),
        reaches((0, 0, 0), (4, 1, 7), (2, 2, 9)), 2 + 3 * 5, mix((0, 1), (1, 0, 4), (0, 1, -2))[2]],
    7: [reaches((4, 6), (2, 3)), reaches((4, 7), (2, 3)), reaches((1, 2, 3), (1, 0, 1), (0, 1, 1)), reaches((1, 2, 4), (1, 0, 1), (0, 1, 1)), reaches((2, 1, 0), (1, 1, 1), (0, 1, 2)),
        next(k for k in range(99) if reaches((3, 4, k), (1, 0, 2), (0, 1, 5))), next(k for k in range(99) if reaches((1, k, 5), (1, 1, 2), (1, -1, 0))), True, solved((2, 3, 13), (1, 0, 2), (0, 1, 3))],
    8: [free((2, 6), (3, 9)), free((2, 6), (3, 8)), free((1, 4), (2, 2), (7, 5)), free((1, 0, 0), (0, 2, 0), (0, 0, 3)), free((1, 2, 3), (0, 0, 0), (4, 5, 7)), solved((7, 4), (1, 0), (3, 2)), 2,
        next(k for k in range(99) if not free((4, k), (6, 9))), F(6, 2)],
    9: [free((1, 0, 2), (0, 1, 3), (1, 1, 5)), free((1, 0, 2), (0, 1, 3), (1, 1, 4)), free((1, 1, 1, 1), (1, 2, 3, 4)), free((3, 1), (4, 1), (5, 9)), free((1, 2, 0), (0, 1, 2), (2, 0, 1)), 3, 7,
        (*solved((1, 1, 5), (1, 0, 2), (0, 1, 3)), -1), next(k for k in range(99) if not free((1, 0, 1), (0, 1, 1), (2, 3, k)))],
    10: [balanced(2, (2, 0), (0, 2), (2, 1)), balanced(2, (2, 0), (0, 2), (1, 3)), balanced(2, (1, 4, 0), (0, 0, 2), (1, 0, 2), (0, 2, 1)), balanced(2, (1, 0), (0, 2), (2, 3)), balanced(2, (1, 0), (0, 2), (1, 3)),
         balanced(2, (6, 12, 6), (0, 0, 2), (1, 0, 2), (0, 2, 1)), (1, 3), 10 * balanced(2, (3, 8, 0), (0, 0, 2), (1, 0, 2), (0, 2, 1))[1], 5 - 3],
    11: [long((2, 3, 6)), long((1, 1, 1, 1)), long((4, 0, -2, 2, 1)), long((1, 1, 1, 1)), long((-3, 4, 0)), long(mix((1, -1), ANA, BEN)), 6 / 2, tuple(x / long((2, -1, 2)) for x in (2, -1, 2)), long((3, 3, 3, 3))],
    12: [dot((2, 0, 1, 5), (3, 7, -4, 1)), dot((1,) * 5, (4, 8, 2, 0, 6)), alike((1, 2, 2), (2, 1, 2)), alike((3, 4), (-6, -8)), alike((1, 0, 1, 0), (0, 5, 0, 2)), alike((1, 1, 1, 1), (1, 0, 0, 0)), 1,
         next(k for k in range(99) if not dot((1, 2, 3, k), (4, 1, -4, 2))), dot((3, 2, 5), (4, 10, 1))],
    13: [4 * 7, -4 * 7, 4 + 7, 7 - 4, 7 <= 2 * 3, long((5, 12)), long((1, 2, 2)) * 2, F(20 * 20, 4), next(k for k in range(1, 99) if not free((1, 3), (4, k)))],
    14: [mix((F(3, 5), F(2, 5)), (2, 3), (12, -2)), mix((F(1, 4), F(3, 4)), (0, 8), (4, 0)), long(mix((1, -1), (3, 2), (4, 0))) < long(mix((1, -1), (3, 2), (0, 8))), mix((F(1, 3),) * 3, (0, 0), (9, 0), (3, 6)), 1 - 0.3 - 0.5, False,
         mix((F(1, 4), F(1, 2), F(1, 4)), (0, 0), (4, 8), (8, 0)), 40 + (200 - 40) / 4, solved((2, 1, 1), (0, 0, 1), (4, 0, 1), (0, 4, 1))],
    15: [(420, 320, 70, 120), 270 - 200, 0 + 50 + 300, mix((1, 3), (1, 4, 0), (2, -1, 1)), reaches(mix((1, -1), (5, 2, 2), (1, 4, 0)), (2, -1, 1)), mix((1, -1), (3, 1, 5), (1, 1, 2)), 0, 80 + 45 - 60, -1],
}


def check_answer(right, answer: str) -> None:
    if isinstance(right, bool):
        assert re.match(r"Yes\b|No\b", answer)[0] == ("Yes" if right else "No"), answer
        return
    if isinstance(right, str):
        assert re.match(r"[\w ]*", answer)[0].strip() == right, f"{answer}: it's {right}"
        return
    if callable(right):  # a function of x, t, n or lambda
        tex = re.match(r"\$`(?:y = )?(.+?)`\$", answer)[1]
        assert all(is_near(value(tex.replace(r"\lambda", "x"), dict.fromkeys("xtn", x)), right(x)) for x in (-1.5, 0, 0.5, 2, 3)), answer
        return
    said = value(re.match(r"\$`(.+?)`\$", answer)[1], {"i": 1j})
    assert isinstance(said, Grid) == isinstance(right, Grid) and is_near(said, right), f"{answer}: it's {right}"


@pytest.mark.parametrize("lesson", UNIT)
def test_every_practice_answer_is_right(lesson):
    check_practice(LESSONS[lesson], PRACTICE[lesson])


def check_practice(path, rights: list) -> None:
    _, body = parse_front_matter(path.read_text(encoding="utf-8"))
    problems, answers = (dict(ITEM.findall(part)) for part in ANSWERS.search(re.sub(r"```graph.*?```", "", body, flags=re.S)).groups())
    assert [*problems] == [*answers] == [str(k + 1) for k in range(len(rights))]
    for right, answer in zip(rights, answers.values()):
        check_answer(right, answer)
        for tex in INLINE.findall(answer):
            if "=" in tex and not re.search(r"[a-zA-Z]", re.sub(r"\\(?!lambda|omega)[a-z]+", "", tex)):
                assert is_true(tex, {}), answer


def test_every_line_for_the_math_tools_works():
    """The steps of a lesson and the tools find the same, and the link opens the line that is shown."""
    found = {}
    for lesson, path in LESSONS.items():
        for shown, link in re.findall(r"`([^`\n]+)` \(\[try it\]\(/math#([^)]+)\)\)", path.read_text(encoding="utf-8")):
            assert unquote(link) == shown
            found[lesson] = run(shown).text
    assert found == {1: "[28, 11, 5]", 3: "[80, 90]", 4: "[3, 2]", 7: "none", 9: "[1, -1, 1]", 10: "[2, 7, -4, -6]", 11: "7", 12: "5sqrt(26)/26", 15: "w = z + 300, x = z + 200, y = z - 50"}


def test_the_graphs_show_the_same_numbers():
    blocks = {n: re.findall(r"^```graph\n(.*?)^```", p.read_text(encoding="utf-8"), flags=re.S | re.M) for n, p in LESSONS.items()}
    assert sum(map(len, blocks.values())) == 11
    for b in itertools.chain(*blocks.values()):
        parse_graph(b)
    path = re.findall(r"^vector \((\d), (\d)\) \((\d), (\d)\)$", blocks[5][1], flags=re.M)
    moves = [(int(c) - int(a), int(d) - int(b)) for a, b, c, d in path]
    assert moves == [(2, 1)] * 3 + [(1, 3)] * 2 and all(p[2:] == q[:2] for p, q in itertools.pairwise(path))


def test_the_checks_can_fail():
    for right, answer in [((3, 2), "$`(2, 3)`$"), (True, "No."), (5, "$`4`$, because."), ((1, 2), "$`(1, 2, 0)`$")]:
        with pytest.raises(AssertionError):
            check_answer(right, answer)
    for lesson, tex in [(1, r"a(\vec{u} + \vec{v}) = a\vec{u} + \vec{v}"), (4, "a = 7"), (12, r"\frac{5}{\sqrt{2} \cdot \sqrt{13}} \approx 0.89"), (13, r"|\vec{a} - \vec{b}|^2 = 2 - \vec{a} \cdot \vec{b}")]:
        with pytest.raises(AssertionError):
            check_equation(tex, lesson)
    assert isinstance(value(r"\begin{bmatrix}1 & 2\end{bmatrix}"), Grid)
