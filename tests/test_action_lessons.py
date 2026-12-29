"""The lessons about groups at work are right: every practice answer and every example is worked out again.

Nothing here uses SparkQuill's math. Patterns are counted by writing all of them down, solids are made of points in space, and the cube
is a set of stickers that are turned with their places.
"""
import itertools
import math
import re
from collections import Counter
from functools import cache

import pytest

from .test_inside_lessons import after, classes, dihedral, divisors, even, flip, swapped, turn
from .test_math_lessons import ABSTRACT, BLOCK, INLINE
from .test_surface_lessons import body, check_answers
from .test_symmetry_lessons import back, clocks, loops, mixes, of, order, orders, polygon, swaps, then, told, yes
from .texmath import value

LESSONS = [p for p in ABSTRACT if 32 <= int(p.name[:2]) <= 47]


# --- groups of moves ----------------------------------------------------------

def made(*moves) -> set:
    """Every move that some moves make."""
    start = tuple(range(1, len(moves[0]) + 1))
    seen, new = {start}, {start}
    while new:
        new = {then(p, g) for p in new for g in moves} - seen
        seen |= new
    return seen


def orbits(group, things, act) -> set:
    return {frozenset(act(g, x) for g in group) for x in things}


def places(group, n: int) -> set:
    return orbits(group, range(1, n + 1), lambda g, x: g[x - 1])


def paint(g, coloring) -> tuple:
    """The colors after a move: the color of the place i goes to the place of g."""
    out = [0] * len(coloring)
    for i, c in enumerate(coloring):
        out[g[i] - 1] = c
    return tuple(out)


@cache
def patterns(group: frozenset, colors: int) -> set:
    n = len(next(iter(group)))
    return orbits(group, itertools.product(range(colors), repeat=n), paint)


def turns(n: int) -> frozenset:
    return frozenset(made(turn(n)))


def moves(n: int) -> frozenset:
    return frozenset(polygon(n))


def with_black(group, k: int) -> int:
    return sum(sum(next(iter(o))) == k for o in patterns(group, 2))


# --- solids -------------------------------------------------------------------

GOLD = (1 + math.sqrt(5)) / 2
SIGNS = (1, -1)
CORNERS = {
    4: [(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)],
    6: list(itertools.product(SIGNS, repeat=3)),
    8: [tuple(s * (i == j) for j in range(3)) for i in range(3) for s in SIGNS],
    20: [tuple((0, a, b * GOLD)[(j + k) % 3] for j in range(3)) for k in range(3) for a in SIGNS for b in SIGNS],
    12: [*itertools.product(SIGNS, repeat=3), *(tuple((0, a / GOLD, b * GOLD)[(j + k) % 3] for j in range(3)) for k in range(3) for a in SIGNS for b in SIGNS)],
}


def dot(a, b) -> float:
    return sum(x * y for x, y in zip(a, b))


def det(a, b, c) -> float:
    return a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])


@cache
def solid(faces: int) -> tuple:
    """The corners, the edges and the faces of a solid, and its turns as permutations of the corners.

    A turn is known once it's known where three corners go. It keeps all distances, and it isn't a mirror.
    """
    ps = CORNERS[faces]
    n = range(len(ps))
    near = lambda x, y: abs(x - y) < 1e-9  # noqa: E731
    side = min(math.dist(ps[0], p) for p in ps[1:])
    edges = [frozenset(e) for e in itertools.combinations(n, 2) if near(math.dist(ps[e[0]], ps[e[1]]), side)]
    planes = set()
    for a, b, c in itertools.combinations(n, 3):
        u, v = ([x - y for x, y in zip(ps[k], ps[a])] for k in (b, c))
        out = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        far = [dot(out, p) - dot(out, ps[a]) for p in ps]
        if all(x < 1e-9 for x in far) or all(x > -1e-9 for x in far):
            planes.add(frozenset(k for k in n if abs(far[k]) < 1e-9))
    a, b, c = next(t for t in itertools.combinations(n, 3) if abs(det(*(ps[k] for k in t))) > 1e-9)
    found = []
    for x, y, z in itertools.permutations(n, 3):
        if not (near(dot(ps[x], ps[y]), dot(ps[a], ps[b])) and near(dot(ps[y], ps[z]), dot(ps[b], ps[c])) and near(dot(ps[x], ps[z]), dot(ps[a], ps[c])) and near(det(ps[x], ps[y], ps[z]), det(ps[a], ps[b], ps[c]))):
            continue
        to = [next((q for q in n if all(near(dot(ps[q], ps[i]), dot(ps[p], ps[j])) for i, j in ((x, a), (y, b), (z, c)))), None) for p in n]
        if None not in to:
            found.append(tuple(to))
    return edges, sorted(planes, key=sorted), found


