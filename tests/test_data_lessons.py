r"""The lessons about data are right: every number, table and answer is worked out again.

Python's own ``statistics`` module does the work here, not SparkQuill's tools, so a mistake in the tools can't hide a mistake in a lesson.
"""
import itertools
import math
import re
import statistics as st
from fractions import Fraction as F
from urllib.parse import unquote

import pytest

from sparkquill.mathkit import run
from sparkquill.mathkit.expr import evalf
from sparkquill.mathkit.graph import parse_graph

from .test_curve_lessons import rounded, table_of
from .test_derivative_lessons import practice
from .test_math_lessons import BLOCK, INLINE, STATISTICS
from .texmath import is_near, value

UNIT = range(0, 16)
LESSONS = {int(p.name[:2]): p for p in STATISTICS if int(p.name[:2]) in UNIT}
SLEEP = [5, 6, 6, 7, 7, 7, 7, 8, 8, 8, 8, 8, 9, 9, 10]
WAIT = [1, 2, 2, 3, 3, 4, 4, 4, 6, 7, 7, 8, 9, 11, 12, 13, 16, 18, 22, 27]
PAY = [24, 26, 27, 30, 31, 33, 200]
RUNNERS = [12, 14, 16, 18, 20, 22, 24, 28, 30, 34, 41, 59]
PUZZLE = [12, 14, 15, 15, 17, 18, 21, 40]
EIGHT = [2, 4, 4, 4, 5, 5, 7, 9]
LINES = ([0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 6, 29], [3, 4, 4, 5, 5, 5, 5, 5, 5, 6, 6, 7])


def text_of(lesson: int) -> str:
    return LESSONS[lesson].read_text(encoding="utf-8")


def quarters(vs: list) -> tuple:
    """Both quartiles, with the median left out of the halves."""
    vs, half = sorted(vs), len(vs) // 2
    return st.median(vs[:half]), st.median(vs[-half:])


def strangers(vs: list) -> list:
    low, high = quarters(vs)
    far = 1.5 * (high - low)
    return [v for v in sorted(vs) if v < low - far or v > high + far]


# --- formulas -------------------------------------------------------------------

#: Formulas with letters, and numbers for the letters. The sums over a list are checked further down.
WORLDS = {
    6: {}, 7: {"m": math.sqrt(0.75)},
    8: {"Q_3": 32, "Q_1": 17, r"\text{IQR}": 15},
    12: {"F": 41, "C": 5, "a": 2.5, "x": 7, r"\bar{x}": 5, "b": -3},
    13: {"x": 82, r"\mu": 70, r"\sigma": 8, "z": 1.5},
}
#: Definitions, and rules that a test of their own looks at.
SAYS = {
    3: {r"\bar{x} = \frac{\sum x}{n}"},
    7: {r"m \cdot m = 1.5 \cdot 0.5"},
    10: {r"\sigma = \sqrt{\frac{\sum (x - \mu)^2}{N}}"},
    11: {r"s = \sqrt{\frac{\sum (x - \bar{x})^2}{n - 1}}", r"n = 2", r"n - 1 = 1", r"\sigma^2 = \frac{9 + 0 + 9}{3} = 6"},
    12: {r"\bar{y} = a \bar{x} + b", r"s_y = \left\vert a\right\vert \cdot s_x", "y = a x + b", "F = 1.8 C + 32"},
    13: {"z = -2", "k = 4"},
}


def put_in(tex: str, world: dict) -> str:
    for name in sorted(world, key=len, reverse=True):
        tex = re.sub(rf"(?<![A-Za-z\\]){re.escape(name)}(?![A-Za-z])" if name[0] != "\\" else re.escape(name), lambda _, v=world[name]: f"({v})", tex)
    return tex


def size_of(tex: str) -> float:
    tex = tex.strip().rstrip(".,").replace("dfrac", "frac")
    if tex.endswith(r"\%"):
        return value(tex[:-2]) / 100
    return value(tex)


def formulas(lesson: int) -> list[str]:
    text = re.sub(r"^```graph.*?^```$", "", text_of(lesson), flags=re.S | re.M)
    blocks = [line.replace("&", "").replace(r"\\", "").strip() for m in re.finditer(BLOCK.pattern, text, flags=re.S | re.M) for line in m[1].splitlines() if "begin" not in line and "end{" not in line]
    lines = [part.strip() for b in blocks for part in b.split(r"\qquad")]
    return [f for f in [*lines, *INLINE.findall(text)] if re.search(r"=|\\approx", f)]


