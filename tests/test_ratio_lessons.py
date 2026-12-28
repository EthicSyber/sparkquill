"""The lessons about ratios and percentages are right: every calculation, every table, every picture and every answer is worked out again.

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

UNIT = range(64, 80)
LESSONS = {int(p.name[:2]): p for p in ARITHMETIC if int(p.name[:2]) in UNIT}


def whole_text(lesson: int) -> str:
    return LESSONS[lesson].read_text(encoding="utf-8")


#: How many calculations with numbers on both sides each lesson has at least.
COUNT = {64: 4, 65: 2, 66: 13, 67: 11, 68: 5, 69: 6, 70: 7, 71: 7, 72: 13, 73: 3, 74: 6, 75: 4, 76: 8, 77: 13, 78: 4, 79: 3}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_calculation_is_right(lesson):
    assert count_true(LESSONS[lesson]) >= COUNT[lesson], lesson


def test_equal_ratios():
    """Two ratios with an equals sign between them are the same."""
    found = [(a, b, c, d) for n in UNIT for a, b, c, d in re.findall(r"(\d+) : (\d+) = (\d+) : (\d+)", whole_text(n))]
    assert found and all(F(int(a), int(b)) == F(int(c), int(d)) for a, b, c, d in found)


# --- the tables and the pictures -------------------------------------------------------------

def cells(lesson: int, number: int = 0) -> list[list[str]]:
    return tables(LESSONS[lesson])[number][1:]


def plain(cell: str) -> F:
    """A number or a calculation in a table, such as ``0.3 × 200``, ``3/4``, ``1,000`` or ``12.5%``."""
    cell = re.sub(r"(\d+)/(\d+)", r"\\frac{\1}{\2}", cell)
    return value(cell.replace("×", r"\times").replace("÷", r"\div").replace("%", r"\%"))


def test_tables_of_ratios():
    parts = cells(64)
    assert [F(int(n), 5) for _, n, _ in parts] == [plain(share) for *_, share in parts]
    assert all((F(red), F(yellow)) == (2 * F(k), 3 * F(k)) for red, yellow, k in cells(65))
    assert all(int(n) * 15 == int(euros) for _, n, euros in cells(66)) and sum(int(euros) for *_, euros in cells(66)) == 90
    assert all(F(euros) / F(pizzas) == 8 for pizzas, euros, _ in cells(68))
    assert all(F(a) * F(b) == F(c) == 24 for a, b, c in cells(69))
    meters = {"cm": F(1, 100), "mm": F(1, 1000), "m": 1, "km": 1000}
    for paper, outside in cells(70):
        a, b = (F(n) * meters[u] for n, u in (c.split() for c in (paper, outside)))
        assert b == 50000 * a


def test_tables_of_percentages():
    assert all(plain(a) == plain(b) for a, b in cells(71) + cells(72))
    assert all(F(euros) == plain(p) * 80 for p, euros, _ in cells(73))
    assert all(plain(p) == F(int(sold), int(of)) for _, sold, of, p in cells(74))
    assert all(F(seats) == plain(p) * 200 for p, seats, _ in cells(75))
    for _, _, line in cells(75, 1):
        left, right = line.split("=")
        assert plain(left) == plain(right)
    for change, left, factor in cells(76):
        p, way = change.split()
        assert plain(left) == F(factor) == 1 + (plain(p) if way == "more" else -plain(p))
    for changes, factors, together, altogether in cells(77):
        each = [plain(f) for f in factors.split(" × ")]
        said = [(-1 if way in ("down", "off") else 1) * plain(p) for p, way in (c.split() for c in changes.split(", "))]
        assert each == [1 + p for p in said] and math.prod(each) == F(together)
        assert altogether == "no change" and F(together) == 1 or (lambda p, way: F(together) - 1 == plain(p) * (-1 if way == "less" else 1))(*altogether.split())
    before, now = (value(c.replace("%", r"\%")) for c in cells(79)[1][1:])
    assert (before, now) == (F(1, 10000), F(2, 10000))


def test_the_table_of_interest():
    money = [F(1000) * F("1.03") ** k for k in range(4)]
    for (year, have, got), exact in zip(cells(78), money, strict=True):
        assert have == f"{float(round(exact, 2)):.2f}" and (not got or F(got) == F(have) - round(money[int(year) - 1], 2))
    assert round(1.05 ** 40, 2) == 7.04 and [round(math.log(2) / math.log(1 + p / 100)) for p in (3, 6)] == [23, 12]


def test_the_bars():
    for lesson, shares in ((66, [F(2, 5)]), (71, [F(1, 2), F(1, 4), F(1, 5), F(1, 10)])):
        graph = re.search(r"```graph\n(.+?)```", whole_text(lesson), re.S)[1]
        ends = [F(x) / 12 for x in re.findall(r"^polygon \(0, [\d.]+\) \(([\d.]+),", graph, re.M)]
        assert ends == shares
        if lesson == 71:
            assert [plain(p) for p in re.findall(r'"(\d+%)"', graph)] == shares


# --- the practice problems ---------------------------------------------------------------

def ratio(*vs) -> str:
    """The shortest ratio, found by trying."""
    vs = [F(v) for v in vs]
    k = next(F(1, d) for d in range(5000, 0, -1) if all((v * 60 / d).denominator == 1 for v in vs))
    return " : ".join(str(v * 60 * k) for v in vs)


#: For each lesson: the number that the answer starts with, or how it's written.
PRACTICE = {
    64: ["5 : 4", "4 : 5", "3 : 7", F(4, 4 + 5), F(1, 1 + 7), F(5, 2 + 3 + 5), ratio(F(2, 5), F(3, 5)), F(5, 2), ratio(7, 10 - 7)],
    65: [ratio(10, 15), ratio(24, 8), ratio(42, 56), ratio("0.3", "1.2"), ratio(F(1, 3), F(1, 2)), ratio(20, 30, 50), ratio(40, 120), F(6, 2) * 5, F(200, 4) * 3],
    66: [F(40, 8) * 3, F(40, 8) * 5, F(72, 9) * 6, F(20, 5) * 2, F(2, 5), F(100, 10) * 3, F(18, 2) * 5, F(15, 7 - 4) * 11, F(180, 6) * 3],
    67: [F(45, 5), F(7, 4), F(240, 4), F(90, 6), 4 / F("2.5"), F("4.5") / 3, min(F("2.7") / 3, F(4, 5)), min(F("1.2") / F("0.5"), 3 / F("1.5")), max(F(200, 5), F(270, 6))],
    68: [F(36, 4) * 7, F(8, 5) * 3, F(45, 3) * 8, F(6, 4) * 10, F(6, 100) * 350, F(30, 9) * 6, F(250, 20) * 50, 3, 10 + 4 * 3],
    69: [F(3 * 8, 4), F(6 * 5, 2), F(50 * 3, 75), F(12 * 5, 6), F(20 * 15, 25), F(20 * 18, 24), F(6, 5) * 8, F(5 * 6, 8), 40],
    70: [F(6 * 100, 100), F(25000, 100), F(8 * 25000, 100000), F(3 * 200000, 100000), F(400, 50), F(15 * 100000, 300000), F(9 * 50, 100), F(36, 4), F(2 * 100000, 4)],
    71: [F(37, 100), F(9, 10), F(11, 20), F(13, 50), F(3, 4), F(1, 5), 1 - F(45, 100), 1 - F(20, 100) - F(35, 100), F(300, 200)],
    72: [F(62, 100), F(7, 100), F(230, 100), F("0.09"), F("0.4"), F(7, 25), F(3, 8), r"\frac{9}{20}", r"\frac{1}{40}"],
    73: [F(350, 10), F(64, 4), F(7 * 200, 100), F(30 * 45, 100), F(120 * 60, 100), F("0.5") * 4, F(48 * 50, 100), F(5 * 640, 100), 42 * F("1.1")],
    74: [F(8, 32), F(27, 90), F(3, 60), F(18, 48), F(45, 36), F(7, 20), F(60, 400), F(250 - 90, 250), F(round(100 / 6), 100)],
    75: [7 / F("0.1"), 34 / F("0.5"), 15 / F("0.2"), 12 / F("0.04"), 90 / F("1.5"), 5 / F("0.125"), 18 / F("0.75"), 56 / F("0.7"), 96 / F("1.2")],
    76: [F(60, 50) - 1, F(150, 200) - 1, F(90, 40) - 1, F(24, 25) - 1, 300 * F("1.12"), 80 * F("0.85"), 45 * 3, F(4300, 4000) - 1, 750 * F("0.8")],
    77: [200 * F("1.1") * F("0.9"), 80 * F("1.5") * F("1.25"), 1000 * F("0.8") * F("0.95"), F("1.3") * F("0.7") - 1, F("0.6") * F("0.5") - 1, F("1.6") * F("0.75") - 1, F(2 ** 3 - 1), 1 / F("0.4") - 1, 1 - 1 / F("1.25")],
    78: [500 * F("0.02"), 2400 * F("0.05"), 800 * F("0.015"), 200 * F("1.1") ** 2, 1000 * F("1.04") ** 2, 100 * 2 ** 5, F(36, 1200), 45 / F("0.03"), 500 * F("1.1") ** 3],
    79: [3 - 2, F(3, 2) - 1, 40 - 32, F(3, 1000), F(4, 2), F(30 + 10, 40 + 60), F(15, 10) - 1, 1 - F(104, 130), 4 / F("0.625")],
}
#: The answers that are asked for in percent.
IN_PERCENT = {71: range(9), 72: range(3, 7), 74: range(9), 76: (0, 1, 2, 3, 7), 77: range(3, 9), 78: (6,), 79: (1, 3, 5, 6, 7)}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_practice_answer_is_right(lesson):
    _, body = parse_front_matter(whole_text(lesson))
    problems, answers = (dict(ITEM.findall(part)) for part in ANSWERS.search(body).groups())
    assert [*problems] == [*answers] == [str(k + 1) for k in range(len(PRACTICE[lesson]))]
    for i, (right, answer) in enumerate(zip(PRACTICE[lesson], answers.values())):
        said = INLINE.findall(answer)[0]
        assert answer.startswith("$`") and (said == right if isinstance(right, str) else value(said) == right), (right, answer)
        assert (r"\%" in said) == (i in IN_PERCENT.get(lesson, ())), answer


# --- the math tools ------------------------------------------------------------------------

SHOWN = re.compile(r"`([^`\n]+)` \(\[try it\]\(/math#([^)]+)\)\)")

#: What each line for the math tools has to answer, worked out above.
TOOLS = {
    64: ["2 : 3"], 65: ["2 : 3", "1 : 8"], 66: ["[24, 36]"], 67: ["0.32"], 68: ["56"], 69: ["8"], 70: ["3500"], 71: ["72%"], 72: ["62.5%", "7/20"], 73: ["12", "170"], 74: ["85%"], 75: ["200"],
    76: ["15%", "624"], 77: ["480"], 78: ["1159.27"], 79: ["25%", "60%"],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_line_for_the_math_tools_works(lesson):
    found = SHOWN.findall(whole_text(lesson))
    assert all(unquote(link) == line for line, link in found)
    assert [run(line).text for line, _ in found] == TOOLS[lesson]
