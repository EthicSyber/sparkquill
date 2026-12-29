"""Solving step by step: from a guess to a better one, for one equation, for several, and for large systems.

Mirrors ``web/assets/js/core/math/guesses.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
Every step works with about 40 digits, so the last digits that are shown are right, and the same on every machine.
"""
from __future__ import annotations

from fractions import Fraction as Q

from ..errors import MathConvergenceError, MathDomainError, MathLimitError, MathShapeError
from . import precise as pr
from .algebra import coefficients, number_tree, simplify
from .calculus import diff
from .expr import Expr, add, letters, mul, num, power, sym, tree_of
from .rounding import _figures, _many, _short
from .syntax import to_text

KEPT = 40       # a value keeps so many digits from one step to the next
SHOWN = 10      # and so many are shown
MOST = 60       # steps
MOST_PARTS = 100
MOST_LETTERS = 8
SETTLED = Q(1, 10**20)
FAR = Q(10**9)


def _say(e: Expr) -> str:
    return to_text(tree_of(e))


def _show(v: Q) -> str:
    return _short(v, SHOWN)


def _value(v: Q):
    return number_tree(_figures(v, 12))


def _small(v: Q) -> str:
    """The size of an error."""
    return _short(v, 3)


def _keep(v: Q) -> Q:
    return pr.nearest(v, KEPT)


def _letter(e: Expr) -> str:
    names = letters(e)
    if len(names) != 1:
        raise MathDomainError("This needs an equation with one letter.", hint="An example: x^3 + x - 1.")
    return names[0]


def _rule(e: Expr):
    x = _letter(e)
    return x, lambda v: _keep(pr.fine(e, {x: v}))


def _steps(times: int) -> int:
    if not 1 <= times <= MOST:
        raise MathLimitError(f"The number of steps has to be from 1 to {MOST}.")
    return times


def _place(e: Expr) -> Q:
    if letters(e):
        raise MathDomainError("The start has to be a number.")
    return pr.fine(e)


def _near(a: Q, b: Q) -> bool:
    return abs(a - b) <= SETTLED * max(1, abs(b))


def _lost(k: int):
    return MathConvergenceError(f"Step {k} leads to a place where the function has no value.", hint="Start at another place.")


def _away():
    return MathConvergenceError("The steps run away without end.", hint="Start closer to the solution, or take another way.")


def _at(f, v: Q, k: int) -> Q:
    """The value at a place that a step led to."""
    try:
        return f(v)
    except MathDomainError:
        raise _lost(k) from None
    except MathLimitError:
        raise _away() from None


def _ends(f, low: Expr, high: Expr) -> tuple[Q, Q, Q, Q]:
    a, b = _place(low), _place(high)
    if a >= b:
        raise MathDomainError("The first end has to be smaller than the second one.")
    left, right = f(a), f(b)
    if left * right > 0:
        raise MathDomainError(f"The values at both ends have the same sign: {_small(left)} and {_small(right)}.", hint="Look for two places with different signs. signchanges finds them.")
    return a, b, left, right


def _done(settled: bool, more: str = "") -> str:
    return "The places have settled, so this is a zero." + more if settled else "The places still move a little. Take more steps to get closer."


# --- where to look -----------------------------------------------------------------------

def sign_changes(e: Expr, low: Expr, high: Expr, parts: int = 10) -> tuple:
    """A table of values, and the places where the sign changes."""
    x, f = _rule(e)
    a, b = _place(low), _place(high)
    if a >= b:
        raise MathDomainError("The first end has to be smaller than the second one.")
    if not 1 <= parts <= MOST_PARTS:
        raise MathLimitError(f"The number of parts has to be from 1 to {MOST_PARTS}.")
    rows, found, before = [], [], None
    for k in range(parts + 1):
        at = a + (b - a) * k / parts
        try:
            y = f(at)
        except MathDomainError:
            rows.append([_show(at), "no value", ""])
            before = None
            continue
        rows.append([_show(at), _small(y), "0" if not y else "+" if y > 0 else "-"])
        if not y:
            found.append(f"at {_show(at)}")
        elif before and before[1] * y < 0:
            found.append(f"between {_show(before[0])} and {_show(at)}")
        before = (at, y)
    steps = [(f"Work out the value at {_many(parts + 1, 'place')}, and look for a change of the sign. In between, a curve without a jump has to cross the axis.", None)]
    note = f"There's a zero {', '.join(found[:-1])}{' and ' if len(found) > 1 else ''}{found[-1]}. A pole changes the sign, too, so check that there's no jump." if found else "The sign never changes here. There can still be two zeros close together, or one that only touches the axis."
    return num(len(found)), steps, note, {"head": [x, "Value", "Sign"], "rows": rows}


