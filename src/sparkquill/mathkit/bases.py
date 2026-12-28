"""Spaces and bases: what a matrix loses and what it reaches, and the same vector or machine in other directions.

Mirrors ``web/assets/js/core/math/bases.js``. Every function whose name doesn't start with ``_`` gives back a value, steps and a note.
"""
from __future__ import annotations

from ..errors import MathDomainError, MathShapeError, MathUnsolvedError
from . import matrix as mx
from .algebra import simplify
from .expr import Expr, add, is_zero, mul, num, power, sym, tree_of
from .spans import _as_columns, _count, _only_numbers, _table, _together, rank, weights


def _down(m) -> tuple[list, list[int], list]:
    """The reduced form, the places of the leading ones, and the steps with the matrix as the first one."""
    done, pivots, after = mx.rref(m)
    return done, pivots, [("This is the matrix.", _table(m)), *((s, _table(g)) for s, g in after)]


def _listed(places: list[int], thing: str) -> str:
    """``column 2`` or ``columns 1, 2 and 4``."""
    names = [str(k + 1) for k in places]
    return f"{thing} {names[0]}" if len(names) == 1 else f"{thing}s {', '.join(names[:-1])} and {names[-1]}"


def lost(m) -> tuple:
    """Vectors that span everything that the matrix sends to zero."""
    found = mx.nullspace(mx.check(m))
    _, pivots, steps = _down(m)
    if not found:
        return found, [*steps, ("Every column has a leading 1, so no letter is free.", None)], "Only the zero vector is sent to zero."
    free = [k for k in range(len(m[0])) if k not in pivots]
    words = f"There's no leading 1 in {_listed(free, 'column')}, so {'its letter is' if len(free) == 1 else 'their letters are'} free."
    return found, [*steps, (words, None), ("Set one free letter to 1 and the others to 0, and read off the rest. Do this for each free letter.", _table(found))], ""


def nullity(m) -> tuple:
    """How many directions the matrix loses."""
    r, steps, _ = rank(mx.check(m))
    n = len(m[0])
    return n - r, [*steps, ("Take the rank away from the number of columns.", ("rel", "=", ("add", ("num", str(n)), ("neg", ("num", str(r)))), ("num", str(n - r))))], ""


def columns(m) -> tuple:
    """The columns that are needed for everything that can come out."""
    _, pivots, steps = _down(mx.check(m))
    if not pivots:
        return [], steps, "Only the zero vector can come out."
    out = [mx.transpose(m)[k] for k in pivots]
    return out, [*steps, (f"The leading ones are in {_listed(pivots, 'column')}. Take these from the matrix at the start.", _table(out))], ""


def rows(m) -> tuple:
    """Rows that span the same as all the rows."""
    done, pivots, steps = _down(mx.check(m))
    if not pivots:
        return [], steps, "All rows are zero."
    out = done[:len(pivots)]
    return out, [*steps, ("Row moves don't change what the rows can reach. So take the rows that aren't all zeros.", _table(out))], ""


def basis(vs) -> tuple:
    """The vectors of a list that aren't a mix of the ones before them."""
    vs = _together(vs)
    _only_numbers(*vs)
    _, pivots, steps = _as_columns(vs, "Write the vectors as columns.")
    if not pivots:
        return [], steps, "They're all zero, so their span is only the zero vector."
    out = [vs[k] for k in pivots]
    gone = [k for k in range(len(vs)) if k not in pivots]
    note = f"You can leave out {_listed(gone, 'vector')}." if gone else "All of them are needed."
    return out, [*steps, (f"The leading ones are in {_listed(pivots, 'column')}, so keep {_listed(pivots, 'vector')}.", _table(out))], note


def _independent(vs) -> list:
    vs = _together(vs)
    _only_numbers(*vs)
    if len(mx.rref(vs)[1]) < len(vs):
        raise MathDomainError("These vectors depend on each other, so they aren't a basis.")
    return vs


def coords(v, vs) -> tuple:
    """How much of each basis vector is in a vector."""
    vs = _independent(vs)
    out, steps, note = weights(v, vs)
    return out, steps, note or "These numbers belong to the basis vectors, in the same order."


def in_basis(m, vs) -> tuple:
    """The matrix of the same machine for somebody who measures with other directions."""
    m, vs = mx.check(m, True), _independent(vs)
    if len(vs) != len(m) or len(vs[0]) != len(m):
        raise MathShapeError(f"The matrix has {_count(len(m), 'column')}, so the basis needs {_count(len(m), 'vector')} with {_count(len(m), 'number')} each.")
    p = mx.transpose(vs)
    back, there = mx.inverse(p), mx.mat_mul(m, p)
    out = mx.mat_mul(back, there)
    is_ = lambda name, t: ("rel", "=", ("sym", name), _table(t))  # noqa: E731
    return out, [("Write the basis vectors as the columns of P. It translates from the new numbers to the usual ones.", is_("P", p)), ("Then let the matrix work.", _table(there)),
                 ("This is the inverse of P. It translates back.", _table(back)), ("Multiply it from the left.", _table(out))], ""


def needed(m) -> tuple:
    """A matrix as the columns that it needs, times how to mix them."""
    m = mx.check(m)
    done, pivots, steps = _down(m)
    if not pivots:
        raise MathDomainError("Every number in it is 0, so there's nothing to take apart.")
    c, r = mx.transpose([mx.transpose(m)[k] for k in pivots]), done[:len(pivots)]
    a, b = len(m) * len(m[0]), len(pivots) * (len(m) + len(m[0]))
    return [c, r], [*steps, (f"The leading ones are in {_listed(pivots, 'column')}. Take these from the matrix at the start.", _table(c)),
                    ("The rows that aren't all zeros say how each column is mixed from them.", _table(r))], f"That's {b} numbers instead of {a}." if b < a else ""


def _pair(p) -> list[Expr]:
    if not isinstance(p, list) or len(p) != 2 or any(isinstance(e, list) for e in p):
        raise MathShapeError("This needs points with two numbers each.", hint="Write interpolate([1, 2], [2, 5], [3, 10]).")
    return mx.vector(p)


def through(points) -> tuple:
    """The polynomial of the lowest degree through all the points."""
    points = _together([_pair(p) for p in points])
    _only_numbers(*points)
    xs, ys = zip(*points)
    if len({simplify(x).key for x in xs}) < len(xs):
        raise MathUnsolvedError("Two points have the same x, so no function goes through all of them.")
    n = len(points)
    wide = [[*(mx.tidy(power(x, num(k))) if k else num(1) for k in range(n)), y] for x, y in points]
    done, _, after = mx.rref(wide)
    found = [r[-1] for r in done]
    out = add(*(mul(c, power(sym("x"), num(k))) if k else c for k, c in enumerate(found)))
    steps = [("Each point gives one equation. The columns stand for 1, x, x^2 and so on, and the last one is y.", _table(wide)), *((s, _table(g)) for s, g in after),
             ("The last column holds the numbers in front of 1, x, x^2 and so on.", tree_of(out))]
    return out, steps, "" if not is_zero(found[-1]) or n == 1 else f"{_count(n, 'point')} would allow the degree {n - 1}, but a lower one is enough here."