def check_formula(tex: str, world: dict) -> None:
    signs = re.findall(r"=|\\approx", tex)
    sides = [put_in(s, world) for s in re.split(r"=|\\approx", tex)]
    for (a, b), sign in zip(itertools.pairwise(sides), signs):
        gap = abs(size_of(a) - size_of(b))
        assert gap <= (rounded(b.rstrip(".,")) if sign != "=" else 1e-9 * max(1, abs(size_of(a)))), tex


@pytest.mark.parametrize("lesson", UNIT)
def test_every_formula_is_true(lesson):
    said = SAYS.get(lesson, set())
    there = formulas(lesson)
    assert said <= set(there), said - set(there)
    for tex in there:
        if tex not in said and not re.fullmatch(r"Q_[13] = [\d.]+", tex):  # a quartile that is given
            check_formula(tex, WORLDS.get(lesson, {}))


def test_the_formulas_with_sums():
    n, m = len(EIGHT), st.fmean(EIGHT)
    assert m == 5 and math.sqrt(sum((x - m) ** 2 for x in EIGHT) / n) == st.pstdev(EIGHT) == 2
    assert round(math.sqrt(sum((x - m) ** 2 for x in EIGHT) / (n - 1)), 2) == round(st.stdev(EIGHT), 2) == 2.14
    for a, b in ((2.5, 3), (-1.5, 0.25)):
        moved = [a * x + b for x in EIGHT]
        assert is_near(st.fmean(moved), a * m + b) and is_near(st.pstdev(moved), abs(a) * 2) and is_near(st.pvariance(moved), a * a * 4) and is_near(st.median(moved), a * st.median(EIGHT) + b)
        assert is_near(max(moved) - min(moved), abs(a) * 7)
        low, high = quarters(moved)
        assert is_near(high - low, abs(a) * (quarters(EIGHT)[1] - quarters(EIGHT)[0]))


# --- what the text says ---------------------------------------------------------

def says(lesson: int, *phrases: str) -> None:
    """The sentence stands in the lesson, with the number that belongs there."""
    text = text_of(lesson)
    for phrase in phrases:
        assert phrase in text, (lesson, phrase)


def short(v) -> str:
    return f"{float(v):.10g}"


def listed(vs: list) -> str:
    return ", ".join(map(str, vs))


def test_counting():
    rows = table_of(text_of(1), "| Way | How often | Share |")
    *ways, (_, total, whole) = rows
    assert sum(int(n) for _, n, _ in ways) == int(total) == 25 and whole == "100%"
    assert all(F(int(n), 25) * 100 == int(share.rstrip("%")) for _, n, share in ways)
    groups = table_of(text_of(2), "| Group | How many |")
    for name, n in groups:
        low, high = map(int, re.findall(r"\d+", name))
        assert int(n) == sum(low <= v < high for v in WAIT) and high - low == 5
    assert sum(int(n) for _, n in groups) == len(WAIT) == 20 and len(SLEEP) == 15
    says(2, listed(SLEEP), listed(WAIT))


def test_middles():
    for v, away in table_of(text_of(3), "| Value | Away from the mean |"):
        assert int(v) - 5 == int(away)
    assert (10 * 30 + 250) / 11 == 50
    says(4, listed(PAY), "The mean is 53", "and the answer is 30")
    assert st.fmean(PAY) == 53 and st.median(PAY) == 30 and sum(v < 53 for v in PAY) == 6 and st.median([9, 2, 7]) == 7 and st.mode([2, 3, 3, 5, 7]) == 3
    *rows, (_, families, children) = table_of(text_of(5), "| Children | Families | Children in all |")
    many = [int(c) for c, f, _ in rows for _ in range(int(f))]
    assert all(int(c) * int(f) == int(n) for c, f, n in rows) and len(many) == int(families) == 20 and sum(many) == int(children) == 31
    assert st.median(many) == 1.5 and st.mode(many) == 2
    for a in range(14, 21):  # the tail pulls the mean to its side
        assert st.fmean([8, 9, 9, 10, 10, 11, a]) > st.median([8, 9, 9, 10, 10, 11, a])
    assert st.fmean([8, 9, 9, 10, 10, 11, 0]) < st.median([8, 9, 9, 10, 10, 11, 0])


