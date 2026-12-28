"""Marking a typed answer as math: ``1/2``, ``0.5`` and ``2/4`` are the same, and so are ``x + 3`` and ``3 + x``.

Mirrors ``web/assets/js/core/math/answer.js``. :func:`check_answer` compares a typed answer with an accepted one and
says ``right``, ``form`` (the right value, not written the way the question asks) or ``wrong``. What can be compared:

* numbers and expressions, exactly
* several answers in any order: ``2, -3`` or ``x = 2 or x = -3``
* values for several letters: ``x = 1, y = 2``
* equations: ``y = 2x + 1`` and ``2x - y = -1``
* inequalities and intervals: ``x > 3``, ``3 < x`` and ``(3, inf)``
* points ``(2, 3)``, matrices ``[[1, 2], [3, 4]]`` and sets ``{1, 2}``
* statements of logic: ``not p or not q`` and ``not (p and q)``
* answers in words: ``no solution``, ``all real numbers``, ``undefined``, ``true`` and ``false``
"""
from __future__ import annotations

import math
import re
from fractions import Fraction as Q

from ..errors import MathDomainError, MathError, MathSyntaxError
from .algebra import NEG_INF, _size, as_fraction, coefficients, factor_poly, merge_ranges, poly_gcd, poly_of, share_ranges, simplify
from .calculus import diff
from .expr import (INF, PI, Expr, div, evalf, expand, from_tree, has, is_int, is_num, letters, neg, num, same_value, split_coef,
                   sub, sym, tree_of, walk)
from .logic import LOGIC, is_inside, is_logic, same_statement
from .syntax import parse
from .trig import INVERSE

#: How an answer has to be written: any way, or in one of these forms.
FORMS = ("any", "simplest", "expanded", "factored", "scientific", "split", "joined", "general", "inside")


def _lone(t) -> str | None:
    return t[1] if t[0] == "sym" else None


def _split_pm(t) -> list:
    """``3 ± 2`` as two trees."""
    if t[0] == "pm":
        return [("add", t[1], t[2]), ("add", t[1], ("neg", t[2]))]
    for i in range(1, len(t)):
        if isinstance(t[i], tuple):
            parts = _split_pm(t[i])
            if len(parts) == 2:
                return [(*t[:i], p, *t[i + 1:]) for p in parts]
    return [t]


_FLIP = {"<": ">", ">": "<", "<=": ">=", ">=": "<="}


class _Read:
    """A tree as something that can be compared.

    ``kind``: ``word``, ``values`` (any order), ``letters`` (a value for each letter), ``equation``, ``range``, ``side``
    (an inequality in several letters), ``point`` (in order), ``grid``, or ``set`` (with pairs or sets in it).
    """

    def __init__(self, kind: str, data, letter: str | None = None):
        self.kind, self.data, self.letter = kind, data, letter


def _read(t) -> _Read:
    kind = t[0]
    if kind == "word":
        return _Read("word", t[1])
    if kind == "or":
        parts = [_read(p) for p in t[1:]]
        if all(p.kind == "range" for p in parts) and len({p.letter for p in parts}) == 1:
            rows = [r for p in parts for r in p.data]
            repeats = any(letters(e) for r in rows for e in r[:2])
            return _Read("range", rows if repeats else merge_ranges(rows), parts[0].letter)
        if all(p.kind == "letters" for p in parts):
            return _Read("cases", [p.data for p in parts])
        return _join(parts)
    if kind == "and":
        parts = [_read(p) for p in t[1:]]
        if all(p.kind == "range" for p in parts) and len({p.letter for p in parts}) == 1:
            out = parts[0].data
            for p in parts[1:]:
                out = share_ranges(out, p.data)
            return _Read("range", out, parts[0].letter)
        return _join(parts)
    if kind == "seq":
        return _join([_read(p) for p in t[1:]])
    if kind == "rel":
        return _relation(t)
    if kind == "group":
        inside = t[3:]
        if t[1] == "{" and any(p[0] == "group" or p == _EMPTY for p in inside):
            return _set(t)
        if t[1] == "{" and not inside:
            return _Read("word", _EMPTY[1])
        if t[1] == "{":
            return _Read("values", [e for p in inside for e in _values(p)])
        if t[1] == "[" and inside and all(r[0] == "group" and r[1] == "[" for r in inside):
            return _Read("grid", [[from_tree(v) for v in r[3:]] for r in inside])
        ends = [from_tree(v) for v in inside]
        if len(ends) == 2:
            return _Read("point", ends, t[1] + t[2])
        return _Read("point", ends, "()" if t[1] + t[2] in ("()", "[]") else t[1] + t[2])
    return _Read("values", _values(t))