def cuts(low: Expr, high: Expr, room: Expr) -> tuple:
    """How often an interval has to be cut in half until it's small enough."""
    width, small = _place(high) - _place(low), _place(room)
    if width <= 0 or small <= 0:
        raise MathDomainError("This needs two ends, and a length above 0.", hint="An example: cuts(1, 2, 0.001).")
    n, now = 0, width
    while now > small:
        n, now = n + 1, now / 2
        if n > 1000:
            raise MathLimitError("That's more than 1000 cuts.")
    steps = [(f"The interval is {_short(width, 6)} long. After n cuts, it's {_short(width, 6)}/2^n.", None)]
    if n:
        steps.append((f"{_short(width, 6)}/2^{n - 1} = {_short(2 * now, 4)} is still too long, and {_short(width, 6)}/2^{n} = {_short(now, 4)} isn't.", None))
    return num(n), steps, "Ten cuts make it about 1000 times shorter." if n > 9 else "", None


# --- zeros between two ends ---------------------------------------------------------------

def false_position(e: Expr, low: Expr, high: Expr, times: int = 10) -> tuple:
    """Not in the middle, but where the line between the two ends meets the axis."""
    x, f = _rule(e)
    a, b, left, right = _ends(f, low, high)
    rows, at, settled = [], a if not left else b, not left or not right
    for k in range(0 if settled else _steps(times)):
        new = _keep((a * right - b * left) / (right - left))
        y = _at(f, new, k + 1)
        rows.append([str(k + 1), _show(a), _show(b), _show(new), _small(y)])
        settled = k > 0 and _near(new, at) or not y
        at = new
        if settled:
            break
        if left * y < 0:
            b, right = new, y
        else:
            a, left = new, y
    steps = [("Draw a line between the two ends of the curve. Where it meets the axis is the next cut:", ("div", ("add", ("mul", ("sym", "a"), ("call", "f", ("sym", "b"))), ("neg", ("mul", ("sym", "b"), ("call", "f", ("sym", "a"))))), ("add", ("call", "f", ("sym", "b")), ("neg", ("call", "f", ("sym", "a")))))),
             ("Keep the part where the sign changes.", None)]
    return _value(at), steps, _done(settled), {"head": ["Step", "a", "b", "Next", "Value"], "rows": rows} if rows else None


def safe_newton(e: Expr, low: Expr, high: Expr, times: int = 20) -> tuple:
    """Newton's method, with two ends that it can't leave."""
    x, f = _rule(e)
    slope = _slope(e, x)
    a, b, left, right = _ends(f, low, high)
    rows, at, settled = [], a if not left else b if not right else (a + b) / 2, not left or not right
    last = older = b - a
    for k in range(0 if settled else _steps(times)):
        y = _at(f, at, k + 1)
        if not y:
            rows.append([str(k + 1), _show(at), "0", "done", _show(at)])
            settled = True
            break
        if left * y < 0:
            b = at
        else:
            a, left = at, y
        try:
            m = slope(at)
        except (MathDomainError, MathLimitError):
            m = Q(0)
        new = _keep(at - y / m) if m else a
        inside = a < new < b and 2 * abs(new - at) <= older
        new = new if inside else (a + b) / 2
        rows.append([str(k + 1), _show(at), _small(y), "tangent" if inside else "cut in half", _show(new)])
        older, last = last, abs(new - at)
        settled, at = _near(new, at), new
        if settled:
            break
    steps = [("Go down the tangent, as in Newton's method. If that leads out of the interval, or if the steps hardly get shorter, cut it in half instead.", None), ("After each step, keep the part where the sign changes. So the zero can't get lost.", None)]
    return _value(at), steps, _done(settled), {"head": ["Step", x, "Value", "Way", "Next"], "rows": rows} if rows else None


