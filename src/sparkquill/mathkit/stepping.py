"""Motion in small steps: better steps than Euler's, steps that fit, springs, planets, epidemics, heat, and tiny pushes.

Mirrors ``web/assets/js/core/math/stepping.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
Everything here uses the computer's own numbers, except for the heat in a rod. The two languages show the same digits, because the last ones are rounded away.
"""
from __future__ import annotations

import math
from fractions import Fraction as Q

from ..errors import MathConvergenceError, MathDomainError, MathLimitError, MathShapeError, MathSyntaxError
from . import precise as pr
from .algebra import number_tree, simplify
from .bends import _number, _say
from .calculus import diff, quad
from .diffeq import MAX_STEPS, opening, shown_rows
from .estimates import _group, _rough
from .expr import Expr, compile_real, evalf, letters, num, tree_of
from .rounding import _short

FIGURES = 8
HUGE = 1e100
EARTH = 9.81
ONE_TO_NEXT = "This is close to the real value, not equal to it. More steps bring it closer."


def _show(v: float, figures: int = FIGURES) -> str:
    return _rough(v, figures)


def _tree(v: float, figures: int = FIGURES):
    return number_tree(_rough(v, figures).replace("*10^", "e"))


def _sound(*vs: float) -> None:
    if not all(abs(v) <= HUGE for v in vs):
        raise MathConvergenceError("The steps run away to infinity before the end.", hint="Try more steps, so that each one is smaller.")


def _gap(v: float, true: float) -> str:
    """How far two values are apart, or 0 if it's only the rounding of the computer."""
    return "0" if abs(v - true) <= 1e-9 * (1 + abs(true)) else _show(abs(v - true), 3)


# --- one letter: better steps ----------------------------------------------------------------

def _looks(way: str, run, p, x: float, y: float, h: float) -> tuple[list[float], float]:
    """The slopes that a method looks at, and the one that it goes along."""
    f = lambda a, b: run({p.x: a, p.y: b})  # noqa: E731
    one = f(x, y)
    if way == "Euler":
        return [one], one
    if way == "Heun":
        two = f(x + h, y + h * one)
        return [one, two], (one + two) / 2
    two = f(x + h / 2, y + h / 2 * one)
    if way == "the middle":
        return [one, two], two
    three = f(x + h / 2, y + h / 2 * two)
    four = f(x + h, y + h * three)
    return [one, two, three, four], (one + 2 * two + 2 * three + four) / 6


def _walk(way: str, start: tuple, heads: list[str]) -> tuple[float, dict]:
    p, f, x0, y, h, n = start
    run, rows, show = compile_real(f), [], shown_rows(n)
    for k in range(n + 1):
        x = x0 + k * h
        _sound(y)
        slopes, go = _looks(way, run, p, x, y, h) if k < n else ([], 0.0)
        _sound(*slopes)
        if k in show:
            rows.append([_show(x), _show(y), *([_show(s) for s in slopes] or [""] * len(heads))])
        y += h * go if k < n else 0
    return y, {"head": [p.x, p.y, *heads], "rows": rows}


def _wide(start: tuple) -> str:
    p, f, _, _, h, n = start
    return f"{'One step is' if n == 1 else f'{n} steps, each'} {_show(h)} wide."


def heun(*trees) -> tuple:
    """Look at the slope here and at the place where Euler would land, and go along their mean."""
    start = opening(*trees)
    y, table = _walk("Heun", start, ["slope here", "slope ahead"])
    steps = [(_wide(start), None), ("Go one step of Euler's to look ahead. Then take the mean of the slope here and the slope there, and go again from the old place.", None)]
    return _tree(y), steps, ONE_TO_NEXT, table


def midstep(*trees) -> tuple:
    """Go half a step to look at the slope there, and use it for the whole step."""
    start = opening(*trees)
    y, table = _walk("the middle", start, ["slope here", "slope in the middle"])
    steps = [(_wide(start), None), ("Go half a step along the slope here, only to look. Then take the slope that you find there for the whole step.", None)]
    return _tree(y), steps, ONE_TO_NEXT, table


def runge_kutta(*trees) -> tuple:
    """Four looks for each step: here, twice in the middle, and at the end."""
    start = opening(*trees)
    y, table = _walk("Runge-Kutta", start, ["slope 1", "slope 2", "slope 3", "slope 4"])
    steps = [(_wide(start), None), ("Look here, twice in the middle, and at the end of the step.", None), ("The two in the middle count twice: go along (slope 1 + 2 * slope 2 + 2 * slope 3 + slope 4)/6.", None)]
    return _tree(y), steps, ONE_TO_NEXT, table


