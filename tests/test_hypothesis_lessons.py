r"""The lessons about tests are right: every way is listed or every chance added up, with plain Python.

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
from .test_distribution_lessons import at, left
from .test_math_lessons import BLOCK, INLINE, STATISTICS
from .test_sample_lessons import share_error, t_left
from .texmath import is_near

UNIT = range(64, 80)
LESSONS = {int(p.name[:2]): p for p in STATISTICS if int(p.name[:2]) in UNIT}
TRIPS = [12, 15, 11, 14, 13]
NEW, OLD = [12, 15, 14, 17], [9, 11, 12, 10]
BEFORE, AFTER = [70, 82, 64, 87, 74, 67], [72, 85, 64, 90, 78, 69]
CHANGES = [b - a for a, b in zip(BEFORE, AFTER)]
MUSIC, SILENCE = [5, 9, 8], [4, 6, 2]
DIE = [8, 12, 9, 11, 6, 14]
PEAS, RATIO = [315, 108, 101, 32], [9, 3, 3, 1]
PHONES = [[30, 20], [15, 35]]
TITANIC = [[203, 118, 178, 212], [122, 167, 528, 673]]


def text_of(lesson: int) -> str:
    return LESSONS[lesson].read_text(encoding="utf-8")


def says(lesson: int, *phrases: str) -> None:
    for phrase in phrases:
        assert phrase in text_of(lesson), (lesson, phrase)


# --- plain Python for each kind of test ------------------------------------------

def hits(n: int, p, some) -> float:
    """The chance that the number of hits is one of these."""
    return float(sum(math.comb(n, k) * F(p) ** k * (1 - F(p)) ** (n - k) for k in some))


def both_sides(k: int, n: int, p) -> float:
    """Everything that's as unlikely as ``k`` hits, or less likely."""
    chances = [math.comb(n, i) * F(p) ** i * (1 - F(p)) ** (n - i) for i in range(n + 1)]
    return float(sum(c for c in chances if c <= chances[k]))


def bell(z: float) -> float:
    return 2 * left(-abs(z))


def t_both(t: float, df: float) -> float:
    return 2 * (1 - t_left(abs(t), df))


def t_of(values, claim: float = 0) -> float:
    return (st.fmean(values) - claim) / (st.stdev(values) / math.sqrt(len(values)))


def welch(a, b) -> float:
    x, y = st.variance(a) / len(a), st.variance(b) / len(b)
    return t_both((st.fmean(a) - st.fmean(b)) / math.sqrt(x + y), (x + y) ** 2 / (x ** 2 / (len(a) - 1) + y ** 2 / (len(b) - 1)))


def two_shares(a: int, n: int, b: int, m: int) -> float:
    """How many standard errors two shares are apart, if both groups are really one."""
    return (a / n - b / m) / math.sqrt((a + b) / (n + m) * (1 - (a + b) / (n + m)) * (1 / n + 1 / m))


def deals(a, b) -> F:
    """The share of all ways to deal out the values with means at least as far apart."""
    together = [*a, *b]

    def gap(chosen) -> F:
        inside = sum(together[i] for i in chosen)
        return abs(F(inside, len(a)) - F(sum(together) - inside, len(b)))
    ways = [*itertools.combinations(range(len(together)), len(a))]
    return F(sum(gap(w) >= gap(ways[0]) for w in ways), len(ways))


def cups(right: int, n: int) -> F:
    """The chance of this many right cups or more, for somebody who guesses which ``n`` of ``2n`` they are."""
    return F(sum(len({*w} & {*range(n)}) >= right for w in itertools.combinations(range(2 * n), n)), math.comb(2 * n, n))


def chi_right(x: float, df: int) -> float:
    """The area to the right under a chi-squared curve. With x = u², it's never endlessly high."""
    top = -math.lgamma(df / 2) - df / 2 * math.log(2)
    n, step = 4000, math.sqrt(x) / 4000
    heights = [2 * math.exp(top - (i * step) ** 2 / 2) * ((i * step) ** (df - 1)) for i in range(n + 1)]
    return 1 - step / 3 * (heights[0] + heights[-1] + 4 * sum(heights[1:-1:2]) + 2 * sum(heights[2:-1:2]))


