"""Inside a group: its subgroups, their cosets, conjugates, quotients and the maps between groups.

A group is a list of names and a table: ``t[a][b]`` is the number of the product of the members a and b, and member 0 does nothing.
A function gives back its value, the steps in words, a note and a table. Mirrored in web/assets/js/core/math/insides.js.
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field

from ..errors import MathDomainError, MathLimitError
from .numbers import factorize
from .symmetry import MAX_ROWS, _after, _loops, _loop, _listed, _s

MAX_SIZE = 120      # members of a group
MAX_SEARCH = 60     # where all subgroups are looked for
MAX_SHOWN = 24      # members in one line
MAX_TRIES = 20000   # maps that are tried


@dataclass(frozen=True)
class Group:
    title: str
    names: list[str]
    t: list[list[int]]
    kind: str = ""                      # Z, U, D, S, A, Q or * for groups side by side
    n: int = 0
    parts: tuple = ()
    things: list = field(default_factory=list)  # what the members are: numbers, permutations and so on

    @property
    def size(self) -> int:
        return len(self.names)


def _of(title: str, things: list, names: list[str], work, kind: str, n: int = 0, parts: tuple = ()) -> Group:
    place = {x: i for i, x in enumerate(things)}
    return Group(title, names, [[place[work(a, b)] for b in things] for a in things], kind, n, parts, things)


UNITS = ("1", "i", "j", "k")
#: What the units make of each other, as (sign, unit): i with j gives k.
UNIT_TABLE = (((1, 0), (1, 1), (1, 2), (1, 3)), ((1, 1), (-1, 0), (1, 3), (-1, 2)), ((1, 2), (-1, 3), (-1, 0), (1, 1)), ((1, 3), (1, 2), (-1, 1), (-1, 0)))


def _unit_work(a, b):
    s, u = UNIT_TABLE[a[1]][b[1]]
    return a[0] * b[0] * s, u


def _turn_name(a: int, b: int) -> str:
    return (("" if a == 0 else "t" if a == 1 else f"t^{a}") + ("f" if b else "")) or "e"


def named(kind: str, n: int) -> Group:
    """Z_n, U_n, D_n, S_n, A_n or Q_8."""
    title = f"{kind}_{n}"
    limits = {"Z": (1, MAX_SIZE), "U": (2, 500), "D": (3, MAX_SIZE // 2), "S": (1, 5), "A": (1, 5), "Q": (8, 8)}
    low, high = limits[kind]
    if not low <= n <= high:
        raise MathLimitError(f"For {kind}_n, the number goes from {low} to {high} here." if low < high else "Of this kind, only Q_8 is here.")
    if kind == "Z":
        return _of(title, list(range(n)), [str(k) for k in range(n)], lambda a, b: (a + b) % n, kind, n)
    if kind == "U":
        us = [k for k in range(1, n) if math.gcd(k, n) == 1]
        if len(us) > MAX_SIZE:
            raise MathLimitError(f"A group can have at most {MAX_SIZE} members here.")
        return _of(title, us, [str(k) for k in us], lambda a, b: a * b % n, kind, n)
    if kind == "D":
        ds = [(a, b) for b in (0, 1) for a in range(n)]
        return _of(title, ds, [_turn_name(a, b) for a, b in ds], lambda x, y: ((x[0] - y[0] if x[1] else x[0] + y[0]) % n, (x[1] + y[1]) % 2), kind, n)
    if kind == "Q":
        qs = [(s, u) for u in range(4) for s in (1, -1)]
        return _of(title, qs, [("-" if s < 0 else "") + UNITS[u] for s, u in qs], _unit_work, kind, n)
    ps = [p for p in itertools.permutations(range(1, n + 1)) if kind == "S" or sum(len(c) - 1 for c in _loops(list(p))) % 2 == 0]
    return _of(title, ps, ["".join(map(_loop, _loops(list(p)))) or "e" for p in ps], lambda p, q: tuple(_after(p, q)), kind, n)


def side_by_side(parts: list[Group]) -> Group:
    if len(parts) == 1:
        return parts[0]
    if math.prod(g.size for g in parts) > MAX_SIZE:
        raise MathLimitError(f"A group can have at most {MAX_SIZE} members here.")
    rows = list(itertools.product(*(range(g.size) for g in parts)))
    return _of("*".join(g.title for g in parts), rows, [f"({', '.join(g.names[i] for g, i in zip(parts, r))})" for r in rows],
               lambda a, b: tuple(g.t[x][y] for g, x, y in zip(parts, a, b)), "*", 0, tuple(parts))


# --- small helpers ------------------------------------------------------------

def _said(g: Group, xs) -> str:
    xs = list(xs)
    return "{" + ", ".join(g.names[x] for x in xs[:MAX_SHOWN]) + (", ..." if len(xs) > MAX_SHOWN else "") + "}"


def _word(text: str) -> tuple:
    return ("word", text)


def back(g: Group, a: int) -> int:
    return g.t[a].index(0)


def order(g: Group, a: int) -> int:
    n, x = 1, a
    while x:
        n, x = n + 1, g.t[x][a]
    return n


def closure(g: Group, start) -> list[int]:
    """Everything that some members make. In a finite group, products are enough."""
    seen, todo = {0}, [0]
    start = [a for a in start if a]
    while todo:
        x = todo.pop()
        for a in start:
            y = g.t[x][a]
            if y not in seen:
                seen.add(y)
                todo.append(y)
    return sorted(seen)


def _open_pair(g: Group, xs: list[int]):
    inside = set(xs)
    return next(((a, b) for a in xs for b in xs if g.t[a][b] not in inside), None)


def _subgroup(g: Group, xs: list[int]) -> list[int]:
    if xs[0] or _open_pair(g, xs):
        raise MathDomainError(f"{_said(g, xs)} isn't a subgroup of {g.title}.", hint="With makes, you find out what the members make together.")
    return xs


def _moved(g: Group, a: int, h: int) -> int:
    """a h and the way back of a."""
    return g.t[g.t[a][h]][back(g, a)]


def _leaves(g: Group, xs: list[int]):
    """A member that carries one of the subgroup out of it."""
    inside = set(xs)
    return next(((a, h) for a in range(g.size) for h in xs if _moved(g, a, h) not in inside), None)


def _commutative(g: Group) -> bool:
    return all(g.t[a][b] == g.t[b][a] for a in range(g.size) for b in range(a))


def _part(g: Group, xs: list[int]) -> Group:
    place = {x: i for i, x in enumerate(xs)}
    return Group("", [g.names[x] for x in xs], [[place[g.t[a][b]] for b in xs] for a in xs])


# --- subgroups ----------------------------------------------------------------

def members(g: Group) -> tuple:
    rows = [[g.names[a], str(order(g, a)), g.names[back(g, a)]] for a in range(min(g.size, MAX_ROWS))]
    turned = next(((a, b) for a in range(g.size) for b in range(g.size) if g.t[a][b] != g.t[b][a]), None)
    note = "The order doesn't matter, so the group is commutative." if turned is None else \
        f"The order matters: {g.names[turned[0]]} with {g.names[turned[1]]} gives {g.names[g.t[turned[0]][turned[1]]]}, the other way round it's {g.names[g.t[turned[1]][turned[0]]]}."
    return g.size, [], note + (f" Here are the first {MAX_ROWS} members." if g.size > MAX_ROWS else ""), {"head": ["Member", "Order", "Undone by"], "rows": rows}


def makes(g: Group, xs: list[int]) -> tuple:
    found = closure(g, xs)
    steps, seen = [], sorted({0, *xs})
    steps.append((f"Start with {_said(g, seen)}.", None))
    while len(seen) < len(found):
        seen = sorted({g.t[a][b] for a in seen for b in seen})
        steps.append((f"Put any two of them together: that makes {_s(len(seen), 'member')}.", None))
    steps.append(("Now nothing new comes up.", None))
    return _word(_said(g, found)), steps, f"All {_s(g.size, 'member')}, so that's the whole group." if len(found) == g.size \
        else f"{_s(len(found), 'member')} of {g.size}. {g.size}/{len(found)} = {g.size // len(found)}"


def issubgroup(g: Group, xs: list[int]) -> tuple:
    no = _word("not a subgroup")
    if xs[0]:
        return no, [(f"{g.names[0]} is missing. Every group needs the member that does nothing.", None)], ""
    bad = _open_pair(g, xs)
    if bad:
        a, b = bad
        return no, [(f"{g.names[0]} is there.", None), (f"{g.names[a]} with {g.names[b]} gives {g.names[g.t[a][b]]}, which isn't in the set.", None)], \
            "" if g.size % len(xs) == 0 else f"It couldn't work anyway: {len(xs)} doesn't divide {g.size}."
    return _word("a subgroup"), [(f"{g.names[0]} is there.", None), ("No product leads out of the set.", None), ("In a finite set, that's enough: go on with a member, and one step before its way comes home, you meet what undoes it.", None)], \
        f"{len(xs)} divides {g.size}, as it has to."


def all_subgroups(g: Group) -> list[list[int]]:
    if g.size > MAX_SEARCH:
        raise MathLimitError(f"All subgroups are looked for in groups with up to {MAX_SEARCH} members.")
    single = sorted({tuple(closure(g, [a])) for a in range(g.size)})
    found, todo = {(0,)}, [(0,)]
    while todo:
        h = todo.pop()
        inside = set(h)
        for c in single:
            if inside.issuperset(c):
                continue
            new = tuple(closure(g, [*h, *c]))
            if new not in found:
                found.add(new)
                todo.append(new)
    return [list(h) for h in sorted(found, key=lambda h: (len(h), h))]


def subgroups(g: Group) -> tuple:
    found = all_subgroups(g)
    normal = [_leaves(g, h) is None for h in found]
    rows = [[str(len(h)), _said(g, h), "yes" if ok else "no"] for h, ok in zip(found, normal)][:MAX_SEARCH]
    sizes = sorted({len(h) for h in found})
    note = f"Their sizes are {_listed(sizes)}. All of them divide {g.size}." if len(sizes) > 1 else "There's only the member that does nothing."
    return len(found), [], note + (f" {sum(normal)} are normal." if not all(normal) else " All of them are normal."), {"head": ["Size", "Members", "Normal"], "rows": rows}


def _shifts(g: Group, h: list[int], left: bool) -> list[list[int]]:
    seen: set[int] = set()
    out = []
    for a in range(g.size):
        if a not in seen:
            c = sorted(g.t[a][x] if left else g.t[x][a] for x in h)
            seen.update(c)
            out.append(c)
    return out


def cosets(g: Group, xs: list[int]) -> tuple:
    h = _subgroup(g, xs)
    left, right = _shifts(g, h, True), _shifts(g, h, False)
    same = left == right
    rows = [[_said(g, a), _said(g, b)] for a, b in zip(left, right)][:MAX_ROWS]
    steps = [(f"H = {_said(g, h)}. Put each member of the group in front of H, then behind it.", None),
             (f"Every coset has {_s(len(h), 'member')}, and no two of them overlap. So there are {g.size}/{len(h)} = {len(left)}.", None)]
    return len(left), steps, ("Left and right make the same cosets, so H is normal." if same else "Left and right make different cosets, so H isn't normal."), \
        {"head": ["aH", "Ha"], "rows": rows}


# --- seen from elsewhere ------------------------------------------------------

def _class_of(g: Group, a: int) -> list[int]:
    return sorted({_moved(g, x, a) for x in range(g.size)})


def conjugates(g: Group, a: int | None = None) -> tuple:
    if a is not None:
        c = _class_of(g, a)
        steps = []
        for y in c[:MAX_ROWS]:
            x = next(x for x in range(g.size) if _moved(g, x, a) == y)
            steps.append((f"With x = {g.names[x]}: x, then a, then back is {g.names[y]}.", None))
        steps = [(f"Work out x a x^-1 for every x, with a = {g.names[a]}.", None), *steps]
        return _word(_said(g, c)), steps, "It commutes with everything, so it's alone." if len(c) == 1 else f"All of them have the order {order(g, a)}."
    seen: set[int] = set()
    found = []
    for x in range(g.size):
        if x not in seen:
            found.append(_class_of(g, x))
            seen.update(found[-1])
    found.sort(key=lambda c: (len(c), c))
    sizes = " + ".join(str(len(c)) for c in found[:MAX_ROWS]) + (" + ..." if len(found) > MAX_ROWS else "")
    return len(found), [], f"{sizes} = {g.size}", {"head": ["Size", "Members", "Order"], "rows": [[str(len(c)), _said(g, c), str(order(g, c[0]))] for c in found[:MAX_ROWS]]}


def _center(g: Group) -> list[int]:
    return [a for a in range(g.size) if all(g.t[a][b] == g.t[b][a] for b in range(g.size))]


def center(g: Group) -> tuple:
    c = _center(g)
    return _word(_said(g, c)), [("These members commute with every other one.", None)], \
        "That's everything, so the group is commutative." if len(c) == g.size else "Only the member that does nothing." if len(c) == 1 else f"{len(c)} of {g.size} members."


def commutes(g: Group, a: int) -> tuple:
    c = [b for b in range(g.size) if g.t[a][b] == g.t[b][a]]
    return _word(_said(g, c)), [(f"These members give the same result before and after {g.names[a]}.", None)], \
        f"{_s(len(c), 'member')}. So {g.names[a]} has {g.size}/{len(c)} = {_s(g.size // len(c), 'conjugate')}, itself included."


def isnormal(g: Group, xs: list[int]) -> tuple:
    h = _subgroup(g, xs)
    out = _leaves(g, h)
    if out:
        a, x = out
        return _word("not normal"), [(f"Take x = {g.names[a]} and h = {g.names[x]}: x h x^-1 = {g.names[_moved(g, a, x)]}, which isn't in the subgroup.", None)], ""
    half = g.size == 2 * len(h)
    return _word("normal"), [("x h x^-1 stays in the subgroup for every x of the group and every h of the subgroup.", None)], \
        "Half of a group is always normal: there's only one other coset." if half else "In a commutative group, every subgroup is normal." if _commutative(g) else ""


# --- which group is it? -------------------------------------------------------

def _clocks_of(g: Group) -> list[int]:
    """A commutative group as few clocks, the smaller ones divide the larger ones."""
    orders = [order(g, a) for a in range(g.size)]
    big: list[int] = []
    for p, k in sorted(factorize(g.size)):
        # how many members p^j undoes says how many pieces are at least that large
        logs = [0]
        for j in range(1, k + 1):
            here, log = sum(p ** j % o == 0 for o in orders), 0
            while here > 1:
                here, log = here // p, log + 1
            logs.append(log)
        many = [logs[j] - logs[j - 1] for j in range(1, k + 1)]
        pieces = [p ** sum(m > i for m in many) for i in range(many[0])]
        big = [(big[i] if i < len(big) else 1) * (pieces[i] if i < len(pieces) else 1) for i in range(max(len(big), len(pieces)))]
    return sorted(big) or [1]


def kind_of(g: Group) -> str:
    """The name of a group, or nothing."""
    if _commutative(g):
        return "*".join(f"Z_{n}" for n in _clocks_of(g))
    orders = [order(g, a) for a in range(g.size)]
    half = g.size // 2
    if half in orders and g.size % 2 == 0:
        t = orders.index(half)
        turns = set(closure(g, [t]))
        f = next((a for a in range(g.size) if a not in turns and orders[a] == 2 and _moved(g, a, t) == back(g, t)), None)
        if f is not None:
            return "S_3" if half == 3 else f"D_{half}"
    count = {n: orders.count(n) for n in set(orders)}
    if count == {1: 1, 2: 1, 4: 6}:
        return "Q_8"
    if count == {1: 1, 2: 3, 3: 8}:
        return "A_4"
    if count == {1: 1, 2: 9, 3: 8, 4: 6}:
        return "S_4"
    if count == {1: 1, 2: 15, 3: 20, 5: 24}:
        return "A_5"
    return ""


def whichgroup(g: Group, xs: list[int] | None = None) -> tuple:
    if xs is not None:
        g = _part(g, _subgroup(g, xs))
    orders = [order(g, a) for a in range(g.size)]
    name = kind_of(g)
    table = {"head": ["Order", "Members"], "rows": [[str(n), str(orders.count(n))] for n in sorted(set(orders))]}
    if not name:
        return _word("no short name"), [], "It isn't commutative, and it's none of D_n, S_4, A_4, A_5 and Q_8.", table
    return _word(name), [], "It's commutative, so it's made of clocks." if _commutative(g) else "S_3 and D_3 are the same group." if name == "S_3" else "It isn't commutative.", table


def quotient(g: Group, xs: list[int]) -> tuple:
    h = _subgroup(g, xs)
    out = _leaves(g, h)
    if out:
        a, x = out
        raise MathDomainError(f"This subgroup isn't normal: with x = {g.names[a]}, x {g.names[x]} x^-1 = {g.names[_moved(g, a, x)]} is outside.", hint="Only with a normal subgroup do the cosets make a group.")
    q, classes = _quotient(g, h)
    plus = g.kind == "Z" or g.kind == "*" and all(p.kind == "Z" for p in g.parts)
    names = ["H", *(f"{g.names[c[0]]} + H" if plus else f"{g.names[c[0]]}H" for c in classes[1:])]
    name = kind_of(q)
    steps = [(f"H = {_said(g, h)}, and there are {g.size}/{len(h)} = {_s(len(classes), 'coset')}.", None)]
    steps += [(f"{names[i]} = {_said(g, classes[i])}", None) for i in range(1, min(len(classes), 9))]
    table = {"head": ["", *names], "rows": [[names[a], *(names[q.t[a][b]] for b in range(q.size))] for a in range(q.size)]} if q.size <= 12 else None
    return _word(name or "no short name"), steps, "To put two cosets together, take one member of each. The choice doesn't matter.", table


def _quotient(g: Group, h: list[int]) -> tuple[Group, list[list[int]]]:
    classes = _shifts(g, h, True)
    place = {x: i for i, c in enumerate(classes) for x in c}
    return Group("", ["" for _ in classes], [[place[g.t[a[0]][b[0]]] for b in classes] for a in classes]), classes


# --- maps ---------------------------------------------------------------------

def clockmaps(m: int, n: int) -> tuple:
    """Every map from a clock to another one that keeps adding."""
    if not (1 <= m <= 1000 and 1 <= n <= 1000):
        raise MathLimitError("A clock can have from 1 to 1000 numbers here.")
    g = math.gcd(m, n)
    found = [k * (n // g) for k in range(g)]
    steps = [("A map is fixed by where 1 goes, because all the other numbers are sums of ones.", None),
             (f"If 1 goes to k, then {m} goes to {m}k. But {m} is 0 on the first clock, so {m}k has to be 0 on the clock with {n}.", None),
             (f"That works for the multiples of {n}/{g} = {n // g}.", None)]
    rows = [[str(k), str(n // math.gcd(k, n)), str(m // (n // math.gcd(k, n)))] for k in found[:MAX_ROWS]]
    return found, steps, f"{_s(g, 'map')}: as many as the greatest common divisor of {m} and {n}.", {"head": ["1 goes to", "Numbers it reaches", "Numbers that go to 0"], "rows": rows}


def broken(g: Group, h: Group, to: list[int]):
    return next(((a, b) for a in range(g.size) for b in range(g.size) if to[g.t[a][b]] != h.t[to[a]][to[b]]), None)


def _why_broken(g: Group, h: Group, to: list[int], bad) -> str:
    a, b = bad
    c = g.t[a][b]
    return f"{g.names[a]} with {g.names[b]} is {g.names[c]}, which goes to {h.names[to[c]]}. But {h.names[to[a]]} with {h.names[to[b]]} is {h.names[h.t[to[a]][to[b]]]}."


def keepsrule(g: Group, h: Group, to: list[int]) -> tuple:
    table = {"head": ["Member", "Goes to"], "rows": [[g.names[a], h.names[to[a]]] for a in range(min(g.size, MAX_ROWS))]}
    bad = broken(g, h, to)
    if bad:
        return _word("breaks the rule"), [(_why_broken(g, h, to, bad), None)], "", table
    lost, hit = [a for a in range(g.size) if not to[a]], sorted(set(to))
    steps = [("For any two members, it doesn't matter whether you put them together before or after the map.", None),
             (f"The kernel, everything that goes to {h.names[0]}: {_said(g, lost)}", None), (f"The image, everything that's reached: {_said(h, hit)}", None),
             (f"{g.size}/{len(lost)} = {len(hit)}: the image has as many members as the kernel has cosets.", None)]
    note = "It's one to one and reaches everything, so the groups are the same." if len(lost) == 1 and len(hit) == h.size else \
        "It's one to one." if len(lost) == 1 else "It reaches everything." if len(hit) == h.size else ""
    return _word("keeps the rule"), steps, note, table


def kernel(g: Group, h: Group, to: list[int]) -> tuple:
    bad = broken(g, h, to)
    if bad:
        raise MathDomainError("This map doesn't keep the rule. " + _why_broken(g, h, to, bad), hint="Only a map that keeps the rule has a kernel.")
    lost = [a for a in range(g.size) if not to[a]]
    many = g.size // len(lost)
    return _word(_said(g, lost)), [(f"These members go to {h.names[0]}.", None)], \
        f"{_s(len(lost), 'member')}, so the map reaches {g.size}/{len(lost)} = {_s(many, 'member')} of {h.title}." + (" It's one to one." if len(lost) == 1 else "")


def _few_makers(g: Group) -> list[int]:
    orders = [order(g, a) for a in range(g.size)]
    out: list[int] = []
    have = {0}
    for a in sorted(range(g.size), key=lambda a: (-orders[a], a)):
        if a not in have:
            out.append(a)
            have = set(closure(g, out))
    return out


def _spread(g: Group, start: list[int], goal: list[int]) -> list[int] | None:
    """The map that sends the makers to some members, if there's one that keeps the rule."""
    to = [-1] * g.size
    to[0] = 0
    todo = [0]
    while todo:
        x = todo.pop()
        for a, b in zip(start, goal):
            y, z = g.t[x][a], g.t[to[x]][b]
            if to[y] < 0:
                to[y] = z
                todo.append(y)
            elif to[y] != z:
                return None
    return to if len(set(to)) == g.size else None


