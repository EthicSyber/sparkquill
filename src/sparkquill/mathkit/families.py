"""Sequences of functions: the limit at each place, the largest distance to it, limits of areas, roofs for series, and functions that are built
step by step.

The number of the function is always the letter n. A function gives back its value, the steps in words, a note and a table. Mirrored in
web/assets/js/core/math/families.js.
"""
from __future__ import annotations

import math
from fractions import Fraction as Q

from ..errors import MathDomainError, MathLimitError, MathUnsolvedError
from .algebra import simplify
from .calculus import limit, quad
from .endless import converges, far_out
from .expr import INF, ONE, ZERO, Expr, add, compile_real, decimal, evalf, expand, fn, has, is_num, is_zero, letters, mul, num, power, sub, subs, sym, tree_of
from .gaps import _ends, _letter, _place, _show, _steepest, _value
from .integrals import definite, integrate
from .nearness import _error, _say
from .shape import _stretch, highest_and_lowest

SHOWN = (1, 2, 4, 8, 16, 32)    # these functions of a sequence are shown
MAX_NUMBER = 10 ** 6            # the last function that is tried
MAX_DEGREE = 20
MAX_ROUNDS = 6
MAX_WAVES = 40
MAX_BLOCK = 200                 # so many steps until the zigzags of a fraction repeat
LOOKS = 200
LONG = 10 ** 9
GOLD = (math.sqrt(5) - 1) / 2
N = "n"


def _size(v) -> float:
    return evalf(v) if isinstance(v, Expr) else v


def _short(v):
    """A fraction with a very long number below the line, as a decimal."""
    return float(decimal(evalf(v))) if isinstance(v, Expr) and is_num(v) and v.args[0].denominator > LONG else v


def _family(e: Expr, *more: Expr) -> str:
    """The letter for the place. The letter n is the number of the function."""
    names = sorted({*letters(e), *(v for m in more for v in letters(m))} - {N})
    if any(N in letters(m) for m in more):
        raise MathDomainError("The limit can't have an n in it.")
    if len(names) > 1:
        raise MathDomainError("This needs functions with one letter for the place, and n for the number of the function.", hint="An example: x^n.")
    return names[0] if names else "x"


def _member(e: Expr, n: int) -> Expr:
    return simplify(subs(e, {N: num(n)}))


# --- the largest distance -----------------------------------------------------

def _looked_up(e: Expr, x: str, low: float, high: float) -> float:
    """The largest size of the values between two ends, from many places and then from closer and closer ones."""
    run, width = compile_real(e), high - low
    size = lambda v: abs(run({x: v}))  # noqa: E731
    marks = sorted({low, high, *(low + width * k / LOOKS for k in range(1, LOOKS)), *(low + width * 2.0 ** -k for k in range(8, 30)), *(high - width * 2.0 ** -k for k in range(8, 30))})
    heights = [size(v) for v in marks]
    best = max(heights)
    tops = sorted((i for i in range(1, len(marks) - 1) if heights[i] >= heights[i - 1] and heights[i] >= heights[i + 1]), key=lambda i: -heights[i])[:4]
    for i in tops:
        a, b = marks[i - 1], marks[i + 1]
        for _ in range(60):
            p, q = b - GOLD * (b - a), a + GOLD * (b - a)
            if size(p) < size(q):
                a = p
            else:
                b = q
        best = max(best, size((a + b) / 2))
    return best


def _farthest(e: Expr, x: str, low: Expr, high: Expr) -> tuple:
    """The largest size of the values between two ends, the steps, and a table."""
    if not letters(e):
        return simplify(fn("abs", e)), [("The distance is the same everywhere.", None)], None
    try:
        values, _, note, table = highest_and_lowest(e, low, high)
    except (MathUnsolvedError, MathLimitError):
        _stretch(e, x, low, high)
        return float(decimal(_looked_up(e, x, evalf(low), evalf(high)))), [("There's no exact way here, so look at many places, and then closer and closer around the best ones.", None)], None
    best = max(values, key=lambda v: abs(_size(v)))
    return _short(simplify(fn("abs", best)) if isinstance(best, Expr) else abs(best)), [(note, None)], table


def sup_norm(e: Expr, low: Expr, high: Expr) -> tuple:
    """The largest distance of a function from 0 between two ends."""
    x = _letter(e)
    _ends(low, high)
    best, steps, table = _farthest(e, x, low, high)
    steps.append(("Of these two, take the one with the larger size.", None) if table else ("That's the largest size.", None))
    return best, steps, f"Between {_say(low)} and {_say(high)}, the size is never above {_show(best)}, and it gets there.", table


