"""The tools for fields, codes and equations against trying everything out, with the helpers of the lesson test."""
import itertools
import math
import random
import re

import pytest

from sparkquill.errors import MathDomainError, MathLimitError, MathShapeError, MathSyntaxError, SparkQuillError
from sparkquill.mathkit import run

from .test_degree_lessons import (D4, D5, S3, S4, S5, apart, below, clock, commutators, disc, divisors, drawable, everything, is_size, kinds, multiples, order, phi, size, smallest,
                                  solvable, wrong_place, zeros)
from .test_inside_lessons import even
from .test_ring_lessons import at, cut, factors, irreducible, monic, power, prime, rest, times
from .test_ring_tools import read, said

numbers = lambda text: [int(x) for x in re.findall(r"-?\d+", text)]  # noqa: E731
listed = lambda some: "[" + ", ".join(map(str, some)) + "]"  # noqa: E731


def test_which_fields_there_are():
    for n in range(2, 130):
        r = run(f"finitefield({n})")
        assert r.text == ("a field" if is_size(n) else "no field"), n
        if r.text == "no field" or prime(n):
            continue
        p = next(d for d in range(2, n) if n % d == 0)
        f = read(re.search(r"dividing by (.+?), which", r.steps[0][0])[1])
        assert irreducible(f, p) and p ** (len(f) - 1) == n
        assert f"{n - 1} members are left" in r.steps[1][0] and f" {phi(n - 1)} of them" in r.steps[1][0]
        assert numbers(r.steps[2][0].split(".")[0]) == [p ** d for d in divisors(len(f) - 1)]


@pytest.mark.parametrize(("p", "d"), [(2, 2), (2, 3), (2, 4), (3, 2), (5, 2), (3, 3)])
def test_powers_of_a_rest(p, d):
    rng = random.Random(p * d)
    for f in monic(d, p):
        g = cut(rng.randrange(p) for _ in range(d)) or (1,)
        for k in (0, 1, rng.randint(2, 60)):
            assert read(run(f"restpower({said(g)}, {k}, {said(f)}, Z_{p})").text) == rest(power(g, k, p) if k else (1,), f, p)
        if not irreducible(f, p):
            continue
        r = run(f"powertable({said(g)}, {said(f)}, Z_{p})")
        assert int(r.text) == order(g, f, p)
        for k, row in enumerate(r.table["rows"], 1):
            assert row[0] == str(k) and read(row[1]) == rest(power(g, k, p), f, p)
        # The smallest polynomial is the only irreducible one with this zero.
        found = read(run(f"minpoly({said(g)}, {said(f)}, Z_{p})").text.replace("t", "x"))
        value: tuple = ()
        for c in reversed(found):
            value = cut((a + b) % p for a, b in itertools.zip_longest(rest(times(value, g, p), f, p), (c,), fillvalue=0))
        assert value == () and irreducible(found, p) and found[-1] == 1


def test_the_three_numbers_of_a_code():
    rng = random.Random(4)
    for _ in range(80):
        p, n, k = rng.choice((2, 2, 3, 5)), rng.randint(2, 7), rng.randint(1, 3)
        rows = [[rng.randrange(p) for _ in range(n)] for _ in range(k)]
        words = {tuple(sum(c * row[i] for c, row in zip(cs, rows, strict=True)) % p for i in range(n)) for cs in itertools.product(range(p), repeat=k)}
        if len(words) > 1:
            r = run(f"code({listed(map(listed, rows))}, Z_{p})")
            free = next(j for j in range(9) if p ** j == len(words))
            assert numbers(r.text) == [n, free, smallest(words)], rows
            assert {int(a): int(b) for a, b in r.table["rows"]} == {w: many for w in range(n + 1) if (many := sum(sum(map(bool, word)) == w for word in words))}
    for p, n in ((2, 7), (2, 9), (3, 4), (3, 8), (2, 6)):
        whole = (p - 1, *[0] * (n - 1), 1)
        for some in itertools.product((0, 1), repeat=len(factors(whole, p))):
            g: tuple = (1,)
            for take, f in zip(some, factors(whole, p), strict=True):
                g = times(g, f, p) if take else g
            if len(g) <= n and p ** (n - len(g) + 1) <= 5000:
                assert numbers(run(f"cycliccode({said(g)}, {n}, Z_{p})").text) == [n, n - len(g) + 1, smallest(multiples(g, n, p))]


