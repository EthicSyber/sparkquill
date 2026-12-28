"""Counting: choices with repeats, wrong hats, groups, sums, brackets and coins, and formulas for numbers that build on each other.

Mirrors ``web/assets/js/core/math/counting.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
"""
from __future__ import annotations

import math
from fractions import Fraction as Q

from ..errors import MathDomainError, MathLimitError, MathShapeError, MathUnsolvedError
from . import matrix as mx
from .algebra import factor_poly, simplify
from .data import _is, _plus
from .expr import HALF, ONE, TWO, ZERO, Expr, add, div, evalf, is_zero, mul, neg, num, power, sub, sym, tree_of
from .syntax import to_text

MOST = 300
MAX_SHOWN = 12    # longer sums and tables aren't written out
MAX_LISTED = 42   # so many sums or rows of brackets are shown one by one
MAX_COINS = 20
MAX_BACK = 4      # a rule can look back so far


def _whole(k: int) -> tuple:
    return ("num", str(k))


def _comb(n: int, k: int) -> tuple:
    return ("call", "comb", _whole(n), _whole(k))


def _check(*ns: int, most: int = MOST) -> None:
    if min(ns) < 0:
        raise MathDomainError("Counting needs whole numbers from 0 up.")
    if max(ns) > most:
        raise MathLimitError("That number is too large.")


def _things(n: int, word: str = "thing") -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


# --- choices with repeats, and drawers ------------------------------------------

def multichoose(kinds: int, k: int) -> tuple:
    """Ways to take k things of several kinds, as often as you like."""
    _check(kinds, k)
    if not kinds:
        return num(0 if k else 1), [], "", None
    places = k + kinds - 1
    out = math.comb(places, k)
    steps = [(f"Draw {_things(k, 'star')} for what you take, and {_things(kinds - 1, 'bar')} between the kinds. That makes {_things(places, 'place')}.", None),
             ("Choose the places for the stars. The bars get the rest.", _is(_comb(places, k), _whole(out)))]
    return num(out), steps, "", None


