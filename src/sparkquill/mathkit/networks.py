"""Networks: dots with lines between them. Degrees, ways, trees, colors, pairs, flows, and drawings without crossings.

A network is a list of names and a list of lines ``(i, j, weight)``, with the places of two names in the list, the smaller one first. A
one-way network keeps the direction. Every function gives back its value, the steps in words, a note and a table, and dots are places in
the list there. Mirrored in web/assets/js/core/math/networks.js.
"""
from __future__ import annotations

from ..errors import MathDomainError, MathLimitError

MAX_DOTS = 40
MAX_SEARCH = 10

Line = tuple[int, int, int]


class Net:
    """The dots by name, the lines, and who is next to whom."""

    def __init__(self, names: list[str], lines: list[Line]) -> None:
        if len(names) > MAX_DOTS:
            raise MathLimitError(f"A network can have at most {MAX_DOTS} dots here.")
        self.names, self.lines = names, lines
        self.next: list[list[int]] = [[] for _ in names]
        for a, b, _ in lines:
            self.next[a].append(b)
            self.next[b].append(a)
        for near in self.next:
            near.sort()
        self.weight = {**{(a, b): w for a, b, w in lines}, **{(b, a): w for a, b, w in lines}}

    def __len__(self) -> int:
        return len(self.names)

    def way(self, dots) -> str:
        return " → ".join(self.names[d] for d in dots)

    def few(self, dots) -> str:
        return ", ".join(self.names[d] for d in dots)

    def line(self, a: int, b: int) -> str:
        return f"({self.names[a]}, {self.names[b]})"


