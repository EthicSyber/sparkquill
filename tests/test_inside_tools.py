"""The tools for the inside of a group against trying everything out, with the helpers of the lesson test."""
import math
import re

import pytest

from sparkquill.errors import MathDomainError, MathLimitError, MathSyntaxError, MathUnsolvedError, SparkQuillError
from sparkquill.mathkit import run

from .test_inside_lessons import Q8, beside, center, classes, clock, d, dihedral, even, left, maps, normal, one_of, quotient, renamed, right, span, subgroups, swapped, undone
from .test_symmetry_lessons import clocks, of, orders, units


def moves(n: int):
    """D_n with the names that the tools use."""
    return {("t" if a == 1 else f"t^{a}" if a else "") + "f" * b or "e": d(n, a, b) for b in (0, 1) for a in range(n)}


def quaternions():
    return dict(zip(["1", "-1", "i", "-i", "j", "-j", "k", "-k"], Q8[0]))


#: Groups by their typed name: the group, and its members by the names in the answers.
GROUPS = {
    **{f"Z_{n}": (clock(n), {str(k): k for k in range(n)}) for n in (1, 2, 7, 12, 16, 24)},
    **{f"U_{n}": (units(n), {str(k): k for k in units(n)[0]}) for n in (7, 8, 15, 21)},
    **{f"D_{n}": (dihedral(n), moves(n)) for n in (3, 4, 5, 6)},
    "Q_8": (Q8, quaternions()),
    "Z_2*Z_4": (clocks(2, 4), {str(p): p for p in clocks(2, 4)[0]}),
    "Z_2^3": (clocks(2, 2, 2), {str(p): p for p in clocks(2, 2, 2)[0]}),
}
LOOPS = {"S_3": swapped(3), "A_4": even(4), "S_4": swapped(4)}
NAMES = [*GROUPS, *LOOPS]


def known(name: str):
    if name in GROUPS:
        return GROUPS[name]
    g = LOOPS[name]
    size = len(g[0][0])
    return g, {"".join(f"({' '.join(c.split())})" for c in re.findall(r"\(([\d ]+)\)", w)) or "e": p for p in g[0] for w in [_loops(p)] if of(w, size) == p}


def _loops(p) -> str:
    out, seen = "", set()
    for k in range(1, len(p) + 1):
        way = []
        while k not in seen:
            seen.add(k)
            way.append(k)
            k = p[k - 1]
        out += f"({' '.join(map(str, way))})" if len(way) > 1 else ""
    return out


def read(said: str, names: dict) -> frozenset:
    """A set of members in an answer. Pairs have commas of their own."""
    inside = said.strip("{}")
    parts = re.findall(r"\([\d, ]+\)", inside) if re.match(r"\(\d,", inside) else inside.split(", ")
    return frozenset(names[p] for p in parts)


def typed(h, names: dict) -> str:
    back = {v: k for k, v in names.items()}
    return "{" + ", ".join(back[x] if "," in back[x] else back[x].replace(" ", ",") for x in h) + "}"


