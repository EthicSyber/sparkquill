r"""The lessons about samples are right: small populations are listed completely, and intervals are found again with plain Python.

SparkQuill's own tools are only compared at the end, so a mistake in them can't hide a mistake in a lesson.
"""
import itertools
import math
import random
import re
import statistics as st
from fractions import Fraction as F
from functools import cache
from urllib.parse import unquote

import pytest

from sparkquill.mathkit import run
from sparkquill.mathkit.expr import evalf
from sparkquill.mathkit.graph import parse_graph

from .test_curve_lessons import table_of
from .test_data_lessons import check_answer, check_formula, practice
from .test_distribution_lessons import at, hits, left
from .test_math_lessons import BLOCK, INLINE, STATISTICS
from .texmath import is_near

UNIT = range(48, 64)
LESSONS = {int(p.name[:2]): p for p in STATISTICS if int(p.name[:2]) in UNIT}
CHILDREN = [2, 4, 6, 8, 10]
WAITS = [3, 5, 6, 8, 8, 9, 12, 15, 21, 40]
TRIPS = [12, 15, 11, 14, 13]
FEWER = [3, 1, 4, 2, 5]


def text_of(lesson: int) -> str:
    return LESSONS[lesson].read_text(encoding="utf-8")


def says(lesson: int, *phrases: str) -> None:
    for phrase in phrases:
        assert phrase in text_of(lesson), (lesson, phrase)


# --- plain Python for each kind of interval -------------------------------------

def far(level: float = 0.95) -> float:
    """How many standard errors the middle of a bell curve goes to each side."""
    return at((1 + level) / 2)


def t_left(t: float, df: int) -> float:
    """The area to the left under a t curve, by adding thin slices."""
    top = math.gamma((df + 1) / 2) / math.gamma(df / 2) / math.sqrt(df * math.pi)
    n = 4000
    step = t / n
    heights = [top * (1 + (i * step) ** 2 / df) ** (-(df + 1) / 2) for i in range(n + 1)]
    return 0.5 + step / 3 * (heights[0] + heights[-1] + 4 * sum(heights[1:-1:2]) + 2 * sum(heights[2:-1:2]))


@cache
def t_far(df: int, level: float = 0.95) -> float:
    low, high = 0.0, 100.0
    for _ in range(45):
        middle = (low + high) / 2
        low, high = (middle, high) if t_left(middle, df) < (1 + level) / 2 else (low, middle)
    return low


def around(middle: float, margin: float) -> list[float]:
    return [middle - margin, middle + margin]


def share_error(p, n) -> float:
    return math.sqrt(p * (1 - p) / n)


def share_net(k: int, n: int, level: float = 0.95) -> list[float]:
    return around(k / n, far(level) * share_error(k / n, n))


def list_net(values, level: float = 0.95) -> list[float]:
    return around(st.fmean(values), t_far(len(values) - 1, level) * st.stdev(values) / math.sqrt(len(values)))


def wilson(k: int, n: int) -> list[float]:
    """Wilson's idea: every true share for which the sample is at most ``z`` standard errors away. Both ends by halving."""
    z, p = far(), k / n

    def end(inside: float, outside: float) -> float:
        for _ in range(60):
            middle = (inside + outside) / 2
            inside, outside = (middle, outside) if abs(p - middle) <= z * share_error(middle, n) else (inside, middle)
        return inside
    return [end(p, 0.0) if k else 0.0, end(p, 1.0) if k < n else 1.0]


def near(found, wanted, digits: int) -> bool:
    return [round(v, digits) for v in found] == [*wanted]


# --- formulas -------------------------------------------------------------------

#: Laws with letters, which are tried out below.
LAWS = {
    52: {r"SE = \frac{\sigma}{\sqrt{n}}", r"N - n = 0", r"\sigma = \sqrt{8}"},
    51: {r"\mu = 6"},
    53: {r"SE = \sqrt{\frac{p (1 - p)}{n}}"},
    57: {r"E = z \cdot \frac{\sigma}{\sqrt{n}} \quad \text{gives} \quad n = \left( \frac{z \cdot \sigma}{E} \right)^2", r"n = \frac{z^2 \cdot p (1 - p)}{E^2}", r"n \approx \frac{1}{E^2}"},
    60: {r"(1 - p)^{20} = 0.05 \quad \text{so} \quad p = 1 - 0.05^{1/20} \approx 0.139"},
}
#: A letter that gets a number, such as ``s = 1.2``. If more follows, the rest has to be true.
NAMED = re.compile(r"(?:[pstzN]|SE|\\hat\{p\}) (?:=|\\approx) (.+)")