def expected(rows) -> list[list[float]]:
    columns, everything = [sum(c) for c in zip(*rows)], sum(map(sum, rows))
    return [[sum(row) * c / everything for c in columns] for row in rows]


def chi(seen, wanted) -> float:
    return sum((o - e) ** 2 / e for o, e in zip(seen, wanted))


def chi_table(rows) -> float:
    return chi(itertools.chain(*rows), itertools.chain(*expected(rows)))


def power(effect: float, error: float, z: float = at(0.975)) -> float:
    return 1 - left(z - effect / error) + left(-z - effect / error)


# --- formulas -------------------------------------------------------------------

#: Laws with letters, and claims with a chance in them, which are tried out below.
LAWS = {
    65: {r"P(X \ge 16) \approx 0.0059"},
    69: {r"P(Z > 1.96 - 2) = P(Z > -0.04) \approx 0.516", r"n = \left( \frac{2.8 \cdot \sigma}{d} \right)^2"},
    70: {r"z = \frac{\hat{p} - p}{\sqrt{\frac{p (1 - p)}{n}}}"},
    71: {r"z = \frac{\bar{x} - \mu}{\sigma / \sqrt{n}}", r"\mu = 500"},
    75: {r"\chi^2 = \sum \frac{(O - E)^2}{E}"},
    78: {r"d = \frac{\bar{x}_1 - \bar{x}_2}{s}"},
}
#: A letter that gets a number, such as ``p = 0.03``. If more follows, the rest has to be true.
NAMED = re.compile(r"(?:[pstzd]|\\alpha) (?:=|\\approx) (.+)")


@pytest.mark.parametrize("lesson", UNIT)
def test_every_formula_is_true(lesson):
    text = re.sub(r"^```graph.*?^```$", "", text_of(lesson), flags=re.S | re.M)
    blocks = [line.strip() for m in re.finditer(BLOCK.pattern, text, flags=re.S | re.M) for line in m[1].splitlines()]
    there = [f for f in [*blocks, *INLINE.findall(text)] if re.search(r"=|\\approx", f)]
    laws = LAWS.get(lesson, set())
    assert laws <= {*there}, laws - {*there}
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
    assert round(hits(20, F(1, 2), range(16, 21)), 4) == 0.0059 and round(1 - left(1.96 - 2), 3) == 0.516
    assert round(at(0.975) + at(0.8), 1) == 2.8 and round(-at(0.2), 2) == 0.84
    luck = random.Random(64)
    for _ in range(30):
        sigma, effect = luck.uniform(1, 20), luck.uniform(0.5, 5)
        n = (2.8 * sigma / effect) ** 2
        assert abs(power(effect, sigma / math.sqrt(n)) - 0.8) < 0.001
        # with two groups, chi-squared is z²
        n, p = luck.randint(30, 300), luck.uniform(0.2, 0.8)
        k = luck.randint(1, n - 1)
        assert is_near(chi([k, n - k], [n * p, n * (1 - p)]), ((k / n - p) / share_error(p, n)) ** 2, 1e-6)
        a, b = luck.randint(1, n - 1), luck.randint(1, n - 1)
        assert is_near(chi_table([[a, n - a], [b, n - b]]), two_shares(a, n, b, n) ** 2, 1e-6)
        # 0 is outside the 95% net exactly if the p-value is below 5%
        gap, error = luck.uniform(-5, 5), luck.uniform(0.5, 3)
        assert (abs(gap) > at(0.975) * error) == (bell(gap / error) < 0.05)
    assert round(power(1, math.sqrt(2 / 16)), 1) == round(power(0.5, math.sqrt(2 / 64)), 1) == 0.8


# --- claims in the text ----------------------------------------------------------

def number(cell: str) -> float:
    return float(cell.strip("*%"))


def test_cups_of_tea():
    assert cups(4, 4) == F(1, 70) and cups(3, 4) == F(17, 70) and round(100 * cups(3, 4)) == 24
    says(64, "bars " + ", ".join(str(math.comb(4, k) ** 2) for k in range(5)) + " ", "17 of 70")


