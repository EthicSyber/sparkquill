"""The lessons about symmetry and groups are right: every practice answer and every example is worked out again.

Nothing here uses SparkQuill's math. A permutation is a tuple, a group is a list of its members and a function for two of them, and
everything is tried out: all permutations, all positions of the sliding puzzles, all members of a clock.
"""
import itertools
import math
import re
from functools import cache

import pytest

from .test_math_lessons import ABSTRACT, BLOCK, INLINE
from .test_surface_lessons import body, check_answers, is_right
from .texmath import value

LESSONS = [p for p in ABSTRACT if int(p.name[:2]) <= 15]


# --- permutations, as tuples of the places where 1, 2, 3 and so on go ---------

def then(*moves) -> tuple:
    """One move after the other, the first one first."""
    out = tuple(range(1, len(moves[0]) + 1))
    for m in moves:
        out = tuple(m[k - 1] for k in out)
    return out


def back(p) -> tuple:
    return tuple(p.index(k) + 1 for k in range(1, len(p) + 1))


def times(p, n: int) -> tuple:
    return then(tuple(range(1, len(p) + 1)), *[p] * n)


def loops(p) -> list[tuple]:
    """Every loop, also the ones with a single member, from its smallest member."""
    out = []
    for start in range(1, len(p) + 1):
        way = [start]
        while p[way[-1] - 1] != start:
            way.append(p[way[-1] - 1])
        if start == min(way):
            out.append(tuple(way))
    return out


def told(p) -> str:
    return "".join(f"({' '.join(map(str, c))})" for c in loops(p) if len(c) > 1)


def of(text: str, size: int = 0) -> tuple:
    """The permutation that some loops describe."""
    found = [list(map(int, c.split())) for c in re.findall(r"\(([\d ]+)\)", text)]
    goes = {a: b for c in found for a, b in zip(c, c[1:] + c[:1])}
    return tuple(goes.get(k, k) for k in range(1, max([size, *goes]) + 1))


def listed(p) -> str:
    return f"`{list(p)}`"


def order(p) -> int:
    return next(n for n in itertools.count(1) if all(k == i for i, k in enumerate(times(p, n), 1)))


def swaps(p) -> int:
    """The fewest swaps, found by sorting."""
    p, n = list(p), 0
    for i in range(len(p)):
        if p[i] != i + 1:
            j = p.index(i + 1)
            p[i], p[j], n = p[j], p[i], n + 1
    return n


def mixes(n: int) -> list[tuple]:
    return list(itertools.permutations(range(1, n + 1)))


def polygon(n: int) -> list[tuple]:
    """The permutations of the corners that keep neighbors together."""
    if n > 7:
        return [tuple((s * i + c) % n + 1 for i in range(n)) for s in (1, -1) for c in range(n)]
    return [p for p in mixes(n) if all((p[i] - p[i - 1]) % n in (1, n - 1) for i in range(n))]


KIND = ["Even", "Odd"]


# --- groups --------------------------------------------------------------------

def group(members, work) -> bool:
    """The four rules, tried with every member."""
    members = list(members)
    if any(work(a, b) not in members for a in members for b in members):
        return False
    one = [e for e in members if all(work(e, a) == a == work(a, e) for a in members)]
    return len(one) == 1 and all(any(work(a, b) == one[0] == work(b, a) for b in members) for a in members) and all(
        work(work(a, b), c) == work(a, work(b, c)) for a in members for b in members for c in members)


def many(work, a, n: int):
    out = a
    for _ in range(n - 1):
        out = work(out, a)
    return out


def orders(members, work) -> list[int]:
    one = next(e for e in members if all(work(e, a) == a for a in members))
    return sorted(next(n for n in itertools.count(1) if many(work, a, n) == one) for a in members)


def clocks(*ns) -> tuple:
    return list(itertools.product(*map(range, ns))), lambda a, b: tuple((x + y) % n for x, y, n in zip(a, b, ns))


def units(n: int) -> tuple:
    return [a for a in range(1, n + 1) if math.gcd(a, n) == 1], lambda a, b: a * b % n


def cyclic(members, work) -> str:
    return "Yes" if orders(members, work)[-1] == len(members) else "No"


def same(one, two) -> str:
    """Commutative groups with finitely many members are the same if their orders are."""
    return "Yes" if orders(*one) == orders(*two) else "No"


def yes(is_so: bool) -> str:
    return "Yes" if is_so else "No"


