"""Functions with and without gaps, as real analysis looks at them: the delta for an epsilon, kinds of gaps, open and closed sets, covers,
one delta for all places, strange functions, and points that stay where they are.

A function gives back its value, the steps in words, a note and a table. Mirrored in web/assets/js/core/math/gaps.js.
"""
from __future__ import annotations

import math
from fractions import Fraction as Q

from ..errors import MathDomainError, MathError, MathLimitError, MathUnsolvedError
from .algebra import Solutions, borders, simplify, solve, solve_inequality
from .calculus import diff, limit, nsolve
from .expr import INF, Expr, add, compile_real, decimal, div, evalf, exactly, fn, has, is_num, is_zero, letters, neg, num, rebuild, same_value, sub, subs, sym, tree_of, walk
from .nearness import _error, _say
from .shape import highest_and_lowest

MAX_COVER = 60
MAX_BOTTOM = 2000       # the largest number below the line that is looked at one by one
MAX_DIGITS = 60         # digits in base three until they repeat
LONG = 10 ** 6          # a longer number below the line comes from a decimal
FAR = 26                # so often a place is doubled or halved; further out, decimals are too rough
WAVES = (10, 100, 1000)  # how far to look from a place, if the function has waves


def _rounded(v) -> bool:
    """Whether a number was found as a decimal only."""
    return not isinstance(v, Expr) or is_num(v) and v.args[0].denominator > LONG


def _show(v) -> str:
    """A number in words, as a decimal if it isn't known exactly."""
    return decimal(evalf(v) if isinstance(v, Expr) else v) if _rounded(v) else _say(v)


def _out(v: Expr):
    return float(decimal(evalf(v))) if _rounded(v) else v


def _about(v: Expr) -> str:
    return "" if is_num(v) or has(v, "#inf") else f" That's about {decimal(evalf(v), 6)}."


def _letter(e: Expr) -> str:
    names = letters(e)
    if len(names) > 1:
        raise MathDomainError("This needs a function with one letter.", hint="An example: x^2 - 3x.")
    return names[0] if names else "x"


def _place(a: Expr) -> Expr:
    if letters(a) or has(a, "#inf") or has(a, "#i"):
        raise MathDomainError("The place has to be a number.")
    return a


def _value(e: Expr, x: str, at: Expr) -> Expr | None:
    try:
        v = simplify(subs(e, {x: at}))
        evalf(v)
        return None if has(v, "#inf") else v
    except (MathDomainError, MathLimitError):
        return None


def _exists(run, x: str, at: float) -> bool:
    try:
        run({x: at})
        return True
    except MathDomainError:
        return False


# --- one place ----------------------------------------------------------------

def _reach(ranges: list, at: Expr, way: int) -> tuple[Expr, bool]:
    """The last place on one side up to which everything is close enough, and whether it counts itself."""
    end, isin, middle = at, False, evalf(at)
    for low, high, low_in, high_in in ranges if way > 0 else ranges[::-1]:
        near, far = (low, high) if way > 0 else (high, low)
        if near.key == end.key or (evalf(near) - middle) * way < 0 < (evalf(far) - middle) * way or same_value(near, end):
            end, isin = far, high_in if way > 0 else low_in
    return end, isin


def _close_enough(apart: Expr, room: Expr, x: str, at: Expr) -> tuple[Expr, Solutions, list]:
    """Where the values are close enough to the goal. Waves are looked at in a wider and wider part."""
    gap = fn("abs", apart)
    for wide in WAVES:
        low, high = sub(at, num(wide)), add(at, num(wide))
        found = solve_inequality(gap, room, "<", x, (low, high, True, True))
        ranges = [(neg(INF), INF, False, False)] if found.everything else found.ranges or []
        ends = [_reach(ranges, at, way) for way in (-1, 1)]
        if ends[0][0].key != low.key and ends[1][0].key != high.key:
            break
    return gap, found, ends


