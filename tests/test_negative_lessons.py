"""The lessons about negative numbers are right: every calculation, every picture and every answer is worked out again.

Nothing here uses the math tools of SparkQuill, except for the last test, so a mistake in a tool can't hide a mistake in a lesson.
"""
import math
import re
from fractions import Fraction as F
from urllib.parse import unquote

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.mathkit import run

from .test_math_lessons import ANSWERS, ARITHMETIC, INLINE, ITEM
from .texarith import count_true, tables, value

UNIT = range(48, 64)
LESSONS = {int(p.name[:2]): p for p in ARITHMETIC if int(p.name[:2]) in UNIT}


def whole_text(lesson: int) -> str:
    return LESSONS[lesson].read_text(encoding="utf-8")


#: How many calculations with numbers on both sides each lesson has at least.
COUNT = {48: 0, 49: 12, 50: 8, 51: 3, 52: 3, 53: 3, 54: 9, 55: 11, 56: 8, 57: 5, 58: 4, 59: 7, 60: 10, 61: 7, 62: 7, 63: 5}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_calculation_is_right(lesson):
    assert count_true(LESSONS[lesson]) >= COUNT[lesson], lesson


def test_the_reader_knows_distances():
    assert value("|3 - 7|") == 4 and value(r"|-6| + |6|") == 12 and value(r"-2\frac{3}{4}") == F(-11, 4) and value("-3^2") == -9 and value("(-3)^2") == 9


# --- the pictures and the tables -------------------------------------------------------------

#: For each lesson with jumps: where they start, and how far they go.
JUMPS = {51: [(-3, [5]), (4, [-6])], 53: [(3, [-3, -5])], 55: [(-9, [9, 6])], 57: [(0, [-4, -4, -4])]}


@pytest.mark.parametrize("lesson", JUMPS)
def test_the_jumps(lesson):
    graphs = re.findall(r"```graph\n(.+?)```", whole_text(lesson), re.S)
    assert len(graphs) == len(JUMPS[lesson])
    for graph, (at, steps) in zip(graphs, JUMPS[lesson]):
        arcs = [(F(m), F(r)) for m, r in re.findall(r"^curve \((-?[\d.]+) \+ ([\d.]+)cos", graph, re.M)]
        points = [F(p) for p in re.findall(r"^point \((-?[\d.]+), 0\)", graph, re.M)]
        for (middle, half), step in zip(arcs, steps, strict=True):
            assert middle == at + F(step, 2) and half == F(abs(step), 2)
            at += step
        assert points[-1] == at and str(at) in graph.splitlines()[0]


def test_the_points_have_their_own_names():
    for lesson in (48, 49, 50):
        assert all(x == name for x, name in re.findall(r'^point \((-?[\d.]+), 0\) "(.+)"', whole_text(lesson), re.M))


def cells(lesson: int, number: int = 0) -> list[list[str]]:
    return tables(LESSONS[lesson])[number][1:]


def plain(cell: str) -> F:
    """A calculation in a table, such as ``-1 × (-3)``."""
    return value(re.sub(r"(-\d+)(?= ×)", r"(\1)", cell).replace("×", r"\times").replace("÷", r"\div"))


@pytest.mark.parametrize(("lesson", "ask", "answer"), [(52, 0, 3), (52, 2, None), (53, 0, 2), (54, 0, 1), (57, 0, 1), (58, 0, 1), (59, 0, 2), (60, 0, 2)])
def test_the_tables_of_calculations(lesson, ask, answer):
    for row in cells(lesson):
        assert plain(row[ask]) == (int(row[answer]) if answer else abs(int(row[3]))), row


def test_the_other_tables():
    assert all(int(new) - int(old) == int(change) for old, new, change in cells(55))
    for see, write in cells(54, 1):
        assert value(f"10 {see}") == value(f"10 {write}")
    left = [value(line.replace("×", r"\times")) for _, line in cells(61)]
    assert left == [-2 * (3 - 7) ** 2 + 10] * 4
    assert all(int(count) % 2 == (int(answer) < 0) for _, count, answer in cells(60))


# --- the practice problems ---------------------------------------------------------------

def sign(a, b) -> str:
    return f"{a} {'<' if F(a) < F(b) else '>'} {b}"


def first(fits) -> int:
    return next(n for n in range(-300, 300) if fits(n))


