"""The lessons about infinite sums: every practice answer worked out again, without the math tools.

Nothing here uses a test for series. Terms are added up, orders are tried out, and sets are
made step by step. Only ``settles`` looks at blocks that double, as Cauchy did.
"""
import itertools
import math
import re
from fractions import Fraction as Q

import pytest

from .test_math_lessons import REAL
from .test_surface_lessons import body, check_answers
from .test_symmetry_lessons import yes
from .texmath import value

LESSONS = [p for p in REAL if 16 <= int(p.name[:2]) <= 31]


def slow(rule, start: int = 1, end: int = 2000) -> float:
    """Many terms, the small ones first."""
    return math.fsum(rule(n) for n in range(end, start - 1, -1))


def log_term(tex: str, n: int) -> float:
    """The logarithm of a term with ``n`` in it, also for large powers and factorials."""
    if tex == "n!":
        return math.lgamma(n + 1)
    if m := re.fullmatch(r"\\frac\{([^{}]+)\}\{(.+)\}", tex):
        return log_term(m[1], n) - log_term(m[2], n)
    if m := re.fullmatch(r"(?:(n(?:\^\d)?) \\cdot )?(\d+)\^n", tex):
        return (log_term(m[1], n) if m[1] else 0) + n * math.log(int(m[2]))
    return math.log(value(tex, {"n": n}))


def term(tex: str, n: int) -> float:
    return math.exp(min(log_term(tex, n), 600))


def settles(rule) -> bool:
    """Whether a series with falling terms converges: do the blocks that double shrink by a share?"""
    blocks = [2 ** k * rule(2 ** k) for k in (40, 60, 80)]
    return blocks[1] <= blocks[0] / 2 and blocks[2] <= blocks[1] / 2


def ratio(rule, n: int = 60) -> float:
    """The limit of the next term over this one. Like L(1 + p/n), so the change to the next quotient says how much to take away."""
    a, b, c = (rule(k) for k in (n, n + 1, n + 2))
    return b / a + n * (c / b - b / a)


def shuffled(p: int, m: int, blocks: int = 4000) -> float:
    """1 - 1/2 + 1/3 - ... with p positive and m negative terms in turn. The error shrinks like 1/blocks, so two sums are enough."""
    def total(count: int) -> float:
        return math.fsum(1 / (2 * k - 1) for k in range(1, p * count + 1)) - math.fsum(1 / (2 * k) for k in range(1, m * count + 1))
    return 2 * total(2 * blocks) - total(blocks)


def product(a: list, b: list) -> list:
    """The first terms of the Cauchy product, from the whole table."""
    out = [0] * len(a)
    for (i, x), (j, y) in itertools.product(enumerate(a), enumerate(b)):
        if i + j < len(out):
            out[i + j] += x * y
    return out


def pieces(n: int) -> list:
    """The pieces that are left after n steps."""
    out = [(Q(0), Q(1))]
    for _ in range(n):
        out = [p for a, b in out for p in ((a, a + (b - a) / 3), (b - (b - a) / 3, b))]
    return out


def greedy(goal: float, count: int) -> list:
    """The first terms on the way to a goal."""
    up, down, total, out = 1, 2, Q(0), []
    for _ in range(count):
        if total <= goal:
            out.append(Q(1, up))
            up += 2
        else:
            out.append(Q(-1, down))
            down += 2
        total += out[-1]
    return out


def alternating(size, falls_from: int = 2) -> bool:
    """Whether changing signs are enough: the sizes fall, and they go to 0."""
    return size(10 ** 9) < 1e-3 or size(10 ** 9) < size(10 ** 6) < size(10 ** 3) < 0.2 and all(size(n + 1) <= size(n) for n in range(falls_from, 99))


def kind(size) -> str:
    return "Absolutely" if settles(size) else "Conditionally" if alternating(size) else "Not at all"


exact = lambda x, most=99: Q(x).limit_denominator(most)  # noqa: E731
geometric = lambda q, start=0: exact(sum(q ** n for n in range(start, 400)))  # noqa: E731
a_n, b_n = [Q(1, 2 ** n) for n in range(60)], [Q(1, 3 ** n) for n in range(60)]
c_n = product(a_n, b_n)

