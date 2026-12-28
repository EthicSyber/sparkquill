r"""The lessons about chance are right: every probability is found again by listing all results, or by counting with plain Python.

SparkQuill's own tools are only compared at the end, so a mistake in them can't hide a mistake in a lesson.
"""
import itertools
import math
import random
import re
from fractions import Fraction as F
from urllib.parse import unquote

import pytest

from sparkquill.mathkit import run
from sparkquill.mathkit.expr import evalf
from sparkquill.mathkit.graph import parse_graph

from .test_curve_lessons import table_of
from .test_data_lessons import check_answer, check_formula, practice, put_in
from .test_math_lessons import BLOCK, INLINE, STATISTICS
from .texmath import is_near, value

UNIT = range(16, 32)
LESSONS = {int(p.name[:2]): p for p in STATISTICS if int(p.name[:2]) in UNIT}
FACES = range(1, 7)
TWO_DICE = list(itertools.product(FACES, repeat=2))
CARDS = [(suit, rank) for suit in "HDCS" for rank in range(1, 14)]   # 1 is the ace


def text_of(lesson: int) -> str:
    return LESSONS[lesson].read_text(encoding="utf-8")


def says(lesson: int, *phrases: str) -> None:
    for phrase in phrases:
        assert phrase in text_of(lesson), (lesson, phrase)


def chance(results, is_good) -> F:
    """The share of the results that are good."""
    results = list(results)
    return F(sum(map(bool, map(is_good, results))), len(results))


def tosses(n: int) -> list:
    return list(itertools.product("HT", repeat=n))


def drawn(bag: str, n: int) -> list:
    """All ways to draw from a bag without putting back, in order."""
    return list(itertools.permutations(bag, n))


def heads(result) -> int:
    return result.count("H")


def expect(*pairs) -> F:
    assert sum(p for _, p in pairs) == 1
    return sum((F(v) * p for v, p in pairs), F(0))


def variance(*pairs) -> F:
    return expect(*((v * v, p) for v, p in pairs)) - expect(*pairs) ** 2


DIE = [(v, F(1, 6)) for v in FACES]

# --- formulas -------------------------------------------------------------------

#: What each probability in a formula has to be.
NAMED = {
    16: {r"P(\text{more than } 4)": chance(FACES, lambda v: v > 4)},
    18: {"P(7)": chance(TWO_DICE, lambda r: sum(r) == 7)},
    21: {r"P(\text{no six})": chance(itertools.product(FACES, repeat=4), lambda r: 6 not in r), r"P(\text{at least one six})": chance(itertools.product(FACES, repeat=4), lambda r: 6 in r)},
    23: {r"P(\text{coffee} | \text{early})": F(72, 90), r"P(\text{early} | \text{coffee})": F(72, 120)},
    24: {r"P(\text{ill} | \text{positive})": F(90, 90 + 495)},
}
#: Laws with letters, which are tried out below, and what a practice problem gives.
LAWS = {
    19: {r"P(\text{not } A) = 1 - P(A)", r"P(A \text{ or } B) = P(A) + P(B) - P(A \text{ and } B)"},
    20: {r"P(A \text{ and } B) = P(A) \cdot P(B)"},
    21: {r"P(\text{at least once}) = 1 - P(\text{never}) = 1 - (1 - p)^n", r"n \ge \frac{\ln 0.1}{\ln \frac{5}{6}} \approx 12.6"},
    23: {r"P(A | B) = \frac{P(A \text{ and } B)}{P(B)}", "P(A | B) = P(A)", r"P(A \text{ and } B) = P(B) \cdot P(A | B)"},
    24: {r"P(A | B) = \frac{P(A) \cdot P(B | A)}{P(A) \cdot P(B | A) + P(\text{not } A) \cdot P(B | \text{not } A)}"},
    26: {r"\binom{n}{k} = \frac{n!}{k! \cdot (n - k)!}", r"\binom{n}{k} = \binom{n}{n - k}"},
    28: {r"E(X) = \sum x \cdot P(x)"},
    29: {r"\text{Var}(X) = \sum (x - \mu)^2 \cdot P(x)", r"\text{Var}(X) = E(X^2) - \mu^2", r"(x - \mu)^2 = x^2 - 2 \mu x + \mu^2"},
    30: {"E(X + Y) = E(X) + E(Y)", r"\text{Var}(X + Y) = \text{Var}(X) + \text{Var}(Y)"},
    31: {r"\frac{365}{365} \cdot \frac{364}{365} \cdot \frac{363}{365} \cdot \ldots \cdot \frac{343}{365} \approx 0.493"},
}
GIVEN = re.compile(r"[PE]\([^=]*\) = [\d.]+")


