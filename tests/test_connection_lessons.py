r"""The lessons about connections are right: every line, gap and net is worked out again with plain Python.

SparkQuill's own tools are only compared at the end, so a mistake in them can't hide a mistake in a lesson.
"""
import itertools
import math
import random
import re
import statistics as st
from fractions import Fraction as F
from urllib.parse import unquote

import pytest

from sparkquill.mathkit import run
from sparkquill.mathkit.expr import evalf
from sparkquill.mathkit.graph import parse_graph

from .test_curve_lessons import table_of
from .test_data_lessons import check_answer, check_formula, practice
from .test_math_lessons import BLOCK, INLINE, STATISTICS
from .test_sample_lessons import t_far, t_left

UNIT = range(80, 96)
LESSONS = {int(p.name[:2]): p for p in STATISTICS if int(p.name[:2]) in UNIT}
HOURS, HITS = [1, 2, 3, 4, 5], [2, 4, 5, 4, 5]
WARM, SOLD = [16, 18, 20, 22, 24, 26, 28, 30], [34, 38, 50, 49, 61, 65, 77, 82]
AGES, TALL = [*range(2, 11)], [87, 95, 102, 109, 116, 121, 128, 133, 138]
BODY, BRAIN = [0.023, 3.3, 55.5, 62, 521, 2547], [0.4, 25.6, 175, 1320, 655, 4603]
FAR, YEARS = [0.387, 0.723, 1, 1.524, 5.203, 9.537, 19.19, 30.07], [0.241, 0.615, 1, 1.881, 11.86, 29.46, 84.01, 164.8]
GERMS = [100, 210, 390, 820, 1550, 3300]
STONE = [x * x for x in range(7)]


def text_of(lesson: int) -> str:
    return LESSONS[lesson].read_text(encoding="utf-8")


def says(lesson: int, *phrases: str) -> None:
    for phrase in phrases:
        assert phrase in text_of(lesson), (lesson, phrase)


# --- plain Python ----------------------------------------------------------------

def squares_around(xs, ys, slope: float, start: float) -> float:
    return sum((y - slope * x - start) ** 2 for x, y in zip(xs, ys))


class Line:
    """The best line, how much it misses, and how sure its slope is."""

    def __init__(self, xs, ys) -> None:
        self.n, self.middle = len(xs), st.fmean(xs)
        self.slope, self.start = st.linear_regression(xs, ys)
        self.left = squares_around(xs, ys, self.slope, self.start)
        self.wide = sum((x - self.middle) ** 2 for x in xs)
        self.gap = math.sqrt(self.left / (self.n - 2)) if self.n > 2 else 0
        self.error = self.gap / math.sqrt(self.wide)

    def at(self, x: float) -> float:
        return self.slope * x + self.start

    def p(self) -> float:
        return 2 * (1 - t_left(abs(self.slope / self.error), self.n - 2))

    def net(self) -> list[float]:
        return [self.slope + s * t_far(self.n - 2) * self.error for s in (-1, 1)]

    def day(self, x: float, single: int = 1) -> list[float]:
        far = t_far(self.n - 2) * self.gap * math.sqrt(single + 1 / self.n + (x - self.middle) ** 2 / self.wide)
        return [self.at(x) - far, self.at(x) + far]


PLAYERS, STAND, CHILDREN = Line(HOURS, HITS), Line(WARM, SOLD), Line(AGES, TALL)


def places(values) -> list[float]:
    """The place of each value. Equal ones share the mean of theirs."""
    ordered = sorted(values)
    return [ordered.index(v) + (ordered.count(v) + 1) / 2 for v in values]


def by_places(xs, ys) -> float:
    return st.correlation(places(xs), places(ys))  # Python 3.10 and 3.11 don't know method="ranked"


def products(xs, ys) -> F:
    a, b = F(sum(xs), len(xs)), F(sum(ys), len(ys))
    return sum((x - a) * (y - b) for x, y in zip(xs, ys))


# --- formulas -------------------------------------------------------------------

