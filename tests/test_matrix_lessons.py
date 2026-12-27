"""The lessons about systems and matrices are right: every formula, table and answer is worked out again.

``texmath`` works out the TeX without SparkQuill, in a world where the letters of a lesson have the values that the lesson finds. The answers
to the practice problems come from the math tools.
"""
import itertools
import math
import random
import re

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.mathkit import run
from sparkquill.mathkit.expr import compile_real, expr

from .test_math_lessons import ANSWERS, BLOCK, INLINE, ITEM, PRECALCULUS
from .texmath import Grid, is_near, letters, value

LESSONS = [p for p in PRECALCULUS if 27 <= int(p.name[:2]) <= 38]
TABLE = re.compile(r"\\begin\{(?:b|v)matrix\}.*?\\end\{(?:b|v)matrix\}", re.S)
_PICK = random.Random(5)


def _grid(size: int = 2) -> Grid:
    return Grid(tuple(_PICK.uniform(-3, 3) for _ in range(size)) for _ in range(size))


def _turn(angle: float) -> Grid:
    return Grid(((math.cos(angle), -math.sin(angle)), (math.sin(angle), math.cos(angle))))


def _four() -> dict:
    """Four numbers of a matrix, a right side, and the solution that belongs to them."""
    a, b, c, d, p, q = (_PICK.uniform(1, 5) * _PICK.choice((-1, 1)) for _ in range(6))
    x, y = (v[0] for v in Grid(((a, b), (c, d))).inverse().times((p, q)))
    return {"a": a, "b": b, "c": c, "d": d, "p": p, "q": q, "x": x, "y": y}


def _system() -> dict:
    a, x = _grid(), (1.5, -0.7)
    return {"A": a, "x>": x, "b>": a.times(x)}


ONE = Grid(((1, 0), (0, 1)))
SHOPS = Grid(((12, 8, 5), (9, 14, 3))), Grid(((10, 7, 6), (11, 12, 4)))
#: What the letters of each lesson stand for.
WORLDS = {
    27: [{"x": 1, "y": 2, "z": 3, "a": 1, "b": -2, "c": 3, "r": 2, "j": 4}],
    28: [{"x": 1, "y": 2, "z": 3}],
    29: [{"x": 1, "y": 2, "z": 3, "a": 1, "b": 5, "c": 3, "d": 4}],
    30: [{"A": SHOPS[0], "B": SHOPS[1], "X": Grid(tuple(q - p for p, q in zip(r, s)) for r, s in zip(*SHOPS)), "a23": 3}],
    31: [{**_system(), "B": _grid(), "C": _grid(), "x": 2, "y": 1}],
    32: [{**_four(), "theta": t, "R": _turn(t)} for t in (0.4, 2.1)],
    33: [{**_four(), "A": _grid(), "B": _grid()} for _ in range(2)],
    34: [{**_four(), **_system(), "B": _grid(), "I": ONE, "x": 1, "y": 2} for _ in range(2)],
    35: [_four() for _ in range(3)],
    36: [{"P": Grid(((0.8, 0.4), (0.2, 0.6))), "s": 2 / 3, "r": 1 / 3, "R": _turn(math.pi / 6), "I": ONE}],
    37: [{"A": 2, "B": -1, "x": x, "n": x} for x in (0.37, 5.2, -4.4)],
    38: [{"A": 2, "B": 1, "C": 3, "x": x} for x in (0.37, 5.2, -4.4)],
}
#: Equations that aren't meant to be true for the numbers above: other examples, or numbers put in on the way.
OTHERS = {29: {"2x + 2z = 9", "0 = 1", "z = t"}, 31: {"3x = 12"}, 32: {"y = x"}, 34: {"3x = 12"}, 35: {"2x + y = 5", "x - 3y = -1", "z = \\frac{21}{7} = 3", r"x = \frac{-14}{-7} = 2", r"y = \frac{-7}{-7} = 1"},
          37: {"x = 3", "x = -2"}, 38: {"x = 1", "x = -1", "B = 1", "A = 2"}}
