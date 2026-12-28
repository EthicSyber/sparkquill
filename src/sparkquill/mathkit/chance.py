"""Chance: joining probabilities, turning them around, counting, what to expect, and trying things out.

Mirrors ``web/assets/js/core/math/chance.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
"""
from __future__ import annotations

import math

from ..errors import MathDomainError, MathLimitError, MathShapeError
from . import numbers as nt
from .algebra import number_tree, simplify
from .data import _is, _plus, _short, _tree
from .expr import HALF, ONE, TWO, ZERO, Expr, add, decimal, div, evalf, is_num, is_zero, letters, mul, num, power, same_value, sub, tree_of
from .syntax import to_text

MAX_DICE = 12
MAX_SUMS = 60
MAX_TRIES = 100_000
MAX_WRITTEN = 12  # longer products aren't written out


def _ends(v: Expr) -> bool:
    """Whether a fraction ends as a decimal, and people would write it that way: 3/10, but not 1/2."""
    if not is_num(v):
        return False
    below = v.args[0].denominator
    rest = below
    for p in (2, 5):
        while rest % p == 0:
            rest //= p
    return rest == 1 and below >= 10


def _writer(*vs: Expr):
    """Chances given as decimals stay decimals, and the ones given as fractions stay fractions."""
    return _tree if any(map(_ends, vs)) else tree_of


def _cell(w):
    """How a table shows a chance: as people typed it where that is short, and rounded where it isn't."""
    return lambda v: to_text(w(v)) if is_num(v) and len(to_text(w(v))) <= 7 else _short(v)


def _less(a, b):
    return ("add", a, ("neg", b))


def _chances(vs: list[Expr]) -> None:
    for v in vs:
        if letters(v) or not 0 <= evalf(v) <= 1:
            raise MathDomainError("A probability must be from 0 to 1.")


def _above(a: Expr, b: Expr) -> bool:
    return not same_value(a, b) and evalf(a) > evalf(b)


def either(a: Expr, b: Expr, both: Expr) -> tuple:
    """The chance that at least one of two things happens."""
    _chances([a, b, both])
    if _above(both, a) or _above(both, b):
        raise MathDomainError("Both can't be more likely than one of them.", hint="The last number is the chance that both happen: either(1/2, 1/3, 1/6).")
    out = simplify(sub(add(a, b), both))
    if _above(out, ONE):
        raise MathDomainError("These three chances don't fit together: one of the two would be more than certain.")
    w = _writer(a, b, both)
    if is_zero(both):
        return out, [("They can't both happen, so add the chances.", _is(("add", w(a), w(b)), w(out)))], "", None
    total = simplify(add(a, b))
    return out, [("Add the two chances. What belongs to both gets counted twice.", _is(("add", w(a), w(b)), w(total))), ("Take away once what was counted twice.", _is(_less(w(total), w(both)), w(out)))], "", None


def given(both: Expr, known: Expr) -> tuple:
    """The chance of A, if you already know that B happened."""
    _chances([both, known])
    if is_zero(known):
        raise MathDomainError("What never happens can't be known to have happened.", hint="The second number is the chance of what you know: given(1/6, 1/2).")
    if _above(both, known):
        raise MathDomainError("Both can't be more likely than one of them.", hint="The first number is the chance that both happen: given(1/6, 1/2).")
    w = _writer(both, known)
    out = simplify(div(both, known))
    return out, [("Only the cases where you know that it happened are left. Divide the chance of both by the chance of what you know.", _is(("div", w(both), w(known)), w(out)))], "", None


