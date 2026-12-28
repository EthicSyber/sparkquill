"""Lists of numbers: averages, spread, quarters, tables of how often, and values that stand far apart.

Mirrors ``web/assets/js/core/math/data.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
A list has been checked before it gets here: it isn't empty, and there are only letters in it where a function can take them.
"""
from __future__ import annotations

from ..errors import MathDomainError, MathLimitError, MathShapeError
from .algebra import number_tree, simplify
from .expr import HALF, ONE, TWO, Expr, add, decimal, div, evalf, fn, is_num, is_zero, letters, mul, neg, num, power, same_value, sub, tree_of
from .syntax import to_text

MAX_GROUPS = 60
MAX_SHOWN = 12  # a list longer than this isn't written out in a sum
FAR = num(3, 2)  # how many box lengths away a value stands apart


def _tree(v: Expr):
    """A number as people write it in a list: 2.5, and not 5/2. Fractions that never end stay fractions."""
    if is_num(v):
        below = v.args[0].denominator
        for p in (2, 5):
            while below % p == 0:
                below //= p
        if below == 1 and v.args[0].denominator <= 10**6 and abs(v.args[0]) < 10**9:
            return number_tree(decimal(evalf(v), 15))
    return tree_of(v)


def _say(v: Expr) -> str:
    return to_text(_tree(v))


def _short(v: Expr) -> str:
    """For a table: exact where that is short, and rounded to five figures where it isn't."""
    t, text = _tree(v), _say(v)
    is_plain = (t[1] if t[0] == "neg" else t)[0] == "num"
    return text if letters(v) or is_plain and len(text) <= 9 else "≈ " + decimal(evalf(v), 5)


def _list(vs: list[Expr]):
    return ("group", "[", "]", *map(_tree, vs))


def _is(left, right):
    return left if left == right else ("rel", "=", left, right)


def _plus(trees: list):
    return trees[0] if len(trees) == 1 else ("add", *trees)


def _order(vs: list[Expr]) -> list[Expr]:
    return sorted(vs, key=evalf)


def _times(n: int) -> str:
    return "once" if n == 1 else "twice" if n == 2 else f"{n} times"


def _all(n: int) -> str:
    return "both values" if n == 2 else f"all {n} values"


def _th(n: int) -> str:
    return f"{n}{'th' if n % 100 in (11, 12, 13) else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


# --- averages -------------------------------------------------------------------

def _average(vs: list[Expr]) -> Expr:
    return simplify(div(add(*vs), num(len(vs))))


def mean(vs: list[Expr]) -> tuple:
    total, m = simplify(add(*vs)), _average(vs)
    n = len(vs)
    if n == 1:
        return m, [], "", None
    adding = _is(_plus([_tree(v) for v in vs]), _tree(total)) if n <= MAX_SHOWN else _tree(total)
    return m, [(f"Add {_all(n)}.", adding), (f"Share the total equally: divide by {n}.", _is(("div", _tree(total), ("num", str(n))), _tree(m)))], "", None


