"""Sequences far out, exactly: suprema, where a sequence stays close, what it comes back to, and fractions between two numbers.

A sequence is taken apart into parts that behave: with (-1)^n in it, the odd and the even places are looked at alone. Each part is a sum of
fractions of polynomials times q^n, kept as ``{q: (top, low)}``. Then the sign of every step far out is the sign of a polynomial, so nothing
is a guess. A function gives back its value, the steps in words, a note and a table. Mirrored in web/assets/js/core/math/nearness.js.
"""
from __future__ import annotations

import math
from fractions import Fraction as Q

from ..errors import MathDomainError, MathLimitError
from .algebra import poly_diff, poly_div, poly_expr, poly_gcd, poly_mul, poly_roots, trim
from .expr import INF, Expr, add, as_float, decimal, div, evalf, exactly, is_num, letters, mul, neg, num, power, subs, sym, tree_of
from .syntax import to_text

MAX_PARTS = 12
MAX_CALM = 5000         # where the calm part of a sequence begins at the latest
MAX_PLACE = 10 ** 15    # the largest place that is searched
MAX_POWER = 20000       # the largest n in q^n
MAX_DEGREE = 40
ONE, NONE = [Q(1)], [Q(0)]
KIND = "This works for fractions of polynomials, a polynomial times q^n, and signs such as (-1)^n."
HINT = "Some examples: n/(n + 1), (-1)^n/n, n/2^n."


def _say(q) -> str:
    return to_text(tree_of(q if isinstance(q, Expr) else num(q)))


def _odd_one() -> MathDomainError:
    return MathDomainError(KIND, hint=HINT)


# --- a part of a sequence -----------------------------------------------------

def _value(p: list[Q], n: int) -> Q:
    out = Q(0)
    for c in reversed(p):
        out = out * n + c
    return out


def _plus(a: list[Q], b: list[Q]) -> list[Q]:
    n = max(len(a), len(b))
    return trim([(a[i] if i < len(a) else Q(0)) + (b[i] if i < len(b) else Q(0)) for i in range(n)])


def _short(top: list[Q], low: list[Q]) -> tuple[list[Q], list[Q]]:
    """A fraction of polynomials in lowest terms, with 1 in front of the highest power below."""
    if top == NONE:
        return NONE, ONE
    if len(top) > MAX_DEGREE or len(low) > MAX_DEGREE:
        raise MathLimitError("The powers are too large here.")
    g = poly_gcd(top, low)
    if len(g) > 1:
        top, low = poly_div(top, g)[0], poly_div(low, g)[0]
    return [c / low[-1] for c in top], [c / low[-1] for c in low]


def _sum(a: dict, b: dict, size: int = 1) -> dict:
    out = dict(a)
    for q, (top, low) in b.items():
        t, u = out.get(q, (NONE, ONE))
        made = _short(_plus(poly_mul(t, low), poly_mul([c * size for c in top], u)), poly_mul(u, low))
        if made[0] == NONE:
            out.pop(q, None)
        else:
            out[q] = made
    return out


def _times(a: dict, b: dict) -> dict:
    out: dict = {}
    for q, (t, u) in a.items():
        for r, (v, w) in b.items():
            out = _sum(out, {q * r: _short(poly_mul(t, v), poly_mul(u, w))})
    return out


def _linear(e: Expr, x: str) -> tuple[Q, Q] | None:
    """The numbers a and b of an exponent a*n + b."""
    b, a = subs(e, {x: num(0)}), subs(e, {x: num(1)})
    two = subs(e, {x: num(2)})
    if not (is_num(a) and is_num(b) and is_num(two)) or two.args[0] - a.args[0] != a.args[0] - b.args[0] or subs(e, {x: num(5)}).key != num(5 * (a.args[0] - b.args[0]) + b.args[0]).key:
        return None
    return a.args[0] - b.args[0], b.args[0]


