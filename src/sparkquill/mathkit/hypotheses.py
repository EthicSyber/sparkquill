"""Tests: could it be just luck? One share or mean, two groups, shuffled labels, tables of counts, and how good a test is.

Mirrors ``web/assets/js/core/math/hypotheses.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a
note and a table. The value of a test is its p-value for a difference in either direction, and the table has both sides, too.
"""
from __future__ import annotations

import itertools
import math

from ..errors import MathDomainError, MathLimitError
from . import numbers as nt
from .algebra import simplify
from .chance import _less, stream
from .data import _is, _tree
from .distributions import _numbers
from .expr import Expr, add, decimal, div, evalf, mul, num, power, sub
from .samples import _above_zero, _figure, _hits, _inside, _root, _rounded, _share_error, _size, _spread, _two_errors, _whole

MAX_TRIES = 1000
MAX_COUNTED = 5000   # ways to deal out the labels that are counted one by one
MAX_RUNS = 5000
MAX_LIST = 200
MAX_FIELDS = 60
SAME = 1 + 1e-7      # two chances this close count as equal


def _chance(v: float) -> float:
    """Six decimals are more than enough for a p-value, and they're the same everywhere."""
    return math.floor(min(1.0, max(0.0, v)) * 1e6 + 0.5) / 1e6


def _says(p: float) -> str:
    if p == 0:
        return "That's less than one in a million, so it's written as 0. Luck alone hardly explains this."
    if p <= 0.05:
        return "That's at most 5%: if it were just luck, a result like this would be rare."
    return "That's more than 5%: luck alone can do this. But that's no proof that it was luck."


def _sides(more: float, fewer: float, both: float, words=("more", "less")) -> dict:
    return {"head": ["Is it really", "p-value"], "rows": [[w, decimal(_chance(p), 6)] for w, p in ((words[0], more), (words[1], fewer), ("different", both))]}


def _verdict(more: float, fewer: float, both: float, steps: list, note: str = "", words=("more", "less")) -> tuple:
    p = _chance(both)
    return p, steps, f"{_says(p)} {note}".strip(), _sides(more, fewer, both, words)


def _bell(z: float, steps: list, note: str = "") -> tuple:
    """The end of every test with a bell curve."""
    tail = nt.normal_cdf(-abs(z))
    both = 2 * tail
    more, fewer = nt.normal_cdf(-z), nt.normal_cdf(z)
    return _verdict(more, fewer, both, [*steps, ("How much of a bell curve is at least that far out, on both sides together?", _twice(tail))], note)


def _twice(tail: float):
    return ("rel", "≈", ("mul", ("num", "2"), _figure(_chance(tail))), _figure(_chance(2 * tail)))


def _far_out(gap, size: float, error: float) -> tuple:
    """How many standard errors a result is away from what luck expects."""
    return "How many standard errors is that away?", _rounded(("div", gap, _figure(error)), size)


# --- hits -----------------------------------------------------------------------

def _claim(p: Expr) -> float:
    _numbers(p)
    size = evalf(p)
    if not 0 < size < 1:
        raise MathDomainError("The chance you want to test must be between 0 and 1.", hint="16 hits in 20 tries of a fair coin: binomtest(16, 20, 1/2).")
    return size


def _all_as_rare(chances: list[float], seen: float) -> float:
    return math.fsum(c for c in chances if c <= seen * SAME)


