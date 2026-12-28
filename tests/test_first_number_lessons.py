"""The lessons about whole numbers from the ground up are right: every calculation, every table and every answer is worked out again.

Nothing here uses the math tools of SparkQuill, except for the last test, so a mistake in a tool can't hide a mistake in a lesson.
"""
import itertools
import re
from urllib.parse import unquote

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.mathkit import run

from .test_math_lessons import ANSWERS, ARITHMETIC, INLINE, ITEM
from .test_span_lessons import before_practice
from .texarith import count_true, tables, value

UNIT = range(16)
LESSONS = {int(p.name[:2]): p for p in ARITHMETIC if int(p.name[:2]) in UNIT}


def text_of(lesson: int) -> str:
    return before_practice(LESSONS[lesson])


def whole_text(lesson: int) -> str:
    return LESSONS[lesson].read_text(encoding="utf-8")


#: How many calculations with numbers on both sides each lesson has at least.
COUNT = {0: 1, 1: 7, 2: 5, 3: 14, 4: 14, 5: 14, 6: 12, 7: 18, 8: 16, 9: 14, 10: 14, 11: 12, 12: 6, 13: 15, 14: 15, 15: 8}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_calculation_is_right(lesson):
    assert count_true(LESSONS[lesson]) >= COUNT[lesson], lesson


def test_the_reader_finds_a_mistake(tmp_path):
    assert value(r"\frac{8 + 4}{5 - 2}") == 4 and value(r"24 \div 4 \times 2") == 12 and value(r"\sqrt{49} + 2^3") == 15 and value(r"\square + 1") is None
    for tex in ("3 + 4 = 8", r"7089 > 7098", r"38 \times 52 \approx 4000"):
        page = tmp_path / "wrong.md"
        page.write_text(f"$`{tex}`$\n\n## Practice\n\n:::solution Answers\n", encoding="utf-8")
        with pytest.raises(AssertionError):
            count_true(page)


def cells(row: list[str]) -> list[int]:
    return [int(c.replace(",", "")) for c in row if re.fullmatch(r"[\d,]+", c)]


# --- the tables in the text ----------------------------------------------------------------