def delta(e: Expr, at: Expr, error: Expr) -> tuple:
    """The largest delta for an epsilon: how close to the place all values are closer to the limit than the error."""
    x, small = _letter(e), _error(error)
    _place(at)
    goal = _value(e, x, at)
    steps = [(f"At {x} = {_say(at)}, the value is {_say(goal)}.", None)] if goal is not None else []
    if goal is None:
        goal = limit(e, x, at)
        if has(goal, "#inf"):
            raise MathDomainError("There is no limit at this place: the values grow without end.")
        steps.append((f"There is no value at {x} = {_say(at)}, but the limit there is {_say(goal)}.", None))
    apart = sub(e, goal)
    if x not in letters(apart):
        return INF, [*steps, ("Here the distance is always 0:", tree_of(fn("abs", apart)))], "Any delta works.", None
    try:
        gap, found, ends = _close_enough(apart if _value(e, x, at) is not None else simplify(apart), num(small), x, at)
    except MathUnsolvedError:
        gap, found, ends = _close_enough(simplify(apart), num(small), x, at)
    steps += [("Now solve this. It says that the value is close enough:", ("rel", "<", tree_of(gap), tree_of(num(small)))), ("The solution:", found.tree())]
    sides, run = [], compile_real(e)
    for way, (end, isin) in zip((-1, 1), ends):
        to = f"To the {'right' if way > 0 else 'left'}"
        if end is at and _exists(run, x, evalf(at) + way * 1e-7):
            raise MathDomainError(f"The values don't stay close to {_say(goal)}, however close you come: there's a gap at {x} = {_say(at)}.", hint="kindofgap(1/x, 0) says what kind of gap it is.")
        if end is at:
            steps.append((f"{to} of the place, the function has no values.", None))
        elif isin or has(end, "#inf"):
            steps.append((f"{to}, all values are close enough.", None))
        else:
            free = simplify(sub(end, at) if way > 0 else sub(at, end))
            steps.append((f"{to}, there's room up to {x} = {_show(end)}. The distance is {_show(free)}.", None))
            sides.append(free)
    if not sides:
        return INF, steps, "Any delta works.", None
    best = min(sides, key=evalf)
    return _out(best), steps, f"This is the largest delta.{_about(best)} Every smaller one works, too.", None


def _side(e: Expr, x: str, at: Expr, way: int, run) -> Expr | str:
    """The limit from one side, ``none`` if there are no values, or ``wild``."""
    middle = evalf(at)
    if not any(_exists(run, x, middle + way * 10.0 ** -k) for k in (4, 5, 6)):
        return "none"
    try:
        return limit(e, x, at, way)
    except MathDomainError:
        return "wild"


def kind_of_gap(e: Expr, at: Expr) -> tuple:
    """What happens at a place: no gap, a hole, a jump, a pole, or a wild place."""
    x = _letter(e)
    _place(at)
    run, value = compile_real(e), _value(e, x, at)
    sides = [_side(e, x, at, way, run) for way in (-1, 1)]
    words = {"none": "no values", "wild": "no limit"}
    row = [words.get(s, "") if isinstance(s, str) else _say(s) for s in sides]
    table = {"head": ["from the left", "value", "from the right"], "rows": [[row[0], "none" if value is None else _say(value), row[1]]]}
    real = [s for s in sides if s != "none"]
    if not real:
        if value is None:
            raise MathDomainError("The function has no values around this place.")
        return ("word", "no gap"), [], "This point stands alone, so there's nothing that it could be away from.", table
    if "wild" in real:
        return ("word", "a wild gap"), [("From at least one side, the values never settle down.", None)], "There's no limit from that side, so no value can close the gap.", table
    if any(has(s, "#inf") for s in real):
        return ("word", "a pole"), [("From at least one side, the values grow without end.", None)], "No value can close this gap.", table
    if len(real) == 2 and not same_value(*real):
        size = simplify(sub(real[1], real[0]))
        return ("word", "a jump"), [("Both sides have a limit, but not the same one.", None)], f"It jumps by {_say(size)}. No value can close this gap.", table
    if value is None:
        return ("word", "a hole"), [("The limit is there, but the value isn't.", None)], f"With the value {_say(real[0])} at {x} = {_say(at)}, the gap is closed.", table
    if not same_value(value, real[0]):
        return ("word", "a wrong value"), [("The limit is there, but the value is a different number.", None)], f"With the value {_say(real[0])} at {x} = {_say(at)}, the gap is closed.", table
    where = "" if len(real) == 2 else " The function only has values on one side, and only that side counts."
    return ("word", "no gap"), [("The limit is the value.", None)], f"The function is continuous there.{where}", table