def _period(e: Expr, x: str) -> int:
    """After how many places the signs and the waves in it are back."""
    if x not in letters(e):
        return 1
    if e.kind == "^" and is_num(e.args[0]) and e.args[0].args[0] < 0:
        ab = _linear(e.args[1], x)
        if not ab or ab[0].denominator != 1 or ab[1].denominator != 1:
            raise _odd_one()
        return 1 if ab[0] % 2 == 0 else 2
    if e.kind == "f" and e.name in ("sin", "cos"):
        inner, some = e.args[0], num(1)
        turn = _linear(subs(inner, {"#pi": some}), x)
        if not turn or any(subs(inner, {x: num(n), "#pi": num(0)}).key != "0" for n in (0, 1)) or subs(inner, {x: some, "#pi": num(2)}).key != num(2 * sum(turn)).key:
            raise _odd_one()
        return (turn[0] / 2).denominator
    out = 1
    for k in e.args if e.kind in ("+", "*", "^") else ():
        out = math.lcm(out, _period(k, x))
    if out > MAX_PARTS:
        raise MathLimitError("The signs and waves need too many places until they are back.")
    return out


def _read(e: Expr, x: str, at: int) -> dict:
    """An expression as ``{q: fraction of polynomials}``, for the places that behave as ``at`` does."""
    if x not in letters(e) or e.kind == "f" and e.name in ("sin", "cos"):
        v = subs(e, {x: num(at)})
        if not is_num(v):
            raise _odd_one()
        return {Q(1): ([v.args[0]], ONE)} if v.args[0] else {}
    if e.key == x:
        return {Q(1): ([Q(0), Q(1)], ONE)}
    if e.kind in ("+", "*"):
        out = _read(e.args[0], x, at)
        for k in e.args[1:]:
            out = _sum(out, _read(k, x, at)) if e.kind == "+" else _times(out, _read(k, x, at))
        return out
    if e.kind != "^":
        raise _odd_one()
    base, up = e.args
    if is_num(up) and up.args[0].denominator == 1:
        k = int(up.args[0])
        if abs(k) > MAX_DEGREE:
            raise MathLimitError("The powers are too large here.")
        inner = _read(base, x, at)
        if k < 0:
            if len(inner) != 1:
                raise MathDomainError(f"{_say(base)} is always 0." if not inner else KIND, hint=HINT)
            (q, (top, low)), = inner.items()
            inner = {1 / q: _short(low, top)}
        out = {Q(1): (ONE, ONE)}
        for _ in range(abs(k)):
            out = _times(out, inner)
        return out
    ab = _linear(up, x)
    if not is_num(base) or not ab or ab[0].denominator != 1 or ab[1].denominator != 1 or max(abs(ab[0]), abs(ab[1])) > 100:
        raise _odd_one()
    size, sign = abs(base.args[0]), -1 if base.args[0] < 0 and (ab[0] * at + ab[1]) % 2 else 1
    return {size ** int(ab[0]): ([sign * size ** int(ab[1])], ONE)}


def _shift(f: dict, k: int) -> dict:
    """What it is ``k`` places further."""
    out = {}
    for q, pair in f.items():
        moved = []
        for p in pair:
            new: list[Q] = [Q(0)]
            for c in reversed(p):
                new = _plus(poly_mul(new, [Q(k), Q(1)]), [c])
            moved.append(new)
        out[q] = _short([c * q ** k for c in moved[0]], moved[1])
    return out


def _at(f: dict, n: int, x: str = "n") -> Q:
    out = Q(0)
    for q, (top, low) in f.items():
        below = _value(low, n)
        if below == 0:
            raise MathDomainError(f"There is no value at {x} = {n}.")
        if q != 1 and n > MAX_POWER:
            raise MathLimitError("This would need too many places.")
        out += _value(top, n) / below * (q ** n if q != 1 else 1)
    return out


def _sign(q: Q) -> int:
    return (q > 0) - (q < 0)


def _calm(p: list[Q]) -> int:
    """A place behind the last zero of a polynomial."""
    if len(p) < 2:
        return 1
    g = poly_gcd(p, poly_diff(p))
    one = poly_div(p, g)[0] if len(g) > 1 else p
    out = max([1, *(math.floor(r.real) + 2 for r in poly_roots(one) if abs(r.imag) < 1e-4 * (1 + abs(r.real)))])
    if out > MAX_CALM:
        raise MathLimitError("This sequence needs too long until it is calm.")
    return out


