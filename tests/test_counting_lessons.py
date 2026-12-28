"""The lessons about counting are right: every equation with numbers, every table and every answer is worked out again.

Wherever it's possible, the cases are listed one by one and counted. Nothing here uses the math tools of SparkQuill, so a mistake in a
tool can't hide a mistake in a lesson.
"""
import itertools
import math
import re
from collections import Counter
from fractions import Fraction
from functools import cache
from urllib.parse import unquote

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.mathkit import run

from .test_logic_lessons import tables
from .test_math_lessons import ANSWERS, DISCRETE_MATH, INLINE, ITEM
from .test_span_lessons import before_practice, formulas

UNIT = range(32, 48)
LESSONS = {int(p.name[:2]): p for p in DISCRETE_MATH if int(p.name[:2]) in UNIT}


def text_of(lesson: int) -> str:
    return before_practice(LESSONS[lesson])


def whole_text(lesson: int) -> str:
    return LESSONS[lesson].read_text(encoding="utf-8")


# --- counting one by one -----------------------------------------------------------

def rows(size: int, places: int):
    return itertools.product(range(size), repeat=places)


def orders(n: int):
    return itertools.permutations(range(n))


def subsets(n: int, k: int) -> int:
    return sum(1 for _ in itertools.combinations(range(n), k))


def beside(row, a, b) -> bool:
    return abs(row.index(a) - row.index(b)) == 1


@cache
def wrong_hats(n: int) -> int:
    return sum(all(i != v for i, v in enumerate(p)) for p in orders(n))


@cache
def onto(n: int, k: int) -> int:
    return sum(len(set(r)) == k for r in rows(k, n))


@cache
def groups(n: int, k: int) -> int:
    """Ways to split n people into k groups: each group is named after its first member."""
    return sum(len(set(r)) == k and all(v <= len(set(r[:i])) for i, v in enumerate(r)) for r in rows(k, n))


def sums(n: int, most: int | None = None) -> list[tuple]:
    """The partitions of n, with the largest part first."""
    return [()] if n == 0 else [(k, *rest) for k in range(min(n, most or n), 0, -1) for rest in sums(n - k, k)]


def ordered(n: int) -> list[tuple]:
    return [p for s in sums(n) for p in set(itertools.permutations(s))]


def solutions(total: int, letters: int, least: int = 0) -> int:
    return sum(sum(r) == total and min(r) >= least for r in rows(total + 1, letters))


@cache
def matched(n: int) -> list[str]:
    def good(row):
        return all(row[:i].count("(") >= row[:i].count(")") for i in range(2 * n)) and row.count("(") == n
    return [row for row in map("".join, itertools.product("()", repeat=2 * n)) if good(row)]


def follow(rule, start, last: int) -> list:
    out = [*start]
    while len(out) <= last:
        out.append(rule(out))
    return out


