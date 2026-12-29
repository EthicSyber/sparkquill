"""The tools for rings and polynomials against trying everything out, with the helpers of the lesson test."""
import itertools
import math
import random
import re

import pytest

from sparkquill.errors import MathDomainError, MathLimitError, MathSyntaxError, SparkQuillError
from sparkquill.mathkit import run

from .test_ring_lessons import (at, common, cut, divides, factors, gauss, ideals, inverse, irreducible, is_field, monic, norm, pieces, plus, power, prime, rest, shared,
                                split, squares, stays, times, told, units, zero_divisors)

FIELDS = (2, 3, 5, 7)
said = lambda p: told(p).strip("$`")  # noqa: E731


def even(p, n: int) -> tuple:
    """The same polynomial with 1 in front."""
    return split(p, (p[-1],), n)[0]


def read(text: str) -> tuple:
    """The numbers of a polynomial, the constant first."""
    out: dict[int, int] = {}
    for sign, size, x, k in re.findall(r"([+-]?) ?(\d*)(x?)(?:\^(\d+))?", text):
        if size or x:
            out[int(k or 1) if x else 0] = int(sign + (size or "1"))
    return cut(out.get(i, 0) for i in range(max(out) + 1))


def complex_of(text: str) -> complex:
    size = re.search(r"([+-]?) ?(\d*)i$", text)
    left = text[:size.start()] if size else text
    return complex(int(left or 0), int(size[1] + (size[2] or "1")) if size else 0)


def product_of(text: str, one, atom, mul):
    """The factors of a product such as 3(x + 1)^2*x, multiplied out again, and how many there are above degree or norm 1."""
    total, found = one, []
    text = re.sub(r"^(-?\d+)(?=[a-z(])", r"(\1)", text)
    for whole, inside, plain, k in re.findall(r"((?:\(([^()]+)\)|([^()*^]+?(?=[(*^]|$)))(?:\^(\d+))?)", text):
        for _ in range(int(k or 1)):
            piece = atom("-1" if plain == "-" else inside or plain)
            total = mul(total, piece)
            found.append(piece)
        assert whole
    return total, found


def test_what_the_numbers_of_a_clock_do():
    for n in range(2, 61):
        r = run(f"ring(Z_{n})")
        assert r.text == ("a field" if is_field(n) else "not a field")
        nil, own = [a for a in range(n) if a ** 7 % n == 0], [a for a in range(n) if a * a % n == a]
        for row, true in zip(r.table["rows"], (units(n), zero_divisors(n), nil, own), strict=True):
            assert int(row[1]) == len(true)
            if "..." not in row[2] and true:
                assert [int(x) for x in re.findall(r"\d+", row[2])] == true
        r = run(f"zerodivisors(Z_{n})")
        assert [int(x) for x in re.findall(r"\d+", r.text)] == zero_divisors(n)
        for a, b, ab in r.table["rows"] if r.table else []:
            assert int(a) * int(b) == int(ab) and int(ab) % n == 0 and int(b) == min(k for k in range(1, n) if int(a) * k % n == 0)
        assert [int(x) for x in re.findall(r"\d+", run(f"idempotents(Z_{n})").text)] == own
        assert len(ideals(n)) == sum(n % d == 0 for d in range(1, n + 1)) if n < 30 else True


def test_whole_numbers_with_i():
    rng = random.Random(5)
    for _ in range(150):
        a, b = (complex(rng.randint(-9, 9), rng.randint(-9, 9)) for _ in range(2))
        if not b:
            continue
        line = f"{gauss(a)}, {gauss(b)}".replace("$", "").replace("`", "")
        q, r = map(complex_of, run(f"gaussdivide({line})").text.strip("[]").split(", "))
        assert q * b + r == a and 2 * norm(r) <= norm(b), line
        g = complex_of(run(f"gaussgcd({line})").text)
        assert divides(g, a) and divides(g, b) and norm(g) == norm(common(a, b)), line
    for a, b in itertools.product(range(-7, 8), repeat=2):
        z = complex(a, b)
        if not z:
            continue
        text = run(f"gaussfactor({gauss(z).strip('$`')})").text
        total, found = product_of(text, 1, complex_of, lambda x, y: x * y)
        assert total == z, (z, text)
        assert sum(pieces(p) for p in found) == pieces(z) and all(pieces(p) <= 1 or abs(p.imag) == 0 for p in found), (z, text)
    for p in filter(prime, range(2, 98)):
        assert ("i" not in run(f"gaussfactor({p})").text) == stays(p)
    for n in range(0, 201):
        text, true = run(f"twosquares({n})").text, squares(n)
        assert [tuple(map(int, t)) for t in re.findall(r"(\d+), (\d+)", text)] == true and (text == "impossible") == (not true), n


