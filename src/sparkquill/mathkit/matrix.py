"""Vectors and matrices with exact entries. Mirrors ``web/assets/js/core/math/matrix.js``.

A vector is a list of expressions and a matrix a list of rows of the same length.
"""
from __future__ import annotations

from ..errors import MathDomainError, MathLimitError, MathShapeError
from .algebra import simplify, solve
from .expr import HALF, MINUS, ONE, ZERO, Expr, add, evalf, expand, fn, has, is_zero, letters, mul, neg, num, power, sub, sym

MAX_SIZE = 12
Matrix = list


def check(m, square: bool = False) -> Matrix:
    if not isinstance(m, list) or not m or not all(isinstance(r, list) and r for r in m):
        raise MathShapeError("That is not a matrix.", hint="Write one as rows in brackets: [[1, 2], [3, 4]].")
    if any(len(r) != len(m[0]) for r in m):
        raise MathShapeError("Every row of a matrix needs the same number of values.")
    if len(m) > MAX_SIZE or len(m[0]) > MAX_SIZE:
        raise MathLimitError(f"A matrix can have at most {MAX_SIZE} rows and columns here.")
    if any(not isinstance(v, Expr) for r in m for v in r):
        raise MathShapeError("The values of a matrix must be numbers or expressions.")
    if square and len(m) != len(m[0]):
        raise MathShapeError(f"This needs a square matrix, and yours is {len(m)} by {len(m[0])}.")
    return m


def vector(v) -> list[Expr]:
    if not isinstance(v, list) or not v or not all(isinstance(a, Expr) for a in v):
        raise MathShapeError("That is not a vector.", hint="Write one in brackets: [1, 2, 3].")
    return v


def same_length(a: list, b: list) -> None:
    if len(a) != len(b):
        raise MathShapeError(f"Both need the same number of values, and yours have {len(a)} and {len(b)}.")


def identity(n: int) -> Matrix:
    if not 1 <= n <= MAX_SIZE:
        raise MathLimitError(f"The size must be from 1 to {MAX_SIZE}.")
    return [[ONE if i == j else ZERO for j in range(n)] for i in range(n)]


def tidy(e: Expr) -> Expr:
    return e if e.kind == "n" else simplify(expand(e))


def transpose(m: Matrix) -> Matrix:
    return [list(r) for r in zip(*m)]


def mat_add(a: Matrix, b: Matrix) -> Matrix:
    if len(a) != len(b) or len(a[0]) != len(b[0]):
        raise MathShapeError(f"Only matrices of the same size can be added, and yours are {len(a)} by {len(a[0])} and {len(b)} by {len(b[0])}.")
    return [[tidy(add(x, y)) for x, y in zip(r, s)] for r, s in zip(a, b)]


def scale(c: Expr, m: Matrix) -> Matrix:
    return [[tidy(mul(c, v)) for v in r] for r in m]


def mat_mul(a: Matrix, b: Matrix) -> Matrix:
    if len(a[0]) != len(b):
        raise MathShapeError(f"A {len(a)} by {len(a[0])} matrix can't be multiplied by a {len(b)} by {len(b[0])} one.",
                             hint="The columns of the first must match the rows of the second.")
    return [[tidy(add(*(mul(x, y) for x, y in zip(r, c)))) for c in zip(*b)] for r in a]


def mat_pow(m: Matrix, n: int) -> Matrix:
    check(m, True)
    if abs(n) > (20 if any(letters(v) for r in m for v in r) else 200):
        raise MathLimitError("That power is too large.")
    if n < 0:
        m, n = inverse(m), -n
    out = identity(len(m))
    while n:
        if n % 2:
            out = mat_mul(out, m)
        n //= 2
        if n:
            m = mat_mul(m, m)
    return out


def det(m: Matrix) -> Expr:
    check(m, True)
    if any(letters(v) or v.kind != "n" for r in m for v in r) and len(m) <= 6:
        return tidy(_minors(m))
    m = [list(r) for r in m]
    out = ONE
    for i in range(len(m)):
        k = next((r for r in range(i, len(m)) if not is_zero(m[r][i])), None)
        if k is None:
            return ZERO
        if k != i:
            m[i], m[k] = m[k], m[i]
            out = neg(out)
        out = mul(out, m[i][i])
        for r in range(i + 1, len(m)):
            c = mul(m[r][i], power(m[i][i], MINUS))
            m[r] = [tidy(sub(v, mul(c, w))) for v, w in zip(m[r], m[i])]
    return tidy(out)


def _minors(m: Matrix) -> Expr:
    if len(m) == 1:
        return m[0][0]
    out = []
    for j, v in enumerate(m[0]):
        if v.key != "0":
            t = mul(v, _minors([r[:j] + r[j + 1:] for r in m[1:]]))
            out.append(neg(t) if j % 2 else t)
    return expand(add(*out))


def _times(c: Expr) -> str:
    return "" if c.key == "1" else f"{c} times "


