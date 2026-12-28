"""Samples: how much a mean or a share jumps, intervals around them, how many to ask, and drawing again from the same data.

Mirrors ``web/assets/js/core/math/samples.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
"""
from __future__ import annotations

import math

from ..errors import MathDomainError, MathLimitError
from . import numbers as nt
from .algebra import number_tree, simplify
from .chance import _chances, _less, stream
from .data import _is, _plus, _tree
from .distributions import _near, _numbers
from .expr import HALF, ONE, Expr, add, decimal, div, evalf, mul, num, power, sub

MAX_SAMPLE = 10**9
MAX_RUNS = 5000
MAX_LIST = 200


def _size(n: int, least: int = 1) -> None:
    if n < least:
        raise MathDomainError("A sample needs at least one value." if least == 1 else f"This needs at least {least} values.")
    if n > MAX_SAMPLE:
        raise MathLimitError("That number is too large.")


def _level(v: Expr) -> float:
    """How sure an interval should be, such as 0.95."""
    _numbers(v)
    size = evalf(v)
    if not 0 < size < 1:
        raise MathDomainError("How sure you want to be is a number between 0 and 1.", hint="For 95%, type 0.95.")
    return size


def _above_zero(v: Expr, words: str) -> None:
    _numbers(v)
    if evalf(v) <= 0:
        raise MathDomainError(words)


def _spread(sd: Expr) -> None:
    _above_zero(sd, "A standard deviation must be above 0.")


def _figure(v: float, digits: int = 5):
    return number_tree(decimal(v, digits))


def _rounded(left, v: float):
    """``left ≈ 2.1909``, or ``left = 2`` where nothing had to be cut off."""
    return ("rel", "=" if decimal(v, 5) == decimal(v, 10) else "≈", left, _figure(v))


def _share(level: float) -> str:
    return f"{decimal(100 * level, 6)}%"


def _root(tree):
    return ("call", "sqrt", tree)


def _inside(tree):
    return ("group", "(", ")", tree)


def _whole(n: int):
    return ("num", str(n))


def _ends(low: float, high: float) -> list[float]:
    return [float(decimal(v, 6)) for v in (low, high)]


def _critical(level: float) -> tuple:
    """How many standard errors an interval of this level goes to each side, on the standard bell curve."""
    z = nt.normal_inverse((1 + level) / 2)
    return z, (f"The middle {_share(level)} of a bell curve go this many standard errors to each side.", _figure(z))


def _reach(times: float, error: float) -> tuple:
    return "Multiply them. That's the margin of error.", _rounded(("mul", _figure(times), _figure(error)), times * error)


def _both_ways(middle, center: float, margin: float) -> tuple:
    low, high = (0.0 if abs(v) < 1e-12 else v for v in (center - margin, center + margin))
    return "Go that far to both sides.", ("seq", _rounded(_less(middle, _figure(margin)), low), _rounded(("add", middle, _figure(margin)), high))


# --- standard errors ------------------------------------------------------------

def mean_error(sd: Expr, n: int) -> tuple:
    """How much the mean of n values usually misses the true mean."""
    _spread(sd)
    _size(n)
    out = simplify(div(sd, power(num(n), HALF)))
    return out, [("Divide the standard deviation by the root of how many values there are.", _near(("div", _tree(sd), _root(_whole(n))), out, _tree))], "Four times as many values make this half as large.", None


def _share_error(p: float, n: int) -> float:
    return math.sqrt(p * (1 - p) / n)


def share_error(p: Expr, n: int) -> tuple:
    """How much the share in a sample of n usually misses the true share."""
    _chances([p])
    _size(n)
    miss = simplify(sub(ONE, p))
    spread = simplify(mul(p, miss))
    out = simplify(power(div(spread, num(n)), HALF))
    return out, [("One answer is a hit or a miss. That has the variance p(1 - p).", _is(("mul", _tree(p), _tree(miss)), _tree(spread))),
                 ("Divide by how many you ask, and take the root.", _near(_root(("div", _tree(spread), _whole(n))), out, _tree))], "Four times as many people make this half as large.", None


# --- intervals ------------------------------------------------------------------

def _error_step(sd: Expr, n: int) -> tuple:
    error = evalf(sd) / math.sqrt(n)
    return error, ("The standard error: the standard deviation divided by the root of how many values there are.", _rounded(("div", _tree(sd), _root(_whole(n))), error))


