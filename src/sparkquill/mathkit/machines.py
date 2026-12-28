"""Matrices as machines: what one does to a vector, how to build one, and how to take one apart.

Mirrors ``web/assets/js/core/math/machines.js``. Every function whose name doesn't start with ``_`` gives back a value, steps and a note.
"""
from __future__ import annotations

from ..errors import MathDomainError, MathShapeError, MathSyntaxError, MathUnsolvedError
from . import matrix as mx
from .algebra import simplify
from .expr import ONE, ZERO, Expr, add, div, fn, is_zero, letters, mul, neg, num, sub, tree_of
from .syntax import to_text

AXES = ("x", "y", "z")


def _say(e: Expr) -> str:
    return to_text(tree_of(e))


def _row(v: list):
    return ("group", "[", "]", *map(tree_of, v))


def _table(m: list):
    return ("group", "[", "]", *map(_row, m))


def _is(name: str, m: list):
    return ("rel", "=", ("sym", name), _table(m))


def _arrow(v) -> list[Expr]:
    """A vector that has a direction."""
    v = mx.vector(v)
    if all(is_zero(e) for e in v):
        raise MathDomainError("The zero vector has no direction.")
    return v


def use(m, v) -> tuple:
    """What the matrix makes of a vector, as a mix of its columns."""
    m, v = mx.check(m), mx.vector(v)
    if len(v) != len(m[0]):
        raise MathShapeError(f"The matrix has {len(m[0])} columns, so the vector needs {len(m[0])} numbers and not {len(v)}.")
    parts = [mx.scale(c, [column])[0] for c, column in zip(v, mx.transpose(m))]
    out = [mx.tidy(add(*place)) for place in zip(*parts)]
    return out, [("Multiply each column by the number that belongs to it.", ("seq", *map(_row, parts))), ("Add everything that stands at the same place.", _row(out))], ""


def sends(starts, goals) -> tuple:
    """The one matrix that takes each start to its goal."""
    starts, goals = mx.check(starts), mx.check(goals)
    if len(starts) != len(goals):
        raise MathShapeError("Every start needs one goal.", hint="Write both as lists: sends([[1, 1], [1, 2]], [[3, 0], [4, 1]]).")
    n = len(starts[0])
    if any(letters(e) for r in starts for e in r):
        raise MathUnsolvedError("The starts can have only numbers in them, and no letters.")
    if len(starts) < n:
        raise MathUnsolvedError(f"{len(starts)} of {n} starts are there. Many matrices fit, because nothing says where the other directions go.")
    if len(starts) > n or len(mx.rref(starts)[1]) < n:
        raise MathUnsolvedError("The starts depend on each other, so they can't be chosen freely.", hint=f"Take {n} independent vectors as starts.")
    a, b = mx.transpose(starts), mx.transpose(goals)
    back = mx.inverse(a)
    out = mx.mat_mul(b, back)
    return out, [("Write the starts as the columns of S, and the goals as the columns of G. Then M*S = G.", ("seq", _is("S", a), _is("G", b))),
                 ("Undo S. This is its inverse.", _table(back)), ("Multiply from the right: M is G times the inverse of S.", _table(out))], ""


def turn(angle, axis=None) -> tuple:
    """A turn to the left, in the plane or around one of the axes in space."""
    if isinstance(angle, (list, tuple)):
        raise MathSyntaxError("A turn needs an angle.", hint="Write turn(90°), or turn(90°, z) to turn around the z-axis.")
    c, s = (simplify(fn(name, angle)) for name in ("cos", "sin"))
    flat = [[c, neg(s)], [s, c]]
    steps = [("The first column is where (1, 0) goes, and the second one where (0, 1) goes.", ("seq", _row([c, s]), _row([neg(s), c])))]
    if axis is None:
        return flat, steps, ""
    name = axis.key if isinstance(axis, Expr) else None
    if name not in AXES:
        raise MathSyntaxError("The axis is x, y or z.", hint="Write turn(90°, z).")
    k = AXES.index(name)
    i, j = (k + 1) % 3, (k + 2) % 3
    out = mx.identity(3)
    out[i][i], out[i][j], out[j][i], out[j][j] = c, neg(s), s, c
    return out, [(f"The {name}-axis stays where it is, and the plane of the other two axes turns.", _table(flat))], ""