def glue(left: Expr, right: Expr, at: Expr) -> tuple:
    """The number that makes two pieces meet at a place."""
    _place(at)
    names = sorted({*letters(left), *letters(right)})
    x = "x" if "x" in names else names[0] if names else "x"
    rest = [n for n in names if n != x]
    if len(rest) != 1:
        raise MathDomainError("This needs one more letter, for the number that you look for.", hint="An example: glue(x^2 + c, 3x, 2).")
    try:
        ends = [simplify(subs(p, {x: at})) for p in (left, right)]
    except MathDomainError:
        ends = [None]
    if any(v is None for v in ends):
        raise MathDomainError(f"One of the pieces has no value at {x} = {_say(at)}.")
    found = solve(ends[0], ends[1], rest[0])
    steps = [(f"Put {x} = {_say(at)} into both pieces. The two values have to be the same:", ("rel", "=", tree_of(ends[0]), tree_of(ends[1]))), *found.steps]
    note = "" if found.everything or found.exact or found.rounded else "The two pieces can't meet there."
    if found.everything:
        note = "The two pieces meet, whatever the number is."
    return found, steps, note, None


# --- sets ---------------------------------------------------------------------

def open_closed(s: Solutions, solved: bool = True) -> tuple:
    """Whether the solutions of an inequality are an open, closed, bounded or compact set."""
    if s.side or s.periodic or s.complex:
        raise MathDomainError("This needs an inequality in one letter, such as x^2 < 2.")
    points = [] if s.everything or s.ranges is not None else [*s.exact, *(num(exactly(v)) for v in s.rounded)]
    ranges = [] if s.everything or s.ranges is None else s.ranges
    edges: dict[str, tuple[Expr, bool]] = {p.key: (p, True) for p in points}
    for low, high, low_in, high_in in ranges:
        for end, isin in ((low, low_in), (high, high_in)):
            if not has(end, "#inf"):
                edges[end.key] = (end, isin or edges.get(end.key, (end, False))[1])
    inside, outside = ([p for p, isin in edges.values() if isin is want] for want in (True, False))
    is_open, is_closed = not inside, not outside
    bounded = not s.everything and not any(has(e, "#inf") for r in ranges for e in r[:2])
    kind = "open and closed" if is_open and is_closed else "open" if is_open else "closed" if is_closed else "neither"
    listed = lambda ps: ", ".join(_say(p) for p in ps)  # noqa: E731
    steps = [("Solve it first:", s.tree())] if solved else []
    steps.append((f"The edge points are {listed([p for p, _ in edges.values()])}." if edges else "There are no edge points.", None))
    if inside:
        steps.append((f"In the set: {listed(inside)}. Around such a point, no interval stays in the set, so the set isn't open.", None))
    if outside:
        steps.append((f"Not in the set: {listed(outside)}. A sequence in the set can go there, so the set isn't closed.", None))
    yes = lambda b: "yes" if b else "no"  # noqa: E731
    table = {"head": ["open", "closed", "bounded", "compact"], "rows": [[yes(is_open), yes(is_closed), yes(bounded), yes(bounded and is_closed)]]}
    return ("word", kind), steps, "It's closed and bounded, so it's compact." if bounded and is_closed else "It isn't compact: that needs both closed and bounded.", table


def sub_cover(intervals: list[tuple[Expr, Expr]], low: Expr, high: Expr) -> tuple:
    """A few of the open intervals that are enough to cover everything from ``low`` to ``high``."""
    if not intervals or len(intervals) > MAX_COVER:
        raise MathDomainError(f"This needs a list of 1 to {MAX_COVER} intervals.", hint="An example: subcover([[-1, 1], [0, 2]], 0, 1).")
    for p in (low, high, *(e for pair in intervals for e in pair)):
        _place(p)
    if evalf(low) > evalf(high):
        raise MathDomainError("The first end has to be the smaller one.")
    at, steps, rows, chosen = low, [], [], []
    while True:
        here = evalf(at)
        fits = [(evalf(b), -i) for i, (a, b) in enumerate(intervals) if evalf(a) < here < evalf(b)]
        if not fits:
            return ("word", "not covered"), steps, f"The point {_say(at)} isn't in any of the intervals.", None
        i = -max(fits)[1]
        a, b = intervals[i]
        chosen.append(i + 1)
        rows.append([str(i + 1), f"({_say(a)}, {_say(b)})", _say(at)])
        steps.append((f"{_say(at)} is in number {i + 1}. Of all intervals around that point, it goes furthest to the right, up to {_say(b)}.", None))
        at = b
        if evalf(b) > evalf(high):
            break
    n = len(chosen)
    return [num(i) for i in chosen], steps, f"{n} of {len(intervals)} interval{'s' if len(intervals) > 1 else ''} {'is' if n == 1 else 'are'} enough, and fewer don't do it.", {"head": ["number", "interval", "covers from"], "rows": rows}