def on(faces: int, what: str) -> frozenset:
    """The turns of a solid as permutations of its faces, edges, corners or long diagonals."""
    edges, planes, found = solid(faces)
    far = {k: min(range(len(CORNERS[faces])), key=lambda q: dot(CORNERS[faces][q], CORNERS[faces][k])) for k in range(len(CORNERS[faces]))}
    things = {"faces": planes, "edges": edges, "corners": [frozenset({k}) for k in range(len(CORNERS[faces]))], "diagonals": list({frozenset({k, q}) for k, q in far.items()})}[what]
    return frozenset(tuple(things.index(frozenset(t[k] for k in x)) + 1 for x in things) for t in found)


def cycles(p) -> int:
    """All loops, the ones with a single member, too."""
    return len(loops(p))


# --- the cube -----------------------------------------------------------------

#: Each face: which coordinate, on which side, and the quarter turn of the other two, seen from outside.
AXES = {"R": (0, 1), "L": (0, -1), "U": (1, 1), "D": (1, -1), "F": (2, 1), "B": (2, -1)}
STICKERS = [(at, k, at[k]) for at in itertools.product((-1, 0, 1), repeat=3) if sum(map(abs, at)) > 1 for k in range(3) if at[k]]


def spin(v, axis: int, side: int) -> tuple:
    """A quarter turn like a clock around x, y or z, seen from its plus side, or the other way."""
    i, j = (axis + 1) % 3, (axis + 2) % 3
    out = list(v)
    out[i], out[j] = side * v[j], -side * v[i]
    return tuple(out)


@cache
def face(name: str) -> tuple:
    axis, side = AXES[name]
    to = []
    for at, k, s in STICKERS:
        if at[axis] == side:
            normal = spin(tuple(s * (i == k) for i in range(3)), axis, side)
            at, k = spin(at, axis, side), next(i for i in range(3) if normal[i])
            s = normal[k]
        to.append(STICKERS.index((at, k, s)) + 1)
    return tuple(to)


STILL = tuple(range(1, 49))


@cache
def turned(text: str) -> tuple:
    """A series of turns, from left to right."""
    p = STILL
    for w in text.split():
        for _ in range({"'": 3, "²": 2, "2": 2}.get(w[1:], 1)):
            p = then(p, face(w[0]))
    return p


def pieces(p) -> tuple[int, int]:
    """How many corners and how many edges a series touches."""
    hit = {STICKERS[i][0] for i, k in enumerate(p) if k != i + 1}
    return sum(0 not in at for at in hit), sum(0 in at for at in hit)


def rounds(p) -> Counter:
    """The loops of the pieces: corner or edge, how long, and after how many rounds everything on them is home."""
    where = {at: [i for i, s in enumerate(STICKERS) if s[0] == at] for at, _, _ in STICKERS}
    out, seen = Counter(), set()
    for at, own in where.items():
        if at in seen:
            continue
        way, i = [], own[0]
        while STICKERS[i][0] not in way:
            way.append(STICKERS[i][0])
            i = p[i] - 1
        seen |= set(way)
        n, j = 1, p[own[0]] - 1
        while j != own[0]:
            n, j = n + 1, p[j] - 1
        out[("corner" if len(own) == 3 else "edge", len(way), n)] += 1
    return out


# --- ribbons ------------------------------------------------------------------

#: What a mirror across, a mirror along and a half turn make of a letter.
LETTERS = {"F": "123", "L": "456", "p": "qbd", "q": "pdb", "b": "dpq", "d": "bqp", "V": "V78", "A": "A90", "S": "!!S", "N": "??N", "E": "#E#", "C": "%C%", "H": "HHH", "X": "XXX", "T": "T&*"}