def exact_hits(hits: int, n: int, p: Expr) -> tuple:
    """Could this many hits be luck, if each try is a hit with the chance p? All chances are added up."""
    _hits(hits, n)
    if n > MAX_TRIES:
        raise MathLimitError(f"At most {MAX_TRIES} tries are added up.", hint=f"For more, there is proptest({hits}, {n}, 1/2).")
    size = _claim(p)
    chances = [math.exp(math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1) + k * math.log(size) + (n - k) * math.log(1 - size)) for k in range(n + 1)]
    more, fewer, both = math.fsum(chances[hits:]), math.fsum(chances[:hits + 1]), _all_as_rare(chances, chances[hits])
    usual = simplify(mul(num(n), p))
    high = hits >= n * size
    end = (f"{hits} or more hits" if hits < n else f"{hits} hits") if high else (f"{hits} or fewer hits" if hits else "no hits")
    return _verdict(more, fewer, both, [("With only luck, you expect this many hits.", _is(("mul", _whole(n), _tree(p)), _tree(usual))),
                                        (f"How likely are {end} then?", _figure(_chance(more if high else fewer))),
                                        ("Add everything on the other side that's just as unlikely, or even less likely.", _figure(_chance(both)))])


def one_share(hits: int, n: int, p: Expr) -> tuple:
    """The same question for many tries, with a bell curve."""
    _hits(hits, n)
    size = _claim(p)
    seen, error = hits / n, _share_error(size, n)
    z = (seen - size) / error
    small = min(n * size, n * (1 - size)) < 10
    note = f"With luck, you'd expect fewer than 10 hits or misses here, so a bell curve isn't good enough. Take binomtest({hits}, {n}, p)." if small else ""
    return _bell(z, [("The share in the sample.", _rounded(("div", _whole(hits), _whole(n)), seen)),
                     ("The standard error, if the claim is right.", _rounded(_root(("div", ("mul", _tree(p), _inside(_less(("num", "1"), _tree(p)))), _whole(n))), error)),
                     _far_out(_less(_figure(seen), _tree(p)), z, error)], note)


# --- means ----------------------------------------------------------------------

def _error_of(sd: Expr, n: int) -> tuple:
    error = evalf(sd) / math.sqrt(n)
    return error, ("The standard error: the standard deviation divided by the root of how many values there are.", _rounded(("div", _tree(sd), _root(_whole(n))), error))


def known_spread(mean: Expr, claim: Expr, sd: Expr, n: int) -> tuple:
    """Could this mean be luck, if the true one is ``claim`` and you know the standard deviation?"""
    _numbers(mean, claim)
    _spread(sd)
    _size(n)
    error, first = _error_of(sd, n)
    z = (evalf(mean) - evalf(claim)) / error
    return _bell(z, [first, _far_out(_less(_tree(mean), _tree(claim)), z, error)])


def _t_end(t: float, df: float, steps: list, note: str = "") -> tuple:
    tail = nt.t_cdf(-abs(t), df)
    more, fewer = (tail, 1 - tail) if t > 0 else (1 - tail, tail)
    freedom = decimal(df, 5)
    return _verdict(more, fewer, 2 * tail, [*steps, (f"How much of the t curve with {freedom} {'degree' if df == 1 else 'degrees'} of freedom is at least that far out, on both sides together?", _twice(tail))], note)


def from_sample(mean: Expr, claim: Expr, sd: Expr, n: int) -> tuple:
    """The same, if the standard deviation comes from the sample itself."""
    _numbers(mean, claim)
    _spread(sd)
    _size(n, 2)
    error, first = _error_of(sd, n)
    t = (evalf(mean) - evalf(claim)) / error
    return _t_end(t, n - 1, [first, _far_out(_less(_tree(mean), _tree(claim)), t, error)])


def _summary(vs: list[Expr]) -> tuple[Expr, Expr]:
    """The mean of a list, and its variance as a sample."""
    _size(len(vs), 2)
    mean = simplify(div(add(*vs), num(len(vs))))
    return mean, simplify(div(add(*(power(sub(v, mean), num(2)) for v in vs)), num(len(vs) - 1)))


