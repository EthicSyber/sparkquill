"""Derivatives with the steps somebody would take by hand, rule by rule, and slopes of curves that aren't functions.

Mirrors ``web/assets/js/core/math/derivatives.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a
table. The value always comes from ``calculus.diff``; the steps only tell the way.
"""
from __future__ import annotations

from ..errors import MathDomainError, MathLimitError, MathUnsolvedError
from .algebra import as_fraction, equation, pick_letter, simplify, split_logs
from .calculus import diff
from .expr import (E, MINUS, ONE, ZERO, Expr, add, content, div, expand, fn, has, is_int, is_num, is_zero, letters, mul, neg, num, power, same_value,
                   split_coef, sub, subs, sym, terms_of, tree_of)
from .syntax import to_text

MAX_STEPS = 40
SLOPE = "y'"
NAMES = "uvpqrsmnkjgwcd"  # for the parts of a function, two for each level


def _say(e: Expr) -> str:
    return to_text(tree_of(e))


def _d(e: Expr, x: str) -> Expr:
    return simplify(diff(e, x))


def _times(*trees):
    """A product as it stands, without the factors that are 1."""
    left = [t for t in trees if t != ("num", "1")]
    return ("num", "1") if not left else left[0] if len(left) == 1 else ("mul", *left)


def _power_tree(e: Expr):
    """A sum of powers written with exponents only: ``x^(1/2) + 3x^(-2)``."""
    out = []
    for t in terms_of(e):
        c, rest = split_coef(t)
        size = num(abs(c))
        base, p = rest.args if rest.kind == "^" else (rest, ONE)
        body = tree_of(size) if rest.key == "1" else _times(tree_of(size), tree_of(base) if p.key == "1" else ("pow", tree_of(base), tree_of(p)))
        out.append(("neg", body) if c < 0 else body)
    return out[0] if len(out) == 1 else ("add", *out)


def _is_power(e: Expr, x: str) -> bool:
    """A number, or a number times a power of ``x``."""
    rest = split_coef(e)[1]
    if not has(rest, x):
        return True
    fs = [f for f in (rest.args if rest.kind == "*" else (rest,)) if has(f, x)]
    return len(fs) == 1 and (fs[0].kind == "s" or fs[0].kind == "^" and fs[0].args[0].kind == "s" and is_num(fs[0].args[1]))


def _has_easy_exponents(e: Expr, x: str) -> bool:
    return all(not (f.kind == "^" and f.args[0].key == sym(x).key) or is_int(f.args[1]) and f.args[1].args[0] > 0
               for t in terms_of(e) for f in (t.args if t.kind == "*" else (t,)))


def _powers(e: Expr, x: str) -> list:
    """The steps for terms that are all powers."""
    out = _d(e, x)
    if not has(e, x):
        return [(f"{_say(e)} doesn't change, so its derivative is 0.", tree_of(ZERO))]
    if e.kind != "+" and (e.kind == "s" or not has(out, x) and split_coef(e)[1].kind == "s"):
        return [(f"{_say(e)} has the same slope everywhere.", tree_of(out))]
    first = [] if _has_easy_exponents(e, x) else [("Write it with exponents.", _power_tree(e))]
    words = "The exponent comes to the front, and then it gets 1 smaller."
    return [*first, (f"Go term by term. {words}" if e.kind == "+" else words, tree_of(out))]


def _outer(e: Expr, u: Expr, x: str) -> tuple[Expr, Expr] | None:
    """The outer function with ``u`` for what is inside, and the inside."""
    if e.kind == "f" and len(e.args) == 1:
        return fn(e.name, u), e.args[0]
    if e.kind == "f" and e.name == "log":
        return fn("log", u, e.args[1]), e.args[0]
    if e.kind == "^":
        base, p = e.args
        return (power(base, u), p) if not has(base, x) else (power(u, p), base)
    return None


