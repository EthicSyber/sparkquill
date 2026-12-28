"""The lessons about whole numbers and primes are right: every calculation, every table and every answer is worked out again.

Everything is found by trying one number after the other. Nothing here uses the number tools of SparkQuill, so a mistake in a tool
can't hide a mistake in a lesson.
"""
import itertools
import math
import re
from fractions import Fraction
from urllib.parse import unquote

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.mathkit import run

from .test_counting_lessons import number, numbers
from .test_logic_lessons import tables
from .test_math_lessons import ANSWERS, DISCRETE_MATH, INLINE, ITEM
from .test_span_lessons import before_practice, formulas

UNIT = range(64, 80)
LESSONS = {int(p.name[:2]): p for p in DISCRETE_MATH if int(p.name[:2]) in UNIT}


def text_of(lesson: int) -> str:
    return before_practice(LESSONS[lesson])


def whole_text(lesson: int) -> str:
    return LESSONS[lesson].read_text(encoding="utf-8")


# --- whole numbers by trying -----------------------------------------------------------

def splits(n: int) -> list[int]:
    return [d for d in range(1, n + 1) if n % d == 0]


def common(a: int, b: int) -> int:
    return max(d for d in range(1, max(a, b) + 1) if a % d == b % d == 0)


def multiple(*ns: int) -> int:
    return next(m for m in itertools.count(1) if all(m % n == 0 for n in ns))


def is_prime(n: int) -> bool:
    return n > 1 and all(n % d for d in range(2, math.isqrt(n) + 1))


def strangers(n: int) -> int:
    return sum(common(k, n) == 1 for k in range(1, n + 1))


def first(fits, start: int = 0) -> int:
    return next(x for x in itertools.count(start) if fits(x))