def _far(f: dict) -> tuple[int, int]:
    """The sign of a part far out, and a place from which on it is right."""
    if not f:
        return 1, 0
    if len(f) == 1:
        (q, (top, low)), = f.items()
        n = max(_calm(top), _calm(low))
        return n, _sign(_value(top, n) / _value(low, n))
    others = [q for q in f if q != 1]
    if len(f) > 2 or len(others) > 1 or len(f[Q(1)][0]) > 1 or len(f[Q(1)][1]) > 1:
        raise _odd_one()
    q, c = others[0], f[Q(1)][0][0]
    wave = {q: f[q]}
    n, side = _far(wave)
    n = max(n, _far(_sum(_shift(wave, 1), wave, -1))[0])
    while (abs(_at(wave, n)) < abs(c)) != (q < 1):
        n += 1
        if n > MAX_CALM:
            raise MathLimitError("This sequence needs too long until it is calm.")
    return n, _sign(c) if q < 1 else side


def _goal(f: dict):
    """The limit of a part: a fraction, or plus or minus infinity as a float."""
    out = Q(0)
    for q in sorted(f, reverse=True):
        top, low = f[q]
        if q < 1:
            continue
        if q > 1 or len(top) > len(low):
            return math.inf * _sign(top[-1])
        out = top[-1] if len(top) == len(low) else Q(0)
    return out


class _Parts:
    """A sequence as parts: part ``i`` is for the places i + 1, i + 1 + m and so on."""

    def __init__(self, e: Expr):
        names = letters(e)
        if len(names) > 1:
            raise MathDomainError("This needs a formula with one counting letter.", hint=HINT)
        self.x = names[0] if names else "n"
        self.m = _period(e, self.x)
        self.parts = [_read(e, self.x, r) for r in range(1, self.m + 1)]
        if all(p == self.parts[0] for p in self.parts):
            self.m, self.parts = 1, self.parts[:1]
        self.e = e
        self.ways = []   # for each part: from where on, up or down, the limit
        for p in self.parts:
            n, way = _far(_sum(_shift(p, self.m), p, -1))
            for _, low in p.values():
                n = max(n, _calm(low))
            self.ways.append((n, way, _goal(p)))
        self.calm = max(w[0] for w in self.ways)
        for n in range(1, self.calm):
            self.term(n)

    def term(self, n: int) -> Q:
        return _at(self.parts[(n - 1) % self.m], n, self.x)

    def first(self, i: int, n: int) -> int:
        """The first place of part ``i`` that isn't before ``n``."""
        return n + (i + 1 - n) % self.m

    def name(self, i: int) -> str:
        if self.m == 1:
            return ""
        if self.m == 2:
            return "At the even places, " if i else "At the odd places, "
        return f"At the places {i + 1}, {i + 1 + self.m}, {i + 1 + 2 * self.m} and so on, "

    def end(self, side: int, start: int = 1):
        """The smallest number that no term from ``start`` on is above (or the largest that none is below), and where it is reached."""
        best, place = None, None
        for n in range(start, max(start, self.calm)):
            v = self.term(n)
            if best is None or (v - best) * side > 0:
                best, place = v, n
        for i, (_, way, goal) in enumerate(self.ways):
            n = self.first(i, max(start, self.calm))
            v, where = (goal, None) if way == side else (self.term(n), n)
            if best is None or (v > best if side > 0 else v < best) or v == best and where is not None and (place is None or where < place):
                best, place = v, where
        return best, place

    def ways_in_words(self) -> list:
        out = []
        for i, (n, way, goal) in enumerate(self.ways):
            at = self.first(i, n)
            while way and at > self.m and _sign(self.term(at) - self.term(at - self.m)) == way:
                at -= self.m
            here = f"{self.name(i)}{'it' if self.m > 1 else 'It'} "
            if not way:
                out.append((f"{here}{'is' if at == i + 1 else f'is, from {self.x} = {at} on,'} always {_say(goal)}.", None))
                continue
            start = "" if at == i + 1 else f" from {self.x} = {at} on"
            size = " and passes every number." if isinstance(goal, float) else f" and comes as close to {_say(goal)} as you like."
            out.append((f"{here}{'rises' if way > 0 else 'falls'}{start}{size}", None))
        return out

    def first_terms(self) -> tuple:
        return (f"The first terms: {', '.join(_say(self.term(n)) for n in range(1, 7))}", None)


def _end_expr(v) -> Expr:
    return (INF if v > 0 else neg(INF)) if isinstance(v, float) else num(v)


# --- tools --------------------------------------------------------------------

