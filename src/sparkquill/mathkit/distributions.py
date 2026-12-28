"""Distributions: hits in n tries, waiting for the first one, rare events, waiting times and the bell curve.

Mirrors ``web/assets/js/core/math/distributions.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
"""
from __future__ import annotations

import math

from ..errors import MathDomainError, MathLimitError
from . import numbers as nt
from .algebra import number_tree, simplify
from .chance import _cell, _chances, _less, _writer
from .data import _is, _plus, _tree, score
from .expr import HALF, MINUS, ONE, ZERO, Expr, add, decimal, div, evalf, fn, is_zero, letters, mul, neg, num, power, sub
from .syntax import to_text

MAX_TRIES = 1000
MAX_ADDED = 300   # chances that are added up exactly
MAX_WHOLE = 100   # tries whose whole distribution fits in a table
MAX_ROWS = 25


def _near(left, v: Expr, w):
    """``left = v`` where the value is short, and ``left ≈ 0.13865`` where it isn't."""
    t = w(v)
    return _is(left, t) if len(to_text(t)) <= 9 else ("rel", "≈", left, number_tree(decimal(evalf(v), 5)))


def _rounded(left, v: float):
    return ("rel", "≈", left, number_tree(decimal(v, 5)))


def _powers(base, n: int):
    return base if n == 1 else ("pow", base, ("num", str(n)))


def _try_chance(p: Expr) -> None:
    """A chance, or a letter for one."""
    if not letters(p):
        _chances([p])


# --- hits in n tries ------------------------------------------------------------

def _exact(n: int, p: Expr, k: int) -> Expr:
    if not 0 <= k <= n:
        return ZERO
    parts = [num(nt.combinations(n, k))]
    if k:
        parts.append(power(p, num(k)))
    if n - k:
        parts.append(power(sub(ONE, p), num(n - k)))
    return simplify(mul(*parts))


def exactly(n: int, p: Expr, k: int) -> tuple:
    """The chance of exactly k hits in n tries that don't influence each other."""
    _try_chance(p)
    if n > MAX_TRIES:
        raise MathLimitError("That number is too large.")
    out = _exact(n, p, k)
    if letters(p) or n < 1 or not 0 <= k <= n:
        return out, [], "" if 0 <= k <= n else "That can't happen.", None
    w, miss, ways = _writer(p), simplify(sub(ONE, p)), nt.combinations(n, k)
    one = simplify(mul(power(p, num(k)) if k else ONE, power(miss, num(n - k)) if n - k else ONE))
    each = [_powers(w(p), k)] if k else []
    if n - k:
        each.append(_powers(w(miss), n - k))
    return out, [("In how many ways can the hits be spread over the tries?", _is(("call", "comb", ("num", str(n)), ("num", str(k))), ("num", str(ways)))),
                 (f"Each of these ways has the same chance. Hits: {k}. Misses: {n - k}.", _near(each[0] if len(each) == 1 else ("mul", *each), one, w)),
                 ("Multiply.", _near(("mul", ("num", str(ways)), *each), out, w))], "", None


def _hits_table(w, first: int, chances: list[Expr]) -> dict | None:
    if len(chances) > MAX_ROWS:
        return None
    return {"head": ["hits", "chance"], "rows": [[str(first + i), _cell(w)(c)] for i, c in enumerate(chances)]}


def from_to(n: int, p: Expr, low: int, high: int) -> tuple:
    """The chance of a number of hits from ``low`` to ``high``, both included."""
    _try_chance(p)
    if n > MAX_ADDED:
        raise MathLimitError("That number is too large.")
    if low > high:
        raise MathDomainError("The first number of hits must be the smaller one.", hint="From 3 to 5 hits in 10 tries: binombetween(10, 1/2, 3, 5).")
    first, last = max(low, 0), min(high, n)
    chances = [_exact(n, p, k) for k in range(first, last + 1)]
    out = simplify(add(*chances, ZERO))
    if letters(p) or not chances:
        return out, [], "" if chances else "That can't happen.", None
    if last - first + 1 > n + 1 - len(chances) > 0:
        w = _writer(p)
        others = [_exact(n, p, k) for k in range(n + 1) if not first <= k <= last]
        rest = simplify(add(*others))
        return out, [("Only one other number of hits is left. It's shorter to start with its chance." if len(others) == 1 else f"It's shorter to add the other chances. There are {len(others)} of them.", _near(_plus([_cut(c, w) for c in others]), rest, w) if len(others) <= 5 else _cut(rest, w)),
                     ("Everything together makes 1, so take that away.", _near(_less(("num", "1"), _cut(rest, w)), out, w))], "", _hits_table(w, first, chances)
    w = _writer(p)
    adding = _near(_plus([_cut(c, w) for c in chances]), out, w) if len(chances) <= 5 else _cut(out, w)
    return out, [(f"Add the chances from {first} to {last} hits." if last > first else f"Only {first} {'hit counts' if first == 1 else 'hits count'}.", adding)], "", _hits_table(w, first, chances)


