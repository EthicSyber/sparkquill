"""The lessons about decimals are right: every calculation, every picture and every answer is worked out again.

Nothing here uses the math tools of SparkQuill, except for the last test, so a mistake in a tool can't hide a mistake in a lesson.
"""
import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction as F
from urllib.parse import unquote

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.mathkit import run

from .test_math_lessons import ANSWERS, ARITHMETIC, INLINE, ITEM
from .texarith import count_true, tables, value

UNIT = range(32, 48)
LESSONS = {int(p.name[:2]): p for p in ARITHMETIC if int(p.name[:2]) in UNIT}


def whole_text(lesson: int) -> str:
    return LESSONS[lesson].read_text(encoding="utf-8")


#: How many calculations with numbers on both sides each lesson has at least.
COUNT = {32: 1, 33: 6, 34: 7, 35: 0, 36: 6, 37: 10, 38: 8, 39: 10, 40: 3, 41: 5, 42: 7, 43: 12, 44: 5, 45: 7, 46: 3, 47: 13}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_calculation_is_right(lesson):
    assert count_true(LESSONS[lesson]) >= COUNT[lesson], lesson


def rounded(number: str, places: int) -> str:
    """A number rounded as in the lessons, with its zeros."""
    return str(Decimal(number).quantize(Decimal(1).scaleb(-places), ROUND_HALF_UP))