def bound(e: Expr, side: int) -> tuple:
    """The supremum or the infimum of a sequence."""
    s = _Parts(e)
    best, place = s.end(side)
    steps = [s.first_terms(), *s.ways_in_words()]
    if isinstance(best, float):
        return _end_expr(best), steps, f"No number is {'above' if side > 0 else 'below'} all terms, so it isn't bounded {'above' if side > 0 else 'below'}.", None
    kind = "maximum" if side > 0 else "minimum"
    if place is None:
        return num(best), steps, f"No term is {_say(best)}, so there's no {kind}.", None
    return num(best), steps, f"It's the term with {s.x} = {place}, so it's the {kind}, too.", None


def bound_of_set(values: list[Expr], side: int) -> tuple:
    if any(letters(v) for v in values) or not values:
        raise MathDomainError("This needs a set of numbers with at least one member.")
    best = values[0]
    for v in values[1:]:
        if (evalf(v) - evalf(best)) * side > 0:
            best = v
    return best, [], f"It's a member of the set, so it's the {'maximum' if side > 0 else 'minimum'}, too.", None


def bound_of_solutions(s, side: int) -> tuple:
    """The same for all solutions of an inequality."""
    word, kind = ("above", "maximum") if side > 0 else ("below", "minimum")
    if s.side or s.periodic or s.complex:
        raise MathDomainError("This needs an inequality in one letter, such as x^2 < 2.")
    if s.ranges is None and not s.everything:
        if not (s.exact or s.rounded):
            raise MathDomainError("The set is empty.")
        return bound_of_set([*s.exact, *(num(exactly(v)) for v in s.rounded)], side)
    if not s.everything and not s.ranges:
        raise MathDomainError("The set is empty.")
    r = None if s.everything else s.ranges[-1 if side > 0 else 0]
    end, isin = (INF if side > 0 else neg(INF), False) if r is None else (r[1], r[3]) if side > 0 else (r[0], r[2])
    steps = [("Solve it first:", s.tree())]
    if end.key in (INF.key, neg(INF).key):
        return end, steps, f"No number is {word} all members, so the set isn't bounded {word}.", None
    return end, steps, f"It's a member of the set, so it's the {kind}, too." if isin else f"It isn't a member of the set, so there's no {kind}.", None


def rising(e: Expr) -> tuple:
    """Whether a sequence goes one way, and from where on."""
    s = _Parts(e)
    start, ways = s.calm, set()
    for i, p in enumerate(s.parts):
        n, way = _far(_sum(_shift(s.parts[(i + 1) % s.m], 1), p, -1))
        start = max(start, n)
        ways.add(way)
    steps = [s.first_terms()]
    if len(ways) > 1 and {1, -1} <= ways:
        return ("word", "neither"), [*steps, *s.ways_in_words()], "It goes up and down again and again.", None
    way = next((w for w in (1, -1) if w in ways), 0)
    fits = lambda n: _sign(s.term(n + 1) - s.term(n)) in ways  # noqa: E731
    while start > 1 and fits(start - 1):
        start -= 1
    word = "constant" if not way else ("never falls" if way > 0 else "never rises") if 0 in ways else "rising" if way > 0 else "falling"
    if s.m == 1 and way:
        f = _sum(_shift(s.parts[0], 1), s.parts[0], -1)
        steps.append((f"The next term minus this one, which is {'above' if way > 0 else 'below'} 0 from {s.x} = {start} on:", tree_of(_expr_of(f, s.x))))
    ends = {w[2] for w in s.ways}
    note = ""
    if len(ends) == 1 and way:
        (goal,) = ends
        note = "It isn't bounded, so it has no limit." if isinstance(goal, float) else f"It's bounded, too, so it has a limit: {_say(goal)}."
    return ("word", word + (f" from {s.x} = {start} on" if start > 1 else "")), steps, note, None


def _expr_of(f: dict, x: str) -> Expr:
    """A part as an expression again."""
    out = []
    for q in sorted(f, reverse=True):
        top, low = f[q]
        one = div(poly_expr(top, x), poly_expr(low, x))
        out.append(one if q == 1 else mul(one, power(num(q), sym(x))))
    return add(*out)


def _one_goal(s: _Parts) -> Q:
    goals = {w[2] for w in s.ways}
    if any(isinstance(g, float) for g in goals):
        raise MathDomainError("There's no limit: the sequence isn't bounded.")
    if len(goals) > 1:
        raise MathDomainError(f"There's no limit: it comes back to {' and to '.join(_say(g) for g in sorted(goals))} again and again.")
    return goals.pop()