def from_list(vs: list[Expr], claim: Expr) -> tuple:
    """The same, from the values themselves."""
    _numbers(claim)
    mean, spread = _summary(vs)
    n, sd = len(vs), math.sqrt(evalf(spread))
    if sd <= 0:
        raise MathDomainError("All values are the same, so there's no spread to go by.")
    error = sd / math.sqrt(n)
    t = (evalf(mean) - evalf(claim)) / error
    return _t_end(t, n - 1, [("The mean of the sample.", _figure(evalf(mean))), ("Its standard deviation. For a sample, you divide by one less than the number of values.", _figure(sd)),
                             ("The standard error: the standard deviation divided by the root of how many values there are.", _rounded(("div", _figure(sd), _root(_whole(n))), error)),
                             _far_out(_less(_figure(evalf(mean)), _tree(claim)), t, error)])


def two_lists(first: list[Expr], second: list[Expr]) -> tuple:
    """Could the difference of two small groups be luck? This is the test of Welch, which doesn't need equal spreads."""
    (m1, v1), (m2, v2) = _summary(first), _summary(second)
    a, b = evalf(v1) / len(first), evalf(v2) / len(second)
    if a + b <= 0:
        raise MathDomainError("All values in each group are the same, so there's no spread to go by.")
    error, joined = _two_errors(math.sqrt(a), math.sqrt(b))
    gap = evalf(m1) - evalf(m2)
    df = (a + b) ** 2 / (a * a / (len(first) - 1) + b * b / (len(second) - 1))
    return _t_end(gap / error, df, [("The means of both groups.", ("seq", _figure(evalf(m1)), _figure(evalf(m2)))), ("The standard errors of both groups.", ("seq", _figure(math.sqrt(a)), _figure(math.sqrt(b)))), joined,
                                    _far_out(_less(_figure(evalf(m1)), _figure(evalf(m2))), gap / error, error)], "The degrees of freedom come from a formula by Welch, so they needn't be whole.")


def two_means(m1: Expr, sd1: Expr, n1: int, m2: Expr, sd2: Expr, n2: int) -> tuple:
    """Could the difference of two means be luck?"""
    _numbers(m1, m2)
    _spread(sd1)
    _spread(sd2)
    _size(n1, 2)
    _size(n2, 2)
    a, b = evalf(sd1) / math.sqrt(n1), evalf(sd2) / math.sqrt(n2)
    error, joined = _two_errors(a, b)
    z = (evalf(m1) - evalf(m2)) / error
    note = "With fewer than 30 values in a group, this p-value is a little too small. If you have the values, ttest with two lists is better." if min(n1, n2) < 30 else ""
    return _bell(z, [("The standard errors of both groups.", ("seq", *(_rounded(("div", _tree(sd), _root(_whole(n))), e) for sd, n, e in ((sd1, n1, a), (sd2, n2, b))))), joined,
                     _far_out(_less(_tree(m1), _tree(m2)), z, error)], note)


def two_shares(h1: int, n1: int, h2: int, n2: int) -> tuple:
    """Could the difference of two shares be luck?"""
    _hits(h1, n1)
    _hits(h2, n2)
    hits, n = h1 + h2, n1 + n2
    if hits in (0, n):
        raise MathDomainError("Nobody in either group is different from the others, so there's nothing to compare.")
    p, q, both = h1 / n1, h2 / n2, hits / n
    error = math.sqrt(both * (1 - both) * (1 / n1 + 1 / n2))
    z = (p - q) / error
    small = min(both, 1 - both) * min(n1, n2) < 5
    formula = _root(("mul", _figure(both), _inside(_less(("num", "1"), _figure(both))), _inside(("add", ("div", ("num", "1"), _whole(n1)), ("div", ("num", "1"), _whole(n2))))))
    return _bell(z, [("The shares of both groups.", ("seq", _rounded(("div", _whole(h1), _whole(n1)), p), _rounded(("div", _whole(h2), _whole(n2)), q))),
                     ("If there's no difference, both groups are one large group with this share.", _rounded(("div", _whole(hits), _whole(n)), both)),
                     ("The standard error of the difference, with that share.", _rounded(formula, error)), _far_out(_less(_figure(p), _figure(q)), z, error)],
                 f"The numbers are small, so fisher({h1}, {n1 - h1}, {h2}, {n2 - h2}) is better." if small else "")