def _cut(v: Expr, w):
    """A chance inside of a sum, rounded if it's long."""
    t = w(v)
    return t if len(to_text(t)) <= 9 else number_tree(decimal(evalf(v), 5))


def hits(n: int, p: Expr) -> tuple:
    """The whole distribution of the hits in n tries. The value is how many you expect."""
    _chances([p])
    if n < 1:
        raise MathDomainError("There must be at least one try.")
    if n > MAX_WHOLE:
        raise MathLimitError(f"At most {MAX_WHOLE} tries fit in one table.", hint="For a single number of hits, there is binompdf(1000, 1/2, 500).")
    w, miss = _writer(p), simplify(sub(ONE, p))
    mean = simplify(mul(num(n), p))
    spread = simplify(mul(mean, miss))
    root = simplify(power(spread, HALF))
    rows, total, is_cut = [], ZERO, False
    for k in range(n + 1):
        c = _exact(n, p, k)
        total = simplify(add(total, c))
        if evalf(c) < 0.0001 and n > 12:
            is_cut = True
        else:
            rows.append([str(k), decimal(100 * evalf(c), 4) + "%", decimal(100 * evalf(total), 4) + "%"])
    steps = [("How many hits do you expect? The number of tries times the chance.", _is(("mul", ("num", str(n)), w(p)), w(mean))), ("The variance is that times the chance of a miss.", _is(("mul", w(mean), w(miss)), w(spread))),
             ("The standard deviation is its square root.", _near(("call", "sqrt", w(spread)), root, w))]
    return mean, steps, "Numbers of hits with a chance below 0.01% are left out of the table." if is_cut else "", {"head": ["hits", "exactly", "at most"], "rows": rows}


# --- waiting for the first hit --------------------------------------------------

def _wait_checks(p: Expr, k: int) -> None:
    _try_chance(p)
    if k < 1:
        raise MathDomainError("The first try has the number 1.", hint="The first six on the third roll: geompdf(1/6, 3).")
    if k > MAX_TRIES:
        raise MathLimitError("That number is too large.")


def first_at(p: Expr, k: int) -> tuple:
    """The chance that the first hit comes exactly on try number k."""
    _wait_checks(p, k)
    miss = simplify(sub(ONE, p))
    out = simplify(mul(power(miss, num(k - 1)), p)) if k > 1 else p
    if letters(p):
        return out, [], "", None
    w = _writer(p)
    if k == 1:
        return out, [("The first try has to be a hit.", w(p))], "", None
    never = simplify(power(miss, num(k - 1)))
    return out, [(f"First you miss {k - 1} {'time' if k == 2 else 'times'} in a row.", _near(_powers(w(miss), k - 1), never, w)), ("And then you hit.", _near(("mul", _powers(w(miss), k - 1), w(p)), out, w))], "", None


def first_by(p: Expr, k: int) -> tuple:
    """The chance that the first hit comes on try number k or earlier."""
    _wait_checks(p, k)
    miss = simplify(sub(ONE, p))
    never = simplify(power(miss, num(k)))
    out = simplify(sub(ONE, never))
    if letters(p):
        return out, [], "", None
    w = _writer(p)
    return out, [(f"It takes longer only if you miss {k} {'time' if k == 1 else 'times'} in a row.", _near(_powers(w(miss), k), never, w)), ("Everything else is a hit by then.", _near(_less(("num", "1"), _powers(w(miss), k)), out, w))], \
        "" if is_zero(p) else f"On average, the first hit comes on try number {_cell(w)(simplify(div(ONE, p))).replace('≈ ', 'about ')}.", None


# --- rare events ----------------------------------------------------------------

def _events_checks(m: Expr, k: int) -> None:
    if k < 0 or evalf(m) <= 0:
        raise MathDomainError("The mean must be above 0 and the count 0 or more.")
    if k > MAX_TRIES:
        raise MathLimitError("That number is too large.")


def _none_of(m: Expr):
    return ("pow", ("const", "e"), ("neg", _tree(m)))


def events(m: Expr, k: int) -> tuple:
    """The chance of exactly k events, if there are m on average."""
    _events_checks(m, k)
    out = mul(power(m, num(k)) if k else ONE, power(fn("exp", m), MINUS), num(1, math.factorial(k)))
    steps = [("The chance that nothing happens at all.", _rounded(_none_of(m), math.exp(-evalf(m))))]
    if k:
        top = _powers(_tree(m), k)
        steps.append((f"For {k} {'event' if k == 1 else 'events'}, multiply by the mean." if k == 1 else f"For {k} events, multiply by the mean {k} times, and divide by {k}!.",
                      _rounded(("mul", top if k == 1 else ("div", top, ("call", "factorial", ("num", str(k)))), _none_of(m)), evalf(out))))
    return out, steps, "", None