#: Laws with letters. They are tried out below, or are what the text talks about.
LAWS = {
    84: {"y = x^2"},
    85: {"y = 2^x"},
    87: {r"6 - 2m \cdot 6 + m^2 \cdot 10 = 10m^2 - 12m + 6", r"m = r \cdot \frac{s_y}{s_x}"},
    89: {r"\frac{S_{xy}^2}{S_{xx} \cdot S_{yy}} = r^2", r"m = \frac{S_{xy}}{S_{xx}}"},
    90: {r"m = r \cdot \frac{7}{7} = 0.5"},
    92: {r"y = a \cdot b^x", r"\ln y = \ln a + x \cdot \ln b", r"\ln y = \ln a + b \cdot \ln x", r"y = a \cdot x^b", "y^2 = x^3", r"\hat{y} = 101 \cdot 2^x", r"\hat{y} = x^{1.5}"},
}
#: A line or a curve that the text gives a name to.
RULE = re.compile(r"(?:\\hat\{y\}|y|\\ln y) (?:=|\\approx) [\d.x+\- ]*(?:\\cdot 2\^x|\\ln x|\+ b)?")
LETTERS = re.compile(r"\\(?:bar|hat)|[a-zA-Z]")


def in_numbers(side: str) -> bool:
    return not LETTERS.search(re.sub(r"\\(?:frac|sqrt|cdot|left|right|text\{ cm\})", "", side).replace("e^", ""))


@pytest.mark.parametrize("lesson", UNIT)
def test_every_formula_is_true(lesson):
    text = re.sub(r"^```graph.*?^```$", "", text_of(lesson), flags=re.S | re.M)
    blocks = [line.strip() for m in re.finditer(BLOCK.pattern, text, flags=re.S | re.M) for line in m[1].splitlines()]
    there = [f for f in [*blocks, *INLINE.findall(text)] if re.search(r"=|\\approx", f)]
    laws = LAWS.get(lesson, set())
    assert laws <= {*there}, laws - {*there}
    for tex in there:
        if tex in laws or RULE.fullmatch(tex):
            continue
        parts = re.split(r" (=|\\approx) ", tex)
        first = next((i for i in range(0, len(parts), 2) if in_numbers(parts[i])), None)
        assert first is not None, tex
        numbers = parts[first:]
        while not in_numbers(numbers[-1]):
            numbers = numbers[:-2]
        if len(numbers) > 1:
            check_formula(" ".join(numbers).replace(r" \text{ cm}", ""), {})
        else:  # a letter that gets a number
            assert first == 2 and re.fullmatch(r"-?[\d.]+", numbers[0]), tex


def test_the_laws_hold():
    luck = random.Random(80)
    for _ in range(40):
        n = luck.randint(4, 12)
        xs, ys = [luck.uniform(-9, 9) for _ in range(n)], [luck.uniform(-9, 9) for _ in range(n)]
        line, r = Line(xs, ys), st.correlation(xs, ys)
        assert math.isclose(line.slope, r * st.stdev(ys) / st.stdev(xs)) and math.isclose(line.at(st.fmean(xs)), st.fmean(ys))
        around = sum((y - st.fmean(ys)) ** 2 for y in ys)
        assert math.isclose(r * r, 1 - line.left / around, abs_tol=1e-12)
        assert math.isclose(line.slope * st.linear_regression(ys, xs).slope, r * r, abs_tol=1e-12)
        assert abs(sum(y - line.at(x) for x, y in zip(xs, ys))) < 1e-9
        for m, b in ((line.slope + 0.01, line.start), (line.slope, line.start - 0.01)):
            assert squares_around(xs, ys, m, b) > line.left
        assert math.isclose(st.correlation([3 * x + 7 for x in xs], ys), r) and math.isclose(st.correlation([-x for x in xs], ys), -r) and math.isclose(st.correlation(ys, xs), r)
        places = luck.sample(range(1, n + 1), n)
        d = sum((i - p) ** 2 for i, p in enumerate(places, 1))
        assert math.isclose(1 - 6 * d / (n * (n * n - 1)), st.correlation(range(1, n + 1), places), abs_tol=1e-12)
    for m in range(-3, 4):
        assert sum((y - 4 - m * (x - 3)) ** 2 for x, y in zip(HOURS, HITS)) == 10 * m * m - 12 * m + 6


# --- claims in the text ----------------------------------------------------------