def test_weights_speeds_and_growth():
    rows = table_of(text_of(6), "| | A | B |")
    shares = [[(int(n), int(k), int(p)) for n, k, p in (re.search(r"(\d+) of (\d+), (?:so|about) (\d+)%", c).groups() for c in row[1:])] for row in rows]
    assert all(round(100 * n / k) == p for row in shares for n, k, p in row)
    easy, hard, both = shares
    assert all((a[0] + b[0], a[1] + b[1]) == c[:2] for a, b, c in zip(easy, hard, both))
    assert easy[0][2] > easy[1][2] and hard[0][2] > hard[1][2] and both[0][2] < both[1][2]
    assert round(100 * (1 - math.sqrt(0.75)), 1) == 13.4 and round((1.1 * 1.2 * 1.65) ** (1 / 3), 3) == 1.296
    assert 2 / (1 / 60 + 1 / 1000) < 120 and round(math.sqrt(2400)) == 49


def test_quarters_and_boxes():
    assert (st.median(RUNNERS), *quarters(RUNNERS)) == (23, 17, 32)
    says(8, listed(RUNNERS), "12, 17, 23, 32, 59", "halfway between 22 and 24, so it's 23", "Its middle is 17", "Its middle is 32", "less than 17 minutes, and a quarter need more than 32", "count to the 10th value: 34 minutes", "Three quarters of 59 would be 44")
    assert sum(v < 17 for v in RUNNERS) == sum(v > 32 for v in RUNNERS) == 3 and math.ceil(9.6) == 10 and RUNNERS[9] == 34
    assert (st.median([1, 3, 4, 7, 9, 10, 15]), *quarters([1, 3, 4, 7, 9, 10, 15])) == (7, 3, 10)
    assert (st.median([1, 3, 5, 7, 9, 11]), *quarters([1, 3, 5, 7, 9, 11])) == (6, 3, 9)
    says(9, listed(PUZZLE), "The quartiles are 14.5 and 19.5", "the whisker ends at 21")
    assert quarters(PUZZLE) == (14.5, 19.5) and strangers(PUZZLE) == [40]
    assert strangers([22, 24, 25, 31, 37, 38, 41, 50]) == []


def test_spread():
    *rows, (_, _, total) = table_of(text_of(10), "| Value | Away from 5 | Squared |")
    assert [int(r[0]) for r in rows] == EIGHT and all(int(a) == int(v) - 5 and int(s) == int(a) ** 2 for v, a, s in rows) and int(total) == 32
    says(10, "their mean, 1.5", "that's 6 of the 8 values")
    assert st.fmean(abs(v - 5) for v in EIGHT) == 1.5 and sum(3 <= v <= 7 for v in EIGHT) == 6
    pairs = list(itertools.product((0, 3, 6), repeat=2))
    squares = {p: 2 * st.pvariance(p) for p in pairs}
    *rows, last = table_of(text_of(11), "| Samples | Sum of squares | Divided by 2 | Divided by 1 |")
    seen = []
    for names, *numbers in rows:
        for a, b in re.findall(r"(\d), (\d)", names):
            seen.append((int(a), int(b)))
            assert [float(v) for v in numbers] == [squares[seen[-1]], squares[seen[-1]] / 2, squares[seen[-1]]]
    assert sorted(seen) == pairs and [float(v) for v in last[1:]] == [st.fmean(squares.values()), st.fmean(squares.values()) / 2, 6]
    assert st.pvariance((0, 3, 6)) == 6 and (st.pstdev([0, 6]), round(st.stdev([0, 6]), 2)) == (3, 4.24) and round(32 / 7, 2) == 4.57


def test_scores_and_pictures():
    for k, share in table_of(text_of(13), "| k | At least this share is within k standard deviations |"):
        assert is_near(value(share), 1 - 1 / int(k) ** 2)
    says(13, r"$`\frac{3}{4}`$, so 75%", r"$`\frac{8}{9}`$, about 89%", r"$`\frac{24}{25}`$, so 96%")
    assert (65 - 60) / (62 - 60) == 2.5  # "more than twice as long"