def test_chances_of_heads():
    half = F(1, 2)
    assert round(100 * hits(1000, half, [500]), 1) == 2.5 and round(hits(20, half, range(12, 21)), 2) == 0.25
    assert round(1000 * hits(20, half, range(16, 21))) == 6
    assert (round(hits(18, half, range(13, 19)), 3), round(both_sides(13, 18, half), 3)) == (0.048, 0.096)
    assert round(hits(20, F(1, 6), range(7, 21)), 3) == round(both_sides(7, 20, F(1, 6)), 3) == 0.037
    assert round(hits(20, F(1, 6), [0]), 3) == round(hits(20, F(1, 6), [7]), 3) == 0.026 and hits(20, F(1, 6), [7]) < hits(20, F(1, 6), [0])
    for heads, p, verdict in table_of(text_of(67), "| Heads | p-value | At 5% |"):
        k, other = map(int, heads.split(" or "))
        assert k + other == 20 and round(both_sides(k, 20, half), 3) == float(p) and (verdict == "significant") == (float(p) <= 0.05)
    for alpha, far in table_of(text_of(67), "| $`\\alpha`$, two-sided | The result is further away than |"):
        assert float(far.split()[0]) == round(at(1 - float(alpha) / 2), 3)
    assert round(100 * (1 - left(5)), 5) == 0.00003


def test_two_ways_to_be_wrong():
    fair, loaded = F(1, 2), F(7, 10)
    assert round(hits(20, fair, [*range(6), *range(15, 21)]), 3) == 0.041 and round(hits(20, loaded, range(15, 21)), 3) == 0.416
    assert round(1 - hits(20, loaded, range(15, 21)), 3) == 0.584 and round(1 - hits(20, loaded, range(14, 21)), 3) == 0.392
    assert round(hits(20, fair, [*range(7), *range(14, 21)]), 3) == 0.115
    says(68, "0.041", "0.416", "0.584", "0.392", "0.115")


def test_power():
    assert round(power(2, 1), 3) == 0.516 and round(power(2.8, 1), 1) == 0.8
    assert next(n for n in range(1, 400) if power(2, 6 / math.sqrt(n)) >= 0.8) == 71 and next(n for n in range(1, 400) if power(1, 6 / math.sqrt(n)) >= 0.8) == 283


def test_shares_and_means():
    z = (0.85 - 0.9) / share_error(0.9, 200)
    assert round(left(z), 3) == 0.009 and round(bell(z), 3) == 0.018
    for tosses, heads, z, p in table_of(text_of(70), "| Tosses | Heads | $`z`$ | p-value |"):
        exact = (int(heads) / int(tosses) - 0.5) / share_error(0.5, int(tosses))
        assert float(z) == round(exact, 2) and (abs(bell(exact) - float(p)) < 0.005 if p != "almost 0" else bell(exact) < 1e-14)
    assert round(bell(2), 4) == 0.0455 and round(1 / bell(2)) == 22
    t = t_of(TRIPS, 11)
    assert round(t, 2) == 2.83 and round(t_both(t, 4), 3) == 0.047 and round(bell(t), 3) == 0.005
    assert round(two_shares(150, 1000, 120, 1000), 2) == 1.96 and round(bell(two_shares(150, 1000, 120, 1000)), 4) == 0.0496
    assert [st.fmean(NEW), st.fmean(OLD)] == [14.5, 10.5] and [round(st.stdev(v) / 2, 2) for v in (NEW, OLD)] == [1.04, 0.65] and round(welch(NEW, OLD), 3) == 0.022


def test_pairs():
    rows = table_of(text_of(73), "| | Ana | Ben | Cem | Dia | Eli | Fay |")
    assert [[int(v) for v in row[1:]] for row in rows] == [BEFORE, AFTER, CHANGES] and round(st.stdev(CHANGES), 2) == 1.37
    assert round(welch(BEFORE, AFTER), 2) == 0.68 and round(t_both(t_of(CHANGES), 5), 4) == 0.0086
    assert both_sides(9, 10, F(1, 2)) == 22 / 1024 and both_sides(5, 5, F(1, 2)) == 0.0625