# --- strange functions --------------------------------------------------------

def _is_fraction(v: Expr) -> bool:
    """Whether a number is a fraction, where that is known."""
    if is_num(v):
        return True
    rest = [t for t in (v.args if v.kind == "+" else [v]) if not is_num(t)]
    parts = [k for k in (rest[0].args if rest[0].kind == "*" else rest) if not is_num(k)] if len(rest) == 1 else []
    if parts and all(p.kind == "^" and is_num(p.args[0]) and is_num(p.args[1]) and p.args[0].args[0] > 0 for p in parts):
        return False      # roots of different primes
    if len(parts) == 1:
        p = parts[0]
        if p.key in ("#pi", "#e"):
            return False
    raise MathDomainError("SparkQuill can't tell whether this number is a fraction.", hint="Some examples: 3/8, sqrt(2), pi.")


def thomae(at: Expr, error: Expr | None = None) -> tuple:
    """Thomae's function: 1/q at a fraction p/q, 0 elsewhere. With an error, how far all other values stay below it."""
    _place(at)
    fraction = _is_fraction(at)
    if error is None:
        if not fraction:
            return num(0), [(f"{_say(at)} isn't a fraction, so the value is 0.", None)], "The function has no gap there.", None
        q = at.args[0].denominator
        return num(Q(1, q)), [(f"In lowest terms, it's {_say(at)}, and the number below the line is {q}.", None)], "There's a gap: right beside it, there are irrational numbers with the value 0.", None
    small = _error(error)
    most = math.floor(1 / small)
    if most > MAX_BOTTOM:
        raise MathLimitError(f"The error has to be at least 1/{MAX_BOTTOM}.")
    if not most:
        return INF, [("No value is above 1.", None)], "Any delta works.", None
    here = at.args[0] if fraction else exactly(evalf(at))
    best = None
    for q in range(1, most + 1):
        p = math.floor(here * q)
        for top in (p - 1, p, p + 1):
            y = Q(top, q)
            if y != here and (best is None or abs(y - here) < abs(best - here)):
                best = y
    gap = simplify(sub(at, num(best)) if best < here else sub(num(best), at))
    steps = [(f"A value of {_say(small)} or more needs a fraction p/q with q at most {most}.", None),
             (f"The closest one{' apart from the place itself' if fraction else ''} is {_say(best)}. The distance is {_say(gap)}.", None)]
    return gap, steps, f"This is the largest delta.{_about(gap)} Between, all values are below {_say(small)}{', apart from the one at the place itself' if fraction else ''}.", None


def stairs(value: Expr) -> tuple:
    """The devil's staircase: it climbs from 0 to 1, and only on the Cantor set."""
    if not is_num(value) or not 0 <= value.args[0] <= 1:
        raise MathDomainError("This needs a fraction from 0 to 1.", hint="An example: stairs(1/4).")
    x = value.args[0]
    if x == 1:
        return num(1), [("At the right end, it has reached 1.", None)], "", None
    v, digits, seen = x, "", {}
    while v not in seen and "1" not in digits:
        if len(digits) > MAX_DIGITS:
            raise MathLimitError("The digits in base three need too long until they repeat.")
        seen[v] = len(digits)
        v *= 3
        d = math.floor(v)
        digits += str(d)
        v -= d
    if "1" in digits:
        n = len(digits)
        height = sum((Q(1, 2 ** (k + 1)) for k, d in enumerate(digits) if d != "0"), Q(0))
        steps = [(f"In base three, it starts with 0.{digits}. Keep everything up to the first 1.", None), (f"Turn each 2 into a 1: 0.{digits.replace('2', '1')}. Read that in base two.", None)]
        flat = v != 0 or n > 1 and digits[-1] != "1"
        return num(height), steps, f"All around it, the staircase is flat: it's in a part that step {n} takes out." if flat else f"Here a flat part of the staircase begins: step {n} takes out what comes next.", None
    turn = seen[v]
    before, again = digits[:turn], digits[turn:]
    low = Q(int(before.replace("2", "1") or "0", 2), 2 ** turn)
    height = low + Q(int(again.replace("2", "1"), 2), (2 ** len(again) - 1) * 2 ** turn)
    steps = [(f"In base three, it's 0.{before}({again}), and what is in brackets repeats.", None),
             (f"There's no 1 in it. Turn each 2 into a 1: 0.{before.replace('2', '1')}({again.replace('2', '1')}). Read that in base two.", None)]
    return num(height), steps, "It's a point of the Cantor set, so the staircase climbs here.", None