def known_spread(mean: Expr, sd: Expr, n: int, level: Expr) -> tuple:
    """An interval for the true mean, if you know the standard deviation of everybody."""
    _numbers(mean)
    _spread(sd)
    _size(n)
    sure = _level(level)
    error, first = _error_step(sd, n)
    z, second = _critical(sure)
    middle = evalf(mean)
    return _ends(middle - z * error, middle + z * error), [first, second, _reach(z, error), _both_ways(_tree(mean), middle, z * error)], "", None


def from_sample(mean: Expr, sd: Expr, n: int, level: Expr) -> tuple:
    """An interval for the true mean, if the standard deviation comes from the sample itself."""
    _numbers(mean)
    _spread(sd)
    _size(n, 2)
    sure = _level(level)
    error, first = _error_step(sd, n)
    t = nt.t_inverse((1 + sure) / 2, n - 1)
    middle = evalf(mean)
    return _ends(middle - t * error, middle + t * error), \
        [first, (f"The standard deviation is only an estimate, so take the t curve with {n - 1} {'degree' if n == 2 else 'degrees'} of freedom, one less than the number of values. Its middle {_share(sure)} go this many standard errors to each side.", _figure(t)),
         _reach(t, error), _both_ways(_tree(mean), middle, t * error)], "", None


def from_list(vs: list[Expr], level: Expr) -> tuple:
    """The same, from the values themselves."""
    _size(len(vs), 2)
    mean = simplify(div(add(*vs), num(len(vs))))
    spread = simplify(div(add(*(power(sub(v, mean), num(2)) for v in vs)), num(len(vs) - 1)))
    sd = simplify(power(spread, HALF))
    if evalf(sd) <= 0:
        raise MathDomainError("All values are the same, so there's no spread to go by.")
    out, steps, note, table = from_sample(mean, sd, len(vs), level)
    steps[0] = (steps[0][0], _rounded(("div", _figure(evalf(sd)), _root(_whole(len(vs)))), evalf(sd) / math.sqrt(len(vs))))
    steps[-1] = _both_ways(_figure(evalf(mean)), evalf(mean), nt.t_inverse((1 + _level(level)) / 2, len(vs) - 1) * evalf(sd) / math.sqrt(len(vs)))
    return out, [("The mean of the sample.", _near(("div", _inside(_plus([_tree(v) for v in vs])), _whole(len(vs))) if len(vs) <= 12 else _tree(mean), mean, _tree)), ("Its standard deviation. For a sample, you divide by one less than the number of values.", _figure(evalf(sd))), *steps], note, table


def _hits(hits: int, n: int) -> None:
    _size(n)
    if not 0 <= hits <= n:
        raise MathDomainError("The number of hits goes from 0 to the size of the sample.", hint="540 of 1000 people say yes: propinterval(540, 1000).")


def for_share(hits: int, n: int, level: Expr) -> tuple:
    """An interval for the true share, from the hits in a sample."""
    _hits(hits, n)
    sure, p = _level(level), hits / n
    if hits in (0, n):
        raise MathDomainError(f"With {'no hits' if hits == 0 else 'nothing but hits'}, this interval has no width.", hint=f"There is a better one for that: wilson({hits}, {n}).")
    share, error = simplify(num(hits, n)), _share_error(p, n)
    z, second = _critical(sure)
    few = min(hits, n - hits)
    note = f"There {'is' if few == 1 else 'are'} only {few} {'hit' if hits <= n - hits else 'miss'}{'' if few == 1 else 's' if hits <= n - hits else 'es'}. Below 10, this interval misses the truth too often, and wilson({hits}, {n}) is better." if few < 10 else ""
    return _ends(p - z * error, p + z * error), [("The share in the sample.", _near(("div", _whole(hits), _whole(n)), share, _tree)),
                                                 ("The standard error of a share.", _rounded(_root(("div", ("mul", _figure(p), _inside(_less(("num", "1"), _figure(p)))), _whole(n))), error)), second, _reach(z, error), _both_ways(_figure(p), p, z * error)], note, None


def wilson(hits: int, n: int, level: Expr) -> tuple:
    """An interval for a share that also works for few hits, or for none."""
    _hits(hits, n)
    sure = _level(level)
    z, first = _critical(sure)
    more = z * z
    center = (hits + more / 2) / (n + more)
    margin = z / (n + more) * math.sqrt(hits * (n - hits) / n + more / 4)
    low, high = (0.0 if hits == 0 else center - margin), (1.0 if hits == n else center + margin)
    return _ends(low, high), [first, (f"Act as if you had asked z² = {decimal(more, 5)} more people, and half of them were hits. That's the middle.", _rounded(("div", _inside(("add", _whole(hits), _figure(more / 2))), _inside(("add", _whole(n), _figure(more)))), center)),
                              ("The margin of error, with the formula of Wilson.", _figure(margin)), _both_ways(_figure(center), center, margin)], "", None