def rows_of_clocks(n: int) -> int:
    """How many different groups you get from clocks with n members together."""
    def cut(n, most):
        return [[]] if n == 1 else [[d, *more] for d in range(2, min(n, most) + 1) if n % d == 0 for more in cut(n // d, d)]
    return len({tuple(orders(*clocks(*ns))) for ns in cut(n, n)})


# --- sliding puzzles -----------------------------------------------------------

@cache
def reachable(side: int) -> frozenset:
    """Every position that slides lead to, from the solved one."""
    start = bytes([*range(1, side * side), 0])
    seen, now = {start}, [start]
    while now:
        new = []
        for p in now:
            gap = p.index(0)
            for step in (1, -1, side, -side):
                to = gap + step
                if 0 <= to < side * side and (abs(step) != 1 or to // side == gap // side):
                    q = bytearray(p)
                    q[gap], q[to] = q[to], 0
                    if (q := bytes(q)) not in seen:
                        seen.add(q)
                        new.append(q)
        now = new
    return frozenset(seen)


def solved(text: str) -> str:
    return yes(bytes(map(int, re.findall(r"\d", text))) in reachable(3))


T, F1, F2, F3 = (2, 3, 1), (1, 3, 2), (3, 2, 1), (2, 1, 3)
Q, F = (2, 3, 4, 1), (2, 1, 4, 3)
P, U = (3, 1, 2, 4), (2, 1, 4, 3)
D4 = polygon(4)
FOUR = {a + b: "eabc"[(i + j) % 4] for i, a in enumerate("eabc") for j, b in enumerate("eabc")}
odd = lambda a, b: a + b + 1  # noqa: E731
#: The answers, as in test_surface_lessons.
TRUE = {
    0: [len(D4), len(polygon(6)), 4, 2, 1, 360 / 5, next(n for n in range(3, 99) if len(polygon(n)) == 18), len(polygon(360 // 45)), 4 * 3],
    1: [listed(then(T, T)), listed(then(F3, F1)), listed(then(F1, F3)), listed(then(F2, T)), listed(then(F2, F2)), "A turn" if then(F1, F2) in (T, times(T, 2)) else "A flip",
        "A flip" if then(T, F1) in (F1, F2, F3) else "A turn", "$`e`$" if times(F1, 10) == (1, 2, 3) else "$`f`$", "$`t`$" if times(T, 100) == T else "$`t^2`$"],
    2: ["$`q`$" if times(Q, 5) == Q else "", "$`q^2`$" if times(Q, 2026) == times(Q, 2) else "", "A half turn" if then(F, then(F, times(Q, 2))) == times(Q, 2) else "", "With $`q^3`$" if back(Q) == times(Q, 3) else "",
        listed(then(times(Q, 2), F)), sum(then(p, p) == (1, 2, 3, 4) for p in D4), len(polygon(10)), sum(any(p[i] == i + 1 for i in range(7)) for p in polygon(7)) - 1,
        sum({p[0], p[2]} == {1, 3} for p in D4)],
    3: [P[2], "From $`2`$" if P[1] == 1 else "", listed(then(P, U)), listed(then(U, P)), listed(then(P, P)), len(mixes(5)), sum(p[4] == 5 for p in mixes(5)), yes(sorted((4, 2, 4, 1)) == [1, 2, 3, 4]),
        sum(all(k != i for i, k in enumerate(p, 1)) for p in mixes(4))],
    4: [told((2, 3, 1)), told((2, 1, 4, 3)), told((4, 2, 1, 3)), told((5, 4, 3, 2, 1)), listed(of("(1 3)(2 4)")), listed(of("(1 4 2)", 4)), yes(of("(3 1 2)") == of("(1 2 3)")),
        told(then(of("(1 2)", 3), of("(2 3)"))), told(then(of("(2 3)"), of("(1 2)", 3)))],
    5: [order(of("(1 2 3 4 5 6)")), order(of("(1 2)(3 4 5 6 7)")), order(of("(1 2 3 4)(5 6)")), order((2, 1, 4, 5, 3)), told(times(of("(1 2 3)"), 200)), told(times(of("(1 2 3 4)"), 2)), max(map(order, mixes(5))),
        order((1, 3, 5, 7, 2, 4, 6, 8)), next(n for n in range(1, 99) if (100 + n) % 12 == 0)],
    6: [listed(back((3, 1, 2))), listed(back((2, 1, 3))), listed(back((4, 1, 2, 3))), told(back(of("(1 4 2 3)"))), next(n for n in range(1, 9) if (n + 1) % 8 == 0),
        "$`c^{-1} b^{-1} a^{-1}`$" if back(then(T, F1, F2)) == then(back(F2), back(F1), back(T)) != then(back(T), back(F1), back(F2)) else "",
        sum(p == back(p) for p in mixes(3)), told(next(x for x in mixes(3) if then(T, x) == F3)), sum(p == back(p) for p in mixes(4))],
    7: [swaps(of("(1 2 3 4 5 6)")), swaps(of("(1 2 3)(4 5 6)")), swaps((2, 1, 4, 3, 5)), KIND[swaps(of("(1 2 3 4)")) % 2], KIND[swaps(of("(1 2 3 4)(5 6)")) % 2], KIND[swaps((3, 1, 2)) % 2],
        KIND[swaps(times((2, 1, 3), 7)) % 2], sum(swaps(p) % 2 == 0 for p in mixes(5)), swaps((5, 4, 3, 2, 1))],
    8: [*map(solved, ("123456870", "123456078", "213456780", "213546780", "123406758", "012345678")), yes(21 % 2 == 0), len(reachable(2)), sum(p[-1] == 0 for p in reachable(3))],
    9: ["Yes", yes(group([1, -1], lambda a, b: a * b)), "No", yes(group([(1, 2, 3), T, times(T, 2)], then)), yes(group([F1, F2, F3], then)), yes(group(range(4), lambda a, b: abs(a - b))) if abs(1 - abs(2 - 3)) != abs(abs(1 - 2) - 3) else "",
        next(e for e in range(-9, 9) if all(odd(e, a) == a for a in range(9))), next(b for b in range(-9, 9) if odd(5, b) == -1), next(x for x in range(20) if odd(2, x) == 10)],
    10: [f"$`{FOUR['bc']}`$", f"$`{next(x for x in 'eabc' if FOUR['a' + x] == 'e')}`$", f"$`{FOUR['c' + FOUR['cc']]}`$", f"$`{next(x for x in 'eabc' if FOUR['b' + x] == 'a')}`$",
         yes(all(FOUR[a + b] == FOUR[b + a] for a in "eabc" for b in "eabc")), rows_of_clocks(2), len({a * 1 % 7 for a in range(7)}), "$`q`$", "No"],
    11: [*(order(tuple((i + k) % n + 1 for i in range(n))) for k, n in ((3, 12), (10, 15), (7, 20), (0, 9))), next(b for b in range(16) if (5 + b) % 16 == 0), sum(math.gcd(k, 10) == 1 for k in range(10)),
         yes({6 * k % 9 for k in range(9)} == set(range(9))), next(9 * k for k in range(1, 99) if 9 * k % 24 == 0), yes({2 * k % 6 for k in range(6)} == set(range(6)))],
    12: [len(units(12)[0]), 7 * 11 % 12, next(b for b in range(7) if 5 * b % 7 == 1), next(n for n in range(1, 9) if 2 ** n % 9 == 1), next(n for n in range(1, 9) if 4 ** n % 5 == 1), 3 ** 42 % 10,
         next(x for x in range(7) if 3 * x % 7 == 5), yes(6 in units(15)[0]), sum(a * a % 8 == 1 for a in units(8)[0])],
    13: [cyclic(*clocks(15)), cyclic(*units(5)), cyclic(*units(12)), cyclic(polygon(3), then), next(n for n in range(1, 99) if 8 * n % 20 == 0), sum(math.gcd(k, 20) == 1 for k in range(20)), (13 + 12) % 20, 20 - 6,
         orders(*units(11)).count(10)],
    14: [len(clocks(4, 6)[0]), str(clocks(4, 6)[1]((3, 5), (2, 4))), str(next(p for p in clocks(4, 6)[0] if clocks(4, 6)[1](p, (1, 2)) == (0, 0))), next(n for n in range(1, 99) if n % 4 == n % 6 == 0),
         next(n for n in range(1, 99) if 2 * n % 4 == 3 * n % 6 == 0), orders(*clocks(6, 10))[-1], cyclic(*clocks(3, 5)), cyclic(*clocks(6, 9)), orders(*clocks(2, 2, 2)).count(2)],
    15: [same(clocks(4), clocks(2, 2)), same(clocks(10), clocks(2, 5)), "No", same(units(8), units(12)), same(units(5), units(8)), same(clocks(6, 10), clocks(2, 30)), rows_of_clocks(9), rows_of_clocks(30), rows_of_clocks(16)],
}


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    check_answers(path, TRUE[int(path.name[:2])])


def check_formulas(path) -> int:
    """Every formula with numbers only is true, also the ones on a clock."""
    done = 0
    for found in re.finditer(rf"{BLOCK.pattern}|{INLINE.pattern}", body(path), flags=re.S | re.M):
        tex = found[1] or found[2]
        if on := re.fullmatch(r"(.+?) \\equiv (.+?) \\pmod\{(\d+)\}", tex.strip()):
            assert (value(on[1]) - value(on[2])) % int(on[3]) == 0, tex
        elif "=" in tex and not re.search(r"[a-zA-Z*]", re.sub(r"\\(cdot|frac|dfrac)", "", tex)):
            plain = [value(p) for p in tex.replace("!", "").split("=")] if "!" not in tex else [math.factorial(int(re.match(r"\d+", tex)[0])), value(tex.split("=")[1])]
            assert all(math.isclose(a, b) for a, b in itertools.pairwise(plain)), f"{path.stem}: {tex}"
        else:
            continue
        done += 1
    return done


def test_every_formula_is_true():
    assert sum(map(check_formulas, LESSONS)) > 60


# --- the tables and the examples in the text -----------------------------------

def text(n: int) -> str:
    return LESSONS[n].read_text(encoding="utf-8")


def table(n: int, head: str) -> list[list[str]]:
    """The cells of a table, without its first line, by the start of that line."""
    part = text(n)[text(n).index(head):].split("\n\n")[0].splitlines()
    return [[c.strip().strip("*").strip("$`").strip("`") for c in row.strip("|").split("|")] for row in part[2:]]


def numbers(cell: str) -> tuple:
    return tuple(map(int, re.findall(r"\d+", cell)))


def test_the_moves_of_the_polygons():
    assert [numbers(r[1]) for r in table(1, "| Move | List |")] == [(1, 2, 3), T, then(T, T), F1, F2, F3]
    assert then(T, F1) == F2 and then(F1, T) == F3
    square = {"e": (1, 2, 3, 4), "q": Q, "q^2": times(Q, 2), "q^3": times(Q, 3), "f": F, "qf": then(F, Q), "q^2 f": then(F, Q, Q), "q^3 f": then(F, Q, Q, Q)}
    assert {r[0]: numbers(r[1]) for r in table(2, "| Move | List |")} == square and set(square.values()) == set(D4)
    assert then(Q, F) == square["q^3 f"] and sum(p[0] == 1 for p in D4) == 2
    for n in range(3, 8):
        t, f = tuple(i % n + 1 for i in range(1, n + 1)), tuple((1 - i) % n + 1 for i in range(n))
        assert len(polygon(n)) == 2 * n and then(t, f) == then(f, *[t] * (n - 1))
    for _, move, said in table(4, "| Move | List | Loops |"):
        assert told(numbers(move)) == said
    # The pictures show what's at each place after the move.
    for n, moves in ((0, [(1, 2, 3), T, F1]), (1, [then(T, F1), then(F1, T)]), (2, [(1, 2, 3, 4), Q, F])):
        shown = [int(k) for k in re.findall(r'^text .* "(\d)"$', text(n), re.M)]
        size = len(moves[0])
        assert [tuple(shown[i:i + size]) for i in range(0, len(shown), size)] == [back(p) for p in moves]


def test_the_mix_ups():
    s = (1, 2, 4, 3)
    assert [tuple(map(int, r)) for r in table(3, "| From | after p |")] == [(k, P[k - 1], then(P, s)[k - 1]) for k in range(1, 5)]
    assert listed(then(P, s)) in text(3) and listed(then(s, P)) in text(3) and len(str(math.factorial(52))) == 68
    assert told((3, 5, 1, 2, 4)) == "(1 3)(2 5 4)" and told(then(of("(1 2 3)", 4), of("(3 4)"))) == "(1 2 4 3)"
    for said, lengths, n in table(5, "| Loops | Lengths | Order |"):
        assert [len(c) for c in loops(of(said)) if len(c) > 1] == list(numbers(lengths)) and order(of(said)) == int(n)
    out, into = tuple(2 * k % 51 + 1 for k in range(51)) + (52,), tuple(2 * k % 53 for k in range(1, 53))
    assert (order(out), order(into)) == (8, 52) and told(times(of("(1 2 3)(4 5)"), 100)) == "(1 2 3)" and max(map(order, mixes(7))) == 12
    assert told(back(of("(1 2 3)(4 5)"))) == "(1 3 2)(4 5)" and told(then(back(of("(1 2)", 3)), T)) == "(1 3)"


def test_even_and_odd():
    for p in mixes(5):
        assert swaps(p) == 5 - len(loops(p))
        for a, b in itertools.combinations(range(1, 6), 2):
            q = then(p, of(f"({a} {b})", 5))
            joined = any(a in c and b in c for c in loops(p))
            assert len(loops(q)) - len(loops(p)) == (1 if joined else -1)
    assert then(of("(1 2)", 4), of("(1 3)", 4), of("(1 4)")) == of("(1 2 3 4)")
    for p in itertools.islice(reachable(3), 5000):
        gap = p.index(0)
        assert (swaps(tuple(k or 9 for k in p)) + 4 - gap // 3 - gap % 3) % 2 == 0
    assert len(reachable(3)) == math.factorial(9) // 2


def test_the_tables_of_groups():
    names = "eabc"
    for head, members in (("| | e | h |", "ehsu"), ("| | e | a | b |\n", "eab"), ("| | e | a | b | c |", names)):
        rows = table(10, head)
        t = {(r[0], b): v for r in rows for b, v in zip(members, r[1:], strict=True)}
        assert "".join(r[0] for r in rows) == members and group(members, lambda a, b: t[a, b])  # noqa: B023
    assert all(FOUR[a + b] == t[a, b] for a in names for b in names)
    rectangle = {"e": (1, 2, 3, 4), "h": times(Q, 2), "s": F, "u": then(F, Q, Q)}
    t = {r[0]: r[1:] for r in table(10, "| | e | h |")}
    assert all(rectangle[t[a]["ehsu".index(b)]] == then(rectangle[b], rectangle[a]) for a in "ehsu" for b in "ehsu")
    # All tables with 3 and 4 members, with e in front.
    for n, found in ((3, 1), (4, 4)):
        fits = 0
        for cells in itertools.product(range(n), repeat=(n - 1) ** 2):
            grid = [list(range(n)), *([i, *cells[(i - 1) * (n - 1):i * (n - 1)]] for i in range(1, n))]
            if all(len(set(r)) == n for r in [*grid, *zip(*grid)]):
                fits += group(range(n), lambda a, b: grid[a][b])  # noqa: B023
        assert fits == found   # with 4, three of them are the clock with other names
    assert [[int(v) for v in r[1:]] for r in table(12, "| · | 1 |")] == [[a * b % 10 for b in (1, 3, 7, 9)] for a in (1, 3, 7, 9)]


def test_the_clocks():
    for k, shared, n in (map(int, r) for r in table(11, "| Step | Shared")):
        assert math.gcd(k, 12) == shared and next(m for m in range(1, 13) if m * k % 12 == 0) == n
    assert ", ".join(str(5 * k % 12) for k in range(1, 12)) in text(11)
    for a, powers, n in table(12, "| Number | Its powers"):
        assert list(numbers(powers)) == [int(a) ** k % 7 for k in range(1, int(n) + 1)] and int(a) ** int(n) % 7 == 1
    assert table(13, "| Clock with 6")[0][1:] == [str(3 ** k % 7) for k in range(6)] and 7 ** 2026 % 10 == 9
    pair, now, way = clocks(2, 3)[1], (1, 1), []
    for _ in range(6):
        way.append(str(now))
        now = pair(now, (1, 1))
    assert ", ".join(way) in text(14) and rows_of_clocks(8) == 3 and rows_of_clocks(72) == 6
    assert (orders(D4, then)[-1], orders(mixes(3), then)[-1], orders(*units(8))[-1]) == (4, 3, 2)
    for m, n in itertools.product(range(1, 9), repeat=2):
        assert (cyclic(*clocks(m, n)) == "Yes") == (math.gcd(m, n) == 1)


def test_the_checks_can_fail():
    for said, true in [("$`7`$", TRUE[0][0]), ("`[2, 3, 1]`", TRUE[1][0]), ("(1 3 2)", TRUE[4][0]), ("Even.", TRUE[7][3]), ("Yes.", TRUE[8][0]), ("$`b`$", TRUE[10][0]), ("(1, 2)", TRUE[14][1])]:
        assert not is_right(said, true), said
    assert len(LESSONS) == 16