def secant(e: Expr, first: Expr, second: Expr, times: int = 10) -> tuple:
    """Newton's method without a derivative: the line through the last two points."""
    x, f = _rule(e)
    before, at = _place(first), _place(second)
    if before == at:
        raise MathDomainError("This needs two different places to start.")
    old, y = f(before), f(at)
    rows, settled = [], not y
    for k in range(0 if settled else _steps(times)):
        if y == old:
            raise MathConvergenceError("The line through the two points is level, so it never meets the axis.", hint="Start at other places.")
        new = _keep(at - y * (at - before) / (y - old))
        if abs(new) > FAR:
            raise _away()
        rows.append([str(k + 1), _show(before), _show(at), _show(new), _small(_at(f, new, k + 1))])
        before, old, at = at, y, new
        y = _at(f, at, k + 1)
        settled = not y or _near(at, before)
        if settled:
            break
    steps = [("Take the line through the last two points instead of the tangent, and go to where it meets the axis:", ("add", ("sym", "b"), ("neg", ("div", ("mul", ("call", "f", ("sym", "b")), ("add", ("sym", "b"), ("neg", ("sym", "a")))), ("add", ("call", "f", ("sym", "b")), ("neg", ("call", "f", ("sym", "a"))))))))]
    return _value(at), steps, _done(settled), {"head": ["Step", "a", "b", "Next", "Value"], "rows": rows} if rows else None


def _slope(e: Expr, x: str):
    d = simplify(diff(e, x))
    return lambda v: _keep(pr.fine(d, {x: v}))


# --- round and round -----------------------------------------------------------------------

def fixed_point(g: Expr, start: Expr, times: int = 20) -> tuple:
    """Put a number in, take what comes out, and put that in again."""
    x, f = _rule(g)
    at, rows, settled, gaps = _place(start), [], False, []
    for k in range(_steps(times)):
        new = _at(f, at, k + 1)
        if abs(new) > FAR:
            raise MathConvergenceError("The numbers run away without end.", hint="Write the equation in another way, with x on its own on one side.")
        gaps.append(abs(new - at))
        rows.append([str(k + 1), _show(at), _show(new), _small(gaps[-1])])
        settled, at = _near(new, at), new
        if settled:
            break
    steps = [(f"Put in {x}, and take what comes out as the next {x}:", tree_of(g))]
    close = settled or len(gaps) > 1 and gaps[-1] < gaps[-2] and gaps[-1] <= Q(1, 1000) * max(1, abs(at))
    note = "It has settled: what goes in comes out again." if settled else "It gets closer, but it's still moving. Take more steps." if len(gaps) > 1 and gaps[-1] < gaps[-2] else "It isn't getting closer."
    if close:
        try:
            m = abs(_slope(g, x)(at))
            if m > SETTLED:
                note += f" Each step leaves about {_small(m)} of the error."
        except (MathDomainError, MathLimitError):
            pass
    return _value(at), steps, note, {"head": ["Step", x, "Comes out", "Change"], "rows": rows}


