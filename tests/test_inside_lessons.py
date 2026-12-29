"""The lessons about what's inside a group are right: every practice answer and every example is worked out again.

Nothing here uses SparkQuill's math. The moves of a polygon are permutations of its corners, quaternions are rows of four numbers, and
subgroups, cosets, classes and maps are found by trying everything.
"""
import itertools
import math
import re
from functools import cache

import pytest

from .test_math_lessons import ABSTRACT, BLOCK, INLINE
from .test_surface_lessons import body, check_answers
from .test_symmetry_lessons import back, clocks, loops, mixes, of, orders, polygon, swaps, then, times, told, units, yes
from .texmath import value

LESSONS = [p for p in ABSTRACT if 16 <= int(p.name[:2]) <= 31]


def after(a, b):
    """The product of two moves: the right one is done first."""
    return then(b, a)


def turn(n: int) -> tuple:
    return (*range(2, n + 1), 1)


def flip(n: int) -> tuple:
    """The flip that swaps corner 1 and corner n."""
    return tuple(range(n, 0, -1))


def d(n: int, power: int, flipped: int = 0) -> tuple:
    """t^power, with f done before it or not."""
    return after(times(turn(n), power % n), flip(n) if flipped else tuple(range(1, n + 1)))


def hamilton(p, q) -> tuple:
    """The product of two quaternions a + bi + cj + dk."""
    a, b, c, e = p
    x, y, z, w = q
    return a * x - b * y - c * z - e * w, a * y + b * x + c * w - e * z, a * z - b * w + c * x + e * y, a * w + b * z - c * y + e * x


ONE, I, J, K = (tuple(int(i == j) for j in range(4)) for i in range(4))
MINUS = (-1, 0, 0, 0)
UNITS = [tuple(s * v for v in u) for u in (ONE, I, J, K) for s in (1, -1)]


def dihedral(n: int):
    return polygon(n), after


def swapped(n: int):
    return mixes(n), after


def even(n: int):
    return [p for p in mixes(n) if swaps(p) % 2 == 0], after


def clock(n: int):
    return list(range(n)), lambda a, b: (a + b) % n


Q8 = (UNITS, hamilton)


def one_of(g):
    return next(e for e in g[0] if all(g[1](e, a) == a for a in g[0]))


def undone(g, a):
    return next(b for b in g[0] if g[1](a, b) == one_of(g))


def span(g, *start) -> frozenset:
    """Everything that some members make."""
    have = {one_of(g), *start}
    while more := {g[1](a, b) for a in have for b in have} - have:
        have |= more
    return frozenset(have)


def closed(g, xs) -> bool:
    return bool(xs) and all(g[1](a, b) in xs for a in xs for b in xs)


def subgroups(g) -> set:
    """Up to three members make every subgroup of the groups here."""
    single = {span(g, a) for a in g[0]}
    found = set(single)
    for _ in range(3):
        found |= {span(g, *a, *b) for a in found for b in single if not b <= a}
    return found


def left(g, h) -> set:
    return {frozenset(g[1](a, x) for x in h) for a in g[0]}


def right(g, h) -> set:
    return {frozenset(g[1](x, a) for x in h) for a in g[0]}


def seen_from(g, x, a):
    return g[1](g[1](x, a), undone(g, x))


def classes(g) -> set:
    return {frozenset(seen_from(g, x, a) for x in g[0]) for a in g[0]}


def center(g) -> set:
    return {a for a in g[0] if all(g[1](a, b) == g[1](b, a) for b in g[0])}


def beside(g, a) -> set:
    """Everything that commutes with a member."""
    return {b for b in g[0] if g[1](a, b) == g[1](b, a)}


def normal(g, h) -> bool:
    return left(g, h) == right(g, h)


def quotient(g, h):
    """The cosets, with the products of all their members. That's only one coset if the subgroup is normal."""
    def work(a, b):
        out = frozenset(g[1](x, y) for x in a for y in b)
        assert out in cosets
        return out
    cosets = left(g, h)
    return list(cosets), work


def keeps(f, g, h) -> bool:
    return all(f(g[1](a, b)) == h[1](f(a), f(b)) for a in g[0] for b in g[0])


def maps(g, h, *makers) -> list[dict]:
    """Every map that keeps the rule, by where the makers go."""
    out = []
    for goal in itertools.product(h[0], repeat=len(makers)):
        to, todo = {one_of(g): one_of(h)}, [one_of(g)]
        while todo:
            x = todo.pop()
            for a, b in zip(makers, goal):
                if g[1](x, a) not in to:
                    to[g[1](x, a)] = h[1](to[x], b)
                    todo.append(g[1](x, a))
        if keeps(to.get, g, h):
            out.append(to)
    return out