def test_dealing_out_again():
    ways = [sum(w) for w in itertools.combinations(MUSIC + SILENCE, 3)]
    assert deals(MUSIC, SILENCE) == F(4, 20) and sorted(w for w in ways if w >= 22 or w <= 12) == [11, 12, 22, 23]
    sums = range(min(ways), max(ways) + 1)
    says(74, "bars " + ", ".join(str(ways.count(s)) for s in sums) + ' "' + ", ".join(map(str, sums)) + '"')
    assert deals([7, 8, 9], [1, 2, 3]) == F(1, 10) and round(math.comb(40, 20) / 1e9) == 138
    for each, count, smallest in table_of(text_of(74), "| Each group | Ways | Smallest two-sided p-value |"):
        n = int(each)
        assert math.comb(2 * n, n) == int(count) and round(2 / int(count), 3) == float(smallest) and deals(range(n, 2 * n), range(n)) == F(2, int(count))


def test_chi_squared():
    assert is_near(chi(DIE, [10] * 6), 4.2) and round(chi_right(4.2, 5), 2) == 0.52
    peas = [float(556 * F(r, 16)) for r in RATIO]
    rows = table_of(text_of(75), "| | Round, yellow | Round, green | Wrinkled, yellow | Wrinkled, green |")
    assert [int(v) for v in rows[0][1:]] == PEAS and [F(v) for v in rows[1][1:]] == peas
    assert round(chi(PEAS, peas), 2) == 0.47 and round(chi_right(chi(PEAS, peas), 3), 2) == 0.93
    lines = table_of(text_of(75), "| Degrees of freedom | 1 | 2 | 3 | 4 | 5 |")[0][1:]
    assert all(abs(chi_right(float(x), df) - 0.05) < 0.0002 for df, x in enumerate(lines, 1))
    assert expected(PHONES) == [[22.5, 27.5]] * 2 and round(chi_right(chi_table(PHONES), 1), 4) == 0.0026
    rows = table_of(text_of(76), "| | First class | Second class | Third class | Crew |")
    assert [[int(v) for v in row[1:]] for row in rows] == TITANIC and round(chi_table(TITANIC)) == 190
    parts = {(i, j): (TITANIC[i][j] - e) ** 2 / e for i, row in enumerate(expected(TITANIC)) for j, e in enumerate(row)}
    assert max(parts, key=parts.get) == (0, 0) and TITANIC[0][0] > expected(TITANIC)[0][0]
    assert round(203 / 325, 2) == 0.62 and round(178 / 706, 2) == 0.25


def test_many_tests():
    assert round(1 - 0.95 ** 20, 2) == 0.64 and 1 - (1 - 0.05 / 20) ** 20 < 0.05
    luck, wrong = random.Random(77), 0
    for _ in range(20000):
        total = 0.0
        for look in range(1, 11):
            total += luck.gauss(0, 1)
            if abs(total) > 1.96 * math.sqrt(look):
                wrong += 1
                break
    assert abs(wrong / 20000 - 0.19) < 0.012


def test_effects():
    error = 5 * math.sqrt(2 / 100000)
    assert round(bell(0.05 / error), 3) == 0.025
    for d, _, share in table_of(text_of(78), "| $`d`$ | Effect | A random person of the better group beats one of the other in |"):
        assert float(share.split("%")[0]) == round(100 * left(float(d) / math.sqrt(2)))
    assert round(100 * left(0.01 / math.sqrt(2)), 1) == 50.3
    assert round(bell(4 / ((7.6 - 0.4) / 2 / at(0.975))), 2) == 0.03
    error = 8 * math.sqrt(2 / 100)
    assert round(bell(4 / error), 4) == 0.0004 and [round(4 + s * at(0.975) * error, 1) for s in (-1, 1)] == [1.8, 6.2] and 2400 < 1 / bell(4 / error) < 2550


# --- practice -------------------------------------------------------------------