def sup_distance(f: Expr, g: Expr, low: Expr, high: Expr) -> tuple:
    """The largest distance between two functions."""
    names = sorted({*letters(f), *letters(g)})
    if len(names) > 1:
        raise MathDomainError("This needs two functions with the same letter.", hint="An example: supnorm(x^2, x, 0, 1).")
    apart = simplify(sub(f, g))
    best, steps, _, table = sup_norm(apart, low, high)
    return best, [("Look at the difference of the two functions:", tree_of(apart)), *steps], f"Between {_say(low)} and {_say(high)}, the two are never further apart than {_show(best)}, and somewhere they are that far apart.", table


def point_limit(e: Expr, places: list[Expr]) -> tuple:
    """What a sequence of functions goes to at some places, one place at a time."""
    x = _family(e)
    out, rows = [], []
    for p in places:
        _place(p)
        here = simplify(subs(e, {x: p}))
        goal = _goal(here) if N in letters(here) else here
        out.append(goal)
        first = [_member_value(here, n) for n in (1, 2, 4, 8)]
        rows.append([_say(p), *first, _say(goal)])
    steps = [(f"Put the place in for {x}. Then it's a sequence of numbers, with the letter n.", None), ("Find the limit of each of these sequences.", None)]
    note = "At some place, the values grow without end, so there's no limit." if any(has(v, "#inf") for v in out) else "This is the limit point by point. It says nothing yet about how far away the whole graphs are: try distances."
    return out[0] if len(out) == 1 else out, steps, note, {"head": [x, "n = 1", "n = 2", "n = 4", "n = 8", "limit"], "rows": rows}


def _goal(here: Expr) -> Expr:
    """The limit for n without end, also from how fast the parts grow."""
    try:
        return limit(here, N, INF)
    except MathUnsolvedError:
        found = far_out(here, N)
        if found is None:
            raise
        return found[0]


def _member_value(here: Expr, n: int) -> str:
    try:
        v = _member(here, n)
        text = _say(v)
        return text if len(text) < 12 else decimal(evalf(v), 6)
    except (MathDomainError, MathLimitError):
        return "none"


def distances(e: Expr, goal: Expr, low: Expr, high: Expr) -> tuple:
    """The largest distance of the functions 1, 2, 4, 8, 16 and 32 from a limit."""
    x = _family(e, goal)
    _ends(low, high)
    out = [_farthest(simplify(sub(_member(e, n), goal)), x, low, high)[0] for n in SHOWN]
    last = [_size(v) for v in out]
    if last[-1] <= last[-2] * 0.9 or last[-1] < 1e-9:
        note = "They get smaller and smaller here, as they should if the functions converge uniformly. A table isn't a proof, but it shows what to prove."
    else:
        note = "They don't seem to go to 0 here, so the functions don't seem to converge uniformly. A table isn't a proof, but it shows what to prove."
    steps = [("Take the difference of each function and the limit, and find its largest size.", None)]
    return out, steps, note, {"head": [N, "largest distance", "about"], "rows": [[str(n), _show(v), decimal(_size(v), 6)] for n, v in zip(SHOWN, out)]}


def uniform_from(e: Expr, goal: Expr, low: Expr, high: Expr, error: Expr) -> tuple:
    """The first function of a sequence that is closer to the limit than the error everywhere between two ends."""
    x, small = _family(e, goal), _error(error)
    _ends(low, high)
    seen: dict[int, float] = {}

    def far(n: int) -> float:
        if n not in seen:
            seen[n] = _looked_up(sub(subs(e, {N: num(n)}), goal), x, evalf(low), evalf(high))
        return seen[n]

    room = float(small)
    good = lambda n: far(n) < room * (1 - 1e-9)  # noqa: E731
    top = 1
    while not good(top):
        if top >= MAX_NUMBER:
            return ("word", "none found"), [(f"Up to n = {MAX_NUMBER}, no function is that close everywhere.", None)], "So these functions don't seem to converge uniformly here.", None
        top = min(2 * top, MAX_NUMBER)
    bottom = top // 2
    while top - bottom > 1:
        middle = (top + bottom) // 2
        top, bottom = (middle, bottom) if good(middle) else (top, middle)
    rows = [[str(n), decimal(far(n), 6)] for n in sorted({max(1, top - 1), top, top + 1, 2 * top})]
    steps = [("Look at the largest distance from the limit between the two ends.", None), (f"From n = {top} on, it's below {_say(small)}.", None)]
    return num(top), steps, "One number that works for all places at once: that's what uniform means. It takes for granted that the distances only fall.", {"head": [N, "largest distance"], "rows": rows}