def _two_errors(first: float, second: float) -> tuple:
    both = math.hypot(first, second)
    return both, ("The variances of two independent samples add, so the errors add like the sides of a right triangle.", _rounded(_root(("add", ("pow", _figure(first), ("num", "2")), ("pow", _figure(second), ("num", "2")))), both))


def mean_gap(m1: Expr, sd1: Expr, n1: int, m2: Expr, sd2: Expr, n2: int, level: Expr) -> tuple:
    """An interval for the difference of two true means."""
    _numbers(m1, m2)
    _spread(sd1)
    _spread(sd2)
    _size(n1, 2)
    _size(n2, 2)
    sure = _level(level)
    gap = simplify(sub(m1, m2))
    a, b = (evalf(sd) / math.sqrt(n) for sd, n in ((sd1, n1), (sd2, n2)))
    error, joined = _two_errors(a, b)
    z, second = _critical(sure)
    note = "With fewer than 30 values in a group, this is a little too narrow." if min(n1, n2) < 30 else ""
    return _ends(evalf(gap) - z * error, evalf(gap) + z * error), \
        [("The difference of the two means.", _is(_less(_tree(m1), _tree(m2)), _tree(gap))), ("The standard errors of both groups.", ("seq", *(_rounded(("div", _tree(sd), _root(_whole(n))), e) for sd, n, e in ((sd1, n1, a), (sd2, n2, b))))),
         joined, second, _reach(z, error), _both_ways(_tree(gap), evalf(gap), z * error)], _verdict(evalf(gap), z * error, note), None


def _verdict(gap: float, margin: float, note: str = "") -> str:
    says = "0 is inside, so it may well be that there's no difference at all." if abs(gap) <= margin else "0 is outside, so chance alone hardly explains the difference."
    return f"{says} {note}".strip()


def share_gap(h1: int, n1: int, h2: int, n2: int, level: Expr) -> tuple:
    """An interval for the difference of two true shares."""
    _hits(h1, n1)
    _hits(h2, n2)
    sure = _level(level)
    p, q = h1 / n1, h2 / n2
    a, b = _share_error(p, n1), _share_error(q, n2)
    if a == b == 0:
        raise MathDomainError("Nobody in either group is different from the others, so this interval has no width.")
    error, joined = _two_errors(a, b)
    z, second = _critical(sure)
    few = min(h1, n1 - h1, h2, n2 - h2) < 10
    return _ends(p - q - z * error, p - q + z * error), \
        [("The difference of the two shares.", _rounded(_less(("div", _whole(h1), _whole(n1)), ("div", _whole(h2), _whole(n2))), p - q)), ("The standard errors of both groups.", ("seq", _figure(a), _figure(b))), joined, second, _reach(z, error), _both_ways(_figure(p - q), p - q, z * error)], \
        _verdict(p - q, z * error, "With fewer than 10 hits or misses in a group, don't trust this too much." if few else ""), None


# --- how many -------------------------------------------------------------------

def _round_up(size: float) -> int:
    if size > MAX_SAMPLE:
        raise MathLimitError("That would take more than a billion.")
    return max(1, math.ceil(size - 1e-9))


def size_for_mean(margin: Expr, sd: Expr, level: Expr) -> tuple:
    """How many values you need for a mean with this margin of error."""
    _above_zero(margin, "The margin of error must be above 0.")
    _spread(sd)
    z, first = _critical(_level(level))
    size = (z * evalf(sd) / evalf(margin)) ** 2
    out = _round_up(size)
    return num(out), [first, ("How many values make the margin of error this small?", _rounded(("pow", _inside(("div", ("mul", _figure(z), _tree(sd)), _tree(margin))), ("num", "2")), size)), ("Round up, so that it's enough.", _whole(out))], "", None