def _middle(vs: list[Expr]) -> Expr:
    n = len(vs)
    return vs[n // 2] if n % 2 else simplify(div(add(vs[n // 2 - 1], vs[n // 2]), TWO))


def _middle_step(vs: list[Expr], what: str) -> tuple:
    """How the middle of a list in order is found."""
    n = len(vs)
    if n % 2:
        return (f"{what} has {n} {'value' if n == 1 else 'values'}, so the {_th(n // 2 + 1)} one is in the middle.", _tree(vs[n // 2]))
    a, b = vs[n // 2 - 1], vs[n // 2]
    return (f"{what} has {n} values, so the middle is halfway between the {_th(n // 2)} and the {_th(n // 2 + 1)} one.", _is(("div", ("add", _tree(a), _tree(b)), ("num", "2")), _tree(_middle(vs))))


def median(vs: list[Expr]) -> tuple:
    vs = _order(vs)
    if len(vs) == 1:
        return vs[0], [], "", None
    return _middle(vs), [("Put the values in order.", _list(vs)), _middle_step(vs, "The list")], "", None


def _counts(vs: list[Expr]) -> list[tuple[Expr, int]]:
    """Every value once, in order, with how often it comes."""
    out: list[list] = []
    for v in _order(vs):
        if out and same_value(out[-1][0], v):
            out[-1][1] += 1
        else:
            out.append([v, 1])
    return [(v, n) for v, n in out]


def _percent(part: int, whole: int) -> str:
    return _short(num(100 * part, whole)) + "%"


def most_often(vs: list[Expr]) -> tuple:
    found = _counts(vs)
    most = max(n for _, n in found)
    if most == 1 and len(vs) > 1:
        return None, [], "Every value comes once, so there is no mode.", None
    best = [v for v, n in found if n == most]
    note = "" if len(vs) == 1 else f"{'It comes' if len(best) == 1 else 'Each of them comes'} {_times(most)}."
    return best, [], note, None


def frequencies(vs: list[Expr]) -> tuple:
    found, so_far, rows = _counts(vs), 0, []
    if len(found) > MAX_GROUPS:
        raise MathLimitError(f"That is more than {MAX_GROUPS} different values.", hint="Put them into groups: bins([3, 8, 12, 17], 5).")
    for v, n in found:
        so_far += n
        rows.append([_short(v), str(n), _percent(n, len(vs)), str(so_far)])
    note = f"There are {len(vs)} values" + (f", and {len(found)} of them are different." if len(found) < len(vs) else ", all different.")
    return num(len(vs)), [], note, {"head": ["value", "how often", "share", "up to here"], "rows": rows}


def _floor(v: Expr) -> int:
    """The whole number at or below a number, with exact fractions where possible."""
    if is_num(v):
        return v.args[0].numerator // v.args[0].denominator
    near = round(evalf(v))
    return near if same_value(v, num(near)) else int(evalf(v) // 1)


def bins(vs: list[Expr], width: Expr) -> tuple:
    if letters(width) or evalf(width) <= 0:
        raise MathDomainError("The width of a group must be above 0.", hint="An example: bins([3, 8, 12, 17], 5).")
    places = [_floor(div(v, width)) for v in vs]
    low, high = min(places), max(places)
    if high - low >= MAX_GROUPS:
        raise MathLimitError(f"That makes more than {MAX_GROUPS} groups.", hint="Choose a larger width.")
    rows = [[f"{_say(simplify(mul(num(k), width)))} to under {_say(simplify(mul(num(k + 1), width)))}", str(places.count(k)), _percent(places.count(k), len(vs))] for k in range(low, high + 1)]
    return num(len(vs)), [], "A value on a border belongs to the group above it.", {"head": ["group", "how many", "share"], "rows": rows}


def weighted(vs: list[Expr], ws: list[Expr]) -> tuple:
    if any(letters(w) or evalf(w) < 0 for w in ws) or all(is_zero(w) for w in ws):
        raise MathDomainError("A weight can't be negative, and at least one must be above 0.", hint="An example: wmean([90, 80], [3, 1]) counts the 90 three times.")
    total, weight = simplify(add(*(mul(v, w) for v, w in zip(vs, ws)))), simplify(add(*ws))
    m = simplify(div(total, weight))
    products = _is(_plus([("mul", _tree(v), _tree(w)) for v, w in zip(vs, ws)]), _tree(total)) if len(vs) <= MAX_SHOWN else _tree(total)
    adding = _is(_plus([_tree(w) for w in ws]), _tree(weight)) if len(vs) <= MAX_SHOWN else _tree(weight)
    return m, [("Multiply each value by its weight, and add.", products), ("Add the weights.", adding), ("Divide the first total by the second.", _is(("div", _tree(total), _tree(weight)), _tree(m)))], "", None


def _above_zero(vs: list[Expr], what: str) -> None:
    if any(letters(v) or evalf(v) <= 0 for v in vs):
        raise MathDomainError(f"{what} needs numbers above 0.")


def geometric(vs: list[Expr]) -> tuple:
    _above_zero(vs, "The geometric mean")
    n, total = len(vs), simplify(mul(*vs))
    m = simplify(power(total, num(1, n)))
    if n == 1:
        return m, [], "", None
    product = _is(("mul", *map(_tree, vs)), _tree(total)) if n <= MAX_SHOWN else _tree(total)
    return m, [(f"Multiply {_all(n)}.", product), ("Take the square root." if n == 2 else f"Take the {_th(n)} root.", tree_of(m))], "This is the average for things that multiply, such as growth from year to year.", None


def harmonic(vs: list[Expr]) -> tuple:
    _above_zero(vs, "The harmonic mean")
    n, total = len(vs), simplify(add(*(div(ONE, v) for v in vs)))
    m = simplify(div(num(n), total))
    if n == 1:
        return m, [], "", None
    adding = _is(_plus([("div", ("num", "1"), _tree(v)) for v in vs]), tree_of(total)) if n <= MAX_SHOWN else tree_of(total)
    return m, [("Add one over each value.", adding), (f"Divide {n} by that.", _is(("div", ("num", str(n)), tree_of(total)), _tree(m)))], "This is the average speed over stretches of the same length.", None


# --- spread ---------------------------------------------------------------------

def reach(vs: list[Expr]) -> tuple:
    vs = _order(vs)
    out = simplify(sub(vs[-1], vs[0]))
    return out, [("The highest value minus the lowest.", _is(("add", _tree(vs[-1]), _tree(neg(vs[0]))), _tree(out)))] if len(vs) > 1 else [], "", None


def _five(vs: list[Expr]) -> list[Expr]:
    """The five-number summary of a list in order. With an odd count, the median belongs to neither half."""
    half = len(vs) // 2
    return [vs[0], _middle(vs[:half]), _middle(vs), _middle(vs[-half:]), vs[-1]]


def _in_order(vs: list[Expr]) -> list[Expr]:
    if len(vs) < 2:
        raise MathShapeError("Quartiles need at least two values.")
    return _order(vs)


def _quarter_steps(vs: list[Expr]) -> list[tuple]:
    half = len(vs) // 2
    out = [("Put the values in order.", _list(vs)), _middle_step(vs, "The list")]
    if len(vs) % 2:
        out.append((f"Leave the median out. There are {half} {'value' if half == 1 else 'values'} on each side of it.", None))
    return [*out, _middle_step(vs[:half], "The lower half"), _middle_step(vs[-half:], "The upper half")]


def quartiles(vs: list[Expr]) -> tuple:
    vs = _in_order(vs)
    return _five(vs), _quarter_steps(vs), "The lowest value, the first quartile, the median, the third quartile and the highest value.", None


def box_length(vs: list[Expr]) -> tuple:
    vs = _in_order(vs)
    _, low, _, high, _ = _five(vs)
    out = simplify(sub(high, low))
    return out, [*_quarter_steps(vs), ("The third quartile minus the first.", _is(("add", _tree(high), _tree(neg(low))), _tree(out)))], "The middle half of the values lies in a stretch of this length.", None


def _fences(vs: list[Expr]) -> tuple:
    _, low, _, high, _ = _five(vs)
    gap = simplify(mul(FAR, sub(high, low)))
    ends = simplify(sub(low, gap)), simplify(add(high, gap))
    is_out = lambda v: not (same_value(v, ends[0]) or same_value(v, ends[1])) and not evalf(ends[0]) < evalf(v) < evalf(ends[1])  # noqa: E731
    return low, high, gap, ends, [v for v in vs if is_out(v)]


def outliers(vs: list[Expr]) -> tuple:
    vs = _in_order(vs)
    low, high, gap, (first, last), found = _fences(vs)
    box = simplify(sub(high, low))
    steps = [("Find the quartiles and the length of the box between them.", _is(("add", _tree(high), _tree(neg(low))), _tree(box))),
             ("Take 1.5 times that length.", _is(("mul", ("num", "1.5"), _tree(box)), _tree(gap))),
             ("Go that far down from the first quartile.", _is(("add", _tree(low), _tree(neg(gap))), _tree(first))),
             ("Go that far up from the third quartile.", _is(("add", _tree(high), _tree(gap)), _tree(last)))]
    note = f"Every value from {_say(first)} to {_say(last)} is close enough to the rest." if not found else f"Look at values like that before you use them. They can be mistakes, or the most interesting ones. Everything from {_say(first)} to {_say(last)} is close enough."
    return found or None, steps, note, None


def _variance(vs: list[Expr], is_sample: bool) -> tuple[Expr, Expr, Expr]:
    if is_sample and len(vs) < 2:
        raise MathShapeError("A sample needs at least two values.")
    m = _average(vs)
    total = simplify(add(*(power(sub(v, m), TWO) for v in vs)))
    return m, total, simplify(div(total, num(len(vs) - 1 if is_sample else len(vs))))


def spread(vs: list[Expr], is_sample: bool, is_root: bool) -> tuple:
    """The variance or its root, for a sample (divided by n - 1) or for everyone (divided by n)."""
    m, total, v = _variance(vs, is_sample)
    out = simplify(power(v, HALF)) if is_root else v
    n = len(vs)
    table = None
    if n <= 2 * MAX_SHOWN and not letters(total):
        away = [simplify(sub(x, m)) for x in vs]
        table = {"head": ["value", "away from the mean", "squared"], "rows": [[_short(x), _short(d), _short(simplify(power(d, TWO)))] for x, d in zip(vs, away)]}
    below = n - 1 if is_sample else n
    steps = [("Find the mean.", _tree(m)), ("Take the distance of each value from the mean, square it, and add all the squares.", _tree(total)),
             (f"Divide by {below}, one less than the number of values, because this is a sample." if is_sample else f"Divide by {n}, the number of values.", _is(("div", _tree(total), ("num", str(below))), _tree(v)))]
    if is_root:
        steps.append(("Take the square root, to get back to the unit of the values.", tree_of(out)))
    other = ("pstdev" if is_sample else "stdev") if is_root else "pvar" if is_sample else "var"
    note = f"If these are all the values there are, use {other}." if is_sample else f"If these values are only a sample, use {other}."
    return out, steps, note, table


def score(x: Expr, m: Expr, sd: Expr) -> tuple:
    if not letters(sd) and evalf(sd) <= 0:
        raise MathDomainError("A standard deviation must be above 0.")
    gap = simplify(sub(x, m))
    out = simplify(div(gap, sd))
    note = ""
    if is_num(out):
        size = _short(fn("abs", out)).replace("≈ ", "about ")
        is_one = is_num(out) and abs(out.args[0]) == 1
        note = "This is exactly the mean." if is_zero(out) else f"That is {size} standard deviation{'' if is_one else 's'} {'above' if evalf(out) > 0 else 'below'} the mean."
    return out, [("How far is it from the mean?", _is(("add", _tree(x), _tree(neg(m))), _tree(gap))), ("How many standard deviations is that?", _is(("div", _tree(gap), _tree(sd)), _tree(out)))], note, None


def percentile(vs: list[Expr], p: Expr) -> tuple:
    if letters(p) or not 0 < evalf(p) <= 100:
        raise MathDomainError("A percentile goes from above 0 to 100.", hint="An example: percentile([12, 15, 19, 30], 75).")
    vs = _order(vs)
    share = simplify(div(mul(p, num(len(vs))), num(100)))
    place = _floor(share)
    is_whole = same_value(share, num(place))
    place += not is_whole
    say = "That's a whole number, so count to it." if is_whole else "Round up, so that at least that many are included."
    return vs[place - 1], [("Put the values in order.", _list(vs)), (f"Take {_say(p)}% of the {len(vs)} values.", _tree(share)), (f"{say} It's the {_th(place)} value.", _tree(vs[place - 1]))], \
        f"At least {_say(p)}% of the values are at or below it. Other books and programs place it a little differently.", None


def summary(vs: list[Expr]) -> tuple:
    """Everything about a list on one page."""
    vs = _in_order(vs)
    low, first, half, third, high = _five(vs)
    _, _, v = _variance(vs, True)
    _, _, w = _variance(vs, False)
    often, *_ = most_often(vs)
    *_, found = _fences(vs)
    rows = [["how many", str(len(vs))], ["total", _short(simplify(add(*vs)))], ["mean", _short(_average(vs))], ["median", _short(half)], ["mode", ", ".join(map(_short, often)) if often else "none"],
            ["lowest", _short(low)], ["first quartile", _short(first)], ["third quartile", _short(third)], ["highest", _short(high)], ["range", _short(simplify(sub(high, low)))],
            ["box length (IQR)", _short(simplify(sub(third, first)))], ["standard deviation, sample", _short(simplify(power(v, HALF)))], ["standard deviation, everyone", _short(simplify(power(w, HALF)))],
            ["outliers", ", ".join(map(_short, found)) or "none"]]
    return vs, [], "The values in order, and what they have to say.", {"head": ["what", "answer"], "rows": rows}


__all__ = ["bins", "box_length", "frequencies", "geometric", "harmonic", "mean", "median", "most_often", "outliers", "percentile", "quartiles", "reach", "score", "spread", "summary", "weighted"]