_EMPTY = ("word", "no solution")   # how the empty set is read


def _set(t) -> _Read:
    """A set with pairs or other sets in it. Here, ``{1}`` and ``1`` are different."""
    if t == _EMPTY:
        return _Read("set", [])
    return _Read("set", [_set(p) for p in t[3:]]) if t[0] == "group" and t[1] == "{" else _read(t)


def _members(r: _Read) -> list[_Read]:
    """What is in a set, also when somebody leaves out the outer brackets around pairs."""
    if r.kind == "points":
        return [_Read("point", p, "()") for p in r.data]
    return r.data if r.kind == "set" else [r]


def _values(t) -> list[Expr]:
    return [from_tree(p) for p in _split_pm(t)]


def _join(parts: list[_Read]) -> _Read:
    """Parts with commas or ``or`` between them."""
    if all(p.kind == "values" for p in parts):
        names = {p.letter for p in parts if p.letter}
        if len(names) < 2:
            return _Read("values", [e for p in parts for e in p.data], min(names) if names else None)
        if all(p.letter and len(p.data) == 1 for p in parts) and len(names) == len(parts):
            return _Read("letters", {p.letter: p.data[0] for p in parts})
    if all(p.kind == "point" for p in parts):
        return _Read("points", [p.data for p in parts])
    raise MathSyntaxError("That mix of answers can't be read.", hint="Put commas between numbers, such as 2, -3.")


def _relation(t) -> _Read:
    ops, sides = t[1].split(" "), t[2:]
    if len(ops) == 1 and ops[0] == "=":
        a, b = sides
        for one, other in ((a, b), (b, a)):
            name = _lone(one)
            if name:
                vs = _values(other)
                if all(name not in letters(v) for v in vs):
                    return _Read("values", vs, name)
        return _Read("equation", sub(from_tree(a), from_tree(b)))
    if "=" in ops or "!=" in ops:
        a, b = sides[:2] if _lone(sides[0]) else sides[1::-1]
        if ops == ["!="] and _lone(a):
            v = from_tree(b)
            return _Read("range", [(NEG_INF, v, False, False), (v, INF, False, False)], _lone(a))
        raise MathSyntaxError("That mix of signs can't be read.")
    if len(ops) == 2 and _lone(sides[1]) and ops[0][0] == ops[1][0]:
        low, high, a, b = from_tree(sides[0]), from_tree(sides[2]), ops[0], ops[1]
        if a[0] == ">":
            low, high, a, b = high, low, b, a
        return _Read("range", [(low, high, len(a) == 2, len(b) == 2)], _lone(sides[1]))
    if len(ops) != 1:
        raise MathSyntaxError("That chain of signs can't be read.", hint="Write it like 1 < x <= 5.")
    op, (a, b) = ops[0], sides
    if not _lone(a) and _lone(b):
        a, b, op = b, a, _FLIP[op]
    name = _lone(a)
    right = from_tree(b)
    if name and not letters(right):
        return _Read("range", [(NEG_INF, right, False, op == "<=")] if op[0] == "<" else [(right, INF, op == ">=", False)], name)
    f = sub(from_tree(a), right)
    return _Read("side", (f if op[0] == "<" else neg(f), len(op) == 2))