def _part(name: str, e: Expr, x: str, names: str) -> tuple[list, tuple]:
    """The steps for one part, and the line with its derivative."""
    out = _d(e, x)
    steps = _explain(e, x, names)
    return (steps[:-1] if len(steps) > 1 else []), (f"{name} = {_say(e)}, so {name}' = {_say(out)}.", None)


def _explain(e: Expr, x: str, names: str) -> list:
    """The steps for the derivative of ``e``. The last one has the result, perhaps not in its shortest form."""
    if all(_is_power(t, x) for t in terms_of(e)):
        return _powers(e, x)
    if e.kind == "+":
        return _sum(e, x, names)
    c, rest = _front(e, x)
    if c.key != "1":
        inner = _explain(rest, x, names)
        return [*inner, (f"The factor {_say(c)} in front stays.", _times(tree_of(c), tree_of(_d(rest, x))))]
    top, low = as_fraction(rest)
    if has(low, x) and has(top, x):
        return _quotient(top, low, x, names)
    if rest.kind == "*":
        fs = _in_order(rest)
        return _product(fs[0], mul(*fs[1:]), x, names)
    return _chain(rest, x, names)


def _in_order(e: Expr) -> list[Expr]:
    """The factors as they are written: powers first, then functions."""
    return sorted(e.args, key=lambda f: (f.kind == "f", f.kind == "^" and bool(letters(f.args[1])), len(f.key), f.key))


def _front(e: Expr, x: str) -> tuple[Expr, Expr]:
    """The factor without ``x``, and the rest."""
    fs = e.args if e.kind == "*" else (e,)
    return mul(*(f for f in fs if not has(f, x))), mul(*(f for f in fs if has(f, x)))


def _sum(e: Expr, x: str, names: str) -> list:
    steps, plain = [], [t for t in terms_of(e) if _is_power(t, x)]
    if plain:
        easy = add(*plain)
        steps.append((f"Go term by term. {_say(easy)} becomes {_say(_d(easy, x))}.", None))
    for t in terms_of(e):
        if not _is_power(t, x):
            steps += _explain(t, x, names)
    return [*steps, ("Put the terms together.", tree_of(add(*(_d(t, x) for t in terms_of(e)))))]


def _product(u: Expr, v: Expr, x: str, names: str) -> list:
    a, b, more = names[0], names[1], names[2:]
    (before, one), (between, two) = _part(a, u, x, more), _part(b, v, x, more)
    du, dv = _d(u, x), _d(v, x)
    return [(f"This is a product {a}*{b}. Product rule: {a}'*{b} + {a}*{b}'.", None), *before, one, *between, two,
            ("Put them into the rule.", ("add", _times(tree_of(du), tree_of(v)), _times(tree_of(u), tree_of(dv))))]


def _quotient(u: Expr, v: Expr, x: str, names: str) -> list:
    a, b, more = names[0], names[1], names[2:]
    (before, one), (between, two) = _part(a, u, x, more), _part(b, v, x, more)
    du, dv = _d(u, x), _d(v, x)
    top = ("add", _times(tree_of(du), tree_of(v)), ("neg", _times(tree_of(u), tree_of(dv))))
    return [(f"This is a fraction {a}/{b}. Quotient rule: ({a}'*{b} - {a}*{b}')/{b}^2.", None), *before, one, *between, two,
            ("Put them into the rule.", ("div", top, ("pow", tree_of(v), ("num", "2"))))]


def _chain(e: Expr, x: str, names: str) -> list:
    if e.kind == "^" and has(e.args[0], x) and has(e.args[1], x):
        return _both(e, x)
    name = names[0]
    found = _outer(e, sym(name), x)
    if found is None:
        return [("The rule for this function gives:", tree_of(_d(e, x)))]
    outer, inside = found
    d_outer = simplify(diff(outer, name))
    if inside.key == sym(x).key:
        return [(_known(e, x), tree_of(_d(e, x)))]
    before, one = _part(name, inside, x, names[2:])
    after = subs(d_outer, {name: inside})
    return [(f"This is a function inside a function: {_say(outer)} with {name} = {_say(inside)}.", None), *before, one,
            (f"The derivative of {_say(outer)} is {_say(d_outer)}. Chain rule: multiply it by {name}'.", _times(tree_of(after), tree_of(_d(inside, x))))]


