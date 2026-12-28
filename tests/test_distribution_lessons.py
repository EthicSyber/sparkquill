r"""The lessons about distributions are right: every chance is found again by listing all results, by adding bars, or with ``statistics.NormalDist``.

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

from .test_chance_lessons import FACES, chance, expect, heads, tosses, variance
from .test_chance_lessons import LESSONS as CHANCE
from .test_curve_lessons import table_of
from .test_data_lessons import check_answer, check_formula, practice
from .test_math_lessons import BLOCK, INLINE, STATISTICS
from .texmath import is_near, value

UNIT = range(32, 48)
LESSONS = {int(p.name[:2]): p for p in STATISTICS if int(p.name[:2]) in UNIT}
CAKES = [(0, F("0.1")), (1, F("0.2")), (2, F("0.35")), (3, F("0.25")), (4, F("0.1"))]
CALLS = [(0, F("0.25")), (1, F("0.35")), (2, F("0.15")), (3, F("0.1")), (4, F("0.15"))]


def text_of(lesson: int) -> str:
    return LESSONS[lesson].read_text(encoding="utf-8")


def says(lesson: int, *phrases: str) -> None:
    for phrase in phrases:
        assert phrase in text_of(lesson), (lesson, phrase)


# --- plain Python for each distribution -----------------------------------------

def hits(n: int, p, low: int, high: int | None = None):
    """The chance of ``low`` to ``high`` hits in ``n`` tries."""
    return sum(math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(low, (low if high is None else high) + 1))


def events(mean: float, low: int, high: int | None = None) -> float:
    return sum(math.exp(-mean + k * math.log(mean) - math.lgamma(k + 1)) for k in range(low, (low if high is None else high) + 1))


def left(x: float, mean: float = 0, sd: float = 1) -> float:
    return st.NormalDist(mean, sd).cdf(x)


def at(area: float, mean: float = 0, sd: float = 1) -> float:
    return st.NormalDist(mean, sd).inv_cdf(area)


def total(pairs, is_good) -> F:
    return sum(p for v, p in pairs if is_good(v))


# --- formulas -------------------------------------------------------------------

#: Laws with letters, which are tried out below.
LAWS = {
    33: {r"P(X = k) = \binom{n}{k} \cdot p^k \cdot (1 - p)^{n - k}"},
    35: {r"\mu = n \cdot p", r"p - p^2 = p \cdot (1 - p)", r"\sigma = \sqrt{n \cdot p \cdot (1 - p)}"},
    36: {r"P(X = k) = (1 - p)^{k - 1} \cdot p", r"w = 1 + (1 - p) \cdot w", r"p \cdot w = 1"},
    37: {r"n \cdot p = 3", r"P(X = k) = e^{-\mu} \cdot \frac{\mu^k}{k!}"},
    39: {"e^{-x/10} = 0.5"},
    40: {r"f(x) = \frac{1}{\sigma \sqrt{2 \pi}} \cdot e^{-\frac{(x - \mu)^2}{2 \sigma^2}}"},
    41: {r"z = \frac{x - \mu}{\sigma}"},
    42: {r"z \approx 1.645", r"x = \mu + z \cdot \sigma"},
    44: {r"\mu = n p", r"\sigma = \sqrt{n p (1 - p)}"},
}
#: A letter that gets a number, such as ``n = 160``. If more follows, the rest has to be true.
NAMED = re.compile(r"[npxz] (?:=|\\approx) (.+)")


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
    luck = random.Random(6)
    for _ in range(30):
        n, p = luck.randint(1, 6), F(luck.randint(1, 8), 9)
        counted = {k: F(0) for k in range(n + 1)}
        for result in itertools.product((0, 1), repeat=n):
            counted[sum(result)] += math.prod(p if hit else 1 - p for hit in result)
        assert all(counted[k] == hits(n, p, k) for k in counted)
        assert expect(*counted.items()) == n * p and variance(*counted.items()) == n * p * (1 - p)
        waits = [(1 - p) ** (k - 1) * p for k in range(1, 400)]
        assert is_near(float(sum(waits[:n])), float(1 - (1 - p) ** n)) and is_near(math.fsum(k * float(w) for k, w in enumerate(waits, 1)), float(1 / p))
        mean = luck.uniform(0.2, 9)
        many = [(k, events(mean, k)) for k in range(80)]
        m = math.fsum(k * q for k, q in many)
        assert is_near(m, mean) and is_near(math.fsum((k - m) ** 2 * q for k, q in many), mean)
        assert all(abs(hits(10**6, mean / 10**6, k) - q) < 1e-5 for k, q in many[:12])
        mu, sigma, x = luck.uniform(-5, 5), luck.uniform(0.3, 4), luck.uniform(-9, 9)
        height = math.exp(-((x - mu) ** 2) / (2 * sigma ** 2)) / (sigma * math.sqrt(2 * math.pi))
        assert is_near(height, st.NormalDist(mu, sigma).pdf(x)) and is_near(left(x, mu, sigma), left((x - mu) / sigma)) and is_near(at(left(1.3), mu, sigma), mu + 1.3 * sigma)


# --- tables and claims ----------------------------------------------------------

def numbers(row) -> list[float]:
    return [float(v.strip("*%")) for v in row[1:]]


def test_tables_of_chances():
    chances = [p for _, p in CAKES]
    assert sum(chances) == 1 and expect(*CAKES) == F("2.05")
    assert [F(v) for v in table_of(text_of(32), "| Cakes | 0 | 1 | 2 | 3 | 4 |")[0][1:]] == chances
    assert [F(v) for v in table_of(text_of(32), "| At most | 0 | 1 | 2 | 3 | 4 |")[0][1:]] == [*itertools.accumulate(chances)]
    five = table_of(text_of(33), "| Hits | 0 | 1 | 2 | 3 | 4 | 5 |")[0][1:]
    assert [F(v) for v in five] == [hits(5, F(4, 5), k) for k in range(6)]


def test_at_most_and_at_least():
    assert round(hits(10, 0.25, 5, 10), 3) == 0.078 and round(hits(160, 0.95, 151, 160), 2) == 0.72 and round(hits(155, 0.95, 151, 155), 2) == 0.11
    said = {"at most 3": (0, 3), "fewer than 3": (0, 2), "at least 3": (3, 9), "more than 3": (4, 9), "from 3 to 6": (3, 6)}
    rows = dict(table_of(text_of(34), '| Question | With "at most" |'))
    for question, (a, b) in said.items():
        ends = [int(n) for n in re.findall(r"at most (\d)", rows[question])]
        most = [hits(9, F(1, 3), 0, n) for n in ends]
        assert (1 - most[0] if rows[question].startswith("1 minus") else most[0] - sum(most[1:])) == hits(9, F(1, 3), a, b), question


def test_waits_and_rare_events():
    assert round((5 / 6) ** 6, 3) == 0.335 and round((5 / 6) ** 12, 3) == 0.112
    assert round(500 * events(3, 0)) == 25 and round(500 * events(3, 8)) == 4
    rows = table_of(text_of(37), "| Deaths in a report | 0 | 1 | 2 | 3 | 4 |")
    seen, wanted = numbers(rows[0]), numbers(rows[1])
    assert sum(seen) == 200 and sum(k * v for k, v in enumerate(seen)) == 122 and wanted == [round(200 * events(0.61, k), 1) for k in range(5)]
    assert round(math.exp(-1), 3) == 0.368


def test_a_triangle_is_a_density():
    """Two people come at random within 10 minutes. The one who comes first waits."""
    n = 400
    waits = [abs(a - b) * 10 / n for a in range(n) for b in range(n)]
    for x in (4, 5):
        assert abs(sum(w > x for w in waits) / len(waits) - ((10 - x) / 10) ** 2) < 0.003


def test_the_bell():
    assert [round(100 * (left(k) - left(-k)), d) for k, d in ((1, 0), (2, 0), (3, 1))] == [68, 95, 99.7]
    head = "| z | 0 | 0.5 | 1 | 1.25 | 1.5 | 2 | 2.5 | 3 |"
    assert numbers(table_of(text_of(41), head)[0]) == [round(left(float(z)), 4) for z in head.split(" | ")[1:-1] + ["3"]]
    head = "| Area to the left | 0.9 | 0.95 | 0.975 | 0.99 | 0.995 |"
    assert numbers(table_of(text_of(42), head)[0]) == [round(at(a), 3) for a in (0.9, 0.95, 0.975, 0.99, 0.995)]
    assert round(1 - left(182, 170, 8), 4) == 0.0668 and round(left(174, 170, 8) - left(166, 170, 8), 3) == 0.383
    assert round(at(0.99, 500, 4), 1) == 509.3 and round(at(0.99, 500, 1), 1) == 502.3 and round(at(0.1, 500, 20), 1) == 474.4
    says(41, "0.3413 instead of 0.8413")
    assert round(left(1) - 0.5, 4) == 0.3413


def test_sums_and_differences_of_bells():
    assert round(math.sqrt(12) * 14, 1) == 48.5 and round(1 - left(1000, 900, math.sqrt(12) * 14), 2) == 0.02 and 1 - left(1000, 750, math.sqrt(10) * 14) < 1e-7
    assert round(left(0, 0.1, math.hypot(0.03, 0.03)), 3) == 0.009
    bea = left(0, 0.4, math.hypot(0.3, 0.3))
    assert round(1 - bea, 2) == 0.83 and round(1 / bea) == 6


def test_bells_and_bars():
    assert round(hits(400, 0.1, 51, 400), 3) == 0.044 and round(1 - left(1.75), 2) == 0.04
    assert (round(hits(100, 0.5, 40, 60), 4), round(left(60, 50, 5) - left(40, 50, 5), 4), round(left(60.5, 50, 5) - left(39.5, 50, 5), 4)) == (0.9648, 0.9545, 0.9643)
    ways = [sum(sum(r) == s for r in itertools.product(FACES, repeat=3)) for s in range(3, 19)]
    says(45, "bars " + ", ".join(map(str, ways)) + ' "' + ", ".join(map(str, range(3, 19))) + '"')
    assert ways[0] == 1 and ways[7] == 27 and round(1 - left(5, 4, 0.5), 3) == 0.023
    assert round(left(0, 20, 25), 2) == 0.21 and round(1 / (1 - left(5)) / 1e6, 1) == 3.5 and math.erfc(10 / math.sqrt(2)) / 2 * 4.4e17 < 1e-4
    assert round(0.98 ** 90, 3) == 0.162 and round(math.exp(-1.8), 3) == 0.165
    late = 1 - events(90, 0, 110)
    assert round(late, 3) == 0.018 and round(1 - left(110.5, 90, math.sqrt(90)), 3) == 0.015 and 50 < 1 / late < 70


# --- practice -------------------------------------------------------------------

#: What each answer has to be: a number, a number that is rounded to some digits, or how the words start.
R3, R4 = (lambda v: round(float(v), 3)), (lambda v: round(float(v), 4))
RIGHT = {
    32: [1 - sum(p for _, p in CALLS[:4]), total(CALLS, lambda v: v <= 1), total(CALLS, lambda v: v >= 2), total(CALLS, lambda v: v >= 1), expect(*CALLS), F(1, 20), chance(range(1, 21), lambda v: v > 15), "No", F("0.8") - F("0.45")],
    33: [chance(tosses(4), lambda r: heads(r) == 2), chance(tosses(5), lambda r: heads(r) == 3), hits(3, F(4, 5), 2), hits(3, F(4, 5), 3), chance(itertools.product(FACES, repeat=4), lambda r: r.count(6) == 1), hits(4, F(1, 10), 2), "No", "No",
         next(F(k, 100) for k in range(1, 50) if hits(2, F(k, 100), 1) == F("0.375"))],
    34: [chance(tosses(4), lambda r: heads(r) <= 2), chance(tosses(4), lambda r: heads(r) >= 3), chance(tosses(4), lambda r: heads(r) <= 3), hits(3, F(4, 5), 2, 3), hits(3, F(4, 5), 0, 1), 1 - hits(3, F(1, 10), 0), 7, F("0.7") - F("0.25"), len(range(12, 16))],
    35: [100 * F("0.2"), math.sqrt(100 * 0.2 * 0.8), 40 * F("0.15"), 100 * F("0.9"), math.sqrt(100 * 0.9 * 0.1), F(18, 36), ("Yes", 40 > 20 + 2 * math.sqrt(120 * 5 / 36)), F(1, 2), 20 / (1 - F(16, 20))],
    36: [chance(tosses(3), lambda r: r == ("T", "T", "H")), chance(tosses(3), lambda r: heads(r) > 0), 2, F("0.8") ** 2 * F("0.2"), 1 - F("0.8") ** 3, 5, F("0.3") ** 3, 20, 8],
    37: [R3(events(2, 0)), R3(events(2, 1)), R3(1 - events(2, 0, 1)), 4, 3, 3, R3(events(2.5, 0)), 6, next(k / 100 for k in range(1, 500) if is_near(events(k / 100, 1), events(k / 100, 0) / 2))],
    38: [F(6, 20), F(8, 20), 0, F(1, 8), F(10 - 7, 8), F(1, 2) - F(2, 8), 1 - F(1, 2) * 2 * F(1, 4), F(6, 10) ** 2, "No"],
    39: [R3(math.exp(-1)), R3(1 - math.exp(-2)), R3(1 - math.exp(-2 / 4)), R3(math.exp(-1 / 4)), 6, F(1, 2), 8, "No", F(1, 2) ** 2],
    40: [68, (100 - 68) / 2, (100 - 95) / 2, 50 + 34, 95, F(1, 2), F(62 - 38, 4), F("0.3") / 2, F(95 - 68, 2)],
    41: [F(6, 4), R4(left(1.5)), R4(1 - left(1.5)), R4(left(-1)), F("0.9772") - 1 + F("0.8413"), 2 * F("0.9772") - 1, F(1, 2), R4(left(-2)), R4(left(2) - left(1))],
    42: [R3(at(0.95)), 75 + 40, R3(at(0.1)), 19.6, 95, round(at(0.995, 100, 10)), round(at(0.005, 100, 10)), R3(at(0.95)), 5],
    43: [50, math.hypot(3, 4), -10, math.hypot(3, 4), 4 * 50, math.sqrt(4) * 6, F(224 - 200, 12), F(1, 2), 12 / math.sqrt(9)],
    44: [50, 5, F("9.5") / 5, F(1) - F("0.9713"), 59.5, 74.5, ("Yes", min(200 * 0.1, 200 * 0.9) >= 10), ("No", 1000 * 0.004 < 10), 100 * F(1, 4)],
    45: [sum(sum(r) == 6 for r in itertools.product(FACES, repeat=3)), sum(sum(r) == 11 for r in itertools.product(FACES, repeat=3)), 5 / math.sqrt(100), F(1) / F(1, 2), F(1) - F("0.9772"), 30 / math.sqrt(36), "No", "Yes", 10 ** 2],
    46: [F(0 - 30, 20), R4(left(-1.5)), "No", "No", "Yes", "No", 50 * F("0.8"), 68, "No"],
    47: ["Binomial", "Exponential", "Poisson", "Geometric", "Normal", "Uniform", R3(events(0.1, 0)), 20, 2],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_practice_answer_is_right(lesson):
    problems, answers = practice(LESSONS[lesson])
    assert [*problems] == [*answers] == [str(n) for n in range(1, len(RIGHT[lesson]) + 1)]
    for right, answer in zip(RIGHT[lesson], answers.values()):
        check_answer(right, answer)


# --- graphs and tools -----------------------------------------------------------

def bars_of(name: str, of: list[float]) -> dict[int, float]:
    first = {"binomial": lambda k: hits(round(of[0]), of[1], k), "poisson": lambda k: events(of[0], k), "geometric": lambda k: (1 - of[0]) ** (k - 1) * of[0]}[name]
    return {k: first(k) for k in range(name == "geometric", round(of[0]) + 1 if name == "binomial" else 300)}


def test_every_picture_shows_the_whole_hill():
    """Where a lesson draws bars or a bell, almost nothing is cut off at the sides, and nothing at the top."""
    seen = 0
    for lesson in UNIT:
        for m in re.finditer(r"^```graph\n(.*?)^```$", text_of(lesson), re.S | re.M):
            graph = parse_graph(m[1])
            start = {s["name"]: s["value"] for s in graph["sliders"]}
            for item in (i for i in graph["items"] if i["kind"] == "spread"):
                seen += 1
                of, (low, high), top = [evalf(e, start) for e in item["of"]], graph["x"], graph["y"][1]
                if item["name"] == "bell":
                    inside, highest = left(high, *of) - left(low, *of), st.NormalDist(*of).pdf(of[0])
                else:
                    bars = bars_of(item["name"], of)
                    inside, highest = sum(p for k, p in bars.items() if low < k < high), max(bars.values())
                assert inside > 0.97 and top * 0.25 < highest < top, (lesson, item["name"], inside, highest)
    assert seen >= 14


#: The answer of every line in these lessons that opens the math tools.
TOOLS = {
    "expected([0, 1, 2, 3, 4], [0.1, 0.2, 0.35, 0.25, 0.1])": 2.05, "binompdf(5, 0.8, 3)": hits(5, 0.8, 3), "binomial(5, 0.8)": 4, "binomcdf(10, 0.25, 4)": hits(10, 0.25, 0, 4), "binombetween(10, 0.25, 5, 10)": hits(10, 0.25, 5, 10),
    "binombetween(155, 0.95, 151, 155)": hits(155, 0.95, 151, 155), "binomial(60, 1/6)": 10, "geompdf(1/6, 3)": F(25, 216), "geomcdf(1/6, 4)": F(671, 1296), "poissonpdf(3, 8)": events(3, 8), "poissoncdf(3, 2)": events(3, 0, 2),
    "expcdf(10, 5)": 1 - math.exp(-0.5), "normbetween(162, 178, 170, 8)": left(1) - left(-1), "normcdf(180, 170, 8)": left(1.25), "normbetween(166, 174, 170, 8)": left(0.5) - left(-0.5), "normcdf(1.25)": left(1.25), "norminv(0.95, 170, 8)": at(0.95, 170, 8),
    "normcdf(0, 0.1, 0.0424)": left(0, 0.1, 0.0424), "normcdf(1000, 900, 48.5)": left(1000, 900, 48.5), "binombetween(100, 0.5, 40, 60)": hits(100, 0.5, 40, 60), "normbetween(39.5, 60.5, 50, 5)": left(2.1) - left(-2.1),
    "poissoncdf(1.8, 0)": math.exp(-1.8), "normcdf(110.5, 90, sqrt(90))": left(110.5, 90, math.sqrt(90)),
}


def test_the_tools_say_the_same():
    lines = [(n, line) for n in UNIT for line in map(unquote, re.findall(r"\(/math#([^)]+)\)", text_of(n)))]
    assert {line for _, line in lines if not line.startswith("summary")} == {*TOOLS}
    for lesson, line in lines:
        assert f"`{line}`" in text_of(lesson)
        found = run(line)
        if line in TOOLS:
            size = found.value if isinstance(found.value, float | int) else evalf(found.value)
            assert is_near(float(size), float(TOOLS[line]), 1e-6), line


def test_the_checks_can_fail():
    with pytest.raises(AssertionError):
        check_formula(r"\binom{5}{3} \cdot 0.8^3 \cdot 0.2^2 = 0.02048", {})
    with pytest.raises(AssertionError):
        check_answer(hits(3, F(4, 5), 2), "0.128")
    assert value(r"\binom{5}{3}") == 10 and len(CHANCE) == 16 and len(LESSONS) == 16
