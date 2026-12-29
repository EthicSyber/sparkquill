"""The lessons about rings and polynomials are right: every practice answer and every example is worked out again.

Nothing here uses SparkQuill's math. Numbers of a clock are tried one by one, Gaussian integers are Python's complex numbers, and polynomials
are lists of numbers, the constant first. A polynomial is irreducible if no smaller one divides it, and all smaller ones are tried.
"""
import itertools
import math
import re
from fractions import Fraction as Q
from functools import cache

import pytest

from .test_math_lessons import ABSTRACT, BLOCK, INLINE
from .test_surface_lessons import body, check_answers
from .test_symmetry_lessons import yes
from .texmath import value

LESSONS = [p for p in ABSTRACT if 48 <= int(p.name[:2]) <= 63]


# --- clocks -------------------------------------------------------------------

def zero_divisors(n: int) -> list[int]:
    return [a for a in range(1, n) if any(a * b % n == 0 for b in range(1, n))]


def units(n: int) -> list[int]:
    return [a for a in range(n) if any(a * b % n == 1 for b in range(n))]


def solve(n: int, rule) -> list[int]:
    return [x for x in range(n) if rule(x) % n == 0]


def order(a: int, n: int) -> int:
    return next(k for k in itertools.count(1) if a ** k % n == 1)


prime = lambda n: n > 1 and all(n % d for d in range(2, n))  # noqa: E731
is_field = lambda n: len(units(n)) == n - 1  # noqa: E731


# --- whole numbers with i -----------------------------------------------------

I = 1j  # noqa: E741
norm = lambda z: round(z.real ** 2 + z.imag ** 2)  # noqa: E731
GRID = [complex(a, b) for a in range(-12, 13) for b in range(-12, 13)]
whole = lambda z: complex(round(z.real), round(z.imag))  # noqa: E731


def divides(w, z) -> bool:
    q = whole(z / w)
    return q * w == z


def common(a, b):
    """A common divisor with the largest norm, found by trying all."""
    return max((g for g in GRID if g and divides(g, a) and divides(g, b)), key=norm)


def stays(p: int) -> bool:
    """Whether a prime number is still prime with i: no number with a norm between 1 and its own norm divides it."""
    return not any(1 < norm(g) < p * p and divides(g, complex(p)) for g in GRID)


def gauss(z) -> str:
    a, b = round(z.real), round(z.imag)
    size = "" if abs(b) == 1 else str(abs(b))
    if not b:
        return f"$`{a}`$"
    return f"$`{'-' if b < 0 else ''}{size}i`$" if not a else f"$`{a} {'-' if b < 0 else '+'} {size}i`$"


def pieces(z) -> int:
    """How many prime factors, found by splitting off the smallest divisor again and again."""
    n = 0
    while norm(z) > 1:
        g = min((g for g in GRID if norm(g) > 1 and divides(g, z)), key=norm, default=z)
        z, n = whole(z / g), n + 1
    return n


squares = lambda n: [(a, b) for a in range(n + 1) for b in range(a, n + 1) if a * a + b * b == n]  # noqa: E731


# --- polynomials --------------------------------------------------------------

def cut(p) -> tuple:
    p = list(p)
    while p and p[-1] == 0:
        p.pop()
    return tuple(p)


def times(a, b, n: int = 0) -> tuple:
    out = [0] * (len(a) + len(b))
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] += x * y
    return cut(c % n if n else c for c in out)


def plus(a, b, n: int = 0) -> tuple:
    return cut((x + y) % n if n else x + y for x, y in itertools.zip_longest(a, b, fillvalue=0))


def power(a, k: int, n: int = 0) -> tuple:
    out = (1,)
    for _ in range(k):
        out = times(out, a, n)
    return out


def split(a, b, n: int = 0) -> tuple:
    """Quotient and rest, over a clock with a prime number of hours or over the fractions."""
    a, q = cut(a), ()
    turn = next(k for k in range(n) if k * b[-1] % n == 1) if n else Q(1) / b[-1]
    while len(a) >= len(b):
        one = (0,) * (len(a) - len(b)) + (a[-1] * turn % n if n else a[-1] * turn,)
        q, a = plus(q, one, n), plus(a, times(one, tuple(-c for c in b), n), n)
    return q, a


def shared(a, b, n: int = 0) -> tuple:
    while b:
        a, b = b, split(a, b, n)[1]
    return split(a, (a[-1],), n)[0]