@pytest.mark.parametrize("name", NAMES)
def test_members_and_subgroups(name):
    g, names = known(name)
    one = one_of(g)
    r = run(f"members({name})")
    assert r.text == str(len(g[0])) and set(names[row[0]] for row in r.table["rows"]) == set(g[0])
    order = dict(zip(g[0], (len(span(g, a)) for a in g[0])))
    assert all(order[names[a]] == int(n) and names[b] == undone(g, names[a]) for a, n, b in r.table["rows"])
    r, true = run(f"subgroups({name})"), subgroups(g)
    assert r.text == str(len(true)) and {read(row[1], names) for row in r.table["rows"]} == true
    assert all((row[2] == "yes") == normal(g, read(row[1], names)) and int(row[0]) == len(read(row[1], names)) for row in r.table["rows"])
    assert read(run(f"center({name})").text, names) == center(g)
    r = run(f"conjugates({name})")
    assert r.text == str(len(classes(g))) and (int(r.text) > 24 or {read(row[1], names) for row in r.table["rows"]} == classes(g))
    for h in list(true)[:12]:
        said = typed(h, names)
        assert run(f"issubgroup({name}, {said})").text == "a subgroup" and read(run(f"makes({name}, {said})").text, names) == h
        r = run(f"cosets({name}, {said})")
        assert r.text == str(len(g[0]) // len(h))
        if len(left(g, h)) <= 24:
            assert {read(row[0], names) for row in r.table["rows"]} == left(g, h) and {read(row[1], names) for row in r.table["rows"]} == right(g, h)
        assert run(f"isnormal({name}, {said})").text == ("normal" if normal(g, h) else "not normal")
        if normal(g, h):
            made = run(f"quotient({name}, {said})").text
            if made.startswith("Z"):
                assert orders(*quotient(g, h)) == orders(*clocks(*map(int, re.findall(r"_(\d+)", made))))
        else:
            with pytest.raises(MathDomainError):
                run(f"quotient({name}, {said})")
    for a in g[0][:8]:
        said = typed([a], names).strip("{}")
        assert read(run(f"commutes({name}, {said})").text, names) == beside(g, a)
        assert read(run(f"conjugates({name}, {said})").text, names) == next(c for c in classes(g) if a in c)
        assert (run(f"issubgroup({name}, {{{said}}})").text == "a subgroup") == (a == one)


def test_names_of_groups():
    for n in range(2, 41):
        clocks_of = list(map(int, re.findall(r"_(\d+)", run(f"whichgroup(U_{n})").text)))
        assert orders(*clocks(*clocks_of)) == orders(*units(n)) and all(b % a == 0 for a, b in zip(clocks_of, clocks_of[1:]))
    for line, name in (("D_3", "S_3"), ("D_3*Z_2", "D_6"), ("D_5*Z_2", "D_10"), ("D_4*Z_2", "no short name"), ("Q_8", "Q_8"), ("A_4", "A_4"), ("S_4", "S_4"), ("A_5", "A_5"), ("A_3", "Z_3"), ("Z_2*Z_3", "Z_6"),
                       ("S_4, {e, (1,2)(3,4), (1,3)(2,4), (1,4)(2,3)}", "Z_2*Z_2"), ("D_6, {e, t^2, t^4, f, t^2f, t^4f}", "S_3"), ("Z_1", "Z_1")):
        assert run(f"whichgroup({line})").text == name
    assert run("quotient(S_4, {e, (1,2)(3,4), (1,3)(2,4), (1,4)(2,3)})").text == "S_3" and run("quotient(Q_8, {1, -1})").text == "Z_2*Z_2"


def test_maps():
    for m in range(2, 13):
        for n in range(2, 13):
            r = run(f"clockmaps({m}, {n})")
            true = sorted(to[1] for to in maps(clock(m), clock(n), 1))
            assert [int(v) for v in re.findall(r"\d+", r.text)] == true
            for k in range(1, 4):
                said = run(f"keepsrule({k}x, x, Z_{m}, Z_{n})")
                assert (said.text == "keeps the rule") == (k * m % n == 0)
                if k * m % n == 0:
                    assert read(run(f"kernel({k}x, x, Z_{m}, Z_{n})").text, {str(x): x for x in range(m)}) == {x for x in range(m) if k * x % n == 0}
    assert run("keepsrule(2^x, x, Z_4, U_5)").text == "keeps the rule" and run("keepsrule(t^x, x, Z_6, D_3)").text == "keeps the rule"
    assert run("keepsrule(x^2, x, S_3, S_3)").text == "breaks the rule" and run("keepsrule((1,2)*x*(1,2), x, A_4, A_4)").text == "keeps the rule"
    assert run("keepsrule(x + y, (x, y), Z_4*Z_2, Z_2)").text == "keeps the rule" and run("kernel(x + y, (x, y), Z_2*Z_2, Z_2)").text == "{(0, 0), (1, 1)}"
    for line, true in (("Z_8", renamed(clock(8), 1)), ("Z_2*Z_2", 6), ("Z_2^3", 168), ("D_4", renamed(dihedral(4), d(4, 1), d(4, 0, 1))), ("S_3", renamed(swapped(3), (2, 3, 1), (2, 1, 3))), ("Q_8", 24), ("S_4", 24), ("A_4", 24), ("Z_1", 1)):
        assert run(f"automorphisms({line})").text == str(true)
    assert math.gcd(1000, 750) == len(re.findall(r"\d+", run("clockmaps(1000, 750)").text))


@pytest.mark.parametrize(("line", "error"), [
    ("members(X_4)", MathSyntaxError), ("members(4)", MathSyntaxError), ("members(Z_500)", MathLimitError), ("members(S_6)", MathLimitError), ("members(Q_7)", MathLimitError), ("members(Z_2^9)", MathLimitError),
    ("members(D_30*Z_4)", MathLimitError), ("members(U_499)", MathLimitError), ("subgroups(S_5)", MathLimitError), ("automorphisms(Z_2^4)", MathLimitError), ("clockmaps(0, 4)", MathLimitError), ("makes(Z_6, {})", MathDomainError),
    ("makes(U_15, {3})", MathDomainError), ("makes(A_4, {(1, 2)})", MathDomainError), ("makes(S_3, {(1, 4)})", MathDomainError), ("makes(S_3, {[2, 2]})", MathDomainError), ("makes(D_4, {g})", MathSyntaxError),
    ("cosets(D_4, {e, t})", MathDomainError), ("quotient(D_4, {e, f})", MathDomainError), ("kernel(x + 1, x, Z_6, Z_6)", MathDomainError), ("kernel(x, x, D_4, S_4)", MathUnsolvedError), ("keepsrule(x, 3, Z_6, Z_6)", MathSyntaxError),
    ("keepsrule(x, (x, y), Z_6, Z_6)", MathSyntaxError),
])
def test_what_cant_be_read_is_an_error_of_its_own(line, error):
    with pytest.raises(error) as e:
        run(line)
    assert isinstance(e.value, SparkQuillError) and str(e.value)