# --- dealing out the labels again ------------------------------------------------

def fisher(a: int, b: int, c: int, d: int) -> tuple:
    """Two rows of hits and misses: every way to deal out the hits is counted."""
    if min(a, b, c, d) < 0 or a + b < 1 or c + d < 1:
        raise MathDomainError("This needs the hits and misses of two groups, and nobody can be counted less than 0 times.", hint="3 of 4 against 1 of 4: fisher(3, 1, 1, 3).")
    n, hits, group = a + b + c + d, a + c, a + b
    if n > MAX_TRIES:
        raise MathLimitError(f"At most {MAX_TRIES} people are counted.", hint=f"For more, there is proptest({a}, {a + b}, {c}, {c + d}).")
    ways = {k: math.comb(hits, k) * math.comb(n - hits, group - k) for k in range(max(0, group - (n - hits)), min(hits, group) + 1)}
    total, seen = math.comb(n, group), ways[a]
    more, fewer, both = sum(w for k, w in ways.items() if k >= a), sum(w for k, w in ways.items() if k <= a), sum(w for w in ways.values() if w <= seen)
    out = simplify(num(both, total))
    steps = [(f"Shuffle all {n} results, and give {group} of them to the first group. In how many ways can you do that?", _huge(("call", "comb", _whole(n), _whole(group)), total)),
             (f"In how many of them does the first group get exactly {a} {'hit' if a == 1 else 'hits'}?", _huge(("mul", ("call", "comb", _whole(hits), _whole(a)), ("call", "comb", _whole(n - hits), _whole(group - a))), seen)),
             ("Count every way that's as rare as this one, or rarer, and divide by all the ways.", _figure(_chance(both / total)))]
    p, _, note, table = _verdict(more / total, fewer / total, both / total, steps)
    return out if total < 10**9 else p, steps, note, table


def _huge(left, n: int):
    """A number of ways, written out as long as somebody can read it."""
    return ("rel", "=", left, _whole(n)) if n < 10**12 else left


def shuffle(first: list[Expr], second: list[Expr], runs: int, seed: int) -> tuple:
    """Shuffle the values of two groups, and see how often their means are as far apart as in real life."""
    a, b = ([evalf(v) for v in vs] for vs in (first, second))
    n, k = len(a) + len(b), len(a)
    if not a or not b:
        raise MathDomainError("Each group needs at least one value.")
    if n > MAX_LIST:
        raise MathLimitError(f"At most {MAX_LIST} values.")
    if not 100 <= runs <= MAX_RUNS:
        raise MathDomainError(f"The number of runs goes from 100 to {MAX_RUNS}.")
    everything = a + b
    total = sum(everything)
    seen = sum(a)
    middle = total * k / n
    slack = 1e-9 * max(1.0, max(map(abs, everything)) * n)
    ways = math.comb(n, k)
    exact = ways <= MAX_COUNTED

    def deals():
        if exact:
            for places in itertools.combinations(range(n), k):
                yield sum(everything[i] for i in places)
            return
        luck = stream(seed)
        for _ in range(runs):
            left, got = list(everything), 0.0
            for i in range(k):
                j = i + int(next(luck) * (n - i))
                left[i], left[j] = left[j], left[i]
                got += left[i]
            yield got

    more = fewer = both = 0
    for got in deals():
        more += got >= seen - slack
        fewer += got <= seen + slack
        both += abs(got - middle) >= abs(seen - middle) - slack
    count = ways if exact else runs
    mean = [div(add(*vs), num(len(vs))) for vs in (first, second)]
    gap = simplify(sub(*mean))
    todo = f"There are {count} ways to deal out the values to groups of {k} and {n - k}." if exact else f"Shuffle all the values, and deal them out to groups of {k} and {n - k}. Do that {count} times."
    steps = [("The difference of the two means.", _figure(evalf(gap))), (f"{todo} How often are the means at least that far apart?", _whole(both)),
             ("Divide by all of them.", _rounded(("div", _whole(both), _whole(count)), both / count))]
    _, _, note, table = _verdict(more / count, fewer / count, both / count, steps, "" if exact else "With another number at the end, you get other luck.")
    if both == 0:
        note = f"It never happened in {count} runs. Luck alone hardly explains this."
    return simplify(num(both, count)), steps, note, table