#: Systems in the text, and what the tools find for them.
SYSTEMS = [("x + y + z = 6, 2x - y + z = 3, x + 2y - z = 2", "x = 1, y = 2, z = 3"), ("2c + r + j = 12, c + 2r + j = 11, c + r + 2j = 13", "c = 3, j = 4, r = 2"),
           ("a + b + c = 2, 4a + 2b + c = 3, 9a + 3b + c = 6", "a = 1, b = -2, c = 3"), ("x + y + z = 6, x - y + z = 2, 2x + 2z = 9", "no solution"),
           ("x + y + z = 6, x - y + z = 2, 2x + 2z = 8", "x = 4 - z, y = 2"), ("2x + y = 5, x - 3y = -1", "x = 2, y = 1"), ("2x + y = 4, 5x + 3y = 11", "x = 1, y = 2"),
           ("0.2s = 0.4r, s + r = 1", "r = 1/3, s = 2/3"), ("A + B = 1, 2A - 3B = 7", "A = 2, B = -1"), ("3a = c, 8a = 2d, 2b = 2c + d, a = 1", "a = 1, b = 5, c = 3, d = 4")]
#: How each practice problem is solved. "free:" compares equations with a free letter, "parts:" a fraction taken apart, "yes:" and "no:" two
#: numbers, and "word:" starts the answer if the line comes to the value behind the arrow. "p:" is a solution as a point.
LINES = {
    "27.1": "p: x + y + z = 9, y + z = 7, z = 4", "27.2": "p: x + y + z = 6, x - y + z = 2, x + y - z = 0", "27.3": "p: x + 2y + z = 8, 2x - y + z = 3, x + y - z = 0", "27.4": "p: 2x + y = 7, y + 2z = 5, x + z = 3",
    "27.5": "p: x + y + z = 18, y = 2x, z = y + 3", "27.6": "[1 - (3 - 2*(-1))/2 + 0, 0]", "27.7": "50 - 3*(10*50 - 360)/14", "27.8": "5",
    "28.1": "augmented(2x + y = 5, x - 3y = -1)", "28.2": "[2, 1, 0] - 2*[1, 3, 5]", "28.3": "p: x + 2y = 7, y = 3", "28.4": "p: x + y + z = 6, y + 2z = 5, 3z = 6", "28.5": "p: x + y + z = 2, x + 2y + 3z = 1, 2x + y + z = 4",
    "28.6": "p: 2x + 4y = 10, 3x - y = 1", "28.7": "p: y + z = 5, x + z = 4, x + y = 3", "28.8": "10^3",
    "29.1": "0", "29.2": "word: gauss(x + 3z = 1, y + z = 2, 0x = 0) -> x = 1 - 3z, y = 2 - z -> Endlessly many", "29.3": "none: x - 2y = 1, -2x + 4y = 3", "29.4": "free: x + 2z = 5, y - z = 3", "29.5": "free: x + y + z = 3, x + 2y + 3z = 4",
    "29.6": "3*2", "29.7": "2*2", "29.8": "p: x = z, 2y = z, z = 2",
    "30.1": "2", "30.2": "[[2, -1], [0, 3]] + [[4, 5], [-2, 1]]", "30.3": "3*[[2, -1], [0, 3]]", "30.4": "[[2, -1], [0, 3]] - [[4, 5], [-2, 1]]", "30.5": "2*[[2, -1], [0, 3]] - [[4, 5], [-2, 1]]", "30.6": "-1",
    "30.7": "[[4, 5], [-2, 1]] - [[2, -1], [0, 3]]", "30.8": "transpose([[1, 2, 3], [4, 5, 6]])", "30.9": "no: 2 = 3",
    "31.1": "[[1, 2], [3, 4]]*[[2, 0], [1, 5]]", "31.2": "[[2, 0], [1, 5]]*[[1, 2], [3, 4]]", "31.3": "[[1, 2], [3, 4]]*[[5], [6]]", "31.4": "[[1, 2], [3, 4]]^2", "31.5": "2", "31.6": "no: 3 = 2", "31.7": "dot([1, 2, 3], [4, 5, 6])",
    "31.8": "[[4, -1], [2, 7]]", "31.9": "[[1, 1], [0, 1]]*[[1, 2], [0, 1]]",
    "32.1": "[[0, -1], [1, 0]]*[2, 5]", "32.2": "[[3, 1], [2, 4]]*[1, 0]", "32.3": "[[-1, 0], [0, 1]]", "32.4": "3*identity(2)", "32.5": "[[0, -1], [1, 0]]^2", "32.6": "[4cos(30°), 4sin(30°)]", "32.7": "transpose([[2, 1], [-1, 3]])",
    "32.8": "[[1, 0], [0, -1]]*[[0, -1], [1, 0]]", "32.9": "[[1, 0], [0, -1]]*([[0, -1], [1, 0]]*[1, 2])",
    "33.1": "det([[3, 1], [2, 4]])", "33.2": "det([[2, 5], [4, 10]])", "33.3": "area((0, 0), (4, 1), (2, 5))", "33.4": "det([[2, 0, 0], [0, 3, 0], [0, 0, 4]])", "33.5": "det([[1, 2, 3], [0, 1, 4], [5, 6, 0]])", "33.6": "cos(50°)^2 + sin(50°)^2",
    "33.7": "det([[0, 1], [1, 0]])", "33.8": "sqrt(2*8)", "33.9": "6*20",
    "34.1": "inv([[1, 2], [3, 7]])", "34.2": "inv([[4, 0], [0, 2]])", "34.3": "inv([[3, 4], [1, 2]])", "34.4": "word: det([[2, 4], [1, 2]]) -> 0 -> No.", "34.5": "p: x + 2y = 5, 3x + 7y = 17", "34.6": "inv([[0, -1], [1, 0]])",
    "34.7": "inv([[2, 1], [5, 3]])*[29, 80]", "34.8": "1/4", "34.9": "inv([[1, 0, 2], [0, 1, 0], [0, 0, 1]])",
    "35.1": "det([[3, 2], [1, 4]])", "35.2": "det([[7, 2], [9, 4]])", "35.3": "p: 3x + 2y = 7, x + 4y = 9", "35.4": "p: 5x - 2y = 4, 3x + y = 9", "35.5": "det([[1, 0, 5], [0, 1, 3], [1, 1, 4]])/det([[1, 0, 1], [0, 1, 1], [1, 1, 0]])", "35.6": "sqrt(2*8)",
    "35.7": "letters: (p + q)/2", "35.8": "4 + 1",
    "36.1": "2/5", "36.2": "dot([1, 0], [[4/5, 2/5], [1/5, 3/5]]^2*[0, 1])", "36.3": "5/(5 + 1)", "36.4": "360/45", "36.5": "[[1, 1], [0, 1]]^5", "36.6": "[[2, 0], [0, 3]]^4", "36.7": "[[0, 1], [1, 0]]^2", "36.8": "100*9/10 + 200/5", "36.9": "300*2/3",
    "37.1": "parts: (3x + 1)/((x - 1)(x + 3))", "37.2": "parts: 1/(x*(x + 1))", "37.3": "parts: (x + 5)/(x^2 + x - 2)", "37.4": "parts: 4/(x^2 - 4)", "37.5": "parts: (7x - 4)/(x^2 - x)", "37.6": "parts: 6/(x*(x - 1)(x + 2))",
    "37.7": "parts: 1/(x^2 - 1)", "37.8": "sum(1/(n*(n + 1)), n, 1, 9)",
    "38.1": "parts: (3x + 5)/(x + 1)^2", "38.2": "parts: x/(x - 2)^2", "38.3": "parts: x^2/(x^2 - 1)", "38.4": "parts: 1/(x^2*(x + 1))", "38.5": "parts: (2x^2 + x + 1)/(x*(x^2 + 1))", "38.6": "parts: 5/((x + 1)(x^2 + 4))", "38.7": "parts: x^3/(x^2 - 4)",
    "38.8": "degree((x + 2)^2*(x^2 + 3))",
}