def renamed(g, *makers) -> int:
    return sum(len(set(to.values())) == len(g[0]) for to in maps(g, g, *makers))


def rest(g, a, n: int):
    out = one_of(g)
    for _ in range(n):
        out = g[1](out, a)
    return out


def divisors(n: int) -> list[int]:
    return [k for k in range(1, n + 1) if n % k == 0]


@cache
def count(name: str) -> int:
    return len(subgroups({"S3": swapped(3), "Q8": Q8, "D5": dihedral(5), "D4": dihedral(4), "A4": even(4), "22": clocks(2, 2), "222": clocks(2, 2, 2)}[name]))


NUMBERS = (range(-5, 6), lambda a, b: a + b)
TIMES = ([1, -1, 2, -2, 0.5, 3, -4], lambda a, b: a * b)
D4, S3, S4, A4 = dihedral(4), swapped(3), swapped(4), even(4)
RECT = {d(4, 0), d(4, 2), d(4, 0, 1), d(4, 2, 1)}
OTHER = {d(4, 0), d(4, 2), d(4, 1, 1), d(4, 3, 1)}
SWAP = {(1, 2, 3), (2, 1, 3)}
DOUBLE = {of(w, 4) for w in ("", "(1 2)(3 4)", "(1 3)(2 4)", "(1 4)(2 3)")}
kernel = lambda f, g, e: [a for a in g[0] if f(a) == e]  # noqa: E731
sign = lambda p: (-1) ** swaps(p)  # noqa: E731
moved = lambda x, a, n=0: told(then(back(of(x, n)), of(a, n), of(x, n)))  # noqa: E731

