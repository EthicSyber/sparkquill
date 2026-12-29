"""The math tools for symmetry and groups against trying everything out, with random numbers from a fixed seed."""
import itertools
import math
import random
import re

import pytest

from sparkquill.errors import MathDomainError, MathLimitError, MathSyntaxError, SparkQuillError
from sparkquill.mathkit import run

from .test_symmetry_lessons import back, clocks, cyclic, group, loops, mixes, of, order, orders, polygon, reachable, rows_of_clocks, same, swaps, then, times, told, units


def text(line: str) -> str:
    return run(line).text


def listed(line: str) -> tuple:
    return tuple(int(v) for v in re.findall(r"-?\d+", text(line)))


def any_mix(rng, most: int = 9) -> tuple:
    p = list(range(1, rng.randint(2, most) + 1))
    rng.shuffle(p)
    return tuple(p)


@pytest.mark.parametrize("seed", range(80))
def test_mix_ups(seed):
    rng = random.Random(seed)
    p, n = any_mix(rng), rng.randint(-40, 200)
    said = str(list(p))
    assert listed(f"undo({said})") == back(p) and (run(f"undo({said})").note == "It undoes itself.") == (p == back(p))
    home = run(f"home({said})")
    assert home.text == str(order(p))
    if home.table:
        assert [r[2] for r in home.table["rows"]] == [told(times(p, k)) or "nothing moves" for k in range(1, order(p) + 1)]
    assert listed(f"repeat({said}, {n})") == times(p, n % order(p))
    parts = run(f"swaps({said})")
    found = re.findall(r"\[(\d+), (\d+)\]", parts.text)
    assert len(found) == swaps(p) and ("odd" in parts.note) == (swaps(p) % 2 == 1)
    assert then(tuple(range(1, len(p) + 1)), *(of(f"({a} {b})", len(p)) for a, b in reversed(found))) == p
    if told(p):
        size = max(k for c in loops(p) if len(c) > 1 for k in c)
        assert listed(f"mixup({', '.join(str(list(c)) for c in loops(p) if len(c) > 1)})") == p[:size]


@pytest.mark.parametrize("n", range(3, 13))
def test_symmetries(n):
    r = run(f"symmetries({n})")
    moves = [tuple(map(int, re.findall(r"\d+", row[1]))) for row in r.table["rows"]]
    assert r.text == str(2 * n) and set(moves) == set(polygon(n)) and len(moves) == 2 * n
    assert [row[2] for row in r.table["rows"]] == [told(p) or "nothing moves" for p in moves]
    for name, *_ in r.table["rows"][n:]:
        p = moves[[row[0] for row in r.table["rows"]].index(name)]
        assert [k for k in range(1, n + 1) if p[k - 1] == k] == [int(k) for k in re.findall(r"\d+", name)]


def test_cards_and_tiles():
    for n in (2, 4, 6, 8, 20, 52, 54):
        half = n // 2
        out = tuple(2 * k + 1 for k in range(half)) + tuple(2 * k + 2 for k in range(half))
        into = tuple(2 * k + 2 for k in range(half)) + tuple(2 * k + 1 for k in range(half))
        r = run(f"riffle({n})")
        assert r.text == str(order(out)) and re.search(rf"it takes {order(into)} shuffle", r.note)
    rng = random.Random(7)
    for side in (2, 3):
        for _ in range(40):
            p = list(range(side * side))
            rng.shuffle(p)
            assert text(f"fifteen({p})") == ("solvable" if bytes(p) in reachable(side) else "not solvable")
    assert text("fifteen([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 14, 0])") == "not solvable"


RULES = [("mod(a + b, {n})", lambda a, b, n: (a + b) % n), ("mod(a*b, {n})", lambda a, b, n: a * b % n), ("mod(a - b, {n})", lambda a, b, n: (a - b) % n), ("gcd(a, b)", lambda a, b, n: math.gcd(a, b)),
         ("mod(a + b + 3, {n})", lambda a, b, n: (a + b + 3) % n), ("mod(a*b + a + b, {n})", lambda a, b, n: (a * b + a + b) % n)]


