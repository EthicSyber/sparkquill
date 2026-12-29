"""Symmetries and groups: mix-ups of a row of things, their loops and swaps, tables of a rule, clocks that run side by side.

A mix-up is a permutation, as the list of the places where 1, 2, 3 and so on go. A function gives back its value, the steps in
words, a note and a table. Mirrored in web/assets/js/core/math/symmetry.js.
"""
from __future__ import annotations

import math

from ..errors import MathDomainError, MathLimitError
from .numbers import factorize

MAX_THINGS = 100    # in a mix-up
MAX_MEMBERS = 24    # of a set with a rule
MAX_ROWS = 24
MOST = 10 ** 12


def _s(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _listed(words) -> str:
    words = [str(w) for w in words]
    return words[0] if len(words) == 1 else f"{', '.join(words[:-1])} and {words[-1]}"


def _written(p: list[int]) -> str:
    return f"[{', '.join(map(str, p))}]"


def _loop(c) -> str:
    return f"({' '.join(map(str, c))})"


def _loops(p: list[int]) -> list[list[int]]:
    """The loops with more than one member, each from its smallest one."""
    seen: set[int] = set()
    out = []
    for i in range(1, len(p) + 1):
        c = []
        while i not in seen:
            seen.add(i)
            c.append(i)
            i = p[i - 1]
        if len(c) > 1:
            out.append(c)
    return out


def _as_loops(p: list[int]) -> str:
    return "".join(map(_loop, _loops(p))) or "nothing moves"


def _after(p: list[int], q: list[int]) -> list[int]:
    """First q, then p."""
    return [p[k - 1] for k in q]


def _from(loops: list[list[int]], size: int) -> list[int]:
    p = list(range(1, size + 1))
    for c in loops:
        for a, b in zip(c, [*c[1:], c[0]]):
            p[a - 1] = b
    return p


def _few(p: list[int]) -> None:
    if len(p) > MAX_THINGS:
        raise MathLimitError(f"At most {MAX_THINGS} things can be mixed here.")


# --- shapes -------------------------------------------------------------------

def symmetries(n: int) -> tuple:
    """Every way to put a polygon with equal sides back into its place."""
    if not 3 <= n <= 12:
        raise MathLimitError("The polygon needs from 3 to 12 corners.")
    rows = []
    for k in range(n):
        p = [(i + k) % n + 1 for i in range(n)]
        whole = 360 * k // n if 360 * k % n == 0 else f"{360 * k}/{n}"
        rows.append([f"turn by {whole}°" if k else "leave it", _written(p), _as_loops(p)])
    for c in range(n):
        p = [(c - i) % n + 1 for i in range(n)]
        fixed = [i + 1 for i in range(n) if p[i] == i + 1]
        where = f"corner {fixed[0]}" if len(fixed) == 1 else f"corners {fixed[0]} and {fixed[1]}" if fixed else "the middles of two sides"
        rows.append([f"flip through {where}", _written(p), _as_loops(p)])
    return 2 * n, [(f"Corner 1 can go to {n} places.", None), ("Its neighbor, corner 2, can then be on either side of it. After that, everything is fixed.", None)], \
        f"{n} turns and {n} flips.", {"head": ["Move", "Where 1, 2, 3 ... go", "Loops"], "rows": rows}


# --- mix-ups ------------------------------------------------------------------

def mixup(loops: list[list[int]]) -> tuple:
    seen: dict[int, int] = {}
    for c in loops:
        for x in c:
            if not 1 <= x <= MAX_THINGS:
                raise MathDomainError(f"The numbers in a loop go from 1 to {MAX_THINGS}.")
            if x in seen:
                raise MathDomainError(f"{x} is there twice. Loops can't share a member.", hint="For two mix-ups after each other, use compose.")
            seen[x] = 1
    p = _from(loops, max(seen))
    steps = []
    for c in loops:
        ways = [f"{a} goes to {b}" for a, b in zip(c, c[1:])]
        steps.append((f"{_loop(c)}: {', '.join(ways)}, and {c[-1]} goes back to {c[0]}." if ways else f"{_loop(c)}: {c[0]} stays.", None))
    still = [i for i in range(1, len(p) + 1) if i not in seen]
    return p, steps, f"{_listed(still)} {'stays' if len(still) == 1 else 'stay'} in place." if still else ""


def undo(p: list[int]) -> tuple:
    _few(p)
    back = [0] * len(p)
    for i, k in enumerate(p, 1):
        back[k - 1] = i
    i = next((i for i, k in enumerate(p, 1) if i != k), 1)
    steps = [(f"Turn every arrow around. {i} goes to {p[i - 1]}, so {p[i - 1]} has to go back to {i}, and so on.", None)] if _loops(p) else []
    if _loops(p):
        steps.append((f"In loops: {_as_loops(p)} becomes {_as_loops(back)}.", None))
    return back, steps, "It undoes itself." if back == p else ""


def home(p: list[int]) -> tuple:
    """How often a mix-up is done until everything is back."""
    _few(p)
    loops = _loops(p)
    if not loops:
        return 1, [("Nothing moves, so everything is home after one time.", None)], "", None
    sizes = [len(c) for c in loops]
    n = math.lcm(*sizes)
    steps = [(f"The loops: {_as_loops(p)}", None),
             (f"A loop of {sizes[0]} is home after {sizes[0]} times." if len(set(sizes)) == 1 else f"Their lengths are {_listed(sizes)}. Each loop is home after as many times.", None)]
    if len(set(sizes)) > 1:
        steps.append((f"All of them are home together after {n} times, the smallest number that all lengths divide.", None))
    if n > 12 or len(p) > 12:
        return n, steps, "", None
    now, rows = list(range(1, len(p) + 1)), []
    for k in range(1, n + 1):
        now = _after(p, now)
        rows.append([str(k), _written(now), _as_loops(now)])
    return n, steps, "", {"head": ["Times", "Where 1, 2, 3 ... go", "Loops"], "rows": rows}


def repeat(p: list[int], n: int) -> tuple:
    _few(p)
    if abs(n) > MOST:
        raise MathLimitError("At most 10^12 times.")
    loops = _loops(p)
    out = list(range(1, len(p) + 1))
    for c in loops:
        for i, a in enumerate(c):
            out[a - 1] = c[(i + n) % len(c)]
    steps = [] if n >= 0 else [("A negative number means the way back.", None)]
    steps += [(f"{_loop(c)} has the length {len(c)}, and {n} leaves the rest {n % len(c)}. So each member goes {_s(n % len(c), 'place')} on." if n % len(c)
               else f"{_loop(c)} has the length {len(c)}, which divides {n}. So it's home.", None) for c in loops[:MAX_ROWS]]
    return out, steps, f"In loops: {_as_loops(out)}" if _loops(out) else "Everything is back in its place."


def swaps(p: list[int]) -> tuple:
    _few(p)
    loops = _loops(p)
    out = [[c[0], x] for c in loops for x in reversed(c[1:])]
    if not out:
        return ("word", "no swap"), [], "Nothing moves. 0 swaps, so it's even."
    steps = [(f"{_loop(c)} takes {_s(len(c) - 1, 'swap')}, one less than its length.", None) for c in loops[:MAX_ROWS]]
    odd = len(out) % 2
    return out, steps, f"The last swap is done first. {_s(len(out), 'swap')}, so it's {'odd' if odd else 'even'}. Every other way takes an {'odd' if odd else 'even'} number, too."


# --- cards and tiles ----------------------------------------------------------

def _doubling(m: int) -> int:
    """How often 1 is doubled until it leaves the rest 1 again, for an odd m."""
    if m == 1:
        return 1
    k, x = 1, 2 % m
    while x != 1:
        k, x = k + 1, x * 2 % m
    return k


def riffle(n: int) -> tuple:
    """Perfect shuffles until the deck is back in order."""
    if n < 2 or n % 2:
        raise MathDomainError("A perfect shuffle needs two halves, so an even number of cards.")
    if n > 10000:
        raise MathLimitError("At most 10,000 cards.")
    out, inside = _doubling(n - 1), _doubling(n + 1)
    steps = [(f"Count the places from 0 to {n - 1}. The card at the place k goes to 2k. If that's too far, take away {n - 1}.", None),
             (f"So look for the power of 2 that leaves the rest 1, divided by {n - 1}. That's 2^{out}." if n > 2 else "With two cards, nothing moves.", None)]
    return out, steps, f"That's with the top card staying on top. If the top card goes to the second place, it takes {_s(inside, 'shuffle')}."


def fifteen(tiles: list[int]) -> tuple:
    """Whether a sliding puzzle can be solved. 0 is the gap."""
    side = math.isqrt(len(tiles))
    if side * side != len(tiles) or not 2 <= side <= 8:
        raise MathDomainError("A sliding puzzle is a square with 4, 9, 16 or more places.", hint="Write the rows after each other, with 0 for the gap.")
    if sorted(tiles) != list(range(len(tiles))):
        raise MathDomainError(f"The puzzle needs every number from 0 to {len(tiles) - 1} once. 0 is the gap.")
    n = len(tiles)
    p = [t or n for t in tiles]
    need = sum(len(c) - 1 for c in _loops(p))
    spot = tiles.index(0)
    way = (side - 1 - spot // side) + (side - 1 - spot % side)
    fits = need % 2 == way % 2
    kind = ["even", "odd"]
    steps = [("Each move swaps a tile with the gap. The goal has the gap in the last corner.", None),
             (f"It takes {_s(need, 'swap')} to put everything in its place. That's {kind[need % 2]}.", None),
             (f"The gap is {_s(way, 'step')} away from its corner. So the number of moves is {kind[way % 2]}.", None)]
    return ("word", "solvable" if fits else "not solvable"), steps, "Both are of the same kind." if fits else "The two don't go together. Swap any two tiles by hand, and it works."


# --- a set with a rule --------------------------------------------------------

def _grid(names: list[str], work) -> list[list[str]]:
    if not names:
        raise MathDomainError("The set is empty.")
    if len(names) > MAX_MEMBERS:
        raise MathLimitError(f"The set can have at most {MAX_MEMBERS} members here.")
    return [[work(a, b) for b in range(len(names))] for a in range(len(names))]


def optable(names: list[str], work) -> tuple:
    rows = _grid(names, work)
    out = next((v for row in rows for v in row if v not in names), None)
    note = f"{out} isn't in the set, so the rule leads out of it." if out is not None else "The table is the same after a flip over its diagonal, so the order doesn't matter." \
        if all(rows[i][j] == rows[j][i] for i in range(len(names)) for j in range(i)) else "The order matters. The row is for the first one, the column for the second."
    return [], note, {"head": ["", *names], "rows": [[a, *row] for a, row in zip(names, rows)]}


def isgroup(names: list[str], work) -> tuple:
    """The four rules of a group, one after the other."""
    rows, place = _grid(names, work), {a: i for i, a in enumerate(names)}
    n = range(len(names))
    no = ("word", "not a group")
    steps: list = []
    for i in n:
        for j in n:
            if rows[i][j] not in place:
                return no, [(f"Not closed: {names[i]} with {names[j]} gives {rows[i][j]}, which isn't in the set.", None)], ""
    steps.append(("Closed: the rule never leads out of the set.", None))
    t = [[place[v] for v in row] for row in rows]
    bad = next(((i, j, k) for i in n for j in n for k in n if t[t[i][j]][k] != t[i][t[j][k]]), None)
    if bad:
        i, j, k = bad
        a, b, c = names[i], names[j], names[k]
        steps.append((f"The brackets matter: ({a} with {b}) with {c} gives {names[t[t[i][j]][k]]}, but {a} with ({b} with {c}) gives {names[t[i][t[j][k]]]}.", None))
        return no, steps, ""
    steps.append(("The brackets don't matter, for every three members.", None))
    one = next((e for e in n if all(t[e][i] == i == t[i][e] for i in n)), None)
    if one is None:
        steps.append(("No member leaves all the others as they are.", None))
        return no, steps, ""
    steps.append((f"{names[one]} leaves everything as it is.", None))
    back = {i: next((j for j in n if t[i][j] == one == t[j][i]), None) for i in n}
    alone = next((i for i in n if back[i] is None), None)
    if alone is not None:
        steps.append((f"{names[alone]} can't be undone: nothing brings it back to {names[one]}.", None))
        return no, steps, ""
    own = [names[i] for i in n if back[i] == i]
    steps.append(("Everything can be undone. " + (f"{own[0]} undoes itself." if len(own) == 1 else f"{_listed(own)} undo themselves."), None))
    turned = next(((i, j) for i in n for j in n if t[i][j] != t[j][i]), None)
    return ("word", "a group"), steps, "The order doesn't matter, so the group is commutative." if turned is None \
        else f"The order matters: {names[turned[0]]} with {names[turned[1]]} gives {names[t[turned[0]][turned[1]]]}, the other way round it's {names[t[turned[1]][turned[0]]]}."


# --- clocks -------------------------------------------------------------------

def _clock(n: int, most: int = 1000) -> None:
    if not 1 <= n <= most:
        raise MathLimitError(f"A clock can have from 1 to {most} numbers here.")


def around(k: int, n: int) -> tuple:
    """Go k on again and again on a clock with n numbers."""
    _clock(n, 60)
    k %= n
    seen = [0]
    while (seen[-1] + k) % n:
        seen.append((seen[-1] + k) % n)
    g = math.gcd(k, n)
    steps = [(f"Start at 0 and go {k} on, again and again. After {n - 1}, the clock starts over at 0.", None),
             (f"{k} and {n} share the factor {g}, so it's back after {n}/{g} = {_s(len(seen), 'time')}." if g > 1 else f"{k} and {n} share no factor, so it takes all {_s(n, 'time')}.", None)]
    return seen, steps, f"The order of {k} is {len(seen)}." + (" It reaches every number." if len(seen) == n else "")


def generators(n: int) -> tuple:
    """The numbers that reach everything on a clock."""
    _clock(n, 200)
    found = [k for k in range(n) if math.gcd(k, n) == 1]
    table = {"head": ["Number", "Order"], "rows": [[str(k), str(n // math.gcd(k, n))] for k in range(n)]} if n <= MAX_ROWS else None
    return found, [(f"A number reaches everything if it shares no factor with {n}.", None)], f"{len(found)} of {_s(n, 'number')} can make them all.", table


def _together(ns: list[int]) -> int:
    for n in ns:
        _clock(n)
    return math.prod(ns)


def clockorders(ns: list[int]) -> tuple:
    """How many members of several clocks side by side have which order."""
    size = _together(ns)
    count = {1: 1}
    for n in ns:
        new: dict[int, int] = {}
        for d in (d for d in range(1, n + 1) if n % d == 0):
            here = sum(1 for k in range(d) if math.gcd(k, d) == 1)
            for e, m in count.items():
                j = math.lcm(d, e)
                new[j] = new.get(j, 0) + here * m
        count = new
    top = max(count)
    if len(count) > 200:
        raise MathLimitError("These clocks have too many orders to list.")
    steps = [("The order of a pair or a longer row is the smallest number that the orders of all its parts divide.", None)] if len(ns) > 1 else []
    note = (f"{count[top]} of the {_s(size, 'member')} {'has' if count[top] == 1 else 'have'} the order {top}. "
            + (f"So it's the same as one clock with {_s(size, 'number')}." if top == size else "None reaches everything, so it isn't one large clock."))
    return top, steps, note, {"head": ["Order", "Members"], "rows": [[str(d), str(count[d])] for d in sorted(count)]}


def _pieces(ns: list[int]) -> list[int]:
    """The clocks cut into powers of primes, in order."""
    return [q for _, _, q in sorted((p, k, p ** k) for n in ns for p, k in factorize(n))]


def samegroup(ms: list[int], ns: list[int]) -> tuple:
    a, b = _together(ms), _together(ns)
    one, two = _pieces(ms), _pieces(ns)
    say = lambda ns: _listed(ns) if ns else "1"  # noqa: E731
    if a != b:
        return False, [(f"One has {_s(a, 'member')}, the other has {b}.", None)], ""
    steps = [("Cut each clock into powers of primes. That's allowed, because they share no factor.", None),
             (f"{say(ms)}: the pieces are {say(one)}.", None), (f"{say(ns)}: the pieces are {say(two)}.", None)]
    if one == two:
        return True, steps, "The pieces are the same, so it's the same group."
    top, other = math.lcm(*ms), math.lcm(*ns)
    return False, steps, "The pieces are different, so the groups are different." + (f" The largest orders are {top} and {other}." if top != other else "")


def _splits(n: int, most: int) -> list[list[int]]:
    if n == 0:
        return [[]]
    return [[k, *rest] for k in range(min(n, most), 0, -1) for rest in _splits(n - k, k)]


def abelian(n: int) -> tuple:
    """Every commutative group with n members, as clocks side by side."""
    if not 1 <= n <= 10 ** 9:
        raise MathLimitError("The number of members must be from 1 to 10^9.")
    parts = sorted(factorize(n))
    ways = [[(p, [p ** k for k in s]) for s in _splits(k, k)] for p, k in parts]
    total = math.prod(map(len, ways))
    steps = [(f"{n} = {' * '.join(f'{p}^{k}' if k > 1 else str(p) for p, k in parts)}", None)] if n > 1 else []
    steps += [(f"{p}^{k}: split the {k} into a sum. There {'is 1 way' if len(w) == 1 else f'are {len(w)} ways'}.", None) for (p, k), w in zip(parts, ways)]
    rows: list[list[tuple[int, list[int]]]] = [[]]
    for w in ways:
        rows = [[*r, x] for r in rows for x in w][:MAX_ROWS]
    shown = []
    for r in rows:
        most = max((len(qs) for _, qs in r), default=0)
        big = [math.prod(qs[i] for _, qs in r if i < len(qs)) for i in range(most)]
        shown.append([", ".join(str(q) for _, qs in r for q in qs) or "1", ", ".join(map(str, big)) or "1"])
    note = ("There's only one way to put clocks side by side." if total == 1 else "Each one is made of clocks side by side.") + (f" Here are the first {MAX_ROWS}." if total > MAX_ROWS else "")
    return total, steps, note, {"head": ["Powers of primes", "As few clocks as possible"], "rows": shown}