def formulas(lesson: int) -> list[str]:
    text = re.sub(r"^```graph.*?^```$", "", text_of(lesson), flags=re.S | re.M)
    blocks = [line.replace("&", "").replace(r"\\", "").strip() for m in re.finditer(BLOCK.pattern, text, flags=re.S | re.M) for line in m[1].splitlines() if "begin" not in line and "end{" not in line]
    return [f for f in [*blocks, *INLINE.findall(text)] if re.search(r"=|\\approx", f)]


@pytest.mark.parametrize("lesson", UNIT)
def test_every_formula_is_true(lesson):
    laws, names, there = LAWS.get(lesson, set()), NAMED.get(lesson, {}), formulas(lesson)
    assert laws <= set(there), laws - set(there)
    used = set()
    for tex in there:
        if tex in laws:
            continue
        name = next((n for n in names if tex.startswith(n + " =")), None)
        if name:
            used.add(name)
            tex = tex.replace(name, rf"\frac{{{names[name].numerator}}}{{{names[name].denominator}}}", 1)
        elif GIVEN.fullmatch(tex):
            assert f"{tex}`$" in practice_text(lesson), tex   # only a practice problem gives numbers without a reason
            continue
        check_formula(tex, {})
    assert used == {*names}


def practice_text(lesson: int) -> str:
    return text_of(lesson).split("\n## Practice\n")[1].split(":::solution")[0]


def test_the_laws_hold():
    """The laws, tried out on random events among results that aren't equally likely."""
    luck = random.Random(5)
    for _ in range(60):
        weights = [luck.randint(1, 9) for _ in range(12)]
        p = lambda event: F(sum(weights[i] for i in event), sum(weights))  # noqa: E731, B023
        everything = set(range(12))
        a, b = ({i for i in everything if luck.random() < 0.5} | {luck.randrange(12)} for _ in "ab")
        given = lambda x, y: p(x & y) / p(y)  # noqa: E731, B023
        no = everything - a
        assert p(no) == 1 - p(a) and p(a | b) == p(a) + p(b) - p(a & b) and p(a & b) == p(b) * given(a, b)
        if no:
            assert given(a, b) == p(a) * given(b, a) / (p(a) * given(b, a) + p(no) * given(b, no))
        x, y = [luck.randint(-9, 9) for _ in everything], [luck.randint(-9, 9) for _ in everything]
        mean = lambda vs: sum(v * F(w, sum(weights)) for v, w in zip(vs, weights))  # noqa: E731, B023
        assert mean([i + j for i, j in zip(x, y)]) == mean(x) + mean(y)
        m = mean(x)
        assert mean([(v - m) ** 2 for v in x]) == mean([v * v for v in x]) - m * m
    q = F(2, 7)
    for n in range(1, 6):
        never = (1 - q) ** n
        assert 1 - never == sum(math.comb(n, k) * q ** k * (1 - q) ** (n - k) for k in range(1, n + 1))
        for k in range(n + 1):
            assert math.comb(n, k) == math.factorial(n) // (math.factorial(k) * math.factorial(n - k)) == math.comb(n, n - k) == len(list(itertools.combinations(range(n), k)))
    sums = [(a + b, p * q) for (a, p), (b, q) in itertools.product(DIE, DIE)]
    assert variance(*sums) == 2 * variance(*DIE) == F(35, 6) and variance(*((a - b, p * q) for (a, p), (b, q) in itertools.product(DIE, DIE))) == F(35, 6)
    assert (F(5, 6)) ** 13 <= F(1, 10) < F(5, 6) ** 12 and round(math.log(0.1) / math.log(5 / 6), 1) == 12.6
    assert is_near(value(put_in(r"(x - \mu)^2", {"x": 7, r"\mu": 3})), 16)