HALF = F(1, 2)
SEVEN = [1, 3, 2, 0, 4, 1, 3]
PLANTS = [sum(w) for w in itertools.combinations([7, 4, 1, 2], 2)]
RIGHT = {
    64: [cups(4, 4), cups(3, 3), ("No", cups(3, 3) > cups(4, 4)), cups(5, 5), HALF ** 4, HALF ** 6, "Not guilty", "The coin is fair", "Yes"],
    65: [HALF ** 10, F(11, 1024), F(1 + 10 + 45, 1024), round(56 / 1024, 3), next(k for k in range(11) if hits(10, HALF, range(k, 11)) < 0.05), "No", "No", round(hits(6, HALF, [5, 6]), 4),
         ("The 9 of 10", hits(10, HALF, [9, 10]) < hits(6, HALF, [5, 6]))],
    66: ["Two-sided", "One-sided", round(hits(20, HALF, range(15, 21)), 4), round(both_sides(15, 20, HALF), 4), 10, 2 * F("0.015"), F("0.02") / 2, 1 - F("0.04") / 2, "No"],
    67: ["Yes", "No", "No", round(at(0.975), 2), next(k for k in range(10, 21) if both_sides(k, 20, HALF) <= 0.05), ("No", both_sides(16, 20, HALF) > 0.01), ("Yes", bell(2.3) < 0.05), ("No", bell(2.3) > 0.01), round(both_sides(16, 20, HALF), 4)],
    68: ["Type 1", "Type 2", "Type 2", 200 * F(5, 100), F(5, 100), 100 * HALF, 900 * F(1, 10), F(90, 140), "No"],
    69: [1 - F(3, 10), "Up", "Down", 5 / (15 / math.sqrt(36)), math.ceil((2.8 * 10 / 5) ** 2), math.ceil((2.8 * 10 / 2.5) ** 2), round(power(1.96, 1), 1), 1, "No"],
    70: [share_error(0.5, 100), (0.6 - 0.5) / share_error(0.5, 100), 2 * F("0.023"), "Yes", (0.55 - 0.5) / share_error(0.5, 64), "No", 32 + 2 * 4, 50 * F(2, 100), ("No", 1 < 10)],
    71: [15 / math.sqrt(100), 3 / 1.5, ("Yes", bell(2) < 0.05), ("No", bell(2) > 0.01), "t", 15, 2 / (5 / math.sqrt(16)), ("No", 1.6 < 2.13), round(2.13 * 1.25)],
    72: [F(60, 1000), F(40, 1000), F(100, 2000), F(20, 1000), round(0.02 / 0.00975), ("Yes", bell(two_shares(60, 1000, 40, 1000)) < 0.05), math.hypot(3, 4), 5 - 1, "No"],
    73: ["Paired", "Two groups", "Paired", st.fmean(SEVEN), len(SEVEN) - 1, st.fmean(SEVEN) / 0.5, sum(v > 0 for v in SEVEN), F(2, 2 ** 7), "No"],
    74: [len(PLANTS), F(11, 2), F(11, 2) - F(3, 2), min(PLANTS), sum(abs(s - 7) >= 4 for s in PLANTS), deals([7, 4], [1, 2]), math.comb(8, 4), F(2, 70), F(39, 3000)],
    75: [25, F(25, 25), F(25, 25), chi([30, 20], [25, 25]), 1, ("No", 2 < 3.84), 120 * F(1, 4), chi([30, 48, 42], [30, 60, 30]), ("No", 7.2 > 5.99)],
    76: [F(60, 100), F(60 + 30, 200), 60 * F(50, 100), 50 * F(40, 100), 30 - 20, F(10 ** 2, 20), 1, ("Yes", 5.1 > 3.84), (3 - 1) * (4 - 1)],
    77: [100 * F(5, 100), F(95, 100) ** 2, 1 - F(95, 100) ** 2, round(1 - 0.95 ** 10, 3), F(5, 1000), ("No", 0.02 > 0.005), ("Yes", 0.001 <= 0.005), F(5, 100) / 5, "No"],
    78: [F(54 - 50, 8), F(3, 2) / 15, "Yes", "No", "Yes", "The one with 10 people", F(2, 8), "No", 0],
    79: ["Two shares", "A t-test of the differences", "Chi-squared fit", "A chi-squared table", "A t-test", "The sign test", 16 / F(1) ** 2, F(6, 2), "No"],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_practice_answer_is_right(lesson):
    problems, answers = practice(LESSONS[lesson])
    assert [*problems] == [*answers] == [str(n) for n in range(1, len(RIGHT[lesson]) + 1)]
    for right, answer in zip(RIGHT[lesson], answers.values()):
        check_answer(right, answer)


# --- graphs and tools -----------------------------------------------------------

def test_the_pictures_show_everything():
    """No curve or bar is cut off at the top, and none is so low that you can't see it."""
    seen = 0
    for lesson in UNIT:
        for m in re.finditer(r"^```graph\n(.*?)^```$", text_of(lesson), re.S | re.M):
            graph = parse_graph(m[1])
            start = {s["name"]: s["value"] for s in graph["sliders"]}
            for item in graph["items"]:
                if item["kind"] == "spread":
                    of = [evalf(e, start) for e in item["of"]]
                    tops = {"bell": lambda *a: st.NormalDist(*a).pdf(a[0]), "student": lambda *a: 0.4, "chisquare": lambda *a: 0.16, "binomial": lambda n, p: max(hits(int(n), p, [k]) for k in range(int(n) + 1))}
                    assert graph["y"][1] * 0.25 < tops[item["name"]](*of) < graph["y"][1], lesson
                    seen += 1
    assert seen >= 15


#: The answer of every line in these lessons that opens the math tools.
TOOLS = {
    "binomcdf(20, 1/2, 15)": hits(20, HALF, range(16)), "binomtest(16, 20, 1/2)": both_sides(16, 20, HALF), "binomtest(7, 20, 1/6)": both_sides(7, 20, F(1, 6)), "testsize(2, 6, 0.8)": 71, "testpower(2, 6, 36)": power(2, 1),
    "proptest(170, 200, 0.9)": bell(0.05 / share_error(0.9, 200)), "binomtest(170, 200, 0.9)": both_sides(170, 200, F(9, 10)), "ztest(496, 500, 12, 36)": bell(2), "ttest([12, 15, 11, 14, 13], 11)": t_both(t_of(TRIPS, 11), 4),
    "ttest(13, 11, 1.58, 5)": t_both(2 / (1.58 / math.sqrt(5)), 4), "proptest(150, 1000, 120, 1000)": bell(two_shares(150, 1000, 120, 1000)), "ttest([12, 15, 14, 17], [9, 11, 12, 10])": welch(NEW, OLD),
    "ttest([2, 3, 0, 3, 4, 2])": t_both(t_of(CHANGES), 5), "binomtest(9, 10, 1/2)": both_sides(9, 10, HALF), "shuffle([5, 9, 8], [4, 6, 2])": deals(MUSIC, SILENCE), "fisher(4, 0, 0, 4)": 2 * cups(4, 4),
    "chisqfit([8, 12, 9, 11, 6, 14])": chi_right(4.2, 5), "chisqfit([315, 108, 101, 32], [9, 3, 3, 1])": chi_right(chi(PEAS, [556 * r / 16 for r in RATIO]), 3), "chisqtable([[30, 20], [15, 35]])": chi_right(chi_table(PHONES), 1),
    "fisher(7, 3, 2, 8)": deals([1] * 7 + [0] * 3, [1] * 2 + [0] * 8), "meandiff(54, 8, 100, 50, 8, 100)": [4 + s * at(0.975) * 8 * math.sqrt(0.02) for s in (-1, 1)], "ztest(54, 8, 100, 50, 8, 100)": bell(4 / (8 * math.sqrt(0.02))),
}


def test_the_tools_say_the_same():
    lines = [(n, line) for n in UNIT for line in map(unquote, re.findall(r"\(/math#([^)]+)\)", text_of(n)))]
    assert {line for _, line in lines} == {*TOOLS}
    for lesson, line in lines:
        assert f"`{line}`" in text_of(lesson)
        found = run(line).value
        wanted = TOOLS[line] if isinstance(TOOLS[line], list) else [TOOLS[line]]
        sizes = [v if isinstance(v, float | int) else evalf(v) for v in (found if isinstance(found, list | tuple) else [found])]
        assert len(sizes) == len(wanted) and all(abs(float(a) - float(b)) <= 6e-6 * max(1, abs(float(b))) for a, b in zip(sizes, wanted)), (line, sizes, wanted)


def test_the_checks_can_fail():
    with pytest.raises(AssertionError):
        check_formula(r"\frac{45}{125} = 0.05", {})
    with pytest.raises(AssertionError):
        check_answer(cups(3, 3), r"$`\dfrac{1}{70}`$")
    assert abs(chi_right(3.8415, 1) - 0.05) < 1e-4 and deals([1, 2], [1, 2]) == 1 and len(LESSONS) == 16