def formulas(lesson: int) -> list[str]:
    text = re.sub(r"^```graph.*?^```$", "", text_of(lesson), flags=re.S | re.M)
    blocks = [line.strip() for m in re.finditer(BLOCK.pattern, text, flags=re.S | re.M) for line in m[1].splitlines()]
    return [f for f in [*blocks, *INLINE.findall(text)] if re.search(r"=|\\approx", f)]


@pytest.mark.parametrize("lesson", UNIT)
def test_every_formula_is_true(lesson):
    laws, there = LAWS.get(lesson, set()), formulas(lesson)
    assert laws <= set(there), laws - set(there)
    for tex in there:
        if tex in laws:
            continue
        rest = NAMED.fullmatch(tex)
        if rest:
            tex = rest[1]
            if not re.search(r"=|\\approx", tex):
                assert re.fullmatch(r"-?[\d.]+", tex), tex
                continue
        check_formula(tex, {})


def test_the_laws_hold():
    luck = random.Random(48)
    for _ in range(12):
        people = [luck.randint(0, 20) for _ in range(5)]
        for n in (1, 2, 3):
            # with putting back, every sample is as likely as any other one
            means = [st.fmean(s) for s in itertools.product(people, repeat=n)]
            assert is_near(st.fmean(means), st.fmean(people)) and is_near(st.pvariance(means), st.pvariance(people) / n)
            # and without it, the error gets smaller
            means = [st.fmean(s) for s in itertools.combinations(people, n)]
            assert is_near(st.fmean(means), st.fmean(people)) and is_near(st.pvariance(means), st.pvariance(people) / n * (5 - n) / 4)
        yes, n = luck.randint(1, 4), luck.randint(1, 4)
        shares = [st.fmean(s) for s in itertools.product([1] * yes + [0] * (5 - yes), repeat=n)]
        assert is_near(st.pstdev(shares), share_error(yes / 5, n))
        z, sigma, margin, p = luck.uniform(1, 3), luck.uniform(1, 9), luck.uniform(0.2, 2), luck.uniform(0.1, 0.9)
        assert is_near(z * sigma / math.sqrt((z * sigma / margin) ** 2), margin) and is_near(z * share_error(p, z * z * p * (1 - p) / margin ** 2), margin)
        # the exact error of a lead: each person counts 1, -1 or 0
        a, b, n = 48, 45, 1000
        crowd = [1] * a + [-1] * b + [0] * (100 - a - b)
        assert is_near(st.pstdev(crowd) / math.sqrt(n), math.sqrt((a / 100 + b / 100 - (a / 100 - b / 100) ** 2) / n))
    assert round(1 - 0.05 ** (1 / 20), 3) == 0.139 and abs(hits(20, 1 - 0.05 ** (1 / 20), 0) - 0.05) < 1e-9


# --- tables and claims ----------------------------------------------------------

def numbers(row) -> list[float]:
    return [float(v.strip("*%").removesuffix(" cm")) for v in row[1:] if v]


def test_all_samples_of_five_children():
    pairs = [*itertools.combinations(CHILDREN, 2)]
    means = [st.fmean(p) for p in pairs]
    head = "| Sample | " + " | ".join(f"{a}, {b}" for a, b in pairs) + " |"
    assert numbers(table_of(text_of(51), head)[0]) == means
    says(51, "dots " + ", ".join(f"{m:g}" for m in sorted(means)))
    assert means.count(6) == 2 and sum(abs(m - 6) <= 1 for m in means) == 6 and st.fmean(map(max, pairs)) == 8
    says(51, "The ten samples give 4, 6, 8, 10, 6, 8, 10, 8, 10 and 10.")
    assert [max(p) for p in pairs] == [4, 6, 8, 10, 6, 8, 10, 8, 10, 10]
    assert st.pvariance(CHILDREN) == 8 and is_near(st.pstdev(means), math.sqrt(3))