def ribbon(text: str) -> tuple:
    """Whether the ribbon has a mirror across, a mirror along, a half turn and a glide."""
    row = text.split()
    n = len(row)
    same = lambda new: any(all(new[i] == row[(i + k) % n] for i in range(n)) for k in range(n))  # noqa: E731
    across, along, half = ([LETTERS[c][k] for c in row] for k in range(3))
    return same(across[::-1]), along == row, same(half[::-1]), same(along)


KINDS = {(False,) * 4: 1, (False, False, False, True): 2, (True, False, False, False): 3, (False, False, True, False): 4, (True, False, True, True): 5, (False, True, False, True): 6, (True,) * 4: 7}


def rings(*moves) -> list[int]:
    """How many positions are 0, 1, 2 ... moves away."""
    start = tuple(range(1, len(moves[0]) + 1))
    seen, new, out = {start}, {start}, []
    while new:
        out.append(len(new))
        new = {then(p, g) for p in new for m in moves for g in (m, back(m))} - seen
        seen |= new
    return out


def dial(*steps) -> int:
    far = {0: 0}
    todo = [0]
    for x in todo:
        for s in steps:
            for y in ((x + s) % 12, (x - s) % 12):
                if y not in far:
                    far[y] = far[x] + 1
                    todo.append(y)
    return max(far.values())


def commutator(a: str, b: str, n: int) -> tuple:
    p, q = of(a, n), of(b, n)
    return after(after(p, q), after(back(p), back(q)))


SIDES = {k: frozenset({k, k % 4 + 1}) for k in (1, 2, 3, 4)}
DIAGONALS = [frozenset({1, 3}), frozenset({2, 4})]
moved_set = lambda g, x: frozenset(g[k - 1] for k in x)  # noqa: E731
S4 = mixes(4)
turnable = lambda angle: angle >= 60 and (abs(1 - 2 * math.cos(math.radians(angle))) > 1 - 1e-9 or angle == 60)  # noqa: E731
law = lambda corners, edges, twists, flips: yes((swaps(corners) + swaps(edges)) % 2 == 0 and twists % 3 == 0 and flips % 2 == 0)  # noqa: E731
C, E = tuple(range(1, 9)), tuple(range(1, 13))
three, four, two = (2, 3, 1), (2, 3, 4, 1), (2, 1)
CUBE_FACES, STRIPES = on(6, "faces"), (3, 2, 1)