def pigeonhole(things: int, holes: int) -> tuple:
    """How many things the fullest hole has at least."""
    _check(things, holes, most=10 ** 15)
    if not holes:
        raise MathDomainError("There has to be a hole.")
    out = -(-things // holes)
    if not things:
        return ZERO, [], "", None
    less = out - 1
    steps = [(f"If no hole had more than {less}, there would be room for only {less * holes}.", _is(("mul", _whole(holes), _whole(less)), _whole(less * holes))),
             (f"But there are {things}. So some hole has at least {out}.", None)]
    return num(out), steps, "It can be more. This is what you can be sure of.", None


# --- hats and boxes -------------------------------------------------------------

def _signed(values: list[int]) -> tuple:
    return _plus([_whole(v) if v >= 0 else ("neg", _whole(-v)) for v in values])


def derange(n: int) -> tuple:
    """In how many orders nobody gets their own thing."""
    _check(n)
    parts = [(-1) ** k * math.comb(n, k) * math.factorial(n - k) for k in range(n + 1)]
    out = sum(parts)
    if not 1 <= n <= MAX_SHOWN:
        return num(out), [], "", None
    steps = [(f"Start with all {n}! orders. Take away those where one person is right, put back those where two are right, and so on.", _is(_signed(parts), _whole(out)))]
    rows = [[str(k), str(math.comb(n, k)), str(math.factorial(n - k)), str(p)] for k, p in enumerate(parts)]
    return num(out), steps, f"That's {to_text(tree_of(num(Q(out, math.factorial(n)))))} of all {math.factorial(n)} orders.", {"head": ["right for sure", "ways to choose them", "orders of the rest", "with its sign"], "rows": rows}


def _groups(n: int) -> list[list[int]]:
    """The rows 0 to n of the numbers of groupings: row m, place k is for m things in k groups."""
    rows = [[1]]
    for m in range(1, n + 1):
        before = [*rows[-1], 0]
        rows.append([0, *(k * before[k] + before[k - 1] for k in range(1, m + 1))])
    return rows


def _triangle(rows: list[list[int]]) -> dict | None:
    if not 2 <= len(rows) <= MAX_SHOWN + 1:
        return None
    return {"head": ["things", *(str(k) for k in range(1, len(rows)))], "rows": [[str(m), *(str(v) for v in rows[m][1:]), *([""] * (len(rows) - 1 - m))] for m in range(1, len(rows))]}


def stirling(n: int, k: int) -> tuple:
    """Ways to split n different things into k groups."""
    _check(n, k)
    rows = _groups(n)
    out = rows[n][k] if k <= n else 0
    if not 1 < k < n:
        return num(out), [], "", None
    joins, alone = rows[n - 1][k], rows[n - 1][k - 1]
    steps = [(f"Take the last thing out, and split the other {n - 1}. If they make {k} groups, the last thing joins one of them.", _is(("mul", _whole(k), _whole(joins)), _whole(k * joins))),
             (f"If they make {_things(k - 1, 'group')}, the last thing is a group of its own.", _whole(alone)),
             ("Add both.", _is(_plus([_whole(k * joins), _whole(alone)]), _whole(out)))]
    return num(out), steps, "Neither the order of the groups nor the order inside of them counts.", _triangle(rows)


def bell(n: int) -> tuple:
    """Ways to split n different things into groups, however many."""
    _check(n)
    rows = _groups(n)
    out = sum(rows[n])
    steps = [("Add the ways for 1 group, 2 groups and so on.", _is(_plus([_whole(v) for v in rows[n][1:]]), _whole(out)))] if 1 < n <= MAX_SHOWN else []
    return num(out), steps, "", _triangle(rows)


def surjections(n: int, k: int) -> tuple:
    """Functions from n members to k goals that miss no goal."""
    _check(n, k)
    parts = [(-1) ** j * math.comb(k, j) * (k - j) ** n for j in range(k + 1)]
    out = sum(parts)
    if k > n:
        return ZERO, [], f"{_things(n, 'arrow')} can't reach {_things(k, 'goal')}.", None
    if not 1 < k <= MAX_SHOWN or n > 30:
        return num(out), [], "", None
    shown = [("mul", *([_whole(math.comb(k, j))] if j else []), ("pow", _whole(k - j), _whole(n))) if j else ("pow", _whole(k), _whole(n)) for j in range(k)]
    signed = _plus([("neg", t) if j % 2 else t for j, t in enumerate(shown)])
    steps = [("Start with all functions. Take away those that miss one goal, put back those that miss two, and so on.", signed), ("Work it out.", _is(_signed(parts[:-1]), _whole(out)))]
    return num(out), steps, "", None


# --- sums, brackets and coins ---------------------------------------------------

def _sums(n: int, most: int, count: int | None) -> list[list[int]]:
    """Every way to write n as a sum of parts up to ``most``, the largest part first."""
    if not n:
        return [[]] if not count else []
    if count == 0:
        return []
    return [[first, *rest] for first in range(min(n, most), 0, -1) for rest in _sums(n - first, first, None if count is None else count - 1)]


def partitions(n: int, k: int | None = None) -> tuple:
    """Ways to write n as a sum of whole numbers from 1 up, where the order doesn't count."""
    _check(n, k or 0)
    if k is None:
        ways = [1] + [0] * n
        for part in range(1, n + 1):
            for total in range(part, n + 1):
                ways[total] += ways[total - part]
        out = ways[n]
    else:
        table = [[0] * (k + 1) for _ in range(n + 1)]
        table[0][0] = 1
        for total in range(1, n + 1):
            for parts in range(1, min(k, total) + 1):
                table[total][parts] = table[total - 1][parts - 1] + table[total - parts][parts]
        out = table[n][k]
    if not n or not 1 <= out <= MAX_LISTED:
        return num(out), [], "", None
    return num(out), [], "The order of the parts doesn't count.", {"head": ["sum"], "rows": [[" + ".join(map(str, s))] for s in _sums(n, n, k)]}


def _brackets(n: int) -> list[str]:
    if not n:
        return [""]
    return [f"({inside}){after}" for k in range(n - 1, -1, -1) for inside in _brackets(k) for after in _brackets(n - 1 - k)]


def catalan(n: int) -> tuple:
    """Ways to write n pairs of brackets that match."""
    _check(n)
    everything = math.comb(2 * n, n)
    out = everything // (n + 1)
    if not n:
        return ONE, [], "", None
    steps = [(f"Put {n} opening brackets on {2 * n} places, in any way.", _is(_comb(2 * n, n), _whole(everything))),
             (f"Only one in {n + 1} of these rows never closes a bracket that isn't open.", _is(("div", _whole(everything), _whole(n + 1)), _whole(out)))]
    return num(out), steps, "", {"head": ["row"], "rows": [[row] for row in _brackets(n)]} if out <= MAX_LISTED else None


def change(amount: int, coins: list[int]) -> tuple:
    """Ways to pay an amount with these coins, each as often as you like."""
    _check(amount, most=20_000)
    coins = sorted(set(coins))
    if not coins or coins[0] < 1:
        raise MathDomainError("A coin is worth a whole number from 1 up.", hint="Write change(10, {1, 2, 5}).")
    if len(coins) > MAX_COINS:
        raise MathLimitError(f"That is more than {MAX_COINS} coins.")
    ways = [1] + [0] * amount
    rows = []
    for coin in coins:
        for total in range(coin, amount + 1):
            ways[total] += ways[total - coin]
        rows.append([str(coin) if coin == coins[0] else f"and {coin}", *map(str, ways)])
    steps = [("Add one coin after the other. Each amount can be paid as before, or with one more of the new coin, and then the rest is an amount to its left.", None)]
    short = amount <= MAX_SHOWN
    return num(ways[amount]), steps if short else [], "", {"head": ["coins", *map(str, range(amount + 1))], "rows": rows} if short else None


# --- numbers that build on each other --------------------------------------------

def _given(rule: list[Expr], starts: list[Expr], extra: Expr | None) -> tuple[list[Q], list[Q], Q]:
    if len(rule) != len(starts):
        raise MathShapeError("The rule and the start need the same length.", hint="For a(n) = a(n-1) + a(n-2) with 0 and 1 at the start, write recur([1, 1], [0, 1]).")
    if len(rule) > MAX_BACK:
        raise MathLimitError(f"The rule can look back {MAX_BACK} numbers at most.")
    values = [*rule, *starts, ZERO if extra is None else extra]
    if any(v.kind != "n" for v in values):
        raise MathDomainError("This needs whole numbers or fractions.")
    qs = [v.args[0] for v in values]
    return qs[:len(rule)], qs[len(rule):-1], qs[-1]


def _follow(rule: list[Q], starts: list[Q], extra: Q, last: int) -> list[Q]:
    out = list(starts)
    while len(out) <= last:
        out.append(sum((c * out[-1 - i] for i, c in enumerate(rule)), extra))
    return out[:last + 1]


def _shown_rule(rule: list[Q], extra: Q, values: list) -> tuple:
    """The rule with the numbers before, as in 3*7 - 2*4."""
    terms = [tree_of(num(v)) if c == 1 else ("neg", tree_of(num(v))) if c == -1 else ("neg", ("mul", tree_of(num(-c)), tree_of(num(v)))) if c < 0 else ("mul", tree_of(num(c)), tree_of(num(v)))
             for c, v in zip(rule, values) if c]
    if extra:
        terms.append(tree_of(num(extra)) if extra > 0 else ("neg", tree_of(num(-extra))))
    return _plus(terms or [tree_of(ZERO)])


def unroll(rule: list[Expr], starts: list[Expr], last: int, extra: Expr | None = None) -> tuple:
    """The numbers from place 0 to ``last`` when each one is made from the ones before."""
    rule, starts, extra = _given(rule, starts, extra)
    _check(last)
    out = _follow(rule, starts, extra, last)
    k = len(rule)
    steps = [(f"The number at place {i}:", _is(_shown_rule(rule, extra, out[i - k:i][::-1]), tree_of(num(out[i])))) for i in range(k, min(last, k + 2) + 1)]
    return [num(v) for v in out], steps, "The first number is at place 0.", None


def _roots(rule: list[Q]) -> list[tuple[Expr, int]]:
    """The real roots of x^k = c1 x^(k-1) + ... + ck with how often they come, the largest first."""
    out = []
    for f, many in factor_poly([-c for c in reversed(rule)] + [Q(1)])[1]:
        if len(f) == 2:
            out.append((num(-f[0] / f[1]), many))
            continue
        c, b, a = (num(v) for v in f) if len(f) == 3 else (ONE, ZERO, ONE)
        under = sub(mul(b, b), mul(num(4), a, c))
        if under.args[0] < 0:
            raise MathUnsolvedError("This rule has no formula with real numbers that SparkQuill can write.", hint="unroll shows the numbers themselves.")
        root = power(under, HALF)
        out += [(simplify(div(add(neg(b), r), mul(TWO, a))), many) for r in (root, neg(root))]
    return sorted(out, key=lambda r: -evalf(r[0]))


def recur(rule: list[Expr], starts: list[Expr], extra: Expr | None = None) -> tuple:
    """A formula for the number at place n when each one is made from the ones before."""
    rule, starts, extra = _given(rule, starts, extra)
    if not rule[-1]:
        raise MathDomainError("The last number of the rule can't be 0.", hint="Leave it out, and one number at the start, too.")
    x, n = sym("x"), sym("n")
    k = len(rule)
    left = add(power(x, num(k)), *(neg(mul(num(c), power(x, num(k - 1 - i)))) for i, c in enumerate(rule)))
    roots = _roots(rule)
    steps = [("Try a power: put x^n in the place of the number at n. After you divide by the smallest power, this is left.", _is(tree_of(left), ("num", "0"))),
             ("Solve it.", ("seq", *(_is(("sym", "x"), tree_of(r)) for r, _ in roots)))]
    if any(many > 1 for _, many in roots):
        steps.append(("A root that comes twice also gives n times its power.", None))
    if extra:
        steps.append(("The same number is added every time. That works like one more root, 1.", None))
        at = next((i for i, (r, _) in enumerate(roots) if r == ONE), None)
        if at is None:
            roots = sorted([*roots, (ONE, 1)], key=lambda r: -evalf(r[0]))
        else:
            roots[at] = (ONE, roots[at][1] + 1)
            steps.append(("But 1 is a root already, so it comes once more, with one more n in front.", None))
    kinds = [(r, j) for r, many in roots for j in range(many)]
    names = [sym(c) for c in "ABCDE"[:len(kinds)]]
    form = [mul(name, power(n, num(j)) if j else ONE, power(r, n)) for name, (r, j) in zip(names, kinds)]
    steps.append(("So the formula has this form.", _plus([tree_of(f) for f in form])))
    values = _follow(rule, starts, extra, len(kinds) - 1)
    rows = [[mul(num(0 ** j if not i else i ** j), power(r, num(i)) if i else ONE) for r, j in kinds] + [num(v)] for i, v in enumerate(values)]
    done = mx.rref([[mx.tidy(e) for e in row] for row in rows])[0]
    found = [simplify(row[-1]) for row in done]
    asked = [_is(tree_of(add(*(mul(c, name) for c, name in zip(row, names)))), tree_of(row[-1])) for row in rows]
    steps.append((f"Use the {'first number' if len(kinds) == 1 else f'first {len(kinds)} numbers'} to find the letters.", ("seq", *asked)))
    steps.append(("This is the solution.", ("seq", *(_is(tree_of(name), tree_of(v)) for name, v in zip(names, found)))))
    out = add(*(mul(v, power(n, num(j)) if j else ONE, power(r, n)) for v, (r, j) in zip(found, kinds) if not is_zero(v)))
    first = _follow(rule, starts, extra, 7)
    return out, steps, "n counts from 0.", {"head": ["n", *map(str, range(8))], "rows": [["number", *(to_text(tree_of(num(v))) for v in first)]]}