def limit_areas(e: Expr, goal: Expr, low: Expr, high: Expr) -> tuple:
    """The areas under the functions 1, 2, 4, 8, 16 and 32, and the area under their limit."""
    x = _family(e, goal)
    _ends(low, high)
    out = [_area(_member(e, n), x, low, high) for n in SHOWN]
    last = _area(goal, x, low, high)
    apart = [abs(_size(v) - _size(last)) for v in out]
    note = f"The area under the limit is {_show(last)}. " + ("The areas come closer and closer to it." if apart[-1] <= apart[-2] * 0.9 or apart[-1] < 1e-9 else "The areas don't seem to go there, so here you can't swap the limit and the integral.")
    steps = [("Work out the integral of each function between the two ends, and the one of the limit.", None)]
    return out, steps, note, {"head": [N, "area", "about"], "rows": [*([str(n), _show(v), decimal(_size(v), 6)] for n, v in zip(SHOWN, out)), ["limit", _show(last), decimal(_size(last), 6)]]}


def _area(e: Expr, x: str, low: Expr, high: Expr) -> Expr | float:
    if not letters(e):
        return simplify(mul(e, sub(high, low)))
    try:
        return _short(definite(e, x, low, high)[0])
    except MathUnsolvedError:
        v = quad(compile_real(e), x, evalf(low), evalf(high))
        return 0.0 if abs(v) < 1e-12 else float(decimal(v))


# --- roofs --------------------------------------------------------------------

def _factors(e: Expr) -> list[Expr]:
    if e.kind == "*":
        return [f for p in e.args for f in _factors(p)]
    return [e]


def _without_waves(e: Expr, x: str) -> tuple[Expr, bool, bool]:
    """The term without factors whose size is never above 1: waves with the place in them, and changing signs."""
    kept, waves, signs = [], False, False
    for f in _factors(e):
        base = f.args[0] if f.kind == "^" else f
        if base.kind == "f" and base.name in ("sin", "cos") and has(base, x) and (base is f or is_num(f.args[1]) and f.args[1].args[0] > 0):
            waves = True
        elif f.kind == "^" and is_num(base) and base.args[0] == -1:
            signs = True
        else:
            kept.append(f)
    return simplify(mul(*kept)) if kept else ONE, waves, signs


def m_test(e: Expr, low: Expr, high: Expr) -> tuple:
    """A roof of numbers over the terms of a series of functions, and whether the roofs add up to a number."""
    x = _family(e)
    _ends(low, high)
    rest, waves, signs = _without_waves(e, x)
    steps = []
    if waves:
        steps.append(("The size of a sine or a cosine is never above 1, so leave it out.", None))
    if signs:
        steps.append(("Changing signs don't matter for the size.", None))
    if has(rest, x):
        tests = [(n, _farthest(_member(rest, n), x, low, high)[0]) for n in (1, 2, 3, 6)]
        places = [p for p in (high, low, ZERO) if evalf(low) <= evalf(p) <= evalf(high)]
        for p in places:
            roof = simplify(subs(rest, {x: p}))
            values = [_value(roof, N, num(n)) if N in letters(roof) else roof for n, _ in tests]
            if all(v is not None and abs(abs(evalf(v)) - _size(s)) <= 1e-9 * max(1.0, _size(s)) for v, (_, s) in zip(values, tests)):
                break
        else:
            raise MathUnsolvedError("The terms are largest at a place that changes with n, so SparkQuill finds no simple roof.", hint="Look for a roof yourself, or try supnorm for one term.")
        steps.append((f"The size is largest at {x} = {_say(p)}, for every n that was tried. Put that in:", tree_of(roof)))
        ways = [evalf(v) for v in values]
        if all(v <= 0 for v in ways):
            roof = simplify(mul(num(-1), roof))
        elif any(v < 0 for v in ways):
            roof = _without_waves(roof, x)[0]
            if evalf(_value(roof, N, ONE) or ONE) < 0:
                roof = simplify(mul(num(-1), roof))
    else:
        roof = simplify(fn("abs", rest)) if not letters(rest) else rest
    word, more, _, _ = converges(roof, N, 1)
    steps.append(("Now ask whether the roofs add up to a number:", tree_of(roof)))
    steps += more
    if word == "converges":
        note = "The sum of the roofs converges, so the series of functions converges uniformly between the two ends."
    else:
        note = "The sum of the roofs grows without end, so this test says nothing. The series can still converge."
    return roof, steps, note, None


