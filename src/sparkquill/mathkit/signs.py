"""Numbers with a minus: walks on the number line, pluses and minuses apart, and the sign of a product.

Mirrors ``web/assets/js/core/math/signs.js``. The functions for the tools take trees, so that a number stays as it was typed,
and give back a value, steps, a note and a table.
"""
from __future__ import annotations

from fractions import Fraction

from ..errors import MathDomainError, MathLimitError, MathSyntaxError
from . import columns as co, parts as pt
from .data import _is, _plus

MAX_TERMS = 24
MAX_POWER = 40
LIMIT = 10**24


def _say(v: Fraction, points: bool) -> str:
    return co._say(v) if points else str(v)


def _tree(v: Fraction, points: bool) -> tuple:
    return co._tree(v) if points and co._after(v) is not None else pt._tree(v)


def _leaf(t) -> Fraction | None:
    """The number that a tree is, with any minus signs in front. Fractions and mixed numbers count as one number."""
    if t[0] == "neg":
        v = _leaf(t[1])
        return None if v is None else -v
    if t[0] == "num":
        return Fraction(t[1])
    found = pt._read(t)
    return found and Fraction(*found)


def _number(t) -> Fraction:
    v = _leaf(t)
    if v is None:
        raise MathSyntaxError("This needs a number, such as -7, -2.5 or -3/4.")
    if abs(v.numerator) >= LIMIT or v.denominator >= LIMIT:
        raise MathLimitError("These numbers are too long to show every step.")
    return v


def _terms(t) -> list[tuple[Fraction, bool]]:
    """The numbers of a sum with their signs, and whether each one was a minus in front of a minus."""
    parts = t[1:] if t[0] == "add" else (t,)
    if any(_leaf(x) is None for x in parts):
        raise MathSyntaxError("This needs numbers with plus and minus between them.", hint="Try -3 + 5 - 8.")
    if len(parts) > MAX_TERMS:
        raise MathLimitError(f"This works with up to {MAX_TERMS} numbers.")
    return [(_number(x), x[0] == x[1][0] == "neg") for x in parts]


def _signed(vs: list[Fraction], points: bool) -> tuple:
    return _plus([("neg", _tree(-v, points)) if v < 0 else _tree(v, points) for v in vs])


def walk(t) -> tuple:
    """A sum as a walk on the number line: plus goes to the right, minus to the left."""
    terms, points = _terms(t), co.has_point(t)
    at = terms[0][0]
    steps = [(f"Start at {_say(at, points)}.", None)]
    for v, double in terms[1:]:
        size, start, at = _say(abs(v), points), at, at + v
        words = f"Taking away {_say(-v, points)} is the same as adding {size}. " if double and v > 0 else ""
        words += f"Go {size} to the {'right' if v > 0 else 'left'}: from {_say(start, points)} to {_say(at, points)}." if v else "0 changes nothing, so stay there."
        words += " That's past zero." if start * at < 0 else " That's exactly zero." if v and not at else ""
        steps.append((words, None))
    return _tree(at, points), steps, "", None


def gather(t) -> tuple:
    """A sum with the pluses and the minuses apart."""
    terms, points = _terms(t), co.has_point(t)
    plus, minus = [v for v, _ in terms if v > 0], [-v for v, _ in terms if v < 0]
    steps = [(f"Taking away {_say(-v, points)} is the same as adding {_say(v, points)}.", None) for v, double in terms if double and v > 0]
    for name, vs in (("plus", plus), ("minus", minus)):
        steps.append((f"The numbers with a {name}:" if vs else f"There's no number with a {name}.", _is(_signed(vs, points), _tree(sum(vs), points)) if vs else None))
    more, less = sum(plus, Fraction(0)), sum(minus, Fraction(0))
    out = more - less
    if more == less:
        steps.append(("Both are the same, so nothing is left.", None))
    else:
        big, small = max(more, less), min(more, less)
        steps.append((f"There's more {'plus' if out > 0 else 'minus'}, so the result is {'positive' if out > 0 else 'negative'}. Take the smaller amount from the larger one.", _is(_signed([big, -small], points) if small else _tree(big, points), _tree(big - small, points))))
    return _tree(out, points), steps, "", None


def _bare(t) -> tuple[int, tuple, Fraction] | None:
    """How many minus signs a product has, the product without them, and its value then. Nothing if there's something else in it."""
    v = _leaf(t)
    if v is not None:
        minus = 0
        while t[0] == "neg":
            t, minus = t[1], minus + 1
        return minus, t, abs(v)
    if t[0] == "neg":
        found = _bare(t[1])
        return found and (found[0] + 1, *found[1:])
    if t[0] == "pow":
        base, times = _bare(t[1]), _leaf(t[2])
        if not base or times is None or times.denominator > 1 or not 0 <= times <= MAX_POWER or not times and not base[2]:
            return None
        k = int(times)
        return base[0] * k, ("pow", base[1], t[2]), _checked(base[2] ** k)
    if t[0] not in ("mul", "div"):
        return None
    found = [_bare(x) for x in t[1:]]
    if None in found:
        return None
    out = found[0][2]
    for _, _, v in found[1:]:
        if t[0] == "div" and not v:
            raise MathDomainError("You can't divide by zero.")
        out = _checked(out * v if t[0] == "mul" else out / v)
    return sum(m for m, _, _ in found), (t[0], *(x for _, x, _ in found)), out