# --- comparing ----------------------------------------------------------------

def _close(a: Expr, b: Expr, tolerance: float) -> bool:
    if same_value(a, b):
        return True
    if not tolerance or letters(a) or letters(b) or has(a, "#i") or has(b, "#i"):
        return False
    try:
        x, y = evalf(a), evalf(b)
    except MathError:
        return False
    return abs(x - y) <= tolerance * (1 + 1e-9)


def _same_group(a: list, b: list, tolerance: float) -> bool:
    """The same values in any order. A repeated one counts once."""
    def once(vs: list) -> list:
        out: list = []
        for v in vs:
            if not any(same_value(v, w) for w in out):
                out.append(v)
        return out
    a, b = once(a), once(b)
    if len(a) != len(b):
        return False
    rest = list(b)
    for v in a:
        found = next((w for w in rest if _close(v, w, tolerance)), None)
        if found is None:
            return False
        rest.remove(found)
    return True


def _same_row(a: list, b: list, tolerance: float) -> bool:
    return len(a) == len(b) and all(_close(x, y, tolerance) for x, y in zip(a, b))


def _times(a: Expr, b: Expr) -> Q | None:
    """``k`` with ``a = k*b`` for a plain number k that isn't 0."""
    a, b = expand(a), expand(b)
    lead = a.args[-1] if a.kind == "+" else a
    c, rest = split_coef(lead)
    for t in b.args if b.kind == "+" else (b,):
        d, other = split_coef(t)
        if other.key == rest.key and d and c:
            k = c / d
            return k if same_value(a, expand(num(k) * b)) else None
    return None


def _same_ranges(a: list, b: list, tolerance: float) -> bool:
    return len(a) == len(b) and all(p[2] == q[2] and p[3] == q[3] and _end(p[0], q[0], tolerance) and _end(p[1], q[1], tolerance) for p, q in zip(a, b))


def _end(a: Expr, b: Expr, tolerance: float) -> bool:
    if has(a, "#inf") or has(b, "#inf"):
        return a.key == b.key
    return _close(a, b, tolerance)


def _as_range(r: _Read) -> list | None:
    if r.kind == "range":
        return r.data
    if r.kind == "point" and len(r.data) == 2 and r.letter:
        return [(r.data[0], r.data[1], r.letter[0] == "[", r.letter[1] == "]")]
    return None


def _turning(e: Expr) -> tuple[float, Q] | None:
    """``pi/6 + 2pi*n`` as its start and its step, both in half turns."""
    names = letters(e)
    if len(names) != 1 or names[0] not in ("k", "m", "n"):
        return None
    cs = coefficients(expand(e), names[0])
    step = simplify(div(cs[1], PI)) if cs and len(cs) == 2 else None
    if step is None or not is_num(step) or letters(cs[0]):
        return None
    return evalf(cs[0]) / math.pi, abs(step.args[0])


def _same_turns(a: list, b: list) -> bool:
    """Whether two lists describe the same angles, or the same stretches of angles: ``5pi/3 + 2pi*n`` is ``-pi/3 + 2pi*n``."""
    rows = []
    for row in (*a, *b):
        ends = [_turning(e) for e in row[:2]]
        if None in ends or ends[0][1] != ends[-1][1]:
            return False
        rows.append((*ends[0], (round((ends[-1][0] - ends[0][0]) * 1e6), *row[2:])))
    whole = Q(math.lcm(*(step.numerator for _, step, _ in rows)), math.gcd(*(step.denominator for _, step, _ in rows)))
    if sum(whole / step for _, step, _ in rows) > 400:
        return False
    found = [{(round(((start + k * float(step)) / float(whole) % 1) * 1e9) % 10 ** 9, kind) for start, step, kind in part for k in range(int(whole / step))}
             for part in (rows[:len(a)], rows[len(a):])]
    return all(any(((place + d) % 10 ** 9, kind) in other for d in (0, 1, -1)) for one, other in (found, found[::-1]) for place, kind in one)


