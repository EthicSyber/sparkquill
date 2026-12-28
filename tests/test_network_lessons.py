"""The lessons about graphs and networks are right: every drawing, every table and every answer is worked out again.

Everything is found by trying all the cases, with small networks. Nothing here uses the network tools of SparkQuill, so a mistake in a
tool can't hide a mistake in a lesson.
"""
import itertools
import math
import re
from fractions import Fraction
from functools import cache
from urllib.parse import unquote

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.mathkit import run

from .test_counting_lessons import number, numbers
from .test_logic_lessons import tables
from .test_math_lessons import ANSWERS, DISCRETE_MATH, INLINE, ITEM
from .test_span_lessons import before_practice, formulas

UNIT = range(48, 64)
LESSONS = {int(p.name[:2]): p for p in DISCRETE_MATH if int(p.name[:2]) in UNIT}


def text_of(lesson: int) -> str:
    return before_practice(LESSONS[lesson])


def whole_text(lesson: int) -> str:
    return LESSONS[lesson].read_text(encoding="utf-8")


# --- networks by brute force ---------------------------------------------------------

class Network:
    """Dots and lines, and every question answered by trying everything."""

    def __init__(self, dots, lines, one_way: bool = False) -> None:
        self.dots = [*dots]
        self.size = {(a, b): (w[0] if w else 1) for a, b, *w in lines}
        self.both = self.size if one_way else {**self.size, **{(b, a): w for (a, b), w in self.size.items()}}

    def near(self, dot) -> set:
        return {b for a, b in self.both if a == dot}

    def degrees(self) -> list[int]:
        return [len(self.near(d)) for d in self.dots]

    def parts(self, lines=None) -> int:
        part = {d: d for d in self.dots}
        for a, b in self.size if lines is None else lines:
            part = {d: part[a] if p == part[b] else p for d, p in part.items()}
        return len(set(part.values()))

    def bridges(self) -> set:
        return {out for out in self.size if self.parts([line for line in self.size if line != out]) > self.parts()}

    def walks(self, a, b, steps: int) -> int:
        return sum(self.is_walk((a, *mid, b)) for mid in itertools.product(self.dots, repeat=steps - 1))

    def is_walk(self, row) -> bool:
        return all(pair in self.both for pair in itertools.pairwise(row))

    def length(self, row) -> int:
        return sum(self.both[pair] for pair in itertools.pairwise(row))

    def paths(self, a, b, seen=()):
        if a == b:
            yield (*seen, b)
        elif a not in seen:
            for d in sorted(self.near(a)):
                yield from self.paths(d, b, (*seen, a))

    def far(self, a, b) -> int:
        return min(len(p) for p in self.paths(a, b)) - 1

    def shortest(self, a, b) -> int:
        return min(map(self.length, self.paths(a, b)))

    def widest(self) -> int:
        return max(self.far(a, b) for a, b in itertools.combinations(self.dots, 2))

    def strokes(self) -> set:
        """The start and the end of every walk that uses each line exactly once."""
        def go(at, left):
            return {at} if not left else {end for line in left if at in line for end in go(line[1] if line[0] == at else line[0], left - {line})}
        return {(d, end) for d in self.dots for end in go(d, frozenset(self.size))}

    def rounds(self) -> list[tuple]:
        first, *others = self.dots
        found = ((first, *p, first) for p in itertools.permutations(others) if str(p) <= str(p[::-1]))
        return [row for row in found if self.is_walk(row)]

    def trees(self) -> list[tuple]:
        return [some for some in itertools.combinations(self.size, len(self.dots) - 1) if self.parts(some) == 1]

    def cheapest(self) -> int:
        return min(sum(self.size[line] for line in some) for some in self.trees())

    def colorings(self, k: int) -> int:
        found = 0
        for row in itertools.product(range(k), repeat=len(self.dots)):
            given = dict(zip(self.dots, row))
            found += all(given[a] != given[b] for a, b in self.size)
        return found

    def chi(self) -> int:
        return next(k for k in range(1, len(self.dots) + 1) if self.colorings(k))

    def most_pairs(self) -> int:
        fits = (k for k in range(len(self.dots) // 2, -1, -1) if self.matchings(k))
        return next(fits)

    def matchings(self, k: int) -> int:
        return sum(len({d for line in some for d in line}) == 2 * k for some in itertools.combinations(self.size, k))

    def cut(self, group) -> int:
        return sum(w for (a, b), w in self.size.items() if a in group and b not in group)

    def smallest_cut(self, start, end) -> int:
        others = [d for d in self.dots if d not in (start, end)]
        return min(self.cut({start, *some}) for k in range(len(others) + 1) for some in itertools.combinations(others, k))

    def same_as(self, other: "Network") -> list[dict]:
        """Every way to pair the dots so that all the lines fit."""
        names = ({**dict(zip(self.dots, row))} for row in itertools.permutations(other.dots) if len(self.dots) == len(other.dots))
        return [f for f in names if len(self.size) == len(other.size) and all((f[a], f[b]) in other.both for a, b in self.size)]


def net(text: str, one_way: bool = False) -> Network:
    """A network from lines such as (a, b) or (a, b, 7)."""
    found = [(a, b, int(w)) if w else (a, b) for a, b, w in re.findall(r"\((\w), (\w)(?:, (\d+))?\)", text)]
    return Network(sorted({d for a, b, *_ in found for d in (a, b)}), found, one_way)


def path(n: int) -> Network:
    return Network(range(n), itertools.pairwise(range(n)))


def ring(n: int) -> Network:
    return Network(range(n), [(i, (i + 1) % n) for i in range(n)])


def full(n: int) -> Network:
    return Network(range(n), itertools.combinations(range(n), 2))


def sides(m: int, n: int) -> Network:
    return Network(range(m + n), itertools.product(range(m), range(m, m + n)))


def cube(n: int) -> Network:
    return Network(range(2 ** n), [(a, b) for a, b in itertools.combinations(range(2 ** n), 2) if (a ^ b).bit_count() == 1])


def all_networks(n: int):
    pairs = [*itertools.combinations(range(n), 2)]
    for k in range(len(pairs) + 1):
        for some in itertools.combinations(pairs, k):
            yield Network(range(n), some)


@cache
def different(n: int) -> list[Network]:
    """The networks with n dots, if names don't count."""
    found: list[Network] = []
    for one in all_networks(n):
        if not any(one.same_as(other) for other in found):
            found.append(one)
    return found


# --- the drawings ---------------------------------------------------------------------

def drawings(lesson: int) -> list[tuple[str, Network]]:
    """The alt text and the network of each drawing. A line belongs to the dots that are nearest to its ends."""
    out = []
    for block in re.findall(r"^```graph\n(.*?)^```$", whole_text(lesson), flags=re.S | re.M):
        dots = {name: (float(x), float(y)) for x, y, name in re.findall(r'^point \((\S+), (\S+)\) "(\w+)"', block, flags=re.M)}
        texts = {(float(x), float(y)): int(said) for x, y, said in re.findall(r'^text \((\S+), (\S+)\) "(\d+)"', block, flags=re.M)}

        def nearest(x, y):
            name = min(dots, key=lambda d: math.dist(dots[d], (float(x), float(y))))
            assert math.dist(dots[name], (float(x), float(y))) < 0.2
            return name
        lines = []
        for *ends, in re.findall(r"^(?:dashed )?(?:segment|vector) \((\S+), (\S+)\) \((\S+), (\S+)\)", block, flags=re.M):
            a, b = nearest(*ends[:2]), nearest(*ends[2:])
            if texts:  # the number that stands beside the line
                (x, y), (u, v) = dots[a], dots[b]

                def off(at, x=x, y=y, u=u, v=v):
                    share = max(0.1, min(0.9, ((at[0] - x) * (u - x) + (at[1] - y) * (v - y)) / math.dist((x, y), (u, v)) ** 2))
                    return math.dist(at, (x + share * (u - x), y + share * (v - y)))
                lines.append((a, b, texts[min(texts, key=off)]))
            else:
                lines.append((a, b))
        out.append((re.match("alt: (.*)", block)[1], Network(dots, lines, "vector" in block)))
    return out


SHOWN = re.compile(r"`([^`\n]+)` \(\[try it\]\(/math#([^)]+)\)\)")


def shown(lesson: int, index: int = 0) -> Network:
    """The network in a line for the math tools."""
    line = SHOWN.findall(whole_text(lesson))[index][0]
    return net(line, line.startswith("maxflow"))


def equal(one: Network, other: Network) -> bool:
    return sorted(one.dots) == sorted(other.dots) and one.both == other.both


DRAWN = {48: 1, 49: 4, 50: 3, 51: 1, 52: 1, 53: 1, 54: 2, 55: 1, 56: 1, 57: 2, 58: 1, 59: 1, 60: 1, 61: 3, 62: 1, 63: 1}


@pytest.mark.parametrize("lesson", UNIT)
def test_the_drawings_show_the_networks_of_the_text(lesson):
    found = drawings(lesson)
    assert len(found) == DRAWN[lesson]
    if lesson in (48, 51, 53, 55, 57, 58, 60, 62, 63):  # the math tool gets the network of the drawing
        assert all(equal(one, shown(lesson)) for _, one in found)
    for alt, one in found:
        told = re.findall(r"\b(\w) to (\w) (\d+)", alt)
        if told:
            assert {(a, b): int(w) for a, b, w in told} == one.size, alt


def test_the_other_drawings():
    five, star, six, two = (one for _, one in drawings(49))
    assert five.same_as(star) and five.same_as(ring(5)) and six.same_as(ring(6)) and not two.same_as(six)
    assert six.degrees() == two.degrees() and two.parts() == 2
    assert equal(star, net("(1, 3), (3, 5), (5, 2), (2, 4), (4, 1)")) and equal(five, net("(a, b), (b, c), (c, d), (d, e), (e, a)"))
    k5, k23, q3 = (one for _, one in drawings(50))
    assert k5.same_as(full(5)) and shown(50).same_as(k23) and k23.same_as(sides(2, 3)) and len(q3.dots) == 8
    assert all((a, b) in q3.both for a, b in itertools.permutations(q3.dots, 2) if sum(x != y for x, y in zip(a, b)) == 1) and len(q3.size) == 12
    assert equal(drawings(52)[0][1], shown(52, 1)) and equal(drawings(54)[1][1], shown(54))
    tree = drawings(56)[0][1]
    assert len(tree.dots) == 8 and len(tree.size) == 7 and tree.parts() == 1 and {d for d in tree.dots if len(tree.near(d)) == 1} == set("cdfg")
    crossed, flat, houses = (one for _, one in drawings(61))
    assert equal(crossed, flat) and crossed.same_as(full(4)) and equal(houses, shown(61)) and houses.same_as(sides(3, 3))


# --- the text and its tables ------------------------------------------------------------

EQUATIONS = {48: 5, 50: 5, 51: 3, 55: 5, 56: 3, 57: 2, 58: 5, 59: 3, 60: 1, 61: 5, 63: 4}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_equation_with_numbers_is_right(lesson):
    count = 0
    for tex in formulas(text_of(lesson)) + formulas(whole_text(lesson).split(":::solution")[1]):
        known = [Fraction(str(side)) for side in map(number, tex.split("=")) if side is not None] if "=" in tex else []
        assert len(set(known)) < 2, (lesson, tex, known)
        count += len(known) > 1
    assert count >= EQUATIONS.get(lesson, 0), (lesson, count)


def test_degrees():
    one = drawings(48)[0][1]
    for dot, near, degree in tables(LESSONS[48])[0][1:]:
        assert set(near.split(", ")) == one.near(dot) and int(degree) == len(one.near(dot))
    for n in range(1, 6):
        for some in all_networks(n):
            degrees = some.degrees()
            assert sum(degrees) == 2 * len(some.size) and sum(d % 2 for d in degrees) % 2 == 0 and max(degrees) < n
    listed = {tuple(sorted(some.degrees())) for some in all_networks(4)}
    assert (1, 1, 3, 3) not in listed and (1, 3, 3, 3) not in listed


def test_partners_and_families():
    first, second = tables(LESSONS[49])[0]
    five, star = (one for _, one in drawings(49)[:2])
    assert dict(zip(first[1:], second[1:])) in five.same_as(star)
    # What you'd see in the table of the families, for n = 5 and m = 3.
    for (name, dots, lines, _), one in zip(tables(LESSONS[50])[0][1:], (path(5), ring(5), full(5), sides(3, 5), cube(5))):
        dots, lines = (INLINE.findall(c)[0] for c in (dots, lines))
        dots, lines = (re.sub(r"\bn\b", "5", re.sub(r"\bm\b", "3", re.sub(r"n\(", r"n \\cdot (", t))) for t in (dots, lines))
        assert (number(dots), number(lines)) == (len(one.dots), len(one.size)), name
    assert set(path(5).degrees()) == {1, 2} and set(cube(4).degrees()) == {4} and sorted(sides(3, 5).degrees()) == [3] * 5 + [5] * 3
    other = Network(range(5), [p for p in full(5).size if p not in ring(5).both])
    assert ring(5).same_as(other) and cube(4).far(0, 15) == 4


def test_the_matrix_and_its_square():
    one = drawings(51)[0][1]
    for dot, near in tables(LESSONS[51])[0][1:]:
        assert set(near.split(", ")) == one.near(dot)

    def matrices(text: str) -> list[list[list[int]]]:
        return [[numbers(row) for row in found.split(r"\\")] for found in re.findall(r"\\begin\{pmatrix\}(.*?)\\end", text, flags=re.S)]
    ones = [[int((a, b) in one.both) for b in "abcd"] for a in "abcd"]
    assert matrices(text_of(51)) == [ones]
    assert matrices(text_of(52)) == [ones, [[one.walks(a, b, 2) for b in "abcd"] for a in "abcd"]]
    env = {}
    exec(re.search(r"```python\n(.*?)```", whole_text(51), flags=re.S)[1], {"print": lambda v: env.setdefault("said", []).append(v)}, env)
    assert env["said"] == [False, 3] and env["net"] == {d: one.near(d) for d in "abcd"}


def test_bridges_and_circles():
    one = drawings(52)[0][1]
    assert one.bridges() == {("c", "d")}
    for some in all_networks(5):
        for a, b in some.size:
            around = Network(some.dots, [line for line in some.size if line != (a, b)])
            assert ((a, b) in some.bridges()) == (not any(True for _ in around.paths(a, b)))
        if len(some.size) > 5:
            break


def test_rings_around_the_start():
    one = drawings(53)[0][1]
    for ring_number, dots in tables(LESSONS[53])[0][1:]:
        assert set(dots.split(", ")) == {d for d in one.dots if one.far("s", d) == int(ring_number)}
    env = {}
    exec(re.search(r"```python\n(.*?)```", whole_text(53), flags=re.S)[1], env)
    assert env["distances"]({d: one.near(d) for d in one.dots}, "s") == {d: one.far("s", d) for d in one.dots}


def test_the_goat():
    """0 is the left side, 1 is the right side, in the order farmer, wolf, goat, cabbage."""
    def allowed(s):
        return not (s[1] == s[2] != s[0] or s[2] == s[3] != s[0])
    good = [s for s in itertools.product((0, 1), repeat=4) if allowed(s)]
    moves = [(s, t) for s, t in itertools.combinations(good, 2) if s[0] != t[0] and sum(a != b for a, b in zip(s[1:], t[1:])) < 2
             and all(a == b or a == s[0] for a, b in zip(s, t))]
    river = Network(good, moves)
    assert len(good) == 10 and river.far((0, 0, 0, 0), (1, 1, 1, 1)) == 7
    now = (0, 0, 0, 0)
    lines = re.findall(r"^\d\. ((?:Take|Go|Bring) .*)", text_of(53), flags=re.M)
    for line in lines:
        taken = next((i for i, w in enumerate(("wolf", "goat", "cabbage"), 1) if w in line), 0)
        after = tuple(1 - v if i in (0, taken) else v for i, v in enumerate(now))
        assert (now, after) in river.both, line
        now = after
    assert now == (1, 1, 1, 1) and len(lines) == 7


def test_one_stroke():
    house = drawings(54)[1][1]
    assert house.strokes() == {("a", "b"), ("b", "a")} and dict(zip(house.dots, house.degrees())) == {"a": 3, "b": 3, "c": 4, "d": 4, "e": 2}
    row = re.search(r"One solution is (.*?)\.", text_of(54))[1].split(", ")
    assert house.is_walk(row) and len(row) == 9 and len({frozenset(p) for p in itertools.pairwise(row)}) == 8
    bridges = ["NI", "NI", "SI", "SI", "NE", "SE", "IE"]
    assert sorted(sum(d in b for b in bridges) for d in "NSIE") == [3, 3, 3, 5]
    for some in all_networks(5):
        if some.size and len(some.size) < 8:
            odd = sum(d % 2 for d in some.degrees())
            linked = some.parts() - some.degrees().count(0) == 1
            ends = some.strokes()
            assert bool(ends) == (linked and odd < 3) and (not ends or all((a == b) == (odd == 0) for a, b in ends))


def test_round_trips():
    towns = drawings(55)[0][1]
    trips = tables(LESSONS[55])[0][1:]
    assert len(towns.rounds()) == len(trips) == 3
    for way, said in trips:
        assert towns.is_walk(way.split(", ")) and number(INLINE.findall(said)[0].split("=")[1]) == towns.length(way.split(", "))
    assert min(map(towns.length, towns.rounds())) == 18
    house = drawings(54)[1][1]
    assert house.is_walk("abceda") and len(house.rounds()) and all(len(full(n).rounds()) == math.factorial(n - 1) // 2 for n in range(3, 8))
    bow = net("(a, b), (b, c), (c, a), (c, d), (d, e), (e, c)")
    assert not bow.rounds() and all(d % 2 == 0 for d in bow.degrees())
    assert math.factorial(9) // 2 == 181440 and 6.0e16 < math.factorial(19) / 2 < 6.1e16
    year = 1e9 * 3600 * 24 * 365.25
    assert 1.8 < math.factorial(19) / 2 / year < 2 and 9e6 < math.factorial(24) / 2 / year < 11e6
    for n in (3, 4, 5):  # Dirac
        assert all(some.rounds() for some in all_networks(n) if 2 * min(some.degrees()) >= n)


def test_trees():
    for n in range(2, 6):
        assert len(full(n).trees()) == n ** (n - 2)
        for some in all_networks(n):
            joined, right_number = some.parts() == 1, len(some.size) == n - 1
            no_circle = some.bridges() == set(some.size)
            one_path = all(len([*some.paths(a, b)]) == 1 for a, b in itertools.combinations(some.dots, 2))
            assert len({joined and no_circle, joined and right_number, no_circle and right_number, one_path}) == 1
    four = [Network(range(4), t).degrees() for t in full(4).trees()]
    assert sum(3 in d for d in four) == 4 and sum(3 not in d for d in four) == 12 and 2 ** 20 - 1 > 10 ** 6
    assert len(shown(56).trees()) == 8


def test_the_cheapest_net():
    towns = drawings(57)[0][1]
    taken = []
    rows = tables(LESSONS[57])[0][1:]
    for line, price, said in rows:
        a, b = re.findall(r"[a-f]", line)
        assert towns.size[a, b] == int(price) and (towns.parts([*taken, (a, b)]) < towns.parts(taken)) == said.startswith("take it")
        taken += [(a, b)] if said.startswith("take it") else []
    assert [int(r[1]) for r in rows] == sorted(towns.size.values())[:6] and len(taken) == 5
    assert sum(towns.size[line] for line in taken) == towns.cheapest() == 13
    block = re.findall(r"^```graph\n(.*?)^```$", whole_text(57), flags=re.S | re.M)[1]
    assert len(re.findall("^segment", block, flags=re.M)) == 5 and len(re.findall("^dashed segment", block, flags=re.M)) == 4


def test_the_table_of_dijkstra():
    towns = drawings(58)[0][1]
    head, *rows = ([c.strip() for c in line[1:-1].split("|")] for line in whole_text(58).splitlines() if line.startswith("|") and "---" not in line)
    far, done = {"a": 0}, []
    for said, *cells in rows:
        dot = min((d for d in far if d not in done), key=far.get)
        done.append(dot)
        for d in sorted(towns.near(dot) - {*done}):
            far[d] = min(far.get(d, math.inf), far[dot] + towns.both[dot, d])
        assert said == f"{dot} at {far[dot]}"
        for d, cell in zip(head[1:], cells, strict=True):
            want = "" if d in done[:-1] else f"**{far[d]}**" if d == dot else str(far.get(d, "∞"))
            assert cell == want, (said, d)
    assert far == {d: towns.shortest("a", d) if d != "a" else 0 for d in "abcdef"} and towns.length("acbdef") == 13 and towns.length("acef") == 14


def test_teams_and_colors():
    for some in all_networks(5):
        odd = any(some.is_walk((a, *mid, a)) for a in some.dots for k in (2, 4) for mid in itertools.permutations([d for d in some.dots if d != a], k))
        assert (some.colorings(2) > 0) == (not odd) and some.chi() <= max(some.degrees()) + 1
        triangle = any(some.is_walk((a, b, c, a)) for a, b, c in itertools.combinations(some.dots, 3))
        assert triangle or 4 * len(some.size) <= 25  # Mantel
    exams = drawings(60)[0][1]
    slots = [set(pair) for pair in ("MA", "PC", "BH")]
    assert exams.chi() == 3 and not any(pair in exams.both for s in slots for pair in itertools.permutations(s, 2)) and set.union(*slots) == set(exams.dots)
    assert exams.is_walk("MPBM") and drawings(59)[0][1].chi() == 2


def test_eulers_formula():
    solids = {"Triangle": (ring(3), 2), "$`K_4`$": (full(4), 4), "A tree with 8 dots": (drawings(56)[0][1], 1), "A cube": (cube(3), 6)}
    for name, *row in tables(LESSONS[61])[0][1:]:
        one, faces = solids[name]
        assert [*map(int, row)] == [len(one.dots), len(one.size), faces, 2] and len(one.dots) - len(one.size) + faces == 2
    assert len(full(5).size) > 3 * 5 - 6 and len(sides(3, 3).size) > 2 * 6 - 4 and len(sides(3, 3).size) <= 3 * 6 - 6


def test_pairs_and_flows():
    jobs = drawings(62)[0][1]
    given = re.search(r"Everybody has a job: (.*?)\.", text_of(62))[1]
    assert all(tuple(p.split()) in jobs.size for p in given.split(", ")) and jobs.most_pairs() == 4
    without = Network(jobs.dots, [line for line in jobs.size if line != ("1", "b")])
    assert without.most_pairs() == 3 and without.near("1") | without.near("2") == {"a"}
    pipes = drawings(63)[0][1]
    room, total = dict(pipes.size), 0
    for way, sent in (("sact", 4), ("sbct", 2), ("sbdt", 3), ("sabdt", 2)):
        assert min(room[p] for p in itertools.pairwise(way)) == sent
        room.update({p: room[p] - sent for p in itertools.pairwise(way)})
        total += sent
    assert total == pipes.smallest_cut("s", "t") == pipes.cut(set("sabd")) == 11


# --- the practice problems ---------------------------------------------------------------

P52 = Network("123456", [tuple(p) for p in ("12", "23", "31", "34", "56")])
P53, P55 = net("(a, b), (a, c), (b, d), (c, d), (d, e), (e, f), (c, f)"), net("(a, b, 1), (b, c, 2), (c, d, 1), (d, a, 9), (a, c, 3), (b, d, 3)")
P57 = net("(a, b, 7), (a, c, 3), (b, c, 4), (b, d, 2), (c, d, 6), (c, e, 8), (d, e, 5)")
P58 = net("(s, a, 3), (s, b, 8), (a, b, 4), (a, c, 9), (b, c, 1), (b, t, 7), (c, t, 5)")
P63 = net("(s, a, 6), (s, b, 4), (a, b, 2), (a, t, 3), (b, t, 8)", one_way=True)
WHEEL = Network(range(6), [*ring(5).size, *((i, 5) for i in range(5))])


def yes(right: bool) -> str:
    return "Yes" if right else "No"


def stroke(one: Network) -> str:
    ends = one.strokes()
    return "No" if not ends else "Yes, and you end where you started" if all(a == b for a, b in ends) else "Yes, but you end somewhere else"


def tree_with(*degrees) -> int:
    """How many leaves a tree has besides dots with these degrees."""
    return next(k for k in range(99) if sum(degrees) + k == 2 * (len(degrees) + k - 1))


#: For each lesson: the number that the answer has to start with, or the start of the answer in words.
PRACTICE = {
    48: [sum((3, 2, 2, 2, 1)) // 2, 8 * 5 // 2, yes(7 * 3 % 2 == 0), len(full(10).size), len(full(9).size), "Even", next(n for n in range(99) if 4 * n == 24),
         yes((1, 3, 3, 3) in {tuple(sorted(s.degrees())) for s in different(4)}), len(full(6).size) - 14],
    49: [*(yes(bool(net(a).same_as(net(b)))) for a, b in (("(a, b), (b, c), (c, d)", "(1, 2), (1, 3), (1, 4)"), ("(a, b), (b, c), (c, d)", "(1, 3), (3, 2), (2, 4)"))),
         *(yes(bool(ring(4).same_as(net(b)))) for b in ("(1, 2), (2, 3), (3, 1), (3, 4)", "(1, 3), (3, 2), (2, 4), (4, 1)")),
         len(different(3)), sum(len(s.size) == 2 for s in different(4)), 3, "Not always", len(ring(3).same_as(ring(3)))],
    50: [len(path(9).size), len(ring(12).size), len(full(7).size), len(sides(4, 6).size), len(cube(4).size), next(n for n in range(99) if len(full(n).size) == 66),
         sides(5, 5).degrees()[0], len(full(8).size) - 11, "$`C_3`$ and $`K_3`$" if full(3).same_as(ring(3)) and not path(3).same_as(ring(3)) else ""],
    51: [36, 18, 18, sum((0, 1, 1, 0, 1, 1)), 64 - len(full(8).both), len(ring(10).both), yes(((0, 1, 0), (1, 0, 1), (1, 1, 0))[0][2] == 1), 15, "$`0.4`$ percent"],
    52: [P52.parts(), len(P52.bridges()), P52.walks("1", "3", 2), P52.walks("3", "3", 2), 19, 9 - 1, 10 - 6, len(path(8).bridges()), ring(3).walks(0, 1, 3)],
    53: [f"$`{', '.join(d for d in 'bcdef' if P53.far('a', d) == k)}`$" for k in (1, 2)] + [
        P53.far("a", "e"), P53.far("b", "f"), ring(8).widest(), path(10).widest(), full(7).widest(), max(v.bit_count() for v in range(64)), 100 + 100 * 99],
    54: [stroke(ring(7)), stroke(full(4)), stroke(full(5)), stroke(sides(2, 3)), "No" if sum(d % 2 for d in cube(3).degrees()) > 2 else "Yes",
         "For all odd $`n`$", 6 // 2, 4 // 2 - 1, sum(d % 2 for d in (4, 4, 3, 2, 2, 1))],
    55: [yes(bool(one.rounds())) for one in (full(6), sides(2, 3), cube(3), path(5))] + [
        len(full(6).rounds()), len(full(7).rounds()) // len(full(6).rounds()), yes(2 * 6 >= 12), P55.length("abcda"), min(map(P55.length, P55.rounds()))],
    56: [40 - 1, 12 - 9, 32 - 1, 1 + tree_with(4), 2 * 14, len(ring(9).trees()), len(full(5).trees()), sum(2 ** k for k in range(5)), 2 * 5 - 3 - 2 - 2],
    57: ["$`(b, d)`$ for 2", "$`(a, c)`$ for 3", "No", P57.cheapest(), 8, 5, "Yes", "Yes", "Yes, if it's a bridge"],
    58: ["$`a`$, at 3", P58.shortest("s", "b"), P58.shortest("s", "c"), P58.shortest("s", "t"), ", ".join(min(P58.paths("s", "t"), key=P58.length)), "BFS", "No", "Yes", "No"],
    59: [yes(ring(8).chi() < 3), yes(ring(9).chi() < 3), yes(full(4).chi() < 3), "Yes", yes(net("(a, b), (b, c), (c, d), (d, a), (b, d)").chi() < 3),
         max(k * (12 - k) for k in range(12)), max(k * (7 - k) for k in range(7)), ring(6).colorings(2), 2 ** 3],
    60: [7, ring(8).chi(), ring(9).chi(), sides(3, 4).chi(), path(8).chi(), net("(a, b), (b, c), (c, a), (c, d), (d, e), (e, c)").chi(), 5 + 1, WHEEL.chi(), path(4).colorings(3)],
    61: [2 - 10 + 15, 7 + 5 - 2, 3 * 10 - 6, "No", "Yes", "No" if 16 > 3 * 7 - 6 else "", 2 - 12 + 30, "Yes", 2 + (14 + 2) - 12],
    62: [sides(3, 5).most_pairs(), ring(10).most_pairs(), net("(1, a), (2, a), (3, a), (3, b)").most_pairs(), net("(1, a), (1, b), (2, b), (2, c), (3, c)").most_pairs(),
         18, sides(4, 4).matchings(4), ring(6).matchings(3), "Yes", "No"],
    63: [min(6, 3), min(4, 8), P63.smallest_cut("s", "t") - 3 - 4, P63.smallest_cut("s", "t"), P63.cut({"s"}), P63.cut({"s", "a"}), "No", 2 * 11, 3],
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
            assert answer.startswith("$`") and int(INLINE.findall(answer)[0]) == right, (right, answer)


def test_answers_that_need_a_second_look():
    gray = re.search(r"For example (000.*?)\.", whole_text(55))[1].split(", ")
    assert len(set(gray)) == 8 and cube(3).is_walk([int(g, 2) for g in (*gray, gray[0])])
    more = {pair: w + 10 for pair, w in net("(a, b, 1), (b, c, 1), (c, d, 1), (a, d, 4)").size.items()}
    assert Network("abcd", [(*p, w) for p, w in more.items()]).shortest("a", "d") == 14  # it was 3, over b and c
    nearest = ["a"]
    while len(nearest) < 4:
        nearest.append(min((d for d in "abcd" if d not in nearest), key=lambda d: P55.both[nearest[-1], d]))
    assert nearest == [*"abcd"]


# --- the math tools ------------------------------------------------------------------------

#: What each line for the math tools has to answer, worked out above.
TOOLS = {
    48: ["[3, 2, 2, 2, 1]"], 49: ["{(a, 1), (b, 3), (c, 5), (d, 2), (e, 4)}"], 50: ["[3, 3, 2, 2, 2]"], 51: ["[[0, 1, 1, 1], [1, 0, 1, 0], [1, 1, 0, 1], [1, 0, 1, 0]]"],
    52: ["2", "{(c, d)}"], 53: ["[s, a, c, e, t]"], 54: ["[a, b, c, a, d, c, e, d, b]"], 55: ["[a, b, c, d, a]"], 56: ["8"], 57: ["{(a, c), (b, c), (b, d), (d, e), (e, f)}"],
    58: ["[a, c, b, d, e, f]"], 59: ["{{a, c, e}, {b, d, f}}"], 60: ["3"], 61: ["false"], 62: ["{(1, b), (2, a), (3, c), (4, d)}"], 63: ["11"],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_line_for_the_math_tools_works(lesson):
    found = SHOWN.findall(whole_text(lesson))
    assert all(unquote(link) == line for line, link in found)
    assert [run(line).text for line, _ in found] == TOOLS[lesson]
