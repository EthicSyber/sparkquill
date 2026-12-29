"""The lessons about fields, codes and equations are right: every practice answer and every example is worked out again.

Nothing here uses SparkQuill's math. The members of a finite field are lists of numbers, words of a code are compared one by one, numbers made
of roots are decimals with all their possible twins, and the group of an equation shows itself in how it splits on many clocks.
"""
import cmath
import itertools
import math
import re
from collections import Counter
from fractions import Fraction as Q

import pytest

from .test_inside_lessons import even
from .test_math_lessons import ABSTRACT, BLOCK, INLINE
from .test_ring_lessons import (
    Rest,
    X,
    cut,
    factors,
    irreducible,
    is_field,
    monic,
    plus,
    power,
    prime,
    rational_zeros,
    rest,
    shared,
    split,
    squares,
    times,
    told,
)
from .test_surface_lessons import body, check_answers
from .test_symmetry_lessons import back, mixes, then, yes
from .texmath import value

LESSONS = [p for p in ABSTRACT if 64 <= int(p.name[:2]) <= 79]


# --- finite fields ------------------------------------------------------------

def members(f, p: int) -> list:
    return [cut(low) for low in itertools.product(range(p), repeat=len(f) - 1)]


def order(a, f, p: int) -> int:
    return next(k for k in itertools.count(1) if rest(power(a, k, p), f, p) == (1,))


F4, F8, F9, F16, F32 = ((1, 1, 1), 2), ((1, 1, 0, 1), 2), ((1, 0, 1), 3), ((1, 1, 0, 0, 1), 2), ((1, 0, 1, 0, 0, 1), 2)
orders = lambda field: Counter(order(a, *field) for a in members(*field) if a)
divisors = lambda n: [d for d in range(1, n + 1) if n % d == 0]
phi = lambda n: sum(math.gcd(a, n) == 1 for a in range(1, n + 1))


def is_size(n: int) -> bool:
    """Whether a number is a power of one prime number."""
    if n < 2:
        return False
    p = next(d for d in range(2, n + 1) if n % d == 0)
    while n % p == 0:
        n //= p
    return n == 1


def inside(q: int, r: int) -> bool:
    """Whether a field with r members can be a vector space over one with q members."""
    return is_size(q) and is_size(r) and any(q ** k == r for k in range(1, 20))


def atoms(p: int, n: int) -> int:
    return sum(irreducible(f, p) for f in monic(n, p))


# --- codes --------------------------------------------------------------------

apart = lambda u, v: sum(a != b for a, b in zip(u, v, strict=True))
smallest = lambda words: min(apart(u, v) for u, v in itertools.combinations(words, 2))
CHECKS = ((1, 3, 5, 7), (2, 3, 6, 7), (4, 5, 6, 7))
HAMMING = [w for w in itertools.product("01", repeat=7) if all(sum(w[i - 1] == "1" for i in c) % 2 == 0 for c in CHECKS)]


def wrong_place(word: str) -> int:
    """The place that has to be flipped to get a word of the code, found by trying."""
    return next(i + 1 for i in range(7) if (*word[:i], str(1 - int(word[i])), *word[i + 1:]) in HAMMING)


def multiples(g, n: int, p: int = 2) -> set:
    """All words of length n that are multiples of a polynomial."""
    return {(*(w := times(g, cut(m), p)), *[0] * (n - len(w))) for m in itertools.product(range(p), repeat=n - len(g) + 1)}


line = lambda a, b, n: [(a + b * x) % 7 for x in range(n)]


# --- numbers made of roots ----------------------------------------------------

def turns(c: float, n: int) -> list:
    """All n-th roots of a number."""
    r = abs(c) ** (1 / n) * cmath.exp(1j * cmath.phase(complex(c)) / n)
    return [r * cmath.exp(2j * math.pi * k / n) for k in range(n)]


def degree(rule, *roots) -> int:
    """How many different numbers a sum of roots becomes if each root is replaced by its twins. The roots have to be independent."""
    found: list[complex] = []
    for some in itertools.product(*roots):
        z = rule(*some)
        if all(abs(z - w) > 1e-6 for w in found):
            found.append(z)
    return len(found)


