"""Fractions step by step: shorten them, compare them, and calculate with them as you would on paper.

Mirrors ``web/assets/js/core/math/parts.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table,
except for ``in_parts``, which gives back only steps and a note.
"""
from __future__ import annotations

import math
from fractions import Fraction

from ..errors import MathDomainError, MathLimitError, MathSyntaxError
from .columns import MAX_DIGITS, compare as _compare_wholes
from .data import _is
from .wholes import _times, _w

MAX_FRACTIONS = 8
MAX_STEPS = 60


def _over(a: int, b: int) -> tuple:
    """A fraction as it's written, not shortened."""
    return _w(a) if b == 1 else ("neg", _over(-a, b)) if a < 0 else ("div", _w(a), _w(b))


def _tree(v: Fraction) -> tuple:
    return _over(v.numerator, v.denominator)


def _say(v: Fraction) -> str:
    return str(v)


def _as_mixed(v: Fraction) -> tuple:
    """7/4 as 1 3/4."""
    whole, top = divmod(abs(v.numerator), v.denominator)
    t = _w(whole) if not top else _over(top, v.denominator) if not whole else ("mixed", str(whole), str(top), str(v.denominator))
    return ("neg", t) if v < 0 else t


def _say_mixed(v: Fraction) -> str:
    whole, top = divmod(abs(v.numerator), v.denominator)
    return ("-" if v < 0 else "") + " ".join([*([str(whole)] if whole or not top else []), *([f"{top}/{v.denominator}"] if top else [])])


def _is_plain(t) -> bool:
    return t[0] == "num" and t[1].isdigit()


def _read(t) -> tuple[int, int] | None:
    """The top and the bottom of a number that is written as a whole number, a fraction or a mixed number."""
    if t[0] == "neg":
        found = _read(t[1])
        return found and (-found[0], found[1])
    if _is_plain(t):
        return int(t[1]), 1
    if t[0] == "mixed":
        whole, top, low = map(int, t[1:])
        return (whole * low + top, low) if low else None
    if t[0] == "div" and _is_plain(t[1]) and _is_plain(t[2]) and int(t[2][1]):
        return int(t[1][1]), int(t[2][1])
    return None


def _small(*ns: int) -> bool:
    return all(abs(n) < 10**MAX_DIGITS for n in ns)


def _limited(vs: list[Fraction]) -> list[Fraction]:
    if len(vs) > MAX_FRACTIONS:
        raise MathLimitError(f"At most {MAX_FRACTIONS} fractions at a time.")
    if not _small(*(n for v in vs for n in (v.numerator, v.denominator))):
        raise MathLimitError(f"This works for numbers with up to {MAX_DIGITS} digits.")
    return vs