#: The answers, as in test_surface_lessons.
TRUE = {
    16: [yes(closed(clock(12), {0, 4, 8})), yes(closed(clock(12), {0, 3, 6})), yes(closed(dihedral(3), {d(3, k, 1) for k in range(3)})), yes(closed(TIMES, {1, -1})), yes(closed(units(15), {1, 4})),
         yes(closed(S3, {(1, 2, 3), (2, 1, 3), (3, 2, 1)})), min(map(len, subgroups(D4))), next(k for k in range(10) if closed(clock(10), {0, 2, 4, 6, k})),
         yes(all(a & b in subgroups(D4) for a in subgroups(D4) for b in subgroups(D4)))],
    17: [len(span(clock(12), 3)), len(span(clock(15), 10)), len(span(clock(12), 4, 6)), len(span(clock(30), 6, 9)), len(span(D4, d(4, 2), d(4, 0, 1))), len(span(dihedral(5), d(5, 1), d(5, 0, 1))),
         len(span(units(7), 2)), len(span(D4, d(4, 0, 1), d(4, 1, 1))), len(span(S3, of("(1 2 3)")))],
    18: [*(len(subgroups(clock(n))) for n in (12, 7, 16, 30)), next(k for k in range(1, 20) if len(span(clock(20), k)) == 4), max(next(h for h in subgroups(clock(18)) if len(h) == 3)),
         len(span(clock(24), 4) & span(clock(24), 6)), len(span(clock(24), 4, 6)), next(k for k in range(1, 99) if k % 4 == k % 6 == 0)],
    19: [count("S3"), count("Q8"), count("D5"), count("22"), count("222"), sum(len(h) == 2 for h in subgroups(D4)), sum(len(h) == 2 for h in subgroups(Q8)), len(RECT & OTHER), len(span(D4, d(4, 0, 1), d(4, 2, 1)))],
    20: [len(left(clock(12), span(clock(12), 4))), min(next(c for c in left(clock(12), span(clock(12), 4)) if 7 in c)), max((2 + h) % 15 for h in span(clock(15), 5)), len(next(iter(left(D4, {d(4, 0), d(4, 0, 1)})))),
         len(left(S4, A4[0])), yes(5 % 6 == 17 % 6), yes(5 % 5 == 17 % 5), *(told(next(p for p in c if p != (3, 2, 1))) for side in (left, right) for c in side(S3, SWAP) if (3, 2, 1) in c)],
    21: [yes(20 % 8 == 0), len(divisors(15)), 60 / 12, divisors(35)[1], max(set(divisors(6)) & set(divisors(35))), 3 * 8, math.lcm(4, 6), yes(math.factorial(5) % 7 == 0), next(k for k in divisors(24) if k > 12)],
    22: [len(divisors(9)), 40 % 12, 3 ** 100 % 7, 2 ** 50 % 11, 7 ** 42 % 20, orders(*clock(13)).count(13), 1, max(k for k in divisors(15) if 8 % k == 0), yes(10 % 4 == 0)],
    23: [orders(*A4).count(3), orders(*A4).count(2), sum(len(h) == 3 for h in subgroups(A4)), count("A4"), "Yes", "No", max(k for k in divisors(72) if math.log2(k).is_integer()), yes(6 in orders(*S4)),
         yes(any(len(h) == 6 for h in (span(S4, a, b) for a in S4[0] for b in S4[0])))],
    24: [moved("(1 2)", "(1 3)", 3), moved("(1 2 3)", "(1 2)", 3), moved("(1 4)", "(1 2 3)", 4), moved("(1 2)(3 4)", "(1 2 3 4)"), len({tuple(sorted(map(len, loops(p)))) for p in mixes(5)}),
         len(next(c for c in classes(S4) if (2, 1, 3, 4) in c)), 6, len(next(c for c in classes(clock(12)) if 5 in c)), yes((2, 1, 4, 3) in next(c for c in classes(S4) if (2, 3, 4, 1) in c))],
    25: [len(center(D4)), len(center(S3)), len(center(dihedral(6))), len(center(Q8)), len(beside(D4, d(4, 0, 1))), len(classes(Q8)), 20 / 4, yes(8 % 3 == 0), "No"],
    26: [yes(normal(dihedral(5), span(dihedral(5), d(5, 1)))), yes(normal(D4, {d(4, 0), d(4, 0, 1)})), yes(normal(D4, {d(4, 0), d(4, 2)})), yes(normal(swapped(5), even(5)[0])), yes(normal(S3, SWAP)), yes(normal(Q8, {ONE, MINUS})),
         *(sum(normal(g, h) for h in subgroups(g)) for g in (S3, D4, clock(12)))],
    27: [len(left(clock(12), span(clock(12), 3))), len(left(swapped(5), even(5)[0])), len(left(dihedral(6), {d(6, 0), d(6, 3)})), 1, (3 + 4) % 5, next(k for k in range(1, 9) if 2 * k % 12 in span(clock(12), 6)),
         yes(4 in orders(*quotient(clock(20), span(clock(20), 4)))), yes(4 in orders(*quotient(D4, center(D4)))), "Yes"],
    28: [yes(keeps(lambda x: 3 * x, NUMBERS, NUMBERS)), yes(keeps(lambda x: x + 1, NUMBERS, NUMBERS)), yes(keeps(lambda x: x * x, TIMES, TIMES)), yes(keeps(lambda x: x * x, NUMBERS, NUMBERS)), yes(keeps(abs, TIMES, TIMES)),
         yes(keeps(back, S3, S3)), 7 * 4, 3 ** 4 % 7, yes(6 % 4 == 0)],
    29: [len(kernel(lambda x: 3 * x % 12, clock(12), 0)), len(kernel(sign, S4, 1)), len(kernel(lambda x: x * x % 8, units(8), 1)), len(kernel(lambda x: 2 * x % 9, clock(9), 0)), len({3 * x % 12 for x in range(12)}),
         len({x * x % 8 for x in units(8)[0]}), sum(3 * x % 12 == 6 for x in range(12)), sum(3 * x % 12 == 7 for x in range(12)), yes(len({5 * x % 12 for x in range(12)}) == 12)],
    30: [24 / 4, 30 / 10, len({5 * x % 20 for x in range(20)}), sum(5 * x % 20 == 0 for x in range(20)), max(len(set(to.values())) for to in maps(clock(7), clock(5), 1)),
         *(yes(any(len(set(to.values())) == n for to in maps(S3, clock(n), (2, 3, 1), (2, 1, 3)))) for n in (2, 3)), yes(4 in orders(*quotient(clock(12), {0, 4, 8}))), r"$`\{-1, 1\}`$"],
    31: [*(len(maps(clock(m), clock(n), 1)) for m, n in ((12, 8), (5, 7), (6, 6))), *(renamed(clock(n), 1) for n in (8, 10, 7)), renamed(clocks(2, 2), (0, 1), (1, 0)),
         sum(len(set(to.values())) == 4 for to in maps(clock(12), clock(4), 1)), next(k for k in range(1, 9) if 5 ** k % 12 == 1)],
}


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    check_answers(path, TRUE[int(path.name[:2])])