def _error(eps: Expr) -> Q:
    if not is_num(eps) or eps.args[0] <= 0:
        raise MathDomainError("The error has to be a fraction above 0, such as 1/100.")
    return eps.args[0]


def _search(good, low: int) -> int:
    """The first number from ``low`` on that is good, if everything after a good one is good."""
    if good(low):
        return low
    step = 1
    while not good(low + step):
        step *= 2
        if low + step > MAX_PLACE:
            raise MathLimitError("This would need too many places.")
    bad, fine = low + step // 2 if step > 1 else low, low + step
    while fine - bad > 1:
        middle = (bad + fine) // 2
        bad, fine = (bad, middle) if good(middle) else (middle, fine)
    return fine


def from_where(e: Expr, error: Expr) -> tuple:
    """The first place from which on a sequence stays closer to its limit than an error."""
    s, eps = _Parts(e), _error(error)
    goal = _one_goal(s)
    gap = lambda n: abs(s.term(n) - goal)  # noqa: E731
    last = 0
    for i, p in enumerate(s.parts):
        f = _sum(p, {Q(1): ([goal], ONE)} if goal else {}, -1)
        begin = s.first(i, max(s.calm, _far(f)[0]))
        k = _search(lambda k: gap(begin + k * s.m) < eps, 0)
        n = begin + (k - 1) * s.m
        while n > 0 and gap(n) < eps:
            n -= s.m
        last = max(last, n)
    x, first = s.x, last + 1
    steps = [(f"The limit is {_say(goal)}.", None)]
    if s.m == 1:
        f = _sum(s.parts[0], {Q(1): ([goal], ONE)} if goal else {}, -1)
        steps.append(("The distance to it, without its sign:", tree_of(_expr_of(f, x) if _far(f)[1] >= 0 else _expr_of(_sum({}, f, -1), x))))
    if last:
        steps.append((f"At {x} = {last}, the distance is {_size(gap(last))}. That isn't below {_say(eps)}.", None))
    steps.append((f"At {x} = {first}, it's {_size(gap(first))}, and from there on, it stays below {_say(eps)}.", None))
    return num(first), steps, "", None


def _size(q: Q) -> str:
    """A fraction, or about a decimal if the fraction is long."""
    return _say(q) if q.denominator < 10 ** 9 and abs(q.numerator) < 10 ** 9 else f"about {decimal(as_float(q), 6)}"


def cauchy_from(e: Expr, error: Expr) -> tuple:
    """The first place from which on any two terms are closer to each other than an error."""
    s, eps = _Parts(e), _error(error)
    _one_goal(s)

    def ends(n: int):
        return s.end(1, n), s.end(-1, n)

    def good(n: int) -> bool:
        (high, a), (low, b) = ends(n)
        return high - low < eps or high - low == eps and (a is None or b is None)
    first = _search(good, 1)
    (high, _), (low, _) = ends(first)
    steps = [(f"From {s.x} = {first} on, all terms are between {_size(low)} and {_size(high)}. So two of them are never {_say(eps)} or more apart.", None)]
    if first > 1:
        (high, _), (low, _) = ends(first - 1)
        steps.insert(0, (f"From {s.x} = {first - 1} on, the terms still fill everything from {_size(low)} to {_size(high)}. That's too much.", None))
    return num(first), steps, "You don't need to know the limit for this.", None


def clusters(e: Expr) -> tuple:
    """The numbers that a sequence comes back to again and again."""
    s = _Parts(e)
    goals = sorted({w[2] for w in s.ways})
    steps = [s.first_terms(), *s.ways_in_words()]
    whole = ("group", "{", "}", *(tree_of(_end_expr(g)) for g in goals))
    if len(goals) == 1:
        return whole, steps, "It's only one, and it isn't a number, so there's no limit." if isinstance(goals[0], float) else "It's only one, so it's the limit.", None
    return whole, steps, f"The largest one, {_say(_end_expr(goals[-1]))}, is the limit superior, and the smallest one, {_say(_end_expr(goals[0]))}, is the limit inferior.", None