@pytest.mark.parametrize("seed", range(60))
def test_a_set_with_a_rule(seed):
    rng = random.Random(seed)
    n, (said, work) = rng.randint(2, 9), rng.choice(RULES)
    members = rng.choice([list(range(n)), list(range(1, n)), units(n)[0], list(range(n - 1))]) or [0]
    line = f"({said.format(n=n)}, a, b, {{{', '.join(map(str, members))}}})"
    r = run("isgroup" + line)
    assert (r.text == "a group") == group(members, lambda a, b: work(a, b, n))
    rows = run("optable" + line).table["rows"]
    assert rows == [[str(a), *(str(work(a, b, n)) for b in members)] for a in members]
    if "brackets matter" in (last := r.steps[-1][0]):
        a, b, c, one, _, _, _, two = map(int, re.findall(r"\d+", last))
        assert work(work(a, b, n), c, n) == one != two == work(a, work(b, c, n), n)


def test_groups_of_other_things():
    six = "{" + ", ".join(str(list(p)) for p in mixes(3)) + "}"
    assert run(f"isgroup(compose(p, q), p, q, {six})").note.startswith("The order matters")
    assert text("isgroup(symdiff(a, b), a, b, powerset({1, 2}))") == "a group" and text("isgroup(union(a, b), a, b, powerset({1, 2}))") == "not a group"
    assert text("isgroup(a*b, a, b, {1, -1, i, -i})") == "a group"


@pytest.mark.parametrize("seed", range(60))
def test_clocks(seed):
    rng = random.Random(seed)
    n, k = rng.randint(1, 30), rng.randint(-9, 40)
    way = [0]
    while (way[-1] + k) % n:
        way.append((way[-1] + k) % n)
    assert listed(f"around({k}, {n})") == tuple(way)
    r = run(f"generators({n})")
    assert listed(f"generators({n})") == tuple(a for a in range(n) if len({a * j % n for j in range(n)}) == n)
    assert not r.table or [int(row[1]) for row in r.table["rows"]] == [len({a * j % n for j in range(n)}) for a in range(n)]
    ns, ms = ([rng.randint(1, 6) for _ in range(rng.randint(1, 3))] for _ in range(2))
    r = run(f"clockorders({', '.join(map(str, ns))})")
    counted = orders(*clocks(*ns))
    assert r.table["rows"] == [[str(d), str(counted.count(d))] for d in sorted(set(counted))] and r.text == str(counted[-1])
    assert ("same as one clock" in r.note) == (cyclic(*clocks(*ns)) == "Yes")
    assert text(f"samegroup({ns}, {ms})") == str(same(clocks(*ns), clocks(*ms)) == "Yes").lower()


@pytest.mark.parametrize("n", [1, 2, 4, 8, 12, 16, 30, 36, 72, 100])
def test_commutative_groups(n):
    r = run(f"abelian({n})")
    assert r.text == str(rows_of_clocks(n) if n > 1 else 1) and len(r.table["rows"]) == int(r.text)
    for row in r.table["rows"]:
        small, large = ([int(k) for k in cell.split(", ")] for cell in row)
        assert math.prod(small) == math.prod(large) == n and same(clocks(*small), clocks(*large)) == "Yes"
        assert all(a % b == 0 for a, b in itertools.pairwise(large))


@pytest.mark.parametrize("line, error", [
    ("symmetries(2)", MathLimitError), ("symmetries(13)", MathLimitError), ("mixup([1, 2], [2, 3])", MathDomainError), ("mixup([0, 1])", MathDomainError), ("undo([1, 1])", MathDomainError),
    ("repeat([2, 1], 10^13)", MathLimitError), ("riffle(7)", MathDomainError), ("riffle(20000)", MathLimitError), ("fifteen([1, 2, 0])", MathDomainError), ("fifteen([1, 2, 3, 4])", MathDomainError),
    ("optable(a + b, a, a, {1})", MathSyntaxError), ("optable(a + b, a, b, {})", MathDomainError), ("isgroup(a + b, a, b, 3)", MathSyntaxError), ("around(1, 0)", MathLimitError), ("generators(201)", MathLimitError),
    ("clockorders(0)", MathLimitError), ("samegroup([2000], [2000])", MathLimitError), ("abelian(0)", MathLimitError), ("abelian(10^10)", MathLimitError),
])
def test_what_does_not_work(line, error):
    with pytest.raises(error) as e:
        run(line)
    assert isinstance(e.value, SparkQuillError)