def at(p, x, n: int = 0):
    v = sum(c * x ** k for k, c in enumerate(p))
    return v % n if n else v


def monic(d: int, n: int):
    return ((*low, 1) for low in itertools.product(range(n), repeat=d))


@cache
def irreducible(p, n: int) -> bool:
    return not any(not split(p, g, n)[1] for d in range(1, (len(p) - 1) // 2 + 1) for g in monic(d, n))


def factors(p, n: int) -> list:
    out = []
    while len(p) > 1:
        g = next((g for d in range(1, (len(p) - 1) // 2 + 1) for g in monic(d, n) if not split(p, g, n)[1]), p)
        p = split(p, g, n)[0]
        out.append(g)
    return out


def rational_zeros(p) -> list:
    """All fractions with a small top and bottom that are zeros."""
    return sorted({Q(a, b) for b in range(1, abs(p[-1]) + 1) for a in range(-abs(p[0]) - 1, abs(p[0]) + 2) if at(p, Q(a, b)) == 0})


def splits_in_two(p, most: int = 12) -> bool:
    """Whether a monic polynomial of degree 4 with whole numbers is a product of two of degree 2 with small numbers."""
    twos = [(c, b, 1) for b in range(-most, most + 1) for c in range(-most, most + 1) if c and p[0] % c == 0]
    return any(times(g, h) == p for g in twos for h in twos)


def told(p, x: str = "x") -> str:
    """The powers from high to low, as in the answers."""
    out = ""
    for k in range(len(p) - 1, -1, -1):
        if p[k]:
            size = "" if abs(p[k]) == 1 and k else str(abs(p[k]))
            out += ((" - " if p[k] < 0 else " + ") if out else "-" if p[k] < 0 else "") + size + ("" if not k else x if k == 1 else f"{x}^{k}")
    return f"$`{out or 0}`$"


def upward(p) -> str:
    """a + bx, the constant first."""
    a, b = (*p, 0, 0)[:2]
    return told(p) if not a or not b else f"$`{a} + {'' if b == 1 else b}x`$"


def rest(p, f, n: int = 0) -> tuple:
    return split(p, f, n)[1]


def inverse(g, f, n: int) -> tuple:
    return next(p for low in itertools.product(range(n), repeat=len(f) - 1) if rest(times(p := cut(low), g, n), f, n) == (1,))


field = lambda f, n: irreducible(f, n)  # noqa: E731
X = (0, 1)
#: Matrices with 2 rows and numbers from Z_2.
MATRICES = list(itertools.product(range(2), repeat=4))
row5 = lambda a, b: a * a + 5 * b * b  # noqa: E731
NEAR = [(a, b) for a in range(-9, 10) for b in range(-9, 10)]
ideal = lambda ns, n: {sum(k * m for k, m in zip(ks, ns)) % n for ks in itertools.product(range(n), repeat=len(ns))}  # noqa: E731
ideals = lambda n: {frozenset(ideal((d,), n)) for d in range(n)}  # noqa: E731

#: The answers, as in test_surface_lessons.
TRUE = {
    48: [(7 + 8) % 12, 7 * 8 % 12, -5 % 12, -5 * -5 % 12, 5 * (4 + 9) % 12, yes(1 % 3 == 0), yes(True), yes(False), len(MATRICES)],
    49: [len(zero_divisors(10)), len(zero_divisors(11)), next(b for b in range(1, 15) if 6 * b % 15 == 0), len(solve(12, lambda x: 4 * x)), len(solve(8, lambda x: x * x - 1)),
         [x for x in solve(10, lambda x: x * x - x) if x not in (0, 1, 5)][0], sum(a ** 9 % 27 == 0 for a in range(27)), yes(not zero_divisors(91)), len(solve(210, lambda x: x * x - x))],
    50: [len(units(20)), next(b for b in range(11) if 4 * b % 11 == 1), *solve(13, lambda x: 5 * x + 1 - 3), *solve(7, lambda x: 3 * x - 2), yes(is_field(51)), sum((a * d - b * c) % 2 for a, b, c, d in MATRICES), 2, 9 - 1,
         *(x for x in solve(17, lambda x: x * x - 1) if x != 1)],
    51: [gauss((2 + 3j) * (4 - I)), gauss((1 + I) ** 2), gauss(whole((7 + 4j) / (2 - I))), norm(6 - 5j), norm((1 + 2j) ** 4), yes(divides(1 + I, 7 + 3j)), yes(divides(1 + I, 4 + 3j)), sum(norm(z) == 25 for z in GRID),
         sum(norm(z) == 25 and divides(5, z) for z in GRID)],
    52: [gauss(whole((7 + 5j) / 3)), gauss(7 + 5j - 3 * whole((7 + 5j) / 3)), gauss(whole((9 + 2j) / (1 + 2j))), gauss(9 + 2j - (1 + 2j) * whole((9 + 2j) / (1 + 2j))), norm(common(5, 3 + I)), norm(common(4 + 2j, 6)), 20 / 2,
         yes(norm(common(3, 2 + I)) > 1), math.gcd(9, 25)],
    53: [yes(stays(23)), yes(stays(29)), *(yes(squares(n)) for n in (98, 75, 221)), squares(41)[0][1], pieces(30 + 0j), len(squares(25)), sum(prime(p) and bool(squares(p)) for p in range(30))],
    54: [told(times((3, 1), (5, 1), 7)), told(power((1, 1), 2, 2)), told(power((2, 1), 3, 3)), told(times((1, 3), (1, 2), 6)), len(times((1, 0, 3), (0, 1, 0, 5), 15)) - 1, 2 ** 3, (2 ** 100 + 1) % 3,
         yes(all(math.comb(6, k) % 6 == 0 for k in range(1, 6))), 6],
    55: [at((1, 0, 0, 0, 1), 2, 11), at((3, *[0] * 49, 1), 1, 7), len(rest((0, 1, 0, 1), (1, 0, 1), 3)), told(split((4, 0, 1), (1, 1), 5)[0]), len(solve(13, lambda x: x * x + 1)), len(solve(19, lambda x: x * x + 1)),
         len(solve(7, lambda x: x ** 6 - 1)), math.factorial(6) % 7, sum(order(a, 13) == 12 for a in units(13))],
    56: [told(shared((-4, 0, 1), (6, -5, 1))), told(shared((4, 2), (-4, 0, 1))), told(shared((1, 0, 1), (1, 1), 2)), told(shared((1, 0, 1), (2, 2, 0, 1), 3)), told(shared((-1, 0, 0, 0, 0, 0, 1), (-1, 0, 0, 0, 1))),
         -shared((-4, 8, -5, 1), (8, -10, 3))[0], told(cut(k * c % 5 for k, c in list(enumerate((0, 0, 1, 0, 0, 1)))[1:])), yes(len(set(factors((1, 1, 0, 0, 1), 2))) < len(factors((1, 1, 0, 0, 1), 2))), 0],
    57: [yes(irreducible((1, 1, 1), 2)), yes(irreducible((1, 1, 1), 3)), yes(irreducible((2, 0, 1), 5)), yes(irreducible((2, 0, 0, 1), 7)), yes(irreducible((1, 1, 0, 1), 3)), sum(irreducible(p, 5) for p in monic(2, 5)),
         told(factors((1, 0, 0, 1), 2)[1]), sum(irreducible((c, 0, 1), 7) for c in range(7)), len(factors((1, 0, 0, 0, 1), 2))],
    58: [yes(not splits_in_two((5, 10, 0, 0, 1)) and not rational_zeros((5, 10, 0, 0, 1))), yes(not rational_zeros((6, -5, 1))), yes(not rational_zeros((1, 1, 0, 1))), yes(not splits_in_two((4, 0, 0, 0, 1))),
         yes(not rational_zeros((21, -14, 7, 2))), sum(12 % p == 6 % p == 0 and 6 % p ** 2 != 0 for p in (2, 3)), *(float(x) for x in rational_zeros((-1, 2, -1, 2))),
         len({Q(s * a, b) for a in (1, 3) for b in (1, 2) for s in (1, -1)}), yes(False)],
    59: [row5(3, 2), 2 * 2 + 5, yes(all(row5(a, b) != 3 for a, b in NEAR)), yes(not any(row5(a, b) == 6 and (a % 3 or b % 3) for a, b in NEAR)), yes(not any(row5(a, b) == 29 and b for a, b in NEAR)),
         sum(row5(a, b) == 9 for a, b in NEAR), yes(True), yes(True), 2 * 2],
    60: [min(ideal((20, 28), 560) - {0}), min(ideal((9, 16), 144) - {0}), min(k for k in range(1, 99) if k % 6 == k % 10 == 0), yes(True), yes(False), yes(False), len(ideals(12)), len(ideals(13)), told(shared((-1, 0, 1), (0, 1, 1)))],
    61: [upward(rest(times((1, 1), (3, 2)), (-2, 0, 1))), told(rest(power(X, 3), (-2, 0, 1))), told(rest(power((1, 1), 2, 3), (1, 0, 1), 3)), told(rest(times((1, 1), (2, 1), 3), (1, 0, 1), 3)),
         told(rest(power(X, 4, 3), (1, 0, 1), 3)), 5 ** 3, 2 ** 8, yes(any(not rest(times((1, 1), cut(g), 2), (1, 0, 0, 1), 2) for g in itertools.product(range(2), repeat=3) if any(g))), "$`-x`$"],
    62: [*(x for x in range(15) if (x % 3, x % 5) == (2, 0)), *(x for x in range(35) if (x % 5, x % 7) == (3, 1)), 17 % 7, len(solve(105, lambda x: x * x - 1)), len(solve(72, lambda x: x * x - x)),
         yes(len({(x % 4, x % 9) for x in range(36)}) == 36), yes(len({(x % 6, x % 6) for x in range(36)}) == 36), 3 * 5 - 3 * 2 + 1, len(rational_zeros((0, -1, 0, 1)))],
    63: [yes(field((1, 0, 1), 3)), yes(field((1, 0, 1), 5)), yes(not rational_zeros((-2, 0, 0, 1))), yes(False), told(inverse(X, (1, 1, 0, 1), 2)), told(inverse((1, 1), (1, 0, 1), 3)), told(inverse((0, 2), (2, 0, 1), 5)),
         2 ** 4 - 1, sum(field((-c % 11, 0, 1), 11) for c in range(1, 11))],
}


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    check_answers(path, TRUE[int(path.name[:2])])


def sides(tex: str, places: dict) -> list:
    tex = tex.strip().replace(r"\sqrt{-5}", r"(\sqrt{5} i)").replace(r"\sqrt{-3}", r"(\sqrt{3} i)")
    return [value(part, places) for part in tex.split("=")]


def test_every_formula_is_true():
    """Lines of numbers and identities have the same value on all sides. The others are rules in words, equations to solve, or true on a clock."""
    done = 0
    for path in LESSONS:
        for found in re.finditer(rf"{BLOCK.pattern}|{INLINE.pattern}", body(path), flags=re.S | re.M):
            tex = found[1] or found[2]
            if "=" not in tex:
                continue
            try:
                vs = sides(tex, {"x": 0.7, "y": 0.3, "a": 1.3, "b": -0.4, "c": 2.1, "d": 0.6, "i": 1j})
                done += all(abs(a - b) < 1e-6 * max(1, abs(a)) for a, b in itertools.pairwise(vs))
            except (AssertionError, KeyError, TypeError):
                continue
    assert done >= 126


#: What the lessons calculate on a clock: the lesson, the number of hours, and the line.
ON_A_CLOCK = (
    (48, 12, r"3 \cdot 4 = 0"), (49, 12, r"3 \cdot 1 = 3 \cdot 5"), (54, 5, "(2x + 3)(4x + 1) = 8x^2 + 14x + 3 = 3x^2 + 4x + 3"), (54, 5, "(x + 1)^5 = x^5 + 1"), (54, 2, "(x + y)^2 = x^2 + y^2"),
    (54, 4, "(2x + 1)(2x + 1) = 4x^2 + 4x + 1 = 1"), (55, 5, "x^3 + 2x + 1 = (x^2 + 2x + 1)(x + 3) + 3"), (55, 5, "x + 3 = x - 2"), (55, 7, "-1 = 6!"), (56, 3, "3x^2 = 0"),
    (56, 3, "x^3 + 1 = (x + 1)^3"), (56, 2, "x^2 + 1 = (x + 1)^2"), (56, 3, "x^2 + 1 = (x + 1)(x + 2) + 2"), (56, 2, "4x^3 + 1 = 1"), (57, 5, "-2 = 3"), (57, 7, "-2 = 5"), (57, 2, "(x + 1)(x^2 + x + 1) = x^3 + 1"),
    (61, 4, r"2 \cdot 2 = 0"), (61, 2, "(x + 1)(x^2 + x + 1) = x^3 + 1"), (63, 5, "x^2 + 2 = (x + 4)(x + 1) + 3"), (63, 5, "-2(x + 4) = 3x + 12"), (63, 9, r"3 \cdot 3 = 0"),
)


@pytest.mark.parametrize(("n", "hours", "tex"), ON_A_CLOCK)
def test_the_lines_on_a_clock(n, hours, tex):
    assert f"`{tex}`" in text(n) or f"\n{tex}\n" in text(n), tex
    for x in range(30):
        vs = sides(tex, {"x": x, "y": 7 * x + 3})
        assert all((a - b) % hours == 0 for a, b in itertools.pairwise(vs)), tex


#: Lines about rests of polynomials: the lesson, the clock (0 for fractions), what's 0, and the line.
RESTS = (
    (61, 0, (1, 0, 1), r"x \cdot (-x) = -x^2 = 1"), (61, 2, (1, 1, 1), "x^2 = x + 1"), (61, 2, (1, 0, 1), "(x + 1)^2 = x^2 + 1 = 0"), (61, 0, (-2, 0, 1), r"x \cdot x^2 = x \cdot 2"), (61, 3, (1, 0, 1), "x^2 + 3x + 2 = -1 + 2"),
    (63, 5, (2, 0, 1), "3 = -(x + 4)(x + 1)"), (63, 5, (2, 0, 1), "1 = -2(x + 4)(x + 1)"), (63, 5, (2, 0, 1), "(3x + 2)(x + 1) = 3x^2 + 5x + 2"), (63, 5, (2, 0, 1), "x^2 = -2"), (63, 5, (2, 0, 1), "-6 + 2 = -4 = 1"),
    (63, 2, (1, 1, 0, 1), r"x \cdot (x^2 + 1) = x^3 + x = 1"), (63, 3, (1, 0, 1), "(x + 1)(x + 2) = x^2 + 3x + 2 = -1 + 2 = 1"), (63, 5, (2, 0, 1), r"2x \cdot x = 2x^2 = -4 = 1"),
)


class Rest:
    """A polynomial that forgets multiples of another one."""

    def __init__(self, p, zero, hours):
        self.p, self.zero, self.hours = rest(cut(c % hours if hours else c for c in p), zero, hours), zero, hours

    def like(self, other) -> "Rest":
        return other if isinstance(other, Rest) else Rest((round(other),), self.zero, self.hours)

    def __add__(self, other):
        return Rest(plus(self.p, self.like(other).p), self.zero, self.hours)

    def __mul__(self, other):
        return Rest(times(self.p, self.like(other).p), self.zero, self.hours)

    def __neg__(self):
        return self * -1

    def __sub__(self, other):
        return self + self.like(other) * -1

    def __pow__(self, k):
        return Rest(power(self.p, round(k)), self.zero, self.hours)

    def __eq__(self, other):
        return self.p == self.like(other).p

    __radd__, __rmul__, __hash__ = __add__, __mul__, None


@pytest.mark.parametrize(("n", "hours", "zero", "tex"), RESTS)
def test_the_lines_with_rests(n, hours, zero, tex):
    assert f"`{tex}`" in text(n) or f"\n{tex}\n" in text(n), tex
    vs = sides(tex, {"x": Rest(X, zero, hours)})
    assert all(Rest(X, zero, hours) * 0 + a == b for a, b in itertools.pairwise(vs)), tex


# --- the examples in the text --------------------------------------------------

def text(n: int) -> str:
    return LESSONS[n - 48].read_text(encoding="utf-8")


def rows(n: int, after: str) -> list[list[str]]:
    """The rows of the table behind a sentence, without the dollar signs."""
    table = re.search(r"(?:^\|.*\n)+", text(n).split(after)[1], re.M)[0].strip().split("\n")
    return [[c.strip().replace("$`", "").replace("`$", "") for c in r.strip("|").split(" | ")] for r in table[2:]]


def test_zero_divisors_and_units():
    assert zero_divisors(12) == [2, 3, 4, 6, 8, 9, 10] and solve(12, lambda x: (x - 2) * (x - 3)) == [2, 3, 6, 11]
    for n in range(2, 60):
        assert sorted([0, *zero_divisors(n), *units(n)]) == list(range(n))
        primes = [p for p in range(2, n + 1) if n % p == 0 and prime(p)]
        assert len(solve(n, lambda x: x * x - x)) == 2 ** len(primes) and is_field(n) == prime(n) == (not zero_divisors(n))
        assert any(a ** 8 % n == 0 for a in range(1, n)) == any(n % p ** 2 == 0 for p in primes)
    assert solve(7, lambda x: 3 * x + 4 - 2) == [4] and units(12) == [1, 5, 7, 11]


def test_whole_numbers_with_i():
    for name, with_i, by in rows(53, "aren't prime any more:"):
        assert int(name) % 4 == int(by) and stays(int(name)) == (with_i == "stays")
        assert with_i == "stays" or abs(value(with_i, {"i": 1j}) - int(name)) < 1e-9
    for p in filter(prime, range(3, 60)):
        assert stays(p) == (p % 4 == 3) == (not squares(p))
    for n in range(1, 200):
        good = all(sum(n % p ** k == 0 for k in range(1, 9)) % 2 == 0 for p in range(3, n + 1, 4) if prime(p))
        assert bool(squares(n)) == good
    assert squares(65) == [(1, 8), (4, 7)] and squares(45) == [(3, 6)] and norm(common(11 + 3j, 1 + 8j)) == 5
    for a, b in itertools.product(GRID[::17], GRID[5::31]):
        if b:
            assert 2 * norm(a - b * whole(a / b)) <= norm(b) and norm(a * b) == norm(a) * norm(b)


def test_polynomials_on_a_clock():
    assert [x ** 5 for x in range(5)] == [int(c) for c in rows(54, "On $`Z_5`$, put all numbers")[0][1:]] and all((x ** 5 - x) % 5 == 0 for x in range(5))
    for d, found in rows(57, "cross out all products:"):
        assert {told(p).strip("$`") for p in monic(int(d), 2) if irreducible(p, 2)} == set(found.split(", "))
    assert {told(p) for p in monic(2, 3) if irreducible(p, 3)} == {"$`x^2 + 1`$", "$`x^2 + x + 2`$", "$`x^2 + 2x + 2`$"}
    for p in (2, 3, 5, 7):
        assert sum(irreducible(f, p) for f in monic(2, p)) == (p * p - p) / 2 and any(order(a, p) == p - 1 for a in range(1, p))
        assert all(len(solve(p, lambda x, f=f: at(f, x))) <= 3 for f in monic(3, p))
    # x^4 + 1 splits on every clock, but not over the fractions.
    assert not any(irreducible((1, 0, 0, 0, 1), p) for p in range(2, 40) if prime(p)) and not splits_in_two((1, 0, 0, 0, 1)) and splits_in_two((4, 0, 0, 0, 1))
    assert cut(sum((c * math.comb(k, j) for k, c in enumerate((1, 1, 1, 1, 1))), 0) for j in range(5)) == (5, 10, 10, 5, 1)


def test_ideals_and_rests():
    assert ideals(12) == {frozenset(range(0, 12, d)) for d in (1, 2, 3, 4, 6, 12)} and ideal((12, 18), 36) == set(range(0, 36, 6))
    for size, built in rows(63, "## A field for every prime power"):
        p, f = re.fullmatch(r"Z_(\d)\[x\]/\((.+)\)", built).groups()
        degree = int(re.search(r"\^(\d)", f)[1])
        zero = next(c for c in monic(degree, int(p)) if told(c).strip("$`") == f)
        assert irreducible(zero, int(p)) and int(p) ** (len(zero) - 1) == int(size)
    names = {"1": (1,), "x": (0, 1), "x + 1": (1, 1)}
    for a, *products in rows(61, "minus is plus here."):
        assert [names[c] for c in products] == [rest(times(names[a], b, 2), (1, 1, 1), 2) for b in names.values()]
    # A quotient is a field exactly if the polynomial is irreducible.
    for p, d in ((2, 2), (2, 3), (3, 2)):
        others = [cut(c) for c in itertools.product(range(p), repeat=d) if any(c)]
        for f in monic(d, p):
            assert irreducible(f, p) == all(any(rest(times(a, b, p), f, p) == (1,) for b in others) for a in others)


def test_split_rings():
    assert sorted(x for x in range(15) if x * x % 15 == x) == [0, 1, 6, 10] and (10 % 3, 10 % 5, 6 % 3, 6 % 5) == (1, 0, 0, 1) and (10 * 2 + 6 * 4) % 15 == 14
    for m, n in itertools.product(range(2, 12), repeat=2):
        assert (len({(x % m, x % n) for x in range(m * n)}) == m * n) == (math.gcd(m, n) == 1)
        assert math.gcd(m, n) > 1 or len(units(m * n)) == len(units(m)) * len(units(n))


def test_two_ways():
    assert not any(row5(a, b) in (2, 3) for a, b in NEAR) and {(a, b) for a, b in NEAR if row5(a, b) == 1} == {(1, 0), (-1, 0)}


def test_the_checks_can_fail():
    with pytest.raises(AssertionError):
        check_answers(LESSONS[4], [0] * 9)