def number_of(path) -> int:
    return int(path.name[:2])


def text_of(lesson: int) -> str:
    """The text before the practice problems, without graphs."""
    path = next(p for p in LESSONS if number_of(p) == lesson)
    return re.sub(r"^```(?!math)\w+.*?^```$", "", path.read_text(encoding="utf-8"), flags=re.S | re.M).split("## Practice")[0]


def split(block: str) -> list[str]:
    """The lines of a block. The rows of a matrix aren't lines."""
    tables = TABLE.findall(block)
    bare = TABLE.sub("@", re.sub(r"\\(begin|end)\{aligned\}", "", block)).replace("&", "")
    rest = iter(tables)
    return [re.sub("@", lambda _: next(rest), t).strip() for t in re.split(r"\\\\|\\qquad", bare)]


def check_equation(tex: str, lesson: int) -> None:
    parts = [s for s in tex.split("=") if s.strip()]
    if len(parts) < 2 or re.search(r"\\(to|dots|ne)(?![a-z])", tex) or tex in OTHERS.get(lesson, ()):
        return
    for world in WORLDS[lesson]:
        missing = letters(tex) - world.keys()
        assert not missing, f"PC{lesson}: no value for {missing} in {tex}"
        for a, b in itertools.pairwise(parts):
            assert is_near(value(a, world), value(b, world)), f"PC{lesson}: {tex}"