def test_the_whole_story():
    for line in LINES:
        says(15, listed(line))
        assert sum(line) == 60 and len(line) == 12
    one, two = LINES
    rows = table_of(text_of(15), "| | Line 1 | Line 2 |")
    assert [r[1:] for r in rows] == [[" and ".join(map(short, quarters(v))) for v in LINES], [short(quarters(v)[1] - quarters(v)[0]) for v in LINES], [f"about {st.pstdev(one):.1f}", short(st.pstdev(two))]]
    assert (st.median(one), st.median(two), strangers(one), strangers(two)) == (3, 5, [29], [])


@pytest.mark.parametrize("lesson", UNIT)
def test_every_graph_shows_its_numbers(lesson):
    """The numbers that a graph's words name are the ones it draws, and the ones it shows."""
    for m in re.finditer(r"^```graph\n(.*?)^```$", text_of(lesson), re.S | re.M):
        graph = parse_graph(m[1])
        start = {s["name"]: s["value"] for s in graph["sliders"]}
        for item in graph["items"]:
            if item["kind"] in ("drag", "point") and item["name"]:
                start |= {f"{item['name']}_{c}": evalf(v) for c, v in zip("xy", item["at"])}
        for a, b in itertools.pairwise(i for i in graph["items"] if i["kind"] in ("dots", "boxplot")):
            if a["kind"] == "dots" and len(a["values"]) == len(b["values"]):
                assert a["values"] == b["values"], "a box plot over other dots"
        for item in graph["items"]:
            if item["kind"] == "show" and item["label"] in ("mean", "median", "standard deviation"):
                dots = [evalf(v, start) for v in next(i for i in graph["items"] if i["kind"] == "dots")["values"]]
                assert is_near(evalf(item["value"], start), {"mean": st.fmean, "median": st.median, "standard deviation": st.pstdev}[item["label"]](dots))


# --- practice -------------------------------------------------------------------

PARTY, LIST8, SEVEN = [3, 4, 4, 5, 5, 5, 6, 31, 34, 36, 38], [2, 5, 6, 8, 9, 11, 14, 20], [4, 5, 5, 6, 7, 9, 20]
PETS = [0] * 8 + [1] * 6 + [2] * 4 + [4] * 2
#: What each answer has to be: a number, or how the words start and whether that's so.
RIGHT = {
    0: ["Numerical", "Categorical", "Categorical", "Numerical", "Counted", "Measured", 200, 900, 2],
    1: [6, 45, 5, ("In class A", F(6, 24) > F(5, 25)), F(35 * 60, 100), 50 - 40, F(10, 40) * 100, 1 - F(85, 100), F(30, 120) * 100],
    2: [PARTY.count(5), sum(v < 10 for v in PARTY), 0, sum(v >= 30 for v in PARTY), "Two peaks", ("To the group from 15 to under 20", True), "To the right", "To the left", 2 + 6 + 9 + 3],
    3: [7, 20, 1, 3.5, 42, 40 - 28, 4 * 75 - 210, 3, F(550, 11)],
    4: [5, 6, 6, 0.45, st.mode([4, 7, 7, 8, 9, 7, 4]), "None", 13, ("Yes", st.median([3, 8, 100]) == 8), 0, 5],
    5: ["The median", "The mean", "To the right", sum(PETS), st.fmean(PETS), st.median(PETS), st.mode(PETS), 900, ("5", st.fmean([1, 2, 3, 4, 5]) == st.median([1, 2, 3, 4, 5]) == 3)],
    6: [0.6 * 80 + 0.4 * 95, F(35, 5), F(12 + 12, 4), F(900, 25), "They have the same size", ("The one with the mean 40", 42 < 50), F(192, 60), "No", F(30 * 72 - 900, 20)],
    7: [math.sqrt(16), 1, 20, 10, 2 / (1 / 2 + 1 / 6), 4, 2 / (1 / 3 + 1 / 6), F(40, 30), 25],
    8: [18, st.median(LIST8), *quarters(LIST8), quarters(LIST8)[1] - quarters(LIST8)[0], *quarters([3, 4, 6, 10, 11]), 50, 20, "No"],
    9: [10, ("Between 20 and 30", True), 25, 30 + 15, 20 - 15, ("Yes. The upper fence is at 90", 95 > 60 + 30 == 90), ("No. The lower fence is at 10", 12 > 40 - 30 == 10), ("1 and 30", strangers([1, 10, 11, 12, 13, 14, 15, 30]) == [1, 30]), "To the right"],
    10: [st.pvariance([1, 5]), F(8, 3), 0, st.pstdev([10, 20]), st.pstdev([1, 1, 7, 7]), st.pstdev([0, 0, 0, 0, 5]), 7, ("They have the same", is_near(st.pstdev([4, 5, 6]), math.sqrt(2 / 3)) and is_near(st.pstdev([104, 105, 106]), math.sqrt(2 / 3))), "In the first one", math.sqrt(225 / 25)],
    11: [st.variance([1, 5]), st.variance([2, 4, 6]), st.variance([0, 0, 3, 5]), st.stdev([6, 8, 10]), st.stdev([1, 1, 1, 1, 6]), ("By $`n`$", True), ("By $`n - 1`$", True), F(64, 16), 0 - (2 - 5 + 1 + 4)],
    12: [25, 4, 54, 12, 144, 10 - 40, 8, F(12, 60), 4 + 2 * 6],
    13: [F(8, 4), F(-3, 4), 0, 50 + 2.5 * 4, 50 - 1.5 * 4, ("In running", (15 - 13) / 1 > (4.6 - 4) / 0.5), F(20, 2), 1 - F(1, 16), (1 - F(1, 4)) * 100],
    14: [F(20, 10), F(60, 50), 9, 80, 50, 1, "The members who don't come", ("12.7%", round(100 * (1.01 ** 12 - 1), 1) == 12.7), 0],
    15: [st.fmean(SEVEN), st.median(SEVEN), st.mode(SEVEN), ("5 and 9", quarters(SEVEN) == (5, 9)), ("20", strangers(SEVEN) == [20]), "The median", math.sqrt(72 / 8), F(18 - 12, 3), F(40 * 6 + 10 * 11, 50), 10],
}


