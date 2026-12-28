"""Mixing vectors: linear combinations, the weights of a mix, vectors that depend on each other, and how alike two of them are.

Mirrors ``web/assets/js/core/math/spans.js``. Every function whose name doesn't start with ``_`` gives back a value, steps and a note.
"""
from __future__ import annotations

import math

from ..errors import MathLimitError, MathShapeError, MathUnsolvedError
from . import matrix as mx
from .algebra import simplify
from .expr import MINUS, ZERO, Expr, add, div, is_zero, letters, mul, neg, num, tree_of
from .syntax import to_text
from .vectors import _dot_tree, _length, _length_tree

HOW = "Write the vectors in one more pair of brackets: independent([[1, 2], [3, 4]])."


def _say(e: Expr) -> str:
    return to_text(tree_of(e))


def _row(v: list):
    return ("group", "[", "]", *map(tree_of, v))


def _table(m: list):
    return ("group", "[", "]", *map(_row, m))


def _together(vs) -> list:
    """Vectors of the same size."""
    if not isinstance(vs, list) or not vs or not all(isinstance(v, list) for v in vs):
        raise MathShapeError("This needs a list of vectors.", hint=HOW)
    for v in vs:
        mx.vector(v)
        mx.same_length(vs[0], v)
    if max(len(vs), len(vs[0])) >= mx.MAX_SIZE:
        raise MathLimitError(f"There can be at most {mx.MAX_SIZE - 1} vectors here, with at most {mx.MAX_SIZE - 1} numbers each.")
    return vs


def _only_numbers(*vs) -> None:
    if any(letters(e) for v in vs for e in v):
        raise MathUnsolvedError("This works only with numbers, not with letters.")


def _as_columns(vs: list, words: str) -> tuple[list, list[int], list]:
    """The vectors side by side, worked down to the reduced form, with the steps."""
    wide = mx.transpose(vs)
    done, pivots, after = mx.rref(wide)
    return done, pivots, [(words, _table(wide)), *((s, _table(g)) for s, g in after)]


def _count(n: int, thing: str) -> str:
    return f"{n} {thing}" if n == 1 else f"{n} {thing}s"


def combine(weights, vs) -> tuple:
    """The sum of the vectors, each one times its number."""
    weights, vs = mx.vector(weights), _together(vs)
    if len(weights) != len(vs):
        raise MathShapeError(f"Every vector needs one number, and you have {_count(len(weights), 'number')} for {_count(len(vs), 'vector')}.")
    parts = [mx.scale(c, [v])[0] for c, v in zip(weights, vs)]
    out = [mx.tidy(add(*column)) for column in zip(*parts)]
    return out, [("Multiply each vector by its number.", ("seq", *map(_row, parts))), ("Add everything that stands at the same place.", _row(out))], ""


def weights(goal, vs) -> tuple:
    """The numbers that mix the goal from the vectors."""
    goal, vs = mx.vector(goal), _together(vs)
    mx.same_length(goal, vs[0])
    _only_numbers(goal, *vs)
    done, pivots, steps = _as_columns([*vs, goal], "Write the vectors as columns, and the goal as the last one. Each row is an equation for the numbers that you look for.")
    if len(vs) in pivots:
        return ("word", "none"), [*steps, (f"Row {len(pivots)} says 0 = 1, and that is never true.", None)], "No mix of these vectors gives the goal. It isn't in their span."
    out = [ZERO] * len(vs)
    for r, p in enumerate(pivots):
        out[p] = done[r][-1]
    note = "" if len(pivots) == len(vs) else "There are endlessly many ways, because the vectors depend on each other. This one leaves out every vector that isn't needed."
    return out, [*steps, ("The last column holds the numbers.", _row(out))], note


def _whole(v: list) -> list:
    """The same relation in the smallest whole numbers, if it has only fractions. The first number that isn't 0 is positive."""
    if all(e.kind == "n" for e in v):
        parts = [e.args[0] for e in v]
        k = num(math.lcm(*(p.denominator for p in parts))) if any(parts) else num(1)
        v = [mul(e, k) for e in v]
        v = [div(e, num(math.gcd(*(e.args[0].numerator for e in v)))) for e in v]
        if next(e for e in v if not is_zero(e)).args[0] < 0:
            v = [neg(e) for e in v]
    return v


def relation(vs) -> tuple:
    """Numbers, not all 0, that mix the zero vector: a proof that the vectors depend on each other."""
    vs = _together(vs)
    _only_numbers(*vs)
    done, pivots, steps = _as_columns(vs, "Write the vectors as columns.")
    free = next((k for k in range(len(vs)) if k not in pivots), None)
    if free is None:
        return ("word", "none"), steps, "Only zeros mix the zero vector, so the vectors are independent."
    made = [ZERO] * len(vs)
    for r, p in enumerate(pivots):
        made[p] = done[r][free]
    found = [mx.tidy(mul(MINUS, e)) for e in made]
    found[free] = num(1)
    out = _whole(found)
    used = [f"{_say(c)} times vector {k + 1}" for k, c in enumerate(made) if not is_zero(c)]
    words = f"Column {free + 1} has no leading 1. Its numbers say that vector {free + 1} is {' plus '.join(used) if used else 'the zero vector'}."
    more = len(vs) - len(pivots)
    return out, [*steps, (words, None), ("Bring everything to one side. These numbers mix the zero vector.", _row(out))], "" if more == 1 else f"There are {more} vectors that aren't needed, so there are other relations, too."


def independent(vs) -> tuple:
    vs = _together(vs)
    _only_numbers(*vs)
    _, pivots, steps = _as_columns(vs, "Write the vectors as columns.")
    sure = len(pivots) == len(vs)
    words = f"There {'is' if len(pivots) == 1 else 'are'} {_count(len(pivots), 'leading 1')} for {_count(len(vs), 'vector')}."
    if sure:
        return True, [*steps, (words, None)], "Each vector brings in something new."
    k = next(k for k in range(len(vs)) if k not in pivots)
    note = f"Vector {k + 1} is the zero vector." if k not in pivots and all(is_zero(e) for e in vs[k]) else f"Vector {k + 1} is a mix of the ones before it."
    return False, [*steps, (words, None)], note


def alike(a, b) -> tuple:
    """The cosine of the angle between two vectors, in any number of dimensions."""
    a, b = mx.vector(a), mx.vector(b)
    mx.same_length(a, b)
    over = mx.dot(a, b)
    p, q = _length(a), _length(b)
    out = simplify(div(over, mul(p, q)))
    steps = [
        ("Multiply the parts that belong together, and add.", ("rel", "=", _dot_tree(a, b), tree_of(over))),
        ("This is the length of the first one.", ("rel", "=", _length_tree(a), tree_of(p))),
        ("This is the length of the second one.", ("rel", "=", _length_tree(b), tree_of(q))),
        ("Divide the dot product by both lengths.", tree_of(out)),
    ]
    return out, steps, "" if letters(out) else "1 means the same direction, 0 means perpendicular, and -1 means the opposite direction."


def rank(m) -> tuple:
    done, pivots, after = mx.rref(m)
    if not pivots:
        return 0, [], "Every number in it is 0."
    return len(pivots), [("This is the matrix.", _table(m)), *((s, _table(g)) for s, g in after), (f"{_count(len(pivots), 'row')} {'is' if len(pivots) == 1 else 'are'} left that {'is' if len(pivots) == 1 else 'are'}n't all zeros.", None)], ""