def _same(typed: _Read, wanted: _Read, tolerance: float) -> bool:
    a, b = typed, wanted
    if a.kind == "word" or b.kind == "word":
        if a.kind == b.kind:
            return a.data == b.data
        r = _as_range(a if b.kind == "word" else b)
        word = b.data if b.kind == "word" else a.data
        return word == "all real numbers" and bool(r) and len(r) == 1 and r[0][0].key == NEG_INF.key and r[0][1].key == "#inf"
    if "set" in (a.kind, b.kind):
        if any(r.kind not in ("set", "point", "points") for r in (a, b)):
            return False
        x, y = _members(a), _members(b)
        return all(any(_same(p, q, tolerance) for q in y) for p in x) and all(any(_same(p, q, tolerance) for p in x) for q in y)
    if a.kind == "point" and b.kind == "point" and a.letter == b.letter:
        return _same_row(a.data, b.data, tolerance)
    if a.kind == "points" and b.kind == "points":
        return len(a.data) == len(b.data) and all(any(_same_row(p, q, tolerance) for q in b.data) for p in a.data) and all(
            any(_same_row(p, q, tolerance) for p in a.data) for q in b.data)
    if "range" in (a.kind, b.kind):
        x, y = _as_range(a), _as_range(b)
        if a.letter and b.letter and a.kind == b.kind and a.letter != b.letter:
            return False
        return x is not None and y is not None and (_same_ranges(x, y, tolerance) or _same_turns(x, y))
    if a.kind == "values" and b.kind == "values":
        if a.letter and b.letter and a.letter != b.letter:
            return _same_equation(a, b)
        return _same_group(a.data, b.data, tolerance) or _same_turns([(e,) for e in a.data], [(e,) for e in b.data]) or _same_equation(a, b)
    if b.kind == "letters":
        names = sorted(b.data)
        if a.kind == "letters":
            return sorted(a.data) == names and all(_close(a.data[n], b.data[n], tolerance) for n in names)
        return a.kind == "point" and a.letter == "()" and _same_row(a.data, [b.data[n] for n in names], tolerance)
    if a.kind == "letters" and b.kind == "point" and b.letter == "()":
        return _same_row([a.data[n] for n in sorted(a.data)], b.data, tolerance)
    if a.kind == "cases" or b.kind == "cases":
        if a.kind != b.kind or len(a.data) != len(b.data):
            return False
        return all(any(_same(_Read("letters", p), _Read("letters", q), tolerance) for q in b.data) for p in a.data) and all(
            any(_same(_Read("letters", p), _Read("letters", q), tolerance) for p in a.data) for q in b.data)
    if a.kind == "side" and b.kind == "side":
        k = _times(a.data[0], b.data[0])
        return k is not None and k > 0 and a.data[1] == b.data[1]
    if a.kind == "grid" and b.kind == "grid":
        return len(a.data) == len(b.data) and all(_same_row(p, q, tolerance) for p, q in zip(a.data, b.data))
    return _same_equation(a, b)


def _same_equation(a: _Read, b: _Read) -> bool:
    """Equations in several letters. One in a single letter has to be solved, so ``2x = 10`` is not ``x = 5``."""
    def flat(r: _Read) -> Expr | None:
        if r.kind == "equation":
            return r.data
        return sub(sym(r.letter), r.data[0]) if r.kind == "values" and r.letter and len(r.data) == 1 else None
    x, y = flat(a), flat(b)
    if x is None or y is None:
        return False
    if a.kind == "values" and b.kind == "values" and a.letter == b.letter:
        return False
    if len(letters(y)) < 2 and b.kind == "values":
        return False
    return _times(x, y) is not None