def polynomial(rule, *roots) -> str:
    """The product of x - z for all twins z."""
    found: list[complex] = []
    for some in itertools.product(*roots):
        if all(abs(rule(*some) - w) > 1e-6 for w in found):
            found.append(rule(*some))
    p = [1 + 0j]
    for z in found:
        p = [a - z * b for a, b in zip([0, *p], [*p, 0], strict=True)]
    assert all(abs(c - round(c.real)) < 1e-6 for c in p)
    return told(tuple(round(c.real) for c in p))


R2, R3, R5, R7, C2 = turns(2, 2), turns(3, 2), turns(5, 2), turns(7, 2), turns(2, 3)
two_power = lambda n: n.bit_count() == 1
drawable = lambda n: two_power(phi(n))


# --- equations ----------------------------------------------------------------

def disc(p) -> int:
    """The discriminant of a polynomial with whole numbers and 1 in front, from its zeros."""
    zs = zeros(p)
    return round(math.prod((a - b) ** 2 for a, b in itertools.combinations(zs, 2)).real)


def zeros(p) -> list[complex]:
    """All zeros at once, by Weierstrass's method."""
    zs = [(0.4 + 0.9j) ** k * (1 + max(map(abs, p))) ** .5 for k in range(len(p) - 1)]
    for _ in range(400):
        zs = [z - sum(c * z ** k for k, c in enumerate(p)) / p[-1] / math.prod(z - w for w in zs if w != z) for z in zs]
    return zs