def _known(e: Expr, x: str) -> str:
    out = _say(_d(e, x))
    if e.kind == "^" and e.args[0].key == E.key:
        return f"{_say(e)} is its own derivative."
    return f"The derivative of {_say(e)} is {out}."


def _both(e: Expr, x: str) -> list:
    """The letter is in the base and in the exponent."""
    log = mul(e.args[1], fn("ln", e.args[0]))
    return [(f"{x} is in the base and in the exponent, so take the logarithm of both sides: ln(y) = {_say(log)}.", None),
            (f"The derivative of the left side is y'/y, and the one of the right side is {_say(_d(log, x))}.", None),
            ("Multiply by y.", _times(tree_of(e), tree_of(_d(log, x))))]


def _finish(steps: list, out: Expr) -> list:
    """Ends the steps with the value, if they don't already."""
    if steps and steps[-1][1] is not None and to_text(steps[-1][1]) == _say(out):
        return steps
    return [*steps, ("Tidy up.", tree_of(out))]


def _levels(e: Expr) -> int:
    """How many functions, powers and products are inside each other at most."""
    return max((_levels(a) for a in e.args), default=0) + (len(e.args) - 1 if e.kind == "*" else 1) if e.kind in ("+", "*", "^", "f") else 0


def derivative(e: Expr, x: str, times: int = 1) -> tuple:
    """The derivative, or the derivative of the derivative and so on, with every step."""
    if not 1 <= times <= 20:
        raise MathLimitError("From 1 to 20 derivatives can be taken at once.")
    if times == 1:
        out = _d(e, x)
        names = "".join(n for n in NAMES if not has(e, n))
        steps = [] if 2 * _levels(e) > len(names) else _finish(_explain(e, x, names), out)
        return out, steps if len(steps) <= MAX_STEPS else [], "", None
    steps = []
    for k in range(times):
        e = _d(e, x)
        steps.append((f"Derivative number {k + 1}:", tree_of(e)))
    return e, steps, "", None


# --- through the logarithm ----------------------------------------------------

def through_the_log(e: Expr) -> tuple:
    """The derivative of a product, a quotient or a power by way of ``ln y``."""
    x = pick_letter(e)
    if e.kind not in ("*", "^") or not has(e, x):
        raise MathUnsolvedError("This works for a product, a quotient or a power.", hint="An example: logdiff(x^x).")
    log, how = split_logs(fn("ln", e))
    side = _d(log, x)
    out = _d(e, x)
    y = sym("y")
    steps = [("Take the logarithm of both sides.", equation(fn("ln", y), fn("ln", e))), *((words, ("rel", "=", tree_of(fn("ln", y)), t)) for words, t in how),
             ("Take the derivative of both sides. On the left, the chain rule gives y'/y.", ("rel", "=", ("div", ("sym", SLOPE), ("sym", "y")), tree_of(side))),
             ("Multiply by y.", _times(tree_of(e), tree_of(side)))]
    return out, _finish(steps, out), "", None


# --- curves that aren't functions ---------------------------------------------

def _slopes(left: Expr, right: Expr) -> tuple[Expr, Expr]:
    """``left = right`` as ``f = 0``: the derivatives of f with respect to x and to y."""
    f = sub(left, right)
    if not has(f, "x") or not has(f, "y"):
        raise MathUnsolvedError("This needs an equation with x and y.", hint="An example: implicit(x^2 + y^2 = 25).")
    dx, dy = _d(f, "x"), _d(f, "y")
    if is_zero(dy):
        raise MathDomainError("This equation has no y left, so there is no slope to find.")
    return dx, dy


