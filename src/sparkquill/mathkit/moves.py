"""Groups at work: where moves carry things, how many patterns are really different, and puzzles such as Rubik's cube.

A move is a permutation, as the list of the places where 1, 2, 3 and so on go, and a group is given by a few moves that make it.
A function gives back its value, the steps in words, a note and a table. Mirrored in web/assets/js/core/math/moves.js.
"""
from __future__ import annotations

import math
from collections import Counter

from ..errors import MathDomainError, MathLimitError
from .symmetry import MAX_ROWS, _after, _as_loops, _listed, _loops, _s

MAX_POINTS = 48         # things that are moved
MAX_GROUP = 6000        # moves that are listed one by one
MAX_POSITIONS = 20000   # of a puzzle that is searched
MAX_COLORS = 1000


# --- small helpers ------------------------------------------------------------

def _back(p: list[int]) -> list[int]:
    out = [0] * len(p)
    for i, k in enumerate(p, 1):
        out[k - 1] = i
    return out


def _lengths(p: list[int]) -> tuple[int, ...]:
    """The lengths of all loops, the long ones first. What stays is a loop of 1."""
    some = sorted((len(c) for c in _loops(p)), reverse=True)
    return (*some, *[1] * (len(p) - sum(some)))


def _orbit(gens: list[list[int]], start: int) -> list[int]:
    seen, todo = {start}, [start]
    for x in todo:
        for g in gens:
            if g[x - 1] not in seen:
                seen.add(g[x - 1])
                todo.append(g[x - 1])
    return sorted(seen)


def _orbits(gens: list[list[int]]) -> list[list[int]]:
    seen: set[int] = set()
    out = []
    for i in range(1, len(gens[0]) + 1):
        if i not in seen:
            out.append(_orbit(gens, i))
            seen.update(out[-1])
    return out


def _everything(gens: list[list[int]], most: int = MAX_GROUP) -> list[tuple[int, ...]]:
    """Every move that some moves make."""
    start = tuple(range(1, len(gens[0]) + 1))
    seen, todo = {start}, [start]
    for p in todo:
        for g in gens:
            q = tuple(g[k - 1] for k in p)
            if q not in seen:
                if len(seen) >= most:
                    raise MathLimitError(f"These moves make more than {most} moves, too many to go through one by one.", hint="With groupsize, you find out how many.")
                seen.add(q)
                todo.append(q)
    return todo


def _chain(gens: list[list[int]]) -> list[tuple[int, int]]:
    """For one thing after another: how many places it can still go to while the ones before it stay. (Schreier and Sims)"""
    n = len(gens[0])
    still = list(range(1, n + 1))
    levels: list[dict] = []     # each with a thing, moves that keep the things before it, and a way to each place

    def sift(p, i):
        while i < len(levels) and p != still:
            way = levels[i]["ways"].get(p[levels[i]["thing"] - 1])
            if way is None:
                return p, i
            p, i = [way[1][k - 1] for k in p], i + 1
        return p, i

    def grow(i, p):
        if i == len(levels):
            thing = next(k for k in still if p[k - 1] != k)
            levels.append({"thing": thing, "moves": [], "ways": {thing: (still, still)}})
        level = levels[i]
        ways, moves = level["ways"], level["moves"]
        moves.append(p)
        todo = [(x, p) for x in list(ways)]
        for x, g in todo:
            to, q = g[x - 1], [g[k - 1] for k in ways[x][0]]
            if to not in ways:
                ways[to] = (q, _back(q))
                todo.extend((to, m) for m in moves)
                continue
            rest, j = sift([ways[to][1][k - 1] for k in q], i + 1)
            if rest != still:
                for m in range(j, i, -1):
                    grow(m, rest)

    for g in gens:
        p, i = sift(g, 0)
        if p != still:
            for m in range(i, -1, -1):
                grow(m, p)
    return [(level["thing"], len(level["ways"])) for level in levels]


def _colors(k: int) -> None:
    if not 1 <= k <= MAX_COLORS:
        raise MathLimitError(f"From 1 to {MAX_COLORS} colors.")


def _said_lengths(ls) -> str:
    return " + ".join(map(str, ls))


# --- where things go ----------------------------------------------------------

def orbits(gens: list[list[int]]) -> tuple:
    found = _orbits(gens)
    steps = [("Start with 1 and follow every move, until nothing new comes up. Then go on with the first number that's left.", None)]
    alone = [c[0] for c in found if len(c) == 1]
    note = "Everything can go everywhere." if len(found) == 1 else f"There are {len(found)} orbits." + (f" {_listed(alone[:MAX_ROWS])} never {'moves' if len(alone) == 1 else 'move'}." if alone else "")
    return found, steps, note