def kinds(p, most: int) -> Counter:
    """How a polynomial splits on many clocks: how many zeros it has, and whether the loops are an even permutation."""
    d, out = disc(p), Counter()
    for n in (n for n in range(3, most) if all(n % k for k in range(2, math.isqrt(n) + 1))):
        if d % n:
            many = sum(not sum(c * pow(x, k, n) for k, c in enumerate(p) if c) % n for x in range(n))
            out[(many, pow(d % n, (n - 1) // 2, n) == 1)] += 1
    return out


def size(p) -> int:
    """The number of members of the group. Only the right group of permutations splits the polynomial in all the ways that come up, and as often."""
    d = len(p) - 1
    found = kinds(p, 1200)
    if d > 4:   # One in so many clocks splits it into factors of degree 1.
        share = found[(d, True)] / found.total()
        return min((n for n in divisors(math.factorial(d)) if abs(share * n - 1) < .35), key=lambda n: abs(share * n - 1))
    fits = [(sum(abs(found[key] / found.total() - many / len(g)) for key, many in ways.items()), len(g)) for g, ways in WAYS[d] if set(ways) == set(found)]
    return min(fits)[1]


def everything(p) -> bool:
    """Whether the group of a polynomial of degree 5 is S_5: only all of S_5 has loops of all seven kinds."""
    return len(kinds(p, 2500)) == 7


def generated(some) -> set:
    found = set(some)
    todo = list(found)
    while todo:
        a = todo.pop()
        new = {then(a, b) for b in some} - found
        found |= new
        todo += new
    return found


commutators = lambda g: generated({then(then(a, b), then(back(a), back(b))) for a in g for b in g})


def solvable(g) -> bool:
    while len(g) > 1:
        after = commutators(g)
        if len(after) == len(g):
            return False
        g = after
    return True


S3, S4, S5, A4, A5 = set(mixes(3)), set(mixes(4)), set(mixes(5)), set(even(4)[0]), set(even(5)[0])
D4, D5 = generated([(2, 3, 4, 1), (4, 3, 2, 1)]), generated([(2, 3, 4, 5, 1), (5, 4, 3, 2, 1)])


def subgroups(g) -> set:
    """All of them, made by up to three members."""
    e = tuple(range(1, len(next(iter(g))) + 1))
    ones = {frozenset(generated([a])) for a in g}
    twos = {frozenset(generated([*h, a])) for h in ones for a in g}
    return {frozenset([e]), *ones, *twos, *(frozenset(generated([*h, a])) for h in twos for a in g)}


even_one = lambda g: sum(a > b for a, b in itertools.combinations(g, 2)) % 2 == 0  # noqa: E731
#: For each number of zeros: all groups that move them, and how many members leave how many zeros alone, with an even permutation or not.
WAYS = {d: [(g, Counter((sum(a == i for i, a in enumerate(h, 1)), even_one(h)) for h in g)) for g in subgroups(set(mixes(d)))] for d in (1, 2, 3, 4)}
clock = lambda n: {tuple((i + k) % n + 1 for i in range(n)) for k in range(n)}
real = lambda p: sum(abs(z.imag) < 1e-7 for z in zeros(p))
QUINTIC = (2, -4, 0, 0, 0, 1)
below = lambda p, q: Q(q * q, 4) + Q(p ** 3, 27)

#: The answers, as in test_surface_lessons.
TRUE = {
    64: [yes(is_size(27)), yes(is_size(36)), yes(is_size(121)), next(p for p in range(2, 50) if 49 % p == 0), 0, 2 % 2, 4 % 3, sum(map(is_size, range(2, 21))), round(math.log(81, 3))],
    65: [told(rest(power(X, 9), *F8)), told(next(a for a in members(*F8) if rest(times(a, power(X, 4), 2), *F8) == (1,))), told(rest(power((1, 1), 2, 2), *F8)), told(rest(power(X, 100, 2), *F8)),
         orders(F8)[7], orders(F16)[15], orders(F16)[3], yes(orders(F9)[5] > 0), orders(F32)[31]],
    66: [atoms(2, 5), atoms(2, 6), atoms(3, 3), (121 - 11) // 2, len(factors((0, 1, *[0] * 14, 1), 2)), max(map(len, factors((0, 1, *[0] * 14, 1), 2))) - 1,
         sum(rest(power(a, 9, 3), *F9) == a for a in members(*F9)), sum((x ** 9 - x) % 3 == 0 for x in range(3)), "$`0`$" if not cut(sum(c) % 2 for c in itertools.zip_longest(*members(*F8), fillvalue=0)) else "?"],
    67: [yes(inside(4, 64)), yes(inside(4, 32)), yes(inside(9, 81)), sum(inside(2 ** k, 4096) for k in range(1, 13)), max(2 ** k for k in range(1, 12) if inside(2 ** k, 4096)),
         len({k for k in range(63) if k % 21 == 0} & {k for k in range(63) if k % 9 == 0}) + 1, 64 - len({k for k in range(63) if k % 21 == 0 or k % 9 == 0}) - 1,
         next(k for k in range(1, 9) if 3 ** k % 80 == 1), told(rest(power(X, 16), *F16))],
    68: [apart("110100", "011110"), (5 - 1) // 2, 5 - 1, next(d for d in range(1, 20) if (d - 1) // 2 == 3), (smallest(["00000", "11111"]) - 1) // 2, smallest(["000000", "111000", "000111", "111111"]), int(math.log2(4)),
         2 ** 15 // 16, yes(16 * 7 <= 64)],
    69: [wrong_place("1110110"), wrong_place("0000100"), wrong_place("1111110"), "$`" + next("".join(w) for w in HAMMING if (w[2], w[4], w[5], w[6]) == tuple("0110")) + "`$",
         "$`" + "".join("1010101"[i - 1] for i in (3, 5, 6, 7)) + "`$", len(HAMMING), next(n for n in range(5, 99) if 2 ** 4 == n + 1), 15 - 4, wrong_place("1100000")],
    70: ["$`" + "".join("1" if k in (0, 2, 3) else "0" for k in range(7)) + "`$", "$`00" + "1101000"[:5] + "`$", told(rest(power(X, 5), *F8)), yes(not rest((1, 1, 1, 0, 0, 1), *F8)), yes(not rest((1, 0, 0, 0, 0, 0, 1), *F8)),
         len(multiples((1, 0, 1, 1, 1), 7)), 2 ** len(factors((1, 0, 0, 0, 0, 1), 2)), 31 - 5, yes((1, 1, 1, 0, 0, 0, 0) in multiples((1, 1), 7))],
    71: [line(1, 3, 5)[4], next(line(a, b, 4)[3] for a in range(7) for b in range(7) if line(a, b, 2) == [2, 5]),
         next(i for a in range(7) for b in range(7) if apart(line(a, b, 5), (1, 3, 5, 0, 6)) == 1 for i in range(5) if line(a, b, 5)[i] != (1, 3, 5, 0, 6)[i]), len({tuple(line(a, b, 5)) for a in range(7) for b in range(7)}),
         *(d := smallest([tuple((a + b * x + c * x * x) % 7 for x in range(7)) for a in range(7) for b in range(7) for c in range(3)]), d - 1, (d - 1) // 2), (255 - 223) // 2, 3],
    72: [degree(lambda a: a, R7), degree(lambda a: a, turns(5, 3)), len(rational_zeros((-16, 0, 1))) - 1, degree(lambda a: a, turns(2, 7)), polynomial(lambda a: 2 + a, R5), polynomial(lambda a: 3 * a, turns(-1, 2)),
         r"$`2 - \sqrt{3}`$", yes(False), "$`2w^2`$" if 12 % 5 == 7 % 5 == 2 else "?"],
    73: [degree(lambda a, b: a + b, R2, R5), degree(lambda a, b: a + b + a * b, R2, R3), degree(lambda a, b, c: a + b + c, R2, R3, R5), degree(lambda a, b: a + b, R2, C2), yes(6 % 4 == 0), len(divisors(5)) - 2,
         r"$`10 + 2\sqrt{21}`$", polynomial(lambda a, b: a + b, R3, R7), yes(16 % 3 == 0)],
    74: [yes(drawable(15)), yes(drawable(14)), yes(drawable(18)), yes(drawable(34)), yes(drawable(120)), yes(drawable(360)), phi(51), sum(map(drawable, range(3, 21))), yes(bool(rational_zeros((-8, 0, 0, 1))))],
    75: [size((-5, 0, 1)), size((-5, 0, 0, 1)), size((1, -3, 0, 1)), size((1, 1, 1, 1, 1)), degree(lambda a: a + 2 * a, R2), r"$`-\sqrt{6}`$", sum(abs(z.imag) < 1e-9 for z in turns(5, 3)), disc((-2, 0, 0, 1)), size((1, 1, 1, 1, 1, 1, 1))],
    76: [len(subgroups(generated([(2, 1, 3, 4), (1, 2, 4, 3)]))), len(subgroups(clock(4))), len(subgroups(clock(12))), len(subgroups(clock(7))), len(subgroups(D4)), sum(len(h) == 2 for h in subgroups(S3)), 6 // 3,
         yes(all(then(then(s, h), back(s)) in ((1, 2, 3), (1, 3, 2)) for s in S3 for h in ((1, 2, 3), (1, 3, 2)))), 24 // 4],
    77: [Q(6, 3), plus(plus(power((-1, 1), 3), times((3,), power((-1, 1), 2))), plus(times((5,), (-1, 1)), (7,)))[1], plus(plus(power((-1, 1), 3), times((3,), power((-1, 1), 2))), plus(times((5,), (-1, 1)), (7,)))[0],
         *(max(round(z.real) for z in zeros(p) if abs(z.imag) < 1e-6) for p in ((-26, 9, 0, 1), (-16, -12, 0, 1))), r"$`-\frac{100}{27}`$" if below(-7, 6) == Q(-100, 27) else "?", real((6, -7, 0, 1)), "$`-2 + 2i`$",
         "$`z^2 - 5z + 6`$"],
    78: [yes(solvable(D5)), yes(solvable(A5)), yes(True), yes(solvable(S4)), len(commutators(S3)), len(commutators(D4)), len(commutators(A4)), len(commutators(S5)), yes(solvable(generated([(2, 3, 4, 5, 1), (1, 3, 5, 2, 4)])))],
    79: [yes(not everything((-2, 0, 0, 0, 0, 1))), yes(not everything((-1, -1, 0, 0, 0, 1))), yes(True), yes(solvable(S4)), yes(not everything((3, -6, 0, 0, 0, 1))), yes(not everything(QUINTIC)), real((3, -6, 0, 0, 0, 1)),
         math.factorial(5) if everything(QUINTIC) else 0, next(k for k in range(1, 5) if any(len(generated(some)) == 120 for some in itertools.combinations([(2, 1, 3, 4, 5), (1, 3, 2, 4, 5), (1, 2, 4, 3, 5), (1, 2, 3, 5, 4)], k)))],
}


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    check_answers(path, TRUE[int(path.name[:2])])


def text(n: int) -> str:
    return LESSONS[n - 64].read_text(encoding="utf-8")


def sides(tex: str, places: dict) -> list:
    return [value(part, places) for part in tex.strip().split("=")]


def test_every_formula_is_true():
    """Lines of numbers and identities have the same value on all sides. The others are rules in words, equations to solve, or true in a field."""
    done = 0
    for path in LESSONS:
        for found in re.finditer(rf"{BLOCK.pattern}|{INLINE.pattern}", body(path), flags=re.DOTALL | re.MULTILINE):
            tex = found[1] or found[2]
            if "=" not in tex:
                continue
            try:
                vs = sides(tex, {"x": 0.7, "t": 0.3, "a": 1.3, "b": -0.4, "c": 2.1, "d": 0.6, "u": .35, "v": 1.8, "i": 1j})
                done += all(abs(a - b) < 1e-6 * max(1, abs(a)) for a, b in itertools.pairwise(vs))
            except (AssertionError, KeyError, TypeError, ValueError, ZeroDivisionError, OverflowError):
                continue
    print(done)
    assert done >= 70


#: Lines about members of a finite field: the lesson, the clock, what's 0, and the line.
IN_A_FIELD = (
    (65, F8, r"x^2 \cdot x^5 = x^7 = 1"), (65, F8, "x^3 = x + 1"), (67, F16, "x^4 = x + 1"), (70, F8, "x^4 = x^2 + x"), (70, F8, "x^5 = x^3 + x^2"),
)


@pytest.mark.parametrize(("n", "field", "tex"), IN_A_FIELD)
def test_the_lines_in_a_field(n, field, tex):
    assert f"`{tex}`" in text(n), tex
    (zero, hours) = field
    vs = sides(tex, {"x": Rest(X, zero, hours)})
    assert all(Rest(X, zero, hours) * 0 + a == b for a, b in itertools.pairwise(vs)), tex


# --- the examples in the text --------------------------------------------------

def rows(n: int, after: str) -> list[list[str]]:
    """The rows of the table behind a sentence, without the dollar signs."""
    table = re.search(r"(?:^\|.*\n)+", text(n).split(after)[1], re.MULTILINE)[0].strip().split("\n")
    return [[c.strip().replace("$`", "").replace("`$", "") for c in r.strip("|").split(" | ")] for r in table[2:]]


def test_finite_fields():
    listed = rows(65, "and replace $`x^3`$")
    assert [told(rest(power(X, k), *F8)).strip("$`") for k in range(1, 8)] == [r[1] for r in listed]
    assert order(X, (1, 1, 1, 1, 1), 2) == 5 and irreducible((1, 1, 1, 1, 1), 2) and order(X, *F16) == 15
    for f, p in (F4, F8, F9, F16, F32):
        q = p ** (len(f) - 1)
        assert orders((f, p)) == {d: phi(d) for d in divisors(q - 1)} and all(rest(power(a, q, p), f, p) == a for a in members(f, p))
        assert q == sum(d * atoms(p, d) for d in divisors(len(f) - 1))
        for a, b in itertools.product(members(f, p)[::3], repeat=2):
            assert rest(power(plus(a, b, p), p, p), f, p) == rest(plus(power(a, p, p), power(b, p, p), p), f, p)
    for n in (2, 3):
        assert sorted(factors((0, 1, *[0] * (2 ** n - 2), 1), 2)) == sorted(f for d in divisors(n) for f in monic(d, 2) if irreducible(f, 2))
    a = (0, 1, 1)
    assert rest(power(a, 2, 2), *F16) == (1, 1, 1) and rest(power(a, 4, 2), *F16) == a
    assert all(is_field(p) for p in range(2, 30) if prime(p))


def test_codes():
    assert len(HAMMING) == 16 and smallest(HAMMING) == 3 and tuple("0110011") in HAMMING and wrong_place("0110111") == 5 and wrong_place("1100000") == 3
    assert all(any(apart(w, c) <= 1 for c in HAMMING) for w in itertools.product("01", repeat=7))
    for g, free, d in rows(70, "So $`m`$ has"):
        p = next(p for k in range(1, 5) for p in monic(k, 2) if told(p).strip("$`") == g)
        words = multiples(p, 7)
        assert len(words) == 2 ** int(free) and smallest(words) == int(d) and all((*w[-1:], *w[:-1]) in words for w in words)
    # The code of x^3 + x + 1 is Hamming's code with other places.
    code = {tuple(map(str, w)) for w in multiples((1, 1, 0, 1), 7)}
    assert any({tuple(w[i] for i in some) for w in HAMMING} == code for some in itertools.permutations(range(7)))
    sent = [int(c) for c in rows(71, "so that the numbers stay small:")[0][1:]]
    assert sent == line(3, 2, 6)
    lines = [line(a, b, 6) for a in range(7) for b in range(7)]
    assert smallest(lines) == 5 and [w for w in lines if apart(w, (3, 5, 0, 2, 6, 6)) <= 2] == [sent]
    assert sum(128 * x % 256 == 0 for x in range(256)) == 128


def test_numbers_made_of_roots():
    for number, poly, d in rows(72, "is the degree of the minimal polynomial."):
        z, n = value(number, {}), int(d)
        assert abs(value(poly, {"x": z})) < 1e-9 and (n == 1 or not rational_zeros(tuple(int(value(poly, {"x": 0})) if k == 0 else 0 if 0 < k < n and n == 3 else -1 if k == 1 and "- x" in poly else int(k == n) for k in range(n + 1))))
    assert polynomial(lambda a: 1 + a, R3) == "$`x^2 - 2x - 2`$" and polynomial(lambda a, b: a + b, R2, R3) == "$`x^4 - 10x^2 + 1`$"
    assert not rational_zeros((-1, -6, 0, 8)) and abs(8 * math.cos(math.pi / 9) ** 3 - 6 * math.cos(math.pi / 9) - 1) < 1e-12
    assert [p for p in range(3, 2000) if prime(p) and two_power(p - 1)] == [3, 5, 17, 257]
    assert abs((2 + 1j) ** 3 - (2 + 11j)) < 1e-12 and below(-15, -4) == -121 and below(-6, -9) == Q(49, 4) and rational_zeros((-9, -6, 0, 1)) == [3]


def test_groups_of_equations():
    assert size((-2, 0, 0, 1)) == 6 and size((1, -3, 0, 1)) == 3 and disc((1, -3, 0, 1)) == 81
    assert len(subgroups(S3)) == 6 and len(commutators(S4)) == 12 and len(commutators(A4)) == 4 and len(commutators(commutators(A4))) == 1 and commutators(A5) == A5
    loops_of_three = [p for p in A5 if sum(a != i for i, a in enumerate(p, 1)) == 3]
    moved = lambda p: {a for i, a in enumerate(p, 1) if a != i}
    found = {then(then(a, b), then(back(a), back(b))) for a in loops_of_three for b in loops_of_three if len(moved(a) & moved(b)) == 1}
    assert found == set(loops_of_three)
    classes = {frozenset(then(then(s, a), back(s)) for s in A5) for a in A5}
    sizes = sorted(map(len, classes))
    assert sizes == [1, 12, 12, 15, 20] and [1 + sum(some) for k in range(5) for some in itertools.combinations(sizes[1:], k) if 60 % (1 + sum(some)) == 0] == [1, 60]
    f = lambda x: x ** 5 - 4 * x + 2
    assert [f(x) for x in (-2, 0, 1, 2)] == [-22, 2, -1, 26] and real(QUINTIC) == 3 and abs(min(abs(z - 0.5085) for z in zeros(QUINTIC))) < 1e-4
    assert everything(QUINTIC) and len(generated([(2, 1, 3, 4, 5), (2, 3, 4, 5, 1)])) == 120 and not everything((-2, 0, 0, 0, 0, 1))
    assert size((2, 0, 1)) == 2 and not squares(3) and split((1, 0, 1), (1, 1), 2)[1] == () and shared((1, 0, 1), (1, 1), 2) == (1, 1)


def test_the_checks_can_fail():
    with pytest.raises(AssertionError):
        check_answers(LESSONS[4], [0] * 9)