def _count(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def _small(net: Net, most: int = MAX_SEARCH) -> None:
    if len(net) > most:
        raise MathLimitError(f"This tries many cases, so it works with at most {most} dots.")


# --- dots, lines and ways -----------------------------------------------------

def degseq(net: Net) -> tuple:
    degrees = [len(near) for near in net.next]
    odd = [d for d in range(len(net)) if degrees[d] % 2]
    steps = [("Count the lines at each dot.", None),
             (f"The sum is {sum(degrees)}, twice the number of lines, because each line has two ends.", None)]
    note = f"{_count(len(net), 'dot')}, {_count(len(net.lines), 'line')}, and {_count(len(odd), 'dot')} with an odd degree."
    table = {"head": ["Dot", "Linked to", "Degree"], "rows": [[net.names[d], net.few(net.next[d]) or "nothing", str(degrees[d])] for d in range(len(net))]}
    return sorted(degrees, reverse=True), steps, note, table


def adjmatrix(net: Net) -> tuple:
    rows = [[1 if b in net.next[a] else 0 for b in range(len(net))] for a in range(len(net))]
    return rows, [], f"The rows and columns stand for {net.few(range(len(net)))}. A 1 means that there's a line.", None


def walks(net: Net, start: int, end: int, length: int) -> tuple:
    if length < 0:
        raise MathDomainError("The number of steps has to be a whole number from 0 up.")
    if length > 60:
        raise MathLimitError("That is more than 60 steps.")
    now = [int(d == start) for d in range(len(net))]
    rows = [["0", *map(str, now)]]
    for k in range(length):
        now = [sum(now[a] for a in net.next[d]) for d in range(len(net))]
        rows.append([str(k + 1), *map(str, now)])
    steps = [(f"Before the first step, there's one way to be at {net.names[start]}: stay there.", None),
             ("In each step, the number at a dot is the sum of the last numbers at the dots next to it.", None)]
    table = {"head": ["Steps", *net.names], "rows": rows} if len(net) <= 12 and length <= 20 else None
    return now[end], steps, "It's a number in a power of the adjacency matrix. A walk may use a line several times.", table


def _reach(net: Net, start: int, without: tuple = ()) -> list[int]:
    seen, out = {start}, [start]
    for d in out:
        for b in net.next[d]:
            if b not in seen and (d, b) != without and (b, d) != without:
                seen.add(b)
                out.append(b)
    return sorted(out)


def components(net: Net) -> tuple:
    out: list[list[int]] = []
    steps = []
    for d in range(len(net)):
        if not any(d in c for c in out):
            out.append(_reach(net, d))
            steps.append((f"From {net.names[d]}, you get to {net.few(x for x in out[-1] if x != d) or 'nothing else'}.", None))
    return out, steps, "It's connected." if len(out) == 1 else f"{len(out)} parts, with no line between them.", None


def bridges(net: Net) -> tuple:
    out = [(a, b) for a, b, _ in net.lines if b not in _reach(net, a, (a, b))]
    steps = [("Take away one line at a time, and look whether its two ends are still connected.", None)]
    note = f"{_count(len(out), 'line')} can't fail without cutting something off." if out else "Any single line can fail, and nothing gets cut off."
    return out, steps, note, None


def hops(net: Net, start: int, end: int | None = None) -> tuple:
    """Rings around the start: everything one step away, then two, and so on."""
    ring, before, dist = [start], {start: start}, {start: 0}
    steps, rows = [], [["0", net.names[start]]]
    while ring:
        new = []
        for d in ring:
            for b in net.next[d]:
                if b not in before:
                    before[b], dist[b] = d, dist[d] + 1
                    new.append(b)
        ring = new
        if ring:
            rows.append([str(len(rows)), net.few(sorted(ring))])
    table = {"head": ["Steps", "Dots"], "rows": rows}
    steps.append(("Go out in rings: first everything next to the start, then everything new next to that.", None))
    if end is None:
        return [(d, dist[d]) for d in sorted(dist)], steps, f"Everything is at most {_count(len(rows) - 1, 'step')} away." if len(dist) == len(net) else "Some dots can't be reached.", table
    if end not in before:
        return ("word", "no way"), steps, f"{net.names[end]} is in another part.", table
    way = _back(before, end)
    steps.append(("Go back from the end, one ring at a time.", None))
    return way, steps, f"{_count(len(way) - 1, 'step')}, and it can't be done with fewer.", table


def _back(before: dict[int, int], end: int) -> list[int]:
    way = [end]
    while before[way[-1]] != way[-1]:
        way.append(before[way[-1]])
    return way[::-1]


def route(net: Net, start: int, end: int) -> tuple:
    """The shortest way by length: always go on from the nearest dot that isn't settled."""
    best, before, done = {start: 0}, {start: start}, []
    steps = []
    while True:
        open_ = [d for d in best if d not in done]
        if not open_:
            return ("word", "no way"), steps, f"{net.names[end]} is in another part.", None
        d = min(open_, key=lambda x: (best[x], x))
        done.append(d)
        if d == end:
            steps.append((f"{net.names[d]} is the nearest open dot now, at {best[d]}. That's the end.", None))
            break
        better = []
        for b in net.next[d]:
            far = best[d] + net.weight[d, b]
            if b not in done and (b not in best or far < best[b]):
                best[b], before[b] = far, d
                better.append(f"{net.names[b]} at {far}")
        steps.append((f"{net.names[d]} is settled at {best[d]}. {'New: ' + ', '.join(better) if better else 'Nothing gets shorter'}.", None))
    return _back(before, end), steps, f"The length is {best[end]}.", None


# --- every line, every dot ----------------------------------------------------

def onestroke(net: Net) -> tuple:
    """A way that uses every line exactly once."""
    used = [d for d in range(len(net)) if net.next[d]]
    if not used:
        raise MathDomainError("There's no line to draw.")
    odd = [d for d in used if len(net.next[d]) % 2]
    if len(_reach(net, used[0])) < len(used):
        return ("word", "not possible"), [("The lines aren't all connected.", None)], "", None
    if len(odd) > 2:
        return ("word", "not possible"), [(f"{len(odd)} dots have an odd degree: {net.few(odd)}. Only the start and the end may be odd.", None)], "", None
    if odd:
        steps = [(f"Two dots have an odd degree, {net.names[odd[0]]} and {net.names[odd[1]]}. So start at one, and end at the other.", None)]
    else:
        steps = [("Every degree is even. So start anywhere, and you'll come back.", None)]
    steps.append(("Walk until you're stuck. Then add a round trip wherever a line is left.", None))
    left = [[*near] for near in net.next]
    stack, way = [odd[0] if odd else used[0]], []
    while stack:
        d = stack[-1]
        if left[d]:
            b = left[d].pop(0)
            left[b].remove(d)
            stack.append(b)
        else:
            way.append(stack.pop())
    return way[::-1], steps, "Every line is used once." + ("" if odd else " It ends where it starts."), None


def roundtrip(net: Net) -> tuple:
    """The shortest round trip through every dot."""
    _small(net)
    best: list = [None, []]
    tried = [0]
    if len(net) < 3:
        raise MathDomainError("A round trip needs at least 3 dots.")

    def go(way: list[int], far: int) -> None:
        if best[0] is not None and far >= best[0]:
            return
        if len(way) == len(net):
            if way[0] in net.next[way[-1]]:
                tried[0] += 1
                far += net.weight[way[-1], way[0]]
                if best[0] is None or far < best[0]:
                    best[:] = [far, [*way, way[0]]]
            return
        for b in net.next[way[-1]]:
            if b not in way:
                go([*way, b], far + net.weight[way[-1], b])
    go([0], 0)
    steps = [(f"Start at {net.names[0]}, and try every order. Give up on a way as soon as it's too long or stuck.", None)]
    if best[0] is None:
        lonely = [d for d in range(len(net)) if len(net.next[d]) < 2]
        why = f"{net.names[lonely[0]]} has fewer than two lines, so you can't get in and out." if lonely else "None of the orders works."
        return ("word", "not possible"), [*steps, (why, None)], "", None
    return best[1], steps, f"The length is {best[0]}.", None


# --- trees --------------------------------------------------------------------

def spantree(net: Net) -> tuple:
    """The cheapest lines that connect everything."""
    group = [*range(len(net))]
    out, steps, total = [], [], 0
    weighted = any(w != 1 for *_, w in net.lines)
    for a, b, w in sorted(net.lines, key=lambda x: (x[2], x[0], x[1])):
        price = f" for {w}" if weighted else ""
        if group[a] == group[b]:
            steps.append((f"Leave out {net.line(a, b)}{price}. It would close a circle.", None))
            continue
        steps.append((f"Take {net.line(a, b)}{price}.", None))
        out.append((a, b))
        total += w
        old, new = group[b], group[a]
        group = [new if g == old else g for g in group]
        if len(out) == len(net) - 1:
            break
    if len(out) < len(net) - 1:
        raise MathDomainError("There's no tree, because the network isn't connected.")
    return sorted(out), steps, f"The sum is {total}." if weighted else f"{_count(len(out), 'line')} for {_count(len(net), 'dot')}.", None


def treecount(net: Net) -> tuple:
    """How many trees with all the dots there are, by a determinant."""
    size = len(net) - 1
    rows = [[len(net.next[a]) if a == b else -int(b in net.next[a]) for b in range(size)] for a in range(size)]
    steps = [("Make a matrix with the degrees on the diagonal, and a -1 for each line.", None),
             (f"Leave out the row and the column of {net.names[-1]}. The determinant is the answer.", ("group", "[", "]", *(("group", "[", "]", *(("num", str(v)) if v >= 0 else ("neg", ("num", str(-v))) for v in r)) for r in rows)) if 0 < size <= 6 else None)]
    last, m = 1, [[*r] for r in rows]
    for k in range(size):
        if not m[k][k]:  # a part that isn't connected to the last dot
            return 0, steps, "It isn't connected, so there's no such tree.", None
        for i in range(k + 1, size):
            for j in range(k + 1, size):
                m[i][j] = (m[i][j] * m[k][k] - m[i][k] * m[k][j]) // last
        last = m[k][k]
    return last, steps, "", None


# --- teams, colors and pairs --------------------------------------------------

def _teams(net: Net) -> tuple[list[int], list[int]]:
    """A team, 0 or 1, for each dot, and an odd circle if there is one."""
    team = [-1] * len(net)
    for start in range(len(net)):
        if team[start] >= 0:
            continue
        team[start], order, before = 0, [start], {start: start}
        for d in order:
            for b in net.next[d]:
                if team[b] < 0:
                    team[b], before[b] = 1 - team[d], d
                    order.append(b)
                elif team[b] == team[d]:
                    one, two = _back(before, d), _back(before, b)
                    while len(one) > 1 and len(two) > 1 and one[1] == two[1]:
                        one, two = one[1:], two[1:]
                    return team, [*one, *two[::-1]]
    return team, []


def twoteams(net: Net) -> tuple:
    team, circle = _teams(net)
    steps = [("Put a dot into the first team, everything next to it into the second one, and so on.", None)]
    if circle:
        steps.append((f"This circle has an odd length, {len(circle) - 1}: {net.way(circle)}.", None))
        return ("word", "not possible"), steps, "", None
    return [[d for d in range(len(net)) if team[d] == t] for t in (0, 1)], steps, "Every line goes from one team to the other.", None


def colors(net: Net) -> tuple:
    """The smallest number of colors, so that no line joins two dots with the same one."""
    _small(net, 12)
    order = sorted(range(len(net)), key=lambda d: (-len(net.next[d]), d))
    color = [0] * len(net)

    def paint(k: int, most: int) -> bool:
        if k == len(order):
            return True
        d = order[k]
        for c in range(1, min(most, max(color) + 1) + 1):
            if all(color[b] != c for b in net.next[d]):
                color[d] = c
                if paint(k + 1, most):
                    return True
                color[d] = 0
        return False
    many = 1
    while not paint(0, many):
        many += 1
    clique = _all_linked(net)
    steps = [(f"{net.few(clique)} are all linked to each other, so they need {_count(len(clique), 'color')}." if len(clique) > 1 else "There's no line, so one color is enough.", None)]
    if many > len(clique):
        steps.append((f"With {_count(many - 1, 'color')}, none of the ways to paint it works.", None))
    steps.append((f"With {_count(many, 'color')}, it works.", None))
    table = {"head": ["Color", "Dots"], "rows": [[str(c), net.few(d for d in range(len(net)) if color[d] == c)] for c in range(1, many + 1)]}
    return many, steps, "", table


def _all_linked(net: Net) -> list[int]:
    best: list[int] = []

    def grow(have: list[int], rest: list[int]) -> None:
        nonlocal best
        if len(have) > len(best):
            best = have
        for i, d in enumerate(rest):
            grow([*have, d], [x for x in rest[i + 1:] if x in net.next[d]])
    grow([], [*range(len(net))])
    return best


def matching(net: Net) -> tuple:
    """As many pairs as possible between two teams."""
    team, circle = _teams(net)
    if circle:
        raise MathDomainError(f"This needs two teams, but {net.way(circle)} is a circle with an odd length.")
    mate: dict[int, int] = {}
    steps = []
    stuck: list[int] = []
    for start in (d for d in range(len(net)) if team[d] == 0):
        order, before = [start], {}
        end = None
        for d in order:
            for b in net.next[d]:
                if b not in before:
                    before[b] = d
                    if b not in mate:
                        end = b
                        break
                    order.append(mate[b])
            if end is not None:
                break
        if end is None:
            stuck = stuck or sorted(order)
            steps.append((f"{net.names[start]} stays alone.", None))
            continue
        way = [end]
        while way[-1] != start:
            d = before[way[-1]]
            way.append(d)
            if d != start:
                way.append(mate[d])
        way.reverse()
        for a, b in zip(way[::2], way[1::2]):
            mate[a], mate[b] = b, a
        steps.append((f"{net.names[start]} takes {net.names[end]}." if len(way) == 2 else f"{net.names[start]} needs a swap: {net.way(way)}. Every second line is new.", None))
    pairs = sorted((a, mate[a]) for a in mate if team[a] == 0)
    note = f"{_count(len(pairs), 'pair')}."
    if stuck:
        near = sorted({b for d in stuck for b in net.next[d]})
        note += f" More isn't possible: {net.few(stuck)} together have only {net.few(near) or 'nobody'} to choose from."
    return pairs, steps, note, None


# --- flows --------------------------------------------------------------------

def maxflow(names: list[str], lines: list[Line], start: int, end: int) -> tuple:
    """As much as possible from the start to the end, through lines with a direction and a limit."""
    if start == end:
        raise MathDomainError("The start and the end have to be different.")
    if len(names) > MAX_DOTS:
        raise MathLimitError(f"A network can have at most {MAX_DOTS} dots here.")
    room: dict[tuple[int, int], int] = {}
    for a, b, w in lines:
        room[a, b] = room.get((a, b), 0) + w
        room.setdefault((b, a), 0)
    total, steps = 0, []
    while True:
        before, order = {start: start}, [start]
        for d in order:
            for b in range(len(names)):
                if b not in before and room.get((d, b), 0) > 0:
                    before[b] = d
                    order.append(b)
        if end not in before:
            break
        way = _back(before, end)
        least = min(room[a, b] for a, b in zip(way, way[1:]))
        for a, b in zip(way, way[1:]):
            room[a, b] -= least
            room[b, a] += least
        total += least
        if len(steps) < 40:
            steps.append((f"Send {least} along {' → '.join(names[d] for d in way)}.", None))
    cut = [(a, b, w) for a, b, w in lines if a in before and b not in before]
    listed = ", ".join(f"({names[a]}, {names[b]})" for a, b, _ in cut)
    full = f"The line {listed} is full, and it lets" if len(cut) == 1 else f"The lines {listed} are full, and together they let"
    steps.append((f"Now every way is blocked. {full} {total} through." if total else f"There's no way from {names[start]} to {names[end]}.", None))
    flow = {(a, b): max(0, w - room[a, b]) for a, b, w in lines}
    table = {"head": ["Line", "Used", "Limit"], "rows": [[f"({names[a]}, {names[b]})", str(flow[a, b]), str(w)] for a, b, w in lines]}
    return total, steps, "", table


# --- the same network, and drawings -------------------------------------------

def samenet(one: Net, two: Net) -> tuple:
    """Who is who, if two networks differ only in their names."""
    def no(why: str) -> tuple:
        return ("word", "different"), [(why, None)], "", None
    if len(one) != len(two):
        return no(f"One has {_count(len(one), 'dot')}, the other one has {len(two)}.")
    if len(one.lines) != len(two.lines):
        return no(f"One has {_count(len(one.lines), 'line')}, the other one has {len(two.lines)}.")
    degrees = [sorted((len(near) for near in net.next), reverse=True) for net in (one, two)]
    if degrees[0] != degrees[1]:
        return no(f"The degrees are different: {', '.join(map(str, degrees[0]))} and {', '.join(map(str, degrees[1]))}.")
    _small(one)
    order = sorted(range(len(one)), key=lambda d: (-len(one.next[d]), d))
    image: dict[int, int] = {}

    def match(k: int) -> bool:
        if k == len(order):
            return True
        d = order[k]
        for e in range(len(two)):
            if e not in image.values() and len(two.next[e]) == len(one.next[d]) and all((b in one.next[d]) == (image[b] in two.next[e]) for b in image):
                image[d] = e
                if match(k + 1):
                    return True
                del image[d]
        return False
    if not match(0):
        return no("The dots, the lines and the degrees fit, but none of the ways to give out the names works.")
    steps = [("Both have the same number of dots and lines, and the same degrees.", None), ("With these partners, every line of one is a line of the other.", None)]
    return [(d, image[d]) for d in range(len(one))], steps, "It's the same network with other names.", None


def _blocks(net: Net) -> list[set[tuple[int, int]]]:
    """The lines in groups: two lines belong together if a circle goes through both."""
    found, low, stack, out = {}, {}, [], []

    def visit(d: int, before: int) -> None:
        found[d] = low[d] = len(found)
        for b in net.next[d]:
            if b == before:
                continue
            if b in found:
                if found[b] < found[d]:
                    stack.append((d, b))
                    low[d] = min(low[d], found[b])
                continue
            stack.append((d, b))
            visit(b, d)
            low[d] = min(low[d], low[b])
            if low[b] >= found[d]:
                block = set()
                while True:
                    line = stack.pop()
                    block.add((min(line), max(line)))
                    if line == (d, b):
                        break
                out.append(block)
    for d in range(len(net)):
        if d not in found:
            visit(d, -1)
    return out


def _circle_in(near: dict[int, list[int]]) -> list[int]:
    way = [min(near)]
    while True:
        b = next(x for x in near[way[-1]] if len(way) < 2 or x != way[-2])
        if b in way:
            return way[way.index(b):]
        way.append(b)


def _fits(block: set[tuple[int, int]]) -> bool:
    """Whether one block can be drawn without crossings: draw a circle, then add one piece after the other, each one inside a face."""
    near: dict[int, list[int]] = {}
    for a, b in sorted(block):
        near.setdefault(a, []).append(b)
        near.setdefault(b, []).append(a)
    if len(block) < 9 or len(near) < 5:
        return True
    if len(block) > 3 * len(near) - 6:
        return False
    circle = _circle_in(near)
    faces = [circle, circle[:]]
    drawn = {(min(p), max(p)) for p in zip(circle, circle[1:] + circle[:1])}
    dots = set(circle)
    while len(drawn) < len(block):
        pieces = []  # (the dots where it touches the drawing, the lines next to each of its dots)
        for a, b in sorted(block - drawn):
            if a in dots and b in dots:
                pieces.append(({a, b}, {a: [b], b: [a]}))
        seen: set[int] = set()
        for start in sorted(set(near) - dots):
            if start in seen:
                continue
            seen.add(start)
            inside, touch = [start], set()
            for d in inside:
                for b in near[d]:
                    if b in dots:
                        touch.add(b)
                    elif b not in seen:
                        seen.add(b)
                        inside.append(b)
            pieces.append((touch, {**{d: near[d] for d in inside}, **{d: [b for b in near[d] if b in inside] for d in touch}}))
        options = [[f for f in faces if touch <= set(f)] for touch, _ in pieces]
        if any(not fit for fit in options):
            return False
        k = next((i for i, fit in enumerate(options) if len(fit) == 1), 0)
        touch, links = pieces[k]
        face = options[k][0]
        start = min(touch)
        before, order, end = {start: start}, [start], None
        for d in order:
            for b in links[d]:
                if b not in before and (d != start or b not in dots or len(links) == 2):
                    before[b] = d
                    if b in dots:
                        end = b
                        break
                    order.append(b)
            if end is not None:
                break
        way = _back(before, end)
        drawn |= {(min(p), max(p)) for p in zip(way, way[1:])}
        dots |= set(way)
        i = face.index(start)
        turned = face[i:] + face[:i]
        j = turned.index(end)
        at = next(n for n, f in enumerate(faces) if f is face)
        faces[at:at + 1] = [turned[:j] + way[::-1][:-1], way[:-1] + turned[j:]]
    return True


def planar(net: Net) -> tuple:
    """Whether it can be drawn so that no lines cross."""
    dots, lines = len(net), len(net.lines)
    steps = []
    if dots >= 3 and lines > 3 * dots - 6:
        steps.append((f"With {dots} dots, there's room for at most 3 · {dots} - 6 = {3 * dots - 6} lines without a crossing. Here are {lines}.", None))
        return False, steps, "", None
    if all(map(_fits, _blocks(net))):
        parts = len(components(net)[0])
        faces = lines - dots + 1 + parts
        steps.append(("Draw a circle, and then add one piece after the other, each one inside a face. It works out.", None))
        return True, steps, f"The drawing has {_count(faces, 'face')}, with the one outside.", None
    if not _teams(net)[1] and lines > 2 * dots - 4:
        steps.append((f"It has two teams, so each face has at least 4 sides, and there's room for at most 2 · {dots} - 4 = {2 * dots - 4} lines. Here are {lines}.", None))
    else:
        steps.append(("Draw a circle, and then add one piece after the other. At some point, a piece fits into no face.", None))
    return False, steps, "K5 or K3,3 is hidden in it.", None