# --- the way it is written ----------------------------------------------------

def _whole(t) -> int | None:
    if t[0] == "neg":
        v = _whole(t[1])
        return None if v is None else -v
    return int(t[1]) if t[0] == "num" and "." not in t[1] else None


def _is_simplest(t) -> bool:
    """Nothing left to work out: like terms collected, fractions reduced, no square factors under a root."""
    kind = t[0]
    if kind in ("num", "sym", "const", "word"):
        return True
    if kind == "mixed":
        n, d = int(t[2]), int(t[3])
        return 0 < n < d and math.gcd(n, d) == 1
    if kind == "add":
        seen = set()
        for x in t[1:]:
            v = from_tree(x)
            rest = split_coef(v)[1].key
            if rest in seen or v.key == "0":
                return False
            seen.add(rest)
        return all(_is_simplest(x) for x in t[1:])
    if kind == "neg":
        return t[1][0] != "neg" and _is_simplest(t[1])
    if kind == "mul":
        parts = [x for x in t[1:]]
        numbers = [x for x in parts if not letters(from_tree(x))]
        if sum(1 for x in numbers if is_num(from_tree(x))) > 1 or any(from_tree(x).key in ("0", "1", "-1") for x in numbers):
            return False
        bases = []
        for x in parts:
            v = from_tree(x)
            if v.kind == "^" and is_num(v.args[1]) and v.args[1].args[0].denominator > 1 and is_num(v.args[0]):
                bases.append("root")  # two number roots belong under one
            elif v.kind == "^" and is_num(v.args[1]) and v.args[1].args[0].denominator > 1:
                bases.append("root " + v.args[0].key)  # x*sqrt(x) is fine
            elif letters(v):
                bases.append(v.args[0].key if v.kind == "^" else v.key)
        return len(set(bases)) == len(bases) and all(_is_simplest(x) for x in parts)
    if kind == "div":
        a, b = from_tree(t[1]), from_tree(t[2])
        if b.key in ("1", "-1") or a.key == "0" or (_whole(t[2]) or 0) < 0:
            return False
        ca, cb = _content(a), _content(b)
        if ca.denominator != 1 or cb.denominator != 1 or math.gcd(ca.numerator, cb.numerator) != 1:
            return False
        if not letters(b) and not is_num(b):  # a root below the line
            return False
        names = letters(b)
        if len(names) == 1 and letters(a) == names:
            p, q = poly_of(a, names[0]), poly_of(b, names[0])
            if p and q and len(poly_gcd(p, q)) > 1:
                return False
        elif names and letters(a):
            for n in names:
                p, q = coefficients(a, n), coefficients(b, n)
                if p and q and p[0].key == "0" and q[0].key == "0":
                    return False
        return _is_simplest(t[1]) and _is_simplest(t[2])
    if kind == "pow":
        v = from_tree(t)
        if letters(from_tree(t[1])) and (from_tree(t[1]).kind == "*" or (_whole(t[2]) or 0) < 0):
            return False  # (2x)^3 is 8x^3, and x^-2 is 1/x^2
        return not is_num(v) and _is_simplest(t[1]) and not (t[1][0] == "pow") and from_tree(t[2]).key not in ("0", "1")
    if kind == "call":
        v = from_tree(t)
        if t[1] in ("sqrt", "cbrt", "root"):
            if is_num(v) or v.kind == "*" and any(is_num(f) for f in v.args) or v.kind != "^" and v.kind != "*":
                return False
            index = {"sqrt": 2, "cbrt": 3}.get(t[1]) or _whole(t[3]) or 0
            inside = from_tree(t[2])
            for f in inside.args if inside.kind == "*" else (inside,):  # sqrt(x^3) is x*sqrt(x)
                if f.kind == "^" and is_int(f.args[1]) and abs(f.args[1].args[0]) >= index:
                    return False
            return _is_simplest(t[2])
        if t[1] in ("sec", "csc") and v.kind == "^":  # kept as 1/cos and 1/sin
            return all(_is_simplest(x) for x in t[2:])
        if t[1] in (*_WAVES, *INVERSE) and not any(f.kind == "f" for f in walk(simplify(v))):  # asin(1/2) is pi/6
            return False
        return not is_num(v) and v.kind in "f*" and all(_is_simplest(x) for x in t[2:])
    if kind == "rel":
        return all(_is_simplest(x) for x in t[2:])
    if kind in ("seq", "or", "and"):
        return all(_is_simplest(x) for x in t[1:])
    if kind == "group":
        return all(_is_simplest(x) for x in t[3:])
    if kind == "pm":
        return all(x == ("num", "0") or _is_simplest(x) for x in t[1:])
    return False