# --- tables and claims ----------------------------------------------------------

def test_long_runs_and_two_dice():
    for n, k, share, more in table_of(text_of(17), "| Tosses | Heads | Share of heads | Heads more than half |"):
        assert F(int(k), int(n)) * 100 == F(share.rstrip("%")) and int(k) - int(n) // 2 == int(more)
    table = table_of(text_of(18), "| | 1 | 2 | 3 | 4 | 5 | 6 |")
    assert [[int(v) for v in row[1:]] for row in table] == [[a + b for b in FACES] for a in FACES] and [row[0].strip("*") for row in table] == list("123456")
    assert chance(TWO_DICE, lambda r: r[0] == r[1]) == chance(TWO_DICE, lambda r: sum(r) >= 10) == F(1, 6) and sum(sum(r) == 6 for r in TWO_DICE) == 5
    says(18, ", ".join(map("".join, tosses(3))), ", ".join(map("".join, tosses(2))))


def test_or_and_and():
    rows = {row[0]: row[1:] for row in table_of(text_of(19), "| Event | Students | Chance |")}
    want = {"soccer **and** chess": 5, "soccer **or** chess": 17 + 13 - 5, "only soccer": 17 - 5, "neither": 28 - 25}
    assert {k: (int(n), value(tex.strip("$`"))) for k, (n, tex) in rows.items()} == {k: (n, n / 28) for k, n in want.items()}
    assert chance(CARDS, lambda c: c[0] == "H" or c[1] == 13) == F(4, 13)
    ways = table_of(text_of(20), "| Way | Chance |")
    assert len(ways) == 4 and is_near(sum(value(tex.strip("$`").split("=")[1]) for _, tex in ways), 1)
    assert F(40, 100) * F(30, 100) == F(12, 100)
    assert round(1 - (35 / 36) ** 24, 3) == 0.491 and round(1 - 0.99 ** 300, 3) == 0.951


def test_a_bag_has_a_memory():
    assert chance(drawn("RRRBB", 2), lambda r: r == ("R", "R")) == F(3, 10) and chance(drawn("RRRBB", 2), lambda r: r == ("B", "B")) == F(1, 10) and chance(drawn("RRRBB", 2), lambda r: len(set(r)) == 2) == F(3, 5)
    for place in range(5):
        assert chance(drawn("s....", 5), lambda r: r[place] == "s") == F(1, 5)  # noqa: B023
    assert round(0.2 * 9999 / 49999, 5) == 0.04
    rows = table_of(text_of(23), "| | Coffee | No coffee | Together |")
    grid = [[int(v) for v in row[1:]] for row in rows]
    assert all(a + b == c for a, b, c in grid) and [sum(c) for c in zip(*grid[:2])] == grid[2]
    assert (grid[0][0] / grid[0][2], grid[0][0] / grid[2][0], grid[2][0] / 200) == (0.8, 0.6, 0.6)