@pytest.mark.parametrize("lesson", range(27, 39))
def test_every_equation_is_true(lesson):
    text, count = text_of(lesson), 0
    for tex in [*(t for b in BLOCK.findall(text) for t in split(b)), *INLINE.findall(BLOCK.sub("", text))]:
        check_equation(tex, lesson)
        count += "=" in tex
    assert count > 3


def test_the_systems_have_these_solutions():
    for system, answer in SYSTEMS:
        assert run(f"solve({system})").text == answer and run(f"gauss({system})").text == answer, system


def rows_of(tex: str) -> str:
    return str([[round(v) for v in r] for r in value(tex)])


def test_row_moves_keep_the_solutions():
    """All tables of one system have the same reduced form."""
    for lesson, groups in {28: [3], 29: [1, 1, 1], 34: [2]}.items():
        tables = [b for b in BLOCK.findall(text_of(lesson)) if r"\mid" in b]
        assert len(tables) == sum(groups)
        for n in groups:
            same, tables = tables[:n], tables[n:]
            assert len({run(f"rref({rows_of(t)})").text for t in same}) == 1, lesson
    given = ["x + y + z = 6, 2x - y + z = 3, x + 2y - z = 2", "x + y + z = 6, x - y + z = 2, 2x + 2z = 9", "x + y + z = 6, x - y + z = 2, 2x + 2z = 8"]
    for system, table in zip(given, [b for b in BLOCK.findall(text_of(29)) if r"\mid" in b], strict=True):
        assert run(f"rref(augmented({system}))").text == run(f"rref({rows_of(table)})").text


def test_the_table_of_the_weather():
    rows = re.findall(r"^\| (\d) \| ([\d.]+) \| ([\d.]+) \|$", text_of(36), flags=re.M)
    assert len(rows) == 4
    for days, sunny, rainy in rows:
        assert is_near(WORLDS[36][0]["P"].power(int(days))[0], (float(sunny), float(rainy)))


def shown(line: str):
    """What a tool finds, as numbers, points or matrices."""
    found = re.sub(r"(\d)sqrt", r"\1*sqrt", run(line).text)
    return _tuples(eval(found, {"__builtins__": {}, "sqrt": math.sqrt}))  # noqa: S307 (our own answers)


def _tuples(v):
    return tuple(map(_tuples, v)) if isinstance(v, (list, tuple)) else v


def equations(text: str, names: str) -> dict:
    return {n: re.search(rf"\b{n} = ([^,]+)", text)[1] for n in names}