def _content(e: Expr) -> Q:
    top, low = 0, 1
    for t in e.args if e.kind == "+" else (e,):
        c = split_coef(t)[0]
        top = math.gcd(top, c.numerator)
        low = low * c.denominator // math.gcd(low, c.denominator)
    return Q(top, low)


def _is_expanded(t) -> bool:
    if t[0] == "pow" and from_tree(t[1]).kind == "+":
        return False
    if t[0] == "mul" and any(from_tree(x).kind == "+" for x in t[1:]):
        return False
    if t[0] == "div" and from_tree(t[1]).kind == "+" and _is_expanded(t[1]):
        return _is_simplest(t)
    if t[0] in ("rel", "add", "neg", "mul", "seq", "or", "group"):
        return _is_simplest(t) and all(_is_expanded(x) for x in t[1:] if isinstance(x, tuple))
    return _is_simplest(t)


def _factors(t) -> list:
    if t[0] == "mul":
        return [f for x in t[1:] for f in _factors(x)]
    if t[0] == "neg":
        return [("num", "-1"), *_factors(t[1])]
    if t[0] == "pow" and (_whole(t[2]) or 0) > 0:
        return _factors(t[1])
    return [t]


def _is_factored(t) -> bool:
    """A product of factors that can't be split further, with every common number in front."""
    if t[0] == "rel":
        return all(_is_factored(x) for x in t[2:])
    if t[0] == "div":
        return _is_factored(t[1]) and _is_factored(t[2])
    for f in _factors(t):
        v = from_tree(f)
        if v.kind != "+":
            continue
        if _content(v) != 1:
            return False
        names = letters(v)
        if len(names) == 1:
            p = poly_of(v, names[0])
            if p:
                _, fs = factor_poly(p)
                if len(fs) != 1 or fs[0][1] != 1:
                    return False
        else:
            for n in names:
                cs = coefficients(v, n)
                if cs and cs[0].key == "0":
                    return False
            from .algebra import factor
            if factor(v).kind != "+":
                return False
    return True


def _is_scientific(t) -> bool:
    """``4.2*10^-4``: a decimal from 1 up to 10, times a power of ten."""
    if t[0] == "rel":
        return t[1] == "=" and any(_is_scientific(x) for x in t[2:])
    if t[0] == "neg":
        return _is_scientific(t[1])
    if t[0] == "mul" and len(t) == 3:
        return t[1][0] == "num" and 1 <= Q(t[1][1]) < 10 and _is_scientific(t[2])
    return t[0] == "pow" and t[1] == ("num", "10") and _whole(t[2]) is not None


def _is_log(t) -> bool:
    return t[0] == "call" and t[1] in ("ln", "log")


_WAVES = ("sin", "cos", "tan", "sec", "csc", "cot")


def _waves(t) -> int:
    """How many functions of an angle are written down."""
    return (t[0] == "call" and t[1] in _WAVES) + sum(_waves(x) for x in t if isinstance(x, tuple))


def _is_wave(t) -> bool:
    return t[0] == "call" and t[1] in _WAVES and bool(letters(from_tree(t)))