def pay(amount: int, coins) -> int:
    return sum(sum(k * c for k, c in zip(r, coins)) == amount for r in itertools.product(*(range(amount // c + 1) for c in coins)))


def times(*brackets) -> list[int]:
    """Multiplies polynomials, each one a list of the numbers in front of 1, x, x² and so on."""
    out = [1]
    for b in brackets:
        out = [sum(out[i] * b[k - i] for i in range(len(out)) if 0 <= k - i < len(b)) for k in range(len(out) + len(b) - 1)]
    return out


# --- equations with numbers --------------------------------------------------------

NAMES = {
    "comb": math.comb, "fact": math.factorial, "F": Fraction, "S": groups, "p": lambda n, k=None: sum(k in (None, len(s)) for s in sums(n)),
    "D": wrong_hats, "C": lambda n: len(matched(n)), "ceil": math.ceil,
}


def python(tex: str) -> str:
    """The TeX of a line with numbers as Python."""
    tex = re.sub(r"\\left(?![a-z])|\\right(?![a-z])|\\[,;!]", "", tex).replace(r"\cdot", "*").replace(":", "/")
    tex = re.sub(r"\b([DC])_\{?(\d)\}?", r"\1(\2)", tex)
    while (new := re.sub(r"\\(binom|frac)\{([^{}]*)\}\{([^{}]*)\}", lambda m: f"comb({m[2]}, {m[3]})" if m[1] == "binom" else f"(F({m[2]})/({m[3]}))",
                         re.sub(r"\^\{([^{}]*)\}", r"**(\1)", tex))) != tex:
        tex = new
    tex = re.sub(r"\\lceil(.*?)\\rceil", r"ceil(\1)", tex)
    tex = re.sub(r"(\d+)!|\(([^()]*)\)!", lambda m: f"fact({m[1] or m[2]})", tex)
    return re.sub(r"\)\s*(?=\(?(?:comb|F)\()", ")*", tex.replace("^", "**"))


def number(tex: str):
    code = python(tex)
    if re.search(r"\\|[{}…_]", code) or re.search(r"(?<!\\)\b(?![SpDC]\b)[A-Za-z]\b", tex) or set(re.findall(r"[A-Za-z]+", code)) - set(NAMES):
        return None
    return eval(re.sub(r"(?<![\w*])(\d+)(?=\s*/)", r"F(\1)", code), {"__builtins__": {}}, NAMES)


#: How many lines with numbers on both sides each lesson has at least.
EQUATIONS = {32: 14, 33: 18, 34: 16, 35: 20, 36: 16, 37: 10, 38: 10, 39: 12, 40: 3, 41: 14, 42: 16, 43: 12, 44: 2, 45: 1, 46: 2, 47: 8}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_equation_with_numbers_is_right(lesson):
    count = 0
    for tex in formulas(text_of(lesson)) + formulas(whole_text(lesson).split(":::solution")[1]):
        sides = [number(side) for side in tex.split("=")] if "=" in tex else []
        known = [side for side in sides if side is not None]
        assert len(set(known)) < 2, (lesson, tex, known)
        count += len(known) > 1
    assert count >= EQUATIONS[lesson], (lesson, count)


def test_the_reader_finds_a_mistake():
    assert number(r"\frac{6!}{3! \cdot 2!}") == 60 and number(r"\binom{7}{2} \cdot 2^{3}") == 168 and number(r"\frac{1}{4}\binom{6}{3}") == 5
    assert number("S(5, 3)") == 25 and number("D_4") == 9 and number(r"\lceil 30 : 7 \rceil") == 5 and number("n + 1") is None


def test_the_general_formulas():
    c = math.comb
    for n, k in itertools.product(range(1, 6), range(1, 6)):
        assert c(n, k) == subsets(n, k) == c(n - 1, k - 1) + c(n - 1, k) and k * c(n, k) == n * c(n - 1, k - 1)
        assert sum(c(m, k) for m in range(k, n + 1)) == c(n + 1, k + 1)
        assert sum(1 for _ in itertools.combinations_with_replacement(range(n), k)) == c(n + k - 1, k)
        assert groups(n, k) == groups(n - 1, k - 1) + k * groups(n - 1, k) and onto(n, k) == math.factorial(k) * groups(n, k)
        assert onto(n, k) == sum((-1) ** j * c(k, j) * (k - j) ** n for j in range(k + 1))
        parts = [len(s) for s in sums(n)]
        less = [len(s) for s in sums(n - k)] if n >= k else []
        assert parts.count(k) == [len(s) for s in sums(n - 1)].count(k - 1) + less.count(k) == sum(max(s) == k for s in sums(n))
        assert sum(len(p) == k for p in ordered(n)) == c(n - 1, k - 1)
        for r in range(n + k + 1):
            assert c(n + k, r) == sum(c(n, j) * c(k, r - j) for j in range(r + 1))
    for n in range(1, 7):
        assert sum(k * c(n, k) for k in range(n + 1)) == n * 2 ** (n - 1) and sum(c(n, k) ** 2 for k in range(n + 1)) == c(2 * n, n)
        assert sum((-1) ** k * c(n, k) for k in range(n + 1)) == 0 and len(ordered(n)) == 2 ** (n - 1)
        assert wrong_hats(n) == sum((-1) ** k * c(n, k) * math.factorial(n - k) for k in range(n + 1))
        assert len(matched(n)) == c(2 * n, n) // (n + 1) == c(2 * n, n) - c(2 * n, n + 1) == sum(len(matched(k)) * len(matched(n - 1 - k)) for k in range(n))


# --- the text and its tables --------------------------------------------------------

def numbers(cell: str) -> list[int]:
    return [int(v) for v in re.findall(r"\d+", cell)]


def test_codes_rows_and_teams():
    assert sum("7" not in f"{n:04}" for n in range(10000)) == 6561 and sum(f"{n:04}".count("7") < 2 for n in range(10000)) == 9477
    assert sum(not beside(p, 0, 1) for p in orders(5)) == 72 and 36 ** 6 - 26 ** 6 - 10 ** 6 == 1866866560
    assert all(math.factorial(int(INLINE.sub("", r[0]) or 0)) == int(r[1]) for r in tables(LESSONS[34])[0][1:])
    assert len(str(math.factorial(20))) == 19 and round(math.factorial(20) / 10 ** 9 / 3600 / 24 / 365.25) == 77
    assert sum(max(p.index(m) for m in range(4)) - min(p.index(m) for m in range(4)) == 3 for p in orders(7)) == 576
    assert sum(not any(beside(p, a, b) for a, b in itertools.combinations((4, 5, 6), 2)) for p in orders(7)) == 1440
    assert len(set(itertools.permutations("BANANA"))) == 60 and 7 * 5 * 3 == 105
    assert len({min((0, *p), (0, *p[::-1])) for p in itertools.permutations(range(1, 6))}) == 60
    assert len({tuple(sorted(r)) for r in rows(6, 2)}) == 21


def test_pascals_triangle():
    block = re.search(r"```text\n(row 0.*?)```", whole_text(37), flags=re.S)[1]
    listed = [numbers(line) for line in block.splitlines()]
    assert listed == [[n, *(math.comb(n, k) for k in range(n + 1))] for n in range(8)]


def test_the_four_basic_formulas():
    n, k = range(5), 3
    found = [len([*f]) for f in (itertools.product(n, repeat=k), itertools.combinations_with_replacement(n, k), itertools.permutations(n, k), itertools.combinations(n, k))]
    assert found == [125, 35, 60, 10] and "the numbers are 125, 35, 60 and 10" in text_of(39)
    assert sum(sum(r) == 8 and r[0] <= 3 for r in rows(9, 3)) == 30 and solutions(8, 3) == 45 and solutions(8, 3, 1) == 21


def test_pigeons():
    assert all(any(a + b == 11 for a, b in itertools.combinations(c, 2)) for c in itertools.combinations(range(1, 11), 6))
    for friends in itertools.product((0, 1), repeat=10):  # every party with 5 people
        hands = Counter(p for pair, on in zip(itertools.combinations(range(5), 2), friends) if on for p in pair)
        assert len({hands[p] for p in range(5)}) < 5 and sum(hands[p] % 2 for p in range(5)) % 2 == 0
    for r in rows(5, 5):  # only the rests count
        assert any(sum(r[a:b]) % 5 == 0 for a in range(5) for b in range(a + 1, 6))
    added = [0, *itertools.accumulate((3, 7, 4, 12, 8))]
    assert f"the sums are {', '.join(map(str, added))}, with the rests {', '.join(str(s % 5) for s in added)}" in text_of(40)
    dots = [tuple(map(float, d)) for d in re.findall(r"\((\S+), (\S+)\)", re.search(r"^scatter .*", whole_text(40), flags=re.M)[0])]
    assert len(dots) == 5 and Counter((x > 1, y > 1) for x, y in dots)[True, False] == 2 and sum(2 ** k for k in range(10)) == 1023


def test_the_hats():
    first, second = tables(LESSONS[41])
    for order, said in first[1:]:
        right = [str(i + 1) for i, v in enumerate(numbers(order)) if v == i + 1]
        assert said == ("everybody" if len(right) == 3 else f"guest {right[0]}" if right else "nobody")
    assert len(first) == 7 and len({r[0] for r in first}) == 7
    for n, many, share in ([*map(float, r)] for r in second[1:]):
        assert many == wrong_hats(int(n)) and abs(share - many / math.factorial(int(n))) < 6e-5
    assert sum(sum(i == v for i, v in enumerate(p)) == 2 for p in orders(6)) == 135


def test_groups_and_sums():
    head, *body = tables(LESSONS[42])[0]
    assert [numbers(" ".join(r)) for r in body] == [[n, *(groups(n, k) for k in range(1, n + 1))] for n in range(1, 6)]
    assert [sum(groups(n, k) for k in range(1, n + 1)) for n in range(1, 7)] == [1, 2, 5, 15, 52, 203]
    by_parts, values, big = tables(LESSONS[43])
    for parts, listed, many in by_parts[1:]:
        found = {tuple(numbers(s)) for s in listed.split(",")}
        assert found == {s for s in sums(5) if len(s) == int(parts)} and len(found) == int(many)
    assert [int(c) for c in values[1][1:]] == [len(sums(int(c))) for c in values[0][1:]]
    listed = re.findall(r"^- (4|\d \+ .*)$", text_of(43), flags=re.M)
    assert sorted(tuple(numbers(s)) for line in listed for s in line.split(",")) == sorted(ordered(4))
    boxes = {("different", "different"): [*rows(3, 5)], ("equal", "different"): {tuple(sorted(r)) for r in rows(3, 5)}}
    boxes["different", "equal"] = {frozenset(frozenset(i for i, v in enumerate(r) if v == box) for box in range(3)) - {frozenset()} for r in rows(3, 5)}
    boxes["equal", "equal"] = {tuple(sorted(r.count(b) for b in range(3))) for r in rows(3, 5)}
    full = [150, 6, 25, 2]
    for row, no_empty in zip(big[1:], full, strict=True):
        cells = [INLINE.findall(c)[0] if "$" in c else c for c in row[2:]]
        assert [number(c.split("=")[-1]) for c in cells] == [len(boxes[row[0], row[1]]), no_empty]
    assert onto(5, 3) == 150 and solutions(5, 3, 1) == 6 and groups(5, 3) == 25 and sum(len(s) == 3 for s in sums(5)) == 2
    dots = [int(y) for y in re.findall(r"^point \(\d, (\d)\)", whole_text(43), flags=re.M)]
    assert [dots.count(y) for y in (2, 1, 0)] == [4, 2, 1] and [sum(4 >= k and p >= k for p in (4, 2, 1)) for k in range(1, 5)] == [3, 2, 1, 1]


def test_rules_that_go_back():
    def fib(a):
        return a[-1] + a[-2]
    stairs = follow(fib, (1, 2), 9)
    assert stairs == [sum(sum(r) == n for k in range(n + 1) for r in itertools.product((1, 2), repeat=k)) for n in range(1, 11)]
    assert ", ".join(map(str, stairs)) in text_of(44)
    assert [sum("11" not in "".join(r) for r in itertools.product("01", repeat=n)) for n in range(1, 6)] == [2, 3, 5, 8, 13]

    def hanoi(n):
        return 0 if n == 0 else 2 * hanoi(n - 1) + 1
    assert [hanoi(n) for n in range(1, 6)] == [1, 3, 7, 15, 31] and round((2 ** 64 - 1) / 3600 / 24 / 365.25 / 10 ** 9) in (584, 585)
    assert follow(lambda a: a[-1] + len(a), (1,), 5) == [1, 2, 4, 7, 11, 16] == [1 + n * (n + 1) // 2 for n in range(6)]
    slow, quick = re.findall(r"```python\n(.*?)```", whole_text(44), flags=re.S)
    for code in (slow, quick):
        env = {}
        exec(code, env)
        assert [env["ways"](n) for n in range(1, 11)] == stairs
    calls = follow(lambda a: a[-1] + a[-2] + 1, (1, 1), 39)
    assert 190e6 < calls[-1] < 210e6


def test_formulas_for_a_rule():
    for formula, rule, start in (
        (lambda n: 3 ** n + 2 ** n, lambda a: 5 * a[-1] - 6 * a[-2], (2, 5)), (lambda n: (2 * n + 1) * 2 ** n, lambda a: 4 * a[-1] - 4 * a[-2], (1, 6)),
        (lambda n: 2 ** n - 1, lambda a: 2 * a[-1] + 1, (0,)),
    ):
        assert follow(rule, start, 9) == [formula(n) for n in range(10)]
    golden = (1 + math.sqrt(5)) / 2
    assert [round(golden ** n / math.sqrt(5)) for n in range(20)] == follow(lambda a: a[-1] + a[-2], (0, 1), 19)
    assert f"{golden ** 10 / math.sqrt(5):.6f}".startswith("55.0036") and 2 ** 20 / 3 ** 20 < 1 / 1000


def test_brackets_that_count():
    assert times([1] * 3, [1] * 4) == [1, 2, 3, 3, 2, 1] and times([0, *[1] * 6], [0, *[1] * 6])[7] == 6
    assert [pay(n, (1, 2)) for n in range(7)] == [1, 1, 2, 2, 3, 3, 4] and times(*[[1] * 7] * 4)[:7] == [1, 4, 10, 20, 35, 56, 84]
    env = {}
    exec(re.search(r"```python\n(.*?)```", whole_text(46), flags=re.S)[1], env)
    assert all(env["change"](n, [1, 2, 5]) == pay(n, (1, 2, 5)) for n in range(20)) and [env["change"](n, range(1, n + 1)) for n in range(1, 8)] == [len(sums(n)) for n in range(1, 8)]
    fibonacci = follow(lambda a: a[-1] + a[-2], (0, 1), 9)
    assert times(fibonacci, [1, -1, -1])[:9] == [0, 1, *[0] * 7]


# --- the practice problems ----------------------------------------------------------

def both(*tests):
    return lambda r: all(t(r) for t in tests)


def words(letters: str) -> int:
    return len(set(itertools.permutations(letters)))


def pairs_up(people: int) -> int:
    return 1 if not people else (people - 1) * pairs_up(people - 2)


CATS = sum(not any(beside(p, a, b) for a, b in itertools.combinations(range(3), 2)) for p in orders(7))
HANDS = math.comb(52, 5) - math.comb(48, 5)
COUPLES = sum(all((r.index(2 * k) - r.index(2 * k + 1)) % 8 in (1, 7) for k in range(4)) for r in ((0, *p) for p in itertools.permutations(range(1, 8))))

#: For each lesson: the number that the answer has to start with, or the start of the answer in words.
PRACTICE = {
    32: [6 * 4, 12 + 7, 12 * 7, 26 ** 2 * 10 ** 3, len(range(100, 1000)), sum(set(str(n)) <= set("13579") for n in range(100, 1000)), 3 * 5 + 2,
         2 ** 4 + 2 ** 5 + 2 ** 6, sum(n % 2 and len(set(str(n))) == 2 for n in range(10, 100))],
    33: [sum(n % 7 != 0 for n in range(1, 101)), sum(1 in r for r in rows(2, 6)), 26 ** 5 - 25 ** 5, sum(len(set(r)) < 3 for r in rows(10, 3)),
         sum(not beside(p, 0, 1) for p in orders(6)), sum(math.comb(8, k) for k in range(2, 9)), sum(any(v % 2 == 0 for v in r) for r in rows(10, 3)),
         "At most two of them are broken", 26 ** 4 - 2 * 25 ** 4 + 24 ** 4],
    34: [math.factorial(5), 72, 10 * 9 * 8, len([*itertools.permutations("abcdfg", 4)]), sum(beside(p, 0, 1) for p in orders(5)),
         sum({p.index(c) for c in range(3)} in ({0, 1, 2}, {1, 2, 3}, {2, 3, 4}, {3, 4, 5}) for p in orders(6)), CATS,
         sum(all((a < 3) != (b < 3) for a, b in itertools.pairwise(p)) for p in orders(6)), len(re.search(r"0*$", str(math.factorial(10)))[0])],
    35: [words("BOOK"), words("PEPPER"), math.factorial(9) // (24 * 4), math.factorial(4), math.factorial(6) // 2, pairs_up(6), words("RRRRBB"), COUPLES, subsets(9, 2)],
    36: [subsets(6, 2), subsets(11, 9), subsets(12, 3), sum(sum(r) == 4 for r in rows(2, 10)), subsets(8, 3), sum(sum(r) == 2 for r in rows(2, 7)),
         sum(sum(r) == 3 and sum(r[:3]) == 1 for r in rows(2, 7)), subsets(6, 2) * subsets(5, 2), HANDS],
    37: [math.comb(8, 3), 2 ** 9, sum(sum(r) % 2 for r in rows(2, 6)), sum(math.comb(n, 2) for n in range(2, 6)), times(*[[1, 1]] * 5)[2], times(*[[2, 1]] * 4)[2], 0,
         next(n for n in range(99) if math.comb(n, 2) == 28), r"$`\binom{21}{8}`$"],
    38: [math.comb(9, 2), sum(math.comb(4, k) * math.comb(3, 3 - k) for k in range(4)), 4 + 12 + 12 + 4, 1 + 16 + 36 + 16 + 1, 6 * 3 // 2, "No", 12 * 4 // 6, (12 * 5 + 20 * 6) // 2, 20 * 3 * 2],
    39: [len([*itertools.combinations_with_replacement(range(5), 3)]), solutions(10, 2), solutions(6, 4), solutions(10, 3, 1), solutions(7, 3), solutions(7, 3, 2),
         len({tuple(sorted(r)) for r in rows(6, 3)}), solutions(4, 3), sum(list(r) == sorted(r) for r in rows(10, 4))],
    40: [5 + 1, math.ceil(50 / 12), 2 * 7 + 1, 10 + 2,
         "Yes" if all(any(a + b == 13 for a, b in itertools.combinations(c, 2)) for c in itertools.combinations(range(1, 13), 7)) else "No", "No", 4 * 4 + 1, 9 + 1, "Each coordinate is even or odd"],
    41: [wrong_hats(2), wrong_hats(5), 120 - wrong_hats(5), *(sum(sum(i == v for i, v in enumerate(p)) == k for p in orders(5)) for k in (1, 4)), wrong_hats(6), wrong_hats(7),
         sum(math.gcd(n, 30) == 1 for n in range(1, 1001)), "With 10" if sum((-1) ** k / math.factorial(k) for k in range(11)) > sum((-1) ** k / math.factorial(k) for k in range(12)) else "With 11"],
    42: [onto(4, 2), onto(3, 4), groups(4, 2), groups(6, 3), groups(6, 2), onto(4, 3), sum(groups(5, k) for k in range(1, 6)), onto(7, 6), r"$`\binom{n}{2}`$"],
    43: [len(ordered(6)), sum(len(p) == 3 for p in ordered(6)), len(sums(6)), sum(len(s) == 2 for s in sums(6)), sum(max(s) == 2 for s in sums(6)), sum(len(s) == 3 for s in sums(8)),
         " + ".join(str(sum(p >= k for p in (5, 3, 3, 1))) for k in range(1, 6)), sum(len(s) == 3 for s in sums(6)), solutions(6, 3, 1)],
    44: [follow(lambda a: 3 * a[-1] - 1, (2,), 3)[3], follow(lambda a: a[-1] + 2 * a[-2], (1, 1), 5)[5], *(sum(sum(r) == n for k in range(n + 1) for r in itertools.product(steps, repeat=k)) for n, steps in ((7, (1, 2)), (5, (1, 2, 3)))),
         sum("11" not in "".join(r) for r in itertools.product("01", repeat=6)), 2 ** 8 - 1, 1 + sum(range(8)), 13, sum("aa" not in "".join(r) for r in itertools.product("abc", repeat=4))],
    45: ["$`x^2 = 7x - 10`$", "$`5`$ and $`2`$", (lambda a: 4 * a[-1], (3,)), (lambda a: 7 * a[-1] - 10 * a[-2], (2, 7)), (lambda a: a[-1] + 6 * a[-2], (0, 5)),
         (lambda a: 6 * a[-1] - 9 * a[-2], (1, 6)), (lambda a: 3 * a[-1] - 4, (5,)), "$`2.73`$", (lambda a: a[-1] + 3, (1,))],
    46: [times([1, 1], [1, 1, 1])[2], times([1, 1], [1] * 3, [1] * 3)[3], times([0, *[1] * 6], [0, *[1] * 6])[5], math.comb(14, 12), pay(7, (1, 2)), pay(10, (1, 2, 5)), solutions(4, 3), "$`1, 2, 4, 8`$",
         r"$`x + x^2 + x^3 + \dots`$"],
    47: ["No", " and ".join(matched(2)), len(matched(5)), math.comb(8, 4) - len(matched(4)), r"$`1 \cdot 14 + 1 \cdot 5 + 2 \cdot 2 + 5 \cdot 1 + 14 \cdot 1`$", len(matched(4)), len(matched(3)), len(matched(3)), len(matched(4))],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_practice_answer_is_right(lesson):
    _, body = parse_front_matter(whole_text(lesson))
    problems, answers = (dict(ITEM.findall(part)) for part in ANSWERS.search(body).groups())
    assert [*problems] == [*answers] == [str(k + 1) for k in range(len(PRACTICE[lesson]))]
    for right, answer in zip(PRACTICE[lesson], answers.values()):
        first = (INLINE.findall(answer) or [""])[0]
        if isinstance(right, str):
            assert answer.startswith(right), (right, answer)
        elif isinstance(right, tuple):
            code = re.sub(r"(\d|\))\s*(?=[n(])", r"\1*", first.replace(r"\cdot", "*").replace("^", "**"))
            assert answer.startswith("$`") and [eval(code, {"n": n}) for n in range(8)] == follow(*right, 7), answer
        else:
            assert answer.startswith("$`") and int(first) == right, (right, answer)


def test_answers_that_need_a_second_look():
    def tiled(floor: frozenset) -> int:
        if not floor:
            return 1
        x, y = min(floor)
        return sum(tiled(floor - {(x, y), other}) for other in ((x + 1, y), (x, y + 1)) if other in floor)
    assert tiled(frozenset(itertools.product(range(6), range(2)))) == PRACTICE[44][7]
    assert round(1 + math.sqrt(3), 2) == 2.73 and round(1 - math.sqrt(3), 2) == -0.73
    for a, b, c, d, e in itertools.product(itertools.product((0, 1), repeat=2), repeat=5):
        assert any((p[0] + q[0]) % 2 == 0 == (p[1] + q[1]) % 2 for p, q in itertools.combinations((a, b, c, d, e), 2))
    assert not any(a + b == 13 for a, b in itertools.combinations(range(1, 7), 2))

    def crossings(people: tuple) -> int:  # the first one shakes hands with somebody, and both sides stay apart
        return 1 if not people else sum(crossings(people[1:i]) * crossings(people[i + 1:]) for i in range(1, len(people), 2))
    assert crossings(tuple(range(6))) == 5 and crossings(tuple(range(8))) == 14


# --- the math tools -----------------------------------------------------------------

SHOWN = re.compile(r"`([^`\n]+)` \(\[try it\]\(/math#([^)]+)\)\)")

#: What each line for the math tools has to answer.
TOOLS = {
    "multichoose(3, 8)": 45, "10^4 - 9^4": 3439, "perm(8, 3)": 336, "rearrange(3, 2, 1)": 60, "pascal(7)": [math.comb(7, k) for k in range(8)],
    "sum(k*comb(5, k), k, 1, 5)": 80, "multichoose(4, 6)": 84, "pigeonhole(30, 7)": 5, "derange(4)": 9, "surjections(5, 3)": 150, "stirling(5, 3)": 25, "bell(4)": 15,
    "partitions(5)": 7, "partitions(7, 3)": 4, "change(10, {1, 2, 5})": 10, "unroll([1, 1], [1, 2], 9)": [1, 2, 3, 5, 8, 13, 21, 34, 55, 89], "unroll([2], [0], 6, 1)": [2 ** n - 1 for n in range(7)],
}


def test_every_line_for_the_math_tools_works():
    seen = {}
    for lesson in UNIT:
        for line, link in SHOWN.findall(whole_text(lesson)):
            assert unquote(link) == line, (lesson, line)
            seen[line] = run(line).text
    assert len(seen) >= 20 and len([line for line in seen if line in TOOLS]) >= 14
    assert all(seen[line] == str(right) for line, right in TOOLS.items() if line in seen)