def written(n: int, base: int) -> str:
    return (written(n // base, base) if n >= base else "") + "0123456789ABCDEF"[n % base]


def order(a: int, n: int) -> int:
    return first(lambda k: a ** k % n == 1, 1)


# --- the calculations in the text ----------------------------------------------------------

def value(tex: str):
    """The number that a formula stands for, or None if there's a letter in it."""
    tex = re.sub(r"\\text\{(\w+)\}_\{(\d+)\}", lambda m: str(int(m[1], int(m[2]))) if m[1].isalnum() and m[1] != "lcm" else m[0], tex)
    tex = re.sub(r"\b([\d\\, ]*\d)_\{?(\d+)\}?", lambda m: str(int(re.sub(r"\D", "", m[1]), int(m[2]))), tex)
    tex = re.sub(r"\\gcd\((\d+), (\d+)\)", lambda m: str(common(int(m[1]), int(m[2]))) if m[2] != "0" else m[1], tex)
    tex = re.sub(r"\\text\{lcm\}\(([\d, ]+)\)", lambda m: str(multiple(*numbers(m[1]))), tex)
    tex = re.sub(r"\\varphi\((\d+)\)", lambda m: str(strangers(int(m[1]))), tex)
    tex = tex.replace(")(", r") \cdot (")
    if ", " in tex or r"\varphi" in tex or re.search(r"\b[a-zA-Z]\b", tex):
        return None
    if " \\bmod " in tex:
        left, right = tex.split(" \\bmod ")
        a, n = number(left), number(right)
        return None if a is None or n is None else a % n
    return number(tex)


#: How many calculations with numbers on both sides each lesson has at least, and how many of them are on a clock.
COUNT = {
    64: (8, 0), 65: (12, 0), 66: (18, 0), 67: (17, 0), 68: (11, 0), 69: (6, 0), 70: (10, 0), 71: (14, 0), 72: (1, 0), 73: (8, 10), 74: (9, 1), 75: (7, 1), 76: (6, 0), 77: (8, 7), 78: (6, 6), 79: (16, 3),
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_calculation_is_right(lesson):
    plain = clocks = 0
    for tex in formulas(text_of(lesson)) + formulas(whole_text(lesson).split(":::solution")[1]):
        if tex == "9 + 5 = 2":  # the hours on a clock
            continue
        by = re.search(r"\\pmod\s*(?:\{(\d+)\}|(\d))", tex)
        if by:
            n = int(by[1] or by[2])
            if r"\quad" in tex:
                continue
            crossed = r"\not\equiv" in tex
            sides = [value(s) for s in re.split(r"\\not\\equiv|\\equiv|=", tex[:by.start()])]
            if None not in sides and len(sides) > 1:
                assert (len({s % n for s in sides}) == 1) != crossed, (lesson, tex, sides)
                clocks += 1
            continue
        for part in tex.split(r"\equiv"):
            known = [Fraction(str(s)) for s in map(value, part.split("=")) if s is not None] if "=" in part else []
            assert len(set(known)) < 2, (lesson, tex, known)
            plain += len(known) > 1
    assert plain >= COUNT[lesson][0] and clocks >= COUNT[lesson][1], (lesson, plain, clocks)


def test_the_reader_finds_a_mistake():
    assert value(r"-7 \bmod 5") == 3 and value("1101_2") == 13 and value(r"\text{2F}_{16}") == 47 and value(r"0010\,1111_2") == 47
    assert value(r"\gcd(252, 198)") == 18 and value(r"\text{lcm}(4, 6, 10)") == 60 and value(r"\varphi(360)") == 96 and value("a + 1") is None


def test_divisors_and_rests():
    assert [n for n in range(1, 2000) if n % 100 % 4 == 0] == [n for n in range(1, 2000) if n % 4 == 0]
    assert all(sum(map(int, str(n))) % 9 == n % 9 and sum(map(int, str(n))) % 3 == n % 3 and n % 1000 % 8 == n % 8 for n in range(5000))
    assert sum(k + 7 == 30 for k in range(99)) == 1 and 7316 % 4 == 0 and 1000 % 7 and 4711 % 8 == 7 and (22 + 50) % 24 == 0
    week = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    assert week[100 % 7] == "Wednesday" and week[(4 + 45) % 7] == "Monday"
    for a, n in itertools.product(range(-30, 31), range(1, 9)):  # one rest, and only one
        assert [r for r in range(n) if (a - r) % n == 0] == [a % n]


def test_bases():
    left, rows = 13, tables(LESSONS[66])[0][1:]
    for n, quotient, rest in rows:
        assert int(n) == left and divmod(left, 2) == (int(quotient), int(rest))
        left //= 2
    assert left == 0 and "".join(r[2] for r in rows[::-1]) == written(13, 2)
    assert int("FF", 16) == 255 and int("80", 16) == 128 and len(written(10 ** 99, 2)) in (329, 330) and len(written(10 ** 100 - 1, 2)) == 333
    assert all(sum(int(d, 16) for d in written(n, 16)) % 15 == n % 15 for n in range(3000))


def test_euclid():
    rows = [INLINE.findall(r[0])[0] for r in tables(LESSONS[67])[0][1:]]
    a, b = 252, 198
    for row, said in zip(rows, tables(LESSONS[67])[0][1:]):
        q, r = divmod(a, b)
        assert row == rf"{a} = {q} \cdot {b} + {r}" and int(said[1]) == r
        a, b = b, r
    assert (a, b) == (common(252, 198), 0) and 252 // 18 * (198 // 18) == 154
    env: dict = {}
    exec(re.search(r"```python\n(.*?)```", whole_text(67), flags=re.S)[1], env)
    assert all(env["gcd"](a, b) == common(a, b) for a in range(1, 40) for b in range(1, 40))
    for a, b in itertools.product(range(1, 120), repeat=2):  # after two steps, less than half
        if a > b and a % b:
            assert a % b < a / 2


def test_mixes():
    for n, x, y, _ in (r.strip("|").split("|") for r in re.findall(r"^\| \d.*\|$", text_of(68), flags=re.M)):
        assert int(n) == 252 * int(x) + 198 * int(y)
    assert [(x, (71 - 5 * x) // 8) for x in range(15) if (71 - 5 * x) % 8 == 0 and 5 * x <= 71] == [(3, 7), (11, 2)]
    assert all(5 * (8 * k - 213) + 8 * (142 - 5 * k) == 71 for k in range(-9, 40)) and -7 * 252 + 9 * 198 == 18
    for a, b in itertools.product(range(1, 12), repeat=2):
        reached = {a * x + b * y for x in range(-30, 31) for y in range(-30, 31)}
        assert all((c in reached) == (c % common(a, b) == 0) for c in range(40))


def test_the_sieve():
    crossed: set[int] = set()
    for p, said in tables(LESSONS[69])[0][1:]:
        assert set(numbers(said)) == {n for n in range(int(p) + 1, 31) if n % int(p) == 0} - crossed
        crossed |= set(numbers(said))
    assert [n for n in range(2, 31) if n not in crossed] == [n for n in range(31) if is_prime(n)] and "10 primes" in text_of(69)
    env: dict = {}
    exec(re.search(r"```python\n(.*?)```", whole_text(69), flags=re.S)[1], env)
    assert env["primes_up_to"](1000) == [n for n in range(1001) if is_prime(n)]


def test_one_way_only():
    head, *rows = tables(LESSONS[70])[0]
    primes = [int(p) for p in head[1:]]
    values = {r[0]: math.prod(p ** int(k) for p, k in zip(primes, r[1:])) for r in rows}
    assert values["360"] == 360 and values["84"] == 84 and [*values.values()][2:] == [common(360, 84), multiple(360, 84)]
    evens = [n for n in range(2, 100, 2) if not any(n % d == 0 and (n // d) % 2 == 0 for d in range(2, n, 2))]
    assert {2, 6, 10, 30} <= set(evens)  # they can't be split into two even numbers
    block = re.search(r"^```graph\n(.*?)^```$", whole_text(70), flags=re.S | re.M)[1]
    leaves = [int(n) for y, n in re.findall(r'^point \(\S+, (\S+)\) "(\d+)"', block, flags=re.M) if float(y) == -1.7 or n in "25"]
    assert math.prod(leaves) == 360 and all(map(is_prime, leaves))


def test_every_divisor():
    doors = [False] * 101
    for person in range(1, 101):
        for d in range(person, 101, person):
            doors[d] = not doors[d]
    assert [d for d in range(101) if doors[d]] == numbers(re.search(r"it's the squares: (.*?)\.", text_of(71))[1])
    perfect = [n for n in range(1, 9000) if sum(splits(n)) == 2 * n]
    assert perfect == [6, 28, 496, 8128] and all(any(2 ** (p - 1) * (2 ** p - 1) == n for p in range(2, 14)) for n in perfect)
    assert not is_prime(2047) and len(splits(360)) == 24 and 41_000_000 < 136279841 * math.log10(2) < 42_000_000


def test_how_primes_are_spread():
    for n, many, curve, share in tables(LESSONS[72])[0][1:]:
        n, many = int(n.replace(",", "")), int(many.replace(",", ""))
        counted = 78498 if n == 10 ** 6 else sum(map(is_prime, range(n + 1)))
        assert counted == many and round(n / math.log(n)) == int(curve.replace(",", "")) and share == f"1 in {round(n / many)}"
    drawn = re.findall(r"^point \((\d+), (\d+)\)", whole_text(72), flags=re.M)
    assert [(int(p), int(i)) for p, i in drawn] == [(p, i) for i, p in enumerate((p for p in range(61) if is_prime(p)), 1)]
    assert round(300 * math.log(10)) == 691 and all(not is_prime(math.factorial(8) + k) for k in range(2, 9))
    assert all(is_prime(n) for n in (2, 5, 17, 37, 101, 11, 13, 29, 31, 101, 103)) and all(math.isqrt(n - 1) ** 2 == n - 1 for n in (2, 5, 17, 37, 101))
    assert all(any(is_prime(p) and is_prime(n - p) for p in range(2, n)) for n in range(4, 2000, 2))


def test_clocks():
    assert {(x * x + y * y) % 4 for x in range(4) for y in range(4)} == {0, 1, 2} and 4000003 % 4 == 3 and 9 ** 101 % 10 == 9 and 99 ** 50 % 100 == 1
    dots = re.findall(r'^point \((\S+), (\S+)\) "(\d+)"', whole_text(73), flags=re.M)
    assert len(dots) == 12 and all(math.dist((float(x), float(y)), (2 * math.sin(math.pi * int(h) / 6), 2 * math.cos(math.pi * int(h) / 6))) < 0.01 for x, y, h in dots)
    for index, n in enumerate((5, 6)):
        head, *rows = tables(LESSONS[75])[index]
        assert [[int(v) for v in r[1:]] for r in rows] == [[a * b % n for b in range(1, n)] for a in range(1, n)] and [*map(int, head[1:])] == [*range(1, n)]


def bar_sum(code: str) -> int:
    return sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(code))


def card_sum(code: str) -> int:
    return sum(sum(map(int, str(int(d) * (2 if i % 2 else 1)))) for i, d in enumerate(code[::-1]))


def test_check_digits():
    assert bar_sum("400638133393") == 89 and card_sum("79927398713") == 70 and all(1001 % p == 0 for p in (7, 11, 13))
    rows = [r[1:] for r in tables(LESSONS[74])[0]]
    assert "".join(rows[0]) == "79927398713"[::-1] and sum(int(v.strip("*")) for v in rows[1]) == 70
    assert all(("*" in v) == (i % 2 == 1) for i, v in enumerate(rows[1]))

    def missed(total, code: str, by: int) -> set[tuple[int, int]]:
        """The neighbors that can change places without a change on the clock."""
        found = set()
        for a, b in itertools.permutations(range(10), 2):
            one, two = code.replace("ab", f"{a}{b}"), code.replace("ab", f"{b}{a}")
            if (total(one) - total(two)) % by == 0:
                found.add((a, b))
        return found
    assert missed(bar_sum, "1234ab67890", 10) == {(a, b) for a in range(10) for b in range(10) if abs(a - b) == 5}
    assert missed(card_sum, "1234ab67890", 10) == {(0, 9), (9, 0)}
    assert not missed(lambda c: sum(int(d) * (10 - i) for i, d in enumerate(c)), "1234ab6789", 11)
    for total in (bar_sum, card_sum):  # every single wrong digit is caught
        assert all((total(f"12{a}4567") - total(f"12{b}4567")) % 10 and (total(f"123{a}567") - total(f"123{b}567")) % 10 for a, b in itertools.permutations(range(10), 2))


def test_two_clocks():
    head, *rows = tables(LESSONS[76])[0]
    head = [int(v) for v in head if v]
    for row in rows:
        r, *found = (int(v.strip("*")) for v in row)
        assert found == [next(x for x in range(15) if x % 3 == r and x % 5 == s) for s in head]
    assert [x for x in range(300) if x % 3 == 2 and x % 5 == 3 and x % 7 == 2] == [23, 128, 233]
    assert first(lambda x: x % 12 == 5 and x % 35 == 9) == 149 and [x for x in range(40) if x % 4 == 1 and x % 6 == 3] == [9, 21, 33]
    for m, n in itertools.product(range(2, 9), repeat=2):
        for a, b in itertools.product(range(m), range(n)):
            assert any(x % m == a and x % n == b for x in range(m * n)) == ((a - b) % common(m, n) == 0)


def test_powers():
    now = 3
    for row, said in tables(LESSONS[77])[0][1:]:
        assert number(row.strip("$`")) % 7 == now == int(said.split(",")[0])
        now = now * now % 7
    assert 3 ** 100 % 7 == 4 and len(str(3 ** 100)) == 48 and 100 == 64 + 32 + 4 and order(3, 7) == 6 and order(2, 7) == 3
    assert [7 ** k % 10 for k in range(1, 5)] == [7, 9, 3, 1] and pow(7, 2026, 100) == 49 and [2 ** k % 10 for k in range(1, 6)] == [2, 4, 8, 6, 2]
    names = re.findall(r'^point \(\S+, \S+\) "(\d)"', whole_text(77), flags=re.M)
    assert [*map(int, names)] == [3 ** k % 7 for k in range(1, 7)]


def test_fermat_and_euler():
    _, *rows = tables(LESSONS[78])[0]
    assert [[int(v) for v in r[1:]] for r in rows] == [[a ** 6 % 7 for a in range(1, 7)], [a ** 5 % 6 for a in range(1, 7)]]
    assert 5 ** 1000 % 13 == 1 and 2 ** 90 % 91 == 64 and 2 ** 340 % 341 == 1 and 3 ** 340 % 341 == 56
    fooled = [n for n in range(3, 600, 2) if not is_prime(n) and all(pow(a, n - 1, n) == 1 for a in range(1, n) if common(a, n) == 1)]
    assert fooled == [561]
    for n in range(2, 60):
        ones = [a for a in range(1, n) if common(a, n) == 1]
        assert all(pow(a, strangers(n), n) == 1 for a in ones) and len(ones) == strangers(n)
        assert sorted(a * ones[-1] % n for a in ones) == ones and strangers(n) % order(ones[-1], n) == 0
    assert [5 * a % 12 for a in (1, 5, 7, 11)] == [5, 1, 11, 7] and pow(3, 2026, 100) == 29 and strangers(77) == 60 and strangers(8) == 4


# --- the practice problems ---------------------------------------------------------------

def yes(right: bool) -> str:
    return "Yes" if right else "No"


def says(right: bool) -> str:
    return "True" if right else "False"


def zeros(n: int) -> int:
    return len(str(math.factorial(n))) - len(str(math.factorial(n)).rstrip("0"))


def steps(a: int, b: int) -> int:
    return 0 if b == 0 else 1 + steps(b, a % b)


#: For each lesson: the number that the answer has to start with, or the start of the answer in words.
PRACTICE = {
    64: [says(54 % 6 == 0), says(6 % 54 == 0), says(0 % 7 == 0), says(123456789 % 9 == 0), first(lambda d: (730 + d) % 8 == 0), max(d for d in range(1, 101) if 100 % d == 130 % d == 0),
         len(splits(12)), sum((n + 6) % n == 0 for n in range(1, 50)), "Yes for 3, no for 9"],
    65: [50 % 8, 1000 % 9, -1 % 10, -23 % 6, 5 % 12, "Monday", sum(n % 7 == 4 for n in range(1, 101)), 7 % 4, "No"],
    66: [0b10110, 0xA7, int("243", 5), int(written(25, 2)), written(200, 16), int(written(100, 7)), 2 ** 6, 8, first(lambda b: b > 3 and b + 3 == 10)],
    67: [common(84, 36), common(91, 65), common(100, 63), 1001, multiple(15, 20), multiple(40, 24) // 40, 540 // 6, 1, steps(34, 21)],
    68: ["Yes", "No", "Yes", first(lambda x: (1 - 7 * x) % 5 == 0), next(x for x in range(11) if (41 - 4 * x) % 7 == 0), sum((100 - 20 * n) % 5 == 0 for n in range(6)), common(12, 20),
         multiple(4, 9), max(n for n in range(200) if not any((n - 5 * x) % 8 == 0 for x in range(n // 5 + 1)))],
    69: [*(yes(is_prime(n)) for n in (51, 53, 119, 211)), max(p for p in range(21) if is_prime(p)), sum(is_prime(n) for n in range(30, 51)), min(d for d in splits(77)[1:]),
         first(lambda p: is_prime(p) and is_prime(p + 1)), len({p % 6 for p in range(5, 500) if is_prime(p)})],
    70: [84, 1000, 1001, common(2 ** 4 * 21, 4 * 27 * 5), multiple(12, 10), first(lambda k: math.isqrt(360 * k) ** 2 == 360 * k, 1), first(lambda n: n * n % 12 == 0, 1), 3 + 4,
         max(p for p in range(101) if is_prime(p))],
    71: [len(splits(32)), len(splits(100)), len(splits(1155)), sum(splits(12)), sum(splits(100)), sum(d % 2 for d in splits(360)),
         first(lambda n: len(splits(n)) == 5, 1), first(lambda n: len(splits(n)) == 6, 1), 2 ** 4 * (2 ** 5 - 1)],
    72: [sum(map(is_prime, range(21))), sum(map(is_prime, range(21, 31))), sum(is_prime(p) and is_prime(10 - p) for p in range(6)), round(math.log(10 ** 6)), "True", "True", "True", 3, 2],
    73: [42 % 12, 38 * 52 % 5, 8 ** 10 % 7, (6 - 20) % 9, sum(range(101)) % 10, says((-3 - 17) % 10 == 0), says((40 - 4) % 8 == 0), 9 ** 101 % 10, (3 * 3 + 3) % 2],
    74: [12345 % 9, 12345 % 11, first(lambda d: (4702 + 10 * d) % 9 == 0), yes(616 % 11 == 0), -bar_sum("978014310594") % 10, first(lambda d: card_sum(f"1234567{d}") % 10 == 0), "No", "No", "A swap"],
    75: [*(first(lambda x, a=a, n=n: a * x % n == 1) for a, n in ((2, 9), (4, 11), (-1, 8), (17, 60))), first(lambda x: 5 * x % 8 == 3), "No solution", first(lambda x: 9 * x % 15 == 6),
         sum(common(k, 10) == 1 for k in range(1, 10)), sum(8 * x % 12 == 0 for x in range(12))],
    76: [first(lambda x: x % 2 == 1 and x % 3 == 2), first(lambda x: x % 4 == 3 and x % 5 == 4), first(lambda x: x % 7 == 0 and x % 8 == 1), first(lambda x: x % 3 == x % 5 == 1 and x % 2 == 0),
         yes(any(x % 6 == 3 and x % 9 == 5 for x in range(54))), yes(any(x % 6 == 2 and x % 9 == 5 for x in range(54))), multiple(8, 15),
         first(lambda x: x % 4 == 1 and x % 5 == 2 and x % 3 == 0), first(lambda x: x % 7 == 6 and x % 11 == 10)],
    77: [2 ** 10 % 11, 5 ** 16 % 6, 2 ** 50 % 7, 4 ** 33 % 9, 3 ** 40 % 10, 2 ** 103 % 10, pow(6, 999, 10), order(10, 11), 10],
    78: [4 ** 10 % 11, 2 ** 35 % 7, 3 ** 100 % 17, 10 ** 23 % 23, 7 ** 62 % 31, 2 ** 11 % 13, len({order(a, 5) for a in range(1, 5)}), "No", "No"],
    79: [*map(strangers, (10, 17, 27, 100, 65)), 7 ** 41 % 10, 5 ** 25 % 12, strangers(24), strangers(55)],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_practice_answer_is_right(lesson):
    _, body = parse_front_matter(whole_text(lesson))
    problems, answers = (dict(ITEM.findall(part)) for part in ANSWERS.search(body).groups())
    assert [*problems] == [*answers] == [str(k + 1) for k in range(len(PRACTICE[lesson]))]
    for right, answer in zip(PRACTICE[lesson], answers.values()):
        if isinstance(right, str):
            assert right and answer.startswith(right), (right, answer)
        else:
            assert answer.startswith("$`") and value(INLINE.findall(answer)[0]) == right, (right, answer)


def test_answers_that_need_a_second_look():
    assert zeros(100) == 24 and pow(2, 14, 15) == 4 and pow(2, 1000, 1001) == 562 and 57 < 60 and 14 % 6 == 2 and 14 % 9 == 5
    assert {n * (n + 1) % 2 for n in range(9)} == {0} and all(min(n % 3, (n + 2) % 3, (n + 4) % 3) == 0 for n in range(30))
    assert not any(n % 3 and is_prime(n) and is_prime(n + 2) and is_prime(n + 4) for n in range(4, 2000))
    for pair, swapped in ((38, 83), (27, 72)):
        assert (bar_sum(str(pair)) - bar_sum(str(swapped))) % 10 == 0


# --- the math tools ------------------------------------------------------------------------

SHOWN = re.compile(r"`([^`\n]+)` \(\[try it\]\(/math#([^)]+)\)\)")

#: What each line for the math tools has to answer, worked out above.
TOOLS = {
    64: [str(splits(4752)), "6"], 65: ["3"], 66: ["2F", "1101"], 67: ["18", "36"], 68: ["[18, 4, -5]", "[8k + 3, 7 - 5k]"], 69: [str([p for p in range(31) if is_prime(p)]), "true", "1009"],
    70: ["2^3*3^2*5"], 71: ["24", "56"], 72: ["168", "{(5, 23), (11, 17)}", "1000003"], 73: ["10"], 74: ["1", "3"], 75: ["5", "{4, 9}", str([[a * b % 6 for b in range(1, 6)] for a in range(1, 6)])],
    76: ["23"], 77: ["4", "6"], 78: ["64"], 79: ["96"],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_line_for_the_math_tools_works(lesson):
    found = SHOWN.findall(whole_text(lesson))
    assert all(unquote(link) == line for line, link in found)
    assert [run(line).text for line, _ in found] == TOOLS[lesson]
