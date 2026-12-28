"""Ratios and percentages: shorten and share, more for more and less for more, parts of a hundred, and what grows by percent.

Mirrors ``web/assets/js/core/math/ratios.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
"""
from __future__ import annotations

import math
from fractions import Fraction

from ..errors import MathDomainError, MathLimitError
from . import columns as co, parts as pt
from .data import _is, _plus

MAX_PARTS = 8
MAX_CHANGES = 12
MAX_YEARS = 60
LIMIT = 10**12


def _checked(*vs: Fraction) -> None:
    if any(abs(v.numerator) >= LIMIT or v.denominator >= LIMIT for v in vs):
        raise MathLimitError("These numbers are too long to show every step.")


def _above(vs: list[Fraction], what: str) -> None:
    if min(vs) <= 0:
        raise MathDomainError(f"{what} above 0.")


def _say(v: Fraction) -> str:
    """With a point if the digits end, and as a mixed number if they don't."""
    return pt._say_mixed(v) if co._after(v) is None else co._say(v)


def _tree(v: Fraction) -> tuple:
    return pt._tree(v) if co._after(v) is None else co._tree(v)


def _percent(v: Fraction) -> tuple:
    """A number as a percentage: 3/20 as 15%."""
    v *= 100
    size = ("pct", pt._as_mixed(abs(v)) if co._after(v) is None else co._tree(abs(v)))
    return ("neg", size) if v < 0 else size


def _about(v: Fraction) -> str:
    """For a percentage with digits that never end: about how much it is."""
    return f"That's about {_say(_nearest(abs(v) * 100, 100))}%." if co._after(v * 100) is None else ""


def _nearest(v: Fraction, unit: int) -> Fraction:
    return Fraction(math.floor(v * unit + Fraction(1, 2)), unit)


def _colon(vs: list) -> str:
    return " : ".join(_say(Fraction(v)) for v in vs)


# --- ratios -------------------------------------------------------------------------------