def test_signs_and_their_causes():
    rows = [[int(v) for v in row[1:]] for row in table_of(text_of(24), "| | Positive | Negative | Together |")]
    assert rows[0] == [90, 10, 100] and rows[1] == [9900 * 5 // 100, 9900 - 495, 9900] and rows[2] == [sum(c) for c in zip(*rows[:2])]
    once = F(1, 100) * F(9, 10) / (F(1, 100) * F(9, 10) + F(99, 100) * F(1, 20))
    twice = once * F(9, 10) / (once * F(9, 10) + (1 - once) * F(1, 20))
    assert once == F(2, 13) and twice == F(36, 47) and round(100 * twice) == 77 and 15 <= 100 * once < 16


def test_counting():
    for n, ways in table_of(text_of(25), "| n | Orders of n things |"):
        assert math.factorial(int(n)) == int(ways)
    assert len(str(math.factorial(52))) == 68 and len(set(itertools.permutations("LEVEL"))) == 30 and math.perm(8, 3) == 336 and math.perm(10, 4) == 5040
    assert math.comb(5, 3) == 10 and sum(math.comb(5, k) for k in range(6)) == 32 and math.comb(6, 2) * math.comb(4, 2) == 90 and math.comb(20, 2) == 190
    box = list(itertools.combinations(["bad"] * 3 + ["good"] * 7, 4))
    assert chance(box, lambda r: r.count("bad") == 1) == F(1, 2)
    assert math.comb(49, 6) == 13983816 and 133000 < 13983816 / 104 < 135000 and round(13983816 / (math.comb(6, 3) * math.comb(43, 3))) == 57
    assert math.comb(13, 5) == 1287 and round(1287 / math.comb(52, 5), 4) == 0.0005 and 480 < math.comb(52, 5) / (4 * 1287) < 520
    assert chance(tosses(5), lambda r: heads(r) == 2) == F(5, 16)


def test_what_to_expect():
    *rows, last = table_of(text_of(28), "| Prize | Chance | Prize · chance |")
    chances = [F(1, 500), F(10, 500), F(489, 500)]
    for (prize, p, product), q in zip(rows, chances):
        assert is_near(value(p.strip("$`")), float(q)) and F(product) == int(prize) * q
    assert sum(chances) == 1 and float(last[2]) == 1 == expect(*((int(r[0]), q) for r, q in zip(rows, chances)))
    assert expect(*DIE) == F(7, 2) and variance(*DIE) == F(35, 12)
    *rows, last = table_of(text_of(29), "| Bikes | Chance | Away from 1.5 | Squared | Squared · chance |")
    bikes = [(int(r[0]), F(r[1])) for r in rows]
    assert expect(*bikes) == F(3, 2) and variance(*bikes) == F("1.05") == F(last[-1])
    for (n, p), row in zip(bikes, rows):
        away = F(row[2].strip("$`"))
        assert away == n - F(3, 2) and F(row[3]) == away ** 2 and F(row[4]) == away ** 2 * p


def test_adding_luck():
    for n in (3, 5):   # hats
        orders = list(itertools.permutations(range(n)))
        assert sum(sum(i == h for i, h in enumerate(o)) for o in orders) == len(orders)
    rows = {r[0]: [value(v.strip("$`")) for v in r[1:]] for r in table_of(text_of(30), "| | One toss | 100 tosses |")}
    coin = [(0, F(1, 2)), (1, F(1, 2))]
    assert rows == {"expected value": [0.5, 100 * expect(*coin)], "variance": [0.25, 100 * variance(*coin)], "standard deviation": [0.5, math.sqrt(100 * variance(*coin))]}


def alone(people: int, days: int = 365) -> float:
    """The chance that nobody shares a day."""
    return math.exp(sum(math.log1p(-k / days) for k in range(people)))


def test_the_surprises():
    assert round(alone(23), 3) == 0.493 and alone(22) > 0.5 > alone(23) and round(100 * (1 - alone(50))) == 97 and alone(1200, 10**6) < 0.5 < alone(1100, 10**6) and math.comb(23, 2) == 253
    curve = next(m[1] for m in re.finditer(r"^```graph\n(.*?)^```$", text_of(31), re.S | re.M))
    f = next(i for i in parse_graph(curve)["items"] if i["kind"] == "function" or "value" in i)["value"]
    for n in (2, 10, 23, 40, 60):
        assert abs(evalf(f, {"x": n}) - (1 - alone(n))) < 0.004
    rows = table_of(text_of(31), "| The car is behind | You stay | You switch |")
    assert len(rows) == 3 and [r[1] for r in rows].count("car") == 1 and [r[2] for r in rows].count("car") == 2 and all(r[1] != r[2] for r in rows)
    families = list(itertools.product("GB", repeat=2))
    assert chance([f for f in families if "G" in f], lambda f: f == ("G", "G")) == F(1, 3) and chance([f for f in families if f[0] == "G"], lambda f: f == ("G", "G")) == F(1, 2)


# --- graphs ---------------------------------------------------------------------

def test_every_tree_adds_up():
    """The branches that leave one point have chances that make 1 together."""
    seen = 0
    for lesson in UNIT:
        for m in re.finditer(r"^```graph\n(.*?)^```$", text_of(lesson), re.S | re.M):
            if "segment (0, 0) (2.2," not in m[1]:
                continue
            seen += 1
            said = [(float(x), float(y), t) for x, y, t in re.findall(r'^text \((\S+), (\S+)\) "(.+)"$', m[1], re.M)]
            first = [F(t) for x, _, t in said if x == 1.1]
            second = [F(t) for x, _, t in said if x == 4.4]
            assert sum(first) == 1 and len(first) == 2 and len(second) == 4 and sum(second[:2]) == sum(second[2:]) == 1
    assert seen == 3


# --- practice -------------------------------------------------------------------

THREE_KIDS = [f for f in itertools.product("GB", repeat=3) if "G" in f]
#: What each answer has to be: a number, or how the words start.
RIGHT = {
    16: [F(1, 6), F(1, 2), 1, 0, F(7, 20), F(13, 20), chance(CARDS, lambda c: c[0] == "H"), chance(CARDS, lambda c: c[1] > 10), F(6, 50)],
    17: [F(1, 2), 200, F(1, 2), F(140, 400), 700, "The share", "Yes", "No", 12],
    18: [chance(TWO_DICE, lambda r: sum(r) == 8), chance(TWO_DICE, lambda r: sum(r) == 3), chance(TWO_DICE, lambda r: r[0] % 2 == r[1] % 2 == 0), chance(TWO_DICE, lambda r: min(r) > 3),
         chance(tosses(3), lambda r: heads(r) == 3), chance(tosses(3), lambda r: heads(r) == 1), chance(tosses(3), lambda r: heads(r) > 1), 12, F(1, 12)],
    19: [F(3, 4), 1 - F("0.12"), chance(TWO_DICE, lambda r: sum(r) != 7), 18 + 12 - 5, 18 - 5, 40 - 25, F(5, 40), chance(CARDS, lambda c: c[0] in "HD" or c[1] == 1), F("0.5") + F("0.4") - F("0.7")],
    20: [chance(TWO_DICE, lambda r: r == (5, 5)), chance(tosses(4), lambda r: heads(r) == 4), chance(itertools.product(CARDS, CARDS), lambda r: r[0][0] in "HD" and r[1][0] == "H"), F("0.72"), F("0.02"), F("0.26"), "No", F("0.1"), F("0.9") ** 3],
    21: [chance(tosses(3), lambda r: heads(r) > 0), chance(TWO_DICE, lambda r: 6 in r), chance(itertools.product("Rgb", repeat=4), lambda r: "R" in r), 1 - F("0.9") ** 3, 1 - F("0.02"), 1 - F("0.02") * F("0.08"), "No",
         next(n for n in range(1, 9) if 1 - F(1, 2) ** n >= F(9, 10)), F(1, 2)],
    22: [chance(drawn("RRRRRBBB", 2), lambda r: r == ("R", "R")), chance(drawn("RRRRRBBB", 2), lambda r: r == ("B", "B")), chance(drawn("RRRRRBBB", 2), lambda r: len(set(r)) == 2), F(5, 8) ** 2,
         chance(itertools.permutations(CARDS, 2), lambda r: r[0][1] == r[1][1] == 1), F(13 * 12 * 11, 52 * 51 * 50), chance(drawn("ee...", 2), lambda r: r == ("e", "e")), F(1, 4), "No"],
    23: [F(40, 80), F(35 + 21, 80), F(35, 40), chance([2, 4, 6], lambda v: v == 6), chance([5, 6], lambda v: v == 6), chance([1, 2, 3, 4], lambda v: v == 3), F("0.2") / F("0.5"), F("0.06"), "No"],
    24: [20, 980 * F(4, 49), F(20, 100), F("0.08") / (F("0.08") + F("0.6") / 15), F("0.6"), F("0.024") / (F("0.024") + F("0.004")), F(1, 1) / (1 + F(1, 2)), "It goes up", "No"],
    25: [5 * 3 * 2, 5 ** 3, math.perm(5, 3), math.factorial(6), math.perm(10, 2), math.factorial(7), len(set(itertools.permutations("EVE"))), len(set(itertools.permutations("RRBBB"))), F(1, 120)],
    26: [math.comb(6, 2), math.comb(8, 3), 1, math.comb(100, 2), math.comb(8, 2), math.comb(52, 5), math.comb(5, 2) * math.comb(4, 2), F(2, math.comb(5, 2)), 2 ** 6],
    27: [F(math.comb(7, 4), math.comb(10, 4)), 1 - F(1, 6), chance(itertools.combinations("WWWWMM", 3), lambda r: r.count("W") == 2), chance(tosses(4), lambda r: heads(r) == 2), chance(tosses(6), lambda r: heads(r) == 3),
         F(1, math.comb(10, 3)), F(2, 8), F(4 * 1287, 2598960), "No"],
    28: [expect(*((v, F(1, 8)) for v in range(1, 9))), F("0.4") + 2 * F("0.2"), 5, 5 * F(1, 4) - F(7, 3) * F(3, 4), F(12, 6), 100 * F("0.04") * 50, "No", F(3, 2), 11],
    29: [variance((0, F(1, 2)), (10, F(1, 2))), 5, variance((0, F(4, 5)), (5, F(1, 5))), 2, variance((0, F(1, 2)), (1, F(1, 2))), variance((0, F(1, 5)), (1, F(4, 5))), 0, 31 - 25, 12],
    30: [3 * F(7, 2), 3 * F(35, 12), F(20, 4), 200, math.sqrt(400 / 4), math.hypot(5, 12), 6 / math.sqrt(9), 36, 1],
    31: [chance(TWO_DICE, lambda r: r[0] > r[1]), F(1, 7), F(1, 4), 1 - F(1, 4), chance(drawn("RRRBB", 2), lambda r: len(set(r)) == 2), 1 - F(2, 5) ** 3, chance(drawn("RRRBB", 2), lambda r: r[1] == "B"), 1, chance(THREE_KIDS, lambda f: f.count("G") >= 2)],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_practice_answer_is_right(lesson):
    problems, answers = practice(LESSONS[lesson])
    assert [*problems] == [*answers] == [str(n) for n in range(1, len(RIGHT[lesson]) + 1)]
    for right, answer in zip(RIGHT[lesson], answers.values()):
        check_answer(right, answer)
        for tex in INLINE.findall(answer):
            if "=" in tex:
                check_formula(tex, {})


# --- the tools ------------------------------------------------------------------

#: The answer of every line in these lessons that opens the math tools. ``tries`` depends on luck.
TOOLS = {
    "dice(1, 20)": 20, "dice(2)": 36, "dice(3)": 216, "either(1/4, 1/13, 1/52)": F(4, 13), "atleastone(1/6, 4)": F(671, 1296), "given(0.36, 0.45)": F(4, 5), "bayes(0.01, 0.9, 0.05)": F(2, 13), "perm(8, 3)": 336,
    "rearrange(4, 4, 2, 1)": 34650, "comb(10, 4)": 210, "draws(3, 10, 4, 1)": F(1, 2), "expected([300, 20, 0], [1/500, 10/500, 489/500])": 1, "expsd([0, 1, 2, 3], [0.2, 0.3, 0.3, 0.2])": math.sqrt(1.05),
    "birthday(23)": 1 - alone(23), "birthday(1200, 1000000)": 1 - alone(1200, 10**6),
}


def test_the_tools_say_the_same():
    lines = [(n, line) for n in UNIT for line in map(unquote, re.findall(r"\(/math#([^)]+)\)", text_of(n)))]
    assert {line for _, line in lines if not line.startswith("tries")} == {*TOOLS}
    for lesson, line in lines:
        assert f"`{line}`" in text_of(lesson)
        found = run(line)
        if line in TOOLS:
            size = found.value if isinstance(found.value, float | int) else evalf(found.value)
            assert is_near(float(size), float(TOOLS[line])), line
        else:
            assert abs(float(found.table["rows"][-1][2].rstrip("%")) / 100 - 1 / 6) < 0.01


def test_the_checks_can_fail():
    with pytest.raises(AssertionError):
        check_formula(r"\frac{3}{5} \cdot \frac{2}{4} = \frac{6}{25}", {})
    with pytest.raises(AssertionError):
        check_answer(F(1, 6), r"$`\frac{1}{5}`$")