def test_every_formula_is_true():
    done = 0
    for path in LESSONS:
        for found in re.finditer(rf"{BLOCK.pattern}|{INLINE.pattern}", body(path), flags=re.S | re.M):
            tex = found[1] or found[2]
            if "=" not in tex or re.search(r"[a-zA-Z*]|\d \d|\\\{", re.sub(r"\\(cdot|d?frac)", "", tex)):
                continue
            plain = [math.factorial(int(p.strip("! "))) if "!" in p else value(p) for p in tex.split("=")]
            assert all(math.isclose(a, b) for a, b in itertools.pairwise(plain)), f"{path.stem}: {tex}"
            done += 1
    assert done > 30


# --- the examples in the text --------------------------------------------------

def text(n: int) -> str:
    return LESSONS[n - 16].read_text(encoding="utf-8")


def test_how_the_moves_calculate():
    assert {d(4, a, b) for a in range(4) for b in (0, 1)} == set(polygon(4))
    for n in range(3, 8):
        assert after(flip(n), turn(n)) == d(n, n - 1, 1) and span(dihedral(n), turn(n), flip(n)) == set(polygon(n))
    assert after(d(4, 1, 1), d(4, 0, 1)) == d(4, 1) and seen_from(D4, d(4, 1), d(4, 0, 1)) == d(4, 2, 1)
    assert hamilton(I, J) == K and hamilton(J, I) == (0, 0, 0, -1) and hamilton(J, K) == I and hamilton(K, I) == J and hamilton(hamilton(I, J), K) == hamilton(I, I) == MINUS


def test_generators():
    assert span(clock(12), 8, 6) == set(range(0, 12, 2)) and span(clock(12), 3) == {0, 3, 6, 9}
    for n in (3, 4, 5):
        assert len(span(swapped(n), (2, 1, *range(3, n + 1)), turn(n))) == math.factorial(n) == len(span(swapped(n), *(of(f"({k} {k + 1})", n) for k in range(1, n))))
    for n in (12, 24, 30):
        assert sorted(map(len, subgroups(clock(n)))) == divisors(n)
        for a, b in itertools.product(divisors(n), repeat=2):
            assert span(clock(n), a % n) & span(clock(n), b % n) == span(clock(n), math.lcm(a, b) % n) and span(clock(n), a % n, b % n) == span(clock(n), math.gcd(a, b) % n)


def drawn(n: int) -> tuple[dict, list]:
    """The texts of a drawing and the lines between them."""
    nodes = {(float(x), float(y)): w for x, y, w in re.findall(r'^text \((.+?), (.+?)\) "(.+)"$', text(n), re.M)}
    lines = [tuple(map(float, m)) for m in re.findall(r"^segment \((.+?), (.+?)\) \((.+?), (.+?)\)$", text(n), re.M)]
    return nodes, [(nodes[a, round(b - .28, 2)], nodes[c, round(e + .28, 2)]) for a, b, c, e in lines]


def inside_of(sets: dict) -> set:
    """Which set is in which one, without steps that lead over another set."""
    return {(a, b) for a in sets for b in sets if sets[a] < sets[b] and not any(sets[a] < c < sets[b] for c in sets.values())}