def test_the_ice_cream_stand():
    rows = table_of(text_of(80), "| Degrees (°C) | " + " | ".join(map(str, WARM)) + " |")
    assert [int(v) for v in rows[0][1:]] == SOLD and st.fmean(WARM) == 23 and st.fmean(SOLD) == 57
    assert (STAND.slope, STAND.start) == (3.5, -23.5) and (products(WARM, SOLD), products(WARM, WARM), products(SOLD, SOLD)) == (588, 168, 2108)
    assert math.isclose(STAND.left, 50) and STAND.at(22) == 53.5 and STAND.at(25) == 64 and round(STAND.gap, 1) == 2.9
    assert round(STAND.slope / STAND.error, 1) == 15.7 and round(STAND.p(), 6) == 0.000004 and round(STAND.error, 3) == 0.223 and round(t_far(6), 3) == 2.447
    assert [round(v, 2) for v in STAND.net()] == [2.96, 4.04]
    says(93, "between 2.96 and 4.04", "0.000004")
    assert [round(v, 1) for v in STAND.day(25)] == [56.4, 71.6] and [round(v, 1) for v in STAND.day(25, 0)] == [61.3, 66.7]
    says(94, "56.4 to 71.6", "61.3 to 66.7", "from 61.3 to 66.7", "between 56 and 72")
    assert [round(v) for v in STAND.day(60)] == [165, 208]


def test_the_players():
    assert [[int(v) for v in row[1:]] for row in table_of(text_of(82), "| | Ana | Ben | Cem | Dia | Eli |")] == [HOURS, HITS]
    rows = table_of(text_of(82), "| | $`x - 3`$ | $`y - 4`$ | product |")
    assert [[int(v) for v in row[1:]] for row in rows] == [[x - 3, y - 4, (x - 3) * (y - 4)] for x, y in zip(HOURS, HITS)]
    assert st.covariance(HOURS, HITS) == 1.5 and st.covariance([60 * x for x in HOURS], HITS) == 90
    assert math.isclose(PLAYERS.slope, 0.6) and math.isclose(PLAYERS.start, 2.2) and math.isclose(PLAYERS.left, 2.4) and math.isclose(st.correlation(HOURS, HITS), 0.775, abs_tol=5e-4)
    rows = table_of(text_of(88), "| $`x`$ | $`y`$ | The line says | Gap |")
    for (x, y), row in zip(zip(HOURS, HITS), rows):
        assert [int(row[0]), int(row[1])] == [x, y] and math.isclose(float(row[2]), PLAYERS.at(x)) and math.isclose(float(row[3]), y - PLAYERS.at(x), abs_tol=1e-9)
    lines = {"Fred": (0, 4), "Gina": (1, 1), "Hugo": (0.5, 2.5)}
    gaps, total, squares = (row[1:] for row in table_of(text_of(86), "| | Fred | Gina | Hugo |"))
    for (m, b), written, added, squared in zip(lines.values(), gaps, total, squares):
        real = [y - m * x - b for x, y in zip(HOURS, HITS)]
        assert [float(v) for v in written.split(", ")] == real and sum(real) == float(added) == 0 and sum(v * v for v in real) == float(squared)


def test_shuffling_the_players():
    r = st.correlation(HOURS, HITS)
    orders = [*itertools.permutations(HITS)]
    assert len(orders) == 120 and sum(abs(st.correlation(HOURS, p)) >= r - 1e-9 for p in orders) == 16
    assert round(PLAYERS.p(), 2) == 0.12 and [round(v, 1) for v in PLAYERS.net()] == [-0.3, 1.5]


def dots(lesson: int, kind: str) -> list[list[tuple[float, float]]]:
    found = []
    for m in re.finditer(r"^```graph\n(.*?)^```$", text_of(lesson), re.S | re.M):
        graph = parse_graph(m[1])
        start = {s["name"]: s["value"] for s in graph["sliders"]}
        start |= {f"{i['name']}_{a}": evalf(v) for i in graph["items"] if i["kind"] == "drag" for a, v in zip("xy", i["at"])}
        found += [[(evalf(x, start), evalf(y, start)) for x, y in item["points"]] for item in graph["items"] if item["kind"] == kind]
    return found