def _has_wave(t) -> bool:
    return _is_wave(t) or any(_has_wave(x) for x in t if isinstance(x, tuple))


def _is_joined(t) -> bool:
    """One logarithm, or one function of an angle with a number in front."""
    if t[0] == "neg":
        return _is_joined(t[1]) and _has_wave(t)
    if t[0] in ("mul", "div"):
        with_wave = [x for x in t[1:] if _has_wave(x)]
        return len(with_wave) == 1 and _is_joined(with_wave[0]) and (t[0] == "mul" or _has_wave(t[1])) and not any(letters(from_tree(x)) for x in t[1:] if x not in with_wave)
    return _is_log(t) or _is_wave(t)


def _is_split(t) -> bool:
    """Nothing is left to take apart.

    No logarithm holds a product, a quotient, a power or a root, and none has a value of its own, such as ``log(100)``. No two
    functions of an angle are multiplied or divided, and none is raised to a power.
    """
    if _is_wave(t):
        return True
    if t[0] in ("mul", "div") and sum(map(_has_wave, t[1:])) > 1 or t[0] == "div" and _has_wave(t[2]) or t[0] == "pow" and _has_wave(t[1]):
        return False
    if _is_log(t):
        inside = from_tree(t[2])
        return inside.kind not in "*^" and not (inside.kind == "n" and inside.args[0].denominator > 1) and from_tree(t).kind == "f"
    return all(_is_split(x) for x in t if isinstance(x, tuple))


def _terms(t) -> list:
    """What is added up at the top of a tree."""
    if t[0] == "add":
        return [x for part in t[1:] for x in _terms(part)]
    return _terms(t[1]) if t[0] == "neg" else [t]


def _is_apart(t) -> bool:
    """Partial fractions: each bottom is a factor or a power of one, and each top has a smaller degree than the factor."""
    if t[0] == "rel":
        return all(_is_apart(x) for x in t[2:])
    for term in _terms(t):
        top, low = as_fraction(from_tree(term))
        names = letters(low)
        if len(names) != 1:
            continue
        p, q = poly_of(top, names[0]), poly_of(low, names[0])
        if p and q:
            factors = factor_poly(q)[1]
            if len(factors) > 1 or len(p) >= len(factors[0][0]):
                return False
    return True


def _is_longer(t) -> bool:
    """Whether an identity makes it shorter, such as ``1 - sin(x)^2``."""
    if t[0] in ("rel", "or", "and", "seq", "group", "pm"):
        return any(_is_longer(x) for x in t if isinstance(x, tuple))
    e = from_tree(t)
    short = simplify(e)
    return _size(short) < _size(e) or _waves(tree_of(short)) < _waves(t)


def _is_statement(got, want) -> bool:
    """Whether two answers are compared as statements that are true or false. ``a or b`` alone is a choice of two values."""
    return is_logic(got) and is_logic(want) and any(_has_logic(t) for t in (got, want))


def _has_logic(t) -> bool:
    return t[0] in LOGIC and (t[0] != "or" or any(_has_logic(x) for x in t[1:]))


def in_form(t, form: str) -> bool:
    """Whether a tree is written in ``form`` (one of :data:`FORMS`)."""
    if form == "simplest":
        return _is_simplest(t) and not (_has_wave(t) and _is_longer(t))
    if form == "expanded":
        return _is_expanded(t)
    if form == "factored":
        return _is_factored(t)
    if form == "scientific":
        return _is_scientific(t)
    if form == "split":
        return _is_split(t) and (t[0] in ("group", "seq", "or") or _is_apart(t))
    if form == "joined":
        return _is_joined(t)
    if form == "general":
        return ("sym", "C") in _terms(t)
    if form == "inside":
        return is_inside(t)
    return True


def _lower(t):
    if t[0] == "sym":
        return ("sym", t[1].lower())
    return tuple(_lower(x) if isinstance(x, tuple) else x for x in t)