def _shorter(vs: list[Fraction]) -> tuple[list[int], list[tuple]]:
    """The smallest whole numbers in the same ratio, and how to get there."""
    if not 2 <= len(vs) <= MAX_PARTS:
        raise MathLimitError(f"A ratio has 2 to {MAX_PARTS} numbers here.")
    _checked(*vs)
    _above(vs, "The numbers of a ratio are")
    all_ = "both" if len(vs) == 2 else "all of them"
    low = math.lcm(*(v.denominator for v in vs))
    ns = [int(v * low) for v in vs]
    _checked(*map(Fraction, ns))
    steps = [(f"Multiply {all_} by {low}, so that only whole numbers are left: {_colon(ns)}.", None)] if low > 1 else []
    g = math.gcd(*ns)
    if g > 1:
        ns = [n // g for n in ns]
        steps.append((f"Divide {all_} by {g}: {_colon(ns)}.", None))
    return ns, steps


def ratio(*vs: Fraction) -> tuple:
    """A ratio with the smallest whole numbers."""
    ns, steps = _shorter(list(vs))
    if not steps:
        steps = [(f"No whole number above 1 divides {'both' if len(ns) == 2 else 'all of them'}, so it's as short as possible.", None)]
    note = f"For every {ns[0]} of the first, there {'is' if ns[1] == 1 else 'are'} {ns[1]} of the second. The first is {Fraction(ns[0], sum(ns))} of everything." if len(ns) == 2 else ""
    return ("word", _colon(ns)), steps, note, None


def share(amount: Fraction, *vs: Fraction) -> tuple:
    """An amount that is shared in a ratio."""
    _checked(amount)
    _above([amount], "You can only share an amount")
    ns, steps = _shorter(list(vs))
    total = sum(ns)
    one = amount / total
    steps.append((f"Count the parts: {total}.", _is(_plus([_tree(Fraction(n)) for n in ns]), _tree(Fraction(total)))))
    steps.append(("One part:", _is(("div", _tree(amount), _tree(Fraction(total))), _tree(one))))
    steps.append(("Give everyone their parts.", None))
    rows = [[str(i + 1), str(n), _say(n * one)] for i, n in enumerate(ns)]
    return ("group", "[", "]", *(_tree(n * one) for n in ns)), steps, "", {"head": ["share", "parts", "amount"], "rows": rows}


def rule_of_three(a: Fraction, x: Fraction, b: Fraction) -> tuple:
    """If a belongs to x, what belongs to b? Twice as much for twice as many."""
    _checked(a, x, b)
    _above([a, x, b], "This needs numbers")
    one, out = x / a, x / a * b
    steps = [(f"For {_say(a)}, it's {_say(x)}. Divide by {_say(a)} to find it for 1.", _is(("div", _tree(x), _tree(a)), _tree(one)))] if a != 1 else [(f"For 1, it's {_say(x)}.", None)]
    if b != 1:
        steps.append((f"Multiply by {_say(b)} to find it for {_say(b)}.", _is(("mul", _tree(b), _tree(one)), _tree(out))))
    return _tree(out), steps, "", None


def trade_off(a: Fraction, x: Fraction, b: Fraction) -> tuple:
    """If a belongs to x, what belongs to b? Half as much for twice as many."""
    _checked(a, x, b)
    _above([a, x, b], "This needs numbers")
    whole = a * x
    steps = [("Multiply, because this amount always stays the same.", _is(("mul", _tree(a), _tree(x)), _tree(whole))),
             (f"Divide it by {_say(b)}.", _is(("div", _tree(whole), _tree(b)), _tree(whole / b)))]
    return _tree(whole / b), steps, "", None


# --- parts of a hundred ----------------------------------------------------------------------

def percent(part: Fraction, whole: Fraction | None = None) -> tuple:
    """A number as a percentage, or how many percent one number is of another."""
    _checked(part, whole or Fraction(1))
    if part < 0:
        raise MathDomainError("This works with numbers from 0 up.", hint="percentchange(80, 60) finds a change, also a negative one.")
    steps = []
    if whole is not None:
        _above([whole], "The whole has to be")
        steps.append(("Divide the part by the whole.", _is(("div", _tree(part), _tree(whole)), _tree(part / whole))))
        part /= whole
    elif part.denominator > 1 and co._after(part) is not None:
        steps.append((f"As a decimal, it's {_say(part)}.", None))
    steps.append(("Percent means hundredths, so take it 100 times.", _is(("mul", _tree(Fraction(100)), _tree(part)), _tree(part * 100))))
    note = _about(part) or ("More than 100% is more than the whole." if part > 1 else "")
    return _percent(part), steps, note, None


def _one_percent(whole: Fraction) -> tuple:
    return ("1% is a hundredth.", _is(("div", _tree(whole), ("num", "100")), _tree(whole / 100)))


def percent_of(p: Fraction, whole: Fraction) -> tuple:
    """So many percent of a number."""
    _checked(p, whole)
    if p < 0 or whole < 0:
        raise MathDomainError("This works with numbers from 0 up.")
    one, out = whole / 100, whole * p / 100
    steps = [_one_percent(whole)] + ([(f"{_say(p)}% is {_say(p)} times as much.", _is(("mul", _tree(p), _tree(one)), _tree(out)))] if p != 1 else [])
    return _tree(out), steps, "", None


def hundred(p: Fraction, part: Fraction) -> tuple:
    """The whole, if so many percent of it are known."""
    _checked(p, part)
    _above([p, part], "This needs numbers")
    one, out = part / p, part / p * 100
    steps = [(f"{_say(p)}% is {_say(part)}. Divide by {_say(p)} to find 1%.", _is(("div", _tree(part), _tree(p)), _tree(one)))] if p != 1 else [(f"1% is {_say(part)}.", None)]
    steps.append(("The whole is 100%.", _is(("mul", ("num", "100"), _tree(one)), _tree(out))))
    return _tree(out), steps, "", None


def percent_change(old: Fraction, new: Fraction) -> tuple:
    """How many percent a number has grown or shrunk."""
    _checked(old, new)
    _above([old], "The old number has to be")
    if new < 0:
        raise MathDomainError("This works with numbers from 0 up.")
    change = new - old
    if not change:
        return ("pct", ("num", "0")), [("Nothing has changed.", None)], "", None
    size = abs(change)
    steps = [(f"It has {'grown' if change > 0 else 'shrunk'} by {_say(size)}.", ("rel", "=", _plus([_tree(max(old, new)), ("neg", _tree(min(old, new)))]), _tree(size))),
             (f"Compare that with the old number, {_say(old)}.", _is(("div", _tree(size), _tree(old)), _tree(size / old))),
             ("Write it as a percentage" + (", with a minus because it got less." if change < 0 else "."), _percent(change / old))]
    return _percent(change / old), steps, _about(change / old), None


def _factor(p: Fraction) -> Fraction:
    if p < -100:
        raise MathDomainError("Nothing can shrink by more than 100%.")
    return 1 + p / 100


def _more(p: Fraction) -> str:
    return f"{_say(abs(p))}% {'less' if p < 0 else 'more'}"


def after_percent(start: Fraction, *ps: Fraction) -> tuple:
    """A number after one or more changes by percent, one after the other."""
    if len(ps) > MAX_CHANGES:
        raise MathLimitError(f"This works with up to {MAX_CHANGES} changes.")
    _checked(start, *ps)
    _above([start], "The number at the start has to be")
    at, steps, rows = start, [], []
    for p in ps:
        f = _factor(p)
        steps.append((f"{_more(p)} leaves {_say(100 + p)}%, so multiply by {_say(f)}.", _is(("mul", _tree(at), _tree(f)), _tree(at * f))))
        at *= f
        _checked(at)
        rows.append([f"{'-' if p < 0 else '+'}{_say(abs(p))}%", _say(f), _say(at)])
    whole = (at / start - 1) * 100
    note = "" if len(ps) < 2 else "In the end, it's exactly as much as at the start." if not whole else f"Altogether, it's {_more(whole)} than at the start."
    return _tree(at), steps, note, {"head": ["change", "times", "then"], "rows": rows} if len(ps) > 1 else None


def interest(start: Fraction, p: Fraction, years: Fraction) -> tuple:
    """Money that grows by the same percentage every year, with interest on the interest. Rounded to cents only at the end."""
    _checked(start, p)
    _above([start, p], "This needs numbers")
    if years.denominator > 1 or not 1 <= years <= MAX_YEARS:
        raise MathDomainError(f"The number of years is a whole number from 1 to {MAX_YEARS}.")
    if start >= 10**10 or p > 100:
        raise MathLimitError("This works with up to 100% and less than 10,000,000,000.")
    f, n = _factor(p), int(years)
    cents = [_nearest(start * f**k, 100) for k in range(n + 1)]
    money = [co._point(int(v * 100), 2) for v in cents]
    rows = [[str(k), money[k], co._point(int((cents[k] - cents[k - 1]) * 100), 2) if k else ""] for k in range(n + 1)]
    steps = [(f"Every year leaves {_say(100 + p)}%, so multiply by {_say(f)}.", None)]
    steps.append((f"Do that {n} times, and round to cents at the end: {money[n]}." if n > 1 else f"Round to cents: {money[n]}.", ("mul", _tree(start), ("pow", _tree(f), ("num", str(n)))) if n > 1 else ("mul", _tree(start), _tree(f))))
    flat = _nearest(start * (1 + p * n / 100), 100)
    note = f"Without interest on the interest, it would be {co._point(int(flat * 100), 2)}." if n > 1 else ""
    return ("num", money[n]), steps, note, {"head": ["year", "money", "interest"], "rows": rows}