def test_tables_of_errors():
    head = "| People | 1 | 4 | 16 | 64 | 100 | 1600 |"
    assert numbers(table_of(text_of(52), head)[0]) == [8 / math.sqrt(n) for n in (1, 4, 16, 64, 100, 1600)]
    rows = table_of(text_of(53), "| $`p`$ | 0.1 | 0.2 | 0.5 | 0.8 | 0.9 |")
    assert numbers(rows[0]) == [round(share_error(p, 100), 9) for p in (0.1, 0.2, 0.5, 0.8, 0.9)]
    rows = table_of(text_of(56), "| People | 100 | 400 | 1000 | 2500 | 10000 |")
    assert numbers(rows[0]) == [round(100 / math.sqrt(n), 1) for n in (100, 400, 1000, 2500, 10000)]
    rows = table_of(text_of(57), "| Margin | 10% | 5% | 3% | 2% | 1% |")
    assert numbers(rows[0]) == [math.ceil((far() / 2 / e) ** 2) for e in (0.1, 0.05, 0.03, 0.02, 0.01)]
    for level, tail, z in (r for r in table_of(text_of(55), "| Level | Left in each tail | Standard errors to each side |")):
        c = float(level.strip("%")) / 100
        assert float(tail.strip("%")) == round(50 * (1 - c), 6) and float(z) == round(far(c), 3)
    rows = table_of(text_of(58), "| Values | 2 | 3 | 5 | 10 | 20 | 30 | 100 | endless |")
    assert numbers(rows[0]) == [n - 1 for n in (2, 3, 5, 10, 20, 30, 100)]
    for df, t in zip(numbers(rows[0]), numbers(rows[1])):
        assert abs(t_far(int(df)) - t) <= (0.0051 if t > 10 else 0.00051), df
    assert numbers(rows[1])[-1] == 1.96 and round(2 * t_left(1.96, 2) - 1, 2) == 0.81


def test_how_likely_samples_are_wrong():
    assert round(1 - left(174, 170, 2), 3) == 0.023 and round(1 - left(0.45, 0.4, 0.02), 4) == 0.0062 and 155 < 1 / (1 - left(2.5)) < 165
    assert round(0.95 ** 10, 1) == 0.6 and 1000 * 0.025 == 25
    assert round(50 * 0.6 + 8) == 38 and sum(math.comb(600, k) * math.comb(400, 50 - k) for k in range(38, 51)) / math.comb(1000, 50) > 0.005


def test_the_intervals_in_the_text():
    assert near(around(498, far() * 0.8), [496.432, 499.568], 3) and round(2.576 * 0.8, 2) == 2.06
    assert near(share_net(540, 1000), [0.509, 0.571], 3) and near(share_net(520, 1000), [0.489, 0.551], 3)
    assert near(list_net(TRIPS), [11.04, 14.96], 2) and round(1.96 * st.stdev(TRIPS) / math.sqrt(5), 2) == 1.39
    assert near(around(52, 1.96 * 1), [50.04, 53.96], 2) and near(around(48, 1.96 * 1.5), [45.06, 50.94], 2)
    assert near(around(4, far() * math.hypot(1, 1.5)), [0.47, 7.53], 2)
    error = math.hypot(share_error(0.6, 200), share_error(0.45, 200))
    assert round(far() * error, 3) == 0.097 and near(around(0.15, far() * error), [0.053, 0.247], 3)
    assert near(list_net(FEWER), [1.04, 4.96], 2)
    assert near(share_net(9, 10), [0.71, 1.09], 2) and near(wilson(9, 10), [0.596, 0.982], 3) and near(wilson(0, 20), [0, 0.161], 3)
    assert round(wilson(2, 2)[0], 2) == 0.34 and round(wilson(480, 500)[0], 2) == 0.94
    assert near(list_net(WAITS), [4.9, 20.5], 1)
    assert 0.112 < 0.2 - far() * share_error(0.2, 80) < 0.1125 and round(0.2 + far() * share_error(0.2, 80), 3) == 0.288