def _has_capital(t) -> bool:
    if t[0] == "sym":
        return t[1] != t[1].lower()
    return any(_has_capital(x) for x in t if isinstance(x, tuple))


def _wants_list(t) -> bool:
    return t[0] in ("seq", "group", "or") or t[0] == "rel" and any(_wants_list(x) for x in t[2:])


#: ``f(x) =``, ``f(3) =``, ``f(g(x)) =`` or ``f^-1(x) =`` in front of an answer.
_NAMED = re.compile(r"^\s*[fghFGH]\s*(?:\^\s*\(?\s*-\s*1\s*\)?|\u207b\u00b9)?\s*\(\s*(?:[a-z]|-?\s*[0-9.]+(?:/[0-9]+)?|[fgh]\s*\(\s*(?:[a-z]|-?\s*[0-9.]+(?:/[0-9]+)?)\s*\))\s*\)\s*=(?!=)")


def _general(got, want) -> str:
    """Two antiderivatives: ``right`` when their slopes agree and the typed one has a constant of any name, ``form`` without one.

    So ``ln(5x) + c`` is ``ln(x) + C``.
    """
    reads = [_read(_lower(t)) for t in (got, want)]
    if any(r.kind != "values" or len(r.data) != 1 for r in reads):
        return "wrong"
    a, b = reads[0].data[0], reads[1].data[0]
    names = letters(sub(b, sym("c")))
    extra = [n for n in letters(a) if n not in names]
    if len(extra) > 1 or any(not same_value(diff(a, x), diff(b, x)) for x in names):
        return "wrong"
    return "right" if extra and not letters(diff(a, extra[0])) else "wrong" if extra else "form"


def check_answer(typed: str, accepted: str, form: str = "any", tolerance: float = 0) -> str:
    """``right``, ``form`` or ``wrong``. Raises :class:`MathSyntaxError` when ``typed`` can't be read."""
    typed, accepted = _NAMED.sub("", typed), _NAMED.sub("", accepted)
    want = parse(accepted)
    got = parse(typed, thousands=not _wants_list(want))
    if not _has_capital(want):
        got = _lower(got)
    try:
        if form == "general":
            return _general(got, want)
        if _is_statement(got, want):
            return ("right" if in_form(got, form) else "form") if same_statement(got, want) else "wrong"
        if not _same(_read(got), _read(want), tolerance):
            return "wrong"
        return "right" if in_form(got, form) else "form"
    except MathDomainError:  # such as 1/0: readable, and never the answer
        return "wrong"


def best_check(typed: str, accept: list[str], form: str = "any", tolerance: float = 0) -> str:
    """The best of :func:`check_answer` over several accepted answers."""
    best = "wrong"
    trouble = None
    for a in accept:
        try:
            found = check_answer(typed, a, form, tolerance)
        except MathError as err:
            trouble = err
            continue
        if found == "right":
            return found
        if found == "form":
            best = found
    if trouble and best == "wrong":
        raise trouble
    return best


def answer_problem(accepted: str, form: str = "any") -> str | None:
    """Why an accepted answer can't be used in a question, or None. The same words in Python and JavaScript."""
    try:
        t = parse(_NAMED.sub("", accepted))
        if not (_has_logic(t) and is_logic(t)):
            _read(t)
        if form != "any" and not in_form(t, form):
            return {"simplest": "is not in its simplest form", "expanded": "is not multiplied out", "factored": "is not fully factored",
                    "scientific": "is not in scientific notation", "split": "can still be taken apart", "joined": "is not written as one function", "general": "needs + C",
                    "inside": "has a not in front of a bracket, or an arrow"}[form]
    except MathError as err:
        return "can't be read as math: " + err.message
    return None


__all__ = ["FORMS", "answer_problem", "best_check", "check_answer", "in_form"]