#: The answers, as in test_surface_lessons.
TRUE = {
    32: [sum(all(moved_set(g, x) == x for x in DIAGONALS) for g in polygon(4)), len(S4), len(loops(tuple((k + 2) % 6 + 1 for k in range(6)))), len(loops(tuple((k + 1) % 6 + 1 for k in range(6)))), 0,
         *(yes(all((f(a) + f(b)) % 4 == f((a + b) % 4) % 4 for a in range(4) for b in range(4)) and f(0) % 4 == 0) for f in (lambda k: k, lambda k: 2 * k, lambda k: 0, lambda k: k + 1))],
    33: [len(places(made(of("(1 2)", 5), of("(2 3)", 5)), 5)), len(places(made(of("(1 2 3)(4 5)", 6)), 6)), len(places(made(of("(1 3 5)"), of("(2 4)", 5)), 5)),
         len(orbits(polygon(4), [*SIDES.values(), *DIAGONALS], moved_set)), len(places(made(tuple((k + 2) % 6 + 1 for k in range(6))), 6)), len(classes(swapped(3))), 8 * 3, len(next(o for o in places(made(of("(1 2)(3 4)"), of("(1 3)(2 4)")), 4) if 1 in o)),
         len(orbits(mixes(3), mixes(3), after))],
    34: [60 / 12, 5 * 6, sum(g[0] == 1 for g in polygon(9)), sum(p[:2] == (1, 2) for p in mixes(5)), len(solid(12)[2]), sum(g[0] == 1 for g in on(12, "faces")), yes(21 % 6 == 0),
         sum(g[0] == 1 for g in on(6, "diagonals")), sum(k for k in divisors(7) if 1 < k <= 5)],
    35: [sum(order(g) == 2 for g in on(6, "corners")), sum(order(g) == 3 for g in on(6, "corners")), sum(order(g) == 3 for g in on(4, "corners")), len(solid(20)[2]), sum(g[0] == 1 for g in on(20, "edges")),
         len(orbits(on(4, "faces"), mixes(4), paint)), math.factorial(8) / len(solid(8)[2]), math.factorial(6) / len(turns(6)), len(next(iter(places(CUBE_FACES, 6))))],
    36: [3, 2 ** 3, 2 ** 4, 5 ** 4, len(patterns(turns(3), 2)), len(patterns(moves(3), 3)), len(patterns(turns(4), 3)), len(patterns(frozenset(made(flip(3))), 2)), len(patterns(frozenset(made(flip(4))), 3))],
    37: [*(len(patterns(turns(n), k)) for n, k in ((3, 2), (5, 2), (4, 2), (8, 2), (7, 3))), *(len(patterns(moves(n), k)) for n, k in ((5, 2), (4, 3), (7, 2))),
         next(n for n in range(3, 9) if len(patterns(turns(n), 2)) > len(patterns(moves(n), 2)))],
    38: [len(patterns(CUBE_FACES, 1)), 3 ** next(cycles(g) for g in CUBE_FACES if order(g) == 4), 4 ** next(cycles(g) for g in CUBE_FACES if order(g) == 3), len(patterns(CUBE_FACES, 4)), len(patterns(on(4, "faces"), 2)), len(patterns(on(4, "faces"), 3)),
         next(cycles(g) for g in on(6, "edges") if order(g) == 2 and sum(k == i for i, k in enumerate(g, 1)) == 2), sum(sorted(next(iter(o))) == [0, 0, 0, 0, 1, 2] for o in patterns(CUBE_FACES, 3)), len(patterns(CUBE_FACES, 2)) - 2],
    39: [with_black(moves(4), 2), with_black(moves(4), 1), with_black(moves(6), 2), with_black(moves(6), 4), with_black(CUBE_FACES, 3), with_black(CUBE_FACES, 5),
         *(sum(sum(c) == k and paint(g, c) == c for c in itertools.product((0, 1), repeat=6)) for g, k in ((of("(1 2)(3 4)", 6), 3), (of("(1 2)(3 4)(5 6)"), 4))), with_black(moves(5), 3)],
    40: [23 % 5, 100 % 7, 12 % 3, sum((a + b + c) % 7 == 0 for a, b, c in itertools.product(range(7), repeat=3)), sum(3 * a % 7 == 0 for a in range(7)), 10 ** 4, *(sum(k % order(p) == 0 for p in S4) for k in (2, 3)), sum(30 % p == 0 for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29))],
    41: [KINDS[ribbon(t)] for t in ("L " * 6, "A " * 6, "C " * 6, "N " * 6, "X " * 6, "q d q d q d", "T " * 6, "b d p q b d p q")] + [sum(k[2] for k in KINDS)],
    42: [*(yes(turnable(a)) for a in (90, 45, 120, 36, 60)), 360 / 60, 90, math.gcd(60, 90), 3 + 3 + 2],
    43: [len(made(of("(1 2)", 3), of("(2 3)"))), rings(of("(1 2)", 3), of("(2 3)"))[1], len(rings(of("(1 2)", 3), of("(2 3)"))) - 1, dial(1), dial(1, 3), len(made(of("(1 2 3)", 4), of("(2 3 4)"))), 4 ** 5,
         next(n for n in range(99) if sum(2 ** k for k in range(n + 1)) >= 1000), 3],
    44: [6 * 9, sum(pieces(turned("R"))), order(turned("R²")), order(turned("R L")), "U' R'", 3, 9, math.lcm(10, 2), 2],
    45: [law(of("(1 2 3)", 8), E, 0, 0), law(C, E, 1, 0), law(C, E, 1 + 2, 0), law(C, E, 0, 3), law(of("(1 2 3 4)", 8), E, 0, 0), law(of("(1 2)", 8), of("(1 2)", 12), 0, 0), swaps(of("(1 2 3 4)")), math.factorial(7) * 3 ** 6, 24 / 12],
    46: [*(f"$`{told(commutator(a, b, n))}`$".replace(" ", r"\;") for a, b, n in (("(1 2)", "(2 3)", 3), ("(1 2)", "(1 3)", 3), ("(1 2 3)", "(3 4)", 4))), sum(k != i for i, k in enumerate(commutator("(1 2 3)", "(4 5)", 5), 1)), 1,
         sum(k != i for i, k in enumerate(commutator("(1 2 3 4 5 6 7 8)", "(8 9 10 11 12 13 14 15)", 15), 1)), yes(swaps(commutator("(1 2)", "(2 3)", 3)) % 2 == 1), 3, yes(turned("R L") == turned("L R"))],
    47: [24 * 21 * 6, 24 + 21 + 6, len({p[2] for p in mixes(5) if p[:2] == (1, 2)}), sum(p[:3] == (1, 2, 3) for p in mixes(6)), len({p[2] for p in even(5)[0] if p[:2] == (1, 2)}), 0, 29400, "No", 20],
}


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    check_answers(path, TRUE[int(path.name[:2])])