def test_anscombe():
    second, third, bowl, alone = (st.correlation(*zip(*ps)) for ps in dots(84, "fit"))
    assert round(second, 3) == round(third, 3) == 0.816 and bowl == 0 and abs(alone) < 0.5
    for ps in dots(84, "fit")[:2]:
        xs, ys = zip(*ps)
        slope, start = st.linear_regression(xs, ys)
        assert (round(slope, 2), round(start, 1), st.fmean(xs), round(st.fmean(ys), 2)) == (0.5, 3.0, 9, 7.5)
    ten = [p for p in dots(84, "fit")[1] if p[1] < 12]
    assert len(ten) == 10 and st.correlation(*zip(*ten)) > 0.9999


def test_the_clouds_have_the_correlation_of_their_slider():
    """The slider starts at c, and then the cloud has exactly this correlation, up to rounding."""
    for lesson, kind, c in ((80, "scatter", 0.6), (83, "fit", 0.8), (90, "fit", 0.5)):
        assert abs(st.correlation(*zip(*dots(lesson, kind)[-1])) - c) < 0.005


def test_places():
    assert math.isclose(by_places([1, 2, 3, 4, 5], [2, 1, 4, 3, 5]), 0.8) and math.isclose(by_places(BODY, BRAIN), 33 / 35)
    rows = table_of(text_of(85), "| Animal | Body (kg) | Brain (g) | Place | Place |")
    assert [[float(v) for v in row[1:3]] for row in rows] == [[a, b] for a, b in zip(BODY, BRAIN)]
    assert [[int(v) for v in row[3:]] for row in rows] == [[sorted(BODY).index(a) + 1, sorted(BRAIN).index(b) + 1] for a, b in zip(BODY, BRAIN)]
    assert round(st.correlation(BODY, BRAIN), 2) == 0.96 and round(st.correlation(BODY[:5], BRAIN[:5]), 2) == 0.31 and math.isclose(by_places(BODY[:5], BRAIN[:5]), 0.9)


def test_the_stone_and_the_shares():
    line = Line(range(7), STONE)
    assert (line.slope, line.start) == (6, -5) and round(st.correlation(range(7), STONE), 2) == 0.96 and [y - line.at(x) for x, y in enumerate(STONE)] == [5, 0, -3, -4, -3, 0, 5]
    for r, square, share in table_of(text_of(89), "| $`r`$ | $`r^2`$ | Explained |"):
        assert round(float(r) ** 2, 2) == float(square) and share == f"{float(square):.0%}"


def test_growing_up():
    assert round(st.correlation(AGES, TALL), 3) == 0.998 and (round(CHILDREN.slope, 2), round(CHILDREN.start, 1)) == (6.37, 76.1)
    assert round(CHILDREN.at(6.5), 1) == 117.5 and round(CHILDREN.at(30)) == 267


def test_curves():
    slope, start = st.linear_regression(range(6), [math.log(v) for v in GERMS])
    assert (round(slope, 3), round(start, 3)) == (0.692, 4.616)
    says(92, ", ".join(f"{math.log(v):.2f}".rstrip("0") for v in GERMS[:-1]) + " and 8.1")
    slope, start = st.linear_regression([math.log(v) for v in FAR], [math.log(v) for v in YEARS])
    assert (round(slope, 4), round(start, 4)) == (1.4997, 0.0003)
    rows = table_of(text_of(92), "| | Mercury | Venus | Earth | Mars | Jupiter | Saturn | Uranus | Neptune |")
    assert [[float(v) for v in row[1:]] for row in rows] == [FAR, YEARS]


def test_upside_down():
    small, large = (81, 87, 234, 270), (192, 263, 55, 80)
    for a, n, b, m in (small, large):
        assert a / n > b / m
        says(95, f"{a} of {n}: **{a / n:.0%}**", f"{b} of {m}: {b / m:.0%}")
    a, n, b, m = (x + y for x, y in zip(small, large))
    assert (a, n, b, m) == (273, 350, 289, 350) and a / n < b / m
    says(95, f"273 of 350: {a / n:.0%}", f"289 of 350: **{b / m:.0%}**")
    first, second = dots(95, "scatter")
    assert st.linear_regression(*zip(*first)).slope > 0 and st.linear_regression(*zip(*second)).slope > 0 and st.linear_regression(*zip(*first, *second)).slope < 0
    assert dots(95, "fit") == [first + second]