def _simplest(a: Q, b: Q) -> Q:
    """The fraction with the smallest number below the line between two numbers."""
    if a < 0 < b:
        return Q(0)
    if b <= 0:
        return -_simplest(-b, -a)
    f = math.floor(a)
    if f + 1 < b:
        return Q(f + 1)
    if a == f:
        return f + Q(1, math.floor(1 / (b - f)) + 1)
    return f + 1 / _simplest(1 / (b - f), 1 / (a - f))


def fraction_in(a: Expr, b: Expr) -> tuple:
    """A fraction between two numbers, as the proof finds it, and the simplest one."""
    if letters(a) or letters(b):
        raise MathDomainError("This needs two numbers.", hint="An example: fractionin(sqrt(2), 3/2).")
    ends = [v.args[0] if is_num(v) else exactly(evalf(v)) for v in (a, b)]
    if ends[0] > ends[1]:
        ends, a, b = ends[::-1], b, a
    gap = ends[1] - ends[0]
    if gap == 0:
        raise MathDomainError("The two numbers are the same, so nothing is between them.")
    if gap < Q(1, 10 ** (9 if not (is_num(a) and is_num(b)) else 30)):
        raise MathLimitError("The two numbers are too close to each other here.")
    n = math.floor(1 / gap) + 1
    m = math.floor(ends[0] * n) + 1
    steps = [(f"The gap is {_size(gap) if is_num(a) and is_num(b) else f'about {decimal(as_float(gap), 6)}'}, and 1/{n} is smaller.", None),
             (f"So steps of 1/{n} can't jump over the gap. The first one behind {_say(a)} is this one:", ("div", tree_of(num(m)), tree_of(num(n))))]
    out = _simplest(*ends)
    return num(out), steps, "" if out == Q(m, n) else f"{_say(out)} is between them, too, and no fraction there has a smaller number below the line.", None


def babylon(number: Expr, start: Expr, times: int) -> tuple:
    """Square roots as people in Babylon found them: the middle of x and a/x, with exact fractions."""
    if not is_num(number) or not is_num(start) or number.args[0] <= 0 or start.args[0] <= 0:
        raise MathDomainError("This needs two fractions above 0.", hint="An example: babylon(2, 1, 4).")
    if not 1 <= times <= 7:
        raise MathLimitError("From 1 to 7 steps, because the fractions double their length each time.")
    a, v = number.args[0], start.args[0]
    if max(a.numerator, a.denominator, v.numerator, v.denominator) > 10 ** 6:
        raise MathLimitError("The numbers are too large here.")
    rows = []
    for k in range(times + 1):
        if k:
            v = (v + a / v) / 2
        rows.append([str(k), _say(v) if v.numerator < 10 ** 12 else "a long fraction", decimal(as_float(v)), decimal(as_float(v * v - a), 4)])
    steps = [(f"Take the middle of x and {_say(a)}/x again and again.", None)]
    note = "It's the exact root." if v * v == a else "From step 1 on, every value is above the root, and each one is smaller than the one before."
    return num(v), steps, note, {"head": ["step", "x", "as a decimal", f"x^2 - {_say(a)}"], "rows": rows}


def _digits(q: Q, places: int, up: bool) -> str:
    """The first places of a positive fraction, rounded down or up."""
    size = 10 ** places
    n = q.numerator * size // q.denominator + (1 if up and q.numerator * size % q.denominator else 0)
    return f"{n // size}.{str(n % size).rjust(places, '0')}"


def e_bounds(n: int) -> tuple:
    """Two sequences with the number e between them."""
    if not 1 <= n <= 2000:
        raise MathLimitError("From 1 to 2000.")
    low = Q(n + 1, n) ** n
    high = low * Q(n + 1, n)
    ends = [_digits(low, 8, False), _digits(high, 8, True)]
    steps = [(f"(1 + 1/{n})^{n} rises with n, and it's below e: {ends[0]}, rounded down.", None),
             (f"(1 + 1/{n})^{n + 1} falls with n, and it's above e: {ends[1]}, rounded up.", None),
             (f"The gap is the first number divided by {n}, so it goes to 0.", None)]
    return ("rel", "< <", ("num", ends[0]), ("const", "e"), ("num", ends[1])), steps, "", None


__all__ = ["babylon", "bound", "bound_of_set", "bound_of_solutions", "cauchy_from", "clusters", "e_bounds", "fraction_in", "from_where", "rising"]