def backward(*trees) -> tuple:
    """Euler's step with the slope at its end. That's an equation for the new value."""
    start = opening(*trees)
    p, f, x0, y, h, n = start
    run, bend, rows, show = compile_real(f), compile_real(simplify(diff(f, p.y))), [], shown_rows(n)
    for k in range(n + 1):
        x = x0 + k * h
        slope = run({p.x: x, p.y: y})
        _sound(slope)
        if k in show:
            rows.append([_show(x), _show(y), _show(slope)])
        if k == n:
            break
        old = y
        for _ in range(60):
            at = {p.x: x + h, p.y: y}
            under = 1 - h * bend(at)
            step = (y - old - h * run(at)) / under if under else math.inf
            y -= step
            _sound(y)
            if abs(step) <= 1e-14 * (1 + abs(y)):
                break
        else:
            raise MathConvergenceError("The equation for the next value can't be solved.", hint="Try more steps, so that each one is smaller.")
    steps = [(_wide(start), None), (f"The new value has to fit the slope at the end of the step: new {p.y} = {p.y} + h * slope there. Newton's method solves this equation in each step.", None)]
    return _tree(y), steps, ONE_TO_NEXT, {"head": [p.x, p.y, "slope"], "rows": rows}


def _end(way: str, start: tuple, n: int) -> float:
    p, f, x0, y, h, m = start
    run, h = compile_real(f), h * m / n
    for k in range(n):
        y += h * _looks(way, run, p, x0 + k * h, y, h)[1]
        _sound(y)
    return y


def _true_end(start: tuple) -> float:
    a, b = _end("Runge-Kutta", start, 1000), _end("Runge-Kutta", start, 2000)
    if abs(a - b) > 1e-9 * (1 + abs(b)):
        raise MathConvergenceError("The true value can't be found with enough digits, so there's nothing to compare with.", hint="Try an end that's closer to the start.")
    return b + (b - a) / 15