def events_up_to(m: Expr, k: int) -> tuple:
    """The chance of at most k events, if there are m on average."""
    _events_checks(m, k)
    if k > MAX_WHOLE:
        raise MathLimitError("That number is too large.")
    sizes = [simplify(mul(power(m, num(j)) if j else ONE, num(1, math.factorial(j)))) for j in range(k + 1)]
    all_of = simplify(add(*sizes))
    out = mul(all_of, power(fn("exp", m), MINUS))
    quiet = math.exp(-evalf(m))
    chances = [evalf(s) * quiet for s in sizes]
    rows = [[str(j), decimal(100 * c, 4) + "%", decimal(100 * sum(chances[:j + 1]), 4) + "%"] for j, c in enumerate(chances)]
    steps = [("The chance that nothing happens at all.", _rounded(_none_of(m), quiet)), ("Add up the chances for each number of events." if k else "That's the only number that counts.", number_tree(decimal(evalf(out), 5)))]
    return out, steps, "", {"head": ["events", "exactly", "at most"], "rows": rows} if k < MAX_ROWS else None


def waiting(m: Expr, x: Expr) -> tuple:
    """The chance that the next event comes within x, if it takes m on average."""
    if evalf(m) <= 0:
        raise MathDomainError("The mean must be above 0.", hint="A bus every 10 minutes on average, and the chance that it comes within 5: expcdf(10, 5).")
    if evalf(x) <= 0:
        return ZERO, [], "The wait can't be shorter than that.", None
    share = simplify(div(x, m))
    longer = power(fn("exp", share), MINUS)
    out = sub(ONE, longer)
    return out, [("How many average waits is that?", _near(("div", _tree(x), _tree(m)), share, _tree)), ("The chance that it takes longer.", _rounded(_none_of(share), evalf(longer))),
                 ("Everything else is sooner.", _rounded(_less(("num", "1"), _none_of(share)), evalf(out)))], "", None


# --- the bell curve -------------------------------------------------------------

def _scored(x: Expr, m: Expr, sd: Expr, words: str) -> tuple:
    """The z-score of ``x``, and the step that finds it."""
    z, _, _, _ = score(x, m, sd)
    if is_zero(m) and evalf(sd) == 1:
        return z, []
    return z, [(words, _near(("div", ("group", "(", ")", ("add", _tree(x), _tree(neg(m)))), _tree(sd)), z, _tree))]


def _numbers(*vs: Expr) -> None:
    if any(letters(v) for v in vs):
        raise MathDomainError("This needs a number.")


def below(x: Expr, m: Expr, sd: Expr) -> tuple:
    """The area under a bell curve to the left of x."""
    _numbers(x, m, sd)
    z, steps = _scored(x, m, sd, "How many standard deviations is it from the mean?")
    out = nt.normal_cdf(evalf(z))
    return out, [*steps, ("The area under the standard bell curve to the left of that.", number_tree(decimal(out, 5)))], "", None


def between(low: Expr, high: Expr, m: Expr, sd: Expr) -> tuple:
    """The area under a bell curve from one value to another."""
    _numbers(low, high, m, sd)
    if evalf(low) > evalf(high):
        raise MathDomainError("The first value must be the smaller one.", hint="From 85 to 115 with the mean 100 and the standard deviation 15: normbetween(85, 115, 100, 15).")
    a, first = _scored(low, m, sd, "The lower end, in standard deviations from the mean.")
    b, second = _scored(high, m, sd, "The upper end.")
    is_far = evalf(a) > 3   # both areas are nearly 1 there, so the difference is taken on the other side
    areas = sorted(nt.normal_cdf(-evalf(z) if is_far else evalf(z)) for z in (a, b))
    small, large = (number_tree(decimal(v, 5)) for v in areas)
    out = areas[1] - areas[0]
    return out, [*first, *second, (f"The areas under the standard bell curve to the {'right' if is_far else 'left'} of both ends.", ("seq", small, large)),
                 ("Take the smaller area away from the larger one.", _rounded(_less(large, small), out))], "", None


def value_at(p: Expr, m: Expr, sd: Expr) -> tuple:
    """The value of a bell curve with the area p to its left."""
    _numbers(p, m, sd)
    if evalf(sd) <= 0:
        raise MathDomainError("A standard deviation must be above 0.")
    z = nt.normal_inverse(evalf(p))
    out = evalf(m) + evalf(sd) * z
    steps = [("On the standard bell curve, this value has that area to its left.", number_tree(decimal(z, 5)))]
    if not (is_zero(m) and evalf(sd) == 1):
        steps.append(("Go that many standard deviations from the mean.", _rounded(("add", _tree(m), ("mul", number_tree(decimal(z, 5)), _tree(sd))), out)))
    return out, steps, "", None


__all__ = ["below", "between", "events", "events_up_to", "exactly", "first_at", "first_by", "from_to", "hits", "value_at", "waiting"]