def bayes(prior: Expr, hit: Expr, alarm: Expr) -> tuple:
    """How likely something is after a sign for it: the chance before, the chance of the sign if it's true, and if it isn't."""
    _chances([prior, hit, alarm])
    w = _writer(prior, hit, alarm)
    rest = simplify(sub(ONE, prior))
    true, false = simplify(mul(prior, hit)), simplify(mul(rest, alarm))
    seen = simplify(add(true, false))
    if is_zero(seen):
        raise MathDomainError("This sign never shows up, so it can't tell you anything.")
    out = simplify(div(true, seen))
    quiet = [simplify(sub(prior, true)), simplify(sub(rest, false))]
    show = [[true, quiet[0], prior], [false, quiet[1], rest], [seen, simplify(sub(ONE, seen)), ONE]]
    table = {"head": ["", "sign", "no sign", "together"], "rows": [[name, *map(_cell(w), row)] for name, row in zip(("it's true", "it isn't true", "together"), show)]}
    steps = [("It's true, and the sign shows up.", _is(("mul", w(prior), w(hit)), w(true))), ("It isn't true, and the sign shows up anyway.", _is(("mul", w(rest), w(alarm)), w(false))),
             ("Add both ways to see the sign.", _is(("add", w(true), w(false)), w(seen))), ("Which share of that is the first way?", _is(("div", w(true), w(seen)), w(out)))]
    return out, steps, "", table


def at_least_one(p: Expr, n: int) -> tuple:
    """The chance that something happens at least once in some tries that don't influence each other."""
    _chances([p])
    if n < 1:
        raise MathDomainError("There must be at least one try.")
    if n > 1000:
        raise MathLimitError("That number is too large.")
    w = _writer(p)
    no = simplify(sub(ONE, p))
    never = simplify(power(no, num(n)))
    out = simplify(sub(ONE, never))
    return out, [("The chance that it doesn't happen in one try.", _is(_less(("num", "1"), w(p)), w(no))), (f"It never happens in {n} {'try' if n == 1 else 'tries'}.", _is(("pow", w(no), ("num", str(n))), w(never))),
                 ("Everything else is at least once.", _is(_less(("num", "1"), w(never)), w(out)))], "", None


# --- counting -------------------------------------------------------------------

def _falling(n: int, k: int):
    return _times_all([n - i for i in range(k)])


def _times_all(ns: list[int]):
    return ("num", str(ns[0])) if len(ns) == 1 else ("mul", *(("num", str(n)) for n in ns))


def arrangements(n: int, k: int) -> tuple:
    out = nt.permutations(n, k)
    if not 1 <= k <= min(n, MAX_WRITTEN):
        return num(out), [], "", None
    return num(out), [(f"There are {n} ways for the first place, and one less for each place after it.", _is(_falling(n, k), ("num", str(out))))], "", None


def choices(n: int, k: int) -> tuple:
    out = nt.combinations(n, k)
    if not 1 <= k <= n:
        return num(out), [], "", None
    j = min(k, n - k)
    if not 1 <= j <= MAX_WRITTEN:
        return num(out), [], "", None
    top, below = nt.permutations(n, j), math.factorial(j)
    steps = [(f"Choosing {k} is the same as leaving out {j}, so count that.", None)] if j < k else []
    steps.append((f"Put {j} of the {n} in order." if j > 1 else f"There are {n} ways to choose one.", _is(_falling(n, j), ("num", str(top)))))
    if j > 1:
        steps += [(f"Each choice of {j} was counted once for every order.", _is(_times_all(list(range(j, 0, -1))), ("num", str(below)))), ("Divide.", _is(("div", ("num", str(top)), ("num", str(below))), ("num", str(out))))]
    return num(out), steps, "", None