# --- one delta for all places -------------------------------------------------

def _ends(low: Expr, high: Expr) -> None:
    _place(low)
    _place(high)
    if evalf(low) >= evalf(high):
        raise MathDomainError("The first end has to be the smaller one.")


def _pieces(e: Expr, x: str, low: Expr, high: Expr) -> list[tuple[Expr, Expr, Expr]]:
    """The parts between the corners of ``abs``, each with the formula that holds there."""
    bars = {t.key: t for t in walk(e) if t.kind == "f" and t.name == "abs"}
    if not bars:
        return [(e, low, high)]
    corners = {}
    for t in bars.values():
        for p in solve(t.args[0], num(0), x).exact:
            if not letters(p) and evalf(low) < evalf(p) < evalf(high):
                corners[p.key] = p
    marks = [low, *sorted(corners.values(), key=evalf), high]
    out = []
    for a, b in zip(marks, marks[1:]):
        middle = (evalf(a) + evalf(b)) / 2

        def plain(t: Expr) -> Expr:
            made = rebuild(t, [plain(k) for k in t.args]) if t.kind in ("+", "*", "^", "f") else t
            if t.kind != "f" or t.name != "abs":
                return made
            inner = plain(t.args[0])
            return inner if compile_real(inner)({x: middle}) >= 0 else neg(inner)  # noqa: B023
        out.append((plain(e), a, b))
    return out


def _steepest(e: Expr, low: Expr, high: Expr) -> tuple[Expr | float, str, tuple | None, list]:
    """The largest size of the slope between two ends, also with the corners of ``abs`` in between."""
    x = _letter(e)
    _ends(low, high)
    found = [_steepest_part(*p) for p in _pieces(e, x, low, high)]
    size = lambda f: evalf(f[0]) if isinstance(f[0], Expr) else f[0]  # noqa: E731
    best = max(found, key=size)
    return (*best[:2], best[2] if len(found) == 1 else None, [s for f in found for s in f[3]])


def _steepest_part(e: Expr, low: Expr, high: Expr) -> tuple[Expr | float, str, tuple | None, list]:
    x = _letter(e)
    slope = simplify(diff(e, x))
    if not letters(slope):
        run = compile_real(e)
        if not (_exists(run, x, evalf(low)) and _exists(run, x, evalf(high))):
            raise MathDomainError("The function doesn't have a value everywhere between the two ends.")
        return simplify(fn("abs", slope)), x, None, [("The slope is the same everywhere:", tree_of(slope))]
    try:
        (small, large), _, note, table = highest_and_lowest(slope, low, high)
    except MathDomainError as err:
        raise MathDomainError("This needs a slope that has a value everywhere between the two ends.", hint="lipschitz(sqrt(x), 0, 1) can't work: the slope of the root has no bound at 0.") from err
    size = lambda v: evalf(v) if isinstance(v, Expr) else v  # noqa: E731
    best = large if abs(size(large)) >= abs(size(small)) else small
    best = simplify(fn("abs", best)) if isinstance(best, Expr) else abs(best)
    return best, x, table, [("Take the derivative:", tree_of(slope)), (note, None)]


def lipschitz(e: Expr, low: Expr, high: Expr) -> tuple:
    """The smallest number L with |f(a) - f(b)| at most L times |a - b| between two ends."""
    best, _, table, steps = _steepest(e, low, high)
    steps.append(("The largest size of the slope is the number.", None))
    return best, steps, f"Two values are never further apart than {_show(best)} times the distance of their places.{_about(best) if isinstance(best, Expr) else ''}", table