def test_a_net_for_the_difference_can_miss_zero_while_two_nets_overlap():
    a, b = around(52, 1.96), around(48, 1.96 * 1.5)
    assert a[0] < b[1] and 4 - 1.96 * math.hypot(1, 1.5) > 0


def test_fish_typos_and_tanks():
    assert 30 * 24 / 20 == 36 and 30 + 24 - 20 == 34
    assert (60 - 4) / 4 == 14 and 60 + 14 == 74
    # over all samples, the guess for the largest number is right on average
    for n, k in ((9, 3), (12, 4), (7, 1)):
        assert is_near(st.fmean(m + m / k - 1 for m in map(max, itertools.combinations(range(1, n + 1), k))), n)
    rows = table_of(text_of(61), "| Month | Spies | Statistics | Truth |")
    assert all(abs(int(found) - int(truth)) < abs(int(spies) - int(truth)) for _, spies, found, truth in rows)


def test_drawing_from_your_own_data():
    ways = [sum(d) for d in itertools.product((1, 2, 6), repeat=3)]
    sums = sorted({*ways})
    assert len(ways) == 27 and st.fmean(ways) / 3 == 3
    says(62, "bars " + ", ".join(str(ways.count(s)) for s in sums) + ' "' + ", ".join(map(str, sums)) + '"')
    assert st.fmean(WAITS) == 12.7
    luck = random.Random(62)
    means = sorted(st.fmean(luck.choices(WAITS, k=10)) for _ in range(20000))
    low, high = means[500], means[-501]
    assert abs(low - 7.3) < 0.4 and abs(high - 19.5) < 0.8, (low, high)
    says(62, "about 7.3 to 19.5 minutes", "It goes 5.4 down, but 6.8 up")


def test_reading_a_poll():
    assert round(100 * far() * math.sqrt((0.93 - 0.03 ** 2) / 1000), 1) == 6.0
    thumb = 100 / math.sqrt(1000)
    assert round(thumb * math.sqrt(2), 1) in (4.4, 4.5) and round(far() * 100 * math.hypot(share_error(0.41, 1000), share_error(0.43, 1000)), 1) in (4.3, 4.4)
    assert (round(0.6 - 1 / math.sqrt(80), 2), round(0.6 + 1 / math.sqrt(80), 2)) == (0.49, 0.71)


# --- practice -------------------------------------------------------------------