def digits(top: int, low: int, many: int) -> str:
    """The first digits after the point of top/low, cut off."""
    return str(top * 10 ** many // low % 10 ** many).zfill(many)


def is_whole(number: F) -> bool:
    return number.denominator == 1


def ends(number: F) -> bool:
    """Whether the decimal ends: then it's a whole number of some small power of ten."""
    return is_whole(number * 10 ** 12)


# --- the pictures and the tables -------------------------------------------------------------

def test_the_places():
    _, names, row = tables(LESSONS[32])[0]
    assert names[-3:] == ["tenths", "hundredths", "thousandths"] and "".join(row) == "24.375"


def test_the_picture_of_counting_up():
    graph = whole_text(40).split("```graph")[1].split("```")[0]
    assert '"0.35"' in graph and '"6"' in graph and F("13.65") + F("0.35") + 6 == 20


def test_the_picture_with_boxes():
    graph = whole_text(43).split("```graph")[1].split("```")[0]
    assert "polygon (0, 0) (0.3, 0) (0.3, 0.2) (0, 0.2)" in graph and F("0.3") * F("0.2") == F(6, 100)


def test_rounding():
    for place, digit, result in tables(LESSONS[35])[0][1:]:
        places = ["ones", "tenths", "hundredths", "thousandths"].index(place)
        assert rounded("14.2857142", places) == result and "2857142"[places] == digit
    assert rounded("2.96", 1) == "3.0" and rounded("7.449", 0) == "7" and rounded(rounded(rounded("7.449", 2), 1), 0) == "8"


def test_the_old_friends():
    assert all(F(decimal) == F(fraction) for decimal, fraction in tables(LESSONS[36])[0][1:])


@pytest.mark.parametrize(("lesson", "by", "result"), [(37, 8, "0.375"), (44, 4, "1.875")])
def test_long_division(lesson, by, result):
    rows = [[int(v) for v in row] for row in tables(LESSONS[lesson])[0][1:]]
    assert all(have == by * times + left and left < by for have, times, left in rows) and rows[-1][2] == 0
    assert all(b[0] // 10 == a[2] for a, b in zip(rows, rows[1:])) and "".join(str(r[1]) for r in rows) == result.replace(".", "")


@pytest.mark.parametrize(("lesson", "sign", "places"), [(39, 1, 2), (40, -1, 2)])
def test_the_columns(lesson, sign, places):
    rows = [[cell or "0" for cell in row[1:]] for row in tables(LESSONS[lesson])[0]]
    first, second, result = (F(int("".join(row)), 10 ** places) for row in (rows[-3] if sign == 1 else rows[1], rows[-2], rows[-1]))
    assert first + sign * second == result
    if sign == -1:
        assert sum(int(v) * F(10) ** (1 - k) for k, v in enumerate(rows[2])) == first


def test_the_table_for_a_tenth():
    for this, same in tables(LESSONS[41])[0][1:]:
        (a, x), (b, y) = (row.replace("divided by", "/").replace("times", "*").split() for row in (this, same))
        assert {a, b} == {"*", "/"} and F(x) * F(y) == 1


def test_the_units_and_powers():
    assert [F(m) for _, m, _ in tables(LESSONS[42])[0][1:]] == [1000, F(1, 10), F(1, 100), F(1, 1000)]
    assert all(power == f"10^{zeros}" for _, power, zeros in tables(LESSONS[46])[0][1:])
    amounts, prices = tables(LESSONS[47])[0]
    assert all(F(p) / F(a) == F("3.7") for a, p in zip(amounts[1:], prices[1:]))


def test_digits_without_end():
    assert [digits(1, 3, 6), digits(5, 11, 6), digits(1, 6, 4), digits(1, 7, 12)] == ["333333", "454545", "1666", "142857142857"]
    assert [ends(F(1, n)) for n in (8, 40, 12, 50, 7)] == [True, True, False, True, False] and ends(F(3, 12)) and F(5, 11) == F(45, 99)
    assert str(0.1 + 0.2) == "0.30000000000000004"


# --- the practice problems ---------------------------------------------------------------

def sign(a: str, b: str) -> str:
    return f"{a} {'<' if F(a) < F(b) else '>' if F(a) > F(b) else '='} {b}"


def short(number: str) -> str:
    return f"{Decimal(number).normalize():f}"


#: For each lesson: the number that the answer starts with, or how it's written.
PRACTICE = {
    32: ["0.6", "0.009", "52.43", "7.02", "0.09", "3.08", 2 / F("0.1"), F("0.4") / F("0.04"), "0.003"],
    33: [short("6.40"), short("0.0500"), short("10.10"), short("003.070"), short("20.00"), (F("4.2") - 4) * 100, "9.00", F("0.3") * 100, 1],
    34: [*(sign(a, b) for a, b in (("0.7", "0.65"), ("4.09", "4.1"), ("12.5", "12.50"), ("0.099", "0.1"), ("5.6", "6.05"))), max("2.3", "2.03", "2.29", "2.299", key=F), min("0.5", "0.45", "0.405", "0.54", key=F),
         (F("1.2") + F("1.3")) / 2, sum(F("7.1") < F(n, 100) < F("7.2") for n in range(1000))],
    35: [rounded("6.382", 1), rounded("0.0758", 2), rounded("49.5", 0), rounded("5.997", 2), rounded("0.04", 1), next(F(n, 1000) for n in range(9999) if rounded(f"{n / 1000:.3f}", 1) == "3.4"),
         next(n for n in range(9) if 4 * n >= 14.7), F(5) // F("0.8"), rounded("1.4499", 0)],
    36: [F("0.9"), F("0.6"), F("0.08"), F("0.45"), F("0.625"), F("3.25"), F("1.002"), F("0.75") * 40, F("0.2") * 35],
    37: [F(9, 10), F(4, 5), F(11, 20), F(3, 100), F(7, 8), F(9, 4), F(9, 4), max(F(2, 5), F("0.45"), F(3, 8)), F(13, 20)],
    38: [digits(2, 3, 1), digits(2, 11, 2), digits(5, 6, 9)[-1], F(5, 9), F(12, 99), F(6, 9), sum(map(ends, (F(1, 16), F(1, 15), F(6, 15), F(7, 25), F(1, 9)))), rounded("0.666666", 2), digits(5, 11, 20)[-1]],
    39: [F("0.4") + F("0.5"), F("0.8") + F("0.6"), F("3.7") + F("2.45"), 15 + F("0.86"), F("7.99") + F("4.99"), F("0.075") + F("0.25"), F("6.25") + F("3.4") + F("1.75"), F("99.95") + F("0.05"),
         F("3.49") + F("4.8") + F("0.65")],
    40: [F("0.9") - F("0.4"), 6 - F("0.2"), F("3.5") - F("1.8"), F("8.4") - F("2.75"), 1 - F("0.01"), F("15.03") - F("14.97"), F("0.5") - F("0.125"), F("5.1") - F("2.6"), 50 - F("27.85")],
    41: [F("48.2"), F("0.07") * 100, 1500, F("63.4") / 10, F(7, 100), F("0.9") / 10, 350 * F("0.01"), F("4.2") / F("0.1"), F("3.5") / 100],
    42: [F("3.4") * 1000, F(65, 100), F("0.25") * 1000, F(4500, 1000), F(7, 10), F("2.5") * 60, F(12, 60), F("1.8") / F("0.03"), F("0.75") * 1000 - 180],
    43: [F("0.4") * F("0.6"), 7 * F("0.8"), F("0.03") * F("0.2"), F("1.5") ** 2, F("2.5") * F("0.8"), F("3.14") * 20, F("0.1") ** 3, F("3.6") * F("0.24"), F("7.8") * F("0.35")],
    44: [F("8.4") / 2, F("9.6") / 3, F("7.2") / 6, F("0.45") / 9, F(5, 4), F("16.1") / 7, F("1.5") / 8, F("4.2") / 12, rounded("8.33333", 2)],
    45: [4 / F("0.5"), F("0.9") / F("0.3"), F("2.4") / F("0.06"), 7 / F("0.2"), F("0.63") / F("0.9"), F("1.44") / F("1.2"), F("0.5") / F("0.8"), F("8.64") / F("0.24"), F("3.92") / F("1.4")],
    46: [F("4.7") * 10 ** 6, F("0.6") * 10 ** 9, 3 * 10 ** 4, F("2.05") * 10 ** 6, F(6, 1000), len("800000") - 1, len("37000") - 1, "0.0004".index("4") - 1, F("5.4") * 10 ** 6 / 3],
    47: [32 * F("1.75"), F("3.4") / F("2.5"), F("8.4") * F("5.5"), 20 - 4 * F("3.8"), F(25, 250), F("6.5") * F("3.4"), min(F("5.2") / F("0.4"), F("3.4") / F("0.25")), (12 - F("7.5")) / F("0.09"), F("2.4") // F("0.35")],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_practice_answer_is_right(lesson):
    _, body = parse_front_matter(whole_text(lesson))
    problems, answers = (dict(ITEM.findall(part)) for part in ANSWERS.search(body).groups())
    assert [*problems] == [*answers] == [str(k + 1) for k in range(len(PRACTICE[lesson]))]
    for right, answer in zip(PRACTICE[lesson], answers.values()):
        said = INLINE.findall(answer)[0]
        assert answer.startswith("$`") and (said == right if isinstance(right, str) else value(said) == right), (right, answer)
        assert lesson != 36 or "." not in said
        assert lesson != 37 or "frac" not in said


# --- the math tools ------------------------------------------------------------------------

SHOWN = re.compile(r"`([^`\n]+)` \(\[try it\]\(/math#([^)]+)\)\)")

#: What each line for the math tools has to answer, worked out above.
TOOLS = {
    32: ["20 + 4 + 0.3 + 0.07 + 0.005", "zero point zero five"], 33: ["2.1 = 2.1"], 34: ["0.8 > 0.45"], 35: ["14.29", "3.0"], 36: ["3/8"], 37: ["0.28", "0.3125"], 38: ["0.4545…", "5/11"], 39: ["16.55"], 40: ["5.65"],
    41: ["375", "3/125"], 42: ["175"], 43: ["0.408"], 44: ["1.875"], 45: ["1.2"], 46: ["3/10", "4.5*10^4"], 47: ["41/20"],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_line_for_the_math_tools_works(lesson):
    found = SHOWN.findall(whole_text(lesson))
    assert all(unquote(link) == line for line, link in found)
    assert [run(line).text for line, _ in found] == TOOLS[lesson]