def _shorter(a: int, b: int) -> list[tuple]:
    """How a fraction gets as short as possible, in one go."""
    g = math.gcd(a, b)
    if g == 1:
        return []
    return [(f"Shorten: divide the top and the bottom by {g}.", _is(_over(a, b), _over(a // g, b // g)))]


# --- one fraction -----------------------------------------------------------------------

def shorten(t) -> tuple:
    """A fraction, as short as possible, one prime after the other."""
    found = _read(t)
    if not found:
        raise MathSyntaxError("This needs a fraction, such as 84/126.")
    a, b = found
    if not _small(a, b):
        raise MathLimitError(f"This works for numbers with up to {MAX_DIGITS} digits.")
    g, steps, p = math.gcd(a, b), [], 2
    all_in_one = g
    while g > 1:
        if g % p:
            p = p + 1 if p * p <= g else g
            continue
        steps.append((f"Both can be divided by {p}.", _is(_over(a, b), _over(a // p, b // p))))
        a, b, g = a // p, b // p, g // p
    if not steps:
        steps.append((f"No number above 1 divides both {a} and {b}, so it can't get shorter.", None))
    note = f"You can do it in one go: {all_in_one} is the largest number that divides both." if len(steps) > 1 else ""
    return _over(a, b), steps, note, None


def mixed(v: Fraction) -> tuple:
    """A fraction as whole ones and a part."""
    _limited([v])
    a, b = abs(v.numerator), v.denominator
    whole, top = divmod(a, b)
    if b == 1:
        steps = [("It's a whole number already.", None)]
    elif not whole:
        steps = [(f"{a} is less than {b}, so there isn't a single whole one in it.", None)]
    else:
        steps = [(f"How often does {b} go into {a}? {whole} time{'s' if whole > 1 else ''}, and {top} {'is' if top == 1 else 'are'} left.", _is(_w(a), ("add", _times(_w(whole), _w(b)), _w(top)))),
                 (f"So it's {whole} whole one{'s' if whole > 1 else ''}, and {top} of {b} parts.", _is(_over(a, b), ("mixed", str(whole), str(top), str(b))))]
    return _as_mixed(v), steps, "", None


# --- several fractions --------------------------------------------------------------------

def _to_same(vs: list[Fraction]) -> tuple[list[int], int, list[tuple]]:
    """The tops and the bottom of some fractions with one bottom, and how to get there."""
    low = math.lcm(*(v.denominator for v in vs))
    if not _small(low):
        raise MathLimitError(f"This works for numbers with up to {MAX_DIGITS} digits.")
    names = list(dict.fromkeys(v.denominator for v in vs))
    steps = [(f"The smallest number that {' and '.join([', '.join(map(str, names[:-1])), str(names[-1])])} divide is {low}.", None)] if len(names) > 1 else []
    for v in dict.fromkeys(vs):
        k = low // v.denominator
        if k > 1:
            steps.append((f"Multiply the top and the bottom of {_say(v)} by {k}.", _is(_tree(v), _over(v.numerator * k, low))))
    return [v.numerator * (low // v.denominator) for v in vs], low, steps


def common_bottom(vs: list[Fraction]) -> tuple:
    """Fractions, all cut into pieces of the same size."""
    tops, low, steps = _to_same(_limited(vs))
    if not steps:
        steps = [("They have the same bottom already.", None)]
    return ("group", "[", "]", *(_over(a, low) for a in tops)), steps, "", None


def compare(a: Fraction, b: Fraction) -> tuple:
    """Which of two numbers is larger."""
    if a.denominator == b.denominator == 1 and min(a, b) >= 0:
        return _compare_wholes(int(a), int(b))
    _limited([a, b])
    sign = "<" if a < b else ">" if a > b else "="
    value = ("rel", sign, _tree(a), _tree(b))
    if a == b:
        return value, [("Shortened, they are the same.", None)], "", None
    if a.numerator == b.numerator and a > 0:
        more, less = max(a, b), min(a, b)
        return value, [(f"The tops are the same. Pieces get smaller when there are more of them, so {_say(more)} is larger than {_say(less)}.", None)], "", None
    (p, q), low, steps = _to_same([a, b])
    if low == 1:
        return value, [(f"{min(p, q)} is further to the left on the number line.", None)], "", None
    steps.append(("Now the pieces have the same size, so compare the tops.", ("rel", sign, _over(p, low), _over(q, low))))
    return value, steps, "", None


def part_of(share: Fraction, whole: Fraction) -> tuple:
    """A part of a number, such as 3/4 of 60."""
    _limited([share, whole])
    a, b, out = share.numerator, share.denominator, share * whole
    one = whole / b
    if share < 0 or whole < 0:
        raise MathDomainError("This works with numbers from 0 up.")
    steps = [(f"Divide by {b}. That's one part of {b}.", _is(("div", _tree(whole), _w(b)), _tree(one)))] if b > 1 else []
    if a != 1 or not steps:
        steps.append((f"Take {a} of these parts." if b > 1 else f"Take it {a} time{'' if a == 1 else 's'}.", _is(("mul", _w(a), _tree(one)), _tree(out))))
    return _tree(out), steps, "", None


def whole_from(share: Fraction, part: Fraction) -> tuple:
    """The whole number behind a part: 3/4 of what is 45?"""
    _limited([share, part])
    if share <= 0 or part < 0:
        raise MathDomainError("This needs a share above 0 and a part from 0 up.")
    a, b = share.numerator, share.denominator
    one, out = part / a, part / share
    steps = [(f"{_say(part)} is {a} parts. Divide by {a} to get one part.", _is(("div", _tree(part), _w(a)), _tree(one)))] if a > 1 else [(f"{_say(part)} is one part.", None)]
    if b > 1:
        steps.append((f"The whole has {b} of these parts.", _is(("mul", _w(b), _tree(one)), _tree(out))))
    return _tree(out), steps, "", None


# --- calculating ---------------------------------------------------------------------------

def _is_value(t) -> bool:
    return _read(t) is not None


def _tidy(t):
    """1/2*3/4 is typed as (1/2*3)/4. Here it's 1/2 times 3/4 again."""
    if not isinstance(t, tuple):
        return t
    t = tuple(map(_tidy, t))
    if t[0] == "div" and t[1][0] == "mul" and _is_plain(t[2]) and _is_plain(t[1][-1]) and any(x[0] in ("div", "mixed") for x in t[1][1:-1]) and int(t[2][1]):
        return (*t[1][:-1], ("div", t[1][-1], t[2]))
    return t


def _join(kind: str, a: Fraction, b: Fraction, one, two) -> tuple[Fraction, list[tuple]] | None:
    """One operation with two numbers, as they are written, and its steps."""
    (p, q), (r, s) = one, two
    left, right = _over(p, q), _over(r, s)
    if kind in ("add", "sub"):
        put = (lambda x, y: ("add", x, y)) if kind == "add" else (lambda x, y: ("add", x, ("neg", y)))
        steps, low = [], q
        if q != s:
            low = math.lcm(q, s)
            p, r = p * (low // q), r * (low // s)
            if not _small(low, p, r):
                return None
            steps.append((f"Write both with the bottom {low}." if min(q, s) > 1 else f"Write the whole number with the bottom {low}, too.", _is(put(left, right), put(_over(p, low), _over(r, low)))))
        out = p + r if kind == "add" else p - r
        word = "Add" if kind == "add" else "Subtract"
        steps.append((f"{word} the tops. The bottom stays.", _is(put(_over(p, low), _over(r, low)), _over(out, low))) if low > 1 else (f"{word}.", _is(put(_w(p), _w(r)), _w(out))))
        return Fraction(out, low), steps + _shorter(out, low)
    if kind == "mul":
        top, low = p * r, q * s
        if not _small(top, low):
            return None
        whole = q == 1 or s == 1
        said = "Multiply." if q == s == 1 else "Multiply the top. The bottom stays." if whole else "Multiply the tops, and multiply the bottoms."
        return Fraction(top, low), [(said, _is(("mul", left, right), _over(top, low))), *_shorter(top, low)]
    if not r:
        raise MathDomainError("You can't divide by zero.")
    if q == s == 1:
        out = Fraction(p, r)
        return out, [("Divide.", _is(("div", left, right), _tree(out)))]
    if r < 0:
        r, s = -r, -s
    turned = _over(s, r)
    first = (f"Dividing by {_say(b)} is the same as multiplying by {_say(1 / b)}.", _is(("div", left, right), ("mul", left, turned)))
    done = _join("mul", a, 1 / b, (p, q), (s, r))
    return done and (done[0], [first, *done[1]])


def _opened(t) -> tuple:
    """1 3/4 as 7/4."""
    whole, top, low = map(int, t[1:])
    return f"Write {whole} {top}/{low} as a fraction: {whole} * {low} + {top} = {whole * low + top} parts of 1/{low}.", _is(t, _over(whole * low + top, low))


def _next(t):
    """The first operation in a tree, from the left: the tree after it, and its steps. Nothing if that isn't possible."""
    kind, parts = t[0], t[1:]
    if kind == "neg":
        if _is_value(parts[0]):
            return None
        found = _next(parts[0])
        return found and (("neg", found[0]), found[1])
    if kind not in ("add", "mul", "div", "pow"):
        return None
    shown = [x[1] if kind == "add" and x[0] == "neg" else x for x in parts]
    minus = [kind == "add" and x[0] == "neg" for x in parts]
    for i, x in enumerate(shown):
        if not _is_value(x):
            found = _next(x)
            return found and ((kind, *parts[:i], ("neg", found[0]) if minus[i] else found[0], *parts[i + 1:]), found[1])
    steps = []
    for x in shown[:2]:
        if x[0] == "mixed":
            steps.append(_opened(x))
    one, two = _read(shown[0]), _read(shown[1])
    a, b = Fraction(*one), Fraction(*two)
    if kind == "pow":
        if two[1] != 1 or two[0] < 1 or two[0] * max(len(str(abs(n))) for n in one) > MAX_DIGITS:
            return None
        out = a**two[0]
        how = "Take the power." if one[1] == 1 else "Take the power of the top and of the bottom."
        top, low = one[0] ** two[0], one[1] ** two[0]
        done = out, [(how, _is(("pow", _over(*one), parts[1]), _over(top, low))), *_shorter(top, low)]
    else:
        if minus[0]:
            a, one = -a, (-one[0], one[1])
        done = _join("sub" if minus[1] else kind, a, b, one, two)
    if not done:
        return None
    return _tree(done[0]) if len(parts) == 2 else (kind, _tree(done[0]), *parts[2:]), steps + done[1]


def in_parts(t) -> tuple[list, str] | None:
    """The steps of a calculation with fractions, and the result as a mixed number. Nothing if there's nothing to do."""
    t, steps = _tidy(t), []
    alone = _read(t)
    if alone:
        if not _small(*alone) or alone[1] == 1:
            return None
        inside = t[1] if t[0] == "neg" else t
        if inside[0] == "mixed":
            steps.append(_opened(inside))
        steps += _shorter(*alone)
        return (steps, "") if steps else None
    minus = t[0] == "neg"
    while not _is_value(t):
        found = _next(t) if len(steps) < MAX_STEPS else None
        if not found:
            return None
        t = found[0]
        steps += found[1]
        if not _is_value(t):
            steps.append(("Now it says:", t))
    top, low = _read(t)
    v = Fraction(top, low)
    if minus:
        steps += [*_shorter(-top, low), ("The minus in front changes the sign.", _tree(v))]
    else:
        steps += _shorter(top, low)
    return steps, f"As a mixed number, that's {_say_mixed(v)}." if v.denominator > 1 and abs(v) > 1 else ""