def groups(sizes: list[int]) -> tuple:
    """In how many orders a row can stand when some of the things look the same."""
    if any(k < 0 for k in sizes) or not any(sizes):
        raise MathDomainError("Counting needs whole numbers from 0 up.", hint="MISSISSIPPI has four i, four s, two p and one m: rearrange(4, 4, 2, 1).")
    n = sum(sizes)
    if n > 1000:
        raise MathLimitError("That number is too large.")
    out = math.factorial(n)
    for k in sizes:
        out //= math.factorial(k)
    below = [("call", "factorial", ("num", str(k))) for k in sizes if k > 1]
    steps = [(f"Things in all: {n}. If all of them looked different, there would be {n}! orders.", ("call", "factorial", ("num", str(n))))]
    if below:
        steps.append(("Things that look the same can trade places without a change. Divide by the orders of each kind.", _is(("div", ("call", "factorial", ("num", str(n))), below[0] if len(below) == 1 else ("mul", *below)), ("num", str(out)))))
    return num(out), steps, "", None


def draw(good: int, everything: int, draws: int, hits: int) -> tuple:
    """The chance of so many good ones when you draw without putting back."""
    if min(good, everything, draws, hits) < 0 or good > everything or draws > everything:
        raise MathDomainError("These numbers don't fit together.", hint="Two aces in five cards out of 52, with 4 aces in it: draws(4, 52, 5, 2).")
    if everything > 1000:
        raise MathLimitError("That number is too large.")
    if hits > good or hits > draws or draws - hits > everything - good:
        return ZERO, [], "That can't happen.", None
    a, b, c = nt.combinations(good, hits), nt.combinations(everything - good, draws - hits), nt.combinations(everything, draws)
    out = simplify(num(a * b, c))
    pick = lambda n, k: ("call", "comb", ("num", str(n)), ("num", str(k)))  # noqa: E731
    return out, [(f"Ways to get {hits} of the {good} good ones.", ("rel", "=", pick(good, hits), ("num", str(a)))),
                 (f"Ways to get the other {draws - hits} from the {everything - good} that are left.", ("rel", "=", pick(everything - good, draws - hits), ("num", str(b)))),
                 (f"All ways to draw {draws} of {everything}.", ("rel", "=", pick(everything, draws), ("num", str(c)))),
                 ("Multiply the first two, and divide by the last.", _is(("div", ("mul", ("num", str(a)), ("num", str(b))), ("num", str(c))), tree_of(out)))], "", None


def birthday(people: int, days: int) -> tuple:
    """The chance that at least two of them share a day. A rounded number, because the exact one is hundreds of digits long."""
    if people < 1 or days < 1:
        raise MathDomainError("This needs at least one person and one day.")
    if people > 5000 or days > 1_000_000:
        raise MathLimitError("That number is too large.")
    none = 1.0
    for k in range(people):
        none *= max(0, days - k) / days
    pairs = people * (people - 1) // 2
    steps = [("Look at the days one after the other. The first is free, and each one after that has to miss all the days before.", None),
             ("The chance that all the days are different.", number_tree(decimal(none, 10)))]
    if people > 1:
        steps.append(("Everything else is at least one match.", _less(("num", "1"), number_tree(decimal(none, 10)))))
    return 1 - none, steps, f"There {'is 1 pair' if pairs == 1 else f'are {pairs} pairs'}, and each of them could match.", None


# --- what to expect -------------------------------------------------------------

def _spread_out(vs: list[Expr], ps: list[Expr]) -> None:
    _chances(ps)
    total = simplify(add(*ps))
    if not same_value(total, ONE):
        raise MathShapeError(f"The chances must add up to 1, and these make {_short(total).replace('≈ ', 'about ')}.", hint="An example: expected([0, 10], [3/4, 1/4]).")


def _mean(vs: list[Expr], ps: list[Expr]) -> Expr:
    return simplify(add(*(mul(v, p) for v, p in zip(vs, ps))))


def expected(vs: list[Expr], ps: list[Expr]) -> tuple:
    _spread_out(vs, ps)
    w, out = _writer(*ps, *vs), _mean(vs, ps)
    adding = _is(_plus([("mul", w(v), w(p)) for v, p in zip(vs, ps)]), w(out)) if len(vs) <= MAX_WRITTEN else w(out)
    return out, [("Multiply each value by its chance, and add.", adding)], "This is the average over many tries, and not what you get in a single one.", None


