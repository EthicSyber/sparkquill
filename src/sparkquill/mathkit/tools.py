"""Every math tool by name: ``run("solve(2x + 3 = 11)")``. Mirrors ``web/assets/js/core/math/tools.js``.

A tool gets values, not text: an :class:`Expr`, a list, a :class:`SetOf`, a :class:`Rel` or a tree of logic. It gives back a
value, or an :class:`Answer` when there is more to say (steps, a table, a note). ``web/assets/js/core/math/catalog.js`` (names,
signatures, summaries and examples) is generated from :data:`TOOLS` by ``scripts/make_fixtures.py``.
"""
from __future__ import annotations

import itertools
import math
import re
from dataclasses import dataclass, field
from fractions import Fraction as Q
from typing import Any, Callable

from ..errors import MathDomainError, MathError, MathLimitError, MathShapeError, MathSyntaxError, MathUnsolvedError
from . import algebra as al
from . import bases as bs
from . import bends as be
from . import calculus as ca
from . import chance as pr
from . import codes as cd
from . import conics
from . import estimates as es
from . import columns as co
from . import connections as cn
from . import counting as ct
from . import data as da
from . import derivatives as de
from . import diffeq as dq
from . import distributions as di
from . import endless as en
from . import fields as fi
from . import families as fm
from . import flows as fl
from . import gaps as gg
from . import guesses as gu
from . import hypotheses as hy
from . import insides as gi
from . import integrals as it
from . import limits as li
from . import locks as lk
from . import logic as lo
from . import moves as mv
from . import nearness as nn
from . import networks as ne
from . import relations as links
from . import machines as mc
from . import matrix as mx
from . import measures as me
from . import numbers as nt
from . import parts as pt, ratios as ra, signs as sg, tenths as te
from . import peaks as pk
from . import perpendicular as pp
from . import rings as ri
from . import roots as ro
from . import rounding as rd
from . import samples as sa
from . import series as se
from . import shape as sh
from . import space as sp
from . import stepping as mo
from . import spans as sn
from . import stretches as st
from . import strict as sx
from . import surfaces as sf
from . import symmetry as gr
from . import systems as sy
from . import totals as tt
from . import triangle as tri
from . import trig as tr
from . import vectors as vec
from . import volumes as vo
from . import wholes as wh
from .algebra import number_tree, simplify
from .expr import (HALF, I, INF, MINUS, ONE, PI, TWO, ZERO, Expr, add, compile_real, decimal, div, evalf, expand, fn, from_tree, has, is_int, is_num,
                   is_zero, letters, mul, neg, num, parts_of, power, same_value, sub, subs, sym, terms_of,
                   tree_of, walk)
from .precise import fine
from .syntax import BACK, DEFINES, SLOPE, MAX_MATH, parse, plain_input, to_tex, to_text


@dataclass(frozen=True)
class SetOf:
    items: tuple

    @staticmethod
    def of(values) -> "SetOf":
        out: dict[str, Any] = {}
        for v in values:
            out.setdefault(to_text(tree(v)), v)
        return SetOf(tuple(out[k] for k in sorted(out, key=lambda k: _place(out[k]))))


def _place(v) -> tuple:
    """Numbers come first, then letters, then pairs by their parts, then sets by their size."""
    if isinstance(v, Expr) and not letters(v) and not has(v, "#i"):
        return (0, evalf(v), "")
    if isinstance(v, SetOf):
        return (3, len(v.items), tuple(_place(x) for x in v.items))
    if isinstance(v, list):
        return (2, len(v), tuple(_place(x) for x in v))
    return (1, 0.0, to_text(tree(v)))


def _member(v):
    """A member of a set as a tree. A pair has round brackets there, also inside another pair."""
    if isinstance(v, list) and len(v) > 1:
        return ("group", "(", ")", *map(_member, v))
    return tree(v)


@dataclass(frozen=True)
class Rel:
    op: str
    left: Expr
    right: Expr


@dataclass
class Answer:
    value: Any
    steps: list = field(default_factory=list)   # (words, tree or None)
    note: str = ""
    table: dict | None = None                   # {"head": [...], "rows": [[...]]}


@dataclass(frozen=True)
class Result:
    """What :func:`run` gives back. ``to_dict()`` is what the website and the fixtures use."""

    typed: Any
    value: Any
    steps: list
    note: str
    table: dict | None

    @property
    def tree(self):
        return tree(self.value)

    @property
    def text(self) -> str:
        return to_text(self.tree)

    @property
    def tex(self) -> str:
        return to_tex(self.tree)

    @property
    def decimal(self) -> str:
        """The value as a decimal, when that says more than the exact one."""
        return _decimals(self.value)

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"typed": to_tex(self.typed), "text": self.text, "tex": self.tex}
        if self.decimal:
            out["decimal"] = self.decimal
        if self.steps:
            out["steps"] = [{"say": s, **({"text": to_text(t), "tex": to_tex(t)} if t else {})} for s, t in self.steps]
        if self.note:
            out["note"] = self.note
        if self.table:
            out["table"] = self.table
        return out


def _complex_decimals(v: Expr) -> str:
    try:
        parts = [simplify(p) for p in parts_of(v)]
    except MathError:
        return ""
    if not any(_decimals(p) for p in parts):
        return ""
    re, im = (_decimals(p) or str(p) for p in parts)
    size = im.lstrip("-")
    size = "i" if size == "1" else size + "i"
    minus = im.startswith("-")
    return ("-" if minus else "") + size if re == "0" else f"{re} {'-' if minus else '+'} {size}"


def _decimals(v) -> str:
    if isinstance(v, al.Solutions) and v.ranges is None and v.exact:
        parts = [_decimals(e) or str(e) for e in v.exact]
        return ", ".join(parts) if any(_decimals(e) for e in v.exact) else ""
    if isinstance(v, list) and v and all(isinstance(e, Expr) for e in v) and any(_decimals(e) for e in v):
        return ", ".join(_decimals(e) or str(e) for e in v)
    if not isinstance(v, Expr) or letters(v) or has(v, "#inf") or is_int(v):
        return ""
    if has(v, "#i"):
        return _complex_decimals(v)
    try:
        return decimal(evalf(v))
    except MathError:
        return ""


# --- values and trees ---------------------------------------------------------

def tree(v):
    """Any value as a tree."""
    if isinstance(v, Expr):
        return tree_of(v)
    if isinstance(v, tuple):
        return v
    if isinstance(v, bool):
        return ("word", "true" if v else "false")
    if isinstance(v, int):
        return tree_of(num(v))
    if isinstance(v, float):
        return number_tree(decimal(v))
    if isinstance(v, str):
        return ("word", v)
    if isinstance(v, list):
        return ("group", "[", "]", *(tree(x) for x in v))
    if isinstance(v, SetOf):
        return ("group", "{", "}", *(_member(x) for x in v.items))
    if isinstance(v, Rel):
        return ("rel", v.op, tree(v.left), tree(v.right))
    if isinstance(v, al.Solutions):
        return v.tree()
    raise MathSyntaxError("That value can't be written as math.")


_LOGIC = lo.LOGIC


def value_of(t):
    """The value of a tree, with every tool in it worked out."""
    kind = t[0]
    if kind == "group":
        items = [value_of(x) for x in t[3:]]
        return SetOf.of(items) if t[1] == "{" else items
    if kind == "rel":
        ops = t[1].split(" ")
        if len(ops) > 1:
            return t  # a chain such as 1 < x <= 3, for solve
        return Rel(ops[0], _number(t[2]), _number(t[3]))
    if kind == "word" or kind in _LOGIC:
        return t
    if kind == "call" and t[1] in BY_NAME:
        v = _call(t).value
        return from_tree(tree(v)) if isinstance(v, (int, float)) and not isinstance(v, bool) else v
    if (size := _size(t)) is not None:
        return size
    if kind in ("add", "mul", "neg", "pow", "div"):
        kids = [value_of(x) for x in t[1:]]
        if any(isinstance(k, list) for k in kids):
            return _matrix_sum(kind, kids)
    return _number(t)


def _size(t) -> Expr | None:
    """The length of a vector between bars, ``|[3, 4]|``, or nothing for anything else."""
    if t[0] != "call" or t[1] != "abs" or not _has_list(t[2]):
        return None
    v = value_of(t[2])
    return mx.norm(mx.vector(v)) if isinstance(v, list) else None


def _has_list(t) -> bool:
    return t[0] == "group" or t[0] != "call" and any(_has_list(x) for x in t[1:] if isinstance(x, tuple))


def _number(t) -> Expr:
    """The expression a tree stands for, with tools inside it worked out first."""
    def clean(x):
        if x[0] in ("num", "mixed", "sym", "const", "word"):
            return x
        if x[0] == "call" and x[1] in BY_NAME:
            return tree(_call(x).value)
        if (size := _size(x)) is not None:
            return ("value", size)
        return tuple(clean(y) if isinstance(y, tuple) else y for y in x)
    return from_tree(clean(t))


def _matrix_sum(kind: str, kids: list):
    """Signs between matrices and vectors."""
    def grid(v):
        return isinstance(v, list) and v and isinstance(v[0], list)
    if kind == "neg":
        kids, kind = [MINUS, kids[0]], "mul"
    if kind == "div":
        if isinstance(kids[1], list):
            raise MathShapeError("You can't divide by a matrix.", hint="Multiply by its inverse: A*inv(B).")
        kids, kind = [kids[0], power(kids[1], MINUS)], "mul"
    if kind == "pow":
        if not grid(kids[0]) or not isinstance(kids[1], Expr) or not is_int(kids[1]):
            raise MathShapeError("Only a square matrix can have a power, and the power must be a whole number.")
        return mx.mat_pow(kids[0], kids[1].args[0].numerator)
    out = kids[0]
    for v in kids[1:]:
        if kind == "add":
            if not isinstance(out, list) or not isinstance(v, list):
                raise MathShapeError("A number and a matrix can't be added.")
            out = mx.mat_add(out, v) if grid(out) and grid(v) else mx.mat_add([mx.vector(out)], [mx.vector(v)])[0]
        elif isinstance(out, Expr) and isinstance(v, Expr):
            out = mul(out, v)
        elif isinstance(out, Expr) or isinstance(v, Expr):
            c, m = (out, v) if isinstance(out, Expr) else (v, out)
            out = mx.scale(c, mx.check(m)) if grid(m) else mx.scale(c, [mx.vector(m)])[0]
        elif grid(out) and grid(v):
            out = mx.mat_mul(mx.check(out), mx.check(v))
        elif grid(out):
            out = [r[0] for r in mx.mat_mul(mx.check(out), [[x] for x in mx.vector(v)])]
        else:
            raise MathShapeError("Use dot(a, b) or cross(a, b) to multiply two vectors.")
    return out


# --- checking arguments -------------------------------------------------------

def _as_expr(v):
    """What another tool wrote in its own way, as an expression again."""
    return from_tree(v) if isinstance(v, tuple) and v and v[0] in ("num", "add", "neg", "mul", "div", "pow", "call") else v


def _expr(v, what: str = "an expression") -> Expr:
    if not isinstance(v, Expr):
        raise MathSyntaxError(f"This needs {what}.")
    return v


def _int(v, what: str = "a whole number") -> int:
    if not isinstance(v, Expr) or not is_int(v):
        raise MathDomainError(f"This needs {what}.", hint="Only whole numbers work here.")
    return v.args[0].numerator


def _float(v) -> float:
    if not isinstance(v, Expr) or letters(v):
        raise MathDomainError("This needs a number.")
    return evalf(v)


def _letter(v) -> str:
    if not isinstance(v, Expr) or v.kind != "s":
        raise MathSyntaxError("This needs a letter, such as x.")
    return v.name


def _of(e: Expr, v=None) -> str:
    return _letter(v) if v is not None else al.pick_letter(e)


def _data(args) -> list[Expr]:
    """Values given one by one or as one list."""
    vs = args[0] if len(args) == 1 and isinstance(args[0], list) else list(args)
    if not vs or not all(isinstance(v, Expr) for v in vs):
        raise MathShapeError("This needs a list of numbers, such as 2, 4, 9.")
    return vs


def _numbers(args) -> list[Expr]:
    vs = _data(args)
    if any(letters(v) for v in vs):
        raise MathDomainError("This needs numbers, not letters.")
    return vs


def _set(v) -> SetOf:
    if isinstance(v, SetOf):
        return v
    if isinstance(v, tuple) and v == ("word", "no solution"):
        return SetOf(())
    raise MathSyntaxError("This needs a set, such as {1, 2, 3}.")


def _point(v) -> list[Expr]:
    return mx.vector(v)


def _mean(vs: list[Expr]) -> Expr:
    return simplify(div(add(*vs), num(len(vs))))


# --- the tools ----------------------------------------------------------------

def t_simplify(e):
    if not isinstance(e, Expr):
        return e
    out = simplify(e)
    steps, note = al.cancel_steps(e)
    if steps and steps[-1][1] != tree_of(out):
        steps.append(("Write it as short as possible.", tree_of(out)))
    return Answer(out, steps, note)


def t_splitlogs(e):
    return _logs_tool(e, al.split_logs)


def t_joinlogs(e):
    return _logs_tool(e, al.join_logs)


def _logs_tool(e, change):
    e = _expr(e)
    if not any(al.log_parts(k) for k in al.walk(e)):
        raise MathUnsolvedError("There is no logarithm in this.", hint="An example: splitlogs(ln(x^2/y)) or joinlogs(2ln(x) - ln(y)).")
    out, steps = change(e)
    names = letters(out)
    note = "This is true wherever everything inside a logarithm is above 0." if names and steps else ""
    return Answer(out, steps, note if steps else "There is nothing to change here.")


def t_decimal(e, digits=None):
    n = _int(digits) if digits is not None else 10
    if not 1 <= n <= 15:
        raise MathLimitError("A decimal has from 1 to 15 figures here.")
    return number_tree(decimal(_float(e), n))


def t_scientific(e, digits=None):
    n = _int(digits) if digits is not None else 15
    if not 1 <= n <= 15:
        raise MathLimitError("A decimal has from 1 to 15 figures here.")
    e = _expr(e)
    x = _float(e)
    if x == 0:
        raise MathDomainError("Zero has no first figure, so it can't be written this way.")
    text = decimal(abs(x), n)
    if digits is None and not (is_num(e) and Q(text) == abs(e.args[0])):
        text = decimal(abs(x))
    head, _, tail = text.partition("e")
    whole, _, rest = head.partition(".")
    figures = (whole + rest).lstrip("0")
    exp = int(tail or 0) + (len(whole) - 1 if whole != "0" else len(figures) - len(rest) - 1)
    figures = figures.rstrip("0")
    front = figures[0] + ("." + figures[1:] if len(figures) > 1 else "")
    t = ("mul", ("num", front), ("pow", ("num", "10"), number_tree(str(exp))))
    steps = []
    if exp:
        way = "left" if exp > 0 else "right"
        steps = [(f"Move the decimal point {abs(exp)} place{'s' * (abs(exp) != 1)} to the {way}, so that one figure other than 0 stands in front of it.", ("num", front)),
                 (f"That made the number {'smaller' if exp > 0 else 'larger'}, so multiply by {'a power of ten' if exp > 0 else 'a negative power of ten'} to make up for it.", t)]
    return Answer(("neg", t) if x < 0 else t, steps)


def t_factor(e):
    e = _expr(e)
    if is_int(e):
        return Answer(*wh.factors(_int(e)))
    return Answer(al.factor(e), al.factor_steps(e))


def t_subs(e, *changes):
    e = _expr(e)
    if not changes or not all(isinstance(c, Rel) and c.op == "=" and c.left.kind == "s" for c in changes):
        raise MathSyntaxError("Say what to put in, such as subs(x^2 + 1, x = 3).")
    out = subs(e, {c.left.key: c.right for c in changes})
    return Answer(simplify(out))


def t_expand(e):
    return Answer(expand(_expr(e)), al.expand_steps(e))


def _coefficients(e, v) -> list[Expr]:
    x = _of(_expr(e), v)
    cs = al.coefficients(e, x)
    if cs is None:
        raise MathDomainError(f"This isn't a polynomial in {x}.", hint=f"In a polynomial, {x} is never in a denominator, under a root or in an exponent.")
    return cs


def t_degree(e, v=None):
    if v is not None or len(letters(_expr(e))) < 2:
        cs = _coefficients(e, v)
        if len(cs) == 1 and is_zero(cs[0]):
            raise MathDomainError("Zero has no degree, because it has no term that isn't zero.")
        return num(len(cs) - 1)
    for x in letters(e):
        _coefficients(e, sym(x))
    return num(max(sum(f.args[1].args[0].numerator if f.kind == "^" and f.args[0].kind == "s" else int(f.kind == "s")
                       for f in (t.args if t.kind == "*" else (t,))) for t in terms_of(expand(e))))


def t_coefficients(e, v=None):
    return Answer(_coefficients(e, v)[::-1], note="The highest power comes first. A 0 stands for a power that is missing.")


def t_polydiv(a, b):
    a, b = _expr(a), _expr(b)
    x = al.pick_letter(add(a, mul(b, sym("x"))) if not letters(a) and not letters(b) else a if letters(a) else b)
    p, q = al.poly_of(a, x), al.poly_of(b, x)
    if not p or not q:
        raise MathUnsolvedError("Both must be polynomials in the same letter, with plain numbers.")
    whole, rest = al.poly_div(p, q)
    left, r = al.poly_expr(whole, x), al.poly_expr(rest, x)
    return Answer([left, r], al.division_steps(p, q, x), note="The quotient, then the remainder.")


def _quadratic(e, why: str) -> tuple[str, list[Q]]:
    x = al.pick_letter(_expr(e))
    p = al.poly_of(e, x)
    if not p or len(p) != 3:
        raise MathUnsolvedError(f"{why} needs a quadratic, such as x^2 + 6x + 5.")
    return x, p


def t_vertex(e):
    x, (c, b, a) = _quadratic(e, "A vertex")
    h = -b / (2 * a)
    k = c + b * h + a * h * h
    side = "opens upward, so this is its lowest" if a > 0 else "opens downward, so this is its highest"
    return Answer([num(h), num(k)], [
        (f"The vertex is at {x} = -b/(2a), here with a = {al._by(num(a))} and b = {al._by(num(b))}.", al.equation(sym(x), num(h))),
        (f"Put {al._by(num(h))} in for {x}.", al.equation(sym("y"), num(k)))], note=f"The parabola {side} point.")


def t_discriminant(e, v=None):
    x = _of(_expr(e), v)
    cs = al.coefficients(e, x)
    if not cs or len(cs) != 3:
        raise MathUnsolvedError("A discriminant needs a quadratic, such as x^2 + 6x + 5.")
    c, b, a = cs
    d = expand(sub(mul(b, b), mul(num(4), a, c)))
    note = "" if not is_num(d) else (f"It's positive, so there are two real values of {x} that make the quadratic 0." if d.args[0] > 0 else
                                     f"It's 0, so exactly one value of {x} makes the quadratic 0." if not d.args[0] else
                                     f"It's negative, so no real value of {x} makes the quadratic 0.")
    return Answer(d, [(f"The discriminant is b^2 - 4ac, here with a = {al._by(a)}, b = {al._by(b)} and c = {al._by(c)}.", None)], note)


def t_zeros(e, v=None):
    left, right = (e.left, e.right) if isinstance(e, Rel) and e.op == "=" else (_expr(e), ZERO)
    x = _letter(v) if v is not None else None
    if found := vec.solve_complex(left, right, x):
        return Answer(*found)
    s, note = al.all_zeros(left, right, x)
    return Answer(s, s.steps, note)


def t_square(e):
    if _two_letters(e):
        return t_conic(e)
    if isinstance(e, Rel) and e.op == "=":
        s = al.complete_and_solve(e.left, e.right, al.pick_letter(sub(e.left, e.right)))
        return Answer(s, s.steps)
    if isinstance(e, Expr) and len(letters(e)) == 2:
        return Answer(*pk.complete(e))
    x, p = _quadratic(e, "Completing the square")
    h = p[1] / (2 * p[2])
    out = add(mul(num(p[2]), power(add(sym(x), num(h)), TWO)), num(p[0] - p[2] * h * h))
    return Answer(out, al.square_steps(p, x), f"The {'lowest' if p[2] > 0 else 'highest'} value is {num(p[0] - p[2] * h * h)}, at {x} = {num(-h)}.")


def _inverses(s) -> str:
    """The size of each ``asin(1/3)`` in the solutions."""
    found = {f.key: f for e in [*s.exact, *(e for r in s.ranges or () for e in r[:2])] for f in al.walk(e) if f.kind == "f" and f.name in tr.INVERSE and not letters(f)}
    return " and ".join(f"{to_text(tree_of(f))} is about {decimal(evalf(f), 5)}" for f in found.values()) + ("." if found else "")


def _ends(t) -> tuple[str, Expr, Expr, bool, bool] | None:
    """``0 <= x < 2pi`` as the letter, both ends, and whether they count."""
    if not isinstance(t, tuple) or t[0] != "rel" or len(t) != 5:
        return None
    low, x, high = (_number(e) for e in t[2:])
    ops = t[1].split(" ")
    if ops[0] in (">", ">=") and ops[1] in (">", ">="):
        low, high, ops = high, low, [ops[1].replace(">", "<"), ops[0].replace(">", "<")]
    if x.kind != "s" or letters(low) or letters(high) or not all(op in ("<", "<=") for op in ops):
        return None
    if not evalf(low) < evalf(high) < math.inf or evalf(low) == -math.inf:
        raise MathDomainError("A range needs two numbers, the smaller one first.", hint="An example: 0 <= x < 2pi.")
    return x.name, low, high, ops[0] == "<=", ops[1] == "<="


def t_solve(first, *rest):
    ends = _ends(rest[-1]) if rest else None
    if ends:
        first = Rel("=", first, ZERO) if isinstance(first, Expr) else first
        if not isinstance(first, Rel) or len(rest) > 1:
            raise MathSyntaxError("This needs an equation and a range, such as solve(sin(x) = 1/2, 0 <= x < 2pi).")
        x, *ends = ends
        if first.op != "=":
            s = al.solve_inequality(first.left, first.right, first.op, x, tuple(ends))
            if not tr.has_angles(sub(first.left, first.right)):
                s = al.combine("and", [s, al.Solutions(x, ranges=[tuple(ends)])], x)
            return Answer(s, s.steps, _inverses(s))
        s = al.between(al.solve(first.left, first.right, x), *ends)
        return Answer(s, s.steps, _inverses(s))
    if isinstance(first, list) and all(isinstance(r, Rel) for r in first):
        return _system(first, [_letter(v) for v in rest])
    if len(rest) and isinstance(rest[0], Rel):
        rels = [first, *(r for r in rest if isinstance(r, Rel))]
        return _system(rels, [_letter(v) for v in rest if not isinstance(v, Rel)])
    if isinstance(first, tuple) and _is_compound(first):
        return _compound(first, _letter(rest[0]) if len(rest) == 1 else None)
    if len(rest) > 1:
        raise MathSyntaxError("solve takes an equation and the letter to solve for.")
    x = _letter(rest[0]) if rest else None
    if isinstance(first, Expr):
        first = Rel("=", first, ZERO)
    if not isinstance(first, Rel):
        raise MathSyntaxError("This needs an equation, such as 2x + 3 = 11.")
    if first.op == "=" and (found := vec.solve_complex(first.left, first.right, x)):
        return Answer(*found)
    s = al.solve(first.left, first.right, x) if first.op == "=" else al.solve_inequality(first.left, first.right, first.op, x)
    under = any(t.kind == "^" and is_num(t.args[1]) and t.args[1].args[0].denominator % 2 == 0 and has(t.args[0], "n") for v in s.exact for t in walk(v))
    note = f"n is any whole number{' with no negative number under a root' if under else ''}." if s.periodic and (s.exact or s.ranges) else ""
    if s.periodic or _inverses(s):
        note = " ".join(filter(None, (note, _inverses(s))))
    elif s.ranges:
        ends = {e.key: e for r in s.ranges for e in r[:2] if not letters(e) and any(k.kind == "f" and k.name in ("ln", "log") for k in al.walk(e))}
        note = " and ".join(f"{to_text(tree_of(e))} is about {decimal(evalf(e), 5)}" for e in ends.values()) + ("." if ends else "")
    return Answer(s, s.steps, note)


def _is_compound(t) -> bool:
    """Equations and inequalities joined with ``and`` or ``or``, or in a chain such as 1 < x <= 3."""
    return t[0] == "rel" or t[0] in ("and", "or") and all(isinstance(x, tuple) and _is_compound(x) for x in t[1:])


def _links(t) -> list:
    """The parts of a chain or of a compound statement."""
    if t[0] != "rel":
        return list(t[1:])
    return [("rel", op, t[i + 2], t[i + 3]) for i, op in enumerate(t[1].split(" "))]


def _unknowns(t) -> set[str]:
    if t[0] == "rel":
        return set().union(*(letters(_number(x)) for x in t[2:]))
    return set().union(*(_unknowns(x) for x in t[1:]))


def _compound(t, x: str | None) -> Answer:
    names = _unknowns(t)
    if not names:
        return Answer(_holds(t))
    if len(names) > 1:
        raise MathUnsolvedError("Parts that belong together can only have one letter here.")
    s = _solve_parts(t, x or min(names))
    return Answer(s, s.steps)


def _holds(t) -> bool:
    if t[0] == "or":
        return any([_holds(x) for x in t[1:]])
    parts = _links(t)
    return _compare(value_of(t)) if t[0] == "rel" and len(parts) == 1 else all([_holds(x) for x in parts])


def _solve_parts(t, x: str):
    parts = _links(t)
    if t[0] == "rel" and len(parts) == 1:
        rel = value_of(t)
        return al.solve(rel.left, rel.right, x) if rel.op == "=" else al.solve_inequality(rel.left, rel.right, rel.op, x)
    kind = "or" if t[0] == "or" else "and"
    found = [_solve_parts(p, x) for p in parts]
    out = al.combine(kind, found, x)
    steps = al.chain_steps(*(_number(e) for e in t[2:]), t[1].split(" "), x) if t[0] == "rel" and len(parts) == 2 else None
    if steps is None:
        steps = []
        for p, s in zip(parts, found):
            if s.steps:
                steps += [("Solve this part on its own:", p), *s.steps]
            if s.tree() != (s.steps[-1][1] if s.steps else p):
                steps.append(("This part gives:", s.tree()))
        steps.append(("Both parts have to be true, so keep only what they share." if kind == "and"
                      else "One true part is enough, so keep everything that solves either of them.", None))
    out.steps = steps
    return out


def _system(rels: list, names: list[str]):
    if not all(isinstance(r, Rel) and r.op == "=" for r in rels):
        raise MathSyntaxError("A system needs equations, such as x + y = 5, x - y = 1.")
    found, steps, free = al.solve_system([(r.left, r.right) for r in rels], names or None)
    if not found:
        return Answer(("word", "no solution"), steps)
    if not found[0]:
        return Answer(("word", "all real numbers"), steps)
    sets = [("seq", *(("rel", "=", ("sym", n), tree_of(simplify(s[n]))) for n in sorted(s))) for s in found]
    sets = [s[1] if len(s) == 2 else s for s in sets]
    note = f"There are endlessly many solutions: {' and '.join(free)} can be any number." if free else ""
    return Answer(sets[0] if len(sets) == 1 else ("or", *sets), steps, note)


def t_nsolve(eq, low, high):
    f = sub(eq.left, eq.right) if isinstance(eq, Rel) else _expr(eq)
    return ca.nsolve(f, al.pick_letter(f), _float(low), _float(high))


def t_inverse(e):
    if isinstance(e, list):
        return t_inv(e)
    if isinstance(e, SetOf):
        return Answer(SetOf.of([b, a] for a, b in _pairs_of(e)), note="Every pair is turned around.")
    e = _expr(e)
    x = al.pick_letter(e)
    s = al.solve(e, sym("y"), x)
    if not s.exact:
        raise MathUnsolvedError("SparkQuill can't undo this function.")
    out = [simplify(subs(v, {"y": sym(x)})) for v in s.exact]
    if len(out) > 1:
        return Answer(out, s.steps, "It is not one-to-one, so each part has its own inverse.")
    return Answer(out[0], s.steps, _inverse_note(e, x))


def _inverse_note(e: Expr, x: str) -> str:
    """The inverse of an even root only takes what the root can give."""
    p = coef = None
    if letters(e) == [x] and has(e, x):
        parts = [t for t in terms_of(e) if has(t, x)]
        if len(parts) == 1:
            factors = parts[0].args if parts[0].kind == "*" else (parts[0],)
            fs = [f for f in factors if has(f, x)]
            coef = mul(*(f for f in factors if not has(f, x)))
            p = fs[0] if len(fs) == 1 and fs[0].kind == "^" and is_num(fs[0].args[1]) and fs[0].args[1].args[0].denominator % 2 == 0 else None
    if p is None or not is_num(coef) or p.args[1].args[0] < 0:
        return ""
    end = simplify(sub(e, parts[0]))
    return f"Only for {x} {'>=' if coef.args[0] > 0 else '<='} {to_text(tree_of(end))}: the function never gives anything {'less' if coef.args[0] > 0 else 'more'}."


def _needs(t, out: list) -> None:
    """What has to be true so that every part of a tree has a value: (words, relation)."""
    kind = t[0]
    for x in t[1:]:
        if isinstance(x, tuple):
            _needs(x, out)
    zero = ("num", "0")
    if kind == "div":
        out.append(("You can't divide by 0.", ("rel", "!=", t[2], zero)))
    elif kind == "pow":
        p = _number(t[2])
        if letters(p):
            if letters(_number(t[1])):
                out.append(("With a letter in the exponent, what is raised has to be above 0.", ("rel", ">", t[1], zero)))
        elif is_num(p):
            q = p.args[0]
            if q.denominator % 2 == 0:
                out.append(("An even root needs a number that isn't negative" + (", and you can't divide by 0." if q < 0 else "."), ("rel", ">" if q < 0 else ">=", t[1], zero)))
            elif q < 0:
                out.append(("You can't divide by 0.", ("rel", "!=", t[1], zero)))
    elif kind == "call":
        name, a = t[1], t[2]
        if name == "sqrt" or name == "root" and is_int(_number(t[3])) and _int(_number(t[3])) % 2 == 0:
            out.append(("An even root needs a number that isn't negative.", ("rel", ">=", a, zero)))
        elif name in ("ln", "log"):
            out.append(("A logarithm needs a number above 0.", ("rel", ">", a, zero)))
        elif name in ("asin", "acos"):
            out.append((f"{name} needs a number from -1 to 1.", ("rel", "<= <=", ("neg", ("num", "1")), a, ("num", "1"))))
        elif name not in ("abs", "cbrt", "root", "exp", "sin", "cos", "atan", "sinh", "tanh", "cosh", "asinh", "floor", "ceil", "sign"):
            raise MathUnsolvedError(f"SparkQuill can't find the domain of {name}.", hint="Draw it to see where it has a value.")


def t_domain(t):
    """The domain, from what was typed: a fraction that cancels still has no value where its denominator is 0."""
    if t[0] == "call" and t[1] in BY_NAME:
        t = tree(_call(t).value)
    e = _number(t)
    x = al.pick_letter(e) if letters(e) else (sorted(_letters_in(t)) or ["x"])[0]
    if len(_letters_in(t)) > 1:
        raise MathUnsolvedError("A domain is found for one letter.")
    needs: list = []
    _needs(t, needs)
    steps, found, seen = [], [], set()
    for words, rel in needs:
        if to_text(rel) in seen:
            continue
        seen.add(to_text(rel))
        if not _unknowns(rel):
            if _holds(rel):
                continue
            return Answer(("word", "no solution"), [(words, rel)], "It has no value for any number.")
        s = _solve_parts(rel, x)
        steps.append((words, rel))
        if to_text(s.tree()) != to_text(rel):
            steps.append(("This gives:", _without_points(s)))
        found.append(s)
    if not found:
        return Answer(("word", "all real numbers"), note="Every number can be put in.")
    out = al.combine("and", found, x) if len(found) > 1 else found[0]
    if len(found) > 1:
        steps.append(("All of that has to be true at once.", _without_points(out)))
    return Answer(_without_points(out), steps)


def _letters_in(t) -> set[str]:
    return {t[1]} if t[0] == "sym" else set().union(*(_letters_in(x) for x in t if isinstance(x, tuple)))


def _without_points(s):
    """All numbers but a few are shown as ``x != 2 and x != 5``."""
    gaps = s.gaps()
    return s.tree() if not gaps else gaps[0] if len(gaps) == 1 else ("and", *gaps)


def _two_polys(t, x: str) -> tuple[list[Q], list[Q]]:
    """A tree as one polynomial over another. Nothing is canceled, so every place without a value is still there."""
    kind = t[0]
    if kind in ("num", "sym"):
        p = al.poly_of(_number(t), x)
        return p, [Q(1)]
    if kind == "neg":
        top, low = _two_polys(t[1], x)
        return [-c for c in top], low
    if kind == "group" and len(t) == 4:
        return _two_polys(t[3], x)
    if kind in ("add", "mul", "div"):
        top, low = _two_polys(t[1], x)
        for part in t[2:]:
            a, b = _two_polys(part, x)
            if kind == "add":
                more = al.poly_div(b, al.poly_gcd(low, b))[0]
                both = al.poly_mul(low, more)
                up, down = al.poly_mul(top, more), al.poly_mul(a, al.poly_div(both, b)[0])
                size = max(len(up), len(down))
                top = al.poly_of(al.poly_expr([(up[k] if k < len(up) else Q(0)) + (down[k] if k < len(down) else Q(0)) for k in range(size)], x), x)
                low = both
            elif kind == "mul":
                top, low = al.poly_mul(top, a), al.poly_mul(low, b)
            else:
                if not any(a):
                    raise MathDomainError("You can't divide by 0.")
                keep = b if len(b) > 1 else [Q(1)]  # where b is 0, the whole thing has no value
                top, low = al.poly_mul(al.poly_mul(top, b), keep), al.poly_mul(al.poly_mul(low, a), keep)
        return top, low
    if kind == "pow":
        n = _number(t[2])
        if is_int(n) and abs(_int(n)) <= 40:
            top, low = _two_polys(t[1], x)
            if _int(n) < 0:
                return _two_polys(("div", ("num", "1"), ("pow", t[1], ("num", str(-_int(n))))), x)
            up, down = [Q(1)], [Q(1)]
            for _ in range(_int(n)):
                up, down = al.poly_mul(up, top), al.poly_mul(down, low)
            return up, down
    raise MathUnsolvedError("Asymptotes are found for a fraction of two polynomials, a power such as 2^x, a logarithm, and tan, cot, sec or csc.", hint="An example: asymptotes((2x + 1)/(x - 3)).")