def check_answer(right, answer: str) -> None:
    if isinstance(right, str):
        right = (right, True)
    if isinstance(right, tuple):
        assert right[1] and re.match(re.escape(right[0]) + r"(?![\w])", answer), answer
        return
    first = re.match(r"\$`([^`]+)`\$|(-?\d+(?:\.\d+)?)", answer)
    assert first and is_near(value((first[1] or first[2]).replace("dfrac", "frac")), float(right), 1e-9), f"{answer} should be {right}"


@pytest.mark.parametrize("lesson", UNIT)
def test_every_practice_answer_is_right(lesson):
    problems, answers = practice(LESSONS[lesson])
    assert [*problems] == [*answers] == [str(n) for n in range(1, len(RIGHT[lesson]) + 1)]
    for right, (number, answer) in zip(RIGHT[lesson], answers.items()):
        check_answer(right, answer)
        for tex in INLINE.findall(answer):
            if re.search(r"=|\\approx", tex):
                check_formula(tex, {})


@pytest.mark.parametrize("lesson", UNIT)
def test_the_tools_say_the_same(lesson):
    """Every line in a lesson that opens the math tools works, and gives what Python's statistics module gives."""
    by_name = {"mean": st.fmean, "median": st.median, "mode": st.mode, "pstdev": st.pstdev, "stdev": st.stdev, "geomean": st.geometric_mean, "harmean": st.harmonic_mean, "iqr": lambda v: quarters(v)[1] - quarters(v)[0]}
    for line in map(unquote, re.findall(r"\(/math#([^)]+)\)", text_of(lesson))):
        found = run(line)
        assert f"`{line}`" in text_of(lesson)
        name, inside = line.rstrip(")").split("(", 1)
        if name in by_name:
            assert is_near(evalf(found.value if name != "mode" else found.value.items[0]), by_name[name]([float(v) for v in inside.split(", ")])), line


def test_the_checks_can_fail():
    for right, answer in [(5, "6"), ("Yes", "No"), (F(8, 3), r"$`\frac{8}{5}`$"), (("20", False), "20"), (2, "20")]:
        with pytest.raises(AssertionError):
            check_answer(right, answer)
    for tex in (r"\frac{12}{25} = 0.48 = 50\%", r"\sqrt{0.75} \approx 0.86"):
        with pytest.raises(AssertionError):
            check_formula(tex, {})