def groupsize(gens: list[list[int]]) -> tuple:
    chain = _chain(gens)
    size = math.prod(k for _, k in chain)
    if not chain:
        return 1, [("Nothing moves.", None)], "", None
    steps = [(f"{chain[0][0]} can go to {_s(chain[0][1], 'place')}.", None)]
    if len(chain) > 1:
        steps += [(f"While {chain[0][0]} stays, {chain[1][0]} can still go to {_s(chain[1][1], 'place')}, and so on, until everything is fixed.", None), ("Multiply all these numbers.", None)]
    return size, steps, "", {"head": ["Thing", "Places left for it"], "rows": [[str(a), str(b)] for a, b in chain[:MAX_ROWS * 2]]}


def stabilizer(gens: list[list[int]], point: int) -> tuple:
    if not 1 <= point <= len(gens[0]):
        raise MathDomainError(f"The things have the numbers from 1 to {len(gens[0])}.")
    orbit = _orbit(gens, point)
    size = math.prod(k for _, k in _chain(gens))
    steps = [(f"The group has {_s(size, 'member')}.", None), (f"{point} can go to {_s(len(orbit), 'place')}: {_listed(orbit)}", None),
             (f"For each of these places, there are equally many moves. So {size}/{len(orbit)} = {size // len(orbit)} of them leave {point} where it is.", None)]
    return size // len(orbit), steps, f"{len(orbit)} * {size // len(orbit)} = {size}"


# --- solids -------------------------------------------------------------------

#: The name of each solid, how many ways each face can be turned, and its turns: the axis, the angles, how many, and the loops of the faces.
SOLIDS = {
    4: ("tetrahedron", 3, (("a corner and a face", "120°, 240°", 8, (3, 1)), ("the middles of two edges", "180°", 3, (2, 2)))),
    6: ("cube", 4, (("the middles of two faces", "90°, 270°", 6, (4, 1, 1)), ("the middles of two faces", "180°", 3, (2, 2, 1, 1)), ("two corners", "120°, 240°", 8, (3, 3)), ("the middles of two edges", "180°", 6, (2, 2, 2)))),
    8: ("octahedron", 3, (("two corners", "90°, 270°", 6, (4, 4)), ("two corners", "180°", 3, (2, 2, 2, 2)), ("the middles of two faces", "120°, 240°", 8, (3, 3, 1, 1)), ("the middles of two edges", "180°", 6, (2, 2, 2, 2)))),
    12: ("dodecahedron", 5, (("the middles of two faces", "72°, 144°, 216°, 288°", 24, (5, 5, 1, 1)), ("two corners", "120°, 240°", 20, (3,) * 4), ("the middles of two edges", "180°", 15, (2,) * 6))),
    20: ("icosahedron", 3, (("two corners", "72°, 144°, 216°, 288°", 24, (5,) * 4), ("the middles of two faces", "120°, 240°", 20, (3,) * 6 + (1, 1)), ("the middles of two edges", "180°", 15, (2,) * 10))),
}


def _solid(faces: int) -> tuple:
    if faces not in SOLIDS:
        raise MathDomainError("There are only five regular solids. They have 4, 6, 8, 12 or 20 faces.")
    return SOLIDS[faces]


def solid(faces: int) -> tuple:
    name, corners, turns = _solid(faces)
    rows = [["none", "0°", "1"], *([where, angle, str(many)] for where, angle, many, _ in turns)]
    return faces * corners, [(f"This is the {name}. Each of its {faces} faces can lie at the bottom.", None), (f"Then there are {corners} ways to turn it on that face: {faces} * {corners}", None)], \
        "", {"head": ["Axis through", "Turned by", "How many"], "rows": rows}


# --- patterns -----------------------------------------------------------------

def _count(kinds: list[tuple[int, tuple]], colors: int) -> tuple:
    """Burnside's lemma, for kinds of moves with their number and the lengths of their loops."""
    size = sum(m for m, _ in kinds)
    total = sum(m * colors ** len(ls) for m, ls in kinds)
    shown = kinds[:MAX_ROWS]
    rows = [[_said_lengths(ls), str(m), str(colors ** len(ls)), str(m * colors ** len(ls))] for m, ls in shown]
    steps = [("A move keeps a pattern if each of its loops has only one color. So count the loops.", None), (f"Add up what all {_s(size, 'move')} keep: {total}", None),
             (f"The number of different patterns is the average: {total}/{size} = {total // size}", None)]
    n = sum(kinds[0][1])
    return total // size, steps, f"Without the group, there are {_power(colors, n)} patterns.", {"head": ["Loops", "Moves", "Each keeps", "Together"], "rows": rows}