def expected_spread(vs: list[Expr], ps: list[Expr], is_root: bool) -> tuple:
    """How far off you should expect to be: the variance of something random, or its root."""
    _spread_out(vs, ps)
    w, m = _writer(*ps, *vs), _mean(vs, ps)
    away = [simplify(sub(v, m)) for v in vs]
    parts = [simplify(mul(power(d, TWO), p)) for d, p in zip(away, ps)]
    v = simplify(add(*parts))
    out = simplify(power(v, HALF)) if is_root else v
    table = None
    if len(vs) <= 2 * MAX_WRITTEN and not letters(v):
        table = {"head": ["value", "chance", "away from the mean", "squared", "squared · chance"], "rows": [[*map(_cell(w), (x, p, d, simplify(power(d, TWO)), q))] for x, p, d, q in zip(vs, ps, away, parts)]}
    steps = [("Find the expected value.", w(m)), ("Take the distance of each value from it, square it, multiply by the chance, and add.", w(v))]
    if is_root:
        steps.append(("Take the square root.", tree_of(out)))
    return out, steps, "", table


def dice(count: int, sides: int) -> tuple:
    """Every sum of some dice, and in how many ways it comes."""
    if count < 1 or sides < 2:
        raise MathDomainError("This needs at least one die, with two sides or more.")
    if count > MAX_DICE or count * (sides - 1) >= MAX_SUMS:
        raise MathLimitError("These are too many sums for one table.", hint=f"Up to {MAX_SUMS} different sums fit, with at most {MAX_DICE} dice.")
    ways = {0: 1}
    for _ in range(count):
        after: dict[int, int] = {}
        for total, n in ways.items():
            for face in range(1, sides + 1):
                after[total + face] = after.get(total + face, 0) + n
        ways = after
    whole = sides ** count
    rows = [[str(total), str(n), str(simplify(num(n, whole))), decimal(evalf(simplify(num(100 * n, whole))), 4) + "%"] for total, n in sorted(ways.items())]
    note = f"There are {sides} equally likely results." if count == 1 else f"There are {whole} equally likely results, and the table shows how many of them give each sum."
    return num(whole), [], note, {"head": ["sum" if count > 1 else "result", "ways", "chance", "in percent"], "rows": rows}


# --- trying it out --------------------------------------------------------------

def stream(seed: int):
    """mulberry32, the generator of ``web/assets/js/core/random.js``: the same luck in Python and in the browser."""
    a = seed & 0xFFFFFFFF
    while True:
        a = (a + 0x6D2B79F5) & 0xFFFFFFFF
        t = ((a ^ (a >> 15)) * (a | 1)) & 0xFFFFFFFF
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & 0xFFFFFFFF)) & 0xFFFFFFFF
        yield ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296


def tries(p: Expr, n: int, seed: int) -> tuple:
    """Something with this chance, tried again and again."""
    _chances([p])
    if n < 1:
        raise MathDomainError("There must be at least one try.")
    if n > MAX_TRIES:
        raise MathLimitError(f"At most {MAX_TRIES} tries.")
    luck, chance, hits, rows = stream(seed), evalf(p), 0, []
    marks = sorted({10**k for k in range(1, 6) if 10**k < n} | {n})
    for k in range(1, n + 1):
        hits += next(luck) < chance
        if k == marks[len(rows)]:
            rows.append([str(k), str(hits), decimal(100 * hits / k, 4) + "%", decimal(100 * (hits / k - chance), 3) + "%"])
    return num(hits), [], "With another number at the end, you get other luck: tries(1/6, 1000, 2). The more tries, the closer the share gets to the chance.", \
        {"head": ["tries", "hits", "share", "off by"], "rows": rows}


__all__ = ["arrangements", "at_least_one", "bayes", "birthday", "choices", "dice", "draw", "either", "expected", "expected_spread", "given", "groups", "stream", "tries"]
