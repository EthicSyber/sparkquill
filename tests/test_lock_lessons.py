"""The lessons about the math behind encryption are right: every calculation, every table and every answer is worked out again.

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

from .test_logic_lessons import tables
from .test_math_lessons import ANSWERS, DISCRETE_MATH, INLINE, ITEM
from .test_span_lessons import before_practice, formulas
from .test_whole_lessons import SHOWN, common, first, is_prime, multiple, order, strangers, value, yes

UNIT = range(80, 96)
LESSONS = {int(p.name[:2]): p for p in DISCRETE_MATH if int(p.name[:2]) in UNIT}
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def text_of(lesson: int) -> str:
    return before_practice(LESSONS[lesson])


def whole_text(lesson: int) -> str:
    return LESSONS[lesson].read_text(encoding="utf-8")


def dots(lesson: int) -> list[tuple[int, int]]:
    """The dots without a name."""
    return [(int(x), int(y)) for x, y in re.findall(r"^point \((\d+), (\d+)\)$", whole_text(lesson), flags=re.M)]


def inline(text: str) -> list[str]:
    return INLINE.findall(text)


# --- the calculations in the text ----------------------------------------------------------

#: How many calculations with numbers on both sides each lesson has at least, and how many of them are on a clock.
COUNT = {
    80: (8, 1), 81: (1, 0), 82: (11, 1), 83: (14, 1), 84: (6, 1), 85: (6, 0), 86: (13, 2), 87: (8, 1), 88: (6, 0), 89: (12, 1), 90: (8, 1), 91: (4, 0), 92: (3, 0), 93: (6, 0), 94: (8, 0), 95: (9, 1),
}
#: Calculations in the field with 8 numbers, where 1 + 1 = 0.
OTHER_WORLD = {"1 + 1 = 0", r"2 \cdot 4 = 0", "-1 = 1"}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_calculation_is_right(lesson):
    plain = clocks = 0
    for tex in formulas(text_of(lesson)) + formulas(whole_text(lesson).split(":::solution")[1]):
        if tex in OTHER_WORLD:
            continue
        by = re.search(r"\\pmod\s*(?:\{(\d+)\}|(\d))", tex)
        if by:
            n = int(by[1] or by[2])
            crossed = r"\not\equiv" in tex
            sides = [value(s) for s in re.split(r"\\not\\equiv|\\equiv|=", tex[:by.start()])]
            if None not in sides and len(sides) > 1 and all(Fraction(str(s)).denominator == 1 for s in sides):
                assert (len({s % n for s in sides}) == 1) != crossed, (lesson, tex, sides)
                clocks += 1
            continue
        for part in tex.split(r"\equiv"):
            known = [Fraction(str(s)) for s in map(value, part.split("=")) if s is not None] if "=" in part else []
            assert len(set(known)) < 2, (lesson, tex, known)
            plain += len(known) > 1
    assert plain >= COUNT[lesson][0] and clocks >= COUNT[lesson][1], (lesson, plain, clocks)


def test_letters():
    def lock(text, a, b):
        return "".join(LETTERS[(a * LETTERS.index(c) + b) % 26] if c in LETTERS else c for c in text)
    assert lock("MATH", 1, 3) == "PDWK" and lock("FIRE", 5, 8) == "HWPC" and all((21 * (5 * x + 8) + 14) % 26 == x for x in range(26))
    assert [a for a in range(26) if len({a * x % 26 for x in range(26)}) == 26] == [a for a in range(26) if common(a, 26) == 1]
    hidden = re.search(r"```text\n(.*?)\n```", whole_text(80))[1]
    many = {c: hidden.count(c) for c in LETTERS}
    assert max(many, key=lambda c: many[c]) == "P" and many["P"] == 6 and sum(many.values()) == 15 and lock(hidden, 1, -11) == "MEET ME AT THE TREE"
    assert len(str(math.factorial(26))) == 27 and lock("A", 13, 0) == lock("C", 13, 0)


def test_xor():
    rows = [r[1] for r in tables(LESSONS[81])[0]][-3:]
    message, key, locked = rows
    assert int(message, 2) == ord("H") and "".join(str(int(a != b)) for a, b in zip(message, key)) == locked
    assert {int(locked, 2) ^ k for k in range(256)} == set(range(256)) and len(str(2 ** 256)) == 78


def row_of(n: int, a: int) -> list[int]:
    """The numbers that the Miller-Rabin test looks at."""
    s = first(lambda k: (n - 1) // 2 ** k % 2 == 1)
    return [pow(a, (n - 1) // 2 ** s * 2 ** k, n) for k in range(s)]


def passes(n: int, a: int) -> bool:
    row = row_of(n, a)
    return row[0] == 1 or n - 1 in row


def test_primes_and_cheats():
    odd = [n for n in range(3, 1800, 2) if not is_prime(n)]
    cheats = [n for n in odd if all(pow(a, n - 1, n) == 1 for a in range(1, n) if math.gcd(a, n) == 1)]
    assert cheats == [561, 1105, 1729] and 3 * 11 * 17 == 561 and all(560 % (p - 1) == 0 for p in (3, 11, 17))
    assert [(int(e), int(r)) for e, r in tables(LESSONS[82])[0][1:]] == [(35 * 2 ** k, pow(2, 35 * 2 ** k, 561)) for k in range(4)]
    assert row_of(97, 5) == [28, 8, 64, 22, 96] and row_of(221, 174) == [47, 220] and row_of(13, 2) == [8, 12] and row_of(25, 2) == [8, 14, 21]
    assert all(passes(p, a) for p in range(3, 200, 2) if is_prime(p) for a in range(1, p))
    assert all(4 * sum(passes(n, a) for a in range(1, n)) <= n - 1 for n in odd[:250])  # at most one quarter
    assert first(lambda n: n % 2 == 1 and not is_prime(n) and passes(n, 2), 3) == 2047
    assert round(300 * math.log(10)) == 691 and all([x for x in range(p) if x * x % p == 1] == [1, p - 1] for p in (3, 7, 11, 97))


def test_primitive_roots():
    assert [2 ** k % 11 for k in range(1, 11)] == [2, 4, 8, 5, 10, 9, 7, 3, 6, 1] and [3 ** k % 11 for k in range(1, 6)] == [3, 9, 5, 4, 1]
    names = re.findall(r'^point \(\S+, \S+\) "(\d+)"', whole_text(83), flags=re.M)
    assert [*map(int, names)] == [2 ** k % 11 for k in range(10)]
    assert [g for g in range(1, 11) if order(g, 11) == 10] == [2, 6, 7, 8] and [g for g in range(1, 13) if order(g, 13) == 12] == [2, 6, 7, 11]
    assert order(5, 23) == 22 and 5 ** 11 % 23 == 22 and order(3, 17) == 16
    for p in (3, 5, 7, 11, 13, 17, 19, 23):
        assert sum(order(g, p) == p - 1 for g in range(1, p)) == strangers(p - 1)
    for n in range(2, 60):  # which clocks have one
        found = n == 2 or any(order(g, n) == strangers(n) for g in range(1, n) if common(g, n) == 1)
        odd = n // 2 if n % 2 == 0 else n
        assert found == (n in (2, 4) or (odd % 2 == 1 and odd > 1 and len([p for p in range(2, odd + 1) if odd % p == 0 and is_prime(p)]) == 1))


def test_logarithms_on_a_clock():
    assert dots(84) == [(k, 2 ** k % 29) for k in range(1, 29)] and first(lambda x: 2 ** x % 29 == 18) == 11
    assert [2 ** j % 29 for j in range(6)] == [1, 2, 4, 8, 16, 3] and 2 ** 6 % 29 == 6 and 6 * 5 % 29 == 1 and 18 * 5 % 29 == 3
    assert {3 ** k % 11 for k in range(9)} == {1, 3, 9, 5, 4} and first(lambda x: 2 ** x % 11 == 3) == 8 and first(lambda x: 2 ** x % 11 == 5) == 4
    assert len(str(2 ** 2048)) == 617


def test_a_key_in_public():
    assert (3 ** 5 % 17, 3 ** 7 % 17, 11 ** 5 % 17, 5 ** 7 % 17, 3 ** 35 % 17) == (5, 11, 10, 10, 10) and order(3, 17) == 16
    assert (5 ** 4 % 23, 5 ** 3 % 23, 10 ** 4 % 23, 4 ** 3 % 23) == (4, 10, 18, 18) and 2 ** 4 % 11 == 5 and 2 ** 12 % 11 == 4


def test_rsa():
    powers = [int(r[1]) for r in tables(LESSONS[86])[0][1:]]
    assert powers == [13 ** k % 55 for k in (1, 2, 4, 8, 16)] and 13 ** 27 % 55 == 7 and 60 ** 27 % 55 == 5 ** 27 % 55
    for p, q, e, d in ((5, 11, 3, 27), (5, 11, 3, 7), (3, 11, 3, 7), (7, 13, 5, 29)):
        assert all(m ** (e * d) % (p * q) == m for m in range(p * q)) and (e * d - 1) % multiple(p - 1, q - 1) == 0
    assert 65537 == 2 ** 16 + 1 and is_prime(65537) and first(lambda e: common(e, 24) == 1, 2) == 5
    assert 3 ** 3 % 5 == 2 and 2 ** 7 % 11 == 7 and first(lambda x: x % 5 == 2 and x % 11 == 7) == 7
    assert 12 ** 27 % 55 == 23 and 23 ** 3 % 55 == 12


def test_the_birthday_of_a_hash():
    assert 1 - math.prod(Fraction(365 - k, 365) for k in range(23)) > Fraction(1, 2) > 1 - math.prod(Fraction(365 - k, 365) for k in range(22))
    assert 4 * 10 ** 9 < 2 ** 32 < 5 * 10 ** 9 and sum(map(int, "4711")) == sum(map(int, "1174"))


def squares(n: int) -> list[int]:
    return sorted({x * x % n for x in range(1, n)} - {0})


def test_squares():
    head, row = tables(LESSONS[89])[0]
    assert [int(v) for v in row[1:]] == [int(x) ** 2 % 11 for x in head[1:]] and squares(11) == [1, 3, 4, 5, 9]
    for p in (3, 5, 7, 11, 13, 17, 19, 23, 29, 31):
        assert len(squares(p)) == (p - 1) // 2 and all((a ** ((p - 1) // 2) % p == 1) == (a in squares(p)) for a in range(1, p))
        assert (p - 1 in squares(p)) == (p % 4 == 1)
        if p % 4 == 3:
            assert all((a ** ((p + 1) // 4)) ** 2 % p == a for a in squares(p))
    assert [x for x in range(77) if x * x % 77 == 4] == [2, 9, 68, 75]


def test_splitting():
    slow = fast = 2
    for step, a, b, g in tables(LESSONS[90])[0][2:]:
        slow, fast = (slow ** 2 + 1) % 8051, ((fast ** 2 + 1) ** 2 + 1) % 8051
        assert (int(a), int(b), int(g.strip("*"))) == (slow, fast, math.gcd(slow - fast, 8051)), step
    assert 83 * 97 == 8051 and 2022 - 1643 == 379 and 1994 - 1977 == 17
    for _, digits, bits in tables(LESSONS[90])[1][1:]:
        assert int(digits) in (math.ceil(int(bits) * math.log10(2)), math.floor(int(bits) * math.log10(2)) + 1)
    assert 3599 == 59 * 61 and 5959 == 59 * 101 and 2773 == 47 * 59


def test_groups():
    head, *rows = tables(LESSONS[91])[1]
    assert [[int(v) for v in r[1:]] for r in rows] == [[a * b % 8 for b in (1, 3, 5, 7)] for a in (1, 3, 5, 7)]
    assert sorted({3 ** k % 11 for k in range(5)}) == [1, 3, 4, 5, 9] and [2 * h % 11 for h in (1, 3, 4, 5, 9)] == [2, 6, 8, 10, 7]
    assert [a for a in range(6) if not any(a * b % 6 == 1 for b in range(6))] == [0, 2, 3, 4]


def times(a: int, b: int, modulus: int) -> int:
    """Rows of bits as polynomials: first the whole product, then the rest."""
    out = 0
    for k in range(b.bit_length()):
        out ^= (a << k) * (b >> k & 1)
    while out.bit_length() >= modulus.bit_length():
        out ^= modulus << (out.bit_length() - modulus.bit_length())
    return out


def test_fields():
    power = 1
    for _, _, bits in tables(LESSONS[92])[0][1:]:
        assert int(bits, 2) == power
        power = times(power, 2, 11)
    assert power == 1 and times(6, 7, 11) == 4 and times(87, 131, 0b100011011) == 193 and 0b100011011 == 283
    for modulus, size in ((11, 8), (283, 256), (285, 256)):  # every number but 0 has an inverse
        assert all(any(times(a, b, modulus) == 1 for b in range(size)) for a in range(1, size))
    assert not any(2 * b % 256 == 1 for b in range(256))


def add(a: int, p: int, one, two):
    """Two points added, with the slope found by trying."""
    if None in (one, two):
        return one or two
    (x1, y1), (x2, y2) = one, two
    if x1 == x2 and (y1 + y2) % p == 0:
        return None
    m = first(lambda m: (m * 2 * y1 - 3 * x1 ** 2 - a) % p == 0 if one == two else (m * (x2 - x1) - (y2 - y1)) % p == 0)
    x = (m * m - x1 - x2) % p
    return x, (m * (x1 - x) - y1) % p


def test_curves():
    points = [(x, y) for x in range(17) for y in range(17) if (y * y - x ** 3 - 2 * x - 2) % 17 == 0]
    assert dots(93) == points and len(points) == 18
    many = [None]
    for _ in range(19):
        many.append(add(2, 17, many[-1], (5, 1)))
    assert many[2:5] == [(6, 3), (10, 6), (3, 1)] and many[12] == (0, 11) and many[19] is None and sorted(many[1:19]) == points
    for a, b, c in itertools.product([None, *points[::3]], repeat=3):
        assert add(2, 17, add(2, 17, a, b), c) == add(2, 17, a, add(2, 17, b, c)) and add(2, 17, a, b) == add(2, 17, b, a)
    drawn = {n: (float(x), float(y)) for x, y, n in re.findall(r'^point \((\S+), (\S+)\) "([^"]+)"', whole_text(93), flags=re.M)}
    assert all(abs(y * y - (x ** 3 - 3 * x + 4)) < 0.05 for x, y in drawn.values())
    (px, py), (qx, qy), (rx, ry) = (drawn[n] for n in "PQR")
    assert abs((qy - py) * (rx - px) - (ry - py) * (qx - px)) < 0.01 and drawn["P + Q"] == (rx, -ry)
    assert sum(y * y % 5 == 1 for y in range(5)) == 2 and (4 - 5) % 17 and len(str(2 ** 255 - 19)) == 77


def test_pieces():
    assert [(7 + x) % 17 for x in (1, 2, 3)] == [8, 9, 10] and (3 * first(lambda i: 2 * i % 17 == 1) % 17, first(lambda i: -2 * i % 17 == 1)) == (10, 8)
    assert all(len([a for a in range(17) if (s + a) % 17 == 8]) == 1 for s in range(17))
    drawn = re.findall(r'^point \((\d), (\d+)\)', whole_text(94), flags=re.M)
    assert all(int(y) == 7 + 2 * int(x) for x, y in drawn) and len(drawn) == 4


def test_proofs_without_telling():
    p, g, q, x = 23, 2, 11, 7
    h = g ** x % p
    assert order(g, p) == q and h == 13 and g ** 5 % p == 9 and (5 + 3 * x) % q == 4 and 13 ** 3 % p == 12
    for r, c in itertools.product(range(q), repeat=2):
        assert g ** ((r + c * x) % q) % p == g ** r * h ** c % p
    assert order(2, 35) == 12 and 2 ** 20 > 10 ** 6 and common(28, 35) * common(30, 35) == 35


# --- the practice problems ---------------------------------------------------------------

def root(n: int) -> int:
    """The smaller factor that Fermat's method finds."""
    x = first(lambda x: x * x >= n and math.isqrt(x * x - n) ** 2 == x * x - n)
    return x - math.isqrt(x * x - n)