@pytest.mark.parametrize("n", FIELDS)
def test_polynomials_over_a_clock(n):
    rng = random.Random(n)
    some = lambda d: cut([*(rng.randrange(n) for _ in range(d)), rng.randrange(1, n)])  # noqa: E731
    for _ in range(40):
        a, b, c = some(rng.randint(2, 5)), some(rng.randint(1, 3)), some(rng.randint(1, 2))
        assert run(f"polymod(({said(a)}) * ({said(b)}), Z_{n})").text == said(times(a, b, n))
        assert [int(x) for x in re.findall(r"\d+", run(f"zerosmod({said(a)}, Z_{n})").text)] == [x for x in range(n) if at(a, x, n) == 0]
        q, r = run(f"dividemod({said(a)}, {said(b)}, Z_{n})").text.strip("[]").split(", ")
        assert (read(q), read(r)) == split(a, b, n)
        x, y = times(a, c, n), times(b, c, n)
        assert read(run(f"gcdmod({said(x)}, {said(y)}, Z_{n})").text) == shared(x, y, n)
        text = run(f"factormod({said(x)}, Z_{n})").text
        total, found = product_of(text, (1,), read, lambda s, t: times(s, t, n))
        assert total == x, text
        assert sorted(p for p in found if len(p) > 1) == sorted(factors(even(x, n), n)), text
        assert (run(f"irreducible({said(a)}, Z_{n})").text == "irreducible") == (len(factors(even(a, n), n)) == 1)


def test_the_number_of_irreducible_polynomials():
    for n, most in ((2, 7), (3, 4), (5, 3), (7, 2)):
        for d in range(1, most + 1):
            r, true = run(f"irreducibles(Z_{n}, {d})"), [p for p in monic(d, n) if irreducible(p, n)]
            assert int(r.text) == len(true)
            if r.table and len(r.table["rows"]) == len(true):
                assert {read(row[1]) for row in r.table["rows"]} == set(true)
    # Every polynomial of degree d is a product of irreducible ones in one way, so the counts have to add up like this.
    for n, d in ((2, 12), (3, 10), (97, 6)):
        assert sum(k * int(run(f"irreducibles(Z_{n}, {k})").text) for k in range(1, d + 1) if d % k == 0) == n ** d


def test_irreducible_over_the_fractions():
    twos = [(c, b, 1) for b, c in itertools.product(range(-3, 4), repeat=2)]
    ones = [(c, 1) for c in range(-4, 5)]
    for a, b in itertools.product(twos[::5], ones[::3] + twos[::7]):
        assert run(f"irreducible({said(times(a, b))})").text == "not irreducible"
    for c, b in itertools.product(range(-6, 7), repeat=2):
        root = b * b - 4 * c
        assert (run(f"irreducible({said((c, b, 1))})").text == "irreducible") == (root < 0 or math.isqrt(root) ** 2 != root)
    # If it doesn't split on one clock, it can't split over the fractions.
    rng = random.Random(1)
    for _ in range(60):
        p = (*(rng.randint(-5, 5) for _ in range(rng.randint(3, 5))), 1)
        if any(irreducible(cut(c % n for c in p), n) for n in (2, 3, 5)):
            assert run(f"irreducible({said(p)})").text == "irreducible", p


def test_rings_of_rests():
    for n, d in ((2, 2), (2, 3), (3, 2), (5, 2), (2, 4)):
        for f in monic(d, n):
            r = run(f"restring({said(f)}, Z_{n})")
            assert (r.text == "a field") == irreducible(f, n), f
            assert str(n ** d) in r.steps[0][0]
            if r.table:
                head = [read(t) for t in r.table["head"][1:]]
                for row in r.table["rows"]:
                    assert [read(t) for t in row[1:]] == [rest(times(read(row[0]), g, n), f, n) for g in head]
            for low in itertools.product(range(n), repeat=d):
                g = cut(low)
                if not g:
                    continue
                if len(shared(f, g, n)) == 1:
                    assert read(run(f"restinverse({said(g)}, {said(f)}, Z_{n})").text) == inverse(g, f, n)
                else:
                    with pytest.raises(MathDomainError, match="has no inverse"):
                        run(f"restinverse({said(g)}, {said(f)}, Z_{n})")
    # The freshman's dream, and a power that comes back.
    assert run("polymod((x + 1)^5, Z_5)").text == said(plus(power((0, 1), 5), (1,)))


@pytest.mark.parametrize(("line", "error"), [
    ("ring(12)", MathSyntaxError), ("ring(U_5)", MathSyntaxError), ("ring(Z_1)", MathLimitError), ("ring(Z_201)", MathLimitError), ("gaussdivide(1 + i, 0)", MathDomainError),
    ("gaussdivide(1/2, 3)", MathDomainError), ("gaussgcd(0, 0)", MathDomainError), ("gaussfactor(0)", MathDomainError), ("gaussfactor(1000001)", MathLimitError),
    ("twosquares(-1)", MathLimitError), ("polymod(x^2/2 + 3, Z_6)", MathDomainError), ("polymod(x*y, Z_5)", MathDomainError), ("polymod(sin(x), Z_5)", MathDomainError),
    ("polymod(x^61, Z_5)", MathLimitError), ("dividemod(x^4 + 1, 2x + 1, Z_6)", MathDomainError), ("dividemod(x^4 + 1, 5, Z_5)", MathDomainError), ("gcdmod(0, 0, Z_5)", MathDomainError),
    ("factormod(7, Z_7)", MathDomainError), ("factormod(x^2, Z_4)", MathDomainError), ("irreducible(5)", MathDomainError), ("irreducible(x^2 + 1, Z_6)", MathDomainError),
    ("irreducibles(Z_2, 21)", MathLimitError), ("irreducibles(Z_6, 2)", MathDomainError), ("restring(3, Z_5)", MathDomainError), ("restinverse(0, x^2 + 1, Z_3)", MathDomainError),
])
def test_what_cant_be_read_is_an_error_of_its_own(line, error):
    with pytest.raises(error) as e:
        run(line)
    assert isinstance(e.value, SparkQuillError) and str(e.value)