def test_sums_and_differences_in_columns():
    """Each table is read as numbers again. A row can have more than 9 in a place, after regrouping."""
    found = []
    for lesson in (4, 6):
        for head, *rows in tables(LESSONS[lesson]):
            read = [(row[0], sum(int(c) * 10 ** i for i, c in enumerate(reversed(row[1:])) if c)) for row in rows]
            carried = [n for name, n in read if name == "carried"]
            top, *more, (last, result) = [(name, n) for name, n in read if name != "carried"]
            assert last == "="
            if lesson == 4:
                parts = [top[1], *(n for _, n in more)]
                assert sum(parts) == result
                columns = [sum(n // 10 ** i % 10 for n in parts) for i in range(len(head) - 1)]
                over, carry = 0, 0
                for i, c in enumerate(columns):
                    carry = (c + carry) // 10
                    over += carry * 10 ** (i + 1)
                assert carried == ([over] if over else [])
            else:
                (changed, same), (minus, less) = more
                assert changed == "changed" and top[1] == same and minus == "-" and same - less == result
                assert all(int(a or 0) >= int(b or 0) for a, b in zip(rows[1][1:], rows[2][1:]))
            found.append(result)
    assert found == [868, 933, 3244, 25, 3232]


def test_places_and_groups():
    assert cells(tables(LESSONS[0])[0][1]) == [2, 4, 0, 7]
    for number, thousands, rest in tables(LESSONS[0])[1][1:]:
        assert int(number.replace(",", "")) == int(thousands) * 1000 + int(rest)
    assert 11.5 < 10 ** 6 / 86400 < 11.6 and 31.6 < 10 ** 9 / 86400 / 365.25 < 32


def test_rounding():
    for name, digit, rounded in tables(LESSONS[2])[0][1:]:
        unit = {"ten": 10, "hundred": 100, "thousand": 1000}[name]
        assert int(digit) == 3472 // (unit // 10) % 10 and int(rounded.replace(",", "")) == (3472 + unit // 2) // unit * unit
    assert 389 + 214 == 603 and 34 * 3 == 102


def test_the_times_table():
    whole, hard = tables(LESSONS[8])[:2]
    assert [cells([c.strip("*") for c in row]) for row in whole[1:]] == [[a, *(a * b for b in range(1, 11))] for a in range(1, 11)]
    known = {a for a in range(1, 11) if a in (1, 2, 5, 9, 10)}
    left = {(a, b) for a, b in itertools.combinations_with_replacement(range(1, 11), 2) if not {a, b} & known}
    shown = {(int(row[0].strip("*")), int(b)): int(c) for row in hard[1:] for b, c in zip(hard[0][1:], row[1:]) if c}
    assert set(shown) == left and len(left) == 15 and all(a * b == v for (a, b), v in shown.items())
    assert all(sum(map(int, str(9 * k))) == 9 for k in range(1, 11)) and all((n - 1) * (n + 1) == n * n - 1 for n in range(50))


def test_products_and_quotients():
    lines = [int("".join(row[1:])) for row in tables(LESSONS[10])[0][1:]]
    assert lines == [47, 36, 6 * 47, 30 * 47, 47 * 36] and 438 * 57 % 10 == 6
    left = 0
    for digit, (_, have, times, away, rest) in zip("741", tables(LESSONS[12])[0][1:]):
        left = left * 10 + int(digit)
        assert [left, *divmod(left, 3)] == [int(have), int(times), int(rest)] and int(away) == int(times) * 3
        left = int(rest)
    assert divmod(7384, 6) == (1230, 4) and divmod(500, 7) == (71, 3) and cells(tables(LESSONS[9])[1][1]) == [10, 100, 1000, 100]
    assert [cells(r) for r in tables(LESSONS[14])[0]] == [[*range(1, 13)], [n * n for n in range(1, 13)]] and 2 ** 10 == 1024


# --- the practice problems ---------------------------------------------------------------

def nearest(n: int, unit: int) -> int:
    return min((m for m in range(0, n + unit + 1, unit)), key=lambda m: (abs(m - n), -m))


#: For each lesson: the number or the statement that the answer starts with.
PRACTICE = {
    0: [700, 3000, 6082, 5009, 12340, 1000 // 100, 460 // 10, max(range(1000)), 20 // 2],
    1: ["7089 < 7098", "12000 > 9999", "40 + 7 = 7 + 40", 5000 - 1, min(n for n in range(2000) if len(str(n)) == 4), (20 + 30) // 2,
        max(int("".join(p)) for p in itertools.permutations("3085")), min(int("".join(p)) for p in itertools.permutations("3085") if p[0] != "0"), len(range(11, 15))],
    2: [nearest(86, 10), nearest(1349, 100), nearest(27500, 1000), nearest(995, 10), nearest(40, 100), nearest(612, 100) + nearest(289, 100),
        min(n for n in range(200) if nearest(n, 10) == 80), max(n for n in range(200) if nearest(n, 10) == 80), -(-119 // 50)],
    3: [9 + 7, 38 + 5, 64 + 30, 35 + 48, 6 + 19 + 4 + 1, 58 + 39, 100 - 72, 1000 - 450, sum(range(10))],
    4: [234 + 541, 458 + 327, 676 + 589, 999 + 1, 3805 + 967, 64 + 207 + 1888, 25999 + 4001, next(d for d in range(10) if 40 + d + 38 == 85), 178 + 245 + 96],
    5: [15 - 8, 64 - 20, 91 - 36, 702 - 695, 85 - 49, 1000 - 350, next(n for n in range(200) if n + 45 == 120), next(n for n in range(200) if 90 - n == 62), 2031 - 1988],
    6: [689 - 257, 73 - 48, 620 - 145, 905 - 328, 1000 - 1, 3012 - 875, 10000 - 2468, next(d for d in range(10) if 60 + d - 28 == 35), 412 - 187],
    7: [8 + 8 + 8, 5 * 4, 0, 57, 5 * 9 * 2, 8 * 7, 7 * 9, 4 * 12, 6 * 4 - 4],
    8: [6 * 7, 8 * 4, 9 * 6, 7 * 8, 3 * 8 * 2, 5 * 14, 12 * 9, 49 // 7, 14 * 16],
    9: [830, 20500, 30 * 70, 600 * 5, 20 ** 3, 25 * 12, nearest(78, 10) * nearest(41, 10), len(str(400 * 500)) - len(str(400 * 500).rstrip("0")), 70 * 60],
    10: [6 * 34, 12 * 13, 27 * 45, 63 * 58, 125 * 24, 307 * 52, 99 * 47, 3 * 3, 1080 * 2400],
    11: [72 // 8, 63 // 9, 2400 // 60, 84 // 4, 0, 38 % 5, -(-50 // 8), 50 // 8, next(n for n in range(100) if divmod(n, 6) == (7, 3))],
    12: [96 // 4, 735 // 5, 618 // 6, 2912 // 8, 1000 % 7, 3672 // 12, 868 // 31, len(str(45000 // 9)), 365 // 7],
    13: [5 + 2 * 6, (5 + 2) * 6, 30 - 12 // 3, 18 // 3 * 2, 25 - 10 + 5, 4 * 5 + 3 * 2, 100 - 4 * (3 + 7), (20 + 4) // (2 * 3), 14 // 2],
    14: [6 ** 2, 2 ** 5, 10 ** 4, 1, 3 ** 2 + 4 ** 2, (3 + 4) ** 2, 50 - 2 * 4 ** 2, 9, 13 ** 2],
    15: [14 * 22 - 57, 34 - 8, 540 // 45, 13 * 60 + 15 - (9 * 60 + 40), (3 * 9 + 4 * 2) // 5, 200 - 28 * 7, len(range(0, 61, 5)), next(d for d in range(1, 50) if 35 * d >= 400),
         next(n for n in range(50) if n + n + 8 == 50)],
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
    0: ["40000 + 500 + 7", "one million two hundred thousand thirty-four"], 1: ["4507 < 4570"], 2: ["3500"], 3: ["30"], 4: ["933"], 5: [], 6: [str(5204 - 1768)], 7: ["42"], 8: ["7x"], 9: ["900"],
    10: ["322", "1692"], 11: ["3 rest 2", "8"], 12: ["1230 rest 4"], 13: ["4"], 14: ["12"], 15: ["3982"],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_line_for_the_math_tools_works(lesson):
    found = SHOWN.findall(whole_text(lesson))
    assert all(unquote(link) == line for line, link in found)
    assert [run(line).text for line, _ in found] == TOOLS[lesson]