def _checked(v: Fraction) -> Fraction:
    if v.numerator >= LIMIT or v.denominator >= LIMIT:
        raise MathLimitError("These numbers are too long to show every step.")
    return v


def signs(t) -> tuple:
    """The sign of a product, a quotient or a power, by counting the minus signs."""
    found, points = _bare(t), co.has_point(t)
    if not found:
        raise MathSyntaxError("This needs numbers with times and divided by between them.", hint="Try (-2)*3*(-4) or (-2)^5.")
    minus, plain, size = found
    if not size:
        return _tree(size, points), [("One of the numbers is 0, so the result is 0, with or without a minus.", None)], "", None
    odd = minus % 2 == 1
    if not minus:
        words = "There's no minus sign, so the result is positive."
    elif minus == 1:
        words = "There's one minus sign, so the result is negative."
    else:
        words = f"There are {minus} minus signs. " + ("That's an odd number: one is left over, so the result is negative." if odd else "That's an even number: they cancel in pairs, so the result is positive.")
    steps = [(words, None)]
    bottom = t
    while bottom[0] == "neg":
        bottom = bottom[1]
    if bottom[0] == "pow" and int(_leaf(bottom[2])) > 1 and _bare(bottom[1])[0]:
        steps.insert(0, (f"The minus is in the brackets, so it counts {int(_leaf(bottom[2]))} times.", None))
    if plain != _tree(size, points) or not minus:
        steps.append(("Calculate without the signs.", _is(plain, _tree(size, points))))
    out = -size if odd else size
    if odd:
        steps.append((f"Put the minus back: {_say(out, points)}.", None))
    return _tree(out, points), steps, "", None


def opposite(t) -> tuple:
    """The number on the other side of zero, just as far away."""
    v, points = _number(t), co.has_point(t)
    if not v:
        return _tree(v, points), [("0 is its own opposite.", None)], "", None
    size = _say(abs(v), points)
    here, there = ("left", "right") if v < 0 else ("right", "left")
    return _tree(-v, points), [(f"{_say(v, points)} is {size} to the {here} of 0. Its opposite is {size} to the {there}.", None)], "", None


def how_far(s, t) -> tuple:
    """How far two numbers are apart on the number line."""
    points = co.has_point(s) or co.has_point(t)
    a, b = sorted((_number(s), _number(t)))
    out, (one, two) = b - a, (_say(a, points), _say(b, points))
    if a == b:
        return _tree(out, points), [("It's the same number, so the distance is 0.", None)], "", None
    if a < 0 < b:
        words = f"{one} is {_say(-a, points)} to the left of 0, and {two} is {two} to the right. 0 is in between, so add the two ways."
        line = _signed([-a, b], points)
    elif a == 0 or b == 0:
        return _tree(out, points), [(f"One of them is 0, so it's how far the other one is from 0: {_say(out, points)}.", None)], "", None
    else:
        far, near = max(abs(a), abs(b)), min(abs(a), abs(b))
        words = f"Both are on the same side of 0, {_say(far, points)} and {_say(near, points)} away. So take the shorter way from the longer one."
        line = _signed([far, -near], points)
    return _tree(out, points), [(words, _is(line, _tree(out, points)))], "", None


def one_step(t) -> list[tuple] | None:
    """What to say about a single calculation in which a minus matters, such as 3 - 8 or -3*4. Nothing about any other one."""
    if t[0] == "add":
        vs = [_leaf(x) for x in t[1:]]
        if len(vs) != 2 or None in vs or any(v.denominator > 1 or abs(v) >= LIMIT for v in vs):
            return None
        double = t[2][0] == "neg" and t[2][1][0] == "neg"
        return walk(t)[1] if vs[0] < 0 or sum(vs) < 0 or double else None
    if t[0] == "neg" and t[1][0] == "neg" and t[1][1][0] == "num":
        return [(f"A minus in front of a number gives its opposite, and the opposite of -{t[1][1][1]} is {t[1][1][1]}.", None)]
    bottom = t[1] if t[0] == "neg" else t
    if bottom[0] not in ("mul", "div", "pow") or len(bottom) != 3 or None in (_leaf(bottom[1]), _leaf(bottom[2])) or _leaf(bottom[2]).denominator > 1 or _leaf(bottom[1]).denominator > 1:
        return None
    if bottom[0] == "pow" and (t[0] == "neg" or bottom[1][0] != "neg"):
        return None
    try:
        found = _bare(t)
    except (MathLimitError, MathDomainError):
        return None
    return signs(t)[1] if found and found[0] and found[2].denominator == 1 else None