@dataclass(frozen=True)
class _Wave:
    """``size * name(speed*x + ahead)``, with a positive ``speed``."""

    size: Expr
    name: str
    speed: Expr
    ahead: Expr

    @property
    def period(self) -> Expr:
        return simplify(div(PI if self.name in ("tan", "cot") else mul(TWO, PI), self.speed))

    @property
    def start(self) -> Expr:
        """Where the inside of the brackets is 0."""
        return simplify(neg(div(self.ahead, self.speed)))


#: The names that belong to 1/sin and so on, and to a quotient of two functions of the same angle.
_BELOW = {"sin": "csc", "cos": "sec", "tan": "cot"}
_QUOTIENTS = {("sin", "cos"): "tan", ("cos", "sin"): "cot"}


def _one_wave(t: Expr, x: str) -> _Wave | None:
    """One term as a function that repeats, or None."""
    inside, front, names, below = None, [], [], []
    for f in t.args if t.kind == "*" else (t,):
        if not has(f, x):
            front.append(f)
            continue
        under = f.kind == "^" and f.args[1].key == "-1"
        g = f.args[0] if under else f
        if g.kind != "f" or g.name not in _BELOW or inside is not None and g.args[0].key != inside.key:
            return None
        inside = g.args[0]
        (below if under else names).append(g.name)
    if inside is None or len(names) + len(below) > 2:
        return None
    if len(names) == len(below) == 1:
        name = _QUOTIENTS.get((names[0], below[0]))
    else:
        name = names[0] if len(names) == 1 and not below else _BELOW[below[0]] if len(below) == 1 and not names else None
    line = al.coefficients(inside, x)
    if not name or not line or len(line) != 2 or letters(line[0]) or letters(line[1]) or has(inside, "#i"):
        return None
    size, (ahead, speed) = mul(*front), line
    if evalf(speed) < 0:
        speed, ahead = simplify(neg(speed)), simplify(neg(ahead))
        size = size if name in ("cos", "sec") else neg(size)
    return _Wave(simplify(size), name, simplify(speed), simplify(ahead))


def _waves(e, what: str) -> tuple[str, list[_Wave], Expr]:
    """The letter, the waves in a sum, and what is added to them."""
    e = expand(_expr(e))
    x = al.pick_letter(e)
    hint = f"An example: {what}(3sin(2x) + 1)."
    if not has(e, x):
        raise MathDomainError("This needs a function that repeats, such as sin(x).", hint=hint)
    if len(letters(e)) > 1:
        raise MathUnsolvedError("This works for one letter, with numbers in all other places.", hint=hint)
    terms = e.args if e.kind == "+" else (e,)
    found = [_one_wave(t, x) for t in terms if has(t, x)]
    if None in found and has(joined := expand(tr.put_together(e)[0]), x):  # sin(x)^2 is a wave, too
        terms = joined.args if joined.kind == "+" else (joined,)
        found = [_one_wave(t, x) for t in terms if has(t, x)]
    if None in found:
        raise MathUnsolvedError("This works for sin, cos, tan, sec, csc and cot of a line such as 2x + 1.", hint=hint)
    return x, found, simplify(add(*(t for t in terms if not has(t, x))))


def _single_wave(e, what: str) -> tuple[str, _Wave, Expr]:
    x, found, middle = _waves(e, what)
    if len(found) > 1:
        a, b = _sine_and_cosine(found)
        if is_zero(a) and is_zero(b):
            raise MathDomainError("The waves cancel each other out, so nothing goes up and down.")
        size, angle = tr.one_wave(a, b)
        return x, _Wave(size, "sin", found[0].speed, angle), middle
    return x, found[0], middle


def _sine_and_cosine(found: list[_Wave]) -> tuple[Expr, Expr]:
    """What stands in front of the sine and of the cosine when waves with the same period are added."""
    for w in found:
        _no_height(w)
    if any(w.speed.key != found[0].speed.key for w in found):
        raise MathUnsolvedError("Only waves with the same period make one wave together.", hint="period finds out when their sum repeats.")
    a, b = [], []
    for w in found:
        s, c = (mul(w.size, fn(name, w.ahead)) for name in ("sin", "cos"))
        a.append(c if w.name == "sin" else neg(s))
        b.append(s if w.name == "sin" else c)
    return simplify(add(*a)), simplify(add(*b))


def _no_height(w: _Wave) -> None:
    if w.name not in ("sin", "cos"):
        raise MathDomainError(f"The graph of {w.name} goes up and down without end, so it has no amplitude.", hint="wave shows its period and its asymptotes.")


def _size_of(e: Expr) -> Expr:
    return simplify(neg(e)) if evalf(e) < 0 else e


def _tidy_wave(x: str, w: _Wave, middle: Expr):
    """``3sin(2(x - 1)) + 4``: the number next to x in front of the brackets."""
    inside = tree_of(sub(sym(x), w.start))
    if w.speed.key != "1":
        inside = ("mul", tree_of(w.speed), inside)
    out = ("call", w.name, inside)
    if _size_of(w.size).key != "1":
        out = ("mul", tree_of(_size_of(w.size)), out)
    if evalf(w.size) < 0:
        out = ("neg", out)
    if is_zero(middle):
        return out
    rest = tree_of(middle)
    return ("add", out, *(rest[1:] if rest[0] == "add" else (rest,)))


def _period_steps(w: _Wave) -> list:
    whole, words = ("pi", "Half a turn") if w.name in ("tan", "cot") else ("2pi", "A full turn")
    return [(f"{words}, {whole}, brings {w.name} back to the same values. So divide {whole} by the number in front of the letter, {_say(w.speed)}.", tree_of(w.period))]


def _upright_lines(x: str, w: _Wave) -> Answer:
    """The asymptotes of tan, cot, sec and csc."""
    n = sym("k" if x == "n" else "n")
    side, edge = ("cosine", div(PI, TWO)) if w.name in ("tan", "sec") else ("sine", ZERO)
    apart = simplify(div(PI, w.speed))
    first = simplify(add(w.start, div(edge, w.speed)))
    turns = simplify(div(first, apart))
    first = simplify(sub(first, mul(num(math.floor(turns.args[0]) if is_num(turns) else math.floor(evalf(turns))), apart)))
    lines = al.equation(sym(x), add(first, mul(apart, n)))
    where = al.equation(add(mul(w.speed, sym(x)), w.ahead), add(edge, mul(PI, n)))
    return Answer(lines, [(f"{w.name} has no value where the {side} is 0.", where), (f"Solve this for {x}.", lines)], f"{n.key} is any whole number.")


def t_wave(e):
    x, w, middle = _single_wave(e, "wave")
    steps = []
    if w.speed.key != "1" and not is_zero(w.start):
        steps.append(("Put the number next to the letter in front of the brackets.", _tidy_wave(x, w, middle)))
    rows = []
    if w.name in ("sin", "cos"):
        high = _size_of(w.size)
        steps.append((f"The amplitude is the size of the number in front of {w.name}.", tree_of(high)))
        rows.append(["amplitude", _say(high)])
    steps += _period_steps(w)
    rows.append(["period", _say(w.period)])
    if is_zero(w.start):
        rows.append(["shift", "none"])
    else:
        side = "right" if evalf(w.start) > 0 else "left"
        steps.append((f"Where are the brackets 0? That is where the wave starts, so it is moved to the {side}.", al.equation(sym(x), w.start)))
        rows.append(["shift", f"{_say(_size_of(w.start))} to the {side}"])
    if w.name in ("sin", "cos"):
        words = "Nothing is added at the end, so the midline is the x-axis." if is_zero(middle) else "What is added at the end is the height of the midline."
        steps.append((words, al.equation(sym("y"), middle)))
        rows += [["midline", f"y = {_say(middle)}"], ["highest", _say(simplify(add(middle, high)))], ["lowest", _say(simplify(sub(middle, high)))]]
    else:
        rows.append(["asymptotes", to_text(_upright_lines(x, w).value)])
    note = f"The minus in front turns the graph of {w.name} upside down." if evalf(w.size) < 0 else ""
    return Answer(_tidy_wave(x, w, middle), steps, note, {"head": ["what", "value"], "rows": rows})


def t_onewave(e):
    x, found, middle = _waves(e, "onewave")
    a, b = _sine_and_cosine(found)
    if is_zero(a) and is_zero(b):
        return Answer(middle, note="The waves cancel each other out.")
    size, angle = tr.one_wave(a, b)
    inside = tree_of(add(mul(found[0].speed, sym(x)), angle))
    out = ("call", "sin", inside)
    out = out if size.key == "1" else ("mul", tree_of(size), out)
    steps = [(f"The size comes from the theorem of Pythagoras, with {_say(a)} for the sine and {_say(b)} for the cosine.", ("rel", "=", ("call", "sqrt", ("add", *(("pow", tree_of(leg), ("num", "2")) for leg in (a, b)))), tree_of(size)))]
    steps.append((f"The angle leads to the point ({_say(a)}, {_say(b)}).", tree_of(angle)))
    if not is_zero(middle):
        rest = tree_of(middle)
        out = ("add", out, *(rest[1:] if rest[0] == "add" else (rest,)))
    return Answer(out, steps, f"In degrees, the angle is {'' if is_int(simplify(div(mul(num(180), angle), PI))) else 'about '}{_in_degrees(angle)}.")


def t_expandtrig(e):
    e = _expr(e)
    out, steps = tr.take_apart(e)
    if not steps:
        return Answer(out, note="There is no sum and no multiple of an angle to take apart.")
    double = any(f.kind == "f" and f.name == "cos" and al.split_coef(f.args[0])[0] == 2 for f in al.walk(e))
    return Answer(out, steps, "Because of sin(a)^2 + cos(a)^2 = 1, cos(2a) is also 2cos(a)^2 - 1 and 1 - 2sin(a)^2." if double else "")


def t_jointrig(e):
    out, steps = tr.put_together(_expr(e))
    return Answer(out, steps, "" if steps else "There is no product of sines and cosines to put together.")


def t_verify(rel):
    if not isinstance(rel, Rel) or rel.op != "=":
        raise MathSyntaxError("This needs an equation.", hint="Write verify(sin(2x) = 2sin(x)cos(x)).")
    left, right = rel.left, rel.right
    if any(has(side, "#i") for side in (left, right)):
        raise MathUnsolvedError("This works for real numbers.")
    names = letters(left) + letters(right)
    steps = tr.proof(left, right)
    if steps is not None:
        where = "wherever both sides have a value" if tr.may_break(left) or tr.may_break(right) else "for every value"
        return Answer(True, steps, f"This is an identity: it is true {where}." if names else "")
    found = tr.different_at(left, right)
    if not found:
        raise MathUnsolvedError("SparkQuill found no proof, and no place where the two sides are different.")
    env, a, b = found
    if not names:
        return Answer(False, [("The two sides have different values.", al.equation(a, b, "!="))])
    at = " and ".join(f"{name} = {_say(v)}" for name, v in env.items())
    return Answer(False, [(f"Try {at}. The left side and the right side are not the same.", al.equation(a, b, "!="))], "One such place is enough: this is no identity. It can still be true for some values.")


def t_amplitude(e):
    _, w, _ = _single_wave(e, "amplitude")
    _no_height(w)
    high = _size_of(w.size)
    return Answer(high, [(f"The amplitude is the size of the number in front of {w.name}.", tree_of(high))], "It is the way from the midline up to the highest place.")


def t_midline(e):
    _, w, middle = _single_wave(e, "midline")
    _no_height(w)
    return Answer(al.equation(sym("y"), middle), note="The wave goes equally far above this line and below it.")


def t_period(e):
    x, found, _ = _waves(e, "period")
    if len(found) == 1:
        return Answer(found[0].period, _period_steps(found[0]))
    if any(w.name not in ("sin", "cos") for w in found):
        raise MathUnsolvedError("In a sum, this works for sin and cos.", hint="Ask for the period of each part.")
    speeds: dict[str, Expr] = {}
    across: dict[str, list[float]] = {}
    for w in found:  # waves of the same speed make one wave together, unless they cancel out
        speeds.setdefault(w.speed.key, w.speed)
        turned = evalf(w.ahead) + (math.pi / 2 if w.name == "cos" else 0)
        sums = across.setdefault(w.speed.key, [0.0, 0.0])
        sums[0] += evalf(w.size) * math.cos(turned)
        sums[1] += evalf(w.size) * math.sin(turned)
    if any(math.hypot(*sums) < 1e-9 for sums in across.values()):
        raise MathUnsolvedError("Some of these waves cancel out.", hint="Leave them away, and ask again.")
    each = list(speeds.values())
    shares = [simplify(div(s, each[0])) for s in each]
    periods = [simplify(div(mul(TWO, PI), s)) for s in each]
    steps = [("The periods of the parts are:", ("seq", *(tree_of(p) for p in periods)))] if len(each) > 1 else []
    if not all(is_num(s) for s in shares):
        return Answer("none", steps, "No number of whole waves of one part fits the other, so the sum never repeats.")
    top, low = 0, 1
    for s in shares:
        top, low = math.gcd(top * s.args[0].denominator, s.args[0].numerator * low), low * s.args[0].denominator
    period = simplify(div(mul(TWO, PI), mul(each[0], num(top, low))))
    if len(each) > 1:
        steps.append(("The sum repeats after the shortest stretch into which whole waves of every part fit.", tree_of(period)))
    return Answer(period, steps)


def _curve_line(t, x: str) -> Answer | None:
    """The asymptotes of ``a * b^(mx + n) + c``, of ``a * log(mx + n) + c`` and of a function that repeats."""
    try:
        e = expand(from_tree(t))
    except MathError:
        return None
    bent = [p for p in (e.args if e.kind == "+" else (e,)) if has(p, x)]
    if len(bent) != 1:
        return None
    wave = _one_wave(bent[0], x)
    if wave:
        if wave.name in ("sin", "cos"):
            return Answer("none", note="The graph goes up and down for ever and never settles, so it has no asymptote.")
        return _upright_lines(x, wave)
    pieces = [f for f in (bent[0].args if bent[0].kind == "*" else bent) if has(f, x)]
    if len(pieces) != 1:
        return None
    f = pieces[0]
    if f.kind == "^" and not has(f.args[0], x):
        p = al.poly_of(f.args[1], x)
        if not p or len(p) != 2 or evalf(f.args[0]) <= 0:
            return None
        end = al.equation(sym("y"), simplify(sub(e, bent[0])))
        to = "left" if (evalf(f.args[0]) > 1) == (p[1] > 0) else "right"
        return Answer(end, [(f"Far out to the {to}, the power gets close to 0. What is left is the asymptote.", end)])
    if f.kind == "f" and f.name in ("ln", "log") and not has(f.args[-1] if f.name == "log" else ZERO, x):
        p = al.poly_of(f.args[0], x)
        if not p or len(p) != 2:
            return None
        edge = al.equation(sym(x), num(-p[0] / p[1]))
        return Answer(edge, [("A logarithm needs a number above 0. Where is what is inside 0?", al.equation(f.args[0], ZERO)),
                             ("Close to that place, the logarithm goes down without end, so there is a vertical asymptote.", edge)])
    return None


def t_asymptotes(t):
    """The lines a graph gets close to, and the holes in it."""
    if t[0] == "call" and t[1] in BY_NAME:
        t = tree(_call(t).value)
    names = _letters_in(t)
    if t[0] == "rel" and t[1:3] == ("=", ("sym", "y")) and names == {"x", "y"} and "y" not in _letters_in(t[3]):
        t, names = t[3], {"x"}
    if t[0] == "rel" and t[1] == "=" and names == {"x", "y"}:
        found = conics.conic(from_tree(t[2]), from_tree(t[3]))
        lines = next((row[1] for row in (found[3] or {"rows": []})["rows"] if row[0] == "asymptotes"), None)
        return Answer(("word", lines or "none"), found[1], found[2])
    if len(names) > 1:
        raise MathUnsolvedError("Asymptotes are found for one letter, or for a hyperbola in x and y.")
    x = names.pop() if names else "x"
    curve = _curve_line(t, x)
    if curve:
        return curve
    top, low = _two_polys(t, x)
    shared = al.poly_gcd(top, low) if any(top) else al.primitive(low)[1]
    c, p = al.primitive(al.poly_div(top, shared)[0])
    d, q = al.primitive(al.poly_div(low, shared)[0])
    c /= d
    p, q = [k * c.numerator for k in p], [k * c.denominator for k in q]
    f = div(al.poly_expr(p, x), al.poly_expr(q, x))
    steps, lines, notes = [], [], []
    if len(shared) > 1:
        steps.append(("Factor above and below, and cancel what's the same.", al.equation(sym("y"), f)))
        zeros = al.solve(al.poly_expr(shared, x), ZERO, x)
        holes = [("group", "(", ")", tree_of(e), tree_of(simplify(subs(f, {x: e})))) for e in zeros.exact if not is_zero(expand(subs(al.poly_expr(q, x), {x: e})))]
        holes += [("group", "(", ")", number_tree(decimal(v)), number_tree(decimal(evalf(f, {x: v})))) for v in zeros.rounded if abs(evalf(al.poly_expr(q, x), {x: v})) > 1e-7]
        if holes:
            notes.append(f"The graph has {'a hole' if len(holes) == 1 else 'holes'} at {' and '.join(to_text(h) for h in holes)}.")
    if len(q) > 1:
        zeros = al.solve(al.poly_expr(q, x), ZERO, x)
        found = zeros.tree()
        steps.append(("Where is the denominator 0?", al.equation(al.poly_expr(q, x), ZERO)))
        if found[0] == "word":
            steps.append(("It never is, so there is no vertical asymptote.", None))
        else:
            steps.append(("The numerator isn't 0 there, so there's a vertical asymptote in every such place.", found))
            lines += found[1:] if found[0] == "or" else [found]
        whole, _ = al.poly_div(p, q)
        end = al.poly_expr(whole, x)
        if len(p) < len(q):
            say = "The denominator has the higher degree, so far out the fraction gets close to 0."
        elif len(p) == len(q):
            say = "The degrees are the same, so far out only the two leading coefficients count."
        else:
            say = "Divide the polynomials. Far out, the remainder over the denominator gets close to 0."
        steps.append((say, al.equation(sym("y"), end)))
        if len(whole) <= 2:
            lines.append(al.equation(sym("y"), end))
        else:
            notes.append(f"Far out, the graph gets close to the curve y = {to_text(tree_of(end))}, which is no line.")
    if not lines:
        return Answer("none", steps, " ".join(notes or ["This is a polynomial, and the graph of one has no asymptote."]))
    return Answer(("seq", *lines) if len(lines) > 1 else lines[0], steps, " ".join(notes))


def t_parity(e):
    e = _expr(e)
    x = al.pick_letter(e)
    turned = simplify(subs(e, {x: neg(sym(x))}))
    same, opposite = is_zero(simplify(sub(turned, e))), is_zero(simplify(add(turned, e)))
    steps = [(f"Put -{x} in place of {x} and simplify.", tree_of(turned))]
    if same and opposite:
        return Answer("even and odd", steps, "Only the function that is 0 everywhere is both.")
    if same:
        return Answer("even", steps, "Nothing changed, so the graph is the same on both sides of the y-axis.")
    if opposite:
        return Answer("odd", steps, "Only the sign changed, so the graph looks the same after half a turn around the origin.")
    return Answer("neither", steps, f"That is neither what you started with nor its opposite, {to_text(tree_of(simplify(neg(e))))}.")


def t_rate(e, a, b):
    e, a, b = _expr(e), _expr(a), _expr(b)
    if same_value(a, b):
        raise MathDomainError("The two places have to be different.", hint="Between a place and itself, nothing changes.")
    x = al.pick_letter(e)
    low, high = simplify(subs(e, {x: a})), simplify(subs(e, {x: b}))
    up, along = simplify(sub(high, low)), simplify(sub(b, a))
    steps = [("Work out the value at both places.", ("seq", tree_of(low), tree_of(high))),
             ("Divide the change of the value by the change of the letter.", ("div", tree_of(up), tree_of(along)))]
    return Answer(simplify(div(up, along)), steps)


def t_table(e, low, high, step=ONE):
    e = _expr(e)
    x = al.pick_letter(e)
    a, b, d = _expr(low), _expr(high), _expr(step)
    n = _float(div(sub(b, a), d)) if not is_zero(d) else -1
    if not 0 <= n <= 200:
        raise MathLimitError("A table can have at most 200 rows.")
    rows = []
    for k in range(math.floor(n + 1e-9) + 1):
        v = add(a, mul(num(k), d))
        try:
            y = simplify(subs(e, {x: v}))
            rows.append([str(v), str(y) if is_int(y) or not _decimals(y) else _decimals(y)])
        except MathDomainError:
            rows.append([str(v), "undefined"])
    return Answer(e, table={"head": [x, str(e)], "rows": rows})


def t_dist(a, b):
    if isinstance(b, Rel) and b.op == "=":
        return Answer(*sp.distance(a, b.left, b.right))
    a, b = _point(a), _point(b)
    mx.same_length(a, b)
    gaps = [sub(y, x) for x, y in zip(a, b)]
    out = simplify(power(add(*(mul(g, g) for g in gaps)), HALF))
    return Answer(out, [("Subtract each pair of coordinates, square the differences, add them and take the root.",
                         ("call", "sqrt", ("add", *(("pow", tree_of(simplify(g)), ("num", "2")) for g in gaps))) if len(gaps) > 1 else tree_of(gaps[0]))])


def t_midpoint(a, b):
    a, b = _point(a), _point(b)
    mx.same_length(a, b)
    return [simplify(div(add(x, y), TWO)) for x, y in zip(a, b)]


def _flat(*ps):
    ps = [_point(p) for p in ps]
    if any(len(p) != 2 for p in ps):
        raise MathShapeError("These points need two coordinates each.")
    return ps


def t_slope(a, b):
    a, b = _flat(a, b)
    run, rise = simplify(sub(b[0], a[0])), simplify(sub(b[1], a[1]))
    if is_zero(run):
        raise MathDomainError("A vertical line has no slope.")
    return Answer(simplify(div(rise, run)), [("Divide the change in y by the change in x.", ("div", tree_of(rise), tree_of(run)))])


def _is_in_space(*points) -> bool:
    return all(isinstance(p, list) and len(p) == 3 for p in points)


def t_line(a, b):
    if _is_in_space(a, b):
        return Answer(*sp.line(a, b))
    a, b = _flat(a, b)
    if is_zero(sub(a[0], b[0])):
        if is_zero(sub(a[1], b[1])):
            raise MathDomainError("Two different points are needed for a line.")
        return Rel("=", sym("x"), a[0])
    m = simplify(div(sub(b[1], a[1]), sub(b[0], a[0])))
    c = simplify(sub(a[1], mul(m, a[0])))
    return Answer(Rel("=", sym("y"), add(expand(mul(m, sym("x"))), c)), [(f"The slope is {m}.", None), (f"The line crosses the y-axis at {c}.", None)])


def t_area(*points):
    if len(points) == 3 and _is_in_space(*points):
        return Answer(*sp.triangle_area(*points))
    ps = _flat(*(points[0] if len(points) == 1 and isinstance(points[0], list) and points[0] and isinstance(points[0][0], list) else points))
    if len(ps) < 3:
        raise MathShapeError("An area needs at least three corners.")
    twice = add(*(sub(mul(p[0], q[1]), mul(q[0], p[1])) for p, q in zip(ps, ps[1:] + ps[:1])))
    return simplify(fn("abs", simplify(div(twice, TWO))))


def t_perimeter(*points):
    ps = _flat(*points)
    if len(ps) < 3:
        raise MathShapeError("A perimeter needs at least three corners.")
    return simplify(add(*(t_dist(p, q).value for p, q in zip(ps, ps[1:] + ps[:1]))))


def t_hypot(a, b):
    return simplify(power(add(power(_expr(a), TWO), power(_expr(b), TWO)), HALF))


def t_leg(c, a):
    d = simplify(sub(power(_expr(c), TWO), power(_expr(a), TWO)))
    if not letters(d) and evalf(d) <= 0:
        raise MathDomainError("The hypotenuse must be the longest side.")
    return simplify(power(d, HALF))


def t_triangle(*parts):
    if not any(isinstance(p, Rel) for p in parts):
        return Answer(*tri.from_sides(_numbers(parts)))
    given = []
    for p in parts:
        name = p.left.name if isinstance(p, Rel) and p.op == "=" and p.left.kind == "s" else ""
        if name not in tri.SIDES + tri.ANGLES:
            raise MathSyntaxError("The parts of a triangle are the sides a, b, c and the angles A, B, C.", hint=tri.HOW)
        given.append((name, p.right))
    return Answer(*tri.from_parts(given))


def _two_letters(e) -> bool:
    """Whether this is an equation in x and y, as for a circle or an ellipse."""
    return isinstance(e, Rel) and e.op == "=" and {"x", "y"} <= {*letters(e.left), *letters(e.right)}


def t_conic(e, line=None, ratio=None):
    if line is None:
        e = e if isinstance(e, Rel) else Rel("=", _expr(e), ZERO)
        if e.op != "=":
            raise MathSyntaxError("This needs an equation, such as 4x^2 + 9y^2 = 36.")
        return Answer(*conics.conic(e.left, e.right))
    if not isinstance(line, Rel) or line.op != "=":
        raise MathSyntaxError("The directrix is an equation, such as y = -1.", hint="Write the focus, the directrix and the eccentricity, as in conic((0, 1), y = -1, 1).")
    return Answer(*conics.from_focus(_point(e), (line.left, line.right), ONE if ratio is None else _expr(ratio)))


def t_eliminate(*parts):
    given = {p.left.name: p.right for p in parts if isinstance(p, Rel) and p.op == "=" and p.left.kind == "s"}
    if len(parts) != 2 or {*given} != {"x", "y"}:
        raise MathSyntaxError("This needs one equation for x and one for y.", hint=sp.HOW_CLOCK)
    return Answer(*sp.eliminate(given["x"], given["y"]))


def t_plane(*parts):
    if len(parts) > 1:
        return Answer(*sp.plane(*parts))
    if not isinstance(parts[0], Rel) or parts[0].op != "=":
        raise MathSyntaxError("This needs an equation or points.", hint=sp.HOW_PLANE)
    return Answer(*sp.describe(parts[0].left, parts[0].right))


def t_sphere(e, radius=None):
    if radius is not None:
        return Answer(*sp.sphere_of(e, _expr(radius)))
    if not isinstance(e, Rel) or e.op != "=":
        raise MathSyntaxError("This needs an equation, or a center and a radius.", hint=sp.HOW_SPHERE)
    return Answer(*sp.sphere(e.left, e.right))


def t_circle(a, b=None, c=None):
    if b is None and isinstance(a, Rel):
        found = t_conic(a)
        if not found.table or found.table["rows"][1][0] != "radius":
            raise MathDomainError(f"This is no circle. {found.note}")
        return found
    if c is None:
        raise MathSyntaxError("circle takes three points, or an equation such as x^2 + y^2 - 4x = 5.")
    p, q, r = _flat(a, b, c)
    x, y, k = sym("a"), sym("b"), sym("c")
    eqs = [(add(mul(v[0], x), mul(v[1], y), k), neg(add(power(v[0], TWO), power(v[1], TWO)))) for v in (p, q, r)]
    found = al.solve_system(eqs, ["a", "b", "c"])
    if not found[0] or found[2]:
        raise MathDomainError("Those three points are on one line, so no circle goes through them.")
    s = found[0][0]
    h, v = simplify(div(neg(s["a"]), TWO)), simplify(div(neg(s["b"]), TWO))
    r2 = simplify(sub(add(power(h, TWO), power(v, TWO)), s["c"]))
    return Answer(Rel("=", add(power(sub(sym("x"), h), TWO), power(sub(sym("y"), v), TWO)), r2),
                  note=f"The center is ({h}, {v}) and the radius is {simplify(power(r2, HALF))}.")


def t_polygon(n):
    k = _int(n)
    if not 3 <= k <= 10 ** 6:
        raise MathDomainError("A polygon has 3 or more sides.")
    return Answer(num(180 * (k - 2)), [("Each corner added after a triangle adds another 180 degrees.", None)],
                  note=f"That is the sum of the angles in degrees. In a regular one, each is {num(Q(180 * (k - 2), k))} degrees.")


def t_degrees(e):
    return simplify(div(mul(num(180), _expr(e)), PI))


def t_radians(e):
    return simplify(div(mul(PI, _expr(e)), num(180)))


def _say(v) -> str:
    return to_text(tree(v))


def _on_circle(e) -> tuple[Expr, Expr, int, bool]:
    """An angle, the same direction from 0 up to a full turn, its quarter (0 to 3), and whether it lies on an axis."""
    a = simplify(_expr(e))
    if letters(a) or has(a, "#i"):
        raise MathDomainError("This needs an angle, such as 210° or 7pi/6.")
    turns = simplify(div(a, mul(TWO, PI)))
    if abs(evalf(turns)) > 1_000_000:
        raise MathLimitError("The angle is too large.")
    whole = math.floor(turns.args[0]) if is_num(turns) else math.floor(evalf(turns))
    rest = simplify(sub(a, mul(num(2 * whole), PI)))
    quarters = simplify(mul(num(4), sub(turns, num(whole))))
    return a, rest, math.floor(quarters.args[0]) if is_num(quarters) else math.floor(evalf(quarters)), is_int(quarters)


def _in_degrees(a: Expr) -> str:
    size = simplify(div(mul(num(180), a), PI))
    return (_say(size) if is_int(size) else decimal(evalf(size), 8)) + "°"


def _less_turns(a: Expr, rest: Expr) -> list:
    turns = simplify(div(sub(a, rest), mul(TWO, PI))).args[0].numerator
    if not turns:
        return []
    many = f"{abs(turns)} full turn{'s' if abs(turns) > 1 else ''}"
    return [(f"{'Take away' if turns > 0 else 'Add'} {many}, which leads to the same place: {_in_degrees(a)} becomes {_in_degrees(rest)}.", tree_of(rest))]


_AXES = ("to the right", "up", "to the left", "down")
_ORDINALS = ("first", "second", "third", "fourth")


def _to_the_axis(rest: Expr, quarter: int, axis: bool) -> tuple[Expr, list]:
    """The angle between a direction and the x-axis."""
    if axis:
        return mul(num(quarter % 2, 2), PI), []
    if quarter == 0:
        return rest, [("It is in the first quadrant, so it is its own reference angle.", None)]
    words, size = (("Take it from half a turn", sub(PI, rest)), ("Take half a turn away", sub(rest, PI)),
                   ("Take it from a full turn", sub(mul(TWO, PI), rest)))[quarter - 1]
    size = simplify(size)
    return size, [(f"It is in the {_ORDINALS[quarter]} quadrant. {words}: {_in_degrees(size)}.", tree_of(size))]


def t_coterminal(e):
    a, rest, _, _ = _on_circle(e)
    return Answer(rest, steps=_less_turns(a, rest), note=f"In degrees: {_in_degrees(rest)}.")


def t_quadrant(e):
    a, rest, quarter, axis = _on_circle(e)
    steps = _less_turns(a, rest)
    if axis:
        return Answer("none", steps=steps, note=f"The direction is straight {_AXES[quarter]}, on an axis between two quadrants.")
    return Answer(num(quarter + 1), steps=steps, note=f"It is between {90 * quarter}° and {90 * quarter + 90}°.")


def t_reference(e):
    a, rest, quarter, axis = _on_circle(e)
    size, steps = _to_the_axis(rest, quarter, axis)
    return Answer(size, steps=_less_turns(a, rest) + steps, note=f"In degrees: {_in_degrees(size)}. It is the angle to the x-axis.")


def t_unitcircle(e):
    a, rest, quarter, axis = _on_circle(e)
    size, steps = _to_the_axis(rest, quarter, axis)
    x, y = (simplify(fn(name, rest)) for name in ("cos", "sin"))
    slope = "undefined" if is_zero(x) else _say(simplify(fn("tan", rest)))
    if not axis and quarter:
        signs = ("a negative x and a positive y", "a negative x and a negative y", "a positive x and a negative y")[quarter - 1]
        steps.append((f"A point there has {signs}. The sizes are those of the reference angle.", None))
    rows = [["angle", f"{_in_degrees(rest)} = {_say(rest)}"], ["quadrant", "none" if axis else str(quarter + 1)], ["reference angle", f"{_in_degrees(size)} = {_say(size)}"],
            ["cos", _say(x)], ["sin", _say(y)], ["tan", slope]]
    return Answer([x, y], steps=_less_turns(a, rest) + steps, note="The point on the unit circle: the cosine across, the sine up.",
                  table={"head": ["what", "value"], "rows": rows})


def t_re(z):
    return simplify(parts_of(_expr(z))[0])


def t_im(z):
    return simplify(parts_of(_expr(z))[1])


def t_conj(z):
    re, im = parts_of(_expr(z))
    return add(simplify(re), neg(mul(simplify(im), I)))


def t_arg(z):
    return vec.angle_of(*(simplify(p) for p in parts_of(_expr(z))))


def t_polar(z):
    return Answer(*vec.to_polar(z))


def t_frompolar(size, angle):
    return Answer(*vec.from_polar(size, angle))


def t_demoivre(z, n):
    return Answer(*vec.to_power(z, n))


def t_roots(z, n):
    return Answer(*vec.roots(z, n))


def t_diff(e, x=None, n=ONE):
    e = _expr(e)
    if isinstance(x, Expr) and is_int(x):
        x, n = None, x
    name = _of(e, x)
    return Answer(*de.derivative(e, name, _int(n)))


def t_implicit(e, at=None):
    if not _two_letters(e):
        raise MathSyntaxError("This needs an equation with x and y.", hint="An example: implicit(x^2 + y^2 = 25).")
    return Answer(*de.implicit(e.left, e.right, None if at is None else _spot(at)))


def _spot(at) -> tuple[Expr, Expr]:
    p = _point(at)
    if len(p) != 2:
        raise MathShapeError("A point of a curve has two coordinates, such as (3, 4).")
    return p[0], p[1]


def t_logdiff(e):
    return Answer(*de.through_the_log(_expr(e)))


def t_integrate(e, x=None, a=None, b=None):
    e = _expr(e)
    if b is None and a is not None:
        x, a, b = None, x, a
    name = _of(e, x)
    if a is None:
        return Answer(*it.antiderivative(e, name))
    return Answer(*it.definite(e, name, _expr(a), _expr(b)))