def test_every_formula_is_true():
    done = 0
    for path in LESSONS:
        for found in re.finditer(rf"{BLOCK.pattern}|{INLINE.pattern}", body(path), flags=re.S | re.M):
            tex = re.sub(r"\\binom\{6\}\{3\}", "20", found[1] or found[2])
            if not re.search(r"=|approx", tex) or re.search(r"[a-zA-Z*|]|\d \d|\\\{|\\;|supset", re.sub(r"\\(cdot|d?frac|approx|dots)", "", tex)):
                continue
            if "dots" in tex:
                continue
            tex = re.sub(r"(\d+)!", lambda m: str(math.factorial(int(m[1]))), tex)
            plain = [value(p) for p in re.split(r"=|\\approx", tex)]
            assert all(math.isclose(a, b, rel_tol=2e-2 if "approx" in tex else 1e-9) for a, b in itertools.pairwise(plain)), f"{path.stem}: {tex}"
            done += 1
    assert done > 60


# --- the examples in the text --------------------------------------------------

def text(n: int) -> str:
    return LESSONS[n - 32].read_text(encoding="utf-8")


def rows(n: int, after: str) -> list[list[str]]:
    """The rows of the table behind a sentence."""
    part = text(n).split(after)[1]
    table = re.search(r"(?:^\|.*\n)+", part, re.M)[0].strip().split("\n")
    return [[c.strip() for c in r.strip("|").split(" | ")] for r in table[2:]]


def number(cell: str) -> float:
    return value(re.search(r"\$`(.+?)`\$", cell)[1]) if "$" in cell else float(re.search(r"[\d.]+", cell)[0])


def test_the_orbits_and_what_stays():
    for g, x in ((polygon(4), 1), (polygon(6), 2), (mixes(4), 3), (on(6, "corners"), 1), (on(6, "edges"), 5), (on(6, "faces"), 2)):
        assert len({p[x - 1] for p in g}) * sum(p[x - 1] == x for p in g) == len(g)
    all_six = [face(f) for f in AXES]
    assert sorted(map(len, _spread(all_six))) == [24, 24]
    two_faces = Counter(map(len, _spread([face("R"), face("U")])))
    assert two_faces == {18: 1, 7: 2, 1: 16}
    # A corner that stays, while its neighbor goes to 3: no move of the square does that.
    assert not any(g[0] == 1 and g[1] == 3 for g in polygon(4))


def _spread(gens) -> set:
    out = set()
    for start in range(1, len(gens[0]) + 1):
        seen, new = {start}, {start}
        while new:
            new = {g[x - 1] for x in new for g in gens} - seen
            seen |= new
        out.add(frozenset(seen))
    return out


def test_the_solids():
    for name, many, around, size in rows(35, "## Five solids"):
        faces = int(many.split()[0])
        edges, planes, found = solid(faces)
        assert len(planes) == faces and len(found) == int(size) == faces * int(around) and len(on(faces, "faces")) == int(size)
        assert {len(p) for p in planes} == {{"triangles": 3, "squares": 4, "pentagons": 5}[many.split()[1]]}, name
    assert on(6, "diagonals") == frozenset(mixes(4)) and Counter(map(order, on(6, "corners"))) == {1: 1, 2: 9, 3: 8, 4: 6}
    assert Counter(map(order, solid_group(4))) == Counter(orders(*even(4)))
    for faces in (12, 20):
        assert Counter(map(order, solid_group(faces))) == Counter(orders(*even(5)))
    # Dice with opposite sides that add up to 7.
    planes = solid(6)[1]
    opposite = {i: next(j for j, q in enumerate(planes) if not p & q) for i, p in enumerate(planes)}
    dice = orbits(CUBE_FACES, mixes(6), paint)
    assert len(dice) == 30 and sum(all(d[i] + d[opposite[i]] == 7 for i in range(6)) for d in (next(iter(o)) for o in dice)) == 2


