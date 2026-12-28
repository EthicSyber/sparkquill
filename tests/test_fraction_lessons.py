"""The lessons about fractions are right: every calculation, every picture and every answer is worked out again.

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

UNIT = range(16, 32)
LESSONS = {int(p.name[:2]): p for p in ARITHMETIC if int(p.name[:2]) in UNIT}


def whole_text(lesson: int) -> str:
    return LESSONS[lesson].read_text(encoding="utf-8")


#: How many calculations with numbers on both sides each lesson has at least.
COUNT = {16: 5, 17: 7, 18: 12, 19: 10, 20: 9, 21: 17, 22: 11, 23: 6, 24: 11, 25: 19, 26: 19, 27: 18, 28: 12, 29: 17, 30: 16, 31: 10}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_calculation_is_right(lesson):
    assert count_true(LESSONS[lesson]) >= COUNT[lesson], lesson


def test_the_reader_knows_mixed_numbers():
    assert value(r"4\frac{1}{5} - 1\frac{3}{5}") == F(13, 5) and value(r"2 \times 1\frac{1}{2}") == 3 and value(r"\frac{\frac{3}{4}}{\frac{1}{8}}") == 6
    assert value(r"(\frac{1}{2})^{2}") == F(1, 4) and value(r"\frac{84 \div 42}{126 \div 42}") == F(2, 3)


# --- the pictures and the tables -------------------------------------------------------------

BAR = re.compile(r"^polygon \(0, ([\d.]+)\) \(([\d.]+), [\d.]+\)")


def bars(graph: str) -> list[tuple[int, F, str]]:
    """The bars of a picture: how many parts, how much is filled, and the words next to it."""
    found = []
    for y, words in re.findall(r'^text \(13\.8, ([\d.]+)\) "(.+)"', graph, re.M):
        low = f"{float(y) - .5:g}"
        filled = next((F(m[2]) for m in map(BAR.match, graph.splitlines()) if m and m[1] == low), F(0))
        cuts = {F(x) for x in re.findall(rf"^segment \(([\d.]+), {re.escape(low)}\) \(\1, ", graph, re.M)} | {F(0), F(12), filled}
        found.append((len(cuts) - 1, filled / 12, words))
    return found


#: What the pictures with bars show: the parts, and how many are filled.
BARS = {16: [(4, 3), (2, 1), (3, 1), (8, 1)], 18: [(4, 4), (4, 3)], 19: [(2, 1), (4, 2), (8, 4)], 21: [(8, 7), (9, 8)], 22: [(7, 5)], 23: [(2, 1), (3, 1), (6, 0)], 24: [(6, 3), (6, 2), (6, 5)],
        26: [(4, 3)], 31: [(3, 2), (6, 3)]}


@pytest.mark.parametrize("lesson", BARS)
def test_the_bars(lesson):
    found = [b for graph in re.findall(r"```graph\n(.+?)```", whole_text(lesson), re.S) for b in bars(graph)]
    assert [n for n, _, _ in found] == [n for n, _ in BARS[lesson]]
    for (n, filled, words), (_, k) in zip(found, BARS[lesson]):
        assert abs(filled - F(k, n)) < F(1, 1000)
        if "/" in words:
            top, low = map(int, words.split("/"))
            assert F(top, low) == F(k, n)


def test_the_tables():
    for fraction, division, number in tables(LESSONS[17])[0][1:]:
        assert F(fraction) == int(number) and [int(v) for v in division.split(" ÷ ")] == [int(v) for v in fraction.split("/")]
    for by, _, example in tables(LESSONS[20])[0][1:]:
        assert int(example.split(":")[0]) % int(by) == 0
    for number, turned, one in tables(LESSONS[30])[0][1:]:
        assert F(number.split("= ")[-1]) * F(turned) == int(one)
    assert all((sum(map(int, str(n))) - n) % 9 == 0 for n in range(2000)) and 5112 % 9 == 0


def test_the_pitfalls():
    assert F(1 + 2, 2 + 2) != F(1, 2) and F(2 + 5, 2 + 7) == F(7, 9) != F(5, 7) and F(2, 5) < F(1, 2)
    assert F(3, 2) * F(7, 3) != 2 + F(1, 6) and math.gcd(84, 126) == 42 and math.lcm(12, 15) == 60
    assert sum(F(1, 2 ** k) for k in range(1, 5)) == F(15, 16) and 2 - 2 * F(3, 4) == F(1, 2) == F(2, 3) * F(3, 4)


# --- the practice problems ---------------------------------------------------------------

def chain(n: int) -> F:
    return math.prod((F(k, k + 1) for k in range(1, n)), start=F(1))


def first(fits) -> int:
    return next(n for n in range(1, 2000) if fits(n))


def named(top: int, low: int) -> str:
    return rf"\frac{{{top}}}{{{low}}}"


#: For each lesson: the number or the statement that the answer starts with.
PRACTICE = {
    16: [F(3, 8), 1 - F(3, 8), F(2, 5), F(12, 25), F(1, 4 * 6), F(7, 24), max(F(1, 6), F(1, 5)), first(lambda n: F(n, 9) == 1), F(1, 3) / 2],
    17: [F(5, 8), 15 // 5, F(4, 7), 1, F(1, 5) + F(1, 5), 1 - F(1, 6), first(lambda n: F(n, 4) == 3), first(lambda n: F(n, 5) == 4), F(9, 4)],
    18: [F(9, 4), F(23, 6), F(30, 5), F(100, 9), 1 + F(2, 3), 4 + F(5, 8), 10 + F(1, 2), 45 // 8, F(135, 60)],
    19: [first(lambda n: F(n, 12) == F(1, 3)), first(lambda n: F(n, 20) == F(2, 5)), first(lambda n: F(n, 42) == F(5, 6)), first(lambda n: F(12, n) == F(3, 8)), first(lambda n: F(n, 100) == F(7, 10)),
         first(lambda n: F(n, 9) == 2), first(lambda n: F(n, 8) == F(3, 4)), named(first(lambda n: F(n, 15) == F(2, 3)), 15), F(5, 12) * 60],
    20: [*(named(F(a, b).numerator, F(a, b).denominator) for a, b in ((6, 10), (15, 25), (24, 36), (18, 45), (70, 400))), F(48, 16), named(7, 12), max(n for n in range(1, 41) if 40 % n == 56 % n == 0), F(35, 84)],
    21: [rf"{named(a, b)} {'<' if F(a, b) < F(c, d) else '>' if F(a, b) > F(c, d) else '='} {named(c, d)}"
         for a, b, c, d in ((4, 9, 7, 9), (2, 11, 2, 7), (11, 10, 19, 20), (2, 3, 3, 5), (4, 10, 6, 15), (5, 8, 7, 12))]
        + [max(F(1, 2), F(3, 7), F(5, 9)), min(F(2, 3), F(3, 5), F(7, 10)), next(F(n, 8) for n in range(9) if F(1, 4) < F(n, 8) < F(1, 2))],
    22: [F(3, 11) + F(5, 11), F(8, 9) - F(4, 9), F(3, 10) + F(5, 10), F(11, 12) - F(5, 12), F(4, 5) + F(3, 5), 1 - F(4, 7), 4 - F(1, 6), F(1 + 4 + 7, 9), F(7, 8) - F(5, 8)],
    23: [*(first(lambda n, group=group: all(n % k == 0 for k in group)) for group in ((2, 5), (6, 9), (4, 16), (8, 12), (2, 3, 4))), F(3, 5) * 20, F(5, 6) * 18, F(4, 9) * 18, first(lambda n: n % 6 == n % 8 == 0)],
    24: [F(1, 4) + F(1, 2), F(1, 3) + F(2, 5), F(3, 4) - F(2, 3), F(1, 6) + F(3, 10), F(7, 8) - F(5, 12), F(4, 5) + F(2, 3), F(1, 2) + F(1, 3) + F(1, 6), F(1, 4) + F(2, 5), 1 - F(1, 4) - F(2, 5)],
    25: [F(16, 5) + F(13, 5), F(3, 2) + F(7, 3), F(11, 4) + F(7, 4), F(41, 6) - F(25, 6), F(21, 4) - F(11, 4), 7 - F(11, 3), F(7, 2) - F(5, 3), F(33, 4) - F(5, 2), F(7, 4) + F(2, 3)],
    26: [35 // 5, F(2, 3) * 24, F(5, 8) * 72, F(7, 10) * 200, 4 * F(3, 5), F(3, 4) * 10, first(lambda n: F(2, 5) * n == 18), 27 - F(4, 9) * 27, first(lambda n: F(3, 8) * n == 21)],
    27: [F(1, 4) * F(1, 3), F(2, 5) * F(3, 7), F(3, 4) * F(2, 9), 5 * F(2, 15), F(2, 3) ** 2, F(5, 2) * F(4, 5), F(4, 3) * F(5, 4), F(3, 4) * F(2, 3), F(3, 4) / 2],
    28: [F(5, 6) * F(6, 11), F(4, 9) * F(3, 8), F(10, 21) * F(14, 25), F(7, 12) * 18, F(9, 16) * F(8, 27), F(2, 3) * F(3, 5) * F(5, 7), F(12, 5) * F(5, 8), 48 * F(5, 6) * F(3, 8), chain(100)],
    29: [4 / F(1, 2), 2 / F(1, 5), F(6, 7) / F(2, 7), F(3, 4) / F(1, 8), F(8, 9) / 4, F(1, 3) / 2, F(5, 6) / F(1, 3), 6 / F(3, 4), F(1, 2) / F(1, 10)],
    30: [1 / F(4, 9), F(1, 6), 1 / F(7, 3), F(2, 5) / F(3, 4), F(9, 10) / F(3, 5), F(7, 8) / 14, F(9, 2) / F(3, 4), 12 / F(3, 5), F(9, 4) * 2],
    31: [F(3, 4) + F(3, 2), F(2, 3) / 4 * 6, F(3, 2) // F(1, 5), 36 - F(36, 4), 80 * F(3, 5) * F(2, 3), 200 / F(5, 8), 1 - F(1, 3) - F(2, 5), 1 / (F(1, 3) + F(1, 6)), first(lambda n: n - F(n, 2) - F(1, 2) == 3)],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_practice_answer_is_right(lesson):
    _, body = parse_front_matter(whole_text(lesson))
    problems, answers = (dict(ITEM.findall(part)) for part in ANSWERS.search(body).groups())
    assert [*problems] == [*answers] == [str(k + 1) for k in range(len(PRACTICE[lesson]))]
    for right, answer in zip(PRACTICE[lesson], answers.values()):
        said = INLINE.findall(answer)[0]
        assert answer.startswith("$`") and (said == right if isinstance(right, str) else value(said) == right), (right, answer)
        if not isinstance(right, str):
            parts = re.fullmatch(r"\d*\\frac\{(\d+)\}\{(\d+)\}", said)
            assert not parts or math.gcd(int(parts[1]), int(parts[2])) == 1, answer


# --- the math tools ------------------------------------------------------------------------

SHOWN = re.compile(r"`([^`\n]+)` \(\[try it\]\(/math#([^)]+)\)\)")

#: What each line for the math tools has to answer, worked out above.
TOOLS = {
    16: ["3/4"], 17: ["4"], 18: ["3 2/5", "11/4"], 19: ["3/4 = 3/4"], 20: ["2/3", "42"], 21: ["3/4 < 5/6", "[20/30, 18/30, 21/30]"], 22: ["3/2"], 23: ["12", "[9/12, 10/12]"], 24: ["5/6"], 25: ["13/5"],
    26: ["45", "60"], 27: ["8/15", "7/2"], 28: ["10/9"], 29: ["6"], 30: ["15/14"], 31: ["30", "30"],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_line_for_the_math_tools_works(lesson):
    found = SHOWN.findall(whole_text(lesson))
    assert all(unquote(link) == line for line, link in found)
    assert [run(line).text for line, _ in found] == TOOLS[lesson]