# --- functions built step by step ---------------------------------------------

def bernstein(e: Expr, degree: int) -> tuple:
    """Bernstein's polynomial: the heights at the places k/n, mixed like the results of n tosses of a coin."""
    x = _letter(e)
    if not 1 <= degree <= MAX_DEGREE:
        raise MathLimitError(f"The degree has to be from 1 to {MAX_DEGREE}.")
    parts, rows = [], []
    for k in range(degree + 1):
        v = _value(e, x, num(Q(k, degree)))
        if v is None:
            raise MathDomainError(f"There's no value at {x} = {_say(Q(k, degree))}.", hint="Bernstein's polynomials need a function with values from 0 to 1.")
        count = math.comb(degree, k)
        parts.append(mul(v, num(count), power(sym(x), num(k)), power(sub(ONE, sym(x)), num(degree - k))))
        rows.append([_say(Q(k, degree)), _show(v), str(count)])
    out = expand(simplify(add(*(expand(p) for p in parts))))
    steps = [(f"Look at the heights at the {degree + 1} places from 0 to 1.", None), (f"Multiply each one by its count, by {x}^k and by (1 - {x})^({degree} - k), and add up.", None), ("Multiply out:", tree_of(out))]
    return out, steps, "For a function without gaps, these polynomials converge uniformly to it from 0 to 1.", {"head": ["k/n", "height", "count"], "rows": rows}


def _contracts(g: Expr, low: Expr, high: Expr) -> tuple:
    x = _letter(g)
    _ends(low, high)
    if not letters(g):
        most, inside, steps = ZERO, evalf(low) <= evalf(g) <= evalf(high), [("The value is the same everywhere.", None)]
        return most, inside, steps
    (small, large), _, note, _ = highest_and_lowest(g, low, high)
    tiny = 1e-9 * max(1.0, abs(_size(small)), abs(_size(large)))
    inside = _size(small) >= evalf(low) - tiny and _size(large) <= evalf(high) + tiny
    most, *_ = _steepest(g, low, high)
    steps = [(note, None), (f"So the function {'sends the interval into itself' if inside else 'leaves the interval'}.", None), (f"The slope never has a larger size than {_show(most)}. So two places get {_show(most)} times as far apart, or closer. (Look at {x} from {_say(low)} to {_say(high)}.)", None)]
    return most, inside, steps


def contraction(g: Expr, low: Expr, high: Expr, error: Expr | None = None) -> tuple:
    """The number by which a function shrinks all distances, and how many rounds bring you close to the point that stays."""
    small = None if error is None else _error(error)
    most, inside, steps = _contracts(g, low, high)
    works = inside and _size(most) < 1 - 1e-12
    if small is None:
        if works:
            note = "It's below 1, so this is a contraction: exactly one point stays, and from every start you get there."
        elif inside:
            note = "It isn't below 1, so this isn't a contraction. A point that stays can still exist."
        else:
            note = "The values leave the interval, so the theorem promises nothing here."
        return most, steps, note, None
    if not works:
        return ("word", "no promise"), steps, "This only works for a contraction that sends the interval into itself.", None
    width = simplify(sub(high, low))
    shrink, wide, room = _size(most), evalf(width), float(small)
    n = 0
    while wide * shrink ** n >= room * (1 - 1e-12):
        n += 1
        if n > 5000:
            raise MathLimitError("This would need more than 5000 rounds.")
    steps.append((f"At the start, you're at most {_say(width)} away from the point that stays. After n rounds, it's at most {_say(width)} times ({_show(most)})^n. That has to be below {_say(small)}.", None))
    return num(n), steps, "That's enough for sure, from every start in the interval.", None


def picard(slope: Expr, at: Expr, start: Expr, rounds: int) -> tuple:
    """Picard's rounds for y' = slope: put the last guess in, and integrate."""
    _place(at)
    _place(start)
    if not 1 <= rounds <= MAX_ROUNDS:
        raise MathLimitError(f"The number of rounds has to be from 1 to {MAX_ROUNDS}.")
    if any(v not in ("x", "y") for v in letters(slope)):
        raise MathDomainError("The slope can only have the letters x and y in it.", hint="An example: picard(x + y, 0, 1, 3).")
    guess, steps = start, [("Start with the function that never changes:", ("rel", "=", ("sym", "y"), tree_of(start)))]
    for k in range(rounds):
        inner = expand(simplify(subs(slope, {"y": guess})))
        whole = integrate(inner, "x")
        guess = expand(simplify(add(start, sub(whole, subs(whole, {"x": at})))))
        steps.append((f"Round {k + 1}: put it into the slope, integrate from {_say(at)}, and add {_say(start)}:", ("rel", "=", ("sym", "y"), tree_of(guess))))
    return guess, steps, "Each round is a function that comes closer to the solution, near the start.", None