def test_the_family_trees():
    nodes, lines = drawn(18)
    sets = {w: span(clock(12), 12 // int(re.match(r"\d+", w)[0]) % 12) for w in nodes.values()}
    assert set(sets.values()) == subgroups(clock(12)) and set(lines) == inside_of(sets) and len(lines) == 7
    for w, h in sets.items():
        if ": " in w and "even" not in w:
            assert set(map(int, re.findall(r"\d+", w.split(":")[1]))) == h
    nodes, lines = drawn(19)
    move = {"e": d(4, 0), "t": d(4, 1), "t²": d(4, 2), "t³": d(4, 3), "f": d(4, 0, 1), "tf": d(4, 1, 1), "t²f": d(4, 2, 1), "t³f": d(4, 3, 1)}
    sets = {w: frozenset(polygon(4) if w == "all 8" else [move[x] for x in w.split(", ")]) for w in nodes.values()}
    assert set(sets.values()) == subgroups(D4) and set(lines) == inside_of(sets) and len(sets) == 10
    assert (orders(*D4).count(2), orders(*D4).count(4), orders(*Q8).count(2), orders(*Q8).count(4)) == (5, 2, 1, 6)
    assert sorted(map(len, subgroups(Q8))) == [1, 2, 4, 4, 4, 8]


@pytest.mark.parametrize("name", ["S3", "D4", "Q8", "A4", "D5", "Z12"])
def test_the_theorems(name):
    g = {"S3": S3, "D4": D4, "Q8": Q8, "A4": A4, "D5": dihedral(5), "Z12": clock(12)}[name]
    size = len(g[0])
    assert all(size % n == 0 and rest(g, a, size) == one_of(g) for a, n in zip(g[0], orders(*g)))
    for h in subgroups(g):
        assert len(left(g, h)) * len(h) == size and sum(map(len, left(g, h))) == size
        assert normal(g, h) == all(c <= h or not c & h for c in classes(g))
        if normal(g, h):
            assert len(quotient(g, h)[0]) == size // len(h)
    for c in classes(g):
        assert len(c) == size // len(beside(g, min(c)))
    sizes = set(map(len, subgroups(g)))
    assert {p ** k for p in (2, 3, 5) for k in range(4) if size % p ** k == 0} <= sizes and (set(divisors(size)) == sizes) == (name != "A4")


def test_the_twelve_even_ones():
    squares = {after(p, p) for p in A4[0]}
    assert len(squares) == 9 and 6 not in map(len, subgroups(A4)) and after(of("(1 3 2)"), of("(1 3 2)")) == (2, 3, 1)


def test_seen_from_elsewhere():
    for x, a in itertools.product(mixes(4), repeat=2):
        assert {frozenset(zip(c, (*c[1:], c[0]))) for c in ([x[k - 1] for k in c] for c in loops(a))} == {frozenset(zip(c, (*c[1:], c[0]))) for c in loops(seen_from(S4, x, a))}
    rows = re.findall(r"^\| ([\d +]+) \| \$`(.+?)`\$ \| (\d+) \|$", text(24), re.M)
    kinds = {tuple(sorted(map(len, loops(next(iter(c)))))): len(c) for c in classes(S4)}
    assert {tuple(sorted(map(int, r[0].split(" + ")))): int(r[2]) for r in rows} == kinds and len(rows) == 5
    assert all(tuple(sorted(map(len, loops(of(r[1].replace("e", ""), 4))))) == tuple(sorted(map(int, r[0].split(" + ")))) for r in rows)
    assert classes(D4) == {frozenset({d(4, *x) for x in c}) for c in (((0, 0),), ((2, 0),), ((1, 0), (3, 0)), ((0, 1), (2, 1)), ((1, 1), (3, 1)))}
    assert sum(normal(S4, h) for h in {span(S4, a, b) for a in S4[0] for b in S4[0]}) == 4


def test_the_quotients():
    half = {d(4, 0), d(4, 2)}
    assert sorted(orders(*quotient(D4, half))) == [1, 2, 2, 2] and sorted(orders(*quotient(S4, DOUBLE))) == [1, 2, 2, 2, 3, 3]
    v = frozenset({(1, 2, 3, 4), (2, 1, 4, 3)})
    assert normal((list(DOUBLE), after), v) and normal(S4, DOUBLE) and not normal(S4, v)
    # The table names a coset by one of its members.
    name = {"N": d(4, 0), "tN": d(4, 1), "fN": d(4, 0, 1), "tfN": d(4, 1, 1)}
    rows = [re.findall(r"\$`(\w+)`\$", r) for r in re.findall(r"^\| \$`\w*N`\$ .*$", text(27), re.M)]
    box = lambda a: frozenset(after(a, h) for h in half)  # noqa: E731
    head = list(name)
    assert [r[0] for r in rows] == head and all(box(after(name[r[0]], name[c])) == box(name[x]) for r in rows for c, x in zip(head, r[1:], strict=True))


def test_the_maps():
    rows = {k: list(map(int, re.findall(r"\d+", v))) for n in (29, 31) for k, v in re.findall(r"^\| \$`(\dx)`\$ \|(.+)\|$", text(n), re.M)}
    assert rows == {"3x": [3 * x % 12 for x in range(12)], "5x": [5 * x % 12 for x in range(12)]}
    assert sorted(to[1] for to in maps(clock(12), clock(8), 1)) == [0, 2, 4, 6]
    for m, n in itertools.product(range(2, 13), repeat=2):
        assert len(maps(clock(m), clock(n), 1)) == math.gcd(m, n)
    for n in range(2, 13):
        assert renamed(clock(n), 1) == len(units(n)[0])
    assert renamed(D4, d(4, 1), d(4, 0, 1)) == 8 and len({tuple(seen_from(D4, x, a) for a in D4[0]) for x in D4[0]}) == 4
    assert {len(set(to.values())) for to in maps(clock(8), clock(15), 1)} == {1}