# --- tables of counts -----------------------------------------------------------

def _counted(vs: list[Expr]) -> list[int]:
    sizes = [evalf(v) for v in vs]
    if any(v < 0 or v != math.floor(v) for v in sizes):
        raise MathDomainError("What you counted must be whole numbers, not percentages.")
    if sum(sizes) > 10**9:
        raise MathLimitError("These numbers are too large.")
    return [int(v) for v in sizes]


def _chi_end(parts: list[float], df: int, steps: list, smallest: float, table: dict) -> tuple:
    size = math.fsum(parts)
    p = _chance(1 - nt.chi2_cdf(size, df))
    adding = ("add", *map(_figure, parts)) if len(parts) <= 8 else None
    note = "One of the expected numbers is below 5, so don't trust this too much." if smallest < 5 else ""
    return p, [*steps, ("For each field, take the distance, square it, and divide by the expected number. Add all of these.", _rounded(adding, size) if adding else _figure(size)),
               (f"How much of the chi-squared curve with {df} {'degree' if df == 1 else 'degrees'} of freedom is to the right of that?", _figure(p))], f"{_says(p)} {note}".strip(), table


def fits(seen: list[Expr], shares: list[Expr] | None) -> tuple:
    """Do these counts fit to the shares that somebody claims?"""
    counts = _counted(seen)
    k, total = len(counts), sum(counts)
    if not 2 <= k <= MAX_FIELDS:
        raise MathDomainError(f"This needs from 2 to {MAX_FIELDS} counts.")
    if total < 1:
        raise MathDomainError("Nothing was counted.")
    weights = [evalf(v) for v in shares] if shares is not None else [1.0] * k
    if len(weights) != k:
        raise MathDomainError(f"There are {k} counts, but {len(weights)} {'share' if len(weights) == 1 else 'shares'}.")
    if min(weights) <= 0:
        raise MathDomainError("Each share must be above 0.")
    all_ = math.fsum(weights)
    expected = [w * total / all_ for w in weights]
    parts = [(o - e) ** 2 / e for o, e in zip(counts, expected)]
    table = {"head": ["counted", "expected", "share of chi-squared"], "rows": [[str(o), decimal(e, 5), decimal(x, 5)] for o, e, x in zip(counts, expected, parts)]}
    steps = [("All together.", _whole(total)), ("What you'd expect of each kind.", _figure(expected[0]) if shares is None else ("seq", *map(_figure, expected[:12])))]
    return _chi_end(parts, k - 1, steps, min(expected), table)