def rref(m: Matrix) -> tuple[Matrix, list[int], list[tuple[str, Matrix]]]:
    """Reduced row echelon form, the pivot columns, and every step."""
    check(m)
    m = [list(r) for r in m]
    pivots: list[int] = []
    steps = []
    row = 0
    for col in range(len(m[0])):
        k = next((r for r in range(row, len(m)) if not is_zero(m[r][col])), None)
        if k is None:
            continue
        if k != row:
            m[row], m[k] = m[k], m[row]
            steps.append((f"Swap row {row + 1} and row {k + 1}.", [list(r) for r in m]))
        c = m[row][col]
        if c.key != "1":
            m[row] = [tidy(mul(v, power(c, MINUS))) for v in m[row]]
            steps.append((f"Divide row {row + 1} by {c}.", [list(r) for r in m]))
        for r in range(len(m)):
            c = m[r][col]
            if r != row and not is_zero(c):
                m[r] = [tidy(sub(v, mul(c, w))) for v, w in zip(m[r], m[row])]
                minus = c.kind != "n" or c.args[0] > 0
                steps.append((f"{'Subtract' if minus else 'Add'} {_times(c if minus else neg(c))}row {row + 1} {'from' if minus else 'to'} row {r + 1}.", [list(q) for q in m]))
        pivots.append(col)
        row += 1
        if row == len(m):
            break
    return m, pivots, steps


def inverse(m: Matrix) -> Matrix:
    check(m, True)
    n = len(m)
    done, pivots, _ = rref([r + i for r, i in zip(m, identity(n))]) if n <= MAX_SIZE // 2 else _big_inverse(m)
    if pivots[:n] != list(range(n)):
        raise MathDomainError("This matrix has no inverse: its determinant is 0.")
    return [r[n:] for r in done]


def _big_inverse(m: Matrix):
    raise MathLimitError(f"An inverse is worked out up to {MAX_SIZE // 2} by {MAX_SIZE // 2}.")


def nullspace(m: Matrix) -> list[list[Expr]]:
    done, pivots, _ = rref(m)
    out = []
    for free in range(len(m[0])):
        if free not in pivots:
            v = [ZERO] * len(m[0])
            v[free] = ONE
            for r, p in enumerate(pivots):
                v[p] = tidy(neg(done[r][free]))
            out.append(v)
    return out


def charpoly(m: Matrix, x: str = "x") -> Expr:
    check(m, True)
    return det([[sub(sym(x), v) if i == j else neg(v) for j, v in enumerate(r)] for i, r in enumerate(m)]) if len(m) <= 6 else _too_big()


def _too_big():
    raise MathLimitError("Eigenvalues are worked out up to 6 by 6.")


def eigen(m: Matrix) -> list[tuple[Expr, int, list[list[Expr]]]]:
    """Each real eigenvalue, how often it comes, and its eigenvectors. Decimal values come without vectors."""
    from .algebra import factor_poly, number_tree, poly_of
    from .expr import decimal, from_tree
    p = charpoly(m)
    found = solve(p, ZERO, "x")
    out = []
    ps = poly_of(p, "x")
    for v in found.exact:
        times = 1
        if ps:
            for f, k in factor_poly(ps)[1]:
                at = 0.0
                for i, c in enumerate(f):
                    at += float(c) * evalf(v) ** i
                if abs(at) < 1e-7 * max(1.0, *(abs(float(c)) for c in f)):
                    times = k
        vectors = nullspace([[sub(a, v) if i == j else a for j, a in enumerate(r)] for i, r in enumerate(m)])
        out.append((v, times, vectors))
    out += [(from_tree(number_tree(decimal(v))), 1, []) for v in found.rounded]
    return out


def dot(a: list[Expr], b: list[Expr]) -> Expr:
    same_length(a, b)
    return tidy(add(*(mul(x, y) for x, y in zip(a, b))))


def cross(a: list[Expr], b: list[Expr]) -> list[Expr]:
    if len(a) != 3 or len(b) != 3:
        raise MathShapeError("A cross product needs two vectors with 3 values.")
    return [tidy(sub(mul(a[i], b[j]), mul(a[j], b[i]))) for i, j in ((1, 2), (2, 0), (0, 1))]


def norm(a: list[Expr]) -> Expr:
    if any(has(v, "#i") for v in a):
        return power(tidy(add(*(power(fn("abs", v), num(2)) for v in a))), HALF)
    return power(dot(a, a), HALF)


def orthonormal(vs: list[list[Expr]]) -> list[list[Expr]]:
    """Gram and Schmidt's method."""
    out: list[list[Expr]] = []
    for v in vs:
        w = list(v)
        for u in out:
            c = dot(v, u)
            w = [tidy(sub(a, mul(c, b))) for a, b in zip(w, u)]
        size = norm(w)
        if not is_zero(size):
            out.append([tidy(mul(a, power(size, MINUS))) for a in w])
    return out