def step_race(eq, start, end, looks) -> tuple:
    """Four methods with the same number of looks at the slope."""
    begin = opening(eq, start, end, looks)
    n = begin[5]
    if n % 4 or n > 400:
        raise MathLimitError("The number of looks has to be 4, 8, 12 and so on, up to 400, because Runge and Kutta look four times in each step.")
    true = _true_end(begin)
    rows = []
    for way, each in (("Euler", 1), ("Heun", 2), ("the middle", 2), ("Runge-Kutta", 4)):
        y = _end(way, begin, n // each)
        rows.append([way, str(n // each), _show(y), _gap(y, true)])
    steps = [(f"Every method may look at the slope {n} times. Those that look more often in a step have to take longer steps.", None)]
    return _tree(true), steps, "This is the true value, as far as the digits show.", {"head": ["Way", "Steps", "Result", "Error"], "rows": rows}


def step_fit(eq, start, end, room) -> tuple:
    """Heun's steps, each one as long as the allowed error lets it be."""
    p, f, x, y, h, _ = opening(eq, start, end, ("num", "1"))
    allowed = evalf(room) if not letters(room) else 0.0
    if not allowed > 0:
        raise MathDomainError("The error that you allow has to be larger than 0.")
    if not h > 0:
        raise MathDomainError("The end has to come after the start.")
    last, run, lines, tries = x + h, compile_real(f), [], 0
    h /= 10
    while last - x > 1e-12 * (1 + abs(last)):
        h = min(h, last - x)
        slopes, go = _looks("Heun", run, p, x, y, h)
        off = h / 2 * abs(slopes[1] - slopes[0])
        _sound(off)
        if off <= allowed:
            x, y = x + h, y + h * go
            _sound(y)
            lines.append([_show(x), _show(y), _show(h, 4), _show(off, 2)])
        else:
            tries += 1
        h *= min(2.0, max(0.2, 0.9 * math.sqrt(allowed / off))) if off > 0 else 2.0
        if len(lines) + tries > MAX_STEPS:
            raise MathConvergenceError(f"Even {MAX_STEPS} steps aren't enough for this error.", hint="Allow a larger error, or stop earlier.")
    show = shown_rows(len(lines) - 1)
    steps = [("Make each step twice: with Euler and with Heun. How far they are apart says how large the error is.", None),
             ("If that's too much, try again with a shorter step. If it's little, the next step may be longer.", None)]
    again = "No step" if not tries else "1 step" if tries == 1 else f"{tries} steps"
    note = f"{len(lines)} {'step' if len(lines) == 1 else 'steps'}. {again} had to be tried again."
    return _tree(y, 6), steps, note, {"head": [p.x, p.y, "step", "guess of the error"], "rows": [r for k, r in enumerate(lines) if k in show]}


def one_step(e: Expr) -> tuple:
    """By what each method multiplies in one step of y' = k*y, from the product of k and the step."""
    if letters(e):
        raise MathDomainError("This needs a number: the step, times the number in front of y.", hint="An example: onestep(-2.5).")
    z = pr.nearest(pr.fine(e), 40)
    if abs(z) > 100:
        raise MathLimitError("This works with numbers from -100 to 100.")
    ways = [("Euler", 1 + z), ("Heun", 1 + z + z * z / 2), ("the middle", 1 + z + z * z / 2), ("Runge-Kutta", 1 + z + z * z / 2 + z ** 3 / 6 + z ** 4 / 24), ("backward", 1 / (1 - z) if z != 1 else None), ("the truth", pr.exp(z))]
    says = lambda v: "no value" if v is None else "stays" if abs(v) == 1 else "grows" if abs(v) > 1 else "fades"  # noqa: E731
    rows = [[way, "" if v is None else _short(v, 6), says(v) + (" and jumps" if v is not None and v < 0 else "")] for way, v in ways]
    steps = [("In y' = k*y, every step multiplies y by the same number. It only depends on the step, times k.", None), ("If this number is between -1 and 1, the values fade. If not, they grow.", None)]
    return number_tree(_short(ways[0][1], 6).replace("*10^", "e")), steps, "That's the factor for Euler's method.", {"head": ["Way", "Factor", "After many steps, y"], "rows": rows}


# --- several letters -------------------------------------------------------------------------

def _crew(rates: list, starts: list) -> tuple:
    names = [s[0] for s in starts]
    if not 1 <= len(names) <= 4 or len(set(names)) < len(names) or len(rates) != len(names):
        raise MathShapeError("This needs one rule for each letter, and a start for each letter, in the same order.", hint="An example: simulate([v, -x], (x, 1), (v, 0), 10, 100).")
    if "t" in names:
        raise MathSyntaxError("The letter t is the time. Take another one.")
    if any(x not in (*names, "t") for r in rates for x in letters(r)):
        raise MathSyntaxError("Only the letters with a start and the time t can be in the rules.")
    if any(letters(s[1]) for s in starts):
        raise MathDomainError("Every letter has to start with a number.")
    return names, [compile_real(r) for r in rates], [evalf(s[1]) for s in starts]


def _long(end: Expr, n: int) -> float:
    last = math.nan if letters(end) else evalf(end)
    if not last > 0:
        raise MathDomainError("The time at the end has to be a number that's larger than 0.")
    if not 1 <= n <= 10 * MAX_STEPS:
        raise MathLimitError(f"The number of steps is a whole number from 1 to {10 * MAX_STEPS}.")
    return last / n


def _together(names: list[str], runs: list, t: float, v: list[float], h: float) -> list[float]:
    """One step of Runge and Kutta for all letters at once."""
    f = lambda s, w: [r({**dict(zip(names, w)), "t": s}) for r in runs]  # noqa: E731
    one = f(t, v)
    two = f(t + h / 2, [a + h / 2 * b for a, b in zip(v, one)])
    three = f(t + h / 2, [a + h / 2 * b for a, b in zip(v, two)])
    four = f(t + h, [a + h * b for a, b in zip(v, three)])
    out = [a + h * ((p + 2 * q + 2 * r + s) / 6) for a, p, q, r, s in zip(v, one, two, three, four)]
    _sound(*out)
    return out


def simulate(rates: list, starts: list, end: Expr, n: int) -> tuple:
    """Several letters that change together, with a table."""
    names, runs, v = _crew(rates, starts)
    h, rows, show = _long(end, n), [], shown_rows(n)
    finer = v
    for k in range(2 * n):
        finer = _together(names, runs, k * h / 2, finer, h / 2)
    for k in range(n + 1):
        if k in show:
            rows.append([_show(k * h, 6), *(_show(a, 6) for a in v)])
        if k < n:
            v = _together(names, runs, k * h, v, h)
    steps = [("Each letter has a rule that says how fast it changes. The rules may use all letters.", None), (f"{n} {'step' if n == 1 else 'steps'} of Runge and Kutta, each {_show(h, 6)} long. In every look, all letters move at the same time.", None)]
    off = max(abs(a - b) for a, b in zip(v, finer))
    note = "Twice as many steps give the same digits." if off < 1e-7 * (1 + max(map(abs, v))) else f"Twice as many steps would change the end by {_show(off, 1)}."
    return _tree(v[0], 6) if len(v) == 1 else _group([_tree(a, 6) for a in v]), steps, note, {"head": ["t", *names], "rows": rows}


def tiny_push(rates: list, starts: list, push: Expr, end: Expr, n: int) -> tuple:
    """The same motion twice. The second time, the first letter starts a tiny bit higher."""
    names, runs, v = _crew(rates, starts)
    more = 0.0 if letters(push) else evalf(push)
    if not more > 0:
        raise MathDomainError("The push has to be a number that's larger than 0.")
    w = [v[0] + more, *v[1:]]
    h, rows, show = _long(end, n), [], shown_rows(n)
    apart = more
    for k in range(n + 1):
        apart = math.sqrt(sum((a - b) * (a - b) for a, b in zip(v, w)))
        if k in show:
            rows.append([_show(k * h, 6), _show(v[0], 4), _show(w[0], 4), _show(apart, 2)])
        if k < n:
            v, w = _together(names, runs, k * h, v, h), _together(names, runs, k * h, w, h)
    steps = [(f"Start once as you said, and once with {names[0]} larger by {_show(more, 3)}.", None), ("Follow both with the same steps, and see how far they are apart.", None)]
    grown = apart / more
    note = f"The gap got {_show(grown, 2)} times as large." if grown > 1.05 else "The gap didn't grow." if grown > 0.95 else "The gap got smaller."
    return _tree(apart, 2), steps, note, {"head": ["t", f"{names[0]}, first time", f"{names[0]}, second time", "Gap"], "rows": rows}


# --- place and speed -------------------------------------------------------------------------

def _flight(e: Expr, start: tuple, end: Expr, n: int) -> tuple:
    x, place, speed = start
    if any(name != x for name in letters(e)):
        raise MathSyntaxError(f"The push can only depend on the place {x}.", hint="For anything else, use simulate.")
    if letters(place) or letters(speed):
        raise MathDomainError("The place and the speed at the start have to be numbers.")
    run = compile_real(e)
    return x, (lambda p: run({x: p})), evalf(place), evalf(speed), _long(end, n)


def _hop(a, p: float, v: float, h: float) -> tuple[float, float]:
    """Half a push, a whole step, half a push."""
    v += h / 2 * a(p)
    p += h * v
    return p, v + h / 2 * a(p)


def leapfrog(e: Expr, start: tuple, end: Expr, n: int) -> tuple:
    """A thing that's pushed, with the steps that keep its energy."""
    x, a, p, v, h = _flight(e, start, end, n)
    rows, show = [], shown_rows(n)
    for k in range(n + 1):
        if k in show:
            rows.append([_show(k * h, 6), _show(p, 6), _show(v, 6)])
        if k < n:
            p, v = _hop(a, p, v, h)
            _sound(p, v)
    steps = [("Change the speed for half a step, then the place for a whole step with this speed, and then the speed for the other half.", None), (f"{n} {'step' if n == 1 else 'steps'}, each {_show(h, 6)} long.", None)]
    return _tree(p, 6), steps, f"At the end, the speed is {_show(v, 6)}.", {"head": ["t", x, "speed"], "rows": rows}


def energy_race(e: Expr, start: tuple, end: Expr, n: int) -> tuple:
    """Four methods for the same motion, and what happens to the energy."""
    x, a, p0, v0, h = _flight(e, start, end, n)
    run = compile_real(e)

    def straight(p, v):
        return p + h * v, v + h * a(p)

    def speed_first(p, v):
        v += h * a(p)
        return p + h * v, v

    def four(p, v):
        p2, v2 = p + h / 2 * v, v + h / 2 * a(p)
        p3, v3 = p + h / 2 * v2, v + h / 2 * a(p2)
        p4, v4 = p + h * v3, v + h * a(p3)
        return p + h * ((v + 2 * v2 + 2 * v3 + v4) / 6), v + h * ((a(p) + 2 * a(p2) + 2 * a(p3) + a(p4)) / 6)

    first, rows, gaps = v0 * v0 / 2, [], []
    for way, go in (("Euler", straight), ("speed first", speed_first), ("leapfrog", lambda p, v: _hop(a, p, v, h)), ("Runge-Kutta", four)):
        p, v = p0, v0
        for _ in range(n):
            p, v = go(p, v)
            if not (abs(p) <= 1e6 and abs(v) <= 1e6):
                p = math.nan
                break
        if p != p:
            rows.append([way, "runs away", "", ""])
            gaps.append(math.inf)
            continue
        won = v * v / 2 - quad(run, x, p0, p) - first
        rows.append([way, _show(p, 6), _show(v, 6), "0" if abs(won) < 1e-9 else _show(won, 3)])
        gaps.append(0.0 if abs(won) < 1e-9 else abs(won))
    if min(gaps) == math.inf:
        _sound(math.inf)
    steps = [(f"{n} {'step' if n == 1 else 'steps'}, each {_show(h, 6)} long.", None), ("The energy of the motion is half of the speed squared. The energy of the place is what the push takes away on the way there. Their sum should stay the same.", None)]
    return ("word", rows[gaps.index(min(gaps))][0]), steps, "That's the way that changed the energy the least here.", {"head": ["Way", x, "speed", "Energy won"], "rows": rows}


def orbit(place: list, speed: list, pull: Expr, end: Expr, n: int) -> tuple:
    """A planet around a sun in the middle, with the leapfrog's steps."""
    if len(place) != 2 or len(speed) != 2:
        raise MathShapeError("This needs a place and a speed with two numbers each.", hint="An example: orbit([1, 0], [0, 1], 1, 2pi, 100).")
    if any(letters(v) for v in (*place, *speed, pull)):
        raise MathDomainError("This needs numbers, not letters.")
    (x, y), (u, v), m, h = map(evalf, place), map(evalf, speed), evalf(pull), _long(end, n)
    if not m > 0 or x == y == 0:
        raise MathDomainError("The pull has to be larger than 0, and the planet can't start inside the sun.")
    energy = (u * u + v * v) / 2 - m / math.sqrt(x * x + y * y)
    turn = x * v - y * u
    rows, show = [], shown_rows(n)

    def push(a, b):
        r = math.sqrt(a * a + b * b)
        if r < 1e-9:
            raise MathDomainError("The planet falls into the sun.")
        return -m * a / (r * r * r), -m * b / (r * r * r)

    for k in range(n + 1):
        if k in show:
            rows.append([_show(k * h, 5), _show(x, 5), _show(y, 5), _show(math.sqrt(x * x + y * y), 5), _show(math.sqrt(u * u + v * v), 5)])
        if k < n:
            a, b = push(x, y)
            u, v = u + h / 2 * a, v + h / 2 * b
            x, y = x + h * u, y + h * v
            a, b = push(x, y)
            u, v = u + h / 2 * a, v + h / 2 * b
            _sound(x, y)
    steps = [(f"{n} {'step' if n == 1 else 'steps'}, each {_show(h, 6)} long. The pull points to the sun at (0, 0), and at twice the distance, it's four times weaker.", None)]
    if energy < -1e-12:
        wide = m / (-2 * energy)
        flat = math.sqrt(max(1 - turn * turn / (m * wide), 0))
        steps.append((f"The energy {_show(energy, 5)} is negative, so the planet stays. Its way is an ellipse. The distance goes from {_show(wide * (1 - flat), 5)} to {_show(wide * (1 + flat), 5)}, and one turn takes {_show(2 * math.pi * wide * math.sqrt(wide / m), 5)}.", None))
    else:
        steps.append(("The energy isn't negative, so the planet is too fast. It leaves and never comes back.", None))
    now = (u * u + v * v) / 2 - m / math.sqrt(x * x + y * y)
    return _group([_tree(x, 5), _tree(y, 5)]), steps, f"The steps have changed the energy by {'0' if abs(now - energy) < 1e-9 else _show(now - energy, 2)}.", {"head": ["t", "x", "y", "Distance", "Speed"], "rows": rows}


def pendulum(angle: Expr, length: Expr) -> tuple:
    """How long one swing takes, there and back, also for a large angle."""
    if letters(angle) or letters(length):
        raise MathDomainError("This needs numbers, not letters.")
    a, size = evalf(angle), evalf(length)
    if not 0 < a < math.pi or not size > 0:
        raise MathDomainError("The angle has to be between 0 and 180 degrees, and the length larger than 0.", hint="An example: pendulum(pi/3, 1).")
    small, one, two, rows = 2 * math.pi * math.sqrt(size / EARTH), 1.0, math.cos(a / 2), []
    for k in range(20):
        rows.append([str(k), _show(one), _show(two)])
        if abs(one - two) < 1e-12:
            break
        one, two = (one + two) / 2, math.sqrt(one * two)
    true = small / one
    steps = [(f"For small angles, one swing takes 2pi*sqrt(L/g), and that's {_show(small, 6)} seconds with g = 9.81.", None),
             ("For the real angle, start with 1 and the cosine of half the angle. Take their mean and the root of their product, again and again, until both are the same. Divide the time by this number.", None)]
    return _tree(true, 6), steps, f"In seconds. That's {_show(100 * (true / small - 1), 3)}% longer than for a small swing.", {"head": ["Round", "Mean", "Root of the product"], "rows": rows}


# --- people and heat -------------------------------------------------------------------------

def epidemic(meet: Expr, heal: Expr, ill: Expr, days: int) -> tuple:
    """The healthy, the ill and the recovered, as shares of all people."""
    if any(letters(v) for v in (meet, heal, ill)):
        raise MathDomainError("This needs numbers, not letters.")
    b, g, i = evalf(meet), evalf(heal), evalf(ill)
    if not (b > 0 and g > 0 and 0 < i < 1 and b <= 20 and g <= 20):
        raise MathDomainError("The two rates have to be larger than 0 and at most 20, and the share of ill people between 0 and 1.", hint="An example: epidemic(0.4, 0.1, 0.001, 100).")
    if not 1 <= days <= 1000:
        raise MathLimitError("The number of days is a whole number from 1 to 1000.")
    names, runs = ["s", "i"], [lambda w: -b * w["s"] * w["i"], lambda w: b * w["s"] * w["i"] - g * w["i"]]
    v, h, rows, show, top, when = [1 - i, i], 0.1, [], shown_rows(days), i, 0
    for k in range(10 * days + 1):
        if v[1] > top:
            top, when = v[1], k
        if k % 10 == 0 and k // 10 in show:
            rows.append([str(k // 10), *(_show(a, 4) for a in (*v, 1 - v[0] - v[1]))])
        if k < 10 * days:
            v = _together(names, runs, 0.0, v, h)
    spread = b / g
    steps = [(f"Each ill person infects {_show(b, 4)} people per day as long as everybody else is healthy, and is ill for {_show(1 / g, 4)} days. That's {_show(spread, 4)} people in all.", None),
             (f"The number of ill people grows as long as more than {_show(100 / spread, 4)}% are still healthy." if spread > 1 else "That's not more than 1, so the illness fades from the start.", None)]
    note = "It's only falling from there." if not when else f"Most people are ill after about {_show(when / 10, 4)} days." if when < 10 * days else "At the end, the number of ill people still grows."
    return _tree(top, 4), steps, f"That's the largest share of ill people at one time. {note}", {"head": ["Day", "Healthy", "Ill", "Recovered"], "rows": rows}


def heat_rod(temps: list, share: Expr, n: int) -> tuple:
    """Heat creeps along a rod with fixed ends. In each step, a place gets a share of the difference to each neighbor."""
    v = [_number(t) for t in temps]
    r = _number(share)
    if not 3 <= len(v) <= 9:
        raise MathShapeError("The rod needs from 3 to 9 places.", hint="An example: heatrod([100, 0, 0, 0, 20], 1/4, 10).")
    if not 0 < r <= 1:
        raise MathDomainError("The share has to be larger than 0 and at most 1.")
    if not 1 <= n <= 200:
        raise MathLimitError("The number of steps is a whole number from 1 to 200.")
    tell = lambda a: _say(a) if a.denominator <= 100 else _short(a, 6)  # noqa: E731
    rows, show = [], shown_rows(n)
    for k in range(n + 1):
        if k in show:
            rows.append([str(k), *map(tell, v)])
        if k < n:
            v = [v[0], *(pr.nearest(b + r * (a - 2 * b + c), 40) for a, b, c in zip(v, v[1:], v[2:])), v[-1]]
    steps = [(f"New temperature = old one + {_say(r)} * (left neighbor - 2 * old one + right neighbor). The two ends stay as they are.", None),
             ("The share is at most 1/2, so the result is a mix of the old temperatures, and nothing can go wrong." if r <= Q(1, 2) else "The share is larger than 1/2. The old temperature then counts negative, and small differences can swing and grow.", None)]
    return _group([tree_of(num(a)) if a.denominator <= 100 else number_tree(_short(a, 6).replace("*10^", "e")) for a in v]), steps, "", {"head": ["Step", *(f"Place {k}" for k in range(1, len(v) + 1))], "rows": rows}