def one_delta(e: Expr, low: Expr, high: Expr, error: Expr) -> tuple:
    """One delta that works at all places between two ends."""
    small = _error(error)
    best, _, _, steps = _steepest(e, low, high)
    if isinstance(best, float):
        steps.append((f"The slope never has a larger size than {_show(best)}. So a distance below {_say(small)} : {_show(best)} is enough.", None))
        return float(decimal(float(small) / best)), steps, "This works at every place between the two ends. At some places, a larger one works, too.", None
    if is_zero(best):
        return INF, steps, "The function doesn't change, so any delta works.", None
    out = simplify(div(num(small), best))
    steps.append((f"The slope never has a larger size than {_say(best)}. So a distance below {_say(small)} : {_say(best)} is enough.", None))
    return out, steps, f"This works at every place between the two ends.{_about(out)} At some places, a larger one works, too.", None


def far_apart(e: Expr, error: Expr, near: Expr) -> tuple:
    """Two places that are closer together than ``near``, with values that are at least the error apart."""
    x, small, room = _letter(e), _error(error), _error(near)
    run = compile_real(e)
    poles = [p for p, _ in borders((e,), x) if not letters(p)][:6]

    pairs = []
    for k in range(FAR):
        for way in (1, -1):
            a = num(way * 2 ** k)
            pairs.append((a, add(a, num(way * room / 2))))
            step = min(room / 2, Q(1)) / 2 ** k
            pairs += [(add(p, num(way * step)), add(p, num(way * step / 2))) for p in poles]
    for a, b in pairs:
        if not (_exists(run, x, evalf(a)) and _exists(run, x, evalf(b))):
            continue
        u, v = run({x: evalf(a)}), run({x: evalf(b)})
        if math.isfinite(u - v) and abs(u - v) >= float(small) * (1 + 1e-9) and abs(u - v) > 1e-9 * abs(u):
            shown = [_value(e, x, p) for p in (a, b)]
            if any(s is None for s in shown):
                continue
            show = lambda s: _say(s) if is_num(s) and len(_say(s)) < 20 else decimal(evalf(s), 8)  # noqa: E731
            rows = [[_say(p), show(s)] for p, s in zip((a, b), shown)]
            gap = abs(evalf(b) - evalf(a))
            steps = [(f"The two places are less than {_say(room)} apart: the distance is {decimal(gap, 6)}.", None), (f"The two values are {decimal(abs(u - v), 6)} apart, and that's at least {_say(small)}.", None)]
            return [a, b], steps, f"So delta = {_say(room)} isn't enough for all places at once.", {"head": [x, "value"], "rows": rows}
    return ("word", "none found"), [("Places far out were tried, and places close to those without a value.", None)], "That's no proof, but perhaps this delta works everywhere.", None


def stays_in(g: Expr, low: Expr, high: Expr) -> tuple:
    """Whether a function sends an interval into itself, and the points that stay where they are."""
    x = _letter(g)
    _ends(low, high)
    if letters(g):
        (small, large), _, note, _ = highest_and_lowest(g, low, high)
    else:
        small = large = g
        note = f"The value is {_say(g)} everywhere."
    size = lambda v: evalf(v) if isinstance(v, Expr) else v  # noqa: E731
    show = lambda v: _say(v) if isinstance(v, Expr) else decimal(v)  # noqa: E731
    tiny = 1e-9 * max(1.0, abs(size(small)), abs(size(large)))
    inside = size(small) >= evalf(low) - tiny and size(large) <= evalf(high) + tiny
    steps = [(note, None), (f"So all values are from {show(small)} to {show(large)}. That's {'inside' if inside else 'not all inside'} the interval from {_say(low)} to {_say(high)}.", None)]
    try:
        found = solve(g, sym(x), x)
        points = [p for p in found.exact if not letters(p) and evalf(low) - 1e-12 <= evalf(p) <= evalf(high) + 1e-12] + [v for v in found.rounded if evalf(low) <= v <= evalf(high)]
        if found.everything or found.periodic:
            points = []
    except MathError:
        points = []
        try:
            points = [nsolve(sub(g, sym(x)), x, evalf(low), evalf(high))]
        except MathError:
            pass
    if points:
        steps.append((f"Where {x} and the value are the same, the point stays:", ("rel", "=", tree_of(g), ("sym", x))))
    note = "A function without gaps that sends an interval into itself always has a point that stays." if inside else "The values leave the interval, so the theorem promises nothing here."
    return points if points else ("word", "yes" if inside else "no"), steps, note, None
