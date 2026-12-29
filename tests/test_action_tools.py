"""The tools for groups at work against trying everything out, with the helpers of the lesson test."""
import itertools
import math
import random
import re
from collections import Counter

import pytest

from sparkquill.errors import MathDomainError, MathLimitError, MathSyntaxError, SparkQuillError
from sparkquill.mathkit import run

from .test_action_lessons import AXES, commutator, cycles, face, made, moves, on, patterns, places, pieces, rings, rounds, turned, turns
from .test_inside_lessons import even
from .test_symmetry_lessons import back, loops, mixes, of, order, swaps, then, told

GROUPS = {
    **{f"D_{n}": moves(n) for n in (3, 4, 5, 6)}, **{f"Z_{n}": turns(n) for n in (3, 4, 5, 6)}, "S_4": frozenset(mixes(4)), "A_4": frozenset(even(4)[0]), "S_5": frozenset(mixes(5)),
    "{(1, 2, 3), (5, 6)}": frozenset(made(of("(1 2 3)", 6), of("(5 6)"))), "{(1, 2)(3, 4), (1, 3)(2, 4)}": frozenset(made(of("(1 2)(3 4)"), of("(1 3)(2 4)"))),
    "{[2, 3, 4, 5, 1], (2, 5)(3, 4)}": moves(5), "{(1, 2, 3, 4, 5, 6, 7), (2, 3, 5)(4, 7, 6)}": frozenset(made(of("(1 2 3 4 5 6 7)"), of("(2 3 5)(4 7 6)"))),
}


def numbers(text: str) -> list[int]:
    return [int(x) for x in re.findall(r"\d+", text)]


@pytest.mark.parametrize("name", GROUPS)
def test_orbits_sizes_and_patterns(name):
    group = GROUPS[name]
    n = len(next(iter(group)))
    assert {frozenset(numbers(o)) for o in re.findall(r"\[([\d, ]+)\]", run(f"orbits({name})").text)} == places(group, n)
    r = run(f"groupsize({name})")
    assert int(r.text) == len(group) == math.prod(int(row[1]) for row in r.table["rows"])
    for x in range(1, n + 1):
        assert int(run(f"stabilizer({name}, {x})").text) == sum(g[x - 1] == x for g in group)
    for k in (1, 2, 3):
        if k ** n > 1000:
            continue
        r, true = run(f"patterns({name}, {k})"), patterns(group, k)
        assert int(r.text) == len(true) and sum(int(row[1]) for row in r.table["rows"]) == len(group)
        for loops_, many, keeps, together in r.table["rows"]:
            assert int(keeps) == k ** len(numbers(loops_)) and int(together) == int(many) * int(keeps)
    kinds = Counter(tuple(sorted(map(len, loops(g)), reverse=True)) for g in group)
    assert kinds == {tuple(numbers(row[0])): int(row[1]) for row in run(f"patterns({name}, 2)").table["rows"]}
    for black in range(n + 1):
        assert int(run(f"inventory({name}, [{black}, {n - black}])").text) == sum(sum(next(iter(o))) == black for o in patterns(group, 2))
    index = run(f"cycleindex({name})").text
    size = int(index.split("/")[1]) if "/" in index else 1
    parts = re.split(r" \+ ", index.split("/")[0].strip("()"))
    found = {}
    for part in parts:
        ls = [int(k) for k, m in re.findall(r"x_(\d+)(?:\^(\d+))?", part) for _ in range(int(m or 1))]
        found[tuple(sorted(ls, reverse=True))] = int(re.match(r"\d*", part)[0] or 1)
    assert size == len(group) and found == kinds


def test_three_colors():
    for name, wants in (("D_6", (2, 2, 2)), ("Z_6", (1, 2, 3)), ("S_4", (2, 1, 1)), ("D_5", (3, 1, 1))):
        true = sum(tuple(next(iter(o)).count(c) for c in range(3)) == wants for o in patterns(GROUPS[name], 3))
        assert int(run(f"inventory({name}, {list(wants)})").text) == true


def test_necklaces_and_bracelets():
    for n in range(3, 8):
        for k in (1, 2, 3):
            assert int(run(f"necklaces({n}, {k})").text) == len(patterns(turns(n), k)) and int(run(f"bracelets({n}, {k})").text) == len(patterns(moves(n), k))
    for n, k in ((30, 4), (45, 7), (64, 2), (97, 3)):
        assert int(run(f"necklaces({n}, {k})").text) * n == sum(k ** math.gcd(n, i) for i in range(n))
        flips = [k ** cycles(tuple((c - i) % n + 1 for i in range(n))) for c in range(n)]
        assert int(run(f"bracelets({n}, {k})").text) * 2 * n == sum(k ** math.gcd(n, i) for i in range(n)) + sum(flips)