def settles(g: Expr, at: Expr) -> tuple:
    """Whether going round and round gets closer: that depends on the slope."""
    x, f = _rule(g)
    v = _place(at)
    d = simplify(diff(g, x))
    m = _keep(pr.fine(d, {x: v}))
    steps = [("The slope says what happens to a small error:", tree_of(d)), (f"At {x} = {_short(v, 6)}, that's {_small(m)}.", None)]
    size = abs(m)
    if size < 1:
        note = f"That's between -1 and 1, so it settles. Each step leaves about {_small(size)} of the error." if m else "The slope is 0, so it settles very fast."
        note += " The error changes its sign each time." if m < 0 else ""
    else:
        note = "That's exactly on the edge, so the slope alone doesn't tell." if size == 1 else f"That's outside of -1 and 1. Each step makes the error about {_small(size)} times as large, so it runs away."
    if abs(f(v) - v) > Q(1, 100) * max(1, abs(v)):
        note += f" But {_short(v, 6)} isn't a fixed point: {_show(f(v))} comes out."
    return ("word", "yes" if size < 1 else "no"), steps, note, None


# --- how fast -----------------------------------------------------------------------------

def speed_up(values: list[Expr]) -> tuple:
    """Aitken's trick: three numbers in a row show where they're going."""
    vs = [_place(v) for v in values]
    if not 3 <= len(vs) <= MOST:
        raise MathShapeError("This needs at least three numbers in a row.", hint="An example: speedup([1, 0.5, 0.75]).")
    rows = [[str(k + 1), _show(v), ""] for k, v in enumerate(vs)]
    out = None
    for k in range(2, len(vs)):
        a, b, c = vs[k - 2:k + 1]
        low = c - 2 * b + a
        if not low:
            if b == c:
                out = c
                rows[k][2] = _show(c)
            continue
        out = _keep(a - (b - a) ** 2 / low)
        rows[k][2] = _show(out)
    if out is None:
        raise MathDomainError("These numbers go on in equal steps, so they're not getting closer to anything.")
    steps = [("If each step leaves the same part of the error, three numbers in a row are enough to find the goal:", ("add", ("sym", "a"), ("neg", ("div", ("pow", ("group", "(", ")", ("add", ("sym", "b"), ("neg", ("sym", "a")))), ("num", "2")), ("add", ("sym", "c"), ("neg", ("mul", ("num", "2"), ("sym", "b"))), ("sym", "a"))))))]
    return _value(out), steps, "", {"head": ["Step", "Number", "Guess of the goal"], "rows": rows}


def pace(values: list[Expr], goal: Expr) -> tuple:
    """How fast numbers get closer to their goal."""
    end = _place(goal)
    gaps = [abs(_place(v) - end) for v in values]
    while gaps and not gaps[-1]:
        gaps.pop()
    if len(gaps) < 3 or len(gaps) > MOST or not all(gaps):
        raise MathShapeError("This needs at least three numbers that aren't there yet.", hint="An example: pace([1.5, 1.41667, 1.4142157], sqrt(2)).")
    rows = [["1", _small(gaps[0]), "", ""]]
    p = q = Q(0)
    for k in range(1, len(gaps)):
        q = gaps[k] / gaps[k - 1]
        text = ""
        if k > 1:
            before = gaps[k - 1] / gaps[k - 2]
            if before == 1:
                raise MathDomainError("Two of these numbers are equally far away, so there's no pace.")
            p = pr.ln(q) / pr.ln(before) if q != 1 else Q(0)
            text = _short(p, 3)
        rows.append([str(k + 1), _small(gaps[k]), _small(q), text])
    steps = [("Look at the errors, and divide each one by the one before.", None), ("The order is the logarithm of the last quotient, divided by the logarithm of the one before.", None)]
    if q >= 1:
        note = "The numbers aren't getting closer."
    elif abs(p - 2) <= Q(1, 4):
        note = "The order is about 2: each step doubles the number of good digits."
    elif abs(p - 1) <= Q(3, 20):
        note = f"The order is about 1: each step leaves about {_small(q)} of the error."
    elif Q(5, 4) < p < Q(7, 4):
        note = "The order is about 1.6, as with the secant method."
    else:
        note = ""
    return number_tree(_figures(p, 3)), steps, note, {"head": ["Step", "Error", "Error ÷ the one before", "Order"], "rows": rows}


# --- polynomials ---------------------------------------------------------------------------