def line(p: int, *points) -> int:
    """The secret of a line through two pieces, found by trying."""
    return next(s for s in range(p) if any(all((s + a * x - y) % p == 0 for x, y in points) for a in range(p)))


#: For each lesson: the number that the answer has to start with, or the start of the answer in words.
PRACTICE = {
    80: [LETTERS.index("K"), (24 + 3) % 26, (7 * 3 + 2) % 26, first(lambda x: 3 * x % 26 == 1), first(lambda x: (3 * x + 1) % 26 == 16), yes(common(13, 26) == 1), strangers(29) * 29, (9 + 20) % 26, 10 - 4],
    81: [12 ^ 10, 25 ^ 25, 37 ^ 0, 7 ^ 8, first(lambda x: x ^ 9 == 14), 2 ** 10, 3 ^ 12, 200 * 8, "No"],
    82: [5, 7, 1, row_of(13, 2)[0], row_of(25, 2)[0], sum(x * x % 8 == 1 for x in range(1, 8)), "No", first(lambda k: 4 ** k >= 1000), "No"],
    83: [order(2, 7), first(lambda g: order(g, 7) == 6, 1), *(sum(order(g, p) == p - 1 for g in range(1, p)) for p in (13, 23)), order(3 ** 4, 17),
         len([q for q in (2, 3, 5) if 30 % q == 0]), first(lambda k: 2 ** k % 11 == 35 % 11), next(pow(g, 50, 101) for g in range(2, 9) if order(g, 101) == 100), "No"],
    84: [first(lambda x: 2 ** x % 5 == 3), first(lambda x: 3 ** x % 7 == 6), 0, yes(any(10 ** x % 11 == 9 for x in range(12))), first(lambda x: 2 ** x % 11 == 7), 4 + 30, math.isqrt(10000),
         first(lambda x: 2 ** x % 11 == 4), max(q for q in range(2, 23) if 22 % q == 0 and is_prime(q))],
    85: [5 ** 4 % 23, 5 ** 3 % 23, 5 ** 12 % 23, 5 ** 3 % 11, 8 ** 10 % 11, 1, math.comb(4, 2), 100, "No"],
    86: [33, strangers(33), first(lambda d: 3 * d % 20 == 1), 2 ** 3 % 33, 4 ** 7 % 33, yes(common(3, 24) == 1), first(lambda e: common(e, 24) == 1, 2), 7 + 11, first(lambda d: 5 * d % strangers(91) == 1)],
    87: [2 ** 81 % 55, 4 ** 3 % 55, 1, multiple(6, 12), first(lambda m: m ** 3 == 1728), common(143, 187), 6 ** 3 % 55, 5 ** 9 % 25, sum(m ** 81 % 55 == m for m in range(55))],
    88: [2 ** 7 % 33, 5 ** 7 % 33, yes(2 ** 3 % 33 == 8), yes(4 ** 3 % 33 == 7), 2 ** 20, 2 ** 10, 4 + 7 + 1 + 1, "No", "Yes"],
    89: [len(squares(19)), squares(7)[1], yes(2 in squares(17)), yes(5 in squares(7)), first(lambda x: x * x % 7 == 2), yes(102 in squares(103)), yes(14 % 11 in squares(11)), first(lambda x: x * x % 19 == 5), common(11, 143)],
    90: [*map(root, (91, 2773, 3599, 5959)), (5 ** 2 + 1) % 21, "Yes", 5, (3 + 101) // 2, 2 ** 10],
    91: ["Yes", "No", "Yes", "Yes", "No", 12 - 5, strangers(15), sum(13 % d == 0 for d in range(1, 14)), sum(12 % d == 0 for d in range(1, 13))],
    92: ["Yes", "No", "Yes", 5 ^ 3, times(2, 3, 11), times(2, 4, 11), first(lambda b: times(2, b, 11) == 1), 0, 255],
    93: [yes((0, 6) in dots(93)), yes((1, 2) in dots(93)), -1 % 17, 20 % 19, yes(add(2, 17, (6, 3), (6, 14)) is None), 3 * 4, 19, sum(y * y % 5 == 1 for y in range(5)), int(math.log2(64))],
    94: [5 - 3, 10 + 3, (4 + 5 * 3) % 11, line(11, (1, 3), (2, 9)), 3, 1, math.comb(5, 3), 101, "Yes"],
    95: [2 ** 3 % 23, (3 + 2 * 7) % 11, 2 ** 3 * 13 ** 2 % 23, 9, first(lambda k: 2 ** k > 100), 9 - 4, "No", 1, common(28, 35)],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_practice_answer_is_right(lesson):
    _, body = parse_front_matter(whole_text(lesson))
    problems, answers = (dict(ITEM.findall(part)) for part in ANSWERS.search(body).groups())
    assert [*problems] == [*answers] == [str(k + 1) for k in range(len(PRACTICE[lesson]))]
    for right, answer in zip(PRACTICE[lesson], answers.values()):
        if isinstance(right, str):
            assert answer.startswith(right), (right, answer)
        else:
            assert answer.startswith("$`") and value(inline(answer)[0]) == right, (right, answer)


# --- the math tools ------------------------------------------------------------------------

#: What each line for the math tools has to answer, worked out above.
TOOLS = {
    80: ["21x + 14"], 81: ["35"], 82: ["composite", "composite"], 83: ["2", "5"], 84: ["11"], 85: ["10"], 86: ["[55, 27]", "13"], 87: ["7", "97"], 88: ["23", "12"],
    89: ["{1, 3, 4, 5, 9}", "1", "{2, 9, 68, 75}"], 90: ["[83, 97]", "97", "83*97"], 91: ["5", "4"], 92: ["4"], 93: ["{" + ", ".join(map(str, dots(93))) + "}", "[10, 6]", "[7, 6]"],
    94: ["7"], 95: ["12", "11"],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_line_for_the_math_tools_works(lesson):
    found = SHOWN.findall(whole_text(lesson))
    assert all(unquote(link) == line for line, link in found)
    assert [run(line).text for line, _ in found] == TOOLS[lesson]