TRUE = {
    16: [Q(1, 3) + Q(1, 9), geometric(2 / 3), geometric(2 / 3, 1), exact(2 * 10 ** 7 / (10 ** 7 + 1)), Q(10, 6) - Q(8, 5), "False", "True", "True", sum((-1) ** n for n in range(10))],
    17: [exact(slow(lambda n: 1 / n ** 2 - 1 / (n + 1) ** 2)), exact(slow(lambda n: 1 / (n * (n + 1)), 3) + 1 / 2001), exact(slow(lambda n: 1 / (n * (n + 3))) + 1 / 2002), exact(slow(lambda n: 1 / (4 * n * n - 1)) + 1 / 8002),
         yes(slow(lambda n: math.log((n + 1) / n), 1, 40000) < 9), yes(abs(slow(lambda n: 2 ** (1 / n) - 2 ** (1 / (n + 1)), 1, 40000) - 1) < 1e-3), 8 - 3,
         r"$`b_n = \frac{1}{n^2}`$" if all(Q(2 * n + 1, (n * (n + 1)) ** 2) == Q(1, n * n) - Q(1, (n + 1) ** 2) for n in range(1, 99)) else "?", sum(Q(1, n * n) - Q(1, (n + 1) ** 2) for n in range(1, 4))],
    18: ["Diverges", "Nothing", "Diverges", "Nothing", "Diverges", "False", "True", next(k for k in range(99) if 1 + Q(k, 2) >= 6), yes(settles(lambda n: 1 / (100 * n)))],
    19: [*(yes(settles(f)) for f in (lambda n: 1 / (n * n + 3), lambda n: 1 / (n ** 0.5 + 1), lambda n: n / (n ** 3 + 1), lambda n: 5 / 3 ** n if n < 600 else 0, lambda n: (n + 1) / n ** 2, lambda n: (2 + math.sin(n)) / n ** 2)),
         "Nothing", "It converges", yes(sum(1 / 2 ** k for k in range(99)) == 2)],
    20: [r"$`\frac{2^k}{8^k} = \frac{1}{4^k}`$" if all(Q(2 ** k, 8 ** k) == 2 ** k * Q(1, (2 ** k) ** 3) for k in range(9)) else "?", "$`2^{k/2}`$" if 2 ** 6 / (2 ** 6) ** 0.5 == 2 ** 3 else "?",
         r"$`\frac{k \ln(2)}{2^k}`$" if 2 ** 5 * math.log(2 ** 5) / (2 ** 5) ** 2 == pytest.approx(5 * math.log(2) / 2 ** 5) else "?",
         r"$`\frac{1}{k^3 \ln(2)^3}`$" if 2 ** 5 / (2 ** 5 * math.log(2 ** 5) ** 3) == pytest.approx(1 / (5 * math.log(2)) ** 3) else "?",
         yes(settles(lambda n: n ** -1.5)), yes(settles(lambda n: n ** -0.99)), yes(settles(lambda n: n ** 0.5 / (n * n + 1))), r"For $`p > \frac{1}{2}`$" if settles(lambda n: n ** -1.1) and not settles(lambda n: n ** -0.9) else "?", len([k for k in range(99) if 2 ** k <= 10 ** 6])],
    21: ["$`L = 0`$", "$`L = 4`$", "$`L = 1`$", r"$`L = \infty`$", r"$`L = \frac{2}{3}`$", r"$`L = \frac{1}{4}`$", exact(sum(0.02 / 2 ** k for k in range(80)), 1000), "For $`x < 1`$", yes(settles(lambda n: 1 / n))],
    22: [exact(10 ** 7 / (3 * 10 ** 7 + 1), 9), exact(math.exp(7 * math.log(10 ** 7) / 10 ** 7) / 5, 9), "$`e`$" if (1 + 1e-7) ** 1e7 == pytest.approx(math.e, rel=1e-5) else "?", 1, r"$`\frac{1}{2}`$", 1.1, "Yes", exact((3 / 12) ** 0.5), exact((10 ** 7) ** (3 / 10 ** 7), 9)],
    23: [yes(alternating(lambda n: n ** -0.5)), yes(alternating(lambda n: n / (2 * n + 1))), "Yes", yes(alternating(lambda n: n ** -2)), r"At most $`\frac{1}{100}`$" if 10 ** 2 == 100 else "?", r"At most $`\frac{1}{101}`$" if 2 * 51 - 1 == 101 else "?",
         "It's between $`2.27`$ and $`2.31`$", "Too small" if sum(Q((-1) ** (k + 1), k) for k in range(1, 11)) < math.log(2) else "?", next(n for n in range(2000) if Q(1, n + 1) <= Q(1, 1000))],
    24: [kind(lambda n: n ** -3), kind(lambda n: n ** -0.5), kind(lambda n: 2.0 ** -n if n < 900 else 0), kind(lambda n: (n + 1) / n), kind(lambda n: n / (n * n + 1)), kind(lambda n: 0.75 ** n if n < 2000 else 0), "True", "False", "True"],
    25: ["$`" + ", ".join(rf"{'-' if t < 0 else ''}\frac{{{abs(t.numerator)}}}{{{t.denominator}}}" if t.denominator > 1 else str(t) for t in greedy(g, k)) + "`$" for g, k in ((1.2, 3), (0, 4))]
        + ["No", "Yes", "No", "No", r"$`\ln(2) + \frac{1}{2}\ln(4) = 2\ln(2)`$" if shuffled(4, 1) == pytest.approx(2 * math.log(2), abs=1e-6) else "?", "$`p = 1`$ and $`q = 4`$" if abs(shuffled(1, 4)) < 1e-6 else "?"] + [r"At most $`\frac{1}{101}`$"],
    26: [c_n[1], c_n[2], exact(sum(c_n)), "$`" + ", ".join(map(str, product([1, 2, 3, 0], [4, 5, 0, 0]))) + "`$", product([1] * 4, [0, 1, 2, 3])[3], exact(sum((n + 1) / 3 ** n for n in range(80))), 5 * -2,
         round(math.fsum(product([3 ** n / math.factorial(n) for n in range(60)], [(-3) ** n / math.factorial(n) for n in range(60)])), 6), product([1] * 3, [1] * 3)[2]],
    27: [exact(Q("0." + "7" * 40)), exact(Q("0.4" + "9" * 40)), exact(Q("0." + "09" * 40)), exact(Q("0.8" + "3" * 40)), r"$`0.24999\dots`$", geometric(1 / 2, 1), geometric(1 / 3, 1), "No", len({10 ** k % 7 for k in range(20)})],
    28: [exact(sum(1 / (2 * 3 ** j) for j in range(1, 60))), exact(sum(1 / (2 ** i * 3 ** j) for i in range(1, 60) for j in range(1, 60))), "Yes", 1, 0, 5, exact(sum(n / 2 ** n for n in range(1, 99))), sum((i == j) - (j == i + 1) for i in range(3) for j in range(3)), sum((i == j) - (j == i + 1) for i in range(3) for j in range(9))],
    29: [Q(1, 10) / 2, sum(Q(1, 10) / 2 ** k for k in (1, 2, 3)), 1 - Q(1, 10), "Yes", "Yes", "No", "Yes", "Yes", 0],
    30: ["Countable", "Uncountable", "Uncountable", "Countable", "Uncountable", "$`4`$ and $`5`$", "The new number isn't a fraction", "$`(x - 1)^2 - 2 = x^2 - 2x - 1`$" if abs((2 ** 0.5 + 1) ** 2 - 2 * (2 ** 0.5 + 1) - 1) < 1e-12 else "?", sum(1 + 1 + abs(c) == 3 for c in range(-9, 10))],
    31: [len(pieces(4)), sum(b - a for a, b in pieces(4)), sum(b - a for a, b in pieces(2)) - sum(b - a for a, b in pieces(3)), *(yes(any(a <= x <= b for a, b in pieces(9))) for x in (Q(1, 2), Q(2, 9), Q(3, 4), Q(4, 27))),
         exact(sum(2 / 9 ** k * 3 for k in range(1, 60))), yes(0.9 ** 500 < 1e-9)],
}


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    check_answers(path, TRUE[int(path.name[:2])])


