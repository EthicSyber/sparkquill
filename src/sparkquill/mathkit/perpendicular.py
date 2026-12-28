"""Lengths and right angles: straight bases, the nearest point of a space, and the best answer when there's no exact one.

Mirrors ``web/assets/js/core/math/perpendicular.js``. Every function whose name doesn't start with ``_`` gives back a value, steps and a note.
"""
from __future__ import annotations

from ..errors import MathDomainError, MathShapeError, MathSyntaxError, MathUnsolvedError
from . import matrix as mx
from .algebra import simplify
from .expr import ONE, ZERO, Expr, add, div, is_zero, mul, num, power, sub, sym, tree_of
from .spans import _count, _only_numbers, _row, _say, _table, _together, weights


def _is(name: str, thing) -> tuple:
    return ("rel", "=", ("sym", name), thing)


def _less(v: list[Expr], c: Expr, w: list[Expr]) -> list[Expr]:
    return [mx.tidy(sub(a, mul(c, b))) for a, b in zip(v, w)]


def _straight(vs: list) -> tuple[list, list, list[int]]:
    """Perpendicular vectors with the same span, the steps, and the places of the vectors that brought in something new."""
    out, steps, kept = [], [], []
    for k, v in enumerate(vs):
        rest, words = list(v), []
        for n, w in enumerate(out):
            c = mx.tidy(div(mx.dot(v, w), mx.dot(w, w)))
            if not is_zero(c):
                rest = _less(rest, c, w)
                words.append(f"{_say(c)} times straight vector {n + 1}")
        if all(is_zero(e) for e in rest):
            steps.append((f"Nothing is left of vector {k + 1}, so it's not needed.", None))
            continue
        out.append(rest)
        kept.append(k)
        steps.append((f"Take away from vector {k + 1} what points along the ones before it: {' and '.join(words)}." if words else f"Vector {k + 1} stays as it is.", _row(rest)))
    return out, steps, kept


def _given(vs) -> list:
    vs = _together(vs)
    _only_numbers(*vs)
    return vs


def straighten(vs) -> tuple:
    """A basis with right angles for the same span, without roots."""
    vs = _given(vs)
    out, steps, _ = _straight(vs)
    if not out:
        return [], steps, "They're all zero, so their span is only the zero vector."
    return out, steps, "" if len(out) == len(vs) else f"{_count(len(vs) - len(out), 'vector')} left out, because of the others."


def _unit(v: list[Expr]) -> list[Expr]:
    size = mx.norm(v)
    return [mx.tidy(div(e, size)) for e in v]


def orthonormal(vs) -> tuple:
    """The same, and every vector has the length 1."""
    vs = _given(vs)
    straight, steps, _ = _straight(vs)
    out = [_unit(v) for v in straight]
    return out, [*steps, ("Divide each one by its length.", _table(out))] if out else steps, "" if out else "They're all zero, so their span is only the zero vector."


def perp(vs) -> tuple:
    """A basis of everything that's perpendicular to all of them."""
    vs = _given(vs)
    out = mx.nullspace(vs)
    steps = [("Write the vectors as rows. A vector is perpendicular to all of them if this matrix sends it to zero.", _table(vs)), ("This is the reduced form.", _table(mx.rref(vs)[0]))]
    return out, [*steps, ("Set one free letter to 1 and the others to 0, and read off the rest.", _table(out))] if out else steps, "" if out else "Only the zero vector is perpendicular to all of them."


def _drop(v: list[Expr], straight: list) -> tuple[list, list, list]:
    """The point of the span that's nearest to v, what's left, and the parts along each direction."""
    parts = [[mx.tidy(mul(div(mx.dot(v, w), mx.dot(w, w)), e)) for e in w] for w in straight]
    near = [mx.tidy(add(*place)) for place in zip(*parts)] if parts else [ZERO] * len(v)
    return near, _less(v, ONE, near), parts


def onto(v, vs) -> tuple:
    """The nearest point to v in the span of the vectors."""
    v, vs = mx.vector(v), _given(vs)
    mx.same_length(v, vs[0])
    _only_numbers(v)
    straight, steps, _ = _straight(vs)
    near, rest, parts = _drop(v, straight)
    steps = steps if len(vs) > 1 else []
    if len(parts) > 1:
        steps = [*steps, ("Find the shadow on each of these directions.", ("seq", *map(_row, parts))), ("Add the shadows.", _row(near))]
    else:
        steps = [*steps, ("Multiply the direction by the dot product with it, divided by the square of its length.", _row(near))]
    if all(is_zero(e) for e in rest):
        return near, steps, "The vector is in the span already."
    size = mx.norm(rest)
    return near, [*steps, ("This is what's left. It's perpendicular to the span.", _row(rest))], f"The distance is {_say(size)}."


def projector(vs) -> tuple:
    """The matrix that drops every vector straight onto the span."""
    vs = _given(vs)
    straight, steps, _ = _straight(vs)
    if not straight:
        raise MathDomainError("They're all zero, so there's nothing to drop onto.")
    n = len(vs[0])
    one = [[[mx.tidy(div(mul(a, b), mx.dot(w, w))) for b in w] for a in w] for w in straight]
    out = [[mx.tidy(add(*(m[i][j] for m in one))) for j in range(n)] for i in range(n)]
    steps = steps if len(vs) > 1 else []
    return out, [*steps, ("For each direction, multiply each number by each one, and divide by the square of the length.", ("seq", *map(_table, one))), *([("Add these matrices.", _table(out))] if len(one) > 1 else [])], ""