def _power(k: int, n: int) -> str:
    return str(k ** n) if len(str(k ** n)) < 16 else f"{k}^{n}"


def _kinds(gens: list[list[int]]) -> list[tuple[int, tuple]]:
    found = Counter(_lengths(list(p)) for p in _everything(gens))
    return [(found[ls], ls) for ls in sorted(found, key=lambda ls: (-len(ls), ls))]


def patterns(gens: list[list[int]], colors: int) -> tuple:
    _colors(colors)
    return _count(_kinds(gens), colors)


def paint(faces: int, colors: int) -> tuple:
    _colors(colors)
    name, _, turns = _solid(faces)
    value, steps, note, table = _count([(1, (1,) * faces), *((many, ls) for _, _, many, ls in turns)], colors)
    return value, [(f"The {name} has {1 + sum(t[2] for t in turns)} turns.", None), *steps], note, table


def _cut(ls: tuple, sizes: tuple) -> int:
    """How many ways there are to give each loop a color, so that the colors cover as many things as they should."""
    ways = {sizes: 1}
    for k in ls:
        new: dict[tuple, int] = {}
        for left, m in ways.items():
            for i, x in enumerate(left):
                if x >= k:
                    key = (*left[:i], x - k, *left[i + 1:])
                    new[key] = new.get(key, 0) + m
        ways = new
    return ways.get((0,) * len(sizes), 0)


def inventory(gens: list[list[int]], sizes: list[int]) -> tuple:
    n = len(gens[0])
    if len(sizes) > 6 or n > 30:
        raise MathLimitError("At most 6 colors and 30 things here.")
    if min(sizes) < 0 or sum(sizes) != n:
        raise MathDomainError(f"The numbers of the colors have to add up to {n}, because that many things are painted.")
    kinds = _kinds(gens)
    rows = [[_said_lengths(ls), str(m), str(_cut(ls, tuple(sizes)))] for m, ls in kinds]
    size, total = sum(m for m, _ in kinds), sum(m * int(row[2]) for (m, _), row in zip(kinds, rows))
    steps = [(f"The colors are used {_listed(sizes)} times. Each loop gets one color, so count how the loops can be shared out.", None),
             (f"All {_s(size, 'move')} together keep {total} patterns, and {total}/{size} = {total // size}.", None)]
    return total // size, steps, "", {"head": ["Loops", "Moves", "Each keeps"], "rows": rows[:MAX_ROWS]}


def cycleindex(gens: list[list[int]]) -> tuple:
    """The text of the polynomial, the steps and a note."""
    kinds = _kinds(gens)
    if len(kinds) > MAX_ROWS:
        raise MathLimitError(f"This group has more than {MAX_ROWS} kinds of moves.")
    size = sum(m for m, _ in kinds)
    terms = []
    for m, ls in kinds:
        count = Counter(ls)
        terms.append((f"{m}*" if m > 1 else "") + "*".join(f"x_{k}" + (f"^{count[k]}" if count[k] > 1 else "") for k in sorted(count)))
    text = " + ".join(terms)
    return text if size == 1 else f"({text})/{size}", [("Write x_1 for each thing that stays, x_2 for each loop of 2, and so on. Multiply them for each move, and take the average.", None)], \
        "Put in the number of colors for every x, and you get the number of patterns."


def _divisors(n: int) -> list[int]:
    return [d for d in range(1, n + 1) if n % d == 0]


def _phi(n: int) -> int:
    return sum(1 for k in range(1, n + 1) if math.gcd(k, n) == 1)