# --- the text ------------------------------------------------------------------

#: Lines from the lessons that have to be true for all numbers: the lesson, the line, and a few numbers for its letters.
ALWAYS = [
    (17, r"\frac{2}{n(n + 1)(n + 2)} = \frac{1}{n(n + 1)} - \frac{1}{(n + 1)(n + 2)}", lambda k: {"n": k}),
    (20, r"2^k \cdot \frac{1}{2^k \ln(2^k)} = \frac{1}{k \ln(2)}", lambda k: {"k": k}),
    (20, r"2^k \cdot \frac{1}{(2^k)^p} = (2^{1 - p})^k", lambda k: {"k": k, "p": k / 3}),
    (28, r"\frac{1}{n^2} \cdot \frac{1}{1 - \frac{1}{n}} = \frac{1}{n(n - 1)}", lambda k: {"n": k}),
]


def text(n: int) -> str:
    return body(LESSONS[n - 16])


@pytest.mark.parametrize(("n", "tex", "places"), ALWAYS)
def test_lines_that_are_always_true(n, tex, places):
    assert tex in text(n), tex
    for k in range(2, 9):
        sides = [float(value(p, places(k))) for p in tex.split(" = ")]
        assert all(a == pytest.approx(b) for a, b in itertools.pairwise(sides)), tex