def t_usub(e, u=None, a=None, b=None):
    if (a is None) != (b is None):
        raise MathSyntaxError("Give both limits or none.", hint="An example: usub(2x*cos(x^2), x^2, 0, 2).")
    return Answer(*it.substitution(_expr(e), *(None if v is None else _expr(v) for v in (u, a, b))))


def t_areabetween(f, g, a=None, b=None):
    if (a is None) != (b is None):
        raise MathSyntaxError("Give both ends or none.", hint="An example: areabetween(x + 2, x^2, -1, 2).")
    return Answer(*it.area_between(*(None if v is None else _expr(v) for v in (f, g, a, b))))


def t_avgvalue(e, a, b):
    return Answer(*it.average_value(_expr(e), _expr(a), _expr(b)))


def t_fromslope(e, at, value):
    return Answer(*it.from_slope(_expr(e), _expr(at), _expr(value)))


def t_diffint(e, x, a, b):
    return Answer(*it.slope_of_integral(_expr(e), _letter(x), _expr(a), _expr(b)))


def t_nint(e, a, b):
    e = _expr(e)
    return ca.quad(compile_real(e), al.pick_letter(e), _float(a), _float(b))


def t_limit(e, x, at=None, side=None):
    e = _expr(e)
    if at is None or (side is None and not (isinstance(x, Expr) and x.kind == "s")):
        x, at, side = sym(al.pick_letter(e)), x, at
    k, at, side = _letter(x), _expr(at), 0 if side is None else _side(side, "left", "right")
    try:
        return Answer(*li.limit(e, k, at, side))
    except MathError:
        found = en.far_out(e, k) if at.key == INF.key else None
        if found is None:
            raise
        return Answer(*found)


_SIDES = {"left": -1, "middle": 0, "right": 1}


def _side(v, *words):
    """``left`` or -1, ``right`` or 1, and ``middle`` or 0. A word is read as a product of its letters."""
    for w in words:
        if isinstance(v, Expr) and v.key in (from_tree(parse(w)).key, num(_SIDES[w]).key):
            return _SIDES[w]
    raise MathDomainError(f"The side is {', '.join(words[:-1])} or {words[-1]}.")


def t_near(e, at):
    return Answer(*li.near(_expr(e), _expr(at)))


def t_darboux(e, low, high=None, pieces=None):
    """Even pieces between two ends, or a list of cuts."""
    if high is None:
        return Answer(*sx.darboux(_expr(e), mx.vector(low)))
    if pieces is None:
        raise MathSyntaxError("This needs the number of pieces, too.", hint="An example: darboux(x^2, 0, 1, 4).")
    return Answer(*sx.darboux_even(_expr(e), _expr(low), _expr(high), _int(pieces)))


def t_supnorm(f, *rest):
    """One function between two ends, or the distance of two functions."""
    es_ = [_expr(e) for e in (f, *rest)]
    return Answer(*(fm.sup_norm if len(es_) == 3 else fm.sup_distance)(*es_))


def t_pointlimit(e, places):
    return Answer(*fm.point_limit(_expr(e), mx.vector(places) if isinstance(places, list) else [_expr(places)]))


def t_bisect(e, low, high, times=num(5)):
    return Answer(*li.bisect(_expr(e), _expr(low), _expr(high), _int(times)))


def t_diffquotient(e, at=None):
    return Answer(*li.difference_quotient(_expr(e), None if at is None else _expr(at)))


def t_rectangles(e, a, b, n, side=ONE):
    return Answer(*li.rectangles(_expr(e), _expr(a), _expr(b), _expr(n), _side(side, "left", "middle", "right")))


def t_byparts(e, f, a=None, b=None):
    if (a is None) != (b is None):
        raise MathSyntaxError("Give both limits or none.", hint="An example: byparts(x*e^x, x, 0, 1).")
    return Answer(*it.by_parts(*(None if v is None else _expr(v) for v in (e, f, a, b))))


def _measure(tool):
    """A tool that takes one or two functions, and the ends."""
    return lambda *args: Answer(*tool(*map(_expr, args)))


def _pieces(tool):
    return lambda e, a, b, n: Answer(*tool(_expr(e), _expr(a), _expr(b), _int(n, "a whole number of pieces")))


def t_taylor(e, at, order):
    e = _expr(e)
    return Answer(*en.taylor(e, al.pick_letter(e), _expr(at), _int(order)))


def t_taylorerror(e, at, order, place):
    e = _expr(e)
    return Answer(*en.taylor_error(e, al.pick_letter(e), _expr(at), _int(order), _expr(place)))


def t_powerseries(e, at=ZERO):
    e = _expr(e)
    return Answer(*en.power_series(e, al.pick_letter(e), _expr(at)))


def t_converges(e, x=None, start=ONE):
    e = _expr(e)
    return Answer(*en.converges(e, al.pick_letter(e) if x is None else _letter(x), _int(start)))


def t_interval(e, k, x, start=ONE):
    return Answer(*en.interval(_expr(e), _letter(k), _letter(x), _int(start)))


def t_partialsums(e, x, start, count):
    return Answer(*en.partial_sums(_expr(e), _letter(x), _int(start), _int(count)))


def t_extremes(e, a=None, b=None):
    if a is None:
        return Answer(*sh.turning_points(_expr(e)))
    if b is None:
        raise MathSyntaxError("A stretch needs two ends, such as extremes(x^3 - 3x, -3, 2).")
    return Answer(*sh.highest_and_lowest(_expr(e), _expr(a), _expr(b)))


def t_climbs(e):
    return Answer(*sh.climbs(_expr(e)))


def t_bends(e):
    return Answer(*sh.bends(_expr(e)))


def t_meanvalue(e, a, b):
    return Answer(*sh.mean_value(_expr(e), _expr(a), _expr(b)))


def t_linearize(e, at, value=None):
    return Answer(*sh.linearize(_expr(e), _expr(at), None if value is None else _expr(value)))


def t_newton(e, start, times=num(6)):
    e = sub(e.left, e.right) if isinstance(e, Rel) and e.op == "=" else _expr(e)
    return Answer(*sh.newton(e, _expr(start), _int(times)))


def t_lhopital(e, x, at=None, side=None):
    e = _expr(e)
    if at is None or (side is None and not (isinstance(x, Expr) and x.kind == "s")):
        x, at, side = sym(al.pick_letter(e)), x, at
    return Answer(*sh.lhopital(e, _letter(x), _expr(at), 0 if side is None else _side(side, "left", "right")))


def t_sketch(e):
    """Everything about a curve that helps to draw it. A line that can't be worked out is left out."""
    e = _expr(e)
    x = al.pick_letter(e)
    typed = tree_of(e)

    def kinds(what: str):
        return lambda: ", ".join(f"({_say(p)}, {_say(v)})" for p, v, kind in sh.extremes(e, x) if kind == what) or "none"

    def crossing():
        return to_text(al.solve(e, ZERO, x).tree())

    def symmetric():
        return {"even": "the same on both sides of the y-axis", "odd": "the same after half a turn around the origin"}.get(t_parity(e).value, "none")

    def bending(way: str):
        return lambda: " or ".join(r[0] for r in (sh.bends(e)[3] or {"rows": []})["rows"] if r[2] == way) or "nowhere"

    def going(way: str):
        return lambda: " or ".join(r[0] for r in (sh.climbs(e)[3] or {"rows": []})["rows"] if r[2] == way) or "nowhere"

    def turns():
        value = sh.bends(e)[0]
        return ", ".join(f"({_say(p)}, {_say(simplify(subs(e, {x: p})))})" for p in value) if isinstance(value, list) else to_text(tree(value))

    parts = [("domain", lambda: to_text(tree(t_domain(typed).value))), ("symmetry", symmetric), ("where it is 0", crossing), (f"at {x} = 0", lambda: _say(simplify(subs(e, {x: ZERO})))),
             ("asymptotes", lambda: to_text(tree(t_asymptotes(typed).value))), ("far to the left", lambda: _say(ca.limit(e, x, al.NEG_INF))), ("far to the right", lambda: _say(ca.limit(e, x, INF))), ("climbs", going("climbs")), ("falls", going("falls")),
             ("hills", kinds("maximum")), ("valleys", kinds("minimum")), ("bends upward", bending("upward")), ("bends downward", bending("downward")), ("inflection points", turns)]
    rows = []
    for name, make in parts:
        try:
            rows.append([name, make()])
        except MathError:
            continue
    d = simplify(ca.diff(e, x))
    return Answer(e, [("The derivative says where it climbs and falls.", tree_of(d)), ("The second derivative says which way it bends.", tree_of(simplify(ca.diff(d, x))))], "", {"head": ["what", "answer"], "rows": rows})


def _touching(e, at, across: bool) -> Answer:
    sides, steps = de.curve_line(e.left, e.right, _spot(at), across) if _two_letters(e) else de.graph_line(_expr(e), _expr(at), across)
    return Answer(Rel("=", *sides), steps)


def t_tangent(e, at):
    return _touching(e, at, False)


def t_normal(e, at):
    return _touching(e, at, True)


def _over(e, x, a, b, start, join):
    e, name, a, b = _expr(e), _letter(x), _int(a), _int(b)
    if b - a > 5000:
        raise MathLimitError("At most 5000 terms can be worked out.")
    out = start
    batch = []
    for k in range(a, b + 1):
        batch.append(subs(e, {name: num(k)}))
        if len(batch) > 200:
            out, batch = join(out, *batch), []
    return simplify(join(out, *batch))


def _endless(e, k, a):
    """A sum without an end: a geometric series, one with a known sum, or the reason why there is none."""
    try:
        return se.endless_sum(e, k, a)
    except MathUnsolvedError:
        found = en.known_sum(e, k, a)
    if found:
        return found
    if letters(e) == [k]:
        word, steps, _, _ = en.converges(e, k, a)
        if word == "diverges":
            raise MathDomainError(f"This series has no sum. {steps[-1][0]}")
        raise MathUnsolvedError("This series settles, but SparkQuill knows no exact sum for it.", hint=f"See what it gets close to with partialsums({_say(e)}, {k}, {a}, 50).")
    raise MathUnsolvedError("SparkQuill knows no exact sum for this series.", hint="It knows geometric series, and those of e^x, sines, cosines, logarithms and arctangents.")


def t_sum(e, x, a, b):
    e, name, a, b = _expr(e), _letter(x), _int(a), _expr(b)
    if b.key == "#inf":
        return Answer(*_endless(e, name, a))
    if letters(b):
        return Answer(*se.closed_sum(e, name, a, b))
    if _int(b) - a > 5000:
        try:
            return Answer(*se.closed_sum(e, name, a, b))
        except MathUnsolvedError:
            raise MathLimitError("At most 5000 terms can be worked out.") from None
    total = _over(e, x, num(a), b, ZERO, add)
    return Answer(total, se.sum_steps(e, name, a, _int(b), total))


def t_sequence(*vs):
    return Answer(*se.find_rule(_data(vs)))


def t_terms(e, x, a, b):
    return se.terms(_expr(e), _letter(x), _int(a), _int(b))


def t_iterate(e, x, start, count):
    names, first = (v if isinstance(v, list) else [v] for v in (x, start))
    return se.iterate(_expr(e), [_letter(v) for v in names], [_expr(v) for v in first], _int(count))


def t_pascal(n):
    n = _int(n)
    if not 0 <= n <= 60:
        raise MathLimitError("A row of Pascal's triangle has a number from 0 to 60 here.")
    return Answer([num(math.comb(n, k)) for k in range(n + 1)], note="The top row, with only a 1, is row 0.")


def t_product(e, x, a, b):
    return _over(e, x, a, b, ONE, mul)