def _products(v: list[Expr]) -> tuple[list, Expr]:
    return [[mul(a, b) for b in v] for a in v], simplify(mx.dot(v, v))


def shadow(v) -> tuple:
    """The matrix that drops every vector straight onto the line along v."""
    v = _arrow(v)
    each, size = _products(v)
    out = [[mx.tidy(div(e, size)) for e in r] for r in each]
    return out, [("Multiply each number of the vector by each one.", _table([[mx.tidy(e) for e in r] for r in each])), (f"Divide by the square of its length, {_say(size)}.", _table(out))], ""


def mirror(v) -> tuple:
    """The matrix that mirrors in the line along v."""
    onto, steps, _ = shadow(v)
    out = [[mx.tidy(sub(mul(num(2), e), ONE if i == j else ZERO)) for j, e in enumerate(r)] for i, r in enumerate(onto)]
    return out, [("This matrix drops everything onto the line.", _table(onto)), ("The mirror goes twice as far: 2 times this matrix, less the identity.", _table(out))], ""


def shift(v) -> tuple:
    """Sliding as a matrix, with one more row and column."""
    v = mx.vector(v)
    out = mx.identity(len(v) + 1)
    for r, e in zip(out, v):
        r[-1] = e
    return out, [("Take the identity with one more row and column, and write the vector into the last column.", _table(out))], "Every point gets a 1 as its last number."


def _times(c: Expr) -> str:
    return "" if c.key == "1" else f"{_say(c)} times "


def _down(m: list) -> tuple[list, list, list[int], list]:
    """Zeros below the diagonal: the triangle, the factors, the order of the rows, and the steps."""
    m, n = [list(r) for r in m], len(m)
    low, order, steps = mx.identity(n), list(range(n)), []
    for k in range(n):
        at = next((r for r in range(k, n) if not is_zero(m[r][k])), None)
        if at is None:
            continue
        if at != k:
            m[k], m[at] = m[at], m[k]
            order[k], order[at] = order[at], order[k]
            for c in range(k):
                low[k][c], low[at][c] = low[at][c], low[k][c]
            steps.append((f"Swap row {k + 1} and row {at + 1}.", [list(r) for r in m]))
        for r in range(k + 1, n):
            if is_zero(m[r][k]):
                continue
            c = mx.tidy(div(m[r][k], m[k][k]))
            m[r] = [mx.tidy(sub(a, mul(c, b))) for a, b in zip(m[r], m[k])]
            low[r][k] = c
            minus = c.kind != "n" or c.args[0] > 0
            steps.append((f"{'Subtract' if minus else 'Add'} {_times(c if minus else neg(c))}row {k + 1} {'from' if minus else 'to'} row {r + 1}.", [list(q) for q in m]))
    return m, low, order, steps


def split(m) -> tuple:
    """A matrix as a lower triangle times an upper one."""
    m = mx.check(m, True)
    up, low, order, steps = _down(m)
    straight = order == sorted(order)
    said = [(s, _table(g)) for s, g in steps]
    if not straight:
        said.append((f"The order of the rows is now {', '.join(str(k + 1) for k in order)}.", None))
    said.append(("What is left is U. The numbers that you multiplied the rows by go into L, each one where it made its zero.", ("seq", _is("L", low), _is("U", up))))
    return [low, up], said, "L times U is the matrix." if straight else f"L times U is the matrix with its rows in the order {', '.join(str(k + 1) for k in order)}."


def determinant(m) -> tuple:
    """The determinant of a larger matrix, by way of a triangle."""
    out = mx.det(m)
    if any(letters(e) for r in m for e in r):
        return out, [], ""
    up, _, _, steps = _down(m)
    swaps = sum(s.startswith("Swap") for s, _ in steps)
    said = [(s, _table(g)) for s, g in steps]
    if swaps:
        said.append((f"Each swap changes the sign, and there {'was 1 swap' if swaps == 1 else f'were {swaps} swaps'}.", None))
    product = ("mul", *(tree_of(up[k][k]) for k in range(len(up))))
    said.append(("Multiply the numbers on the diagonal.", ("rel", "=", ("neg", product) if swaps % 2 else product, tree_of(out))))
    return out, said, ""