def check_practice(key: str, problem: str, answer: str) -> None:
    said = INLINE.findall(answer)
    line = LINES[key]
    what, _, about = line.partition(": ") if re.match(r"[a-z]+: ", line) else ("", "", line)
    if what in ("yes", "no"):
        left, right = about.split(" = ")
        assert is_near(shown(left), shown(right)) == (what == "yes") and answer.startswith(what.title()), key
    elif what == "word":
        tool, comes_to, start = about.split(" -> ")
        assert run(tool).text == comes_to and answer.startswith(start), f"{key}: {run(tool).text}"
    elif what == "none":
        assert run(f"gauss({about})").text == "no solution" and said[0] == "0", key
    elif what == "p":
        found = run(f"gauss({about})").text
        assert is_near(value(said[0]), tuple(shown(e) for _, e in sorted(equations(found, re.sub("[^xyz]", "", found)).items()))), f"{key}: it's {found}"
    elif what == "free":
        ours, theirs = equations(said[0], "xy"), equations(run(f"gauss({about})").text, "xy")
        assert all(is_near(value(ours[n], {"z": z}), compile_real(expr(theirs[n]))({"z": z})) for n in "xy" for z in (0, 1.7)), key
    elif what == "letters":
        world = {"p": 2.3, "q": 0.9}
        assert is_near(value(said[0], world), compile_real(expr(about))(world)), key
    elif what == "parts":
        whole, apart = compile_real(expr(about)), run(f"apart({about})").text
        assert re.search(r"`(.+)`", problem) and all(is_near(value(s, {"x": x}), whole({"x": x})) for s in (said[0], INLINE.findall(problem)[0]) for x in (0.3, 4.1, -5.7)), key
        assert said[0].count("frac{") == apart.count("/"), f"{key}: it's {apart}"
    elif key == "27.6":  # a curve through three points
        assert all(is_near(value(said[0].split("=")[1], {"x": x}), y) for x, y in map(value, INLINE.findall(problem)[-3:])), key
    else:
        assert is_near(value(said[0]), shown(line)), f"{key}: it's {shown(line)}"


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    _, body = parse_front_matter(path.read_text(encoding="utf-8"))
    problems, answers = (dict(ITEM.findall(part)) for part in ANSWERS.search(re.sub(r"```graph.*?```", "", body, flags=re.S)).groups())
    assert problems.keys() == answers.keys() and len(problems) >= 7
    for number, problem in problems.items():
        check_practice(f"{number_of(path)}.{number}", problem, answers[number])


def test_every_line_is_used():
    assert len(LINES) == sum(len(ITEM.findall(p.read_text(encoding="utf-8").split("## Practice")[1].split(":::solution")[0])) for p in LESSONS)


def test_the_checks_can_fail():
    for key, problem, answer in [("27.1", "?", "$`(2, 4, 3)`$"), ("28.1", "?", r"$`\begin{bmatrix}2 & 1 & \mid & 5 \\ 1 & 3 & \mid & -1\end{bmatrix}`$"), ("29.4", "?", "$`x = 5 + 2z, y = 3 + z`$"), ("31.1", "?", r"$`\begin{bmatrix}2 & 4 \\ 16 & 22\end{bmatrix}`$"),
                                 ("33.5", "?", "$`-1`$"), ("34.4", "?", "Yes."), ("37.2", r"$`\frac{1}{x(x + 1)}`$", r"$`\frac{1}{x} + \frac{1}{x + 1}`$"), ("37.2", r"$`\frac{1}{x(x + 1)}`$", r"$`\frac{1}{x(x + 1)}`$")]:
        with pytest.raises(AssertionError):
            check_practice(key, problem, answer)
    for lesson, tex in [(27, "x + y + z = 7"), (31, r"A(BC) = (AC)B"), (31, "AB = BA"), (32, r"R = \begin{bmatrix}\cos\theta & \sin\theta \\ \sin\theta & \cos\theta\end{bmatrix}"), (33, r"\det(A + B) = \det A + \det B"), (34, "(AB)^{-1} = A^{-1}B^{-1}"), (35, "(ad - bc)x = pd + bq")]:
        with pytest.raises(AssertionError):
            check_equation(tex, lesson)