def t_ode(e, start, end, steps=None):
    e = _expr(e)
    x0, y0 = _flat(start)[0]
    n = _int(steps) if steps is not None else 100
    pts = ca.ode(e, _float(x0), _float(y0), _float(end), n)
    show = sorted({(2 * k * n + 10) // 20 for k in range(11)}) if n > 10 else range(n + 1)
    return Answer(float(decimal(pts[-1][1], 8)), note="The value of y at the end, by Runge and Kutta's method.",
                  table={"head": ["x", "y"], "rows": [[decimal(pts[k][0], 8), decimal(pts[k][1], 8)] for k in show]})


def t_dsolve(*trees):
    return Answer(*dq.dsolve(*trees))


def t_issolution(f, *trees):
    return Answer(*dq.is_solution(f, *trees))


def t_euler(eq, start, end, steps):
    return Answer(*dq.euler(eq, start, end, steps))


def t_rests(*trees):
    return Answer(*dq.rests(*trees))


def t_grad(e, names):
    return [simplify(ca.diff(_expr(e), _letter(x))) for x in mx.vector(names)]


def t_jacobian(fs, names):
    return [t_grad(f, names) for f in mx.vector(fs)]


def _equation(e) -> bool:
    if isinstance(e, Rel) and e.op != "=":
        raise MathSyntaxError("This needs an equation or a function, not an inequality.")
    return isinstance(e, Rel)


def _with_sides(found: tuple) -> Answer:
    (left, right), *more = found
    return Answer(Rel("=", left, right), *more)


def t_partial(e, *names):
    xs = [_letter(x) for x in names]
    if not _equation(e):
        return Answer(*sf.partial(_expr(e), xs))
    if len(xs) > 1:
        raise MathSyntaxError("For an equation, give one letter.")
    return Answer(*sf.partial_of_equation(e.left, e.right, xs[0]))


def t_gradient(e, at=None):
    return Answer(*sf.gradient(_expr(e), None if at is None else _point(at)))


def t_slopeto(e, at, way):
    return Answer(*sf.slope_toward(_expr(e), _point(at), _point(way)))


def t_steepest(e, at):
    return Answer(*sf.steepest(_expr(e), _point(at)))


def t_tangentplane(e, at):
    return _with_sides(sf.tangent_plane_of_equation(e.left, e.right, _point(at)) if _equation(e) else sf.tangent_plane(_expr(e), _point(at)))


def t_nearby(e, at, place=None):
    return Answer(*sf.nearby(_expr(e), _point(at), None if place is None else _point(place)))


def t_errorof(e, at, off):
    return Answer(*sf.error_of(_expr(e), _point(at), _point(off)))


def t_hessian(e, at=None):
    return Answer(*sf.hessian(_expr(e), None if at is None else _point(at)))


def t_level(e, height):
    return _with_sides(sf.level(_expr(e), height if isinstance(height, Expr) else _point(height)))


def _rule(e) -> tuple[str, Expr]:
    if not isinstance(e, Rel) or e.op != "=" or not isinstance(e.left, Expr) or e.left.kind != "s":
        raise MathSyntaxError("This needs a rule for one letter, such as x = 1.")
    return e.left.name, _expr(e.right)


def t_cut(e, rule):
    return _with_sides(sf.cut(e.left, e.right, *_rule(rule)) if _equation(e) else sf.cut(_expr(e), None, *_rule(rule)))


def t_critical(e):
    return Answer(*pk.critical(_expr(e)))


def t_secondtest(e, at):
    return Answer(*pk.second_test(_expr(e), _point(at)))


def t_closeup(e, at):
    return Answer(*pk.close_up(_expr(e), _point(at)))


def t_lagrange(e, *rules):
    if not all(_equation(r) for r in rules):
        raise MathSyntaxError("The rule is an equation, such as x + y = 10.")
    return Answer(*pk.lagrange(_expr(e), [(r.left, r.right) for r in rules]))


def t_within(e, *region):
    if isinstance(region[0], Rel):
        rule = region[0]
        if len(region) > 1 or rule.op not in ("<", "<=", ">", ">="):
            raise MathSyntaxError("The region is one inequality, such as x^2 + y^2 <= 4, or its corners.")
        return Answer(*pk.within_rule(_expr(e), *((rule.left, rule.right) if rule.op[0] == "<" else (rule.right, rule.left))))
    if len(region) < 2:
        raise MathSyntaxError("Give two opposite corners of a rectangle, or all the corners of the region.")
    return Answer(*pk.within_corners(_expr(e), [_point(p) for p in region]))


def t_descend(e, start, size, count):
    return Answer(*pk.descend(_expr(e), _point(start), _expr(size), _int(count)))


def _span(v, count: int = 3) -> tuple:
    """A letter with its two borders, such as (x, 0, 2)."""
    if not isinstance(v, list) or len(v) != count or not all(isinstance(p, Expr) for p in v) or v[0].kind != "s":
        raise MathSyntaxError("This needs a letter with its start, such as (x, 1). The letters e and i are taken, because they're numbers." if count == 2 else "This needs a range: a letter, where it starts and where it ends, such as (x, 0, 2)." if count == 3 else "This needs a range with a number of parts, such as (x, 0, 2, 4).")
    return (v[0].name, *v[1:])


def _spans(ranges) -> list[tuple]:
    return [_span(r) for r in ranges]


def _grid(v) -> tuple:
    x, a, b, n = _span(v, 4)
    return x, a, b, _int(n)


def _with_spans(work: Callable) -> Callable:
    """A tool for a function and two or three ranges."""
    return lambda e, *ranges: Answer(*work(_expr(e), _spans(ranges)))


def _round_spans(kind: str) -> Callable:
    return lambda e, *ranges: Answer(*vo.in_round(_expr(e), _spans(ranges), kind))


def t_areafactor(*places):
    return Answer(*vo.area_factor([_expr(p) for p in places]))


def t_gridsum(e, *ranges):
    return Answer(*vo.grid_sum(_expr(e), [_grid(r) for r in ranges]))


def _for_curve(work: Callable) -> Callable:
    """A tool for a curve and maybe a moment."""
    return lambda curve, at=None: Answer(*work(_point(curve), None if at is None else _expr(at)))


def _for_field(work: Callable) -> Callable:
    """A tool for a field and maybe a point."""
    return lambda field, at=None: Answer(*work(_point(field), None if at is None else _point(at)))


def t_curvelength(curve, span):
    return Answer(*fi.curve_length(_point(curve), _span(span)))


def t_motion(push, v0, start):
    return Answer(*fi.motion(_point(push), _point(v0), _point(start)))


def t_alongcurve(e, curve, span):
    return Answer(*fi.along_curve(_expr(e), _point(curve), _span(span)))


def _is_span(v) -> bool:
    return isinstance(v, list) and len(v) == 3 and isinstance(v[0], Expr) and v[0].kind == "s"


def t_work(field, first, *more):
    if len(more) == 1 and _is_span(more[0]):
        return Answer(*fi.work(_point(field), _point(first), _span(more[0])))
    return Answer(*fi.work_on_lines(_point(field), [_point(p) for p in (first, *more)]))


def t_drift(field, start, size, count):
    return Answer(*fi.drift(_point(field), _point(start), _expr(size), _int(count)))


def t_fluxacross(field, first, *more):
    if len(more) == 1 and _is_span(more[0]):
        return Answer(*fl.flux_across(_point(field), _point(first), _span(more[0])))
    return Answer(*fl.flux_across_lines(_point(field), [_point(p) for p in (first, *more)]))


def t_enclosed(first, *more):
    if len(more) == 1 and _is_span(more[0]):
        return Answer(*fl.enclosed(_point(first), _span(more[0])))
    return Answer(*fl.enclosed_corners([_point(p) for p in (first, *more)]))


def _over_ranges(work: Callable) -> Callable:
    """A tool for a field or a surface, and ranges."""
    return lambda first, *ranges: Answer(*work(_point(first), _spans(ranges)))


def _on_surface(work: Callable) -> Callable:
    """A tool for a field, a surface and two ranges."""
    return lambda field, surface, *ranges: Answer(*work(_point(field), _point(surface), _spans(ranges)))


def t_oversurface(e, surface, *ranges):
    return Answer(*fl.over_surface(_expr(e), _point(surface), _spans(ranges)))


def t_laplacian(e, at=None):
    return Answer(*fl.laplacian(_expr(e), None if at is None else _point(at)))


def t_planelimit(e, at):
    return Answer(*sf.plane_limit(_expr(e), _point(at)))


def t_chain(e, *rules):
    return Answer(*sf.chain(_expr(e), [_rule(r) for r in rules]))


def t_det(m):
    m = mx.check(m, True)
    return Answer(*(mc if len(m) > 3 else sy).determinant(m))


def t_inv(m):
    return Answer(*sy.inverse(mx.check(m, True)))


def t_transpose(m):
    return mx.transpose(mx.check(m))


def t_rref(m):
    done, _, steps = mx.rref(m)
    return Answer(done, [(s, tree(g)) for s, g in steps])


def t_matmul(a, b):
    return Answer(*sy.matmul(a, b))


def _sides(rels) -> list[tuple[Expr, Expr]]:
    rels = rels[0] if len(rels) == 1 and isinstance(rels[0], list) else rels
    if not rels or not all(isinstance(r, Rel) and r.op == "=" for r in rels):
        raise MathSyntaxError("This needs equations.", hint=sy.HOW_SYSTEM)
    return [(r.left, r.right) for r in rels]


def t_augmented(*rels):
    return Answer(*sy.augmented(_sides(rels)))


def t_gauss(*rels):
    return Answer(*sy.gauss(_sides(rels)))


def t_cramer(*rels):
    return Answer(*sy.cramer(_sides(rels)))


def t_apart(e):
    return Answer(*sy.apart(_expr(e)))


def t_rank(m):
    return Answer(*sn.rank(m))


def _several(vs) -> list:
    """Vectors one after the other, or in one more pair of brackets."""
    return vs[0] if len(vs) == 1 and isinstance(vs[0], list) and vs[0] and isinstance(vs[0][0], list) else list(vs)


def t_relation(*vs):
    return Answer(*sn.relation(_several(vs)))


def t_independent(*vs):
    return Answer(*sn.independent(_several(vs)))


def t_basis(*vs):
    return Answer(*bs.basis(_several(vs)))


def t_interpolate(*points):
    return Answer(*bs.through(_several(points)))


def t_pca(*points):
    return Answer(*st.pca(_several(points)))


def t_charpoly(m):
    return mx.charpoly(m)


def t_trace(m):
    m = mx.check(m, True)
    return simplify(add(*(m[i][i] for i in range(len(m)))))


def t_identity(n):
    return mx.identity(_int(n))


def t_dot(a, b):
    return Answer(*vec.dot(a, b))


def t_cross(a, b):
    return Answer(*sp.cross(a, b))


def t_norm(a):
    return Answer(*vec.length(a))


def t_unit(a):
    return Answer(*vec.unit(a))


def t_angle(a, b):
    return Answer(*vec.between(a, b))


def t_proj(a, b):
    return Answer(*vec.shadow(a, b))


def t_orthonormal(*vs):
    return Answer(*pp.orthonormal(_several(vs)))


def t_straighten(*vs):
    return Answer(*pp.straighten(_several(vs)))


def t_perp(*vs):
    return Answer(*pp.perp(_several(vs)))


def t_projector(*vs):
    return Answer(*pp.projector(_several(vs)))


def t_polyfit(n, *points):
    return Answer(*pp.polyfit(n, _several(points)))


def _listed(tool, check=None):
    """A tool for one list of numbers."""
    return lambda *vs: Answer(*tool((check or _numbers)(vs)))


def _picked(tool):
    """A tool that picks values out of a list, or finds none."""
    def go(*vs):
        found, steps, note, table = tool(_numbers(vs))
        return Answer(SetOf.of(found) if found else ("word", "none"), steps, note, table)
    return go


def _spread(is_sample: bool, is_root: bool):
    return lambda *vs: Answer(*da.spread(_data(vs), is_sample, is_root))


def t_bins(vs, width):
    return Answer(*da.bins(_numbers([vs]), _expr(width)))


def t_wmean(vs, ws):
    vs, ws = _data([vs]), _data([ws])
    mx.same_length(vs, ws)
    return Answer(*da.weighted(vs, ws))


def t_zscore(x, m, sd):
    return Answer(*da.score(_expr(x), _expr(m), _expr(sd)))


def t_percentile(vs, p):
    return Answer(*da.percentile(_numbers([vs]), _expr(p)))


SURE = num(19, 20)   # the level of an interval, if you don't say another one


def _pairs(xs, ys) -> tuple[list[Expr], list[Expr]]:
    xs, ys = _numbers([xs]), _numbers([ys])
    mx.same_length(xs, ys)
    return xs, ys


def _paired(tool):
    """A tool for two lists that belong together."""
    return lambda xs, ys: Answer(*tool(*_pairs(xs, ys)))


def t_linreg(xs, ys):
    (slope, start), steps, note, table = cn.best_line(*_pairs(xs, ys))
    return Answer(Rel("=", sym("y"), add(mul(slope, sym("x")), start)), steps, note, table)


def t_predict(xs, ys, x):
    return Answer(*cn.predict(*_pairs(xs, ys), _expr(x)))


def t_slopeinterval(xs, ys, level=SURE):
    return Answer(*cn.slope_interval(*_pairs(xs, ys), _expr(level)))


def t_forecast(xs, ys, x, level=SURE):
    return Answer(*cn.forecast(*_pairs(xs, ys), _expr(x), _expr(level)))


def t_normcdf(x, mean=ZERO, sd=ONE):
    return Answer(*di.below(*map(_expr, (x, mean, sd))))


def t_normbetween(low, high, mean=ZERO, sd=ONE):
    return Answer(*di.between(*map(_expr, (low, high, mean, sd))))


def t_norminv(p, mean=ZERO, sd=ONE):
    return Answer(*di.value_at(*map(_expr, (p, mean, sd))))


def t_binompdf(n, p, k):
    return Answer(*di.exactly(_int(n), _expr(p), _int(k)))


def t_binomcdf(n, p, k):
    return Answer(*di.from_to(_int(n), _expr(p), min(0, _int(k)), _int(k)))


def t_binombetween(n, p, low, high):
    return Answer(*di.from_to(_int(n), _expr(p), _int(low), _int(high)))


def t_binomial(n, p):
    return Answer(*di.hits(_int(n), _expr(p)))


def _first(tool):
    """A tool for the wait for a first hit."""
    return lambda p, k: Answer(*tool(_expr(p), _int(k)))


def t_expcdf(mean, x):
    return Answer(*di.waiting(_expr(mean), _expr(x)))


def t_tcdf(t, df):
    return nt.t_cdf(_float(t), _float(df))


def t_chi2cdf(x, df):
    return nt.chi2_cdf(_float(x), _float(df))


def t_perm(n, k):
    return Answer(*pr.arrangements(_int(n), _int(k)))


def t_comb(n, k):
    return Answer(*pr.choices(_int(n), _int(k)))


def _chances(tool):
    """A tool for a few probabilities."""
    return lambda *ps: Answer(*tool(*map(_expr, ps)))


def t_atleastone(p, n):
    return Answer(*pr.at_least_one(_expr(p), _int(n)))


def t_rearrange(*sizes):
    return Answer(*pr.groups([_int(k) for k in _data(sizes)]))


def t_draws(good, everything, draws, hits):
    return Answer(*pr.draw(*map(_int, (good, everything, draws, hits))))


def t_birthday(people, days=None):
    return Answer(*pr.birthday(_int(people), 365 if days is None else _int(days)))


def _expected(tool, *more):
    """A tool for values and their chances."""
    def go(vs, ps):
        vs, ps = _data([vs]), _data([ps])
        mx.same_length(vs, ps)
        return Answer(*tool(vs, ps, *more))
    return go


def t_tinterval(first, second=None, n=None, level=None):
    if isinstance(first, list):
        if n is not None:
            raise MathSyntaxError("For a list, only add how sure you want to be, such as tinterval([4, 6, 11], 0.95).")
        return Answer(*sa.from_list(_numbers([first]), SURE if second is None else _expr(second)))
    if second is None or n is None:
        raise MathSyntaxError("This needs the mean, the standard deviation and how many values there are, such as tinterval(52, 6, 9), or a list.")
    return Answer(*sa.from_sample(_expr(first), _expr(second), _int(n), SURE if level is None else _expr(level)))


def t_zinterval(mean, sd, n, level=SURE):
    return Answer(*sa.known_spread(_expr(mean), _expr(sd), _int(n), _expr(level)))


def _of_hits(tool):
    """A tool for hits in a sample, and how sure to be."""
    return lambda hits, n, level=SURE: Answer(*tool(_int(hits), _int(n), _expr(level)))


def t_meandiff(m1, sd1, n1, m2, sd2, n2, level=SURE):
    return Answer(*sa.mean_gap(_expr(m1), _expr(sd1), _int(n1), _expr(m2), _expr(sd2), _int(n2), _expr(level)))


def t_propdiff(h1, n1, h2, n2, level=SURE):
    return Answer(*sa.share_gap(_int(h1), _int(n1), _int(h2), _int(n2), _expr(level)))


def t_meansize(margin, sd, level=SURE):
    return Answer(*sa.size_for_mean(_expr(margin), _expr(sd), _expr(level)))


def t_propsize(margin, level=SURE, p=HALF):
    return Answer(*sa.size_for_share(_expr(margin), _expr(level), _expr(p)))


def t_bootstrap(vs, runs=None, seed=None):
    return Answer(*sa.bootstrap(_numbers([vs]), 1000 if runs is None else _int(runs), 1 if seed is None else _int(seed)))


def t_proptest(hits, n, third, fourth=None):
    """One share against a claim, or two shares against each other."""
    if fourth is None:
        return Answer(*hy.one_share(_int(hits), _int(n), _expr(third)))
    return Answer(*hy.two_shares(_int(hits), _int(n), _int(third), _int(fourth)))


def t_ttest(first, second=None, sd=None, n=None):
    if isinstance(first, list):
        if sd is not None:
            raise MathSyntaxError("For a list, only add what the mean should be, or a second list.")
        if isinstance(second, list):
            return Answer(*hy.two_lists(_numbers([first]), _numbers([second])))
        return Answer(*hy.from_list(_numbers([first]), ZERO if second is None else _expr(second)))
    if sd is None or n is None:
        raise MathSyntaxError("This needs the mean, what it should be, the standard deviation and how many values there are, such as ttest(52, 50, 6, 9), or a list.")
    return Answer(*hy.from_sample(_expr(first), _expr(second), _expr(sd), _int(n)))


def t_ztest(first, second, third, n, sd2=None, n2=None):
    """One mean against a claim, or two means against each other."""
    if sd2 is None:
        return Answer(*hy.known_spread(_expr(first), _expr(second), _expr(third), _int(n)))
    if n2 is None:
        raise MathSyntaxError("For two groups, this needs the mean, the standard deviation and the number of values of both, such as ztest(83, 12, 40, 78, 10, 50).")
    return Answer(*hy.two_means(_expr(first), _expr(second), _int(third), _expr(n), _expr(sd2), _int(n2)))


def t_shuffle(first, second, runs=None, seed=None):
    return Answer(*hy.shuffle(_numbers([first]), _numbers([second]), 1000 if runs is None else _int(runs), 1 if seed is None else _int(seed)))


def t_chisqfit(seen, shares=None):
    return Answer(*hy.fits(_numbers([seen]), None if shares is None else _numbers([shares])))


def t_chisqtable(m):
    return Answer(*hy.connected([_numbers([row]) for row in mx.check(m)]))


def t_testpower(gap, sd, n, alpha=num(1, 20)):
    return Answer(*hy.power_of(_expr(gap), _expr(sd), _int(n), _expr(alpha)))


def t_testsize(gap, sd, power_=num(4, 5), alpha=num(1, 20)):
    return Answer(*hy.size_for(_expr(gap), _expr(sd), _expr(power_), _expr(alpha)))


def t_dice(count, sides=None):
    return Answer(*pr.dice(_int(count), 6 if sides is None else _int(sides)))


def t_tries(p, n, seed=None):
    return Answer(*pr.tries(_expr(p), _int(n), 1 if seed is None else _int(seed)))


def _whole(work: Callable, shape: str = ""):
    """A tool for whole numbers. The shape says how its value is written."""
    def tool(*ns):
        found, *more = work(*map(_int, ns))
        if shape == "list":
            found = [num(v) for v in found]
        elif shape == "grid":
            found = [[num(v) for v in row] for row in found]
        elif isinstance(found, list):
            found = SetOf(tuple([num(x) for x in v] if isinstance(v, tuple) else num(v) for v in found))
        return Answer(found, *more)
    return tool


def _exact(v):
    """An exact number that isn't a root or the like, as a fraction."""
    v = simplify(_expr(v))
    if not is_num(v):
        raise MathSyntaxError("This needs whole numbers or fractions.", hint="Write 3/4 or 1 3/4.")
    return v.args[0]


def _parts(work: Callable):
    """A tool for fractions."""
    return lambda *vs: Answer(*work(*map(_exact, vs)))


def _percents(work: Callable):
    """A tool for fractions that takes 15 and 15% for the same thing."""
    def bare(t):
        if t[0] == "div" and t[2][0] == "pct":   # 3/8% is 3/8 of a percent here
            return ("div", t[1], t[2][1])
        return ("neg", bare(t[1])) if t[0] == "neg" else t[1] if t[0] == "pct" else t
    return lambda *ts: Answer(*work(*(_exact(_number(bare(t))) for t in ts)))


def _by_hand(t, found: Answer, least: int = 2) -> Answer:
    """What a calculation comes to, with every step if its numbers are whole or fractions."""
    steps, note = sg.one_step(t) or co.in_order(t), ""
    if not steps:
        steps, note = pt.in_parts(t) or ([], "")
        if len(steps) < least and steps[:1] and steps[0][0] in ("Add.", "Subtract.", "Multiply.", "Divide.", "Take the power."):
            steps = []
    return Answer(found.value, steps, found.note or note)


def t_bysteps(t):
    a = _by_hand(t, Answer(simplify(_number(t))), least=1)
    if not a.steps:
        raise MathSyntaxError("This needs a calculation with whole numbers or fractions.", hint="Try 20 - 2*(1 + 3)^2/4 or 3/4 + 5/6.")
    return a


def _fold(work: Callable):
    return lambda *vs: Answer(*work([_int(v) for v in _data(vs)]))


def t_dioph(a, b, c):
    found, *more = wh.pairs(_int(a), _int(b), _int(c))
    if found[0] != "word":
        found = [add(num(start), mul(num(go), sym("k"))) for start, go in found]
    return Answer(found, *more)


def t_mod(a, n):
    left = from_tree(("call", "mod", tree_of(_expr(a)), tree_of(_expr(n))))
    if is_int(_expr(a)) and is_int(_expr(n)) and _int(n) > 0:
        return Answer(left, wh.rest(_int(a), _int(n))[1])
    return left


def t_primes(a, b=None):
    low, high = (2, _int(a)) if b is None else (_int(a), _int(b))
    return [num(p) for p in nt.primes(low, high)]


def t_nextprime(n):
    k = max(2, _int(n) + 1)
    while not nt.is_prime(k):
        k += 1
    return k


def t_crt(rests, mods):
    rests, mods = [_int(v) for v in mx.vector(rests)], [_int(v) for v in mx.vector(mods)]
    mx.same_length(rests, mods)
    return Answer(*wh.clocks(rests, mods))


def t_affine(a, b):
    (back, rest), *more = lk.affine(_int(a), _int(b))
    return Answer(add(mul(num(back), sym("x")), num(rest)), *more)


def _whole_point(v) -> tuple[int, int]:
    """A point with two whole numbers."""
    v = mx.vector(v)
    if len(v) != 2:
        raise MathShapeError("This needs points with two numbers each.", hint="Write (3, 6).")
    return _int(v[0]), _int(v[1])


def _on_curve(work: Callable, spots: int):
    """A tool for a curve y^2 = x^3 + a x + b modulo p: three numbers, some points, and maybe more numbers."""
    def tool(a, b, p, *more):
        found, *rest = work(_int(a), _int(b), _int(p), *map(_whole_point, more[:spots]), *map(_int, more[spots:]))
        return Answer([num(v) for v in found] if isinstance(found, list) else found, *rest)
    return tool


def t_primroot(n):
    return nt.primitive_root(_int(n))


def t_fibonacci(n):
    return nt.fibonacci(_int(n))


def t_contfrac(x):
    x = _expr(x)
    if x.kind != "n":
        raise MathDomainError("This needs a fraction or a decimal.")
    out = []
    v = x.args[0]
    while len(out) < 60:
        k = math.floor(v)
        out.append(num(k))
        if v == k:
            break
        v = 1 / (v - k)
    return out


# logic: a tree whose letters are true or false

def t_follows(premises, end):
    return Answer(*lo.follows(list(premises[3:]) if premises[0] == "group" else [premises], end))


def _statement(t) -> bool:
    """Whether a statement about numbers is true, with logic, equations and tools in it."""
    kind = t[0]
    if kind in _LOGIC:
        vs = [_statement(x) for x in t[1:]]
        return lo.truth((kind, *(lo.TRUE if v else lo.FALSE for v in vs)), {})
    if kind == "rel":
        return _holds(t)
    v = value_of(t)
    v = v[1] == "true" if v in (lo.TRUE, lo.FALSE) else v
    if not isinstance(v, bool):
        raise MathSyntaxError("This needs a statement that is true or false for each number, such as n^2 >= n.")
    return v


_TRIES = [0]


def _check(t) -> bool:
    """Whether a statement is true. Only so many can be checked for one line."""
    _TRIES[0] += 1
    if _TRIES[0] > lo.MAX_TRIES:
        raise MathLimitError(f"At most {lo.MAX_TRIES} values can be tried.")
    return _statement(t)


def _each(kind: str, t, letter, *where):
    if letter[0] != "sym":
        raise MathSyntaxError("This needs a letter, such as n.")
    if len(where) == 1:
        values = list(_set(value_of(where[0])).items)
    else:
        a, b = (_int(value_of(w)) for w in where)
        if b - a >= lo.MAX_TRIES:
            raise MathLimitError(f"At most {lo.MAX_TRIES} values can be tried.")
        values = [num(k) for k in range(a, b + 1)]
    if any(not isinstance(v, Expr) for v in values):
        raise MathSyntaxError("This needs numbers to try.")
    return Answer(*lo.each(kind, letter[1], values, lambda v: _put(t, letter, tree_of(v)), _check))


def _key(v) -> str:
    return to_text(_member(v))


def _members(v) -> dict[str, Any]:
    """The members of a set by their names."""
    return {_key(x): x for x in _set(v).items}


def t_size(a):
    return len(_set(a).items)


def t_union(*sets):
    return SetOf.of(v for s in sets for v in _set(s).items)


def t_intersect(first, *sets):
    others = [_members(s) for s in sets]
    return SetOf.of(v for k, v in _members(first).items() if all(k in o for o in others))


def t_difference(a, b):
    drop = _members(b)
    return SetOf.of(v for k, v in _members(a).items() if k not in drop)


def t_symdiff(a, b):
    a, b = _members(a), _members(b)
    return SetOf.of([*(v for k, v in a.items() if k not in b), *(v for k, v in b.items() if k not in a)])


def t_complement(a, everything):
    a, everything = _members(a), _members(everything)
    outside = next((k for k in a if k not in everything), None)
    if outside is not None:
        raise MathDomainError(f"{outside} is in the first set, but not in the one with everything.")
    return SetOf.of(v for k, v in everything.items() if k not in a)


def t_subset(a, b):
    a, b = _members(a), _members(b)
    out = next((k for k in a if k not in b), None)
    if out is not None:
        return Answer(False, note=f"{out} is in the first set, but not in the second.")
    return Answer(True, note="They're equal." if len(a) == len(b) else "It's a proper subset: the second set has more.")


def t_sameset(a, b):
    a, b = _members(a), _members(b)
    for one, other, words in ((a, b, "first"), (b, a, "second")):
        out = next((k for k in one if k not in other), None)
        if out is not None:
            return Answer(False, note=f"{out} is only in the {words} set.")
    return Answer(True, note="They have the same members. The order doesn't count.")


_NAMES_OF_SETS = "ABC"


def t_regions(*sets):
    """Which members are in which of the sets, and the sum that counts each of them once."""
    sets = [_members(s) for s in sets]
    names = _NAMES_OF_SETS[:len(sets)]
    everything = SetOf.of(v for s in sets for v in s.values())
    choices = [c for size in range(1, len(sets) + 1) for c in itertools.combinations(range(len(sets)), size)]
    shown = []
    for chosen in choices:
        inside = SetOf.of(v for v in everything.items if [i for i, s in enumerate(sets) if _key(v) in s] == list(chosen))
        where = "only " + names[chosen[0]] if len(chosen) == 1 else " and ".join(names[i] for i in chosen)
        shown.append([where, _key(inside), str(len(inside.items))])
    sizes = [(len(c) % 2, len(t_intersect(*(SetOf(tuple(sets[i].values())) for i in c)).items)) for c in choices]
    total = " ".join(f"{'+' if plus else '-'} {n}" for plus, n in sizes).removeprefix("+ ")
    step = ("Add the sizes, take away what was counted twice" + (", and add what's in all three" if len(sets) == 3 else "") + f": {total} = {len(everything.items)}.", None)
    return Answer(everything, [step], f"It has {len(everything.items)} member{'' if len(everything.items) == 1 else 's'}.", {"head": ["where", "members", "size"], "rows": shown})


def t_powerset(a):
    items = _set(a).items
    if len(items) > 8:
        raise MathLimitError("A power set is listed for at most 8 values.")
    out = SetOf.of(SetOf(tuple(v for i, v in enumerate(items) if k >> i & 1)) for k in range(2 ** len(items)))
    return Answer(out, note=f"It has {len(out.items)} set{'' if len(out.items) == 1 else 's'} in it.")


_MOST_PAIRS = 400


def _listing(a, k, pick, what: str, count) -> SetOf:
    items = _set(a).items
    k = len(items) if k is None else _int(k)
    if k < 0 or count(len(items), k) > _MOST_PAIRS:
        raise MathLimitError(f"That is more than {_MOST_PAIRS} {what}.") if k >= 0 else MathDomainError("Counting needs whole numbers from 0 up.")
    found = list(pick(items, k))
    return Answer(SetOf(tuple(found)), note=f"It has {len(found)} member{'' if len(found) == 1 else 's'}.")


def t_choices(a, k):
    """Every choice of k members, where the order doesn't count."""
    return _listing(a, k, lambda items, k: map(SetOf, itertools.combinations(items, k)), "choices", math.comb)


def t_orders(a, k=None):
    """Every order of the members, or of k of them."""
    if len(_set(a).items) < 2 or k is not None and _int(k) == 1:
        raise MathDomainError("An order needs at least two members.")
    return _listing(a, k, lambda items, k: map(list, itertools.permutations(items, k)), "orders", math.perm)


def _counted(tool):
    """A counting tool for whole numbers."""
    return lambda *ns: Answer(*tool(*map(_int, ns)))


def _coins(v) -> list[int]:
    return [_int(c) for c in (v.items if isinstance(v, SetOf) else _data([v] if isinstance(v, (list, Expr)) else v))]


def _row_of(v) -> list[Expr]:
    return [v] if isinstance(v, Expr) else _data([v])


def t_recur(rule, starts, extra=None):
    return Answer(*ct.recur(_row_of(rule), _row_of(starts), None if extra is None else _expr(extra)))


def t_unroll(rule, starts, last, extra=None):
    return Answer(*ct.unroll(_row_of(rule), _row_of(starts), _int(last), None if extra is None else _expr(extra)))


def t_pairs(a, b):
    if len(_set(a).items) * len(_set(b).items) > _MOST_PAIRS:
        raise MathLimitError(f"That is more than {_MOST_PAIRS} pairs.")
    return SetOf(tuple([x, y] for x in _set(a).items for y in _set(b).items))


# --- relations: sets of pairs ---------------------------------------------------

def _pairs_of(v) -> list[list]:
    items = _set(v).items
    if not all(isinstance(p, list) and len(p) == 2 for p in items):
        raise MathSyntaxError("This needs a set of pairs, such as {(1, 2), (2, 3)}.")
    if len(items) > _MOST_PAIRS:
        raise MathLimitError(f"That is more than {_MOST_PAIRS} pairs.")
    return list(items)


def _relation(v, members=None) -> tuple[list, list, Callable]:
    """The pairs and the members by their names, and a way back from the names."""
    pairs = _pairs_of(v)
    items = _set(members).items if members is not None else SetOf.of(x for p in pairs for x in p).items
    back = {_key(x): x for x in [*items, *(x for p in pairs for x in p)]}
    return [(_key(a), _key(b)) for a, b in pairs], [_key(x) for x in items], back.__getitem__


def _as_pairs(pairs, back) -> SetOf:
    return SetOf(tuple([back(a), back(b)] for a, b in pairs))


def t_properties(pairs, members=None):
    names, items, _ = _relation(pairs, members)
    return Answer(*links.properties(names, items))


def t_classes(pairs, members=None):
    names, items, back = _relation(pairs, members)
    found, steps, note = links.classes(names, items)
    return Answer(SetOf(tuple(SetOf(tuple(map(back, c))) for c in found)), steps, note)


def t_closure(pairs):
    names, items, back = _relation(pairs)
    found, steps, note = links.closure(names, items)
    return Answer(_as_pairs(found, back), steps, note)


def t_hasse(pairs):
    names, items, back = _relation(pairs)
    found, steps, note = links.hasse(names, items)
    return Answer(_as_pairs(found, back), steps, note)


def t_toposort(pairs, members=None):
    names, items, back = _relation(pairs, members)
    found, steps, note = links.toposort(names, items)
    return Answer([back(m) for m in found], steps, note)


def _net_of(v, way: bool = False) -> tuple[list, list[tuple[int, int, int]]]:
    """The dots of a network and its lines, from pairs, triples with a number, and dots without a line."""
    if not isinstance(v, SetOf) or not v.items:
        raise MathSyntaxError("This needs a set of lines, such as {(a, b), (b, c)}.", hint="Write (a, b, 7) for a line with a length, and a name without brackets for a dot without a line.")
    ends = [p for p in v.items if isinstance(p, list)]
    if not all(len(p) in (2, 3) for p in ends):
        raise MathSyntaxError("A line is a pair such as (a, b), or a triple such as (a, b, 7).")
    every = {_key(x): x for x in [*(x for p in ends for x in p[:2]), *(x for x in v.items if not isinstance(x, list))]}
    dots = sorted(every.values(), key=lambda x: (0, evalf(x), "") if isinstance(x, Expr) and is_num(x) else (1, 0.0, _key(x)))  # the letter e is no number here
    place = {_key(x): i for i, x in enumerate(dots)}
    lines: dict[tuple[int, int], int] = {}
    for p in ends:
        a, b = place[_key(p[0])], place[_key(p[1])]
        size = _int(p[2], "a whole number for each line") if len(p) == 3 else 1
        if a == b:
            raise MathDomainError(f"A line has to join two different dots, but both ends are {_key(p[0])}.")
        if size < 0:
            raise MathDomainError("The number of a line can't be negative.")
        if size > 10 ** 9:
            raise MathLimitError("The number of a line can be a billion at most.")
        ends_ = (a, b) if way else (min(a, b), max(a, b))
        if lines.setdefault(ends_, size) != size:
            raise MathDomainError(f"The line from {_key(p[0])} to {_key(p[1])} has two different numbers.")
    return dots, sorted((a, b, w) for (a, b), w in lines.items())


def _dot(dots: list, x) -> int:
    names = [_key(d) for d in dots]
    if _key(x) not in names:
        raise MathDomainError(f"{_key(x)} isn't a dot of this network.")
    return names.index(_key(x))


def _drawn(work: Callable, shape: str = ""):
    """A tool for networks. The shape says what the places in its value stand for."""
    def tool(v, *more):
        dots, lines = _net_of(v)
        found, steps, note, table = work(ne.Net([_key(d) for d in dots], lines), *more)
        if not isinstance(found, tuple):
            if shape == "way":
                found = [dots[i] for i in found]
            elif shape == "lines":
                found = SetOf(tuple([dots[a], dots[b]] for a, b in found))
            elif shape == "sets":
                found = SetOf(tuple(SetOf(tuple(dots[i] for i in part)) for part in found))
            elif shape == "grid":
                found = [[num(x) for x in row] for row in found]
        return Answer(found, steps, note, table)
    return tool


def _between(work: Callable, shape: str = ""):
    """A tool that goes from one dot to another."""
    def tool(v, start, end, *more):
        dots = _net_of(v)[0]
        return _drawn(work, shape)(v, _dot(dots, start), _dot(dots, end), *map(_int, more))
    return tool


def t_hops(v, start, end=None):
    if end is not None:
        return _between(ne.hops, "way")(v, start, end)
    dots = _net_of(v)[0]
    out = _drawn(ne.hops)(v, _dot(dots, start))
    out.value = SetOf(tuple([dots[i], num(far)] for i, far in out.value))
    return out


def t_maxflow(v, start, end):
    dots, lines = _net_of(v, way=True)
    return Answer(*ne.maxflow([_key(d) for d in dots], lines, _dot(dots, start), _dot(dots, end)))


def t_samenet(one, two):
    (dots, lines), (others, rest) = _net_of(one), _net_of(two)
    found, steps, note, table = ne.samenet(ne.Net([_key(d) for d in dots], lines), ne.Net([_key(d) for d in others], rest))
    return Answer(found if isinstance(found, tuple) else SetOf(tuple([dots[a], others[b]] for a, b in found)), steps, note, table)


def t_mapping(pairs, start, goal):
    names = [(_key(a), _key(b)) for a, b in _pairs_of(pairs)]
    return Answer(*links.mapping(names, list(_members(start)), list(_members(goal))))


def _chained(second: list, first: list) -> Answer:
    """What two sets of pairs make after each other. The second one is done first."""
    out = SetOf.of([a, d] for a, b in first for c, d in second if _key(b) == _key(c))
    return Answer(out, note="The second one is done first.")


def t_relate(statement, x, y, first, second=None):
    """Every pair that makes a statement true."""
    if x[0] != "sym" or y[0] != "sym" or x == y:
        raise MathSyntaxError("This needs two letters, such as x and y.")
    one = _set(value_of(first)).items
    two = one if second is None else _set(value_of(second)).items
    if len(one) * len(two) > _MOST_PAIRS:
        raise MathLimitError(f"That is more than {_MOST_PAIRS} pairs.")
    out = [[a, b] for a in one for b in two if _check(_put(_put(statement, x, tree(a)), y, tree(b)))]
    return Answer(SetOf(tuple(out)), note=f"{len(out)} of {len(one) * len(two)} pairs fit.")


def _perm(v) -> list[int]:
    p = [_int(x) for x in mx.vector(v)]
    if sorted(p) != list(range(1, len(p) + 1)):
        raise MathDomainError("A permutation lists every number from 1 up once, such as [2, 3, 1].")
    return p


def _cycles(p: list[int]) -> list[list[int]]:
    seen: set[int] = set()
    out = []
    for k in range(1, len(p) + 1):
        c = []
        while k not in seen:
            seen.add(k)
            c.append(k)
            k = p[k - 1]
        if len(c) > 1:
            out.append(c)
    return out


def t_cycles(p):
    p = _perm(p)
    cs = _cycles(p)
    order = 1
    for c in cs:
        order = order * len(c) // math.gcd(order, len(c))
    odd = sum(len(c) - 1 for c in cs) % 2
    return Answer([[num(v) for v in c] for c in cs], note=f"The order is {order}, and the permutation is {'odd' if odd else 'even'}.")


def t_compose(p, q):
    if isinstance(p, SetOf) or isinstance(q, SetOf):
        return _chained(_pairs_of(p), _pairs_of(q))
    p, q = _perm(p), _perm(q)
    mx.same_length(p, q)
    return Answer([num(p[k - 1]) for k in q], note="The second one is done first.")


def _mixed(work: Callable):
    """A tool for a mix-up, maybe with a whole number after it. Lists of numbers are written as lists again."""
    def tool(p, *more):
        found, *rest = work(_perm(p), *map(_int, more))
        if isinstance(found, list):
            found = [[num(x) for x in v] if isinstance(v, list) else num(v) for v in found]
        return Answer(found, *rest)
    return tool


def _ints(v) -> list[int]:
    return [_int(x) for x in mx.vector(v)]


def t_mixup(*loops):
    found, *rest = gr.mixup([_ints(c) for c in loops])
    return Answer([num(v) for v in found], *rest)


def _with_rule(rule, x, y, members) -> tuple[list[str], Callable, dict]:
    """The names of the members of a set, what a rule makes of two of them, and the values behind the names."""
    if x[0] != "sym" or y[0] != "sym" or x == y:
        raise MathSyntaxError("This needs two letters, such as a and b.")
    items = _set(value_of(members)).items
    back = {_key(v): v for v in items}

    def work(i: int, j: int) -> str:
        v = value_of(_put(_put(rule, x, tree(items[i])), y, tree(items[j])))
        v = simplify(v) if isinstance(v, Expr) else v
        back.setdefault(_key(v), v)
        return _key(v)
    return [_key(v) for v in items], work, back


def t_optable(rule, x, y, members):
    names, work, back = _with_rule(rule, x, y, members)
    steps, note, table = gr.optable(names, work)
    return Answer([[back[v] for v in row[1:]] for row in table["rows"]], steps, note, table)


def t_isgroup(rule, x, y, members):
    names, work, _ = _with_rule(rule, x, y, members)
    return Answer(*gr.isgroup(names, work))


GROUP_NAME = re.compile(r"([ZUDSAQ])_(\d{1,4})")


def _group_parts(t) -> list[gi.Group]:
    if t[0] == "mul":
        return [g for x in t[1:] for g in _group_parts(x)]
    if t[0] == "pow":
        k = _int(value_of(t[2]))
        if not 1 <= k <= 6:
            raise MathLimitError("From 1 to 6 groups of the same kind can stand side by side here.")
        return _group_parts(t[1]) * k
    m = GROUP_NAME.fullmatch(t[1]) if t[0] == "sym" else None
    if not m:
        raise MathSyntaxError("This needs a group, such as Z_12 or D_4.", hint="There are Z_n, U_n, D_n, S_n, A_n and Q_8, and Z_2*Z_4 puts two side by side.")
    return [gi.named(m[1], int(m[2]))]


def _group(t) -> gi.Group:
    return gi.side_by_side(_group_parts(t))


def _in_group(g: gi.Group, t, letter=None, member: int = 0) -> int:
    """The number of a member that somebody typed, such as t^2f in D_4 or [2, 3, 1] in S_3."""
    if t == letter:
        return member
    if g.kind == "A":   # A product such as (1, 2)(3, 4) is made of odd ones, so it's worked out in S_n.
        whole = gi.named("S", g.n)
        p = whole.things[_in_group(whole, t, letter, whole.things.index(g.things[member]))]
        if p not in g.things:
            raise MathDomainError(f"This permutation is odd, so it isn't a member of {g.title}.")
        return g.things.index(p)
    if g.kind in ("Z", "U"):
        k = _int(value_of(t)) % g.n
        if k not in g.things:
            raise MathDomainError(f"{k} isn't a member of {g.title}, because it shares a factor with {g.n}.")
        return g.things.index(k)
    if t[0] == "mul":
        out = 0
        for x in t[1:]:
            out = g.t[out][_in_group(g, x, letter, member)]
        return out
    if t[0] == "pow":
        a, k = _in_group(g, t[1], letter, member), _int(value_of(t[2]))
        out = 0
        for _ in range(k % gi.order(g, a)):
            out = g.t[out][a]
        return out
    if t in (("num", "1"), ("const", "e")):
        return 0
    if g.kind == "*" and t[0] == "group" and t[1] == "(" and len(t) == len(g.parts) + 3:
        return g.things.index(tuple(_in_group(p, x, letter, member) for p, x in zip(g.parts, t[3:])))
    if g.kind == "D" and t in (("sym", "t"), ("sym", "f")):
        return 1 if t[1] == "t" else g.n
    if g.kind == "Q" and (t == ("const", "i") or t[0] == "sym" and t[1] in ("j", "k")):
        return g.names.index(t[1])
    if g.kind == "Q" and t[0] == "neg":
        return g.t[1][_in_group(g, t[1], letter, member)]
    if g.kind == "S" and t[0] == "group" and t[1] in ("[", "("):
        row = _ints(value_of(t))
        if t[1] == "(":
            row = gr.mixup([row])[0]
        elif sorted(row) != list(range(1, len(row) + 1)):
            raise MathDomainError("A permutation lists every number from 1 up once, such as [2, 3, 1].")
        row += range(len(row) + 1, g.n + 1)
        if tuple(row) in g.things:
            return g.things.index(tuple(row))
        raise MathDomainError(f"This permutation isn't a member of {g.title}.")
    raise MathSyntaxError(f"This isn't a member of {g.title}.", hint=f"Its members look like {', '.join(g.names[1:4]) or g.names[0]}." + (" Write loops with commas, such as (1, 2, 3)." if g.kind == "S" else ""))


def _some_members(g: gi.Group, t) -> list[int]:
    items = t[3:] if t[0] == "group" and t[1] == "{" else [t]
    if not items:
        raise MathDomainError("The set is empty.")
    return sorted({_in_group(g, x) for x in items})


def _of_group(work: Callable):
    """A tool for a group, maybe with some of its members."""
    def tool(t, *more):
        g = _group(t)
        return Answer(*work(g, *(_some_members(g, x) for x in more)))
    return tool


def _with_member(work: Callable):
    """A tool for a group, maybe with one of its members."""
    def tool(t, *more):
        g = _group(t)
        return Answer(*work(g, *(_in_group(g, x) for x in more)))
    return tool


def _with_map(work: Callable):
    """A tool for a rule that sends every member of a group to a member of another one."""
    def tool(rule, x, a, b):
        g, h = _group(a), _group(b)
        places = [x] if x[0] == "sym" else list(x[3:]) if x[0] == "group" and x[1] == "(" else []
        parts = [g] if x[0] == "sym" else list(g.parts)
        if not places or any(p[0] != "sym" for p in places) or len(places) != len(parts):
            raise MathSyntaxError("This needs a letter for a member, such as x, or (x, y) for two groups side by side.")
        if all(p.kind in ("Z", "U") for p in parts):
            to = []
            for v in (g.things if x[0] == "sym" else [[p.things[i] for p, i in zip(parts, r)] for r in g.things]):
                now = rule
                for p, k in zip(places, [v] if x[0] == "sym" else v):
                    now = _put(now, p, ("num", str(k)))
                to.append(_in_group(h, now))
        elif x[0] == "sym" and g.title == h.title:
            to = [_in_group(h, rule, x, i) for i in range(g.size)]
        else:
            raise MathUnsolvedError("A rule can start from numbers on clocks, or go from a group to itself.")
        return Answer(*work(g, h, to))
    return tool


CUBE_TURN = re.compile(r"([URFDLB])('*)")
HOW_MOVES = "Write a group such as D_4, or moves in braces, such as {(1, 2, 3, 4), (1, 2)} or {R, U}."


def _a_permutation(t) -> list[int]:
    """A list such as [2, 3, 1], loops such as (1, 2)(3, 4), or products and powers of them."""
    if t in (("num", "1"), ("const", "e")):
        return []
    if t[0] == "mul":
        out: list[int] = []
        for x in t[1:]:
            p = _a_permutation(x)
            n = max(len(out), len(p))
            out = gr._after(_longer(out, n), _longer(p, n))
        return out
    if t[0] == "pow":
        return gr.repeat(_a_permutation(t[1]), _int(value_of(t[2])))[0]
    if t[0] == "group" and t[1] == "(" and len(t) > 3:
        p = gr.mixup([_ints(value_of(t))])[0]
    elif t[0] == "group" and t[1] == "[":
        p = _perm(value_of(t))
    else:
        raise MathSyntaxError("This isn't a permutation.", hint="Write a list such as [2, 3, 1] or loops such as (1, 2, 3).")
    if len(p) > mv.MAX_POINTS:
        raise MathLimitError(f"At most {mv.MAX_POINTS} things can be moved here.")
    return p


def _longer(p: list[int], n: int) -> list[int]:
    return [*p, *range(len(p) + 1, n + 1)]


def _cube_moves(t) -> list[int]:
    """Turns of Rubik's cube, done from left to right."""
    m = CUBE_TURN.fullmatch(t[1]) if t[0] == "sym" else None
    if m:
        return gr.repeat(mv.face_turn(m[1]), 1 if len(m[2]) % 2 == 0 else 3)[0]
    if t[0] == "mul":
        out = _longer([], mv.CUBE)
        for x in t[1:]:
            out = gr._after(_cube_moves(x), out)
        return out
    if t[0] == "pow":
        return gr.repeat(_cube_moves(t[1]), _int(value_of(t[2])))[0]
    if t[0] == "group" and t[1] == "(" and len(t) == 4:
        return _cube_moves(t[3])
    raise MathSyntaxError("This isn't a turn of the cube.", hint="The faces are U, D, L, R, F and B. Write R for a quarter turn, R' for the way back and R^2 for a half turn.")


def _on_cube(t) -> bool:
    return t[0] == "sym" and bool(CUBE_TURN.fullmatch(t[1])) or t[0] in ("mul", "pow") and _on_cube(t[1]) or t[0] == "group" and len(t) == 4 and _on_cube(t[3])


def _some_moves(t) -> tuple[list[list[int]], list[str]]:
    """The moves that make a group, and their names."""
    m = GROUP_NAME.fullmatch(t[1]) if t[0] == "sym" else None
    if m:
        kind, n = m[1], int(m[2])
        least = {"Z": 1, "D": 3, "S": 1, "A": 1}
        if kind not in least:
            raise MathDomainError(f"What does {m[0]} move?", hint=HOW_MOVES)
        if not least[kind] <= n <= mv.MAX_POINTS:
            raise MathLimitError(f"For {kind}_n, the number goes from {least[kind]} to {mv.MAX_POINTS} here.")
        turn, still = [*range(2, n + 1), 1], _longer([], n)
        if kind == "Z":
            return [turn], ["t"]
        if kind == "D":
            return [turn, still[::-1]], ["t", "f"]
        if kind == "S":
            return ([gr._from([[1, 2]], n), turn], ["a", "b"]) if n > 1 else ([still], ["a"])
        return ([gr._from([[1, 2, k]], n) for k in range(3, n + 1)] or [still]), [f"a_{k}" for k in range(1, max(n - 2, 1) + 1)]
    items = list(t[3:]) if t[0] == "group" and t[1] == "{" else [t]
    if not items or len(items) > 12:
        raise MathDomainError("This needs from 1 to 12 moves.", hint=HOW_MOVES)
    if all(map(_on_cube, items)):
        return [_cube_moves(x) for x in items], [to_text(x) if x[0] == "sym" or x[0] == "pow" and x[2] == ("num", "2") else f"({to_text(x)})" for x in items]
    if t[0] == "sym":
        raise MathSyntaxError("This needs moves.", hint=HOW_MOVES)
    found = [_a_permutation(x) for x in items]
    n = max(1, *map(len, found))
    return [_longer(p, n) for p in found], [chr(97 + i) for i in range(len(found))]


def _with_moves(work: Callable, named: bool = False):
    """A tool for moves, maybe with whole numbers after them."""
    def tool(t, *more):
        gens, names = _some_moves(t)
        found, *rest = work(gens, *([names] if named else []), *(_int(value_of(x)) for x in more))
        return Answer([[num(k) for k in c] for c in found] if isinstance(found, list) else found, *rest)
    return tool


def t_inventory(t, sizes):
    return Answer(*mv.inventory(_some_moves(t)[0], _ints(value_of(sizes))))


def t_cycleindex(t):
    text, *rest = mv.cycleindex(_some_moves(t)[0])
    return Answer(parse(text), *rest)


def t_commutator(a, b):
    p, q = _a_permutation(a), _a_permutation(b)
    n = max(1, len(p), len(q))
    return Answer(*mv.commutator(_longer(p, n), _longer(q, n)))


def t_fewestmoves(t, goal):
    gens, names = _some_moves(t)
    p = _cube_moves(goal) if _on_cube(goal) else _a_permutation(goal)
    n = max(len(p), len(gens[0]))
    return Answer(*mv.fewestmoves([_longer(g, n) for g in gens], names, _longer(p, n)))


def _bound(side: int):
    def tool(v):
        if isinstance(v, Rel) or isinstance(v, tuple) and _is_compound(v):
            found = t_solve(v).value
            if not isinstance(found, al.Solutions):
                raise MathDomainError("This needs an inequality in one letter, such as x^2 < 2.")
            return Answer(*nn.bound_of_solutions(found, side))
        if isinstance(v, SetOf):
            return Answer(*nn.bound_of_set([_expr(x) for x in v.items], side))
        return Answer(*nn.bound(_expr(v), side))
    return tool


def t_open_closed(v):
    if isinstance(v, SetOf):
        return Answer(*gg.open_closed(al.Solutions("x", exact=[_expr(x) for x in v.items]), False))
    if not isinstance(v, Rel) and not (isinstance(v, tuple) and _is_compound(v)):
        raise MathDomainError("This needs an inequality in one letter, such as x^2 < 2.")
    found = t_solve(v).value
    if not isinstance(found, al.Solutions):
        raise MathDomainError("This needs an inequality in one letter, such as x^2 < 2.")
    return Answer(*gg.open_closed(found))


def _open_spans(v) -> list:
    if not isinstance(v, list) or not all(isinstance(p, list) and len(p) == 2 for p in v):
        raise MathDomainError("This needs a list of intervals with two ends each.", hint="An example: subcover([[-1, 1], [0, 2]], 0, 1).")
    return [(_expr(a), _expr(b)) for a, b in v]


def _ring_tool(work: Callable, read: Callable):
    """A tool for rings. Its value comes as a text that is read as math, a list of texts, or a set."""
    def tool(*given):
        found, *rest = work(*read(*given))
        if isinstance(found, str):
            found = parse(found)
        elif isinstance(found, list):
            found = [value_of(parse(v)) for v in found]
        elif found[0] == "set":
            found = SetOf(tuple([num(x) for x in v] if isinstance(v, tuple) else num(v) for v in found[1]))
        return Answer(found, *rest)
    return tool


def _clock_size(t) -> int:
    m = GROUP_NAME.fullmatch(t[1]) if t[0] == "sym" else None
    if not m or m[1] != "Z":
        raise MathSyntaxError("This needs a clock, such as Z_5.", hint="Z_5 are the numbers from 0 to 4, where 4 + 1 is 0.")
    return int(m[2])


def _gaussian(t) -> tuple[int, int]:
    return tuple(_int(simplify(p), "whole numbers with i, such as 3 + 2i") for p in parts_of(_expr(value_of(t))))


def _whole_polys(ts, n: int = 0) -> tuple[list, str]:
    """Polynomials in one letter with whole numbers, or with their rests on a clock, where a fraction such as 1/2 has a value, too."""
    es = [_expr(value_of(t)) for t in ts]
    names = sorted({x for e in es for x in letters(e)})
    if len(names) > 1:
        raise MathDomainError("This needs polynomials in one letter.")
    x = names[0] if names else "x"
    out = []
    for e in es:
        p = al.poly_of(e, x)
        if p is None:
            raise MathDomainError(f"This isn't a polynomial in {x} with plain numbers.")
        if n and any(math.gcd(c.denominator, n) > 1 for c in p):
            raise MathDomainError(f"One of the denominators shares a factor with {n}, so you can't divide by it on this clock.")
        if not n and any(c.denominator > 1 for c in p):
            p = al.primitive(p)[1]
        out.append(al.trim([Q(c.numerator * pow(c.denominator, -1, n) % n) for c in p]) if n else p)
    return [[int(c) for c in p] for p in out], x


def _gaussians(*ts):
    return [_gaussian(t) for t in ts]


def _clock_only(t):
    return (_clock_size(t),)


def _polys_on_clock(*ts):
    n = _clock_size(ts[-1])
    if n < 1 or n > ri.MAX_CLOCK:
        raise MathLimitError(f"The clock can have from 2 to {ri.MAX_CLOCK} numbers here.")
    ps, x = _whole_polys(ts[:-1], n)
    return (*ps, n, x)


def t_irreducible(t, clock=None):
    if clock is not None:
        return Answer(*ri.irreducible_on_clock(*_polys_on_clock(t, clock)))
    (p,), x = _whole_polys([t])
    if len(p) < 2:
        raise MathDomainError("This question is for polynomials of degree 1 and up.")
    whole = [Q(c) for c in al.primitive([Q(c) for c in p])[1]]
    _, found = al.factor_poly(whole)
    if sum(k for _, k in found) == 1:
        return Answer(("word", "irreducible"), ri.why_irreducible([int(c) for c in whole], x))
    made = mul(*(power(al.poly_expr(q, x), num(k)) for q, k in found))
    return Answer(("word", "not irreducible"), [("It's a product of smaller ones.", tree_of(made))])


def _word_on_clock(n: int = 1, more: bool = False):
    """The arguments of a tool for codes: a list, some whole numbers, and the clock at the end if there is one."""
    def read(xs, *ts):
        ns = [_int(value_of(t)) for t in ts[:n - 1]]
        return (_ints(value_of(xs)), *ns, _clock_size(ts[-1])) if more else (_ints(value_of(xs)), *ns)
    return read


def _code_rows(rows, clock):
    m = value_of(rows)
    rows = [_ints(r) for r in m] if isinstance(m, list) and isinstance(m[0], list) else [_ints(m)]
    return rows, _clock_size(clock)


def _cyclic(g, length, clock):
    (p,), n, x = _polys_on_clock(g, clock)[:1], *_polys_on_clock(g, clock)[1:]
    return p, _int(value_of(length)), n, x


def _rest_power(g, k, f, clock):
    a, b, n, x = _polys_on_clock(g, f, clock)
    return a, _int(value_of(k)), b, n, x


def _one_poly(t) -> tuple[list[Q]]:
    e = _expr(value_of(t))
    names = letters(e)
    p = al.poly_of(e, names[0]) if len(names) == 1 else None
    if p is None:
        raise MathDomainError("This needs a polynomial in one letter with plain numbers.")
    return (p,)


def t_minimal(t):
    e = _expr(value_of(t))
    if letters(e):
        raise MathDomainError("This needs a number, without letters.")
    return Answer(*ro.smallest(expand(e)))


def t_cardano(t):
    found, *rest = ro.cardano(*_one_poly(t))
    return Answer(found if isinstance(found, tuple) else value_of(parse(found)), *rest)


def t_units(n):
    k = _int(n)
    if not 2 <= k <= 60:
        raise MathLimitError("The modulus must be from 2 to 60.")
    us = [a for a in range(1, k) if math.gcd(a, k) == 1]
    cyclic = any(nt.order_mod(a, k) == len(us) for a in us)
    return Answer([num(a) for a in us], note=f"This group has {len(us)} members and is {'cyclic' if cyclic else 'not cyclic'}.",
                  table={"head": ["*", *map(str, us)], "rows": [[str(a), *(str(a * b % k) for b in us)] for a in us]})


@dataclass(frozen=True)
class Tool:
    name: str
    call: str
    topic: str
    about: str
    example: str
    run: Callable
    least: int
    most: int


#: Subjects in the order people learn them.
# --- calculating with few digits ---------------------------------------------------------

def _value(v) -> Q:
    """A number with about 60 digits, or exactly."""
    return fine(_expr(v))


def t_binary(v, places=None):
    return Answer(*rd.binary(_exact(v), None if places is None else _int(places)))


def t_fewdigits(t, digits, *known):
    values = {}
    for k in known:
        if k[0] != "rel" or k[1] != "=" or k[2][0] != "sym":
            raise MathSyntaxError("After the number of digits come the values of the letters.", hint="Try fewdigits(x^2 - 2, 4, x = 1.41).")
        values[k[2][1]] = _value(value_of(k[3]))
    return Answer(*rd.few_digits(t, _int(value_of(digits)), values))


def t_addup(vs, digits):
    if not isinstance(vs, list):
        raise MathShapeError("This needs a list of numbers.", hint="Try addup([1000, 0.4, 0.4, 0.4], 4).")
    return Answer(*rd.add_up([_value(v) for v in _data([vs])], _int(digits)))


def t_orderof(errors, by=None):
    if not isinstance(errors, list):
        raise MathShapeError("This needs a list of errors.", hint="Try orderof([0.1, 0.025, 0.00625]).")
    return Answer(*rd.order_of(_data([errors]), None if by is None else _expr(by)))


def _as_zero(e) -> Expr:
    """An equation with everything on one side."""
    return sub(e.left, e.right) if isinstance(e, Rel) and e.op == "=" else _expr(e)


def _guessing(work: Callable, starts: int) -> Callable:
    """A tool for an equation, one or two starting places, and a number of steps."""
    return lambda e, *rest: Answer(*work(_as_zero(e), *map(_expr, rest[:starts]), *map(_int, rest[starts:])))


def t_fixedpoint(e, start, *times):
    if isinstance(e, Rel) and e.op == "=":
        if e.left.kind != "s":
            raise MathSyntaxError("On the left side, the letter has to stand alone.", hint="An example: fixedpoint(x = cos(x), 1).")
        e = e.right
    return Answer(*gu.fixed_point(_expr(e), _expr(start), *map(_int, times)))


def _in_steps(work: Callable) -> Callable:
    return lambda *trees: Answer(*work(*trees))


def _with_starts(work: Callable, after: int) -> Callable:
    """Rules, a start for each letter, and some numbers at the end. The last one is the number of steps."""
    def run(rules, *more):
        starts, rest = [_span(v, 2) if isinstance(v, list) else _span([v], 2) for v in more[:-after]], more[-after:]
        return Answer(*work(mx.vector(rules) if isinstance(rules, list) else [_expr(rules)], starts, *map(_expr, rest[:-1]), _int(rest[-1])))
    return run


def _pushed(work: Callable) -> Callable:
    def run(e, start, end, n):
        if not isinstance(start, list) or len(start) != 3 or not all(isinstance(p, Expr) for p in start) or start[0].kind != "s":
            raise MathSyntaxError("This needs a letter with its place and its speed at the start, such as (x, 1, 0).")
        return Answer(*work(_expr(e), (start[0].name, *start[1:]), _expr(end), _int(n)))
    return run


def _at_a_step(work: Callable) -> Callable:
    return lambda e, at, h: Answer(*work(_expr(e), _expr(at), _expr(h)))


def _on_points(work: Callable) -> Callable:
    return lambda *points: Answer(*work(list(points)))


def _bundle(v) -> list:
    if not isinstance(v, list):
        raise MathShapeError("This needs several equations in brackets.", hint="An example: newtonsystem((x^2 + y^2 - 4, x*y - 1), (2, 0.5)).")
    return v


def _row_by_row(work: Callable) -> Callable:
    return lambda m, b, *times: Answer(*work(mx.check(m), mx.vector(b), *map(_int, times)))


TOPICS = ("Numbers", "Algebra", "Geometry", "Trigonometry and complex numbers", "Calculus", "Linear algebra", "Statistics and probability",
          "Number theory", "Logic and sets", "Abstract algebra", "Counting", "Networks", "Encryption", "Arithmetic", "Several variables",
          "Numerical methods", "Real analysis")


def _t(topic: int, call: str, about: str, example: str, run: Callable, least: int, most: int | None = None) -> Tool:
    return Tool(call.split("(")[0], call, TOPICS[topic], about, example, run, least, least if most is None else most)


TOOLS = (
    _t(13, "places(number)", "What each digit of a number is worth.", "places(40507)", _parts(te.places), 1),
    _t(13, "words(number)", "A number in words.", "words(1200034)", _parts(te.words), 1),
    _t(13, "compare(a, b)", "Which of two numbers is larger, and why.", "compare(3/4, 5/6)", lambda a, b: Answer(*te.compare((a, _exact(_number(a))), (b, _exact(_number(b))))), 2),
    _t(13, "nearest(number, unit)", "A number rounded to the nearest ten, hundred, tenth or any other unit.", "nearest(3472, 100)", _parts(te.nearest), 2),
    _t(13, "column(calculation)", "A sum, a difference, a product or a division by hand, digit by digit.", "column(5204 - 1768)", lambda t: Answer(*te.column(t)), 1),
    _t(13, "boxes(a, b)", "A product in boxes: tens times tens, tens times ones and so on.", "boxes(23, 14)", _whole(co.boxes), 2),
    _t(13, "longdiv(a, b)", "Long division, with the rest.", "longdiv(7384, 6)", _whole(co.long_division), 2),
    _t(13, "shorten(fraction)", "A fraction, as short as possible.", "shorten(84/126)", lambda t: Answer(*pt.shorten(t)), 1),
    _t(13, "mixed(fraction)", "A fraction as whole ones and a part.", "mixed(17/5)", _parts(pt.mixed), 1),
    _t(13, "samebottom(fraction, fraction, ...)", "Fractions cut into pieces of the same size.", "samebottom(3/4, 5/6)", lambda *vs: Answer(*pt.common_bottom([_exact(v) for v in vs])), 2, 8),
    _t(13, "partof(share, number)", "A part of a number, such as 3/4 of 60.", "partof(3/4, 60)", _parts(pt.part_of), 2),
    _t(13, "wholefrom(share, part)", "The whole behind a part: 3/4 of what is 45?", "wholefrom(3/4, 45)", _parts(pt.whole_from), 2),
    _t(13, "todecimal(fraction)", "A fraction as a decimal, also if its digits never end.", "todecimal(3/8)", _parts(te.to_decimal), 1),
    _t(13, "tofraction(decimal, digits)", "A decimal as a fraction. The digits that repeat come after it, if there are any.", "tofraction(0.375)", lambda *ts: Answer(*te.to_fraction(*ts)), 1, 2),
    _t(13, "walk(sum)", "A sum as a walk on the number line, also below zero.", "walk(5 - 8 + 1)", lambda t: Answer(*sg.walk(t)), 1),
    _t(13, "gather(sum)", "A long sum with the pluses and the minuses apart.", "gather(3 - 8 + 5 - 2)", lambda t: Answer(*sg.gather(t)), 1),
    _t(13, "signs(product)", "The sign of a product, by counting the minus signs.", "signs((-2)*3*(-4))", lambda t: Answer(*sg.signs(t)), 1),
    _t(13, "opposite(number)", "The number just as far on the other side of zero.", "opposite(-5)", lambda t: Answer(*sg.opposite(t)), 1),
    _t(13, "howfar(a, b)", "How far two numbers are apart on the number line.", "howfar(-7, 12)", lambda a, b: Answer(*sg.how_far(a, b)), 2),
    _t(13, "ratio(a, b, ...)", "A ratio with the smallest whole numbers.", "ratio(12, 18)", _parts(ra.ratio), 2, 8),
    _t(13, "share(amount, a, b, ...)", "An amount that is shared in a ratio.", "share(60, 2, 3)", _parts(ra.share), 3, 9),
    _t(13, "ruleofthree(a, x, b)", "If a costs x, what does b cost?", "ruleofthree(3, 7.50, 5)", _parts(ra.rule_of_three), 3),
    _t(13, "tradeoff(a, x, b)", "If a people need x days, how many do b people need?", "tradeoff(4, 6, 3)", _parts(ra.trade_off), 3),
    _t(13, "percent(part, whole)", "How many percent one number is of another, or a number as a percentage.", "percent(12, 80)", _parts(ra.percent), 1, 2),
    _t(13, "percentof(percent, whole)", "So many percent of a number. You can also type 15% of 80.", "percentof(15, 80)", _percents(ra.percent_of), 2),
    _t(13, "hundred(percent, part)", "The whole behind a percentage: 15% of what is 12?", "hundred(15, 12)", _percents(ra.hundred), 2),
    _t(13, "percentchange(old, new)", "How many percent something has grown or shrunk.", "percentchange(80, 92)", _parts(ra.percent_change), 2),
    _t(13, "afterpercent(start, change, ...)", "A number after changes by percent, one after the other.", "afterpercent(80, 20, -20)", _percents(ra.after_percent), 2, 13),
    _t(13, "interest(money, percent, years)", "Money with interest on the interest, year by year.", "interest(1000, 3, 5)", _percents(ra.interest), 3),
    _t(13, "bysteps(calculation)", "One operation at a time, in the right order.", "bysteps(20 - 2*(1 + 3)^2/4)", t_bysteps, 1),
    _t(0, "simplify(expression)", "The shortest form SparkQuill knows.", "simplify(sqrt(12) + sqrt(27))", t_simplify, 1),
    _t(0, "decimal(number, figures)", "A number as a decimal.", "decimal(pi, 12)", t_decimal, 1, 2),
    _t(0, "scientific(number, figures)", "A number in scientific notation.", "scientific(0.00042)", t_scientific, 1, 2),
    _t(0, "gcd(a, b, ...)", "The largest number that divides all of them.", "gcd(84, 36)", _fold(wh.common), 1, 99),
    _t(0, "lcm(a, b, ...)", "The smallest number that all of them divide.", "lcm(4, 6, 10)", _fold(wh.multiple), 1, 99),
    _t(0, "base(number, base)", "A whole number in another base, from 2 to 36.", "base(255, 16)", _whole(wh.digits), 2),
    _t(0, "contfrac(number)", "A fraction as a continued fraction.", "contfrac(415/93)", t_contfrac, 1),
    _t(1, "expand(expression)", "Brackets multiplied out.", "expand((x + 2)^3)", t_expand, 1),
    _t(1, "splitlogs(expression)", "Logarithms of products and powers taken apart.", "splitlogs(ln(x^2/y))", t_splitlogs, 1),
    _t(1, "joinlogs(expression)", "A sum of logarithms as one logarithm.", "joinlogs(2ln(x) - ln(y))", t_joinlogs, 1),
    _t(1, "factor(expression)", "A product of factors that can't be split further.", "factor(6x^2 + 5x - 6)", t_factor, 1),
    _t(1, "together(expression)", "One fraction, with common factors divided out.", "together(1/x + 1/(x + 1))", lambda e: al.together(_expr(e)), 1),
    _t(1, "apart(fraction)", "A fraction taken apart into simpler ones.", "apart((5x - 1)/(x^2 - 1))", t_apart, 1),
    _t(1, "subs(expression, x = value)", "The value when a letter is replaced.", "subs(x^2 + 1, x = 3)", t_subs, 2, 9),
    _t(1, "solve(equation, letter)", "Equations, inequalities and systems, with the steps.", "solve(2x + 3 = 11)", t_solve, 1, 12),
    _t(1, "nsolve(equation, from, to)", "A solution between two points, as a decimal.", "nsolve(cos(x) = x, 0, 1)", t_nsolve, 3),
    _t(1, "asymptotes(fraction)", "The lines a graph gets close to, and the holes in it.", "asymptotes((2x + 1)/(x - 3))", t_asymptotes, 1, 1),
    _t(1, "zeros(polynomial, letter)", "Every zero of a polynomial, complex ones included.", "zeros(x^2 - 4x + 13)", t_zeros, 1, 2),
    _t(1, "square(quadratic)", "The square completed, for a quadratic or a quadratic equation.", "square(x^2 + 6x + 5)", t_square, 1),
    _t(1, "vertex(quadratic)", "The lowest or highest point of a parabola.", "vertex(x^2 - 4x + 1)", t_vertex, 1),
    _t(1, "discriminant(quadratic, letter)", "b^2 - 4ac, which tells how many real solutions there are.", "discriminant(2x^2 - 4x - 1)", t_discriminant, 1, 2),
    _t(1, "degree(polynomial, letter)", "The highest power, or the largest sum of exponents when there are several letters.", "degree(4x^3 - x + 7)", t_degree, 1, 2),
    _t(1, "coefficients(polynomial, letter)", "The numbers in front of the powers, highest first.", "coefficients(4x^3 - x + 7)", t_coefficients, 1, 2),
    _t(1, "sequence(a, b, c, ...)", "The rule behind a row of numbers.", "sequence(2, 5, 8, 11)", t_sequence, 1, 99),
    _t(1, "terms(expression, letter, from, to)", "The numbers a rule gives.", "terms(3n - 1, n, 1, 6)", t_terms, 4),
    _t(1, "iterate(expression, letter, start, count)", "A rule used again and again on its own result.", "iterate(2a + 1, a, 1, 6)", t_iterate, 4),
    _t(1, "pascal(n)", "A row of Pascal's triangle.", "pascal(5)", t_pascal, 1),
    _t(1, "polydiv(a, b)", "One polynomial divided by another: quotient and remainder.", "polydiv(x^3 - 1, x - 2)", t_polydiv, 2),
    _t(1, "inverse(function)", "The function that undoes another.", "inverse(2x + 3)", t_inverse, 1),
    _t(1, "domain(function)", "The numbers you can put in.", "domain(sqrt(x - 2)/(x - 5))", t_domain, 1),
    _t(1, "parity(function)", "Whether a function is even, odd or neither.", "parity(x^3 - 4x)", t_parity, 1),
    _t(1, "rate(function, from, to)", "The average rate of change between two places.", "rate(x^2, 1, 4)", t_rate, 3),
    _t(1, "table(expression, from, to, step)", "A table of values.", "table(x^2, -3, 3)", t_table, 3, 4),
    _t(2, "dist(point, point)", "The distance between two points, or from a point to a line or a plane, such as 2x + y = 4.", "dist((1, 2), (4, 6))", t_dist, 2),
    _t(2, "midpoint(point, point)", "The point halfway.", "midpoint((1, 2), (4, 6))", t_midpoint, 2),
    _t(2, "slope(point, point)", "How steep a line is.", "slope((1, 2), (4, 6))", t_slope, 2),
    _t(2, "line(point, point)", "The line through two points, in the plane or in space.", "line((1, 2), (3, 8))", t_line, 2),
    _t(2, "area(point, point, point, ...)", "The area of a shape from its corners, in order.", "area((0, 0), (4, 0), (4, 3))", t_area, 1, 50),
    _t(2, "perimeter(point, point, point, ...)", "The way around a shape.", "perimeter((0, 0), (4, 0), (4, 3))", t_perimeter, 3, 50),
    _t(2, "hypot(a, b)", "The longest side of a right triangle.", "hypot(5, 12)", t_hypot, 2),
    _t(2, "leg(hypotenuse, side)", "The missing short side of a right triangle.", "leg(13, 5)", t_leg, 2),
    _t(2, "triangle(three parts)", "A triangle from three sides, or from any three parts with their names: sides a, b, c and angles A, B, C.", "triangle(a = 5, b = 7, C = 60°)", t_triangle, 3),
    _t(2, "circumradius(a, b, c)", "The radius of the circle around a triangle, from its sides.", "circumradius(5, 6, 7)", lambda *s: Answer(*tri.around(_numbers(s))), 3),
    _t(2, "inradius(a, b, c)", "The radius of the circle inside a triangle, from its sides.", "inradius(5, 6, 7)", lambda *s: Answer(*tri.inside(_numbers(s))), 3),
    _t(2, "circle(point, point, point)", "The circle through three points, or the center and the radius from an equation.", "circle((1, 0), (0, 1), (-1, 0))", t_circle, 1, 3),
    _t(2, "conic(equation)", "The circle, ellipse, parabola or hyperbola of an equation, or of a focus, a directrix and an eccentricity.", "conic(4x^2 + 9y^2 - 16x + 18y = 11)", t_conic, 1, 3),
    _t(2, "eliminate(x = ..., y = ...)", "One equation for a curve whose x and y both depend on t.", "eliminate(x = 3cos(t), y = 2sin(t))", t_eliminate, 2),
    _t(2, "plane(point, point, point)", "The plane through three points, or through a point and perpendicular to a vector, or what an equation says about its plane.", "plane((1, 0, 0), (0, 2, 0), (0, 0, 3))", t_plane, 1, 3),
    _t(2, "sphere(equation)", "The center and the radius of a sphere, or the equation of a center and a radius.", "sphere(x^2 + y^2 + z^2 - 2x + 4z = 4)", t_sphere, 1, 2),
    _t(2, "polygon(sides)", "The angles of a polygon.", "polygon(6)", t_polygon, 1),
    _t(3, "degrees(radians)", "An angle in degrees.", "degrees(3pi/4)", t_degrees, 1),
    _t(3, "radians(degrees)", "An angle in radians.", "radians(150)", t_radians, 1),
    _t(3, "coterminal(angle)", "The same direction, between 0 and a full turn.", "coterminal(765°)", t_coterminal, 1),
    _t(3, "quadrant(angle)", "The quadrant in which an angle ends.", "quadrant(200°)", t_quadrant, 1),
    _t(3, "reference(angle)", "The angle to the x-axis.", "reference(210°)", t_reference, 1),
    _t(3, "unitcircle(angle)", "The point of an angle on the unit circle, with its sine, cosine and tangent.", "unitcircle(5pi/6)", t_unitcircle, 1),
    _t(3, "wave(function)", "The amplitude, period, shift and midline of a wave.", "wave(3sin(2x - pi/2) + 1)", t_wave, 1),
    _t(3, "amplitude(wave)", "How far a wave goes from its midline.", "amplitude(3sin(2x) + 1)", t_amplitude, 1),
    _t(3, "period(wave)", "How long a wave is until it starts again.", "period(sin(2x) + cos(3x))", t_period, 1),
    _t(3, "midline(wave)", "The line halfway between the highest and the lowest place.", "midline(3sin(2x) + 1)", t_midline, 1),
    _t(3, "onewave(sum)", "A sine and a cosine with the same period as one wave.", "onewave(3sin(x) + 4cos(x))", t_onewave, 1),
    _t(3, "expandtrig(expression)", "Sums and multiples of angles taken apart.", "expandtrig(sin(x + y))", t_expandtrig, 1),
    _t(3, "jointrig(expression)", "Products and powers of sines and cosines as a sum.", "jointrig(sin(x)*cos(x))", t_jointrig, 1),
    _t(3, "verify(equation)", "Whether an equation is true for every value, with the proof.", "verify(tan(x)^2 + 1 = sec(x)^2)", t_verify, 1),
    _t(3, "re(z)", "The real part.", "re((3 + 4i)/(1 - 2i))", t_re, 1),
    _t(3, "im(z)", "The imaginary part.", "im((2 + i)^3)", t_im, 1),
    _t(3, "conj(z)", "The conjugate.", "conj(3 + 4i)", t_conj, 1),
    _t(3, "arg(z)", "The angle of a complex number.", "arg(-1 + i)", t_arg, 1),
    _t(3, "polar(z)", "Distance from 0 and angle of a complex number or a point.", "polar(1 + i)", t_polar, 1),
    _t(3, "frompolar(distance, angle)", "The point with this distance from 0 in this direction.", "frompolar(2, 60°)", t_frompolar, 2),
    _t(3, "demoivre(z, power)", "A power of a complex number through its size and angle.", "demoivre(1 + i, 10)", t_demoivre, 2),
    _t(3, "roots(z, order)", "All square roots, cube roots and so on, complex ones included.", "roots(8i, 3)", t_roots, 2),
    _t(4, "diff(expression, letter, times)", "The derivative, rule by rule.", "diff(x^2*sin(x))", t_diff, 1, 3),
    _t(4, "integrate(expression, letter, from, to)", "An antiderivative, or the exact area between two limits.", "integrate(x*e^x)", t_integrate, 1, 4),
    _t(4, "usub(expression, part, from, to)", "Integration by substitution, with a new letter for one part.", "usub(2x*cos(x^2), x^2)", t_usub, 1, 4),
    _t(4, "areabetween(expression, expression, from, to)", "The area between two curves. Without ends, from their first crossing to the last.", "areabetween(x + 2, x^2)", t_areabetween, 2, 4),
    _t(4, "byparts(expression, part, from, to)", "Integration by parts. The part is what you take the derivative of.", "byparts(x*e^x, x)", t_byparts, 2, 4),
    _t(4, "avgvalue(expression, from, to)", "How high a function is on average.", "avgvalue(x^2, 0, 3)", t_avgvalue, 3),
    _t(4, "fromslope(derivative, at, value)", "The function with this derivative and this value at a place.", "fromslope(2x, 1, 5)", t_fromslope, 3),
    _t(4, "diffint(expression, letter, from, to)", "The derivative of an integral with a letter in its limits.", "diffint(sin(t^2), t, 0, x)", t_diffint, 4),
    _t(4, "trapezoid(expression, from, to, pieces)", "The area from slanted strips, with a table of the heights.", "trapezoid(x^2, 0, 3, 6)", _pieces(me.trapezoids), 4),
    _t(4, "simpson(expression, from, to, pieces)", "The area from arcs of parabolas, with a table of the heights.", "simpson(e^(-x^2), 0, 1, 4)", _pieces(me.simpson), 4),
    _t(4, "volume(expression, expression, from, to)", "The solid you get when a shape spins around the x-axis. For a shape above the axis, one function is enough.", "volume(sqrt(x), 0, 4)", _measure(me.volume), 2, 4),
    _t(4, "shells(expression, expression, from, to)", "The solid you get when a shape spins around the y-axis.", "shells(x^2, 0, 2)", _measure(me.shells), 2, 4),
    _t(4, "arclength(expression, from, to)", "How long a curve is. Two functions of t work, too.", "arclength(x^(3/2), 0, 4)", _measure(me.arc_length), 3, 4),
    _t(4, "surface(expression, from, to)", "The outside of the solid you get when a curve spins around the x-axis.", "surface(sqrt(x), 0, 2)", _measure(me.surface), 3),
    _t(4, "centroid(expression, expression, from, to)", "Where a flat shape balances.", "centroid(4 - x^2, 0)", _measure(me.balance_point), 2, 4),
    _t(4, "polararea(radius, from, to)", "The area inside a curve in polar coordinates.", "polararea(1 + cos(t), 0, 2pi)", _measure(me.polar_area), 3),
    _t(4, "nint(expression, from, to)", "The area as a decimal.", "nint(e^(-x^2), -inf, inf)", t_nint, 3),
    _t(4, "limit(expression, letter, value, side)", "What it gets close to.", "limit(sin(x)/x, x, 0)", t_limit, 2, 4),
    _t(4, "near(expression, value)", "A table of the values close to a place, from both sides.", "near(sin(x)/x, 0)", t_near, 2),
    _t(4, "bisect(expression, from, to, times)", "Closes in on a zero by halving, with a table.", "bisect(x^2 - 2, 1, 2)", t_bisect, 3, 4),
    _t(4, "diffquotient(expression, at)", "The slope of a curve from two places that move together, step by step.", "diffquotient(x^2)", t_diffquotient, 1, 2),
    _t(4, "rectangles(expression, from, to, number, side)", "The area under a curve with rectangles. With n for the number, you get a formula.", "rectangles(x^2, 0, 3, 6)", t_rectangles, 4, 5),
    _t(4, "taylor(expression, at, order)", "The Taylor polynomial, with a table of the derivatives.", "taylor(sin(x), 0, 5)", t_taylor, 3),
    _t(4, "taylorerror(expression, at, order, place)", "How far a Taylor polynomial is from the function at a place, and how far it can be at most.", "taylorerror(sin(x), 0, 5, 1)", t_taylorerror, 4),
    _t(4, "powerseries(expression, at)", "A function as a sum of powers without an end.", "powerseries(x*e^(-x^2), 0)", t_powerseries, 1, 2),
    _t(4, "converges(expression, letter, from)", "Whether a sum without an end settles, and how you can tell.", "converges(1/n^2, n)", t_converges, 1, 3),
    _t(4, "interval(expression, counting letter, letter, from)", "The x for which a power series settles.", "interval(x^n/n, n, x)", t_interval, 3, 4),
    _t(4, "partialsums(expression, letter, from, count)", "The first sums of a series, one after the other.", "partialsums(1/n^2, n, 1, 10)", t_partialsums, 4),
    _t(4, "extremes(expression, from, to)", "Hills and valleys. With two ends, the lowest and the highest value between them.", "extremes(x^3 - 3x)", t_extremes, 1, 3),
    _t(4, "climbs(expression)", "Where a curve climbs, and in a table where it falls.", "climbs(x^3 - 3x)", t_climbs, 1),
    _t(4, "bends(expression)", "The inflection points, and which way a curve bends.", "bends(x^3 - 3x)", t_bends, 1),
    _t(4, "sketch(expression)", "Everything that helps to draw a curve, in one table.", "sketch(x^3 - 3x)", t_sketch, 1),
    _t(4, "meanvalue(expression, from, to)", "Where the slope is as large as it is on average.", "meanvalue(x^2, 1, 5)", t_meanvalue, 3),
    _t(4, "linearize(expression, at, value)", "The tangent as a stand-in for a function close to a place.", "linearize(sqrt(x), 4, 4.1)", t_linearize, 2, 3),
    _t(4, "newton(equation, start, times)", "A zero with Newton's method, step by step.", "newton(x^2 - 2, 1)", t_newton, 2, 3),
    _t(4, "lhopital(expression, letter, value, side)", "A limit with L'Hôpital's rule: derivatives above and below.", "lhopital(sin(x)/x, x, 0)", t_lhopital, 2, 4),
    _t(4, "tangent(expression, at)", "The line that touches a curve at a point. For an equation in x and y, give both coordinates.", "tangent(x^2, 3)", t_tangent, 2),
    _t(4, "normal(expression, at)", "The line that crosses a curve at a right angle.", "normal(x^2, 3)", t_normal, 2),
    _t(4, "implicit(equation, point)", "The slope y' of a curve given by an equation with x and y.", "implicit(x^2 + y^2 = 25)", t_implicit, 1, 2),
    _t(4, "logdiff(expression)", "The derivative by way of the logarithm, for powers and long products.", "logdiff(x^x)", t_logdiff, 1),
    _t(4, "sum(expression, letter, from, to)", "Terms added up. The end can be a letter, and many series can go on to inf.", "sum(k^2, k, 1, 10)", t_sum, 4),
    _t(4, "product(expression, letter, from, to)", "Terms multiplied.", "product(k, k, 1, 6)", t_product, 4),
    _t(4, "dsolve(equation, start, ...)", "The functions that solve an equation with y' or y''. With a start, the one function that fits.", "dsolve(y' = 2x*y, y(0) = 3)", t_dsolve, 1, 4),
    _t(4, "issolution(function, equation, start, ...)", "Whether a function solves a differential equation.", "issolution(y = x^2, x*y' = 2y)", t_issolution, 2, 5),
    _t(4, "rests(equation)", "Where a quantity stays as it is, and whether it comes back after a push.", "rests(y' = y*(3 - y))", t_rests, 1, 2),
    _t(4, "euler(equation, start, end, steps)", "Follows the slopes in small straight steps, with a table.", "euler(y' = x + y, y(0) = 1, 1, 4)", t_euler, 4),
    _t(4, "ode(slope, start, end, steps)", "The solution of y' = slope from a starting point, as decimals.", "ode(x + y, (0, 1), 1)", t_ode, 3, 4),
    _t(4, "grad(expression, letters)", "The gradient: one derivative for each letter.", "grad(x^2*y, [x, y])", t_grad, 2),
    _t(4, "jacobian(expressions, letters)", "All first derivatives, as a matrix.", "jacobian([x*y, x + y], [x, y])", t_jacobian, 2),
    _t(14, "partial(expression, letter, ...)", "The derivative for one letter, while the others stay put. More letters take more derivatives, and an equation gives the slope of z.", "partial(x^2*y^3, x)", t_partial, 2, 9),
    _t(14, "gradient(expression, point)", "The gradient of a function: the arrow that points straight uphill.", "gradient(x^2*y, (1, 3))", t_gradient, 1, 2),
    _t(14, "slopeto(expression, point, direction)", "The slope of a surface in any direction.", "slopeto(x^2 + x*y, (1, 2), (3, 4))", t_slopeto, 3),
    _t(14, "steepest(expression, point)", "How steep a surface is at a point, and which way is up.", "steepest(x^2 + x*y, (1, 2))", t_steepest, 2),
    _t(14, "tangentplane(expression, point)", "The plane that touches a surface: a function of x and y, or an equation with x, y and z.", "tangentplane(x^2 + y^2, (1, 2))", t_tangentplane, 2),
    _t(14, "nearby(expression, point, place)", "The tangent plane as a stand-in for a function close to a point.", "nearby(sqrt(x^2 + y^2), (3, 4), (3.1, 3.9))", t_nearby, 2, 3),
    _t(14, "errorof(expression, point, errors)", "How far off a result can be, if the values that go in are a little off.", "errorof(x*y, (30, 20), (0.1, 0.2))", t_errorof, 3),
    _t(14, "hessian(expression, point)", "All the second derivatives of a function, as a matrix.", "hessian(x^3 + x*y^2, (1, 2))", t_hessian, 1, 2),
    _t(14, "level(expression, height)", "A level curve: all the points with one value. Instead of the height, you can give a point on the curve.", "level(x^2 + 4y^2, (2, 1))", t_level, 2),
    _t(14, "cut(surface, letter = value)", "A slice of a surface.", "cut(x^2 - y^2, x = 1)", t_cut, 2),
    _t(14, "planelimit(expression, point)", "A limit in the plane: many paths, and a proof where one is found.", "planelimit(x*y/(x^2 + y^2), (0, 0))", t_planelimit, 2),
    _t(14, "chain(expression, rule, ...)", "The chain rule along every way: the letters inside depend on others.", "chain(x^2*y, x = t^2, y = t^3)", t_chain, 2, 7),
    _t(14, "critical(expression)", "Every place where a surface is level, and whether it's a peak, a valley or a pass.", "critical(x^3 + y^3 - 3x*y)", t_critical, 1),
    _t(14, "secondtest(expression, point)", "Peak, valley or pass: what the second derivatives say about one point.", "secondtest(x^2 - y^2, (0, 0))", t_secondtest, 2),
    _t(14, "closeup(expression, point)", "The stand-in of second degree that fits best close to a point.", "closeup(e^x*cos(y), (0, 0))", t_closeup, 2),
    _t(14, "lagrange(expression, rule, ...)", "The smallest and the largest value on a curve or a surface, with the multiplier.", "lagrange(x*y, x^2 + 4y^2 = 8)", t_lagrange, 2, 4),
    _t(14, "within(expression, region)", "The smallest and the largest value in a region: an inequality, two opposite corners of a rectangle, or all its corners.", "within(x^2 + 2y^2 - x, x^2 + y^2 <= 1)", t_within, 2, 13),
    _t(14, "descend(expression, start, size, steps)", "Goes downhill in small steps against the gradient, with a table.", "descend(x^2 + 3y^2, (4, 2), 0.1, 10)", t_descend, 4),
    _t(14, "double(expression, range, range)", "The volume under a surface: two integrals, the inside one first. Its borders may use the other letter.", "double(x*y, (y, 0, x), (x, 0, 2))", _with_spans(vo.several), 3),
    _t(14, "triple(expression, range, range, range)", "Three integrals, one after the other, for a solid.", "triple(x, (z, 0, 1 - x - y), (y, 0, 1 - x), (x, 0, 1))", _with_spans(vo.several), 4),
    _t(14, "swaporder(expression, range, range)", "A double integral with its letters in the other order.", "swaporder(e^(y^2), (y, x, 1), (x, 0, 1))", _with_spans(vo.swap_order), 3),
    _t(14, "inpolar(expression, range, range)", "A double integral in polar coordinates: r is the distance, t the angle.", "inpolar(x^2 + y^2, (r, 0, 2), (t, 0, 2pi))", _round_spans("polar"), 3),
    _t(14, "incylinder(expression, range, range, range)", "A triple integral in cylindrical coordinates, with z, r and t.", "incylinder(z, (z, 0, 4 - r^2), (r, 0, 2), (t, 0, 2pi))", _round_spans("cylinder"), 4),
    _t(14, "insphere(expression, range, range, range)", "A triple integral in spherical coordinates: r is the distance, p the angle from the z-axis, t the one around it.", "insphere(1, (r, 0, 3), (p, 0, pi), (t, 0, 2pi))", _round_spans("sphere"), 4),
    _t(14, "areafactor(formula, formula, ...)", "How many times larger small areas or volumes get in new coordinates.", "areafactor(r*cos(t), r*sin(t))", t_areafactor, 2, 3),
    _t(14, "averageover(expression, range, range, ...)", "The average of a function over an area or a solid.", "averageover(x*y, (y, 0, 3), (x, 0, 2))", _with_spans(vo.average_over), 3, 4),
    _t(14, "balance(density, range, range, ...)", "The mass of a plate or a solid, and the point where it balances.", "balance(1, (y, 0, x), (x, 0, 3))", _with_spans(vo.balance), 3, 4),
    _t(14, "inertia(density, range, range, ...)", "How hard it is to turn a plate around the origin, or a solid around the z-axis.", "inertia(1, (r, 0, 2), (t, 0, 2pi))", _with_spans(vo.inertia), 3, 4),
    _t(14, "gridsum(expression, range, range)", "A volume from boxes. Each range also says how many parts it has.", "gridsum(x*y, (x, 0, 2, 2), (y, 0, 4, 2))", t_gridsum, 3),
    _t(14, "velocity(curve, moment)", "How a point moves along a curve: its velocity, its speed and its acceleration.", "velocity((cos(t), sin(t), t), pi)", _for_curve(fi.velocity), 1, 2),
    _t(14, "tangentline(curve, moment)", "The line that touches a curve at one moment.", "tangentline((t, t^2, t^3), 1)", _for_curve(fi.tangent_line), 2),
    _t(14, "curvelength(curve, range)", "The length of a curve in the plane or in space.", "curvelength((cos(t), sin(t), t), (t, 0, 2pi))", t_curvelength, 2),
    _t(14, "curvature(curve, moment)", "How sharply a curve bends: 1 divided by the radius of the circle that fits best.", "curvature((t, t^2), 0)", _for_curve(fi.curvature), 1, 2),
    _t(14, "motion(acceleration, velocity, place)", "Where something is at the time t, from its acceleration and its start.", "motion((0, -10), (3, 20), (0, 2))", t_motion, 3),
    _t(14, "alongcurve(expression, curve, range)", "A function added up along a curve, such as the mass of a wire.", "alongcurve(x*y, (cos(t), sin(t)), (t, 0, pi/2))", t_alongcurve, 3),
    _t(14, "work(field, curve, range)", "What a field does along a curve. Points instead of the curve give straight ways: work((y, x), (0, 0), (1, 2)).", "work((-y, x), (cos(t), sin(t)), (t, 0, 2pi))", t_work, 3, 12),
    _t(14, "potential(field)", "The function whose gradient is this field, if there is one.", "potential((2x*y, x^2 + 1))", _for_field(lambda f, _: fi.potential(f)), 1),
    _t(14, "divergence(field, point)", "How much more flows out of a small spot than into it.", "divergence((x*y, y^2, z))", _for_field(fi.divergence), 1, 2),
    _t(14, "curl(field, point)", "How a field makes a small wheel spin.", "curl((-y, x))", _for_field(fi.curl), 1, 2),
    _t(14, "drift(field, start, step, count)", "Where a leaf goes that follows the arrows of a field.", "drift((-y, x), (1, 0), 0.1, 10)", t_drift, 4),
    _t(14, "fluxacross(field, curve, range)", "How much of a field flows across a curve. Points instead of the curve give straight ways: fluxacross((x, y), (0, 0), (1, 2)).", "fluxacross((x, y), (cos(t), sin(t)), (t, 0, 2pi))", t_fluxacross, 3, 12),
    _t(14, "enclosed(curve, range)", "The area inside of a closed curve, from its edge. Corners give the area of a polygon: enclosed((0, 0), (4, 0), (1, 3)).", "enclosed((3cos(t), 2sin(t)), (t, 0, 2pi))", t_enclosed, 2, 12),
    _t(14, "circulation(field, range, range)", "The integral of a field around a region, from the curl inside: Green's theorem.", "circulation((-y, x), (y, 0, x), (x, 0, 2))", _over_ranges(fl.circulation), 3),
    _t(14, "outflow(field, range, range, ...)", "How much flows out of a region or a solid, from the divergence inside: Gauss's theorem.", "outflow((x, y, z), (r, 0, 2), (p, 0, pi), (t, 0, 2pi))", _over_ranges(fl.outflow), 3, 4),
    _t(14, "surfacenormal(surface, point)", "The arrow at a right angle to a surface with two letters, and the plane that touches it.", "surfacenormal((r*cos(t), r*sin(t), r^2), (1, 0))", _for_field(fl.normal_to), 1, 2),
    _t(14, "surfacearea(surface, range, range)", "The area of a bent surface.", "surfacearea((r*cos(t), r*sin(t), r^2), (r, 0, 1), (t, 0, 2pi))", _over_ranges(fl.surface_area), 3),
    _t(14, "oversurface(expression, surface, range, range)", "A function added up over a surface, such as the mass of a shell.", "oversurface(z, (cos(t), sin(t), z), (z, 0, 2), (t, 0, 2pi))", t_oversurface, 4),
    _t(14, "flux(field, surface, range, range)", "How much of a field flows through a surface.", "flux((x, y, z), (x, y, 1 - x - y), (y, 0, 1 - x), (x, 0, 1))", _on_surface(fl.flux), 4),
    _t(14, "stokes(field, surface, range, range)", "The integral along the edge of a surface, from the curl on it: Stokes' theorem.", "stokes((-y, x, z), (r*cos(t), r*sin(t), 1 - r^2), (r, 0, 1), (t, 0, 2pi))", _on_surface(fl.stokes), 4),
    _t(14, "laplacian(expression, point)", "The divergence of the gradient: whether the values around are higher or lower.", "laplacian(x^2*y - y^3/3)", t_laplacian, 1, 2),
    _t(5, "det(matrix)", "The determinant.", "det([[1, 2], [3, 4]])", t_det, 1),
    _t(5, "inv(matrix)", "The inverse.", "inv([[2, 1], [5, 3]])", t_inv, 1),
    _t(5, "matmul(matrix, matrix)", "Two matrices multiplied, entry by entry.", "matmul([[1, 2], [3, 4]], [[5, 6], [7, 8]])", t_matmul, 2),
    _t(5, "augmented(equation, ...)", "A system of equations as a table of numbers.", "augmented(x + y + z = 6, x - y = 1, y + 2z = 8)", t_augmented, 1, 8),
    _t(5, "gauss(equation, ...)", "A system solved with row operations, step by step.", "gauss(x + y + z = 6, x - y = 1, y + 2z = 8)", t_gauss, 1, 8),
    _t(5, "cramer(equation, ...)", "A system solved with determinants.", "cramer(2x + y = 5, x - 3y = -1)", t_cramer, 1, 8),
    _t(5, "use(matrix, vector)", "What a matrix makes of a vector, as a mix of its columns.", "use([[2, 1], [0, 3]], [4, 1])", lambda m, v: Answer(*mc.use(m, v)), 2),
    _t(5, "sends(starts, goals)", "The one matrix that takes each start to its goal.", "sends([[1, 1], [1, 2]], [[3, 0], [4, 1]])", lambda a, b: Answer(*mc.sends(a, b)), 2),
    _t(5, "turn(angle, axis)", "The matrix of a turn to the left, or around an axis in space.", "turn(60°)", lambda *a: Answer(*mc.turn(a[0], *a[1:])), 1, 2),
    _t(5, "mirror(vector)", "The matrix that mirrors in the line along a vector.", "mirror([2, 1])", lambda v: Answer(*mc.mirror(v)), 1),
    _t(5, "shadow(vector)", "The matrix that drops everything straight onto the line along a vector.", "shadow([2, 1])", lambda v: Answer(*mc.shadow(v)), 1),
    _t(5, "shift(vector)", "The matrix that slides points, with one more row and column.", "shift([3, 1])", lambda v: Answer(*mc.shift(v)), 1),
    _t(5, "lu(matrix)", "A matrix as a lower triangle times an upper one.", "lu([[2, 1], [6, 8]])", lambda m: Answer(*mc.split(m)), 1),
    _t(5, "transpose(matrix)", "Rows and columns swapped.", "transpose([[1, 2, 3], [4, 5, 6]])", t_transpose, 1),
    _t(5, "rref(matrix)", "Reduced row echelon form, with every step.", "rref([[1, 2, 3], [4, 5, 6]])", t_rref, 1),
    _t(5, "rank(matrix)", "How many rows are independent.", "rank([[1, 2], [2, 4]])", t_rank, 1),
    _t(5, "nullspace(matrix)", "Vectors that span everything sent to zero.", "nullspace([[1, 2], [2, 4]])", lambda m: Answer(*bs.lost(m)), 1),
    _t(5, "nullity(matrix)", "How many directions a matrix loses.", "nullity([[1, 2, 3], [2, 4, 6]])", lambda m: Answer(*bs.nullity(m)), 1),
    _t(5, "colspace(matrix)", "The columns that are needed for everything that can come out.", "colspace([[1, 2, 0], [2, 4, 1]])", lambda m: Answer(*bs.columns(m)), 1),
    _t(5, "rowspace(matrix)", "Rows that span the same as all the rows.", "rowspace([[1, 2, 0], [2, 4, 1]])", lambda m: Answer(*bs.rows(m)), 1),
    _t(5, "basis(vector, ...)", "The vectors of a list that are needed for its span.", "basis([1, 2], [2, 4], [0, 1])", t_basis, 1, 11),
    _t(5, "coords(vector, basis)", "How much of each basis vector is in a vector.", "coords([7, 4], [[1, 2], [3, 0]])", lambda v, vs: Answer(*bs.coords(v, vs)), 2),
    _t(5, "inbasis(matrix, basis)", "The same machine in other directions.", "inbasis([[2, 1], [1, 2]], [[1, 1], [1, -1]])", lambda m, vs: Answer(*bs.in_basis(m, vs)), 2),
    _t(5, "cr(matrix)", "A matrix as the columns that it needs, times how to mix them.", "cr([[1, 2, 3], [2, 4, 6]])", lambda m: Answer(*bs.needed(m)), 1),
    _t(5, "interpolate(point, ...)", "The polynomial of the lowest degree through all the points.", "interpolate([1, 2], [2, 5], [3, 10])", t_interpolate, 1, 11),
    _t(5, "eigen(matrix)", "The numbers by which a matrix only stretches, and the directions in which it does.", "eigen([[2, 1], [1, 2]])", lambda m: Answer(*st.eigen(m)), 1),
    _t(5, "charpoly(matrix)", "The characteristic polynomial.", "charpoly([[2, 1], [1, 2]])", t_charpoly, 1),
    _t(5, "diagonalize(matrix)", "A matrix as P*D*P^-1, where D only stretches.", "diagonalize([[4, 1], [2, 3]])", lambda m: Answer(*st.diagonalize(m)), 1),
    _t(5, "matpower(matrix, exponent)", "A power of a matrix, also with a letter as the exponent.", "matpower([[4, 1], [2, 3]], n)", lambda m, n: Answer(*st.matpower(m, n)), 2),
    _t(5, "powermethod(matrix, start, steps)", "The largest eigenvalue by using the matrix again and again, with a table.", "powermethod([[4, 1], [2, 3]], [1, 0], 10)", lambda *a: Answer(*st.powermethod(*a)), 2, 3),
    _t(5, "steady(matrix)", "The shares that stay as they are, if each column says where things move.", "steady([[0.9, 0.2], [0.1, 0.8]])", lambda m: Answer(*st.steady(m)), 1),
    _t(5, "dsystem(matrix, start)", "The motion x' = M*x from a start, with t for the time.", "dsystem([[1, 2], [2, 1]], [3, 1])", lambda m, v: Answer(*st.dsystem(m, v)), 2),
    _t(5, "spectral(matrix)", "A symmetric matrix as Q*D*Q^T, with right angles in Q.", "spectral([[2, 1], [1, 2]])", lambda m: Answer(*st.spectral(m)), 1),
    _t(5, "quadform(expression)", "The matrix of squares and mixed terms, and whether they can be negative.", "quadform(5x^2 + 4x*y + 2y^2)", lambda e: Answer(*st.quadform(e)), 1),
    _t(5, "svd(matrix)", "Any matrix as a turn, a stretch and another turn: U*S*V^T.", "svd([[3, 0], [4, 5]])", lambda m: Answer(*st.svd(m)), 1),
    _t(5, "lowrank(matrix, rank)", "The matrix with this rank that comes closest.", "lowrank([[3, 0], [4, 5]], 1)", lambda m, k: Answer(*st.lowrank(m, k)), 2),
    _t(5, "pca(point, ...)", "The directions in which a cloud of points is widest.", "pca([1, 1], [2, 3], [3, 2], [4, 4])", t_pca, 1, 200),
    _t(5, "trace(matrix)", "The diagonal added up.", "trace([[1, 2], [3, 4]])", t_trace, 1),
    _t(5, "identity(size)", "The identity matrix.", "identity(3)", t_identity, 1),
    _t(5, "combine(numbers, vectors)", "A mix of vectors: each one times its number, and then all added.", "combine([2, -1], [[1, 2], [3, 0]])", lambda c, vs: Answer(*sn.combine(c, vs)), 2),
    _t(5, "weights(goal, vectors)", "The numbers that mix the goal from the vectors, if there are any.", "weights([7, 4], [[1, 2], [3, 0]])", lambda goal, vs: Answer(*sn.weights(goal, vs)), 2),
    _t(5, "independent(vector, ...)", "Whether each vector brings in something new.", "independent([1, 2, 3], [4, 5, 6], [7, 8, 9])", t_independent, 1, 11),
    _t(5, "relation(vector, ...)", "Numbers that mix the zero vector, if the vectors depend on each other.", "relation([1, 2, 3], [4, 5, 6], [7, 8, 9])", t_relation, 1, 11),
    _t(5, "dot(a, b)", "The dot product.", "dot([1, 2, 3], [4, 5, 6])", t_dot, 2),
    _t(5, "cross(a, b)", "The cross product.", "cross([1, 0, 0], [0, 1, 0])", t_cross, 2),
    _t(5, "norm(vector)", "The length of a vector.", "norm([3, 4])", t_norm, 1),
    _t(5, "unit(vector)", "The same direction with length 1.", "unit([3, 4])", t_unit, 1),
    _t(5, "angle(a, b)", "The angle between two vectors, in radians.", "angle([1, 0], [1, 1])", t_angle, 2),
    _t(5, "cosine(a, b)", "How alike two directions are, from -1 to 1, in any number of dimensions.", "cosine([1, 2, 3, 4], [2, 4, 6, 9])", lambda a, b: Answer(*sn.alike(a, b)), 2),
    _t(5, "proj(a, b)", "The part of a that points along b.", "proj([3, 4], [1, 0])", t_proj, 2),
    _t(5, "onto(vector, vectors)", "The nearest point to a vector in the span of others.", "onto([1, 2, 6], [[1, 1, 0], [0, 1, 1]])", lambda v, vs: Answer(*pp.onto(v, vs)), 2),
    _t(5, "perp(vector, ...)", "Everything that's perpendicular to all of them.", "perp([1, 1, 0], [0, 1, 1])", t_perp, 1, 11),
    _t(5, "straighten(vector, ...)", "A basis with right angles that spans the same, without roots.", "straighten([1, 1, 0], [0, 1, 1])", t_straighten, 1, 11),
    _t(5, "orthonormal(vector, ...)", "Perpendicular unit vectors that span the same space.", "orthonormal([1, 1], [1, 0])", t_orthonormal, 1, 11),
    _t(5, "projector(vector, ...)", "The matrix that drops everything straight onto a span.", "projector([1, 0, 1], [0, 1, 0])", t_projector, 1, 11),
    _t(5, "flip(vector)", "The matrix that mirrors in the plane perpendicular to a vector.", "flip([1, 1, 1])", lambda v: Answer(*pp.flip(v)), 1),
    _t(5, "qr(matrix)", "A matrix as perpendicular columns of length 1, times a triangle.", "qr([[3, 1], [4, 3]])", lambda m: Answer(*pp.qr(m)), 1),
    _t(5, "leastsquares(matrix, vector)", "The best answer to a system that may have no exact one.", "leastsquares([[1, 0], [1, 1], [1, 2]], [1, 2, 4])", lambda m, v: Answer(*pp.least_squares(m, v)), 2),
    _t(5, "shortest(matrix, vector)", "The shortest of all the best answers.", "shortest([[1, 2, 2]], [9])", lambda m, v: Answer(*pp.shortest(m, v)), 2),
    _t(5, "polyfit(degree, point, ...)", "The polynomial that comes closest to the points.", "polyfit(1, [0, 1], [1, 2], [2, 4])", t_polyfit, 2, 12),
    _t(6, "summary(values)", "Everything about a list on one page.", "summary(4, 8, 15, 16, 23, 42)", _listed(da.summary), 1, 200),
    _t(6, "mean(values)", "The average.", "mean(4, 8, 15, 16, 23, 42)", _listed(da.mean, _data), 1, 200),
    _t(6, "median(values)", "The middle value.", "median(4, 8, 15, 16, 23, 42)", _listed(da.median), 1, 200),
    _t(6, "mode(values)", "The value that comes most often.", "mode(1, 2, 2, 3)", _picked(da.most_often), 1, 200),
    _t(6, "wmean(values, weights)", "An average where some values count more than others.", "wmean([90, 80, 70], [3, 2, 1])", t_wmean, 2),
    _t(6, "geomean(values)", "The average factor, for things that multiply.", "geomean(1.5, 0.96)", _listed(da.geometric), 1, 200),
    _t(6, "harmean(values)", "The average speed over stretches of the same length.", "harmean(60, 40)", _listed(da.harmonic), 1, 200),
    _t(6, "freq(values)", "How often each value comes, as a table.", "freq(3, 5, 3, 4, 5, 3)", _listed(da.frequencies), 1, 200),
    _t(6, "bins(values, width)", "How many values fall into each group of this width.", "bins([3, 8, 12, 17, 4], 5)", t_bins, 2),
    _t(6, "range(values)", "Highest minus lowest.", "range(4, 8, 15)", _listed(da.reach), 1, 200),
    _t(6, "quartiles(values)", "The five-number summary.", "quartiles(1, 3, 5, 7, 9, 11)", _listed(da.quartiles), 1, 200),
    _t(6, "iqr(values)", "The third quartile minus the first.", "iqr(1, 3, 5, 7, 9, 11)", _listed(da.box_length), 1, 200),
    _t(6, "outliers(values)", "Values that stand far apart from the rest.", "outliers(12, 14, 15, 15, 17, 40)", _picked(da.outliers), 1, 200),
    _t(6, "percentile(values, percent)", "The value with at least this share of the list at or below it.", "percentile([12, 15, 19, 30, 41], 80)", t_percentile, 2),
    _t(6, "var(values)", "The variance of a sample (divided by n - 1).", "var(2, 4, 4, 4, 5, 5, 7, 9)", _spread(True, False), 1, 200),
    _t(6, "stdev(values)", "The standard deviation of a sample.", "stdev(2, 4, 4, 4, 5, 5, 7, 9)", _spread(True, True), 1, 200),
    _t(6, "pvar(values)", "The variance of everyone (divided by n).", "pvar(2, 4, 4, 4, 5, 5, 7, 9)", _spread(False, False), 1, 200),
    _t(6, "pstdev(values)", "The standard deviation of everyone.", "pstdev(2, 4, 4, 4, 5, 5, 7, 9)", _spread(False, True), 1, 200),
    _t(6, "zscore(value, mean, sd)", "How many standard deviations a value is from the mean.", "zscore(82, 70, 8)", t_zscore, 3),
    _t(6, "linreg(xs, ys)", "The line that fits best: the one with the smallest squares of the gaps.", "linreg([1, 2, 3], [2, 4, 5])", t_linreg, 2),
    _t(6, "corr(xs, ys)", "How closely two lists follow a line, from -1 to 1.", "corr([1, 2, 3], [2, 4, 5])", _paired(cn.correlation), 2),
    _t(6, "cov(xs, ys)", "The covariance: do two lists grow together?", "cov([1, 2, 3], [2, 4, 5])", _paired(cn.together), 2),
    _t(6, "rsquared(xs, ys)", "The share of the spread in y that the best line explains.", "rsquared([1, 2, 3], [2, 4, 5])", _paired(cn.explained), 2),
    _t(6, "residuals(xs, ys)", "The gaps between each y and the best line.", "residuals([1, 2, 3], [2, 4, 6.5])", _paired(cn.residuals), 2),
    _t(6, "predict(xs, ys, x)", "The height of the best line at x.", "predict([1, 2, 3, 4, 5], [2, 4, 5, 4, 6], 6)", t_predict, 3),
    _t(6, "spearman(xs, ys)", "The correlation of the places. It only asks if y goes up when x does.", "spearman([1, 2, 3, 4], [1, 10, 100, 1000])", _paired(cn.by_rank), 2),
    _t(6, "slopetest(xs, ys)", "Could this slope be just luck?", "slopetest([1, 2, 3, 4, 5], [2, 4, 5, 4, 6])", _paired(cn.slope_test), 2),
    _t(6, "slopeinterval(xs, ys, level)", "Where the true slope is, with 95% or another level.", "slopeinterval([1, 2, 3, 4, 5], [2, 4, 5, 4, 6])", t_slopeinterval, 2, 3),
    _t(6, "forecast(xs, ys, x, level)", "Where the next y will be at this x, with 95% or another level.", "forecast([1, 2, 3, 4, 5], [2, 4, 5, 4, 6], 6)", t_forecast, 3, 4),
    _t(6, "expreg(xs, ys)", "The curve y = a*b^x that fits, for things that grow by a percentage.", "expreg([0, 1, 2, 3], [5, 8, 11, 17])", _paired(cn.growth), 2),
    _t(6, "powreg(xs, ys)", "The curve y = a*x^b that fits.", "powreg([1, 2, 4, 8], [3, 8, 25, 70])", _paired(cn.power_law), 2),
    _t(6, "either(a, b, both)", "The chance of one thing or another, if you know the chance of both.", "either(1/2, 1/3, 1/6)", _chances(pr.either), 3),
    _t(6, "given(both, known)", "The chance of something, once you know that something else happened.", "given(1/6, 1/2)", _chances(pr.given), 2),
    _t(6, "bayes(before, sign if true, sign if not)", "How likely something is after you've seen a sign for it.", "bayes(0.01, 0.9, 0.05)", _chances(pr.bayes), 3),
    _t(6, "atleastone(p, n)", "The chance that something happens at least once in n tries.", "atleastone(1/6, 4)", t_atleastone, 2),
    _t(6, "comb(n, k)", "Ways to choose k of n when order doesn't matter.", "comb(52, 5)", t_comb, 2),
    _t(6, "perm(n, k)", "Ways to arrange k of n.", "perm(10, 3)", t_perm, 2),
    _t(6, "rearrange(sizes)", "Orders of a row in which some things look the same.", "rearrange(4, 4, 2, 1)", t_rearrange, 1, 99),
    _t(6, "draws(good, all, draws, hits)", "The chance of so many good ones, drawn without putting back.", "draws(4, 52, 5, 2)", t_draws, 4),
    _t(6, "expected(values, chances)", "What you get on average over many tries.", "expected([0, 1, 5], [1/2, 1/3, 1/6])", _expected(pr.expected), 2),
    _t(6, "expvar(values, chances)", "The variance of something random.", "expvar([0, 1, 5], [1/2, 1/3, 1/6])", _expected(pr.expected_spread, False), 2),
    _t(6, "expsd(values, chances)", "How far you usually are from what you expect.", "expsd([0, 10], [1/2, 1/2])", _expected(pr.expected_spread, True), 2),
    _t(6, "dice(number, sides)", "Every sum of some dice, and how likely it is.", "dice(2)", t_dice, 1, 2),
    _t(6, "birthday(people, days)", "The chance that two people share a birthday.", "birthday(23)", t_birthday, 1, 2),
    _t(6, "tries(p, n, luck)", "Try something n times, and see how often it happens.", "tries(1/6, 1000)", t_tries, 2, 3),
    _t(6, "binomial(n, p)", "Every number of hits in n tries, and how likely it is.", "binomial(10, 1/2)", t_binomial, 2),
    _t(6, "binompdf(n, p, k)", "The chance of exactly k hits in n tries.", "binompdf(10, 1/2, 3)", t_binompdf, 3),
    _t(6, "binomcdf(n, p, k)", "The chance of at most k hits in n tries.", "binomcdf(10, 1/2, 3)", t_binomcdf, 3),
    _t(6, "binombetween(n, p, low, high)", "The chance of a number of hits from low to high.", "binombetween(10, 1/2, 4, 6)", t_binombetween, 4),
    _t(6, "geompdf(p, k)", "The chance that the first hit comes exactly on try k.", "geompdf(1/6, 3)", _first(di.first_at), 2),
    _t(6, "geomcdf(p, k)", "The chance that the first hit comes on try k or earlier.", "geomcdf(1/6, 4)", _first(di.first_by), 2),
    _t(6, "poissonpdf(mean, k)", "The chance of exactly k events.", "poissonpdf(3, 2)", _first(di.events), 2),
    _t(6, "poissoncdf(mean, k)", "The chance of at most k events.", "poissoncdf(3, 2)", _first(di.events_up_to), 2),
    _t(6, "expcdf(mean, x)", "The chance that the next event comes within x.", "expcdf(10, 5)", t_expcdf, 2),
    _t(6, "normcdf(x, mean, sd)", "The chance of at most x in a normal distribution.", "normcdf(1.96)", t_normcdf, 1, 3),
    _t(6, "normbetween(low, high, mean, sd)", "The chance of a value from low to high in a normal distribution.", "normbetween(85, 115, 100, 15)", t_normbetween, 2, 4),
    _t(6, "norminv(p, mean, sd)", "The value with chance p below it.", "norminv(0.975)", t_norminv, 1, 3),
    _t(6, "tcdf(t, df)", "The chance of at most t in Student's t distribution.", "tcdf(2, 10)", t_tcdf, 2),
    _t(6, "tinv(p, df)", "The value with chance p below it in Student's t distribution.", "tinv(0.975, 10)", lambda p, df: Answer(*sa.t_value(_expr(p), _expr(df))), 2),
    _t(6, "meanerror(sd, n)", "The standard error: how far the mean of n values usually is from the true mean.", "meanerror(12, 36)", _first(sa.mean_error), 2),
    _t(6, "properror(p, n)", "The standard error of a share in a sample of n.", "properror(0.5, 400)", _first(sa.share_error), 2),
    _t(6, "zinterval(mean, sd, n, level)", "An interval for the true mean, if you know the standard deviation of everybody.", "zinterval(52, 6, 36, 0.95)", t_zinterval, 3, 4),
    _t(6, "tinterval(mean, sd, n, level)", "An interval for the true mean from a sample, or from a list.", "tinterval(52, 6, 9, 0.95)", t_tinterval, 1, 4),
    _t(6, "propinterval(hits, n, level)", "An interval for the true share, from the hits in a sample.", "propinterval(540, 1000)", _of_hits(sa.for_share), 2, 3),
    _t(6, "wilson(hits, n, level)", "An interval for a share that also works for few hits, or none.", "wilson(0, 20)", _of_hits(sa.wilson), 2, 3),
    _t(6, "meandiff(mean, sd, n, mean, sd, n, level)", "An interval for the difference of two true means.", "meandiff(83, 12, 40, 78, 10, 50)", t_meandiff, 6, 7),
    _t(6, "propdiff(hits, n, hits, n, level)", "An interval for the difference of two true shares.", "propdiff(120, 200, 90, 180)", t_propdiff, 4, 5),
    _t(6, "meansize(margin, sd, level)", "How many values you need for a mean with this margin of error.", "meansize(2, 15)", t_meansize, 2, 3),
    _t(6, "propsize(margin, level, p)", "How many people to ask for a share with this margin of error.", "propsize(0.03)", t_propsize, 1, 3),
    _t(6, "recapture(marked, caught, again)", "How many animals there are, from marking some and catching some again.", "recapture(50, 40, 8)", lambda a, b, c: Answer(*sa.recapture(_int(a), _int(b), _int(c))), 3),
    _t(6, "tanks(largest, count)", "How many numbered things there are, from the largest number you've seen.", "tanks(60, 4)", lambda m, k: Answer(*sa.tanks(_int(m), _int(k))), 2),
    _t(6, "bootstrap([a, b, ...], runs, luck)", "Draw new samples from your sample, and see how much their means jump.", "bootstrap([3, 5, 8, 12, 14], 1000)", t_bootstrap, 1, 3),
    _t(6, "chisqcdf(x, df)", "The chance of at most x in a chi-squared distribution.", "chisqcdf(3.84, 1)", t_chi2cdf, 2),
    _t(6, "chisqinv(p, df)", "The value with chance p below it in a chi-squared distribution.", "chisqinv(0.95, 3)", lambda p, df: Answer(*hy.chi_value(_expr(p), _expr(df))), 2),
    _t(6, "binomtest(hits, n, p)", "Could this many hits be just luck, if each try has the chance p? All chances are added up.", "binomtest(16, 20, 1/2)", lambda h, n, p: Answer(*hy.exact_hits(_int(h), _int(n), _expr(p))), 3),
    _t(6, "proptest(hits, n, p)", "The same for many tries, or for two groups: proptest(120, 200, 90, 180).", "proptest(560, 1000, 1/2)", t_proptest, 3, 4),
    _t(6, "ztest(mean, claim, sd, n)", "Could this mean be luck, if the true one is the claim? Or two groups: ztest(83, 12, 40, 78, 10, 50).", "ztest(52, 50, 6, 36)", t_ztest, 4, 6),
    _t(6, "ttest([a, b, ...], claim)", "The same with the spread of the sample. It also takes two lists, or ttest(mean, claim, sd, n).", "ttest([12, 15, 11, 14, 13], 11)", t_ttest, 1, 4),
    _t(6, "fisher(a, b, c, d)", "Hits and misses in two small groups: every way to deal out the hits is counted.", "fisher(7, 3, 2, 8)", lambda *v: Answer(*hy.fisher(*map(_int, v))), 4),
    _t(6, "shuffle([a, b, ...], [c, d, ...], runs, luck)", "Shuffle the values of two groups, and see how often their means are as far apart as in real life.", "shuffle([12, 15, 14, 17], [9, 11, 12, 10])", t_shuffle, 2, 4),
    _t(6, "chisqfit([a, b, ...], [shares])", "Do these counts fit to the shares that somebody claims? Without shares, all should be alike.", "chisqfit([8, 12, 9, 11, 6, 14])", t_chisqfit, 1, 2),
    _t(6, "chisqtable([[a, b], [c, d]])", "Do the rows of a table of counts have anything to do with its columns?", "chisqtable([[30, 20], [15, 35]])", t_chisqtable, 1),
    _t(6, "testpower(gap, sd, n, line)", "How likely a test finds a real difference of this size.", "testpower(2, 6, 36)", t_testpower, 3, 4),
    _t(6, "testsize(gap, sd, power, line)", "How many values a test needs to find a real difference of this size.", "testsize(2, 6, 0.8)", t_testsize, 2, 4),
    _t(7, "isprime(n)", "Whether n is prime.", "isprime(2^31 - 1)", _whole(wh.prime), 1),
    _t(7, "primefactors(n)", "The primes a number is made of.", "primefactors(5040)", _whole(wh.factors), 1),
    _t(7, "primes(from, to)", "The primes in a range.", "primes(10, 50)", t_primes, 1, 2),
    _t(7, "nextprime(n)", "The first prime above n.", "nextprime(100)", t_nextprime, 1),
    _t(7, "divisors(n)", "Everything that divides n.", "divisors(60)", _whole(wh.divisors, "list"), 1),
    _t(7, "mod(a, n)", "The remainder.", "mod(-7, 5)", t_mod, 2),
    _t(7, "powmod(a, b, n)", "The remainder of a^b, quickly.", "powmod(7, 128, 13)", _whole(wh.power_rest), 3),
    _t(7, "modinv(a, n)", "The number that undoes multiplying by a, modulo n.", "modinv(3, 26)", _whole(wh.undo), 2),
    _t(7, "bezout(a, b)", "The gcd as a sum of multiples of a and b.", "bezout(240, 46)", _whole(wh.mix, "list"), 2),
    _t(7, "crt(remainders, moduli)", "The number with these remainders (Chinese remainder theorem).", "crt([2, 3, 2], [3, 5, 7])", t_crt, 2),
    _t(7, "totient(n)", "How many numbers below n share no factor with it.", "totient(36)", _whole(wh.strangers), 1),
    _t(7, "divisorcount(n)", "How many divisors a number has.", "divisorcount(360)", _whole(wh.divisor_count), 1),
    _t(7, "divisorsum(n)", "All the divisors of a number, added up.", "divisorsum(28)", _whole(wh.divisor_sum), 1),
    _t(7, "primecount(n)", "How many primes there are up to n.", "primecount(1000)", _whole(wh.prime_count), 1),
    _t(7, "factpower(n, p)", "How often a prime goes into n!.", "factpower(100, 5)", _whole(wh.in_factorial), 2),
    _t(7, "goldbach(n)", "An even number as a sum of two primes, in every way.", "goldbach(48)", _whole(wh.goldbach), 1),
    _t(7, "congruence(a, b, n)", "Every x for which a x and b leave the same rest, divided by n.", "congruence(6, 4, 10)", _whole(wh.solve_rest), 3),
    _t(7, "dioph(a, b, c)", "All the whole numbers x and y with a x + b y = c. Every whole number k gives one pair.", "dioph(5, 8, 71)", t_dioph, 3),
    _t(7, "timestable(n)", "The multiplication table of the rests modulo n.", "timestable(7)", _whole(wh.times_table, "grid"), 1),
    _t(7, "luhn(digits)", "The check digit of a credit card.", "luhn(7992739871)", _whole(wh.luhn), 1),
    _t(7, "ean(digits)", "The check digit of a barcode, or of an ISBN with 13 digits.", "ean(978030640615)", _whole(wh.barcode), 1),
    _t(7, "fibonacci(n)", "The nth Fibonacci number.", "fibonacci(50)", t_fibonacci, 1),
    _t(8, "truth(statement)", "A truth table.", "truth(p and q -> p)", lambda p: Answer(*lo.table_of(p)), 1),
    _t(8, "equiv(statement, statement)", "Whether two statements always agree.", "equiv(not (p and q), not p or not q)", lambda p, q: Answer(*lo.equiv(p, q)), 2),
    _t(8, "negate(statement)", "The opposite, with every not as far inside as it goes.", "negate(p and q -> r)", lambda p: Answer(*lo.negate(p)), 1),
    _t(8, "follows(premises, conclusion)", "Whether something has to be true if the premises are.", "follows([p -> q, not q], not p)", t_follows, 2),
    _t(8, "satisfy(statement, statement, ...)", "Every way to make the statements true together.", "satisfy(a <-> not b, b <-> a and b)", lambda *ts: Answer(*lo.satisfy(*ts)), 1, 20),
    _t(8, "minimize(statement)", "The shortest way to write it with and, or and not.", "minimize(p and q or p and not q or not p and q)", lambda p: Answer(*lo.minimize(p)), 1),
    _t(8, "dnf(statement)", "One part for each row where it's true, joined with or.", "dnf(p <-> q)", lambda p: Answer(*lo.dnf(p)), 1),
    _t(8, "cnf(statement)", "One part for each row where it's false, joined with and.", "cnf(p <-> q)", lambda p: Answer(*lo.cnf(p)), 1),
    _t(8, "forall(statement, n, from, to)", "Whether it's true for every number in a range or a set, or a counterexample.", "forall(isprime(n^2 + n + 41), n, 0, 50)", lambda *a: _each("forall", *a), 3, 4),
    _t(8, "exists(statement, n, from, to)", "Whether it's true for some number in a range or a set, and for which.", "exists(n^2 = 2n + 15, n, 0, 10)", lambda *a: _each("exists", *a), 3, 4),
    _t(8, "induction(term, k, from, formula)", "Both steps of a proof by induction, for a formula of a sum.", "induction(2k - 1, k, 1, n^2)", lambda e, k, a, f: Answer(*lo.induction(_expr(e), _letter(k), _int(a), _expr(f))), 4),
    _t(8, "union(set, set)", "Everything in any of them.", "union({1, 2}, {2, 3})", t_union, 1, 20),
    _t(8, "intersect(set, set)", "Only what is in all of them.", "intersect({1, 2}, {2, 3})", t_intersect, 1, 20),
    _t(8, "difference(set, set)", "What is in the first and not in the second.", "difference({1, 2}, {2, 3})", t_difference, 2),
    _t(8, "symdiff(set, set)", "What is in exactly one of them.", "symdiff({1, 2}, {2, 3})", t_symdiff, 2),
    _t(8, "complement(set, everything)", "Everything that is not in the set.", "complement({1, 2}, {1, 2, 3, 4})", t_complement, 2),
    _t(8, "regions(set, set, set)", "Which members are in which sets, and the sum that counts each one once.", "regions({1, 2, 3, 4}, {3, 4, 5})", t_regions, 2, 3),
    _t(8, "size(set)", "How many members a set has.", "size({2, 3, 5, 7})", t_size, 1),
    _t(8, "subset(set, set)", "Whether all of the first is in the second.", "subset({1}, {1, 2})", t_subset, 2),
    _t(8, "sameset(set, set)", "Whether two sets have the same members.", "sameset({1, 2}, {2, 1, 1})", t_sameset, 2),
    _t(8, "powerset(set)", "Every set you can make from its members.", "powerset({1, 2, 3})", t_powerset, 1),
    _t(8, "pairs(set, set)", "Every pair with one from each.", "pairs({1, 2}, {a, b})", t_pairs, 2),
    _t(8, "relate(statement, x, y, set)", "Every pair that makes a statement true.", "relate(mod(x - y, 3) = 0, x, y, {1, 2, 3, 4, 5})", t_relate, 4, 5),
    _t(8, "properties(pairs, set)", "Whether a relation is reflexive, symmetric, antisymmetric and transitive.", "properties({(1, 1), (2, 2), (1, 2)}, {1, 2})", t_properties, 1, 2),
    _t(8, "classes(pairs, set)", "The classes of an equivalence relation.", "classes({(1, 1), (2, 2), (3, 3), (1, 3), (3, 1)}, {1, 2, 3})", t_classes, 1, 2),
    _t(8, "closure(pairs)", "All links that you get by following several of them.", "closure({(1, 2), (2, 3), (3, 4)})", t_closure, 1),
    _t(8, "hasse(pairs)", "An order without the links that follow from others.", "hasse({(1, 2), (2, 4), (1, 4)})", t_hasse, 1),
    _t(8, "toposort(pairs, set)", "An order in which nothing comes before what it needs.", "toposort({(1, 3), (2, 3), (3, 4)})", t_toposort, 1, 2),
    _t(8, "mapping(pairs, from, to)", "Whether pairs are a function, and if it is injective or surjective.", "mapping({(1, a), (2, b), (3, b)}, {1, 2, 3}, {a, b})", t_mapping, 3),
    _t(9, "order(a, n)", "How often a is multiplied by itself until it is 1 modulo n.", "order(2, 7)", _whole(wh.cycle_length), 2),
    _t(9, "primroot(n)", "The smallest number whose powers give every unit modulo n.", "primroot(23)", t_primroot, 1),
    _t(9, "units(n)", "The multiplication group modulo n, with its table.", "units(8)", t_units, 1),
    _t(9, "cycles(permutation)", "A permutation as cycles, with its order.", "cycles([2, 3, 1, 5, 4])", t_cycles, 1),
    _t(9, "compose(p, q)", "Two permutations or sets of pairs after each other.", "compose([2, 1, 3], [1, 3, 2])", t_compose, 2),
    _t(9, "symmetries(n)", "Every way to put a polygon with equal sides back into its place.", "symmetries(4)", _whole(gr.symmetries), 1),
    _t(9, "mixup([loop], [loop], ...)", "The permutation that some loops describe.", "mixup([1, 3, 2], [4, 5])", t_mixup, 1, 20),
    _t(9, "undo(permutation)", "The way back from a permutation.", "undo([2, 3, 1, 5, 4])", _mixed(gr.undo), 1),
    _t(9, "home(permutation)", "How often a permutation is repeated until everything is back.", "home([2, 3, 1, 5, 4])", _mixed(gr.home), 1),
    _t(9, "repeat(permutation, n)", "A permutation done n times.", "repeat([2, 3, 1, 5, 4], 100)", _mixed(gr.repeat), 2),
    _t(9, "swaps(permutation)", "A permutation as swaps of two, and whether it's even or odd.", "swaps([2, 3, 4, 1])", _mixed(gr.swaps), 1),
    _t(9, "riffle(cards)", "How many perfect shuffles bring a deck back into order.", "riffle(52)", _whole(gr.riffle), 1),
    _t(9, "fifteen([tiles])", "Whether a sliding puzzle can be solved. 0 is the gap.", "fifteen([1, 2, 3, 4, 5, 6, 8, 7, 0])", lambda v: Answer(*gr.fifteen(_ints(v))), 1),
    _t(9, "optable(rule, a, b, set)", "The table of a rule for two members of a set.", "optable(mod(a + b, 4), a, b, {0, 1, 2, 3})", t_optable, 4),
    _t(9, "isgroup(rule, a, b, set)", "Whether a set with a rule is a group, and what's missing if it isn't.", "isgroup(mod(a*b, 5), a, b, {1, 2, 3, 4})", t_isgroup, 4),
    _t(9, "around(k, n)", "Go k on again and again on a clock with n numbers.", "around(8, 12)", _whole(gr.around, "list"), 2),
    _t(9, "generators(n)", "The numbers that reach everything on a clock with n numbers.", "generators(12)", _whole(gr.generators, "list"), 1),
    _t(9, "clockorders(n, m, ...)", "How many members of clocks side by side have which order.", "clockorders(4, 6)", _fold(gr.clockorders), 1, 5),
    _t(9, "samegroup([clocks], [clocks])", "Whether two rows of clocks are the same group.", "samegroup([4, 6], [2, 12])", lambda a, b: Answer(*gr.samegroup(_ints(a), _ints(b))), 2),
    _t(9, "abelian(n)", "Every commutative group with n members.", "abelian(72)", _whole(gr.abelian), 1),
    _t(9, "members(group)", "The members of a group, with their orders and what undoes them.", "members(D_4)", _of_group(gi.members), 1),
    _t(9, "makes(group, set)", "The smallest subgroup with some members in it.", "makes(Z_12, {8, 6})", _of_group(gi.makes), 2),
    _t(9, "issubgroup(group, set)", "Whether some members are a group of their own.", "issubgroup(D_4, {e, t^2, f, t^2f})", _of_group(gi.issubgroup), 2),
    _t(9, "subgroups(group)", "Every subgroup of a group.", "subgroups(S_3)", _of_group(gi.subgroups), 1),
    _t(9, "cosets(group, subgroup)", "The cosets of a subgroup, from the left and from the right.", "cosets(S_3, {e, (1, 2)})", _of_group(gi.cosets), 2),
    _t(9, "conjugates(group, member)", "The members that look the same from another place, for one member or for all.", "conjugates(S_4)", _with_member(gi.conjugates), 1, 2),
    _t(9, "center(group)", "The members that commute with all the others.", "center(D_4)", _of_group(gi.center), 1),
    _t(9, "commutes(group, member)", "Everything that commutes with a member.", "commutes(D_4, f)", _with_member(gi.commutes), 2),
    _t(9, "isnormal(group, subgroup)", "Whether a subgroup is normal.", "isnormal(D_4, {e, t^2})", _of_group(gi.isnormal), 2),
    _t(9, "quotient(group, subgroup)", "The group that the cosets of a normal subgroup make.", "quotient(D_4, {e, t^2})", _of_group(gi.quotient), 2),
    _t(9, "whichgroup(group, subgroup)", "The usual name of a group or of a subgroup.", "whichgroup(U_15)", _of_group(gi.whichgroup), 1, 2),
    _t(9, "clockmaps(m, n)", "Every map from the clock with m numbers to the one with n that keeps adding.", "clockmaps(12, 8)", _whole(gi.clockmaps, "list"), 2),
    _t(9, "keepsrule(rule, x, group, group)", "Whether a map between groups keeps their rule, with its kernel and image.", "keepsrule(2x, x, Z_6, Z_12)", _with_map(gi.keepsrule), 4),
    _t(9, "kernel(rule, x, group, group)", "Everything that a map between groups sends to the member that does nothing.", "kernel(x^2, x, U_15, U_15)", _with_map(gi.kernel), 4),
    _t(9, "automorphisms(group)", "Every way to rename the members of a group so that its table stays right.", "automorphisms(Z_8)", _of_group(gi.automorphisms), 1),
    _t(9, "orbits(moves)", "Where moves carry things: what can reach what.", "orbits({(1, 2, 3), (5, 6)})", _with_moves(mv.orbits), 1),
    _t(9, "groupsize(moves)", "How many different moves a few moves make together, also on Rubik's cube.", "groupsize({(1, 2, 3, 4, 5), (1, 2)})", _with_moves(mv.groupsize), 1),
    _t(9, "stabilizer(moves, thing)", "How many moves leave a thing where it is.", "stabilizer(D_6, 1)", _with_moves(mv.stabilizer), 2),
    _t(9, "solid(faces)", "The turns of a regular solid with 4, 6, 8, 12 or 20 faces.", "solid(6)", _whole(mv.solid), 1),
    _t(9, "patterns(moves, colors)", "How many patterns are really different, if moves don't count.", "patterns(D_4, 3)", _with_moves(mv.patterns), 2),
    _t(9, "inventory(moves, [uses])", "How many patterns use each color a given number of times.", "inventory(D_6, [3, 3])", t_inventory, 2),
    _t(9, "cycleindex(moves)", "The loops of all moves of a group in one polynomial.", "cycleindex(D_4)", t_cycleindex, 1),
    _t(9, "necklaces(beads, colors)", "How many necklaces are different, if you may turn them.", "necklaces(6, 2)", _whole(mv.necklaces), 2),
    _t(9, "bracelets(beads, colors)", "How many bracelets are different, if you may turn and flip them.", "bracelets(6, 2)", _whole(mv.bracelets), 2),
    _t(9, "paint(faces, colors)", "How many ways there are to paint the faces of a regular solid.", "paint(6, 3)", _whole(mv.paint), 2),
    _t(9, "commutator(a, b)", "What's left of two permutations and their ways back.", "commutator((1, 2, 3), (3, 4, 5))", t_commutator, 2),
    _t(9, "farthest(moves)", "The positions of a small puzzle by the moves they need.", "farthest({(1, 2), (1, 2, 3, 4)})", _with_moves(mv.farthest, True), 1),
    _t(9, "fewestmoves(moves, position)", "The shortest way to a position with some moves.", "fewestmoves({(1, 2), (1, 2, 3, 4)}, (1, 3))", t_fewestmoves, 2),
    _t(9, "rubik(turns)", "What some turns of Rubik's cube do, and how often until it's solved again.", "rubik(R U R' U')", lambda t: Answer(*mv.rubik(_cube_moves(t))), 1),
    _t(9, "cubelaws(swaps, twists, flips)", "Whether a cube that was taken apart can be solved.", "cubelaws(1, 0, 0)", _whole(mv.cubelaws), 3),
    _t(9, "ring(clock)", "A clock that adds and multiplies: which numbers have a partner, and which ones make 0.", "ring(Z_12)", _ring_tool(ri.ring, _clock_only), 1),
    _t(9, "zerodivisors(clock)", "The numbers that make 0 with another number that isn't 0.", "zerodivisors(Z_12)", _ring_tool(ri.zero_divisors, _clock_only), 1),
    _t(9, "idempotents(clock)", "The numbers of a clock that are their own squares.", "idempotents(Z_30)", _ring_tool(ri.idempotents, _clock_only), 1),
    _t(9, "gaussdivide(a, b)", "Divide whole numbers with i in them, with a small rest.", "gaussdivide(7 + 3i, 2 - i)", _ring_tool(ri.gauss_divide, _gaussians), 2),
    _t(9, "gaussgcd(a, b)", "The greatest common divisor of whole numbers with i in them.", "gaussgcd(11 + 3i, 1 + 8i)", _ring_tool(ri.gauss_gcd, _gaussians), 2),
    _t(9, "gaussfactor(a)", "Prime factors with i in them.", "gaussfactor(5)", _ring_tool(ri.gauss_factor, _gaussians), 1),
    _t(9, "twosquares(n)", "Every way to write a number as a sum of two squares.", "twosquares(65)", _ring_tool(ri.two_squares, lambda t: (_int(value_of(t)),)), 1),
    _t(9, "polymod(polynomial, clock)", "Calculate with polynomials whose numbers are from a clock.", "polymod((x + 1)^5, Z_5)", _ring_tool(ri.poly_on_clock, _polys_on_clock), 2),
    _t(9, "zerosmod(polynomial, clock)", "The zeros of a polynomial on a clock.", "zerosmod(x^2 - 1, Z_8)", _ring_tool(ri.poly_zeros, _polys_on_clock), 2),
    _t(9, "dividemod(a, b, clock)", "Divide polynomials over a clock, with a rest.", "dividemod(x^4 + 1, x^2 + 2, Z_5)", _ring_tool(ri.poly_divide, _polys_on_clock), 3),
    _t(9, "gcdmod(a, b, clock)", "The greatest common divisor of polynomials over a clock.", "gcdmod(x^4 - 1, x^3 + x, Z_3)", _ring_tool(ri.poly_common, _polys_on_clock), 3),
    _t(9, "factormod(polynomial, clock)", "Factor a polynomial over a clock.", "factormod(x^4 + 1, Z_5)", _ring_tool(ri.poly_factor, _polys_on_clock), 2),
    _t(9, "irreducible(polynomial, clock)", "Whether a polynomial can be factored, over the fractions or over a clock, and why.", "irreducible(x^4 + 1)", t_irreducible, 1, 2),
    _t(9, "irreducibles(clock, degree)", "How many polynomials of a degree can't be factored over a clock.", "irreducibles(Z_2, 4)", _ring_tool(ri.irreducibles, lambda t, d: (_clock_size(t), _int(value_of(d)))), 2),
    _t(9, "restring(polynomial, clock)", "Calculate with the rests after dividing by a polynomial. Is it a field?", "restring(x^2 + x + 1, Z_2)", _ring_tool(ri.rest_ring, _polys_on_clock), 2),
    _t(9, "restinverse(a, polynomial, clock)", "The partner of a rest that makes 1 with it.", "restinverse(x + 1, x^2 + 2, Z_5)", _ring_tool(ri.rest_inverse, _polys_on_clock), 3),
    _t(9, "finitefield(size)", "Whether there's a field with so many members, and how to build it.", "finitefield(16)", _ring_tool(cd.finite_field, lambda t: (_int(value_of(t)),)), 1),
    _t(9, "powertable(a, polynomial, clock)", "The powers of a rest until one of them is 1.", "powertable(x, x^3 + x + 1, Z_2)", _ring_tool(cd.power_table, _polys_on_clock), 3),
    _t(9, "restpower(a, exponent, polynomial, clock)", "A high power of a rest, by squaring.", "restpower(x, 100, x^3 + x + 1, Z_2)", _ring_tool(cd.rest_power, _rest_power), 4),
    _t(9, "minpoly(a, polynomial, clock)", "The smallest polynomial over a clock that has this member of a field as a zero.", "minpoly(x + 1, x^4 + x + 1, Z_2)", _ring_tool(cd.smallest_polynomial, _polys_on_clock), 3),
    _t(9, "hamming(a, b)", "At how many places two words differ.", "hamming([1, 0, 1, 1], [1, 1, 1, 0])", _ring_tool(cd.hamming, lambda a, b: (_ints(value_of(a)), _ints(value_of(b)))), 2),
    _t(9, "code(rows, clock)", "A code from a few of its words: length, free numbers and smallest distance.", "code([[1, 0, 0, 1, 1], [0, 1, 1, 0, 1]], Z_2)", _ring_tool(cd.code, _code_rows), 2),
    _t(9, "cycliccode(polynomial, length, clock)", "The code of all multiples of a polynomial.", "cycliccode(x^3 + x + 1, 7, Z_2)", _ring_tool(cd.cyclic_code, _cyclic), 3),
    _t(9, "checkbits(bits)", "Add checks to some bits, so that one mistake can be repaired.", "checkbits([1, 0, 1, 1])", _ring_tool(cd.check_bits, _word_on_clock()), 1),
    _t(9, "repairbits(bits)", "Find and repair one flipped bit.", "repairbits([0, 1, 1, 0, 1, 1, 1])", _ring_tool(cd.repair_bits, _word_on_clock()), 1),
    _t(9, "reedsolomon(message, length, clock)", "Send the values of a polynomial instead of a message.", "reedsolomon([3, 2], 6, Z_7)", _ring_tool(cd.reed_solomon, _word_on_clock(2, True)), 3),
    _t(9, "rsrepair(values, many, clock)", "Find a message with so many numbers again, though some values are wrong.", "rsrepair([3, 5, 0, 2, 6, 6], 2, Z_7)", _ring_tool(cd.rs_repair, _word_on_clock(2, True)), 3),
    _t(9, "minimal(number)", "The polynomial of the smallest degree that has a number made of roots as a zero.", "minimal(sqrt(2) + sqrt(3))", t_minimal, 1),
    _t(9, "rulerandcompass(corners)", "Whether ruler and compass are enough for a regular polygon.", "rulerandcompass(17)", _ring_tool(ro.polygon, lambda t: (_int(value_of(t)),)), 1),
    _t(9, "cardano(polynomial)", "A zero of a polynomial of degree 3, by the old formula.", "cardano(x^3 + 6x - 20)", t_cardano, 1),
    _t(9, "splittypes(polynomial)", "How a polynomial splits on many clocks, and what that says about its group.", "splittypes(x^5 - x - 1)", _ring_tool(ro.split_types, _one_poly), 1),
    _t(9, "galois(polynomial)", "The group of a polynomial up to degree 5: which moves of the zeros keep all rules.", "galois(x^4 - 2)", _ring_tool(ro.galois, _one_poly), 1),
    _t(9, "solvable(group)", "Whether a group comes down to 1 in steps that commute.", "solvable(S_4)", _ring_tool(ro.solvable, lambda t: (_group(t),)), 1),
    _t(16, "supremum(sequence or set)", "The smallest number that nothing in it is above.", "supremum(n/(n + 1))", _bound(1), 1),
    _t(16, "infimum(sequence or set)", "The largest number that nothing in it is below.", "infimum(x^2 < 2)", _bound(-1), 1),
    _t(16, "rising(sequence)", "Whether a sequence only goes one way, and from where on.", "rising(n^2/2^n)", lambda e: Answer(*nn.rising(_expr(e))), 1),
    _t(16, "fromwhere(sequence, error)", "The place from which on a sequence stays that close to its limit.", "fromwhere((2n + 1)/(n + 3), 1/100)", lambda e, h: Answer(*nn.from_where(_expr(e), _expr(h))), 2),
    _t(16, "cauchyfrom(sequence, error)", "The place from which on any two terms are that close to each other.", "cauchyfrom((-1)^n/n, 1/10)", lambda e, h: Answer(*nn.cauchy_from(_expr(e), _expr(h))), 2),
    _t(16, "clusters(sequence)", "The numbers that a sequence comes back to again and again.", "clusters((-1)^n*n/(n + 1))", lambda e: Answer(*nn.clusters(_expr(e))), 1),
    _t(16, "fractionin(a, b)", "A fraction between two numbers, however close they are.", "fractionin(sqrt(2), 3/2)", lambda a, b: Answer(*nn.fraction_in(_expr(a), _expr(b))), 2),
    _t(16, "babylon(number, start, times)", "A square root by taking the middle again and again, with exact fractions.", "babylon(2, 1, 4)", lambda a, b, k: Answer(*nn.babylon(_expr(a), _expr(b), _int(k))), 3),
    _t(16, "ebounds(n)", "Two numbers with e between them.", "ebounds(100)", lambda n: Answer(*nn.e_bounds(_int(n))), 1),
    _t(16, "telescope(term, start)", "A sum in which almost everything cancels. It starts at 1 if you don't say where.", "telescope(1/(n(n + 1)))", lambda e, k=ONE: Answer(*tt.telescope(_expr(e), _int(k))), 1, 2),
    _t(16, "condense(term)", "Only the terms at 1, 2, 4, 8 and so on, each as often as its block is long.", "condense(1/n^2)", lambda e: Answer(*tt.condense(_expr(e))), 1),
    _t(16, "restafter(term, n)", "What all terms after the first n can still add.", "restafter(1/n^2, 100)", lambda e, k: Answer(*tt.rest_after(_expr(e), _int(k))), 2),
    _t(16, "enoughterms(term, error)", "How many terms are enough for that error.", "enoughterms((-1)^n/n, 1/100)", lambda e, h: Answer(*tt.enough_terms(_expr(e), _expr(h))), 2),
    _t(16, "rootratio(term)", "The limits that the root test and the ratio test need.", "rootratio((3 + (-1)^n)/4^n)", lambda e: Answer(*tt.root_ratio(_expr(e))), 1),
    _t(16, "greedy(goal, steps)", "The terms of 1 - 1/2 + 1/3 - ... in an order that goes to your number.", "greedy(2, 20)", lambda g, k: Answer(*tt.greedy(_expr(g), _int(k))), 2),
    _t(16, "reorder(p, q)", "The sum 1 - 1/2 + 1/3 - ... with p positive terms, then q negative ones, and so on.", "reorder(2, 1)", lambda p, q: Answer(*tt.reorder(_int(p), _int(q))), 2),
    _t(16, "seriesproduct(a, b, count)", "The first terms of the product of two series that start at n = 0.", "seriesproduct(1/2^n, 1/3^n, 5)", lambda a, b, k: Answer(*tt.series_product(_expr(a), _expr(b), _int(k))), 3),
    _t(16, "cantor(x)", "Whether a fraction stays when the middle thirds are taken out again and again.", "cantor(1/4)", lambda x: Answer(*tt.cantor(_expr(x))), 1),
    _t(16, "dust(steps)", "What is left after some steps of taking out the middle thirds.", "dust(5)", lambda k: Answer(*tt.dust(_int(k))), 1),
    _t(16, "offthelist(numbers)", "A number that isn't on your list.", "offthelist([0.31, 1/3, 0.777])", lambda v: Answer(*tt.off_the_list([_expr(x) for x in v] if isinstance(v, list) else [])), 1),
    _t(16, "blanket(length, count)", "Short intervals that cover the fractions between 0 and 1.", "blanket(1/10, 8)", lambda h, k: Answer(*tt.blanket(_expr(h), _int(k))), 2),
    _t(16, "delta(function, place, error)", "The largest delta for an epsilon at one place.", "delta(x^2, 3, 1/10)", lambda e, a, h: Answer(*gg.delta(_expr(e), _expr(a), _expr(h))), 3),
    _t(16, "kindofgap(function, place)", "Whether a function has a gap at a place, and which kind.", "kindofgap(abs(x)/x, 0)", lambda e, a: Answer(*gg.kind_of_gap(_expr(e), _expr(a))), 2),
    _t(16, "glue(left, right, place)", "The number that makes two pieces of a function meet.", "glue(x^2 + c, 3x, 2)", lambda f, g, a: Answer(*gg.glue(_expr(f), _expr(g), _expr(a))), 3),
    _t(16, "openclosed(set)", "Whether a set of numbers is open, closed, bounded or compact.", "openclosed(x^2 <= 2)", t_open_closed, 1),
    _t(16, "subcover(intervals, from, to)", "A few of the open intervals that already cover everything between two ends.", "subcover([[-1, 1/2], [0, 1/3], [1/4, 2]], 0, 1)", lambda v, a, b: Answer(*gg.sub_cover(_open_spans(v), _expr(a), _expr(b))), 3),
    _t(16, "thomae(x, error)", "Thomae's function: 1/q at a fraction p/q, and 0 elsewhere. With an error, it finds the delta.", "thomae(sqrt(2), 1/10)", lambda x, h=None: Answer(*gg.thomae(_expr(x), None if h is None else _expr(h))), 1, 2),
    _t(16, "stairs(x)", "The height of the devil's staircase, which climbs only on the Cantor set.", "stairs(1/4)", lambda x: Answer(*gg.stairs(_expr(x))), 1),
    _t(16, "lipschitz(function, from, to)", "How many times their distance two values can be apart at most.", "lipschitz(x^2, 0, 3)", lambda e, a, b: Answer(*gg.lipschitz(_expr(e), _expr(a), _expr(b))), 3),
    _t(16, "onedelta(function, from, to, error)", "One delta that works at all places between two ends.", "onedelta(x^2, 0, 3, 1/10)", lambda e, a, b, h: Answer(*gg.one_delta(_expr(e), _expr(a), _expr(b), _expr(h))), 4),
    _t(16, "farapart(function, error, delta)", "Two places close together with values that are far apart.", "farapart(x^2, 1, 1/100)", lambda e, h, d: Answer(*gg.far_apart(_expr(e), _expr(h), _expr(d))), 3),
    _t(16, "staysin(function, from, to)", "Whether a function sends an interval into itself, and which points stay.", "staysin(cos(x), 0, 1)", lambda g, a, b: Answer(*gg.stays_in(_expr(g), _expr(a), _expr(b))), 3),
    _t(16, "slopekind(function, place)", "The slope at one place from both sides: a number, a corner, a tip, or none at all.", "slopekind(abs(x), 0)", lambda e, a: Answer(*sx.slope_kind(_expr(e), _expr(a))), 2),
    _t(16, "smoothglue(left, right, place)", "The two numbers that make two pieces meet without a gap and without a corner.", "smoothglue(x^2, a*x + b, 3)", lambda f, g, a: Answer(*sx.smooth_glue(_expr(f), _expr(g), _expr(a))), 3),
    _t(16, "rolle(function, from, to)", "Where a function with the same value at both ends is level in between.", "rolle(x^3 - 3x, 0, sqrt(3))", lambda e, a, b: Answer(*sx.rolle(_expr(e), _expr(a), _expr(b))), 3),
    _t(16, "cauchymean(first, second, from, to)", "Where the slopes of two functions have the same ratio as their changes.", "cauchymean(x^3, x^2, 0, 2)", lambda f, g, a, b: Answer(*sx.cauchy_mean(_expr(f), _expr(g), _expr(a), _expr(b))), 4),
    _t(16, "whereslope(function, slope, from, to)", "The places between two ends where a function has a certain slope.", "whereslope(x^3 - x, 2, 0, 3)", lambda e, m, a, b: Answer(*sx.where_slope(_expr(e), _expr(m), _expr(a), _expr(b))), 4),
    _t(16, "restplace(function, at, degree, place)", "The place where the next derivative gives the rest of a Taylor polynomial exactly.", "restplace(e^x, 0, 2, 1)", lambda e, a, n, b: Answer(*sx.rest_place(_expr(e), _expr(a), _int(n), _expr(b))), 4),
    _t(16, "darboux(function, from, to, pieces)", "The lower and the upper sum. A list of cuts works, too: darboux(x^2, [0, 1, 3]).", "darboux(x^2, 0, 1, 4)", t_darboux, 2, 4),
    _t(16, "enoughpieces(function, from, to, error)", "How many pieces bring the upper and the lower sum closer together than the error.", "enoughpieces(x^2, 0, 1, 1/100)", lambda e, a, b, h: Answer(*sx.enough_pieces(_expr(e), _expr(a), _expr(b), _expr(h))), 4),
    _t(16, "cutsum(function, cuts, places)", "A sum of areas with your own cuts, and your own place in each piece.", "cutsum(x^2, [0, 1, 3], [1/2, 2])", lambda e, p, q: Answer(*sx.cut_sum(_expr(e), mx.vector(p), mx.vector(q))), 3),
    _t(16, "popcornsum(pieces)", "The upper sum of Thomae's function from 0 to 1.", "popcornsum(10)", lambda n: Answer(*sx.popcorn_sum(_int(n))), 1),
    _t(16, "pointlimit(functions, place)", "What a sequence of functions goes to at one place, or at a list of places. The letter n is the number of the function.", "pointlimit(x^n, [0, 1/2, 1])", t_pointlimit, 2),
    _t(16, "supnorm(function, from, to)", "The largest distance from 0, or between two functions: supnorm(x^2, x, 0, 1).", "supnorm(x^2 - x, 0, 1)", t_supnorm, 3, 4),
    _t(16, "distances(functions, limit, from, to)", "The largest distance from the limit, for the functions 1, 2, 4, 8, 16 and 32.", "distances(x/(1 + n*x^2), 0, 0, 2)", lambda *a: Answer(*fm.distances(*map(_expr, a))), 4),
    _t(16, "uniformfrom(functions, limit, from, to, error)", "The first function that is that close to the limit at all places at once.", "uniformfrom(x/(1 + n*x^2), 0, 0, 2, 1/10)", lambda *a: Answer(*fm.uniform_from(*map(_expr, a))), 5),
    _t(16, "limitareas(functions, limit, from, to)", "The areas under the functions 1, 2, 4, 8, 16 and 32, and the area under their limit.", "limitareas(n*x*(1 - x^2)^n, 0, 0, 1)", lambda *a: Answer(*fm.limit_areas(*map(_expr, a))), 4),
    _t(16, "mtest(term, from, to)", "A roof of numbers over a series of functions, and whether the roofs add up to a number.", "mtest(x^n/n^2, -1, 1)", lambda *a: Answer(*fm.m_test(*map(_expr, a))), 3),
    _t(16, "bernstein(function, degree)", "A polynomial from the heights at evenly spaced places from 0 to 1.", "bernstein(x^2, 4)", lambda e, n: Answer(*fm.bernstein(_expr(e), _int(n))), 2),
    _t(16, "contraction(function, from, to, error)", "How much a function shrinks all distances. With an error, how many rounds are enough.", "contraction(cos(x), 0, 1)", lambda *a: Answer(*fm.contraction(*map(_expr, a))), 3, 4),
    _t(16, "picard(slope, at, value, rounds)", "The solution of y' = slope, built by integrating again and again.", "picard(y, 0, 1, 4)", lambda e, a, b, n: Answer(*fm.picard(_expr(e), _expr(a), _expr(b), _int(n))), 4),
    _t(16, "seriessolve(factors, starts, degree)", "The power series of a function from an equation: the highest derivative is a mix of the lower ones.", "seriessolve([-1, 0], [0, 1], 7)", lambda f, s, n: Answer(*fm.series_solve(mx.vector(f), mx.vector(s), _int(n))), 3),
    _t(16, "blancmange(place, zigzags)", "A sum of endlessly many zigzags: a curve without a gap and without a slope.", "blancmange(1/3)", lambda x, n=None: Answer(*fm.blancmange(_expr(x), None if n is None else _int(n))), 1, 2),
    _t(10, "choices(set, k)", "Every choice of k members, where the order doesn't count.", "choices({a, b, c, d}, 2)", t_choices, 2),
    _t(10, "orders(set, k)", "Every order of the members, or of k of them.", "orders({a, b, c})", t_orders, 1, 2),
    _t(10, "multichoose(kinds, k)", "Ways to take k things of some kinds, as often as you like.", "multichoose(4, 6)", _counted(ct.multichoose), 2),
    _t(10, "pigeonhole(things, holes)", "How many things the fullest hole has at least.", "pigeonhole(30, 7)", _counted(ct.pigeonhole), 2),
    _t(10, "derange(n)", "Orders in which nobody gets their own thing.", "derange(5)", _counted(ct.derange), 1),
    _t(10, "surjections(n, k)", "Functions from n members to k goals that miss no goal.", "surjections(5, 3)", _counted(ct.surjections), 2),
    _t(10, "stirling(n, k)", "Ways to split n different things into k groups.", "stirling(5, 2)", _counted(ct.stirling), 2),
    _t(10, "bell(n)", "Ways to split n different things into groups.", "bell(4)", _counted(ct.bell), 1),
    _t(10, "partitions(n, k)", "Ways to write n as a sum, or as a sum of k parts, in any order.", "partitions(5)", _counted(ct.partitions), 1, 2),
    _t(10, "catalan(n)", "Ways to write n pairs of brackets that match.", "catalan(4)", _counted(ct.catalan), 1),
    _t(10, "change(amount, coins)", "Ways to pay an amount with these coins.", "change(10, {1, 2, 5})", lambda amount, coins: Answer(*ct.change(_int(amount), _coins(coins))), 2),
    _t(10, "unroll(rule, start, last, extra)", "Numbers that are made from the ones before.", "unroll([1, 1], [0, 1], 10)", t_unroll, 3, 4),
    _t(10, "recur(rule, start, extra)", "A formula for numbers that are made from the ones before.", "recur([5, -6], [2, 5])", t_recur, 2, 3),
    _t(11, "degseq(network)", "How many lines each dot has, the largest number first.", "degseq({(a, b), (b, c), (c, d), (d, a), (a, c)})", _drawn(ne.degseq), 1),
    _t(11, "adjmatrix(network)", "The network as a matrix with a 1 for each line.", "adjmatrix({(a, b), (b, c), (c, d), (d, a), (a, c)})", _drawn(ne.adjmatrix, "grid"), 1),
    _t(11, "samenet(network, network)", "Whether two networks are the same with other names, and who is who.", "samenet({(a, b), (b, c)}, {(1, 2), (1, 3)})", t_samenet, 2),
    _t(11, "components(network)", "The parts that hang together.", "components({(a, b), (b, c), (d, e)})", _drawn(ne.components, "sets"), 1),
    _t(11, "bridges(network)", "The lines that cut something off if they fail.", "bridges({(a, b), (b, c), (c, a), (c, d)})", _drawn(ne.bridges, "lines"), 1),
    _t(11, "walks(network, start, end, steps)", "The number of ways with this many steps.", "walks({(a, b), (b, c), (c, d), (d, a), (a, c)}, a, c, 3)", _between(ne.walks), 4),
    _t(11, "hops(network, start, end)", "The way with the fewest steps, or how far away everything is.", "hops({(a, b), (b, c), (c, d), (d, a), (a, c)}, b, d)", t_hops, 2, 3),
    _t(11, "route(network, start, end)", "The shortest way if the lines have lengths.", "route({(a, b, 4), (a, c, 2), (b, c, 1), (b, d, 5), (c, d, 8)}, a, d)", _between(ne.route, "way"), 3),
    _t(11, "onestroke(network)", "A way that uses every line exactly once.", "onestroke({(a, b), (b, c), (c, d), (d, a), (a, c)})", _drawn(ne.onestroke, "way"), 1),
    _t(11, "roundtrip(network)", "The shortest round trip through all the dots.", "roundtrip({(a, b, 4), (a, c, 2), (b, c, 1), (b, d, 5), (c, d, 8)})", _drawn(ne.roundtrip, "way"), 1),
    _t(11, "spantree(network)", "The cheapest lines that connect everything.", "spantree({(a, b, 4), (a, c, 2), (b, c, 1), (b, d, 5), (c, d, 8)})", _drawn(ne.spantree, "lines"), 1),
    _t(11, "treecount(network)", "How many trees with all the dots are in it.", "treecount({(a, b), (b, c), (c, d), (d, a), (a, c)})", _drawn(ne.treecount), 1),
    _t(11, "twoteams(network)", "Two teams, so that every line goes from one to the other.", "twoteams({(a, b), (b, c), (c, d), (d, a)})", _drawn(ne.twoteams, "sets"), 1),
    _t(11, "matching(network)", "As many pairs as possible between two teams.", "matching({(1, a), (1, b), (2, a), (3, b), (3, c)})", _drawn(ne.matching, "lines"), 1),
    _t(11, "colors(network)", "The smallest number of colors, so that no line joins two equal ones.", "colors({(a, b), (b, c), (c, d), (d, a), (a, c)})", _drawn(ne.colors), 1),
    _t(11, "planar(network)", "Whether it can be drawn without crossings.", "planar({(a, b), (b, c), (c, d), (d, a), (a, c)})", _drawn(ne.planar), 1),
    _t(11, "maxflow(network, start, end)", "As much as possible through one-way lines with limits.", "maxflow({(s, a, 4), (s, b, 3), (a, b, 2), (a, t, 2), (b, t, 5)}, s, t)", t_maxflow, 3),
    _t(12, "xor(a, b)", "The binary digits of two numbers, compared one by one.", "xor(77, 42)", _whole(lk.xor), 2),
    _t(12, "affine(a, b)", "The alphabet after the rule a x + b, and the rule that goes back.", "affine(5, 8)", t_affine, 2),
    _t(12, "fermattest(n, a)", "Fermat's test: whether n could be a prime. Without a, it takes 2.", "fermattest(341, 3)", _whole(lk.fermat_test), 1, 2),
    _t(12, "millerrabin(n, a)", "The test of Miller and Rabin: whether n could be a prime. Without a, it takes 2.", "millerrabin(561, 2)", _whole(lk.miller_rabin), 1, 2),
    _t(12, "dlog(g, h, n)", "The smallest x for which g^x leaves the rest h, divided by n.", "dlog(3, 13, 17)", _whole(lk.discrete_log), 3),
    _t(12, "diffie(g, p, a, b)", "The key that two people agree on in public, with the secrets a and b (Diffie-Hellman).", "diffie(5, 23, 6, 15)", _whole(lk.diffie), 4),
    _t(12, "rsa(p, q, e)", "The number n = p q and the secret exponent d.", "rsa(61, 53, 17)", _whole(lk.rsa, "list"), 3),
    _t(12, "legendre(a, p)", "1 if a is a square modulo the prime p, -1 if it isn't.", "legendre(5, 11)", _whole(lk.legendre), 2),
    _t(12, "sqrtmod(a, n)", "Every x with a square that leaves the rest a, divided by n.", "sqrtmod(4, 15)", _whole(lk.square_roots), 2),
    _t(12, "squarerests(n)", "The rests that squares leave, divided by n.", "squarerests(13)", _whole(lk.square_rests), 1),
    _t(12, "fermatsplit(n)", "An odd number split as a difference of two squares.", "fermatsplit(8051)", _whole(lk.fermat_split, "list"), 1),
    _t(12, "rho(n, c)", "A factor of n, by Pollard's rho method with the rule x^2 + c. Without c, it takes 1.", "rho(8051)", _whole(lk.rho), 1, 2),
    _t(12, "curvepoints(a, b, p)", "The points of the curve y^2 = x^3 + a x + b modulo p.", "curvepoints(2, 3, 7)", _whole(lk.curve_points), 3),
    _t(12, "curveadd(a, b, p, point, point)", "Two points added on the curve y^2 = x^3 + a x + b modulo p.", "curveadd(2, 2, 17, (5, 1), (6, 3))", _on_curve(lk.curve_add, 2), 5),
    _t(12, "curvetimes(a, b, p, point, k)", "A point added to itself k times on the curve y^2 = x^3 + a x + b modulo p.", "curvetimes(2, 2, 17, (5, 1), 9)", _on_curve(lk.curve_times, 1), 5),
    _t(12, "fieldmul(a, b, m)", "Two rows of bits multiplied as polynomials, modulo a third one.", "fieldmul(87, 131, 283)", _whole(lk.field_times), 3),
    _t(12, "secret(p, point, ...)", "The secret behind shared pieces: the polynomial through them modulo p, at 0.", "secret(17, (1, 8), (3, 10))",
       lambda p, *points: Answer(*lk.shared_secret(_int(p), [_whole_point(v) for v in points])), 2, 12),
    _t(15, "precisely(expression, digits)", "The value of an expression with up to 50 digits.", "precisely(sqrt(2), 40)", lambda e, n=num(30): Answer(*rd.many_digits(_expr(e), _int(n))), 1, 2),
    _t(15, "sigfigs(number, digits)", "A number rounded to so many digits that count.", "sigfigs(0.0040371, 3)", lambda e, n: Answer(*rd.significant(_expr(e), _int(n))), 2),
    _t(15, "offby(value, true value)", "How far a value is from the true one: the absolute error, and all the others.", "offby(3.14, pi)", lambda a, b: Answer(*rd.off_by(_expr(a), _expr(b))), 2),
    _t(15, "relerror(value, true value)", "The error as a part of the true value.", "relerror(22/7, pi)", lambda a, b: Answer(*rd.relative_error(_expr(a), _expr(b))), 2),
    _t(15, "binary(number, places)", "A number in base 2, also with digits after the point.", "binary(0.1)", t_binary, 1, 2),
    _t(15, "frombinary(digits)", "The value of a number that's written in base 2.", "frombinary(101.011)", lambda t: Answer(*rd.from_binary(t)), 1),
    _t(15, "stored(number)", "The number that a computer keeps in 64 bits instead of yours.", "stored(0.1)", lambda v: Answer(*rd.stored(_value(v))), 1),
    _t(15, "spacing(number)", "How far it is from a number in a computer to the next one.", "spacing(1000)", lambda v: Answer(*rd.spacing(_value(v))), 1),
    _t(15, "fewdigits(calculation, digits, x = value)", "A calculation where every step is rounded to so many digits, next to the true value.", "fewdigits(sqrt(101) - 10, 4)", t_fewdigits, 2, 6),
    _t(15, "addup([numbers], digits)", "A long sum with few digits: in the given order, from small to large, and with a correction.", "addup([1000, 0.4, 0.4, 0.4], 4)", t_addup, 2),
    _t(15, "condition(expression, value)", "How many times larger a small relative error gets in a function.", "condition(sqrt(x), 4)", lambda e, at=None: Answer(*rd.condition(_expr(e), None if at is None else _expr(at))), 1, 2),
    _t(15, "horner(polynomial, value)", "The value of a polynomial with as few multiplications as possible.", "horner(2x^3 - 6x^2 + 2x - 1, 3)", lambda e, at: Answer(*rd.horner(_expr(e), _expr(at))), 2),
    _t(15, "orderof([errors], factor)", "The order of a method, from its errors while the step shrinks. The factor is 2 if you leave it out.", "orderof([0.1, 0.025, 0.00625])", t_orderof, 1, 2),
    _t(15, "tinysteps(expression, value, digits)", "A slope from two values with few digits, for smaller and smaller steps.", "tinysteps(x^2, 1, 6)", lambda e, at, n: Answer(*rd.tiny_steps(_expr(e), _expr(at), _int(n))), 3),
    _t(15, "signchanges(expression, from, to, parts)", "A table of values that shows where the zeros are.", "signchanges(x^3 - 4x + 1, -3, 3, 6)", _guessing(gu.sign_changes, 2), 3, 4),
    _t(15, "cuts(from, to, length)", "How often an interval has to be cut in half until it's short enough.", "cuts(1, 2, 0.001)", lambda *vs: Answer(*gu.cuts(*map(_expr, vs))), 3),
    _t(15, "falseposition(equation, from, to, times)", "A zero between two ends, with the line from end to end.", "falseposition(x^2 = 2, 1, 2)", _guessing(gu.false_position, 2), 3, 4),
    _t(15, "secant(equation, start, start, times)", "Newton's method without a derivative.", "secant(x^2 = 2, 1, 2)", _guessing(gu.secant, 2), 3, 4),
    _t(15, "safenewton(equation, from, to, times)", "Newton's method, with two ends that it can't leave.", "safenewton(x^3 - 2x + 2, -3, 0)", _guessing(gu.safe_newton, 2), 3, 4),
    _t(15, "fixedpoint(equation, start, times)", "Puts what comes out in again, until nothing changes.", "fixedpoint(x = cos(x), 1)", t_fixedpoint, 2, 3),
    _t(15, "settles(expression, place)", "Whether going round and round gets closer to a fixed point.", "settles(cos(x), 0.739)", lambda g, at: Answer(*gu.settles(_expr(g), _expr(at))), 2),
    _t(15, "speedup([numbers])", "Guesses the goal from numbers that get closer to it: Aitken's trick.", "speedup([1, 0.54, 0.858, 0.654])", lambda vs: Answer(*gu.speed_up(_numbers([vs]))), 1),
    _t(15, "pace([numbers], goal)", "How fast numbers get closer to their goal: the order.", "pace([1.5, 1.41667, 1.4142157], sqrt(2))", lambda vs, goal: Answer(*gu.pace(_numbers([vs]), _expr(goal))), 2),
    _t(15, "deflate(polynomial, zero)", "A polynomial without one of its zeros.", "deflate(x^3 - 6x^2 + 11x - 6, 1)", lambda e, z: Answer(*gu.deflate(_expr(e), _expr(z))), 2),
    _t(15, "newtonsystem((expressions), (start), times)", "Newton's method for several equations at once.", "newtonsystem((x^2 + y^2 - 4, x*y - 1), (2, 0.5))", lambda es, start, *n: Answer(*gu.newton_system([_as_zero(e) for e in _bundle(es)], _point(start), *map(_int, n))), 2, 3),
    _t(15, "jacobi(matrix, right side, times)", "A linear system, round by round, with the numbers of the round before.", "jacobi([[4, 1], [1, 3]], [9, 5])", _row_by_row(gu.jacobi), 2, 3),
    _t(15, "seidel(matrix, right side, times)", "A linear system, round by round, with each new number used at once.", "seidel([[4, 1], [1, 3]], [9, 5])", _row_by_row(gu.seidel), 2, 3),
    _t(15, "dominant(matrix)", "Whether the diagonal is strong enough for jacobi and seidel.", "dominant([[4, 1], [1, 3]])", lambda m: Answer(*gu.dominant(mx.check(m))), 1),
    _t(15, "between(point, point, place)", "The value on the straight line between two points.", "between([10, 50], [20, 80], 14)", lambda p, q, x: Answer(*be.between(p, q, x)), 3),
    _t(15, "turns(point, ...)", "Lagrange's way to a polynomial through points: each point gets its turn.", "turns([0, 1], [1, 3], [2, 2])", _on_points(be.turns), 2, 12),
    _t(15, "divided(point, ...)", "Newton's way: the table of divided differences.", "divided([0, 1], [1, 3], [2, 2])", _on_points(be.divided), 2, 12),
    _t(15, "neville(place, point, ...)", "The value of the polynomial through points at one place, step by step.", "neville(1.5, [0, 1], [1, 3], [2, 2])", lambda x, *ps: Answer(*be.neville(x, list(ps))), 3, 13),
    _t(15, "howoff(function, [places], place)", "How far the polynomial through some points of a curve is from the curve.", "howoff(sin(x), [0, 1, 2, 3], 1.5)", lambda e, xs, x: Answer(*be.how_off(_expr(e), _numbers([xs]), _expr(x))), 3),
    _t(15, "chebyshev(number, from, to)", "The best places for the points of a polynomial.", "chebyshev(5, -1, 1)", lambda n, a, b: Answer(*be.chebyshev(_int(n), _expr(a), _expr(b))), 3),
    _t(15, "howclose(function, from, to, points)", "Four curves through points of a function, and the largest error of each one.", "howclose(1/(1 + 25x^2), -1, 1, 11)", lambda e, a, b, n: Answer(*be.how_close(_expr(e), _expr(a), _expr(b), _int(n))), 4),
    _t(15, "hermite(point, slope, point, slope)", "The cubic through two points with two slopes.", "hermite([0, 0], 1, [1, 2], 0)", lambda *vs: Answer(*be.hermite(*vs)), 4),
    _t(15, "spline(point, ...)", "The natural cubic spline, piece by piece.", "spline([0, 0], [1, 2], [2, 1], [3, 3])", _on_points(be.spline), 2, 12),
    _t(15, "clamped(slope, slope, point, ...)", "A cubic spline with given slopes at its ends.", "clamped(0, 0, [0, 0], [1, 2], [2, 1])", lambda a, b, *ps: Answer(*be.spline(list(ps), a, b)), 4, 14),
    _t(15, "splineat(place, point, ...)", "The height of the natural spline at one place.", "splineat(1.5, [0, 0], [1, 2], [2, 1], [3, 3])", lambda x, *ps: Answer(*be.spline_at(x, list(ps))), 3, 13),
    _t(15, "bezier(point, ...)", "The formulas of a Bézier curve.", "bezier([0, 0], [1, 2], [3, 0])", _on_points(be.bezier), 2, 6),
    _t(15, "bezierat(t, point, ...)", "One point of a Bézier curve, line after line, and how to cut the curve there.", "bezierat(1/2, [0, 0], [1, 2], [3, 0])", lambda t, *ps: Answer(*be.bezier_at(t, list(ps))), 3, 7),
    _t(15, "leaveout(point, ...)", "Which degree guesses best what it hasn't seen.", "leaveout([0, 1], [1, 2.8], [2, 5.1], [3, 7.2], [4, 8.9])", _on_points(be.leave_out), 4, 12),
    _t(15, "bothsides(function, place, step)", "The slope from one step ahead, from one step back, and from both sides.", "bothsides(sin(x), 1, 0.1)", _at_a_step(es.both_sides), 3),
    _t(15, "bendat(function, place, step)", "The second derivative from three values.", "bendat(sin(x), 1, 0.1)", _at_a_step(es.bend_at), 3),
    _t(15, "stencil([places], order)", "How much each neighbor counts in a formula for a derivative.", "stencil([-1, 0, 1], 2)", lambda ps, k: Answer(*es.stencil(_numbers([ps]), _int(k))), 2),
    _t(15, "tableslope(point, ...)", "The slope at each point of a table.", "tableslope([0, 1], [1, 3], [2, 4], [4, 5])", _on_points(es.table_slope), 3, 12),
    _t(15, "beststep(noise, third derivative)", "The best step for a slope if the values are a little wrong.", "beststep(0.001, 1)", lambda a, b: Answer(*es.best_step(_expr(a), _expr(b))), 2),
    _t(15, "richardson([values], order)", "Values for a step, half of it and so on, mixed so that the errors cancel.", "richardson([0.75, 0.6875], 2)", lambda vs, p: Answer(*es.richardson(_numbers([vs]), _int(p))), 2),
    _t(15, "tablearea(point, ...)", "The area under a table of values, also if the steps aren't even.", "tablearea([0, 1], [1, 3], [2, 4], [4, 5])", _on_points(es.table_area), 2, 12),
    _t(15, "middles(expression, from, to, pieces)", "The area from flat strips that are as high as the curve in their middle.", "middles(e^(-x^2), 0, 1, 4)", _pieces(es.middles), 4),
    _t(15, "romberg(expression, from, to, rounds)", "Trapezoids with more and more pieces, and mixes in which the errors cancel.", "romberg(e^(-x^2), 0, 1, 3)", _pieces(es.romberg), 4),
    _t(15, "gausspoints(number)", "Gauss's places and weights for an area from -1 to 1.", "gausspoints(3)", lambda n: Answer(*es.gauss_points(_int(n))), 1),
    _t(15, "gaussarea(expression, from, to, places)", "The area from a few heights at Gauss's places.", "gaussarea(e^(-x^2), 0, 1, 3)", _pieces(es.gauss_area), 4),
    _t(15, "adaptive(expression, from, to, error)", "The area with short pieces only where the curve is difficult.", "adaptive(sqrt(x), 0, 1, 0.0001)", lambda e, a, b, r: Answer(*es.adaptive(_expr(e), _expr(a), _expr(b), _expr(r))), 4),
    _t(15, "exactfor([places], [weights], from, to)", "The largest degree for which a rule for areas is always right.", "exactfor([0, 1, 2], [1/3, 4/3, 1/3], 0, 2)", lambda ps, ws, a, b: Answer(*es.exact_for(_numbers([ps]), _numbers([ws]), _expr(a), _expr(b))), 4),
    _t(15, "arearace(expression, from, to, heights)", "Four rules for an area with the same number of heights, and the error of each one.", "arearace(e^x, 0, 1, 5)", _pieces(es.race), 4),
    _t(15, "darts(expression, range, ..., number)", "An integral over a box in up to six dimensions, from random points.", "darts(x*y, (x, 0, 1), (y, 0, 2), 1000)", lambda e, *more: Answer(*es.darts(_expr(e), _spans(more[:-1]), _int(more[-1], "a whole number of darts"))), 3, 8),
    _t(15, "heun(equation, start, end, steps)", "Steps along the mean of the slope here and the slope ahead.", "heun(y' = x + y, y(0) = 1, 1, 4)", _in_steps(mo.heun), 4),
    _t(15, "midstep(equation, start, end, steps)", "Steps along the slope in their middle.", "midstep(y' = x + y, y(0) = 1, 1, 4)", _in_steps(mo.midstep), 4),
    _t(15, "rungekutta(equation, start, end, steps)", "Steps with four looks at the slope, with a table of all looks.", "rungekutta(y' = x + y, y(0) = 1, 1, 4)", _in_steps(mo.runge_kutta), 4),
    _t(15, "backward(equation, start, end, steps)", "Euler's steps with the slope at their end, for stiff equations.", "backward(y' = -10y, y(0) = 1, 1, 4)", _in_steps(mo.backward), 4),
    _t(15, "steprace(equation, start, end, looks)", "Four ways to make steps, with the same number of looks at the slope.", "steprace(y' = x + y, y(0) = 1, 1, 8)", _in_steps(mo.step_race), 4),
    _t(15, "stepfit(equation, start, end, error)", "Steps that are short only where the slope changes quickly.", "stepfit(y' = x + y, y(0) = 1, 1, 0.01)", lambda q, s, b, r: Answer(*mo.step_fit(q, s, b, from_tree(r))), 4),
    _t(15, "onestep(step * number)", "By what each method multiplies y in one step of y' = k*y.", "onestep(-2.5)", lambda z: Answer(*mo.one_step(_expr(z))), 1),
    _t(15, "simulate([rules], (letter, start), ..., time, steps)", "Several letters that change together. Each one has a rule for how fast it changes.", "simulate([v, -x], (x, 1), (v, 0), 10, 100)", _with_starts(mo.simulate, 2), 4, 7),
    _t(15, "tinypush([rules], (letter, start), ..., push, time, steps)", "The same motion twice, with a tiny difference at the start.", "tinypush([v, -sin(x)], (x, 1), (v, 0), 0.001, 10, 100)", _with_starts(mo.tiny_push, 3), 5, 8),
    _t(15, "leapfrog(push, (letter, place, speed), time, steps)", "Place and speed of a thing that's pushed, without losing energy.", "leapfrog(-x, (x, 1, 0), 10, 100)", _pushed(mo.leapfrog), 4),
    _t(15, "energyrace(push, (letter, place, speed), time, steps)", "Four ways to simulate the same motion, and what they do to the energy.", "energyrace(-x, (x, 1, 0), 10, 100)", _pushed(mo.energy_race), 4),
    _t(15, "orbit([x, y], [speeds], pull, time, steps)", "The way of a planet around a sun in the middle.", "orbit([1, 0], [0, 1.2], 1, 10, 200)", lambda p, v, m, b, n: Answer(*mo.orbit(mx.vector(p), mx.vector(v), _expr(m), _expr(b), _int(n))), 5),
    _t(15, "pendulum(angle, length)", "How long a pendulum takes for one swing, also from a large angle.", "pendulum(pi/3, 1)", lambda a, b: Answer(*mo.pendulum(_expr(a), _expr(b))), 2),
    _t(15, "epidemic(meetings, healing, ill, days)", "Healthy, ill and recovered people, day by day.", "epidemic(0.4, 0.1, 0.001, 100)", lambda a, b, c, d: Answer(*mo.epidemic(_expr(a), _expr(b), _expr(c), _int(d))), 4),
    _t(15, "heatrod([temperatures], share, steps)", "Heat creeps along a rod whose ends stay as they are.", "heatrod([100, 0, 0, 0, 20], 1/4, 10)", lambda ts, r, n: Answer(*mo.heat_rod(_numbers([ts]), _expr(r), _int(n))), 3),
)
BY_NAME = {t.name: t for t in TOOLS}
NAMES = frozenset(BY_NAME)
#: The tools that take more than one value: a comma in them divides two values, also in ``gcd(12,180)``.
LISTS = frozenset(t.name for t in TOOLS if t.most > 1)

#: The tools that read an equation with ``y'`` in it.
EQUATIONS = ("dsolve", "issolution", "euler", "rests", "heun", "midstep", "rungekutta", "backward", "steprace", "stepfit")


#: The tools that read a statement, with letters that are true or false or with a letter to try numbers for.
LOGIC_TOOLS = ("truth", "equiv", "negate", "follows", "satisfy", "dnf", "cnf", "minimize", "forall", "exists", "relate", "optable", "isgroup",
               "members", "makes", "issubgroup", "subgroups", "cosets", "conjugates", "center", "commutes", "isnormal", "quotient", "whichgroup", "keepsrule", "kernel", "automorphisms",
               "orbits", "groupsize", "stabilizer", "patterns", "inventory", "cycleindex", "commutator", "farthest", "fewestmoves", "rubik",
               "ring", "zerodivisors", "idempotents", "gaussdivide", "gaussgcd", "gaussfactor", "twosquares", "polymod", "zerosmod", "dividemod", "gcdmod", "factormod",
               "irreducible", "irreducibles", "restring", "restinverse", "finitefield", "powertable", "restpower", "minpoly", "hamming", "code", "cycliccode", "checkbits", "repairbits", "reedsolomon", "rsrepair",
               "minimal", "rulerandcompass", "cardano", "splittypes", "galois", "solvable")

#: The tools that know the turns of Rubik's cube, where R' is the way back from R.
CUBE_TOOLS = ("orbits", "groupsize", "stabilizer", "patterns", "farthest", "fewestmoves", "rubik")


def _call(t) -> Answer:
    tool = BY_NAME[t[1]]
    count = len(t) - 2
    if not tool.least <= count <= tool.most:
        raise MathSyntaxError(f"{tool.name} got {count} value{'' if count == 1 else 's'}.", hint=f"Write {tool.call}, for example {tool.example}.")
    if tool.name not in EQUATIONS and tool.name not in CUBE_TOOLS and dq.has_marks(t):
        raise MathSyntaxError(f"{tool.name} can't read a derivative such as y'.", hint="For the derivative of a function, write diff(x^3).")
    if tool.name in ("domain", "asymptotes", *LOGIC_TOOLS, *EQUATIONS, "column", "bysteps", "shorten", "compare", "tofraction", "walk", "gather", "signs", "opposite", "howfar", "percentof", "hundred", "afterpercent", "interest", "frombinary", "fewdigits"):
        out = tool.run(*t[2:])
    elif tool.name in ("terms", "sum", "product") and t[3][0] == "sym" and _tool_with(t[2], t[3]):
        out = _one_by_one(tool.name, *t[2:])
    else:
        out = tool.run(*(_as_expr(value_of(x)) for x in t[2:]))
    return out if isinstance(out, Answer) else Answer(out)


def _tool_with(t, letter, inside: bool = False) -> bool:
    """Whether a tool in the tree works on ``letter``, as in ``comb(5, k)``. It needs a number there."""
    inside = inside or t[0] == "call" and t[1] in BY_NAME
    return t == letter and inside or any(_tool_with(x, letter, inside) for x in t if isinstance(x, tuple))


def _put(t, letter, value):
    return value if t == letter else tuple(_put(x, letter, value) if isinstance(x, tuple) else x for x in t)


def _one_by_one(name: str, e, letter, a, b):
    """The terms of a rule with a tool in it, each worked out with its number."""
    a, b = _int(value_of(a)), _int(value_of(b))
    if b < a and name == "terms":
        raise MathDomainError("The last number must not be below the first.")
    if b - a >= se.MAX_SHOWN:
        raise MathLimitError(f"At most {se.MAX_SHOWN} terms with a tool in them can be worked out.")
    found = [_expr(value_of(_put(e, letter, tree_of(num(k))))) for k in range(a, b + 1)]
    return found if name == "terms" else simplify(add(*found) if name == "sum" else mul(*found))


def _constants(t) -> set[str]:
    """The names of the constants in a tree, apart from what is inside a tool."""
    if t[0] == "const":
        return {t[1]}
    if t[0] == "call" and t[1] in BY_NAME:
        return set()
    return set().union(*(_constants(x) for x in t if isinstance(x, tuple)))


def _compare(rel: Rel) -> bool:
    """Whether a statement about plain numbers is true."""
    if rel.op in ("=", "!="):
        return same_value(rel.left, rel.right) == (rel.op == "=")
    gap = 0 if same_value(rel.left, rel.right) else evalf(sub(rel.left, rel.right))
    return gap < 0 if rel.op == "<" else gap > 0 if rel.op == ">" else gap <= 0 if rel.op == "<=" else gap >= 0


MAX_PARTS = 4000


class _Functions:
    """The functions a line defines, such as f(x) = 2x + 1, and their use in the rest of it."""

    def __init__(self) -> None:
        self.known: dict[str, tuple] = {}   # name: letter, tree
        self.parts = 0

    @property
    def names(self) -> frozenset[str]:
        return NAMES | set(self.known) | {n + more for n in self.known for more in ("inverse", "prime", "primeprime", "primeprimeprime")}

    def read(self, text: str):
        for name in sorted(set("fghFGH") - set(self.known)):
            if re.search(rf"(?<![A-Za-z]){name} ?\(", text) and self.known:
                raise MathDomainError(f"Nothing says what {name} does.", hint=f"Define it first, such as {name}(x) = x + 1.")
        text = SLOPE.sub(lambda m: m[1] + "prime" * len(m[2]), plain_input(text, lists=LISTS))
        return parse(BACK.sub(r"\1inverse", text), self.names, lists=LISTS)

    def define(self, name: str, letter: str, body: str) -> None:
        self.known[name] = (letter, ("word", "undefined"))
        t = self.read(body)
        if self._uses(t, name):
            raise MathDomainError(f"{name} can't be defined by itself.")
        self.known[name] = (letter, self.put_in(t))

    def _uses(self, t, name: str) -> bool:
        return t[0] == "call" and re.sub("inverse|prime", "", t[1]) == name or any(self._uses(x, name) for x in t if isinstance(x, tuple))

    def put_in(self, t):
        """The tree with every f(...) replaced by what f does."""
        self.parts += 1
        if self.parts > MAX_PARTS:
            raise MathLimitError("With the functions put in, that is too long.")
        name = t[1] if t[0] == "call" else ""
        plain = re.sub("inverse|prime", "", name)
        if plain not in self.known:
            return tuple(self.put_in(x) if isinstance(x, tuple) else x for x in t)
        if len(t) != 3:
            raise MathSyntaxError("A function takes one value here, such as f(3).")
        letter, body = self.known[plain]
        if name.endswith("prime"):
            slope = _number(body)
            for _ in range(name.count("prime")):
                slope = simplify(ca.diff(slope, letter))
            body = tree_of(slope)
        elif len(name) > 1:
            found = t_inverse(_number(body)).value
            if not isinstance(found, Expr):
                raise MathDomainError(f"{name[0]} has no inverse function: it takes different numbers to the same place.", hint="Two numbers that go to the same place have no single way back.")
            place = _number(self.put_in(t[2]))
            back = simplify(subs(found, {letter: place}))
            if not letters(place) and not same_value(subs(_number(body), {letter: back}), place):
                raise MathDomainError(f"{name[0]} never gives {to_text(tree_of(place))}, so there is no way back from it.")
            body = tree_of(found)
        return self._replace(body, letter, self.put_in(t[2]))

    def _replace(self, t, letter: str, value):
        self.parts += 1
        if self.parts > MAX_PARTS:
            raise MathLimitError("With the functions put in, that is too long.")
        if t == ("sym", letter):
            return value
        return tuple(self._replace(x, letter, value) if isinstance(x, tuple) else x for x in t)


def _pieces_of(text: str) -> list[str]:
    """``text`` at the commas and semicolons that are outside every bracket."""
    out, depth = [""], 0
    for ch in text:
        depth += (ch in "([{") - (ch in ")]}")
        if ch in ",;" and depth == 0:
            out.append("")
        else:
            out[-1] += ch
    return out


def _with_functions(text: str) -> Result | None:
    """A line such as ``f(x) = 2x + 1, f(3)``. None when it defines no function."""
    if len(text) > MAX_MATH or not DEFINES.match(text):
        return None
    fs, pieces, typed = _Functions(), _pieces_of(plain_input(text, lists=LISTS)), []
    while pieces and (m := DEFINES.match(pieces[0])) and m[1] not in fs.known:
        fs.define(*m.groups())
        typed.append(("rel", "=", ("call", m[1], ("sym", m[2])), fs.known[m[1]][1]))
        pieces.pop(0)
    if not pieces:
        name, letter = typed[-1][2][1], typed[-1][2][2][1]
        a = _work(typed[-1][3])
        return Result(("seq", *typed) if len(typed) > 1 else typed[0], a.value, a.steps, a.note or f"Say what you want to know about it: {name}(3), {name}({letter}) = 5, or domain({name}({letter})).", a.table)
    asked = fs.read(",".join(pieces))
    t = fs.put_in(asked)
    a = _work(t)
    steps = [("Put in what the function does.", t), *a.steps] if t != asked and t[0] != "word" and not (t[0] == "call" and t[1] in BY_NAME) else a.steps
    return Result(("seq", *typed, asked), a.value, steps, a.note, a.table)


#: Lines as people say them: ``15% of 80``, ``3/4 of 60`` and ``12 : 18``.
_SAID = ((re.compile(r"\s*([\d.]+(?: +\d+/\d+)?) *% +of +([\d.]+)\s*"), "percentof({}, {})"), (re.compile(r"\s*((?:\d+ +)?\d+/\d+) +of +([\d.]+)\s*"), "partof({}, {})"))
_COLONS = re.compile(r"[\d\s.:/]+")


def _as_said(text: str) -> str:
    """A line as people say it, written with a tool."""
    for shape, tool in _SAID:
        if found := shape.fullmatch(text):
            return tool.format(*found.groups())
    if ":" in text and _COLONS.fullmatch(text):
        return f"ratio({', '.join(text.split(':'))})"
    return re.sub(r"% +of +", "%*", text)


def run(text: str) -> Result:
    """Work out one line: a tool, an equation to solve, or an expression to simplify. A line can define functions first: ``f(x) = 2x + 1, f(3)``."""
    if isinstance(text, str):
        text = _as_said(text)
        if found := _with_functions(text):
            return found
    t = parse(text, NAMES, lists=LISTS)
    _TRIES[0] = 0
    a = _work(t)
    return Result(t, a.value, a.steps, a.note, a.table)


def _work(t) -> Answer:
    """What a tree comes to."""
    kind = t[0]
    if kind == "call" and t[1] in BY_NAME:
        a = _call(t)
    elif dq.has_marks(t):
        a = t_dsolve(*(t[1:] if kind == "seq" else (t,)))
    elif kind != "seq" and _is_compound(t) and (kind != "rel" or " " in t[1]):
        a = _compound(t, None)
    elif kind == "seq" and all(x[0] == "rel" for x in t[1:]):
        a = t_solve(*(value_of(x) for x in t[1:]))
    elif kind == "seq":
        raise MathSyntaxError("Type one thing at a time.", hint="For a list, use brackets: [1, 2, 3].")
    elif kind == "rel":
        rel = value_of(t)
        if letters(rel.left) or letters(rel.right):
            a = t_solve(rel)
        else:
            a = Answer(_compare(rel))
    elif kind in _LOGIC:
        a = Answer(*lo.table_of(t))
    elif kind == "pm":
        a = Answer([simplify(_number(("add", t[1], ("neg", t[2])))), simplify(_number(("add", t[1], t[2])))])
    else:
        v = value_of(t)
        if isinstance(v, Expr) and has(v, "#inf") and v.key not in ("#inf", al.NEG_INF.key) or "inf" in _constants(t) and isinstance(v, Expr) and is_num(v):
            raise MathDomainError("Infinity is not a number you can calculate with.", hint="Use it in limit, integrate or sum.")
        a = t_simplify(v)
        a = a if isinstance(a, Answer) else Answer(a)
        a = a if a.steps else _by_hand(t, a)
    return a


__all__ = ["Answer", "NAMES", "Rel", "Result", "SetOf", "TOOLS", "TOPICS", "Tool", "run"]
