"""Decimals by hand: what the digits after the point are worth, the columns, long division that goes on, and the way to a fraction and back.

Mirrors ``web/assets/js/core/math/tenths.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
"""
from __future__ import annotations

from fractions import Fraction

from ..errors import MathDomainError, MathLimitError, MathSyntaxError
from . import columns as co, parts as pt
from .columns import LOW, MAX_DIGITS, SMALL, _after, _named, _number, _place, _point, _said, _say, _tree, has_point
from .data import _is, _plus

MAX_AFTER = len(LOW)   # so many digits after the point in the columns
MAX_REPEAT = 60   # so many digits that repeat
MAX_GOES = 24          # so many digits of an answer that doesn't end


def _ends(v: Fraction) -> bool:
    """Whether the digits after the point end: then only 2s and 5s are in the denominator."""
    return pow(10, v.denominator.bit_length(), v.denominator) == 0


def _cut(*vs: Fraction) -> tuple[list[int], int]:
    """Some numbers without their points, all with the same number of digits after it, and that number."""
    many = [_after(v) for v in vs]
    if None in many and all(_ends(v) for v in vs):
        raise MathLimitError(f"This works with up to {MAX_AFTER} digits after the point.")
    if None in many:
        raise MathDomainError("This needs a decimal that ends.", hint="todecimal(1/3) shows one that doesn't.")
    if min(vs) < 0:
        raise MathDomainError("This works with numbers from 0 up.")
    after = max(many)
    if after > MAX_AFTER:
        raise MathLimitError(f"This works with up to {MAX_AFTER} digits after the point.")
    ns = [int(v * 10**after) for v in vs]
    if max(ns) >= 10**MAX_DIGITS:
        raise MathLimitError(f"This works for numbers with up to {MAX_DIGITS} digits.")
    return ns, after