def flip(v) -> tuple:
    """The matrix that mirrors in the plane perpendicular to v."""
    v = mx.vector(v)
    size = mx.dot(v, v)
    if is_zero(size):
        raise MathDomainError("The zero vector has no direction.")
    each = [[mx.tidy(div(mul(a, b), size)) for b in v] for a in v]
    out = [[mx.tidy(sub(ONE if i == j else ZERO, mul(num(2), e))) for j, e in enumerate(r)] for i, r in enumerate(each)]
    return out, [("This matrix drops everything onto the line along the vector.", _table(each)), ("Take that away twice: the identity less 2 times this matrix.", _table(out))], ""


def qr(m) -> tuple:
    """A matrix as one with perpendicular columns of length 1, times a triangle."""
    m = mx.check(m)
    _only_numbers(*m)
    columns = _together(mx.transpose(m))
    straight, steps, kept = _straight(columns)
    if len(kept) < len(columns):
        raise MathUnsolvedError("The columns depend on each other, so there's no R with a way back.", hint="Leave out the columns that aren't needed. basis finds them.")
    q = [_unit(v) for v in straight]
    r = [[mx.dot(u, c) if i <= j else ZERO for j, c in enumerate(columns)] for i, u in enumerate(q)]
    q = mx.transpose(q)
    return [q, r], [("Make the columns perpendicular, one after the other.", None), *steps, ("Divide each one by its length. These are the columns of Q.", _is("Q", _table(q))), ("R holds the dot products of the columns of Q with the columns of the matrix.", _is("R", _table(r)))], "Q times R is the matrix."


def _system(m, v) -> tuple[list, list]:
    m, v = mx.check(m), mx.vector(v)
    if len(v) != len(m):
        raise MathShapeError(f"The matrix has {_count(len(m), 'row')}, so the right side needs {_count(len(m), 'number')} and not {len(v)}.")
    _only_numbers(v, *m)
    return m, v


def _apply(m, v) -> list[Expr]:
    return [mx.dot(r, v) for r in m]


def _gap(m, x, v) -> str:
    """How far the best answer is off."""
    rest = _less(v, ONE, _apply(m, x))
    return "This answer is exact." if all(is_zero(e) for e in rest) else f"There's no exact answer. The best one is off by {_say(mx.norm(rest))}."


def _normal(m, v) -> tuple[list, list[Expr], list]:
    """The equations for the smallest error, with their steps."""
    flat = mx.transpose(m)
    square, right = mx.mat_mul(flat, m), _apply(flat, v)
    return square, right, [("Multiply the matrix from the left by its transpose.", _table(square)), ("Do the same with the right side.", _row(right))]


def least_squares(m, v) -> tuple:
    """The x that brings m*x as close to v as possible."""
    m, v = _system(m, v)
    square, right, steps = _normal(m, v)
    if len(mx.rref(square)[1]) < len(square):
        raise MathUnsolvedError("The columns depend on each other, so many answers are equally good.", hint="shortest finds the shortest one of them.")
    x = weights(right, square)[0]
    return x, [*steps, ("Solve this system. It has exactly one solution.", _row(x))], _gap(m, x, v)


def shortest(m, v) -> tuple:
    """The shortest one of all the best answers."""
    m, v = _system(m, v)
    square, right, steps = _normal(m, v)
    one = weights(right, square)[0]
    straight = _straight(m)[0]
    x = _drop(one, straight)[0]
    lost = len(m[0]) - len(straight)
    steps = [*steps, ("Find one solution of this system.", _row(one))]
    if lost:
        steps.append(("Drop it onto the span of the rows. What gets lost changes nothing, and it would only make the answer longer.", _row(x)))
    return x, steps, _gap(m, x, v) + ("" if lost else " It's the only best one.")


def _degree(n) -> int:
    k = n.args[0] if isinstance(n, Expr) and n.kind == "n" else None
    if k is None or k.denominator != 1 or not 0 <= k <= 6:
        raise MathSyntaxError("The degree is a whole number from 0 to 6.", hint="Write polyfit(2, [0, 1], [1, 2], [2, 5], [3, 9]).")
    return int(k)


def polyfit(n, points) -> tuple:
    """The polynomial of this degree with the smallest squares of the gaps."""
    n = _degree(n)
    for p in points:
        if not isinstance(p, list) or len(p) != 2 or any(isinstance(e, list) for e in p):
            raise MathShapeError("This needs points with two numbers each.", hint="Write polyfit(2, [0, 1], [1, 2], [2, 5], [3, 9]).")
    points = _given(points)
    xs, ys = map(list, zip(*points))
    if len({simplify(x).key for x in xs}) <= n:
        raise MathUnsolvedError(f"The degree {n} needs at least {_count(n + 1, 'point')} with different x.")
    m = [[mx.tidy(power(x, num(k))) if k else ONE for k in range(n + 1)] for x in xs]
    square, right, steps = _normal(m, ys)
    found = weights(right, square)[0]
    out = add(*(mul(c, power(sym("x"), num(k))) if k else c for k, c in enumerate(found)))
    rest = _less(ys, ONE, _apply(m, found))
    total = mx.dot(rest, rest)
    return out, [("Each point gives a row. The columns stand for 1, x, x^2 and so on.", _table(m)), *steps, ("Solve this system. These are the numbers in front of 1, x, x^2 and so on.", _row(found)), ("Write the polynomial.", tree_of(out))], \
        "It goes through all the points." if is_zero(total) else f"The squares of the gaps add up to {_say(total)}."