def deflate(e: Expr, zero: Expr) -> tuple:
    """A polynomial, divided by x minus one of its zeros. What's left has all the other ones."""
    x = _letter(e)
    cs = coefficients(e, x)
    if cs is None or len(cs) < 2:
        raise MathDomainError("This needs a polynomial with one letter.", hint="An example: deflate(x^3 - 6x^2 + 11x - 6, 1).")
    if len(cs) > 41:
        raise MathLimitError("This works up to the power 40.")
    if letters(zero):
        raise MathDomainError("The zero has to be a number.")
    total, sums, rows = None, [], []
    for c in reversed(cs):
        times = simplify(mul(total, zero)) if total is not None else None
        total = c if times is None else simplify(times + c)
        sums.append(total)
        rows.append([_say(c), "" if times is None else _say(times), _say(total)])
    rest = sums.pop()
    n = len(sums) - 1
    out = add(*[mul(c, power(sym(x), num(n - k))) for k, c in enumerate(sums)])
    steps = [(f"Work out the value at {_say(zero)} in Horner's way. The sums on the way are the coefficients of what's left.", None)]
    if abs(pr.fine(rest)) < pr.ten(-30):
        note = f"The last sum is 0, so {_say(zero)} is a zero. The other zeros of the polynomial are the zeros of this one."
    else:
        note = f"The last sum is {_say(rest)}, and not 0. So {_say(zero)} isn't a zero, and that's the rest of the division."
    return simplify(out), steps, note, {"head": ["Coefficient", f"Times {_say(zero)}", "Sum"], "rows": rows}


# --- several equations ------------------------------------------------------------------------

def _solve(m: list[list[Q]]) -> list[Q] | None:
    """A small system, with the right side in the last column."""
    n = len(m)
    m = [r[:] for r in m]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        if not m[p][i]:
            return None
        m[i], m[p] = m[p], m[i]
        for r in range(n):
            if r != i and m[r][i]:
                k = m[r][i] / m[i][i]
                m[r] = [_keep(a - k * b) for a, b in zip(m[r], m[i])]
    return [_keep(m[i][n] / m[i][i]) for i in range(n)]


def _spot(vs: list[Q]):
    return ("group", "(", ")", *map(_value, vs))


def newton_system(es: list[Expr], start: list[Expr], times: int = 8) -> tuple:
    """Newton's method for several equations: tangent planes instead of a tangent."""
    names = sorted({x for e in es for x in letters(e)})
    if len(es) != len(names) or len(start) != len(names) or not 2 <= len(names) <= 4:
        raise MathShapeError("This needs as many equations as letters, two to four of them, and a start with a number for each letter.", hint="An example: newtonsystem((x^2 + y^2 - 4, x*y - 1), (2, 0.5)).")
    slopes = [[simplify(diff(e, x)) for x in names] for e in es]
    p, rows, settled = [_place(v) for v in start], [], False
    for k in range(_steps(times)):
        at = dict(zip(names, p))
        values = [_at(lambda v, e=e: _keep(pr.fine(e, v)), at, k) for e in es]
        rows.append([str(k), *map(_show, p), _small(max(map(abs, values)))])
        if not any(values):
            settled = True
            break
        by = _solve([[*(_at(lambda v, d=d: _keep(pr.fine(d, v)), at, k) for d in row), -y] for row, y in zip(slopes, values)])
        if by is None:
            raise MathConvergenceError("The planes that touch here don't meet in one point.", hint="Start at another place.")
        new = [_keep(a + b) for a, b in zip(p, by)]
        if max(map(abs, new)) > FAR:
            raise _away()
        settled, p = all(_near(a, b) for a, b in zip(new, p)), new
        if settled:
            rows.append([str(k + 1), *map(_show, p), "about 0"])
            break
    steps = [("Near a point, each equation is almost a plane. Its slopes are the derivatives, one for each letter:", None)] + [(f"{_say(e)}: {', '.join(map(_say, row))}", None) for e, row in zip(es, slopes)] + [("Solve the system of the planes. That's the way to the next point.", None)]
    return _spot(p), steps, "The point has settled, so all the equations are true there." if settled else "The point still moves a little. Take more steps.", {"head": ["Step", *names, "Largest value"], "rows": rows}