def automorphisms(g: Group) -> tuple:
    """Every way to rename the members so that the table stays right."""
    if g.size > MAX_SEARCH:
        raise MathLimitError(f"These maps are looked for in groups with up to {MAX_SEARCH} members.")
    makers = _few_makers(g)
    orders = [order(g, a) for a in range(g.size)]
    goals = [[b for b in range(g.size) if orders[b] == orders[a]] for a in makers]
    if math.prod(map(len, goals)) > MAX_TRIES:
        raise MathLimitError("This group has too many maps to try.")
    found = [pick for pick in itertools.product(*goals) if _spread(g, makers, list(pick)) is not None]
    inner = g.size // len(_center(g))
    if not makers:
        return 1, [], "There's only one member.", None
    steps = [(f"{_listed([g.names[a] for a in makers])} {'makes' if len(makers) == 1 else 'make'} the whole group. So it's enough to know where {'it goes' if len(makers) == 1 else 'they go'}.", None),
             ("A member can only go to one with the same order.", None), (f"Of {_s(math.prod(map(len, goals)), 'choice')}, {len(found)} keep{'s' if len(found) == 1 else ''} the rule.", None)]
    note = f"{inner} of them come from looking at the group from another member: x a x^-1." if inner > 1 else ""
    return len(found), steps, note, {"head": [g.names[a] for a in makers], "rows": [[g.names[b] for b in pick] for pick in found[:MAX_ROWS]]}