def test_numbers_in_the_text():
    # The harmonic series passes 10 with 12367 terms, and 100 with a number of 44 digits.
    total = count = 0
    while total <= 10:
        count += 1
        total += 1 / count
    assert f"To {count} terms" in text(18) and "44 digits" in text(18)
    assert len(str(int(math.exp(100 - 0.5772156649)))) == 44
    # e from 1/n!, with the rest after N = 10
    rest = sum(Q(1, math.factorial(n)) for n in range(11, 40))
    assert rest < Q(2, math.factorial(11)) < Q(1, 10 ** 7) and "0.0000001" in text(19)
    # the rest of n/2^n after 10 terms
    rest, most = sum(Q(n, 2 ** n) for n in range(11, 200)), Q(11, 2048) * Q(11, 5)
    assert rest < most and round(float(most), 4) == 0.0118 and "0.0118" in text(21)
    # swings, the terms that limp, and the example that doesn't settle
    sums = list(itertools.accumulate(Q((-1) ** (n + 1), n) for n in range(1, 6)))
    assert "1, 0.5, 0.833, 0.583, 0.783" in text(23) and [round(float(s), 3) for s in sums] == [1, 0.5, 0.833, 0.583, 0.783]
    limp = [Q(3 + (-1) ** n, 4 ** n) for n in range(1, 7)]
    assert ", ".join(rf"\frac{{1}}{{{t.denominator}}}" for t in limp) in text(22) and all(t.numerator == 1 for t in limp)
    assert {b / a for a, b in itertools.pairwise(limp)} == {Q(1, 2), Q(1, 8)}
    jump = [Q(2 + (-1) ** n, 2 ** n) for n in range(1, 9)]
    assert {b / a for a, b in itertools.pairwise(jump)} == {Q(3, 2), Q(1, 6)}


def test_other_orders():
    assert shuffled(1, 1) == pytest.approx(math.log(2), abs=1e-7)
    assert shuffled(1, 2) == pytest.approx(math.log(2) / 2, abs=1e-7)
    for goal in (0, 1.2, 2, -0.5):
        # After each crossing, the sum is as close as the term that crossed.
        total, last = 0.0, None
        for t in greedy(goal, 400):
            before, total = total, total + float(t)
            if (before <= goal) != (total <= goal):
                last = abs(total - goal)
                assert last <= abs(float(t)) + 1e-12
        assert last < 0.02


def test_products_of_series():
    signs = [(-1) ** n / (n + 1) ** 0.5 for n in range(300)]
    assert all(abs(c) >= 1 - 1e-9 for c in product(signs, signs))
    for x, y in ((1, 1), (2, -3), (0.5, 4)):
        a, b = ([z ** n / math.factorial(n) for n in range(60)] for z in (x, y))
        assert math.fsum(product(a, b)) == pytest.approx(math.exp(x + y), abs=1e-9)


def test_small_sets():
    for n in range(8):
        assert len(pieces(n)) == 2 ** n and sum(b - a for a, b in pieces(n)) == Q(2, 3) ** n
    assert all(any(a <= Q(1, 4) <= b for a, b in pieces(n)) for n in range(10)) and all(Q(1, 4) not in p for p in pieces(9))
    # The digits in base three and in base two from the proof
    assert sum(Q(2, 9 ** k) for k in range(1, 40)).limit_denominator(99) == Q(1, 4)
    assert sum(Q(1, 4 ** k) for k in range(1, 40)).limit_denominator(99) == Q(1, 3)
    # The table with two sums: rows give 0, columns give 1.
    a = lambda i, j: (i == j) - (j == i + 1)  # noqa: E731
    assert [sum(a(i, j) for j in range(50)) for i in range(20)] == [0] * 20 and [sum(a(i, j) for i in range(50)) for j in range(20)] == [1, *[0] * 19]


def test_the_checks_can_fail():
    with pytest.raises(AssertionError):
        check_answers(LESSONS[3], [0] * 9)