#: For each lesson: the number that the answer starts with, or how it's written.
PRACTICE = {
    48: [-7, -15, -12, 30, -4, 3 - 4, -2 + 2, F(-4 - 5, 2), len(range(-3, 4))],
    49: [sign(-3, -8), sign(-5, 1), sign(0, -4), sign(-12, -11), sign("-0.7", "-0.65"), min(-6, 2, -10, 0), max(-15, -3, -7, -20), -1 + 1, max(n for n in range(-99, 99) if n < F("-4.2"))],
    50: [abs(-9), abs(12), -7, -F("-3.5"), -(-20), abs(2 - 8), abs(-6) + abs(6), first(lambda n: abs(n) == 11), max(-7, 5, -1, 6, key=abs)],
    51: [-6 + 4, -2 + 9, 5 + (-3), 3 + (-7), -5 + (-6), -12 + 12, -7 + 0, first(lambda n: -4 + n == 3), -25 + 40],
    52: [-14 + (-9), -40 + 65, -65 + 40, 28 + (-50), 90 + (-35), -120 + (-80), -77 + 77, F("-1.5") + 4, -340 + 520],
    53: [5 - 9, 0 - 6, -3 - 5, 20 - 75, -48 - 12, 100 - 101, F("2.5") - 4, first(lambda n: 6 - n == -2), 45 - 80],
    54: [8 - (-3), -6 - (-10), -10 - (-6), 0 - (-5), -4 - 9, -7 - (-7), 12 + (-20), F("1.5") - F("-2.5"), first(lambda n: 3 - n == 9)],
    55: [abs(-4 - 7), abs(-12 + 5), abs(0 + 8), F("1.5") - F("-2.5"), 2 - (-6), -5 - 3, -11 - (-7), 9 - (-3), first(lambda n: n - 8 == -3)],
    56: [4 - 9 + 6, -5 + 12 - 8 + 3, -2 - 3 - 4, 25 - 14 - 25 + 10, 7 - (-3) - 15, -8 + (-2) - (-6), 1 - 2 + 3 - 4 + 5 - 6, F("0.5") - 2 + F("1.5"), 12 - 5 + 8 - 9 + 3],
    57: [5 * (-3), (-7) * 6, -1 * 15, 0 * (-9), 8 * F("-0.5"), (-12) * 10, 4 * (-6) + 30, first(lambda n: 6 * n == -42), 8 * (-3)],
    58: [(-4) * (-6), (-9) * 7, (-1) * (-1), F("-0.5") * (-8), (-2) * (-3) * (-4), 5 * (-1) * (-2) * 3, -6 + (-5), first(lambda n: -8 * n == 56), math.prod([-1] * 7)],
    59: [F(-20, 4), F(45, -9), F(-56, -7), F(0, -6), F(-7, 2), F((-6) * (-4), -3), F(-18, -6), F(-6 + 3 - 9, 3), F(-15, 5)],
    60: [(-5) ** 2, -(5 ** 2), (-3) ** 3, (-1) ** 100, (-10) ** 3, F("-0.5") ** 2, -((-2) ** 2), (-4) ** 2 - 4 ** 2, first(lambda n: n * n == 81)],
    61: [8 + 2 * (-5), -3 * 4 - 6, 10 - 2 * (-3), (2 - 9) * (-2), -(4 ** 2) + 20, (-4) ** 2 + 20, F(3 - 15, 2 - (-4)), F(-20, -5) - 3 * 2, (-3) ** 2 + 5 * (-3)],
    62: [-F(1, 5) - F(3, 5), F(1, 3) - F(1, 2), -F(3, 8) * F(4, 9), F(5, 6) / F(1, 3), F("-2.4") + F("0.9"), F("-0.3") * F("-0.2"), -F(3, 2) - F(9, 4), min(range(-20, 0), key=lambda n: abs(n - F("-7.38"))), math.floor(F("-1.2"))],
    63: [-5 + 8 - 6, -60 + 200 - 175, 4 - 7 + 2, 6 * 4 + 10 * (-1), F(-8 - 7, 5), -3 + 2 - 1 - 4, 2400 - (-150), (-4) * (-1200), first(lambda n: 6 + n == -10)],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_practice_answer_is_right(lesson):
    _, body = parse_front_matter(whole_text(lesson))
    problems, answers = (dict(ITEM.findall(part)) for part in ANSWERS.search(body).groups())
    assert [*problems] == [*answers] == [str(k + 1) for k in range(len(PRACTICE[lesson]))]
    for right, answer in zip(PRACTICE[lesson], answers.values()):
        said = INLINE.findall(answer)[0]
        assert answer.startswith("$`") and (said == right if isinstance(right, str) else value(said) == right), (right, answer)


# --- the math tools ------------------------------------------------------------------------

SHOWN = re.compile(r"`([^`\n]+)` \(\[try it\]\(/math#([^)]+)\)\)")

#: What each line for the math tools has to answer, worked out above.
TOOLS = {
    48: ["minus twelve"], 49: ["-2 > -9"], 50: ["5", "5"], 51: ["2"], 52: ["137"], 53: ["-5", "-45"], 54: ["4"], 55: ["15"], 56: ["-3", "-3"], 57: ["-12"], 58: ["-30"], 59: ["-12", "-2"], 60: ["-32"],
    61: ["-22"], 62: ["-1/4", "-1.25"], 63: ["-145"],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_line_for_the_math_tools_works(lesson):
    found = SHOWN.findall(whole_text(lesson))
    assert all(unquote(link) == line for line, link in found)
    assert [run(line).text for line, _ in found] == TOOLS[lesson]