def solid_group(faces: int) -> list:
    return [tuple(k + 1 for k in t) for t in solid(faces)[2]]


def test_the_patterns():
    square = patterns(turns(4), 2)
    assert sorted(map(len, square)) == [1, 1, 2, 4, 4, 4] and re.search(r'text \(0.8, -0.8\) "1"', text(36))
    assert re.findall(r'text \([\d.]+, -0.8\) "(\d)"', text(36)) == ["1", "4", "4", "2", "4", "1"]
    for what, many, count, keeps in rows(36, "the eight moves have these loops:"):
        assert Counter(map(cycles, polygon(4)))[int(count)] == int(many), what
        assert keeps == {4: "$`k^4`$", 3: "$`k^3`$", 2: "$`k^2`$", 1: "$`k`$"}[int(count)]
    for k in (1, 2, 3, 4):
        assert len(patterns(moves(4), k)) == (k ** 4 + 2 * k ** 3 + 3 * k ** 2 + 2 * k) / 8
        assert len(patterns(CUBE_FACES, k)) == (k ** 6 + 3 * k ** 4 + 12 * k ** 3 + 8 * k ** 2) / 24
    assert len(patterns(on(6, "corners"), 2)) == 23 == len(patterns(on(8, "faces"), 2))
    assert Counter(map(cycles, on(6, "corners"))) == {8: 1, 4: 17, 2: 6}
    assert [with_black(CUBE_FACES, k) for k in range(7)] == [1, 1, 2, 2, 2, 1, 1] and [with_black(moves(4), k) for k in range(5)] == [1, 1, 2, 1, 1]
    kinds = Counter((order(g), sum(k == i for i, k in enumerate(g, 1)), cycles(g)) for g in CUBE_FACES)
    assert kinds == {(1, 6, 6): 1, (4, 2, 3): 6, (2, 2, 4): 3, (3, 0, 2): 8, (2, 0, 3): 6}