def size_for_share(margin: Expr, level: Expr, p: Expr) -> tuple:
    """How many people you need to ask for a share with this margin of error."""
    _above_zero(margin, "The margin of error must be above 0.")
    if evalf(margin) >= 1:
        raise MathDomainError("The margin of error of a share is a number below 1.", hint="For 3 percentage points, type 0.03.")
    _chances([p])
    z, first = _critical(_level(level))
    miss = simplify(sub(ONE, p))
    size = z * z * evalf(p) * evalf(miss) / evalf(margin) ** 2
    out = _round_up(size)
    return num(out), [first, ("How many people make the margin of error this small?", _rounded(("div", ("mul", ("pow", _figure(z), ("num", "2")), _tree(p), _tree(miss)), ("pow", _tree(margin), ("num", "2"))), size)), ("Round up, so that it's enough.", _whole(out))], \
        "This is for the hardest case, a share of one half. If you know that the share is far from that, put it at the end." if evalf(p) == 0.5 else "", None


# --- the t curve ----------------------------------------------------------------

def t_value(p: Expr, df: Expr) -> tuple:
    """The value of the t curve with the area p to its left."""
    _numbers(p, df)
    return nt.t_inverse(evalf(p), evalf(df)), [], "", None


# --- counting what you can't count ----------------------------------------------

def recapture(marked: int, caught: int, again: int) -> tuple:
    """How many animals there are, from how many of the marked ones you catch again."""
    if min(marked, caught) < 1 or not 0 <= again <= min(marked, caught):
        raise MathDomainError("You can't catch more marked ones than you marked, or than you caught.", hint="Mark 50, catch 40 later, and 8 of them have a mark: recapture(50, 40, 8).")
    if again == 0:
        raise MathDomainError("Without a marked one in the second catch, there's nothing to go by. There must be many.")
    out = simplify(num(marked * caught, again))
    share = simplify(num(again, caught))
    return out, [("The share of marked ones in the second catch.", _is(("div", _whole(again), _whole(caught)), _tree(share))),
                 ("It should be about the share of marked ones among all of them. So divide the number you marked by it.", _near(("div", ("mul", _whole(marked), _whole(caught)), _whole(again)), out, _tree))], "", None


def tanks(largest: int, count: int) -> tuple:
    """How many there are, if they're numbered from 1 and you've seen some of the numbers."""
    if count < 1 or largest < count:
        raise MathDomainError("The largest number can't be smaller than how many you've seen.", hint="You see 4 numbers, and the largest is 60: tanks(60, 4).")
    gap = simplify(sub(num(largest, count), ONE))
    out = simplify(add(num(largest), gap))
    return out, [("The numbers you've seen leave gaps. How large is a gap on average?", _near(_less(("div", _whole(largest), _whole(count)), ("num", "1")), gap, _tree)), ("There should be such a gap above the largest one, too.", _near(("add", _whole(largest), _tree(gap)), out, _tree))], "", None


# --- drawing again --------------------------------------------------------------

def bootstrap(vs: list[Expr], runs: int, seed: int) -> tuple:
    """Draw new samples from the sample itself, and look at how much their means jump."""
    n = len(vs)
    _size(n, 2)
    if n > MAX_LIST:
        raise MathLimitError(f"At most {MAX_LIST} values.")
    if not 100 <= runs <= MAX_RUNS:
        raise MathDomainError(f"The number of new samples goes from 100 to {MAX_RUNS}.")
    sizes, luck, means = [evalf(v) for v in vs], stream(seed), []
    for _ in range(runs):
        total = 0.0
        for _ in range(n):
            total += sizes[int(next(luck) * n)]
        means.append(total / n)
    means.sort()
    rows = []
    for share in (50, 80, 90, 95, 99):
        low, high = (means[max(0, math.ceil(runs * part / 200 - 1e-9) - 1)] for part in (100 - share, 100 + share))
        rows.append([f"{share}%", decimal(low, 5), decimal(high, 5)])
    ends = [float(v) for v in rows[3][1:]]
    mean = simplify(div(add(*vs), num(n)))
    return ends, [("The mean of your sample.", _figure(evalf(mean))), (f"Draw {n} of its values with putting back, and take their mean. Do that {runs} times. The middle 95% of these means are your interval.", ("group", "[", "]", *map(_figure, ends)))], \
        f"With another number at the end, you get other luck: bootstrap([1, 2, 5], {runs}, 2).", {"head": ["the middle", "from", "to"], "rows": rows}


__all__ = ["bootstrap", "for_share", "from_list", "from_sample", "known_spread", "mean_error", "mean_gap", "recapture", "share_error", "share_gap", "size_for_mean", "size_for_share", "t_value", "tanks", "wilson"]