# --- practice -------------------------------------------------------------------

THREE = ([1, 2, 3], [6, 4, 2])
SQUARE = ([0, 0, 2, 2], [0, 2, 0, 2])
RIGHT = {
    80: [("No", SOLD[3] < SOLD[2]), ("Yes", max(SOLD) == SOLD[-1]), len(WARM), SOLD[WARM.index(28)], min(s for w, s in zip(WARM, SOLD) if w > 20), "Negative", "Positive", "Negative", "No"],
    81: [F(23 - 11, 6 - 2), 11 - 3 * 2, 3 * 4 + 5, 3 * 7 + 5, 2 * 20 + 10, 2 * 4, 6 * 15 + 80, "Yes", 0],
    82: [st.fmean(THREE[0]), st.fmean(THREE[1]), (1 - 2) * (6 - 4), products(*THREE), ("Negative", products(*THREE) < 0), 4, 4 * 100, "Plus", 0],
    83: [F(6, 2 * 4), 10 / math.sqrt(5 * 80), st.correlation([0, 1, 5], [7, 5, -3]), 0.6, -0.6, 0.6, "No", "-0.9", 1],
    84: ["No", 1, products([-1, 0, 1], [1, 0, 1]), "Yes", st.correlation(*SQUARE), st.correlation(SQUARE[0] + [1], SQUARE[1] + [1]), ("Yes", st.correlation(SQUARE[0] + [100], SQUARE[1] + [100]) > 0.99), "No", "No"],
    85: [1, -1, 1 + 1 + 4 + 0, by_places([1, 2, 3, 4], [2, 3, 1, 4]), F(2 + 3, 2), 4, by_places([1, 2, 3, 4], [10, 100, 1000, 10000]), ("No", st.correlation([1, 2, 3, 4], [10, 100, 1000, 10000]) < 0.9), "Spearman"],
    86: [1 - 2, 4 - 3, 4 - 4, squares_around([1, 2, 3], [1, 4, 4], 1, 1), squares_around([1, 2, 3], [1, 4, 4], 0, 2), st.fmean([2, 3, 7]), 2 ** 2, "Yes", 12 - 7],
    87: [F(40, 20), 7 - 2 * 2, 7, products([1, 2, 3], [1, 2, 3]), st.linear_regression([1, 2, 3], [3, 4, 8]).slope, 0.5 * 6 / 2, 25 - 3 * 5, 35 - 3 * 5, "Negative"],
    88: [2 * 3 + 1, 8 - 7, 9 - 11, "Below", 0, math.sqrt(72 / 8), "Curve", "Yes", 7 + 3],
    89: [F(9, 10) ** 2, F(3, 10) ** 2, 1 - F(20, 80), F(9, 3) ** 2, -math.sqrt(0.49), 1 - F(64, 100), "Yes", 1, "No"],
    90: [0.5 * 10 / 10, 50 + 0.5 * 20, 50 - 0.5 * 10, 175 - 0.5 * 14, F(9, 10) * F(4, 10), 1, "No", "Better", "No"],
    91: ["Yes", "No", 5 + 2 * 15, 20 - 2 * F(35, 2), F(55 - 5, 2), "No", 10, "Yes", 3],
    92: [5 * 2 ** 4, math.log2(40 / 5), round(math.exp(2), 2), 5 ** 2, 4 ** 1.5, "y", "Both", "Yes", "No"],
    93: [2 / 0.5, 20 - 2, ("Yes", 4 > 2.1), 4 / math.sqrt(64), "No", math.factorial(3), 3 - 2 * F(9, 10), "Wide", "No"],
    94: [20, 20 - 8, 20 + 8, "Day", "Mean", 4 * math.sqrt(1 + 1 / 16 + 1 / 2), "Yes", "No", "No"],
    95: ["Yes", "Something else", F(90, 100), F(270, 900), ("A", F(90, 100) > F(720, 900)), ("A", F(270, 900) > F(20, 100)), ("B", F(360, 1000) < F(740, 1000)), "No", "Chance"],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_practice_answer_is_right(lesson):
    problems, answers = practice(LESSONS[lesson])
    assert [*problems] == [*answers] == [str(n) for n in range(1, len(RIGHT[lesson]) + 1)]
    for right, answer in zip(RIGHT[lesson], answers.values()):
        check_answer(right, answer)


# --- graphs and tools -----------------------------------------------------------

def test_every_dot_is_in_its_picture():
    seen = 0
    for lesson in UNIT:
        for m in re.finditer(r"^```graph\n(.*?)^```$", text_of(lesson), re.S | re.M):
            graph = parse_graph(m[1])
            start = {s["name"]: s["value"] for s in graph["sliders"]}
            for item in graph["items"]:
                if item["kind"] == "scatter":
                    places = [(evalf(x, start), evalf(y, start)) for x, y in item["points"]]
                    assert all(graph["x"][0] < x < graph["x"][1] and graph["y"][0] < y < graph["y"][1] for x, y in places), lesson
                    seen += 1
    assert seen >= 16


def line_of(xs, ys) -> list[float]:
    return [*st.linear_regression(xs, ys)]


#: The answer of every line in these lessons that opens the math tools. A line or a curve is checked by its heights at 1 and 2.
TOOLS = {
    f"linreg({WARM}, {SOLD})": [STAND.at(1), STAND.at(2)], "line((17, 36), (29, 78))": [-20, -16.5], f"cov({HOURS}, {HITS})": 1.5, f"corr({HOURS}, {HITS})": st.correlation(HOURS, HITS),
    "corr([-3, -2, -1, 0, 1, 2, 3], [9, 4, 1, 0, 1, 4, 9])": 0, f"spearman({BODY}, {BRAIN})": 33 / 35, f"residuals({HOURS}, {HITS})": [-0.8, 0.6, 1, -0.6, -0.2], f"linreg({HOURS}, {HITS})": [2.8, 3.4],
    f"predict({HOURS}, {HITS}, 3.5)": 4.3, f"residuals({[*range(7)]}, {STONE})": [5, 0, -3, -4, -3, 0, 5], f"rsquared({HOURS}, {HITS})": 0.6, f"linreg({HITS}, {HOURS})": [0, 1], f"predict({AGES}, {TALL}, 30)": CHILDREN.at(30),
    f"expreg({[*range(6)]}, {GERMS})": [math.exp(4.61567 + 0.69206 * x) for x in (1, 2)], f"powreg({FAR}, {YEARS})": [1, 2 ** 1.5], f"slopetest({HOURS}, {HITS})": PLAYERS.p(), f"slopeinterval({WARM}, {SOLD})": STAND.net(), f"forecast({WARM}, {SOLD}, 25)": STAND.day(25),
}


def test_the_tools_say_the_same():
    lines = [(n, line) for n in UNIT for line in map(unquote, re.findall(r"\(/math#([^)]+)\)", text_of(n)))]
    assert {line for _, line in lines} == {*TOOLS}
    for lesson, line in lines:
        assert f"`{line}`" in text_of(lesson)
        found, close = run(line).value, 1e-5
        if line.split("(")[0] in ("linreg", "line", "expreg", "powreg"):
            text = re.sub(r"(?<=[\d)])x", "*x", str(run(line).text).split("=")[1]).replace("^", "**")
            found, close = [eval(text, {"x": x}) for x in (1, 2)], 1e-3 if "reg" in line else 1e-9
        wanted = TOOLS[line] if isinstance(TOOLS[line], list) else [TOOLS[line]]
        sizes = [v if isinstance(v, float | int) else evalf(v) for v in (found if isinstance(found, list | tuple) else [found])]
        assert len(sizes) == len(wanted) and all(abs(float(a) - float(b)) <= close * max(1, abs(float(b))) for a, b in zip(sizes, wanted)), (line, sizes, wanted)


def test_the_checks_can_fail():
    with pytest.raises(AssertionError):
        check_formula(r"\frac{1.5}{1.58 \cdot 1.22} \approx 0.77", {})
    with pytest.raises(AssertionError):
        check_answer(PLAYERS.slope, "0.7")
    assert not in_numbers(r"\frac{s_y}{s_x}") and in_numbers(r"\sqrt{\frac{2.4}{3}}") and len(LESSONS) == 16