def connected(rows: list[list[Expr]]) -> tuple:
    """Do the rows of a table have anything to do with its columns?"""
    counts = [_counted(row) for row in rows]
    down, across = len(counts), len(counts[0])
    if min(down, across) < 2 or down * across > MAX_FIELDS:
        raise MathDomainError("This needs a table with at least 2 rows and 2 columns.", hint="Row by row: chisqtable([[30, 20], [15, 35]]).")
    sums, below = [sum(r) for r in counts], [sum(c) for c in zip(*counts)]
    total = sum(sums)
    if min(*sums, *below) < 1:
        raise MathDomainError("A row or a column has only zeros. Leave it out.")
    expected = [[r * c / total for c in below] for r in sums]
    parts = [(o - e) ** 2 / e for os, es in zip(counts, expected) for o, e in zip(os, es)]
    df = (down - 1) * (across - 1)
    table = {"head": ["expected", *(f"column {i + 1}" for i in range(across))], "rows": [[f"row {i + 1}", *(decimal(e, 5) for e in es)] for i, es in enumerate(expected)]}
    steps = [("If the rows and columns have nothing to do with each other, you expect in each field: its row, times its column, divided by all. For the first field, that's", _rounded(("div", ("mul", _whole(sums[0]), _whole(below[0])), _whole(total)), expected[0][0])),
             ("The degrees of freedom: one less than the rows, times one less than the columns.", _is(("mul", _inside(_less(_whole(down), ("num", "1"))), _inside(_less(_whole(across), ("num", "1")))), _whole(df)))]
    return _chi_end(parts, df, steps, min(map(min, expected)), table)


def chi_value(p: Expr, df: Expr) -> tuple:
    """The value of the chi-squared curve with the area p to its left."""
    _numbers(p, df)
    return nt.chi2_inverse(evalf(p), evalf(df)), [], "", None


# --- how good is the test? ------------------------------------------------------

def _line(alpha: Expr) -> float:
    _numbers(alpha)
    size = evalf(alpha)
    if not 0 < size < 1:
        raise MathDomainError("The line for a false alarm is a number between 0 and 1.", hint="For 5%, type 0.05.")
    return size


def _line_step(alpha: float) -> tuple:
    z = nt.normal_inverse(1 - alpha / 2)
    return z, (f"With a line at {decimal(100 * alpha, 6)}%, a result counts if it's this many standard errors away.", _figure(z))


def power_of(gap: Expr, sd: Expr, n: int, alpha: Expr) -> tuple:
    """How likely a test finds a real difference of this size."""
    _above_zero(gap, "The difference you want to find must be above 0.")
    _spread(sd)
    _size(n)
    z, first = _line_step(_line(alpha))
    error, second = _error_of(sd, n)
    far = evalf(gap) / error
    out = _chance(nt.normal_cdf(far - z) + nt.normal_cdf(-far - z))
    return out, [second, first, ("How many standard errors is the real difference?", _rounded(("div", _tree(gap), _figure(error)), far)),
                 ("How much of a bell curve around it is beyond the line?", _figure(out))], f"So a test like this misses the difference with the chance {decimal(_chance(1 - out), 5)}.", None


def size_for(gap: Expr, sd: Expr, power_: Expr, alpha: Expr) -> tuple:
    """How many values you need to find a real difference of this size."""
    _above_zero(gap, "The difference you want to find must be above 0.")
    _spread(sd)
    z, first = _line_step(_line(alpha))
    _numbers(power_)
    sure = evalf(power_)
    if not 0.5 <= sure < 1:
        raise MathDomainError("How sure you want to be to find the difference is a number from 0.5 to 1.", hint="For 80%, type 0.8.")
    more = nt.normal_inverse(sure)
    size = ((z + more) * evalf(sd) / evalf(gap)) ** 2
    if size > 1e9:
        raise MathLimitError("That would take more than a billion.")
    out = max(1, math.ceil(size - 1e-9))
    return num(out), [first, (f"To get beyond it in {decimal(100 * sure, 6)}% of all cases, the real difference has to be this many standard errors further out.", _figure(more)),
                      ("How many values make the standard error small enough?", _rounded(("pow", _inside(("div", ("mul", _inside(("add", _figure(z), _figure(more))), _tree(sd)), _tree(gap))), ("num", "2")), size)),
                      ("Round up, so that it's enough.", _whole(out))], "This is for one group against a fixed number. To compare two groups, each of them needs twice as many.", None


__all__ = ["chi_value", "connected", "exact_hits", "fisher", "fits", "from_list", "from_sample", "known_spread", "one_share", "power_of", "shuffle", "size_for", "two_lists", "two_means", "two_shares"]