def test_the_necklaces():
    for n, k in itertools.product(range(3, 8), (1, 2, 3)):
        phi = lambda d: sum(math.gcd(a, d) == 1 for a in range(1, d + 1))  # noqa: E731
        assert len(patterns(turns(n), k)) == sum(phi(d) * k ** (n // d) for d in divisors(n)) / n
    assert len(patterns(turns(6), 2)) == 14 and len(patterns(moves(6), 2)) == 13 and len(patterns(turns(4), 3)) == 24
    for d, count, _ in rows(37, "all of the same length."):
        assert {math.gcd(int(k), 6) or 6 for k in re.findall(r"\d", d)} == {int(count)}
    keeps = {g: sum(sum(c) == 3 and paint(g, c) == c for c in itertools.product((0, 1), repeat=6)) for g in polygon(6)}
    assert sorted(keeps.values()) == sorted([20, 0, 0, 2, 2, 0, 4, 4, 4, 0, 0, 0]) and with_black(moves(6), 3) == 3 and with_black(moves(6), 2) == 3


def test_the_rows_that_make_nothing():
    for g, p, stay in ((mixes(3), 3, 3), (mixes(3), 2, 4), (S4, 3, 9), (S4, 2, 10)):
        found = [r for r in itertools.product(g, repeat=p) if then(*r) == tuple(range(1, len(g[0]) + 1))]
        assert len(found) == len(g) ** (p - 1) and sum(len(set(r)) == 1 for r in found) == stay and stay % p == 0
        assert all((*r[1:], r[0]) in set(found) for r in found[:200])


def test_ribbons_and_walls():
    for kind, sample, *has in rows(41, "seven are left:"):
        assert ribbon(sample.strip("`")) == tuple(h == "yes" for h in has) and KINDS[ribbon(sample.strip("`"))] == int(kind)
    # The closed sets of answers: a glide, a half turn and a mirror across make each other, and so do the two mirrors and the half turn.
    closed = [k for k in itertools.product((False, True), repeat=4) if (not k[1] or k[3]) and sum((k[0], k[2], k[3])) != 2]
    assert set(closed) == set(KINDS)
    for angle, far, fits in rows(42, "the new distance is"):
        assert abs(abs(1 - 2 * math.cos(math.radians(float(angle.rstrip("°"))))) - number(far)) < 5e-3 and fits.startswith("yes") == turnable(float(angle.rstrip("°")))
    assert [n for n in range(3, 40) if turnable(360 / n)] == [3, 4, 6]
    assert sum(int(r[1]) for r in rows(42, "Sorted by their smallest turn:")) == 17


def test_the_puzzles():
    tiny = rings(of("(1 2)", 4), of("(1 2 3 4)"))
    assert re.search(r"^\| Positions \|(.+)\|$", text(43), re.M)[1].split(" | ") == [f"{' ' * (i == 0)}{n}{' ' * (i == 6)}" for i, n in enumerate(tiny)]
    assert rings(of("(1 2)", 3), of("(2 3)")) == [1, 2, 2, 1]
    size = math.factorial(8) * 3 ** 7 * math.factorial(12) * 2 ** 11 // 2
    up_to = lambda n: 1 + sum(18 * 15 ** k for k in range(n))  # noqa: E731
    assert abs(up_to(16) / 8.4e18 - 1) < 0.01 and up_to(16) < size == 43252003274489856000 <= up_to(17)
    assert size / 1e6 / (365.25 * 86400) > 1e6 and 2048 * 1082565 * 29400 * 663552 == size


def test_the_cube():
    assert order(turned("R U")) == 105 and rounds(turned("R U")) == {("edge", 7, 7): 1, ("corner", 5, 15): 1, ("corner", 1, 3): 1, ("edge", 1, 1): 5, ("corner", 1, 1): 2}
    long = turned("R U² D' B D'")
    assert order(long) == 1260 and set(rounds(long)) >= {("edge", 7, 14), ("edge", 2, 4), ("corner", 5, 15), ("corner", 3, 9)}
    assert order(turned("R U R' U'")) == 6 and turned("R R'") == STILL
    assert pieces(turned("R U R' D R U' R' D'")) == (3, 0) and order(turned("R U R' D R U' R' D'")) == 3
    assert pieces(turned("R U R' U' R' F R² U' R' U' R U R' F'")) == (2, 2) and order(turned("R U R' U' R' F R² U' R' U' R U R' F'")) == 2
    # R U R' and D share one corner, and nothing else.
    both = [STICKERS[i][0] for i in range(48) if turned("R U R'")[i] != i + 1 and turned("D")[i] != i + 1]
    assert len(set(both)) == 1 and 0 not in both[0]
    for name in AXES:
        assert pieces(face(name)) == (4, 4) and order(face(name)) == 4


def test_the_laws_of_the_cube():
    """Each turn twists the corners by 0 or 6 thirds and flips 0 or 4 edges, if up and down count as the right side."""
    for name in AXES:
        twist = flips = 0
        for i, (at, k, s) in enumerate(STICKERS):
            to, axis, _ = STICKERS[face(name)[i] - 1]
            if 0 not in at and k == 1:      # the sticker of a corner that looks up or down
                around = [1, 0, 2] if to[0] * to[1] * to[2] > 0 else [1, 2, 0]
                twist += around.index(axis)
            elif 0 in at and k == (1 if at[1] else 2):      # an edge: up or down, or else front or back
                flips += axis != (1 if to[1] else 2)
        assert twist == (0 if name in "UD" else 6) and flips in (0, 4), (name, twist, flips)


def test_the_commutators():
    assert told(commutator("(1 2 3)", "(3 4 5)", 5)) == "(1 4 3)"
    for a, b in itertools.product(S4, repeat=2):
        p = after(after(a, b), after(back(a), back(b)))
        assert swaps(p) % 2 == 0
        if sum(x != i and y != i for i, (x, y) in enumerate(zip(a, b), 1)) == 1:
            assert sorted(map(len, loops(p)))[-1:] == [3] and sum(k != i for i, k in enumerate(p, 1)) == 3
        assert (p == (1, 2, 3, 4)) == (after(a, b) == after(b, a))


def test_the_checks_can_fail():
    path = next(p for p in LESSONS if p.name.startswith("37"))
    with pytest.raises(AssertionError):
        check_answers(path, [0] * 9)
    assert clocks(2)[0] and dihedral(3)[0]