def test_solids():
    for faces in (4, 6, 8, 12, 20):
        r, group = run(f"solid({faces})"), on(faces, "faces")
        assert int(r.text) == len(group) == sum(int(row[2]) for row in r.table["rows"])
        found = Counter()
        for _, by, many in r.table["rows"]:
            angles = [int(a) for a in re.findall(r"(\d+)°", by)]
            for a in angles:
                found[360 // math.gcd(360, a) if a else 1] += int(many) // len(angles)
        assert found == Counter(map(order, on(faces, "corners"))), faces
        for k in (1, 2, 3):
            assert int(run(f"paint({faces}, {k})").text) * len(group) == sum(k ** cycles(g) for g in group)


def test_commutators():
    rng = random.Random(7)
    for _ in range(60):
        a, b = (tuple(rng.sample(range(1, 7), 6)) for _ in range(2))
        true = commutator(told(a), told(b), 6)
        assert run(f"commutator({list(a)}, {list(b)})").text == (told(true) or "nothing moves")


@pytest.mark.parametrize("texts", [("(1 2)", "(1 2 3 4)"), ("(1 2)", "(2 3)", "(3 4)"), ("(1 2 3)", "(3 4 5)"), ("(1 2 3 4 5)", "(2 5)(3 4)")])
def test_small_puzzles(texts):
    n = max(max(numbers(t)) for t in texts)
    gens = [of(t, n) for t in texts]
    name = "{" + ", ".join(re.sub(r"(?<=\d) ", ", ", t) for t in texts) + "}"
    r, true = run(f"farthest({name})"), rings(*gens)
    assert int(r.text) == len(true) - 1 and [int(row[1]) for row in r.table["rows"]] == true
    group, letters = made(*gens), dict(zip("abc", gens))
    start = tuple(range(1, n + 1))
    away, new, step = {start: 0}, [start], 0
    while new:
        step += 1
        new = list(dict.fromkeys(q for p in new for m in gens for g in (m, back(m)) if (q := then(p, g)) not in away))
        away.update(dict.fromkeys(new, step))
    for p in mixes(n)[::7]:
        said = run(f"fewestmoves({name}, {list(p)})").text
        assert (said == "impossible") == (p not in group)
        if p in group and p != start:
            way = [back(letters[w[0]]) if w.endswith("'") else letters[w[0]] for w in said.split()]
            assert then(*way) == p and len(way) == away[p], (said, p)


def test_the_cube():
    rng = random.Random(3)
    lines = ["R U R' U'", "R U", "R", "R U2 D' B D'", "R U R' U R U2 R'"] + [" ".join(rng.choice("RLUDFB") + rng.choice(["", "'", "2"]) for _ in range(rng.randint(2, 7))) for _ in range(40)]
    for line in lines:
        r, true = run(f"rubik({line.replace('2', '^2')})"), turned(line)
        assert int(r.text) == order(true), line
        found = Counter()
        for kind, loop, after, home in r.table["rows"] if r.table else []:
            many, what = kind.split()
            assert int(many) == len(loop.split()) and (after == "straight") == (int(home) == int(many))
            found[(what.rstrip("s"), int(many), int(home))] += 1
        assert found == {k: m for k, m in rounds(true).items() if k[2] > 1}, line
        assert sum(k[1] * m for k, m in found.items()) == sum(pieces(true))
    for faces, size in (("RU", 73483200), ("RLUDFB", 43252003274489856000), ("RLUDF", 43252003274489856000)):
        assert int(run("groupsize({" + ", ".join(faces) + "})").text) == size
    for a, b in itertools.combinations(AXES, 2):
        half = [then(face(x), face(x)) for x in (a, b)]
        assert int(run(f"groupsize({{{a}^2, {b}^2}})").text) == len(made(*half))
    # Every law, against what a turn can do: a quarter turn makes 3 swaps of corners and 3 of edges.
    assert swaps(of("(1 2 3 4)")) * 2 % 2 == 0
    for s, t, e in itertools.product(range(4), range(-3, 7), range(4)):
        assert run(f"cubelaws({s}, {t}, {e})").text == ("possible" if s % 2 == 0 and t % 3 == 0 and e % 2 == 0 else "impossible")


@pytest.mark.parametrize(("line", "error"), [
    ("orbits(x)", MathSyntaxError), ("orbits({x})", MathSyntaxError), ("orbits({R, (1, 2)})", MathSyntaxError), ("orbits({})", MathDomainError), ("orbits(Q_8)", MathDomainError),
    ("orbits({(1, 50)})", MathLimitError), ("orbits({[1, 3]})", MathDomainError), ("groupsize(S_49)", MathLimitError), ("groupsize(D_2)", MathLimitError),
    ("stabilizer(S_5, 6)", MathDomainError), ("solid(7)", MathDomainError), ("paint(5, 2)", MathDomainError), ("patterns({(1, 2)}, 0)", MathLimitError), ("patterns({R, U}, 2)", MathLimitError),
    ("inventory(Z_4, [3, 2])", MathDomainError), ("inventory(Z_4, [5, -1])", MathDomainError), ("necklaces(201, 2)", MathLimitError), ("commutator(R, U)", MathSyntaxError),
    ("farthest({R, U})", MathLimitError), ("rubik(x)", MathSyntaxError), ("rubik(2)", MathSyntaxError), ("cubelaws(-1, 0, 0)", MathDomainError),
])
def test_what_cant_be_read_is_an_error_of_its_own(line, error):
    with pytest.raises(error) as e:
        run(line)
    assert isinstance(e.value, SparkQuillError) and str(e.value)