def _side_tree(e: Expr):
    """The derivative of one side with respect to x, with y' where y has changed."""
    dx, dy = _d(e, "x"), _d(e, "y")
    parts = []
    if not is_zero(dx):
        parts.append(tree_of(dx))
    if not is_zero(dy):
        parts.append(_times(tree_of(dy), ("sym", SLOPE)))
    flat = [t for p in parts for t in (p[1:] if p[0] == "add" else (p,))]
    return ("num", "0") if not flat else flat[0] if len(flat) == 1 else ("add", *flat)


def implicit(left: Expr, right: Expr, at: tuple[Expr, Expr] | None = None) -> tuple:
    """The slope of a curve given by an equation with x and y, everywhere or at one of its points."""
    dx, dy = _slopes(left, right)
    shared = num(1 / content(expand(add(dx, mul(dy, sym(SLOPE))))))
    out = simplify(neg(div(expand(mul(dx, shared)), expand(mul(dy, shared)))))
    steps = [("Take the derivative of both sides. y depends on x, so the chain rule gives a factor y' for every y.", ("rel", "=", _side_tree(left), _side_tree(right))),
             ("Solve for y'.", ("rel", "=", ("sym", SLOPE), tree_of(out)))]
    if at is None:
        return out, steps, "This is the slope y' at a point (x, y) of the curve.", None
    m = _slope_at(left, right, at)
    spot = f"({_say(at[0])}, {_say(at[1])})"
    if m is None:
        raise MathDomainError(f"The curve goes straight up at {spot}, so there is no slope.")
    return m, [*steps, (f"Put in the point {spot}.", tree_of(m))], "", None


def _slope_at(left: Expr, right: Expr, at: tuple[Expr, Expr]) -> Expr | None:
    """The slope at a point, or None if the curve goes straight up there."""
    here = {"x": at[0], "y": at[1]}
    spot = f"({_say(at[0])}, {_say(at[1])})"
    if letters(add(*at)):
        raise MathDomainError("The point needs two numbers.")
    dx, dy = _slopes(left, right)
    if not same_value(subs(left, here), subs(right, here)):
        raise MathDomainError(f"The point {spot} isn't on this curve.")
    a, b = simplify(subs(dx, here)), simplify(subs(dy, here))
    if is_zero(b):
        if is_zero(a):
            raise MathDomainError(f"The curve has no single direction at {spot}. It may cross itself or have a tip there.")
        return None
    return simplify(neg(div(a, b)))


def curve_line(left: Expr, right: Expr, at: tuple[Expr, Expr], across: bool = False) -> tuple:
    """The tangent, or with ``across`` the normal, at a point of a curve with x and y: its two sides, and the steps."""
    m = _slope_at(left, right, at)
    spot = f"({_say(at[0])}, {_say(at[1])})"
    first = ("The tangent goes straight up there.", None) if m is None else (f"The slope at {spot} is {_say(m)}.", None)
    return _through(m, at, across, [first])


def graph_line(e: Expr, at: Expr, across: bool = False) -> tuple:
    """The tangent or the normal of ``y = e`` at one place."""
    x = pick_letter(e)
    m, y = simplify(subs(diff(e, x), {x: at})), simplify(subs(e, {x: at}))
    return _through(m, (at, y), across, [(f"The slope there is {m}.", None), (f"The point is ({at}, {y}).", None)], x)


def _through(m: Expr | None, at: tuple[Expr, Expr], across: bool, steps: list, letter: str = "x") -> tuple:
    if across:
        steps = [*steps, ("The normal is perpendicular to the tangent, so turn the slope upside down and change its sign.", None)]
        m = ZERO if m is None else None if is_zero(m) else simplify(div(MINUS, m))
    if m is None:
        return (sym(letter), at[0]), steps
    return (sym("y"), simplify(expand(add(mul(m, sub(sym(letter), at[0])), at[1])))), steps


__all__ = ["curve_line", "derivative", "graph_line", "implicit", "through_the_log"]