def series_solve(factors: list[Expr], starts: list[Expr], degree: int) -> tuple:
    """The power series of the function whose highest derivative is a mix of the lower ones, with the start at 0."""
    order = len(factors)
    if not 1 <= order <= 4:
        raise MathLimitError("This works for one to four factors.")
    if len(starts) != order:
        raise MathDomainError(f"{order} factor{'' if order == 1 else 's'} need{'s' if order == 1 else ''} {order} start{'' if order == 1 else 's'}: the value at 0, then the slope at 0, and so on.", hint="An example: seriessolve([-1, 0], [0, 1], 7) is y'' = -y with y(0) = 0 and y'(0) = 1.")
    if not 0 <= degree <= MAX_DEGREE:
        raise MathLimitError(f"The degree has to be from 0 to {MAX_DEGREE}.")
    for v in (*factors, *starts):
        _place(v)
    ds = list(starts)
    while len(ds) <= degree:
        ds.append(simplify(add(*(mul(f, d) for f, d in zip(factors, ds[-order:])))))
    ds = ds[:degree + 1]
    out = simplify(add(*(mul(d, num(Q(1, math.factorial(k))), power(sym("x"), num(k))) for k, d in enumerate(ds))))
    rows = [[str(k), _say(d), _say(simplify(mul(d, num(Q(1, math.factorial(k))))))] for k, d in enumerate(ds)]
    steps = [("The equation gives each derivative at 0 from the ones before it.", None), ("Divide the derivative number k by k!. That's the factor of x^k.", None)]
    note = "All the derivatives from here on are 0, so this is the whole function." if all(is_zero(d) for d in ds[-order:]) and degree >= order else "The full series goes on without end, and it converges for every x."
    return out, steps, note, {"head": ["k", "derivative at 0", "factor of x^k"], "rows": rows}


# --- a curve without slopes ---------------------------------------------------

def _zigzag(q: Q) -> Q:
    """How far a number is from the nearest whole one."""
    rest = q - math.floor(q)
    return min(rest, 1 - rest)


def blancmange(place: Expr, waves: int | None = None) -> tuple:
    """The sum of zigzags, each half as wide and half as high as the one before. It has no gap and no slope anywhere."""
    _place(place)
    if waves is not None and not 1 <= waves <= MAX_WAVES:
        raise MathLimitError(f"The number of zigzags has to be from 1 to {MAX_WAVES}.")
    if not is_num(place):
        at, total = evalf(place), 0.0
        for k in range(waves or MAX_WAVES):
            here = at * 2.0 ** k
            rest = here - math.floor(here)
            total += min(rest, 1 - rest) / 2.0 ** k
        return float(decimal(total)), [("Add up the zigzags. Each one is half as wide and half as high as the one before.", None)], "", None
    q = place.args[0]
    rows, total, seen, k, here = [], Q(0), {}, 0, q - math.floor(q)
    while k < (waves or MAX_BLOCK) and (waves or here not in seen):
        seen.setdefault(here, (k, total))
        high = _zigzag(here) / 2 ** k
        total += high
        if k < 8:
            rows.append([str(k), _say(_zigzag(here)), _say(high), _say(total)])
        here = 2 * here - math.floor(2 * here)
        k += 1
    table = {"head": ["k", "zigzag at 2^k*x", "divided by 2^k", "sum so far"], "rows": rows}
    steps = [("For each k, take 2^k times the place, and look how far that is from the nearest whole number. Divide by 2^k, and add up.", None)]
    if waves:
        return num(total), steps, f"This is the sum of the first {waves}.", table
    if here not in seen:
        raise MathLimitError("The zigzags of this fraction repeat too late.")
    first, before = seen[here]
    if here:
        block = total - before
        total = before + block / (1 - Q(1, 2 ** (k - first)))
        steps.append((f"After {k} steps, the places repeat. So the rest is a geometric series, and the sum is exact.", None))
    else:
        steps.append(("From some k on, the place is a whole number, so all the other zigzags are 0 there.", None))
    return num(total), steps, "This curve has no gap, and it has no slope at any place.", table