def _beads(n: int, colors: int) -> tuple:
    if not 1 <= n <= 200:
        raise MathLimitError("From 1 to 200 beads.")
    _colors(colors)
    rows, total = [], 0
    for d in _divisors(n):
        kept = colors ** (n // d)
        total += _phi(d) * kept
        rows.append([f"{_s(n // d, 'loop')} of {d}", str(_phi(d)), _power(colors, n // d)])
    return rows, total


def _shorter(n: int) -> str:
    return str(n) if len(str(n)) < 40 else f"a number with {len(str(n))} digits"


def necklaces(n: int, colors: int) -> tuple:
    rows, total = _beads(n, colors)
    steps = [(f"There are {_s(n, 'turn')}. A turn cuts the beads into equal loops, and each loop needs one color.", None),
             (f"All turns together keep {_shorter(total)} patterns. Divide by {n}.", None)]
    return total // n, steps, "Flipping isn't allowed here. If it is, use bracelets.", {"head": ["Loops", "Turns", "Each keeps"], "rows": rows}


def bracelets(n: int, colors: int) -> tuple:
    rows, total = _beads(n, colors)
    if n % 2:
        flips = [(n, (n + 1) // 2, "one bead stays")]
    else:
        flips = [(n // 2, n // 2 + 1, "two beads stay"), (n // 2, n // 2, "no bead stays")]
    for many, loops, how in flips:
        total += many * colors ** loops
        rows.append([f"flip, {how}: {_s(loops, 'loop')}", str(many), _power(colors, loops)])
    steps = [(f"There are {_s(n, 'turn')} and {_s(n, 'flip')}. Each loop of a move needs one color.", None), (f"All of them together keep {_shorter(total)} patterns. Divide by {2 * n}.", None)]
    return total // (2 * n), steps, "", {"head": ["Loops", "Moves", "Each keeps"], "rows": rows}


# --- puzzles ------------------------------------------------------------------

def commutator(a: list[int], b: list[int]) -> tuple:
    p = _after(_after(a, b), _after(_back(a), _back(b)))
    first, second = ([i for i, k in enumerate(x, 1) if i != k] for x in (a, b))
    both = [x for x in first if x in second]
    moved = sum(len(c) for c in _loops(p))
    steps = [(f"a b a^-1 b^-1, the right one first, with a = {_as_loops(a)} and b = {_as_loops(b)}.", None),
             (f"Both of them move {_listed(both)}." if both else "They move different things, so they don't get into each other's way.", None)]
    return ("word", _as_loops(p)), steps, "a and b commute." if not moved else f"It moves only {moved} of {len(p)} things." if moved < len(p) else "It moves everything."


def _moves(gens: list[list[int]], names: list[str]) -> list[tuple[str, list[int]]]:
    out = []
    for g, name in zip(gens, names):
        out.append((name, g))
        if _back(g) != g:
            out.append((f"{name}'", _back(g)))
    return out


def _search(gens: list[list[int]], names: list[str], goal: tuple | None = None) -> tuple[dict, dict]:
    """How far away every position is, and the last move to it."""
    start = tuple(range(1, len(gens[0]) + 1))
    far, last, todo = {start: 0}, {}, [start]
    moves = _moves(gens, names)
    for p in todo:
        if p == goal:
            break
        for name, g in moves:
            q = tuple(g[k - 1] for k in p)
            if q not in far:
                if len(far) >= MAX_POSITIONS:
                    raise MathLimitError(f"This puzzle has more than {MAX_POSITIONS} positions, too many to go through one by one.")
                far[q], last[q] = far[p] + 1, (name, p)
                todo.append(q)
    return far, last


def farthest(gens: list[list[int]], names: list[str]) -> tuple:
    far, _ = _search(gens, names)
    count = Counter(far.values())
    top = max(count)
    steps = [("Start with the solved puzzle, and try every move and every way back. Then do the same with everything new, again and again.", None)]
    return top, steps, f"There are {_s(len(far), 'position')}. {'One of them needs' if count[top] == 1 else f'{count[top]} of them need'} {_s(top, 'move')}, and none needs more.", \
        {"head": ["Moves", "Positions"], "rows": [[str(k), str(count[k])] for k in range(top + 1)][:MAX_ROWS * 2]}


def fewestmoves(gens: list[list[int]], names: list[str], goal: list[int]) -> tuple:
    size = math.prod(k for _, k in _chain(gens))
    if math.prod(k for _, k in _chain([*gens, goal])) != size:
        return ("word", "impossible"), [(f"The moves make {_s(size, 'position')}, and this one isn't among them.", None)], ""
    _, last = _search(gens, names, tuple(goal))
    at, way = tuple(goal), []
    while at in last:
        name, at = last[at]
        way.append(name)
    steps = [(f"{name} = {_as_loops(g)}", None) for name, g in zip(names, gens)]
    return ("word", " ".join(reversed(way)) or "no move"), steps, f"{_s(len(way), 'move')}, done from left to right. There's no shorter way. The mark ' means the way back."


# --- Rubik's cube -------------------------------------------------------------

FACES = {"U": (0, 1, 0), "R": (1, 0, 0), "F": (0, 0, 1), "D": (0, -1, 0), "L": (-1, 0, 0), "B": (0, 0, -1)}
CUBE = 48


def _stickers() -> list[tuple]:
    """The place and the side of each sticker that can move, face by face."""
    out = []
    r = (-1, 0, 1)
    for side in FACES.values():
        out += [((x, y, z), side) for x in r for y in r for z in r if x * side[0] + y * side[1] + z * side[2] == 1 and abs(x) + abs(y) + abs(z) > 1]
    return out


STICKERS = _stickers()


def _turned(v: tuple, n: tuple) -> tuple:
    """A quarter turn like a clock, if you look at the face n."""
    k = v[0] * n[0] + v[1] * n[1] + v[2] * n[2]
    side = (n[1] * v[2] - n[2] * v[1], n[2] * v[0] - n[0] * v[2], n[0] * v[1] - n[1] * v[0])
    return tuple(k * a - b for a, b in zip(n, side))


def face_turn(name: str) -> list[int]:
    n = FACES[name]
    place = {s: i for i, s in enumerate(STICKERS, 1)}
    return [place[(_turned(at, n), _turned(side, n))] if at[0] * n[0] + at[1] * n[1] + at[2] * n[2] == 1 else i for i, (at, side) in enumerate(STICKERS, 1)]


def _piece(at: tuple) -> str:
    """Its sides: up or down first, then front or back, then right or left."""
    x, y, z = at
    return {1: "U", -1: "D", 0: ""}[y] + {1: "F", -1: "B", 0: ""}[z] + {1: "R", -1: "L", 0: ""}[x]


def rubik(p: list[int]) -> tuple:
    if not _loops(p):
        return 1, [("The moves are done from left to right.", None)], "Nothing moves. The cube is solved again.", None
    pieces: dict[str, int] = {}     # the first sticker of each piece
    for i, (at, _) in enumerate(STICKERS, 1):
        pieces.setdefault(_piece(at), i)
    seen: set[str] = set()
    rows, homes = [], []
    many = {2: 0, 3: 0}
    for name in sorted(pieces, key=lambda w: (-len(w), pieces[w])):
        way, i = [], pieces[name]
        if name in seen:
            continue
        while (here := _piece(STICKERS[i - 1][0])) not in way:
            way.append(here)
            i = p[i - 1]
        seen.update(way)
        turned = i != pieces[name]
        if len(way) == 1 and not turned:
            continue
        many[len(name)] += len(way)
        homes.append(len(way) * (len(name) if turned else 1))
        what = "corner" if len(name) == 3 else "edge"
        rows.append([_s(len(way), what), " ".join(way), ("twisted" if what == "corner" else "flipped") if turned else "straight", str(homes[-1])])
    n = math.lcm(*homes)
    moved = [_s(many[k], what) for k, what in ((3, "corner"), (2, "edge")) if many[k]]
    steps = [("The moves are done from left to right.", None), ("Follow each piece. After a loop, it's back in its place, but maybe twisted or flipped. Then it takes 3 or 2 rounds until it's right.", None)]
    if len(set(homes)) > 1:
        steps.append((f"Everything is home after {n} times, the smallest number that {_listed(sorted(set(homes)))} divide.", None))
    return n, steps, f"It touches {_listed(moved)}" + (f", and leaves the other {_s(20 - sum(many.values()), 'piece')} alone." if sum(many.values()) < 20 else ". That's every piece."), {"head": ["Pieces", "Loop", "After one round", "Home after"], "rows": rows}


def cubelaws(swapped: int, twisted: int, flipped: int) -> tuple:
    if min(swapped, flipped) < 0:
        raise MathDomainError("The number of swaps and of flipped edges can't be below zero.")
    laws = [(swapped % 2 == 0, f"{_s(swapped, 'swap')} of two pieces: " + ("even, so that's fine." if swapped % 2 == 0 else "odd. But each turn makes two loops of 4, one of corners and one of edges, and that's even.")),
            (twisted % 3 == 0, f"The twists of the corners add up to {_s(twisted, 'third')} of a turn: " + ("a multiple of 3, so that's fine." if twisted % 3 == 0 else "no multiple of 3. But each turn of a face adds a multiple of 3.")),
            (flipped % 2 == 0, f"{_s(flipped, 'flipped edge')}: " + ("even, so that's fine." if flipped % 2 == 0 else "odd. But each turn flips 0 or 4 edges."))]
    ok = all(fine for fine, _ in laws)
    return ("word", "possible" if ok else "impossible"), [(text, None) for _, text in laws], "" if ok else "Someone took this cube apart. Out of 12 cubes that are put together at random, 11 can't be solved."