FOUR = [*itertools.combinations([1, 3, 5, 11], 2)]
NINE = [2, 4, 9]
R2, R3, R4 = (lambda v: round(float(v), 2)), (lambda v: round(float(v), 3)), (lambda v: round(float(v), 4))
RIGHT = {
    48: [3000, 120, F(45, 120), 3000 * F(45, 120), 8000 * F(160, 1000), "Parameter", "Statistic", "A sample", "No"],
    49: [F(240, 300), F(240, 1000), F(240 + 700, 1000), "Yes", "No", "Yes", "No", 61 - 43, F("0.6") / 2 + F("0.4") / 4],
    50: [2400 // 80, range(7, 2400, 30)[2], 100 * F(1200, 2000), F(45 + 10, 100), F("0.6") * F("0.8") + F("0.4") * F("0.3"),
         len([*itertools.combinations(range(10), 3)]), F(sum(0 in s for s in itertools.combinations(range(10), 3)), 120), "Cluster", "Stratified"],
    51: [F(1 + 3 + 5 + 11, 4), len(FOUR), min(map(st.fmean, FOUR)), max(map(st.fmean, FOUR)), st.fmean(map(st.fmean, FOUR)), F(sum(abs(st.fmean(s) - 5) <= 1 for s in FOUR), 6),
         F(sum(map(max, FOUR)), 6), ("Yes", F(sum(map(max, FOUR)), 6) < 11), "No"],
    52: [15 / math.sqrt(25), 15 / math.sqrt(100), 15 / math.sqrt(900), F(12, 2) ** 2, 50 * 4, 9, R4(left(498, 500, 1)), 2.4 / math.sqrt(64), "No"],
    53: [share_error(0.5, 100), share_error(0.5, 400), share_error(0.2, 400), share_error(0.9, 900), share_error(0.36, 64), 0.36 - 2 * share_error(0.36, 64), F(1, 4) / F(1, 10000), ("No", 0.02 * 200 < 10), F(1, 2)],
    54: [1, 1.96, 52 - 1.96, 52 + 1.96, ("No", 55 > 52 + 1.96), 240 - 1.96 * 1, F(18 + 26, 2), F(26 - 18, 2), F(26 - 18, 4)],
    55: [2 * 1.645, 2 * 1.96, 2 * 2.576, 50 - 2 * 2.576, 200 * F(5, 100), R3(0.95 ** 3), F(9, 10), "No", ("Yes", far(0.99) > far())],
    56: [1 / math.sqrt(400), 1 / math.sqrt(2500), 1.96 * share_error(0.5, 100), F(320, 400), share_error(0.8, 400), 1.96 * share_error(0.8, 400), 0.8 - 1.96 * share_error(0.8, 400), ("No", 52 - 3 < 50), "No"],
    57: [1 / F(5, 100) ** 2, 1 / F(4, 100) ** 2, F(196 * 10, 196) ** 2, math.ceil((1.96 * 15 / 3) ** 2), math.ceil((1.96 * 15 / 1.5) ** 2), math.ceil((far() / 0.1) ** 2), math.ceil((far() / 0.04) ** 2), 9, 600 / F(24, 100)],
    58: [6, st.stdev([4, 6, 8]), 2, R2(4.303 * 2 / math.sqrt(3)), R2(1.96 * 2 / math.sqrt(3)), 10 / math.sqrt(25), R2(40 - 2.064 * 2), ("Yes", t_far(300) - far() < 0.01), ("5", t_far(4) / math.sqrt(5) > t_far(9) / math.sqrt(10))],
    59: [math.hypot(3, 4), 1.96 * 5, 62 - 50 - 9.8, ("No", 12 - 9.8 > 0), ("Yes", 8 - 9.8 < 0), F(60 - 50, 100), math.hypot(share_error(0.6, 100), share_error(0.5, 100)), ("Yes", 0.1 - 1.96 * 0.07 < 0), 10],
    60: [F(3, 60), F(3, 300), F(3, 1500), 0, F(3 + 2, 5 + 4), F(2, 24), F(7, 16), 3 * 100, ("B", wilson(190, 200)[0] > wilson(3, 3)[0])],
    61: [50 * 40 / 10, 120 * 150 / 30, "Too large", "Too small", 47 + 47 / 5 - 1, 90 + 90 / 9 - 1, 30 + 30 - 1, 2 * st.fmean([19, 40, 42, 60]) - 1, 12 * 10 / 8],
    62: [len([*itertools.product(NINE, repeat=3)]), ("Yes", (2, 2, 9) in itertools.product(NINE, repeat=3)), ("No", (2, 4, 5) not in itertools.product(NINE, repeat=3)), F(4 + 9 + 9, 3), min(map(st.fmean, itertools.product(NINE, repeat=3))),
         F(sum(9 not in d for d in itertools.product(NINE, repeat=3)), 27), 4 ** 4, 1000 * F(5, 100), "No"],
    63: [100 / math.sqrt(1600), 2 * 100 / math.sqrt(1600), ("No", 40 - 36 < 5), 100 / math.sqrt(100), 100 / math.sqrt(4 * 1600), round(2.5 * math.sqrt(2), 1), ("No", 2 < 3.5), "No", F(1600, 200)],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_practice_answer_is_right(lesson):
    problems, answers = practice(LESSONS[lesson])
    assert [*problems] == [*answers] == [str(n) for n in range(1, len(RIGHT[lesson]) + 1)]
    for right, answer in zip(RIGHT[lesson], answers.values()):
        check_answer(right, answer)


# --- graphs and tools -----------------------------------------------------------

def test_the_pictures_show_everything():
    """Bells, t curves, means and nets are not cut off, and at the start a net has missed: that's what the text is about."""
    seen = 0
    for lesson in UNIT:
        for m in re.finditer(r"^```graph\n(.*?)^```$", text_of(lesson), re.S | re.M):
            graph = parse_graph(m[1])
            start = {s["name"]: s["value"] for s in graph["sliders"]}
            for item in graph["items"]:
                if item["kind"] == "samples":
                    mean, error, *wide = (evalf(e, start) for e in item["of"])
                    out = 3.5 * error + (wide[0] * error if wide else 0)
                    assert graph["x"][0] < mean - out and mean + out < graph["x"][1] and (not wide or graph["y"][1] > item["count"]), lesson
                    seen += 1
                elif item["kind"] == "spread":
                    of = [evalf(e, start) for e in item["of"]]
                    top = st.NormalDist(*of).pdf(of[0]) if item["name"] == "bell" else 0.4
                    assert graph["y"][1] * 0.25 < top < graph["y"][1], lesson
                    seen += 1
    assert seen >= 6


#: The answer of every line in these lessons that opens the math tools.
TOOLS = {
    "comb(10, 3)": 120, "wmean([0.4, 0.7], [600, 400])": 0.52, "meanerror(8, 16)": 2, "normcdf(174, 170, meanerror(8, 16))": left(2), "properror(0.4, 600)": 0.02, "zinterval(498, 4, 25)": around(498, far() * 0.8),
    "zinterval(498, 4, 25, 0.99)": around(498, far(0.99) * 0.8), "norminv(0.95)": at(0.95), "propinterval(540, 1000)": share_net(540, 1000), "meansize(1, 4)": 62, "propsize(0.03)": 1068, "propsize(0.03, 0.99, 0.1)": math.ceil(far(0.99) ** 2 * 0.09 / 0.0009),
    "tinterval([12, 15, 11, 14, 13])": list_net(TRIPS), "tinterval(40, 10, 25)": around(40, 2 * t_far(24)), "tinv(0.975, 4)": t_far(4), "meandiff(52, 10, 100, 48, 12, 64)": around(4, far() * math.hypot(1, 1.5)),
    "propdiff(120, 200, 90, 200)": around(0.15, far() * math.hypot(share_error(0.6, 200), share_error(0.45, 200))), "tinterval([3, 1, 4, 2, 5])": list_net(FEWER), "wilson(9, 10)": wilson(9, 10), "wilson(0, 20)": wilson(0, 20),
    "1 - 0.05^(1/20)": 1 - 0.05 ** 0.05, "recapture(100, 80, 16)": 500, "tanks(60, 4)": 74, f"bootstrap([{', '.join(map(str, WAITS))}], 1000, 1)": [7.3, 19.5], "propinterval(480, 1000)": share_net(480, 1000),
    "propdiff(430, 1000, 410, 1000)": around(0.02, far() * math.hypot(share_error(0.43, 1000), share_error(0.41, 1000))),
}


def test_the_tools_say_the_same():
    lines = [(n, line) for n in UNIT for line in map(unquote, re.findall(r"\(/math#([^)]+)\)", text_of(n)))]
    assert {line for _, line in lines if not line.startswith("summary")} == {*TOOLS}
    for lesson, line in lines:
        assert f"`{line}`" in text_of(lesson)
        found = run(line).value
        if line in TOOLS:
            wanted = TOOLS[line] if isinstance(TOOLS[line], list) else [TOOLS[line]]
            sizes = [v if isinstance(v, float | int) else evalf(v) for v in (found if isinstance(found, list | tuple) else [found])]
            assert len(sizes) == len(wanted) and all(abs(float(a) - float(b)) <= 6e-6 * max(1, abs(float(b))) for a, b in zip(sizes, wanted)), (line, sizes, wanted)


def test_the_checks_can_fail():
    with pytest.raises(AssertionError):
        check_formula(r"\frac{8}{\sqrt{16}} = 0.5", {})
    with pytest.raises(AssertionError):
        check_answer(15 / math.sqrt(25), "0.6")
    assert is_near(t_left(0, 5), 0.5) and abs(t_far(4) - 2.776) < 0.001 and len(LESSONS) == 16