def _system(m, b: list[Expr]) -> tuple[list[list[Q]], list[Q]]:
    n = len(m)
    if not 2 <= n <= MOST_LETTERS or any(len(r) != n for r in m) or len(b) != n:
        raise MathShapeError(f"This needs a square matrix with 2 to {MOST_LETTERS} rows, and a number for each row.", hint="An example: jacobi([[4, 1], [1, 3]], [9, 5]).")
    if any(letters(e) for r in [*m, b] for e in r):
        raise MathDomainError("This needs numbers, not letters.")
    a = [[pr.fine(e) for e in r] for r in m]
    if not all(a[i][i] for i in range(n)):
        raise MathDomainError("There's a 0 on the diagonal, so one row can't be solved for its own letter.", hint="Swap two rows.")
    return a, [pr.fine(e) for e in b]


def _strong(a: list[list[Q]]) -> list[tuple[Q, Q]]:
    """The number on the diagonal and all the others in its row together, for each row."""
    return [(abs(r[i]), sum((abs(v) for k, v in enumerate(r) if k != i), Q(0))) for i, r in enumerate(a)]


def _rounds(m, b: list[Expr], times: int, at_once: bool) -> tuple:
    a, right = _system(m, b)
    n = len(a)
    v, settled, before = [Q(0)] * n, False, None
    rows, runs = [["0", *["0"] * n]], False
    for k in range(_steps(times)):
        old = v[:]
        for i in range(n):
            use = old if at_once else v
            v[i] = _keep((right[i] - sum((a[i][j] * use[j] for j in range(n) if j != i), Q(0))) / a[i][i])
        if max(map(abs, v)) > FAR:
            raise MathConvergenceError("The numbers run away without end.", hint="Swap the rows so that the largest number of each row is on the diagonal.")
        rows.append([str(k + 1), *map(_show, v)])
        gap = max(abs(p - q) for p, q in zip(v, old))
        runs, before = before is not None and gap >= before, gap
        settled = all(_near(p, q) for p, q in zip(v, old))
        if settled:
            break
    lines = ["Solve each row for its own letter, the one on the diagonal."]
    lines.append("Start with zeros. Put the old numbers into every row, and only then take over the new ones." if at_once else "Start with zeros. Go through the rows, and use each new number at once.")
    strong = all(p > q for p, q in _strong(a))
    note = "The numbers have settled." if settled else "The numbers don't get any closer." if runs else "The numbers still move a little. Take more steps."
    note += " In each row, the number on the diagonal is larger than all the others together, so this always works." if strong else ""
    return _spot(v), [(line, None) for line in lines], note, {"head": ["Round", *(f"x{k + 1}" for k in range(n))], "rows": rows}


def jacobi(m, b: list[Expr], times: int = 10) -> tuple:
    """A linear system, round by round, with the numbers of the round before."""
    return _rounds(m, b, times, True)


def seidel(m, b: list[Expr], times: int = 10) -> tuple:
    """The same, but each new number is used at once."""
    return _rounds(m, b, times, False)


def dominant(m) -> tuple:
    """Whether the number on the diagonal is larger than the rest of its row, in each row."""
    a, _ = _system(m, [num(0)] * len(m))
    sizes = _strong(a)
    rows = [[str(k + 1), _show(p), _show(q), "yes" if p > q else "no"] for k, (p, q) in enumerate(sizes)]
    good = all(p > q for p, q in sizes)
    note = "So jacobi and seidel settle, wherever they start." if good else "So nobody promises that jacobi and seidel settle. They still may."
    return ("word", "yes" if good else "no"), [("In each row, compare the size of the number on the diagonal with the sizes of all the others together.", None)], note, {"head": ["Row", "Diagonal", "The others together", "Larger?"], "rows": rows}