def _many(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def _whole(*vs: Fraction) -> bool:
    return all(v.denominator == 1 for v in vs)


# --- what the digits are worth ----------------------------------------------------

def places(v: Fraction) -> tuple:
    """What each digit of a number is worth."""
    if _whole(v):
        return co.places(int(v))
    (n,), after = _cut(v)
    digits = _point(n, after).replace(".", "")
    worth = [(int(d), len(digits) - 1 - i - after) for i, d in enumerate(digits)]
    steps = [(f"{_named(i)}: the {d} is worth {_say(d * Fraction(10) ** i)}." if d else f"{_named(i)}: the 0 is worth nothing, but it holds the place.", None) for d, i in worth]
    rows = [[str(d), _place(i), _say(d * Fraction(10) ** i)] for d, i in worth]
    return _plus([_tree(d * Fraction(10) ** i) for d, i in worth if d]), steps, f"In words: {words(v)[0][1]}.", {"head": ["Digit", "Place", "Worth"], "rows": rows}


def words(v: Fraction) -> tuple:
    """A number in words."""
    if v < 0:
        said, steps, *more = words(-v)
        return ("word", f"minus {said[1]}"), [("The number is below zero, so it starts with minus.", None), *steps], *more
    if _whole(v):
        return co.words(int(v))
    (n,), after = _cut(v)
    whole, rest = divmod(n, 10**after)
    spoken = " ".join(SMALL[int(d)] for d in str(rest).zfill(after))
    last = _place(-after).removesuffix("s") if rest == 1 else _place(-after)
    steps = [(f"Before the point: {_said(whole)}.", None), (f"After the point, say one digit after the other: {spoken}.", None)]
    return ("word", f"{_said(whole)} point {spoken}"), steps, f"The digits after the point are {_said(rest)} {last}.", None


def compare(one, two) -> tuple:
    """Which of two numbers is larger. Numbers with a point are compared digit by digit, and fractions with equal pieces."""
    a, b = one[1], two[1]
    if not (has_point(one[0]) or has_point(two[0])) or None in (_after(a), _after(b)):
        return pt.compare(a, b)
    value = ("rel", "<" if a < b else ">" if a > b else "=", _tree(a), _tree(b))
    if a == b:
        return value, [("They are the same. Zeros at the end, after the point, change nothing.", None)], "", None
    if min(a, b) < 0:
        return value, [(f"{_say(min(a, b))} is further to the left on the number line.", None)], "", None
    (x, y), after = _cut(a, b)
    steps = [(f"Write both with {_many(after, 'digit')} after the point: {_point(x, after)} and {_point(y, after)}.", None)] if _after(a) != _after(b) else []
    if x // 10**after != y // 10**after:
        p, q = x // 10**after, y // 10**after
        return value, [(f"The whole numbers decide: {p} is {'less' if p < q else 'more'} than {q}.", None)], "", None
    p, q = (str(n % 10**after).zfill(after) for n in (x, y))
    i = next(k for k in range(after) if p[k] != q[k])
    before = "The whole numbers are the same." if not i else "The digits before them are the same."
    return value, [*steps, (f"{_named(-i - 1)}: {p[i]} is {'less' if p[i] < q[i] else 'more'} than {q[i]}, and that decides it. {before}", None)], "", None


def nearest(v: Fraction, unit: Fraction) -> tuple:
    """A number rounded to a multiple of 0.1, 10 or any other unit. A number in the middle goes up."""
    if _whole(v, unit):
        return co.nearest(int(v), int(unit))
    if unit <= 0:
        raise MathDomainError("Round to 0.1, 10 or another number above 0.")
    if v < 0:
        raise MathDomainError("This works with numbers from 0 up.")
    if max(v, 1 / unit, unit) >= 10**MAX_DIGITS:
        raise MathLimitError(f"This works for numbers with up to {MAX_DIGITS} digits.")
    low = v // unit * unit
    high = low + unit
    after = _after(unit) or 0

    def show(x: Fraction) -> str:
        """With as many digits after the point as the unit has, so 3.50 keeps its zero."""
        return _point(int(x * 10**after), after) if _whole(x * 10**after) else _say(x)

    if low == v:
        return ("num", show(v)) if _after(v) is not None else pt._tree(v), [(f"{_say(v)} is a multiple of {_say(unit)} already.", None)], "", None
    up = 2 * (v - low) >= unit
    where = "exactly in the middle, and that goes up" if 2 * (v - low) == unit else f"{'above' if up else 'below'} the middle, so {show(high if up else low)} is closer"
    out = high if up else low
    return ("num", show(out)) if _after(out) is not None else pt._tree(out), [(f"{_say(v)} is between {show(low)} and {show(high)}.", None), (f"The middle is {_say(low + unit / 2)}. {_say(v)} is {where}.", None)], "", None


# --- in columns -------------------------------------------------------------------

def column(t) -> tuple:
    """A sum, a difference, a product or a division as it's written by hand. Points stand under points."""
    if not has_point(t):
        return co.column(t)
    minus = [x[0] == "neg" for x in t[1:]]
    vs = [_number(x[1] if x[0] == "neg" else x) for x in t[1:]] if t[0] in ("add", "mul", "div") else []
    if not vs or None in vs or min(vs) < 0:
        raise MathSyntaxError("This needs numbers with one sign between them.", hint="Try 3.75 + 12.4, 10 - 2.35, 2.5 * 1.36 or 7.5/4.")
    if t[0] == "div":
        return divide(*vs)
    if t[0] == "add" and (not any(minus) or len(vs) == 2 and minus == [False, True]):
        ns, after = _cut(*vs)
        filled = "" if len({_after(v) for v in vs}) == 1 else " Fill up with zeros."
        first = (f"Write the points below each other.{filled}", None)
        done = co.add_up(ns, after) if not any(minus) else co.take_away(*ns, after)
        return _tree(Fraction(done[0], 10**after)), [first, *done[1]], *done[2:]
    if t[0] == "mul" and len(vs) == 2 and not any(minus):
        return _multiply(*vs)
    raise MathSyntaxError("Only a sum can have more than two numbers here.", hint="Do one step after the other.")


def _multiply(a: Fraction, b: Fraction) -> tuple:
    (p,), i = _cut(a)
    (q,), j = _cut(b)
    n, steps, _, table = co.column(("mul", ("num", str(p)), ("num", str(q))))
    counted = _point(n, i + j)
    ends = "" if counted == _say(a * b) else f" The zeros at the end can go: {_say(a * b)}."
    return _tree(a * b), [(f"Leave out the points and multiply {p} by {q}.", None), *steps,
                          (f"Count the digits after the points: {i} and {j}, so {i + j} in the answer: {counted}.{ends}", None)], "", table


def _goes(b: int, now: int) -> str:
    q, rest = divmod(now, b)
    if not q:
        return f"{b} doesn't fit into {now}, so write 0."
    return f"{b} goes into {now} {'once' if q == 1 else f'{q} times'}, and {rest} {'is' if rest == 1 or not rest else 'are'} left."


def divide(a: Fraction, b: Fraction) -> tuple:
    """Long division that goes on after the point, until nothing is left or the digits repeat."""
    if not b:
        raise MathDomainError("You can't divide by 0.")
    (p, d), _ = _cut(a, b)
    move, steps, rows = _after(b), [], []
    d, top = int(b * 10**move), a * 10**move
    if move:
        steps.append((f"Move both points {_many(move, 'place')} to the right, so that you divide by a whole number: {_say(top)} ÷ {d}.", None))
    whole, _, later = _say(top).partition(".")
    at = next((k for k in range(1, len(whole) + 1) if int(whole[:k]) >= d), len(whole))
    out, now, tail, seen, block = "", 0, "", {}, ""
    coming = [(None, whole[:at]), *(("", c) for c in whole[at:]), *((".", c) for c in later)]
    k = 0
    while k < len(coming) or now and len(tail) < MAX_GOES:
        after, digit = coming[k] if k < len(coming) else (".", "0")
        if k >= len(coming):
            if now in seen:
                block = tail[seen[now]:]
                break
            seen[now] = len(tail)
        first = after == "." and not tail
        now = now * 10**len(digit) + int(digit)
        said = _goes(d, now)
        if after is not None:
            said = f"Bring down {f'the {digit}' if k < len(coming) else 'a 0'}: {now}. {said}"
        if first:
            said = f"The whole number is done, so write a point in the answer. {said}"
        steps.append((said, None))
        rows.append([str(now), str(now // d), str(now // d * d), str(now % d)])
        if after == ".":
            tail += str(now // d)
        else:
            out += str(now // d)
        now, k = now % d, k + 1
    table = {"head": ["You have", f"{d} goes in", "Take away", "Left"], "rows": rows}
    if not now:
        return _tree(a / b), steps, f"Check: {_say(a / b)} * {_say(b)} = {_say(a)}.", table
    if block:
        steps.append((f"{now} was left before, so from here on, everything repeats.", None))
        shown = tail + block * (2 if len(block) == 1 else 1)
        return ("word", f"{out}.{shown}…"), steps, f"The {'digit' if len(block) == 1 else 'digits'} {block} {'repeats' if len(block) == 1 else 'repeat'} without end.", table
    return ("word", f"{out}.{tail}…"), steps, f"It goes on. At some point the digits repeat, because there are only {d - 1} different numbers that can be left.", table


# --- to a fraction and back ---------------------------------------------------------

def to_decimal(v: Fraction) -> tuple:
    """A fraction as a decimal: with the bottom 10, 100 or 1000 if that works, and by dividing if it doesn't."""
    if v < 0:
        raise MathDomainError("This works with numbers from 0 up.")
    a, b, after = v.numerator, v.denominator, _after(v)
    if max(a, b) >= 10**MAX_AFTER:
        raise MathLimitError(f"This works for numbers with up to {MAX_AFTER} digits.")
    if b == 1:
        return _tree(v), [("It's a whole number already.", None)], "", None
    if after is None or after > 3:
        value, steps, note, table = divide(Fraction(a), Fraction(b))
        return value, [(f"The bar means divided by, so divide {a} by {b}.", None), *steps], note, table
    k = 10**after // b
    steps = [(f"Make the bottom {10**after}: multiply the top and the bottom by {k}.", _is(pt._tree(v), pt._over(a * k, 10**after)))] if k > 1 else []
    return _tree(v), [*steps, (f"{a * k} {_place(-after)}: that's {_many(after, 'digit')} after the point.", _is(pt._over(a * k, 10**after), _tree(v)))], "", None


def to_fraction(t, block=None) -> tuple:
    """A decimal as a fraction. The second value holds the digits that repeat after it."""
    v = _number(t)
    if v is None or v < 0:
        raise MathSyntaxError("This needs a decimal from 0 up, such as 0.375.", hint="For 0.1666…, write tofraction(0.1, 6).")
    after = len(t[1].partition(".")[2])
    if after > MAX_AFTER or v >= 10**MAX_AFTER:
        raise MathLimitError(f"This works with up to {MAX_AFTER} digits after the point.")
    n = int(v * 10**after)
    if block is None:
        if not after:
            return _tree(v), [("It's a whole number already.", None)], "", None
        steps = [(f"{_many(after, 'digit')} after the point, so these are {_place(-after)}.", _is(t, pt._over(n, 10**after))), *pt._shorter(n, 10**after)]
        return pt._tree(v), steps, "" if v < 1 or _whole(v) else f"As a mixed number, that's {pt._say_mixed(v)}.", None
    digits = block[1] if block[0] == "num" else ""
    if not digits.isdigit():
        raise MathSyntaxError("The second value has to be the digits that repeat.", hint="For 0.1666…, write tofraction(0.1, 6).")
    if len(digits) > MAX_REPEAT:
        raise MathLimitError(f"This works with up to {MAX_REPEAT} digits that repeat.")
    long = len(digits)
    all_in = int(f"{n}{digits}") - n
    whole, _, tail = t[1].partition(".")

    def moved(k: int) -> str:
        """The number with its point moved, and a few of the digits that repeat."""
        line = whole + tail + digits * (3 if long == 1 else 2)
        while len(line) < len(whole) + k + long:
            line += digits
        end = len(whole) + k
        return f"{line[:end].lstrip('0') or '0'}.{line[end:]}…"

    low = 10**after * (10**long - 1)
    again = f" Move the point until the part that repeats comes after it: {10**after} times it is {moved(after)}" if after else ""
    steps = [(f"It's {moved(0)}{again}", None), (f"Move it on by {_many(long, 'place')}: {10 ** (after + long)} times it is {moved(after + long)}", None),
             (f"Subtract, and everything after the point is gone: {low} times it is {all_in}.", pt._over(all_in, low))]
    return pt._tree(Fraction(all_in, low)), [*steps, *pt._shorter(all_in, low)], "", None