def test_words_and_their_repair():
    rng = random.Random(8)
    for _ in range(40):
        n = rng.randint(1, 20)
        a, b = ([rng.randint(0, 1) for _ in range(n)] for _ in range(2))
        assert int(run(f"hamming({listed(a)}, {listed(b)})").text) == apart(a, b)
    for data in itertools.product((0, 1), repeat=4):
        word = numbers(run(f"checkbits({listed(data)})").text)
        assert (word[2], word[4], word[5], word[6]) == data and numbers(run(f"repairbits({listed(word)})").text) == word
        for i in range(7):
            broken = [1 - x if j == i else x for j, x in enumerate(word)]
            assert wrong_place("".join(map(str, broken))) == i + 1 and numbers(run(f"repairbits({listed(broken)})").text) == word
    for n in (1, 2, 3, 5, 11, 20):
        data = [rng.randint(0, 1) for _ in range(n)]
        word = numbers(run(f"checkbits({listed(data)})").text)
        c = 1
        while c <= len(word):
            assert sum(x for i, x in enumerate(word, 1) if i // c % 2) % 2 == 0
            c *= 2
        assert [x for i, x in enumerate(word, 1) if i & (i - 1)] == data


def test_messages_on_a_scratched_disc():
    rng = random.Random(71)
    for _ in range(60):
        p, k = rng.choice((7, 11, 13)), rng.randint(1, 3)
        n = rng.randint(k, p)
        message = [rng.randrange(p) for _ in range(k)]
        word = numbers(run(f"reedsolomon({listed(message)}, {n}, Z_{p})").text)
        assert word == [at(message, x, p) for x in range(n)]
        if n > 7:
            continue
        for i in rng.sample(range(n), (n - k) // 2):
            word[i] = (word[i] + rng.randint(1, p - 1)) % p
        assert numbers(run(f"rsrepair({listed(word)}, {k}, Z_{p})").text) == message, word


def test_numbers_made_of_roots():
    from .test_degree_lessons import polynomial, turns
    for a, b in itertools.combinations((2, 3, 5, 7), 2):
        assert run(f"minimal(sqrt({a}) + sqrt({b}))").text == polynomial(lambda r, s: r + s, turns(a, 2), turns(b, 2)).strip("$`")
        assert run(f"minimal(sqrt({a}) - cbrt({b}))").text == polynomial(lambda r, s: r - s, turns(a, 2), turns(b, 3)).strip("$`")
    for a, b, c in itertools.product((-3, 1, 4), (-2, 1, 3), (2, 6)):
        assert run(f"minimal({a} + {b}*sqrt({c}))").text == polynomial(lambda r, a=a, b=b: a + b * r, turns(c, 2)).strip("$`")
    assert run("minimal(sqrt(2) * sqrt(8))").text == "x - 4" and run("minimal(sqrt(2) + sqrt(8))").text == "x^2 - 18"
    for n in range(3, 300):
        assert run(f"rulerandcompass({n})").text == ("possible" if drawable(n) else "impossible"), n


def test_equations_of_degree_three():
    for p, q in itertools.product(range(-9, 10), repeat=2):
        r, f = run(f"cardano({said((q, p, 0, 1))})"), (q, p, 0, 1)
        whole = [x for x in range(-20, 21) if at(f, x) == 0]
        if below(p, q) > 0 and whole:
            assert numbers(r.text) == whole, (p, q)
        if below(p, q) < 0:
            assert r.text == "three real zeros" and (not whole or any(r.steps[-1][0].startswith(f"{x} fits") for x in whole)) and all(abs(z.imag) < 1e-6 for z in zeros(f)), (p, q)


def test_the_groups_of_equations():
    members = {"Z_1": 1, "Z_2": 2, "Z_3": 3, "Z_4": 4, "Z_5": 5, "Z_2*Z_2": 4, "S_3": 6, "Z_6": 6, "D_4": 8, "D_5": 10, "D_6": 12, "A_4": 12, "F_20": 20, "S_4": 24, "A_5": 60, "S_5": 120}
    rng = random.Random(2)
    seen = set()
    for d, many in ((2, 12), (3, 25), (4, 22)):
        for _ in range(many):
            f = (*(rng.randint(-4, 4) for _ in range(d)), 1)
            if not f[0] or disc(f) == 0:
                continue
            text = run(f"galois({said(f)})").text
            seen.add(text)
            assert members[text] == size(f), (f, text)
    assert len(seen) >= 5
    for f, name in (((-2, 0, 0, 0, 1), "D_4"), ((1, 0, 0, 0, 1), "Z_2*Z_2"), ((1, 1, 1, 1, 1), "Z_4"), ((12, 8, 0, 0, 1), "A_4"), ((-2, 0, 0, 0, 0, 1), "F_20")):
        assert run(f"galois({said(f)})").text == name and members[name] == size(f)
    for f in ((2, -4, 0, 0, 0, 1), (-1, -1, 0, 0, 0, 1), (3, -6, 0, 0, 0, 1)):
        assert run(f"galois({said(f)})").text == "S_5" and everything(f)
    # A_5 has loops of 3 and of 5, but no odd permutation.
    f = (16, 20, 0, 0, 0, 1)
    assert run(f"galois({said(f)})").text == "A_5" and all(good for _, good in kinds(f, 1500)) and math.isqrt(disc(f)) ** 2 == disc(f)
    # A polynomial splits on a clock as the table says.
    for f in ((-2, 0, 0, 1), (-1, -1, 0, 0, 0, 1), (1, 0, -10, 0, 1)):
        for row in run(f"splittypes({said(f)})").table["rows"]:
            for n in numbers(row[2])[:6]:
                assert sorted((len(g) - 1 for g in factors(cut(c % n for c in f), n)), reverse=True) == numbers(row[0]), (f, n)


def test_groups_step_by_step():
    for name, g in (("S_3", S3), ("S_4", S4), ("S_5", S5), ("D_4", D4), ("D_5", D5), ("Z_12", clock(12)), ("A_4", set(even(4)[0])), ("A_5", set(even(5)[0]))):
        r = run(f"solvable({name})")
        assert r.text == ("solvable" if solvable(g) else "not solvable"), name
        assert r.table["rows"][0][:2] == [name, str(len(g))]
        for row in r.table["rows"]:
            assert int(row[1]) == len(g) and row[2] == ("the same again" if len(commutators(g)) == len(g) else str(len(commutators(g))))
            g = commutators(g)


@pytest.mark.parametrize(("line", "error"), [
    ("finitefield(1)", MathLimitError), ("finitefield(2000)", MathLimitError), ("powertable(0, x^2 + 2, Z_5)", MathDomainError), ("powertable(x, x^12 + 1, Z_2)", MathLimitError),
    ("powertable(x, 3, Z_5)", MathDomainError), ("powertable(x, x^2 + 1, 5)", MathSyntaxError), ("restpower(x, -1, x^2 + 1, Z_7)", MathLimitError), ("minpoly(x, x^2 + 1, Z_2)", MathDomainError),
    ("hamming([1, 0], [1, 0, 1])", MathShapeError), ("code([[0, 0]], Z_2)", MathDomainError), ("code([[1, 0], [0, 1]], Z_4)", MathDomainError), ("code([[1, 0], [0, 1]], Z_97)", MathLimitError),
    ("cycliccode(x^2 + 1, 7, Z_2)", MathDomainError), ("cycliccode(x - 1, 1, Z_5)", MathDomainError), ("checkbits([1, 2])", MathDomainError), ("repairbits([1, 0])", MathLimitError),
    ("reedsolomon([1, 2, 3], 12, Z_11)", MathDomainError), ("rsrepair([4, 4, 1], 4, Z_5)", MathDomainError), ("minimal(pi)", MathDomainError), ("minimal(x)", MathDomainError),
    ("minimal(sqrt(1 + sqrt(2)))", MathDomainError), ("rulerandcompass(2)", MathLimitError), ("cardano(x^2 - 1)", MathDomainError), ("splittypes(x^2 - 2x + 1)", MathDomainError),
    ("splittypes(x^9 + 1)", MathLimitError), ("galois(x^6 + 1)", MathLimitError), ("galois(x^5 - 5x + 12)", MathLimitError), ("galois(5)", MathDomainError),
])
def test_what_cant_be_read_is_an_error_of_its_own(line, error):
    with pytest.raises(error) as e:
        run(line)
    assert isinstance(e.value, SparkQuillError) and str(e.value)
