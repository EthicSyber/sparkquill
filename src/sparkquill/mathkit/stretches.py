"""Directions that a matrix only stretches, and what they're good for: powers, steady states, motion, and the best small picture of a table.

Mirrors ``web/assets/js/core/math/stretches.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
"""
from __future__ import annotations

import math

from ..errors import MathDomainError, MathShapeError, MathSyntaxError, MathUnsolvedError
from . import matrix as mx
from . import perpendicular as pp
from .algebra import factor_poly, number_tree, poly_of, simplify
from .calculus import diff
from .expr import E, HALF, I, ONE, ZERO, Expr, add, decimal, div, evalf, fn, is_zero, letters, mul, neg, num, power, sub, sym, tree_of
from .spans import _count, _only_numbers, _row, _say, _table, _whole, weights
from .syntax import to_text

BIG = 6         # eigenvalues are worked out exactly up to this size
DIGITS = 6
MANY = 200


def _is(name: str, thing) -> tuple:
    return ("rel", "=", ("sym", name), thing)


def _all(vs: list) -> tuple:
    return vs[0] if len(vs) == 1 else ("seq", *vs)


def _less_on_diagonal(m: list, v: Expr) -> list:
    return [[mx.tidy(sub(a, v)) if i == j else a for j, a in enumerate(r)] for i, r in enumerate(m)]


def _fraction(e: Expr) -> bool:
    return e.kind == "n"


def _neat(v: list[Expr]) -> list[Expr]:
    """The same direction without fractions, if there are no roots or letters in it."""
    return _whole(v) if all(_fraction(e) for e in v) else [simplify(e) for e in v]


def _listed(words: list[str]) -> str:
    return words[0] if len(words) == 1 else f"{', '.join(words[:-1])} and {words[-1]}"


# --- eigenvalues -------------------------------------------------------------

def _pairs_with_i(m: list) -> list[tuple[Expr, Expr]]:
    """The complex eigenvalues that can be written exactly, as the part without i and the one with it."""
    ps = poly_of(mx.charpoly(m), "x")
    out = []
    for f, _ in factor_poly(ps)[1] if ps else []:
        if len(f) == 3 and f[1] * f[1] < 4 * f[0] * f[2]:
            c, b, a = (num(v) for v in f)
            under = sub(mul(num(4), a, c), mul(b, b))
            out.append((div(neg(b), mul(num(2), a)), simplify(div(power(under, HALF), mul(num(2), a)))))
    return out


def _with_i(real: Expr, im: Expr) -> list[str]:
    return [_say(add(real, mul(c, I))) for c in (im, neg(im))]


def _found(m: list) -> list:
    out = [(v, k, [_neat(w) for w in vs]) for v, k, vs in mx.eigen(m)]
    return out if any(letters(v) for v, _, _ in out) else sorted(out, key=lambda f: evalf(f[0]))


def eigen(m) -> tuple:
    m = mx.check(m, True)
    p = mx.charpoly(m)
    taken = [[sub(a, sym("x")) if i == j else a for j, a in enumerate(r)] for i, r in enumerate(m)]
    steps = [("Take x away from each number on the diagonal.", _table(taken)),
             (f"This matrix loses a direction only if its determinant is 0{', here with all signs changed' if len(m) % 2 else ''}.", ("rel", "=", tree_of(p), tree_of(ZERO)))]
    found = _found(m)
    has_letters = any(letters(e) for r in m for e in r)
    pairs = [] if has_letters else [w for pair in _pairs_with_i(m) for w in _with_i(*pair)]
    if not found:
        note = "This matrix has no real eigenvalues."
        return ("word", "none"), steps, f"{note} The complex ones are {_listed(pairs)}." if pairs else note, None
    steps.append(("Solve this equation. These are the eigenvalues.", ("group", "{", "}", *(_value(v, vs) for v, _, vs in found))))
    for v, _, vs in found:
        if vs:
            steps.append((f"For {_say(v)}: take it away on the diagonal, and find what this matrix sends to zero.", ("seq", _table(_less_on_diagonal(m, v)), *map(_row, vs))))
    notes = [f"It also has the complex eigenvalues {_listed(pairs)}."] if pairs else []
    if any(not vs for _, _, vs in found):
        notes.append("Some values are rounded, so they come without vectors.")
    table = {"head": ["value", "times", "vectors"], "rows": [[to_text(_value(v, vs)), str(k), "; ".join(to_text(_row(w)) for w in vs) or "-"] for v, k, vs in found]}
    return [_value(v, vs) if not vs else v for v, _, vs in found], steps, " ".join(notes), table


def _value(v: Expr, vs: list):
    """An eigenvalue as a tree. The rounded ones are the ones without vectors."""
    return tree_of(v) if vs else number_tree(decimal(evalf(v)))


def _numbers(m) -> list:
    m = mx.check(m, True)
    _only_numbers(*m)
    return m


def _complete(m: list) -> list[tuple[Expr, list[Expr]]]:
    """As many (eigenvalue, eigenvector) as the matrix has rows, or an error that says what is missing."""
    found = _found(m)
    if any(not vs for _, _, vs in found):
        raise MathUnsolvedError("The eigenvalues of this matrix can't be written exactly.", hint="eigen gives them as decimals.")
    ways = [(v, w) for v, _, vs in found for w in vs]
    if len(ways) >= len(m):
        return ways
    if sum(k for _, k, _ in found) < len(m):
        raise MathUnsolvedError("Some eigenvalues of this matrix are complex, so there aren't enough real directions.", hint="eigen shows them.")
    raise MathUnsolvedError(f"This matrix has only {_count(len(ways), 'independent eigenvector')}, and it needs {len(m)}.")


def _stretched(ways: list) -> tuple:
    """The value times the vector, for every direction."""
    return ("seq", *(("rel", "=", ("mul", tree_of(v), _row(w)), _row([mx.tidy(mul(v, e)) for e in w])) for v, w in ways))


def _diagonal(values: list, zero=ZERO) -> list:
    return [[v if i == j else zero for j in range(len(values))] for i, v in enumerate(values)]


def _pieces(m: list) -> tuple[list, list, list, list, list]:
    """P, D, the eigenvalues, the inverse of P, and the steps."""
    ways = _complete(m)
    p = mx.transpose([w for _, w in ways])
    values = [v for v, _ in ways]
    d = _diagonal(values)
    steps = [("Find the eigenvalues, and a vector for each one.", _stretched(ways)),
             ("Write the vectors as the columns of P.", _is("P", _table(p))),
             ("Write the eigenvalues on the diagonal of D, in the same order.", _is("D", _table(d)))]
    return p, d, values, mx.inverse(p), steps


def diagonalize(m) -> tuple:
    """A matrix as P*D*P^-1, where D only stretches."""
    p, d, _, back, steps = _pieces(_numbers(m))
    return (("seq", _table(p), _table(d)), [*steps, ("This is the inverse of P. It turns a vector into its numbers along these directions.", _table(back))],
            "P times D times the inverse of P is the matrix.")


# --- powers ------------------------------------------------------------------

def _repeated(m: list) -> Expr | None:
    """The eigenvalue of a 2 by 2 matrix that has only one direction."""
    found = _found(m) if len(m) == 2 else []
    return found[0][0] if len(found) == 1 and found[0][1] == 2 and len(found[0][2]) == 1 else None


def matpower(m, n) -> tuple:
    """A power of a matrix, also with a letter as the exponent."""
    m = _numbers(m)
    if not isinstance(n, Expr):
        raise MathSyntaxError("The exponent is a number or a letter.", hint="Write matpower([[4, 1], [2, 3]], n).")
    if not letters(n):
        if n.kind != "n" or n.args[0].denominator != 1:
            raise MathUnsolvedError("The exponent is a whole number or a letter.")
        return mx.mat_pow(m, int(n.args[0])), [], ""
    one = _repeated(m)
    if one is not None:
        return _shear_power(m, one, n)
    p, _, values, back, steps = _pieces(m)
    high = [ZERO if is_zero(v) else power(v, n) for v in values]
    parts = _parts(m, p, back, values)
    out = [[add(*(mul(part[i][j], h) for part, h in zip(parts, high))) for j in range(len(m))] for i in range(len(m))]
    return out, [*steps, ("In a power, every P^-1 meets the next P, and they cancel. Only D gets the exponent.", _table(_diagonal(high))),
                 ("Multiply P, this power and the inverse of P.", _table(out))], "One eigenvalue is 0, so this holds from the first power on." if any(is_zero(v) for v in values) else ""


def _parts(m: list, p: list, back: list, values: list[Expr]) -> list:
    """What each direction adds to the matrix, for a stretch by 1."""
    if len(m) == 2 and not is_zero(sub(*values)):
        return [mx.scale(div(ONE, sub(v, w)), _less_on_diagonal(m, w)) for v, w in (values, values[::-1])]
    return [[[mx.tidy(mul(r[k], e)) for e in back[k]] for r in p] for k in range(len(m))]


def _shear_power(m: list, v: Expr, n: Expr) -> tuple:
    rest = _less_on_diagonal(m, v)
    steps = [(f"The only eigenvalue is {_say(v)}, with one direction. Split the matrix into {_say(v)} times the identity and a rest.", _is("R", _table(rest))),
             ("The square of the rest is zero, so only two terms of the power are left.", None)]
    if is_zero(v):
        return [[ZERO, ZERO], [ZERO, ZERO]], steps, "This holds from the second power on."
    once = mul(n, power(v, sub(n, ONE)))
    out = [[simplify(add(power(v, n) if i == j else ZERO, mul(once, rest[i][j]))) for j in range(2)] for i in range(2)]
    return out, [*steps, ("The power of the value times the identity, plus n times one power less times the rest.", _table(out))], ""


def powermethod(m, start, steps=None) -> tuple:
    """The largest eigenvalue by using the matrix again and again."""
    m, v = _numbers(m), mx.vector(start)
    mx.same_length(m, v)
    _only_numbers(v)
    count = 10 if steps is None else steps.args[0] if isinstance(steps, Expr) and steps.kind == "n" else 0
    if count != int(count) or not 1 <= count <= MANY:
        raise MathSyntaxError(f"The number of steps is a whole number from 1 to {MANY}.", hint="Write powermethod([[4, 1], [2, 3]], [1, 0], 10).")
    a, w = [[evalf(e) for e in r] for r in m], [evalf(e) for e in v]
    rows, factor, before = [["0", _text(w), "-"]], 0.0, 0.0
    for k in range(1, int(count) + 1):
        w = [_sum(x * y for x, y in zip(r, w)) for r in a]
        before, factor = factor, _largest(w)
        if factor == 0:
            raise MathDomainError("This start is sent to zero.", hint="Take another start.")
        w = [e / factor for e in w]
        rows.append([str(k), _text(w), decimal(factor, DIGITS)])
    every = max(1, math.ceil(count / 10))
    settled = abs(factor - before) <= 1e-6 * abs(factor)
    note = "The factor has settled down. It's the eigenvalue with the largest size." if settled else "The factor hasn't settled down yet."
    words = "Use the matrix, and divide by the number with the largest size. Do it again and again."
    return factor, [(words, None)], note, {"head": ["step", "vector", "factor"], "rows": [r for k, r in enumerate(rows) if k % every == 0 or k == len(rows) - 1]}


def _sum(values) -> float:
    """Added from the left, so that the last digits are the same as in the browser."""
    out = 0.0
    for v in values:
        out = out + v
    return out


def _largest(w: list[float]) -> float:
    out = w[0]
    for e in w:
        if abs(e) > abs(out) * (1 + 1e-12):
            out = e
    return out


def _clean(v: float) -> str:
    return "0" if abs(v) < 1e-9 else decimal(v, DIGITS)


def _text(w: list[float]) -> str:
    return f"[{', '.join(map(_clean, w))}]"


def steady(m) -> tuple:
    """The shares that stay as they are, for a table of moves whose columns add up to 1."""
    m = _numbers(m)

    def sums(rows: list) -> bool:
        return all(is_zero(sub(add(*r), ONE)) for r in rows)
    if any(evalf(e) < 0 for r in m for e in r):
        raise MathDomainError("A share can't be negative.")
    if not sums(mx.transpose(m)):
        raise MathDomainError("Every column has to add up to 1.", hint="Here the rows do. Use transpose to turn them into columns." if sums(m) else "A column says where everything from one place goes.")
    rest = _less_on_diagonal(m, ONE)
    ways = mx.nullspace(rest)
    if len(ways) > 1:
        raise MathUnsolvedError(f"There are {len(ways)} places or groups that nothing leaves, so the end depends on the start.")
    one = _neat(ways[0])
    total = mx.tidy(add(*one))
    out = [mx.tidy(div(e, total)) for e in one]
    steps = [("Nothing changes if the matrix sends the shares to themselves. Take 1 away on the diagonal.", _table(rest)),
             ("Find what this matrix sends to zero.", _row(one)), ("Divide by the sum, so that the shares add up to 1.", _row(out))]
    return out, steps, "From every start, the shares come closer and closer to these." if _settles(m) else "From other starts the shares go round and round, and never settle down."


def _settles(m: list) -> bool:
    """Whether some power has a row without zeros."""
    n = len(m)
    can = [[not is_zero(e) for e in r] for r in m]
    now = can
    for _ in range(n * n):
        if any(all(r) for r in now):
            return True
        now = [[any(now[i][k] and can[k][j] for k in range(n)) for j in range(n)] for i in range(n)]
    return False


def dsystem(m, start) -> tuple:
    """The motion x' = M*x from a start."""
    m, v = _numbers(m), mx.vector(start)
    mx.same_length(m, v)
    _only_numbers(v)
    t = sym("t")

    def grow(c: Expr) -> Expr:
        return power(E, mul(c, t))

    def apply(a: list) -> list[Expr]:
        return [mx.dot(r, v) for r in a]
    pairs = _pairs_with_i(m) if len(m) == 2 else []
    one = _repeated(m)
    if pairs:
        real, im = pairs[0]
        side = [mx.tidy(div(e, im)) for e in apply(_less_on_diagonal(m, real))]
        out = [simplify(mul(grow(real), add(mul(a, fn("cos", mul(im, t))), mul(b, fn("sin", mul(im, t)))))) for a, b in zip(v, side)]
        steps = [(f"The eigenvalues are {_listed(_with_i(real, im))}, so the motion turns.", None),
                 (f"Take {_say(real)} away on the diagonal, use this matrix on the start, and divide by {_say(im)}.", _row(side)),
                 (f"The start goes with cos({_say(mul(im, t))}), and this vector with sin({_say(mul(im, t))}).", _row(out))]
        return out, steps, _fate([real], True)
    if one is not None:
        push = apply(_less_on_diagonal(m, one))
        out = [simplify(mul(grow(one), add(a, mul(b, t)))) for a, b in zip(v, push)]
        steps = [(f"The only eigenvalue is {_say(one)}, with one direction.", None), ("Take it away on the diagonal, and use this matrix on the start.", _row(push)),
                 ("The motion is the start plus t times this vector, all times the power of e.", _row(out))]
        return out, steps, _fate([one], not all(is_zero(e) for e in push))
    ways = _complete(m)
    parts = weights(v, [w for _, w in ways])[0]
    used = [(value, w, c) for (value, w), c in zip(ways, parts) if not is_zero(c)]
    out = [simplify(add(*(mul(c, w[i], grow(value)) for value, w, c in used))) for i in range(len(v))]
    steps = [("Find the eigenvalues, and a vector for each one.", _stretched(ways)),
             ("Mix the start from these vectors. These are the weights.", _row(parts)),
             ("Along each vector, the motion only grows or shrinks, with e to the eigenvalue times t. Add the pieces.", _row(out))]
    return out, steps, _fate([value for value, _, _ in used], False) if used else "It never moves."


def _fate(rates: list[Expr], moves: bool) -> str:
    top = max(evalf(r) for r in rates)
    if top > 0:
        return "It gets further and further away."
    if top < 0:
        return "It goes back to zero."
    if moves:
        return "It goes round for ever." if len(rates) == 1 and is_zero(rates[0]) else "It stays in reach."
    return "It never moves." if all(is_zero(r) for r in rates) else "It settles down, but not at zero."


# --- symmetric matrices ------------------------------------------------------

def _jacobi(s: list[list[float]]) -> list[tuple[float, list[float]]]:
    """Eigenvalues and unit vectors of a symmetric matrix as decimals, the largest first."""
    n = len(s)
    a = [list(r) for r in s]
    v = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    size = _sum(e * e for r in a for e in r)
    for _ in range(60):
        if _sum(a[p][q] * a[p][q] for p in range(n) for q in range(p + 1, n)) <= 1e-30 * size:
            break
        for p in range(n):
            for q in range(p + 1, n):
                if a[p][q] == 0:
                    continue
                half = (a[q][q] - a[p][p]) / (2 * a[p][q])
                t = (1.0 if half >= 0 else -1.0) / (abs(half) + math.sqrt(half * half + 1))
                c = 1 / math.sqrt(t * t + 1)
                d = t * c
                for k in range(n):
                    a[k][p], a[k][q] = c * a[k][p] - d * a[k][q], d * a[k][p] + c * a[k][q]
                for k in range(n):
                    a[p][k], a[q][k] = c * a[p][k] - d * a[q][k], d * a[p][k] + c * a[q][k]
                for r in v:
                    r[p], r[q] = c * r[p] - d * r[q], d * r[p] + c * r[q]
    found = [(a[k][k], _forward([r[k] for r in v])) for k in range(n)]
    return sorted(found, key=lambda f: -f[0])


def _forward(w: list[float]) -> list[float]:
    """The one of the two directions whose first number is positive."""
    first = next((e for e in w if abs(e) > 1e-9), 1.0)
    return [-e for e in w] if first < 0 else w


def _spread(s: list) -> tuple[list, bool]:
    """Eigenvalues and perpendicular vectors of a symmetric matrix, the largest first, and whether they are exact.

    Exact vectors have no roots and any length. Decimal ones have the length 1.
    """
    if len(s) <= BIG and all(_fraction(e) for r in s for e in r):
        found = mx.eigen(s)
        if all(vs and _fraction(v) for v, _, vs in found):
            return [(v, _neat(w)) for v, _, vs in sorted(found, key=lambda f: -evalf(f[0])) for w in pp.straighten(vs)[0]], True
    return _jacobi([[evalf(e) for e in r] for r in s]), False


def _dec(v: float) -> tuple:
    return number_tree(_clean(v))


def _drow(w: list[float]) -> tuple:
    return ("group", "[", "]", *map(_dec, w))


def _dtable(m: list) -> tuple:
    return ("group", "[", "]", *map(_drow, m))


def _unit(w: list[Expr]) -> list[Expr]:
    size = mx.norm(w)
    return [mx.tidy(div(e, size)) for e in w]


ROUNDED = "The eigenvalues have no simple form, so these are decimals."


def spectral(m) -> tuple:
    """A symmetric matrix as Q*D*Q^T, with perpendicular unit vectors in Q."""
    m = _numbers(m)
    if any(not is_zero(sub(m[i][j], m[j][i])) for i in range(len(m)) for j in range(i)):
        raise MathDomainError("This matrix isn't symmetric.", hint="Use diagonalize, or svd, which works for every matrix.")
    found, exact = _spread(m)
    found = found[::-1]
    values, ways = [v for v, _ in found], [w for _, w in found]
    if exact:
        q, d = _table(mx.transpose([_unit(w) for w in ways])), _table(_diagonal(values))
        steps = [("The matrix is symmetric, so its eigenvectors can be chosen with right angles between them.", ("seq", *map(_row, ways)))]
    else:
        q, d = _dtable(mx.transpose(ways)), _dtable(_diagonal(values, 0.0))
        steps = [(ROUNDED, None)]
    steps += [("Divide each vector by its length. These are the columns of Q.", _is("Q", q)), ("The eigenvalues are on the diagonal of D.", _is("D", d))]
    return ("seq", q, d), steps, "Q times D times the transpose of Q is the matrix."


def quadform(e) -> tuple:
    """The symmetric matrix of an expression in which every term has the degree 2, and its signs."""
    names = letters(e) if isinstance(e, Expr) else []
    hint = "Write quadform(5x^2 + 4x*y + 2y^2)."
    if not 1 <= len(names) <= BIG:
        raise MathSyntaxError(f"This needs an expression with 1 to {BIG} letters.", hint=hint)
    m = [[mx.tidy(mul(HALF, diff(diff(e, a), b))) for b in names] for a in names]
    back = add(*(mul(m[i][j], sym(a), sym(b)) for i, a in enumerate(names) for j, b in enumerate(names)))
    if any(letters(v) for r in m for v in r) or not is_zero(sub(e, back)):
        raise MathUnsolvedError("Every term has to be a number times a square or times two letters.", hint=hint)
    found, exact = _spread(m)
    values = [evalf(v) if exact else v for v, _ in found]
    edge = 1e-9 * max(abs(v) for v in values)
    up, down = any(v > edge for v in values), any(v < -edge for v in values)
    flat = any(abs(v) <= edge for v in values)
    shown = ("group", "{", "}", *(tree_of(v) if exact else _dec(v) for v, _ in found))
    if up and down:
        note = "It's positive in some directions and negative in others: a saddle."
    elif flat:
        note = f"It's never {'negative' if up else 'positive'}, but it's 0 along a whole direction."
    else:
        note = f"It's {'positive' if up else 'negative'} everywhere except at 0."
    return m, [(f"The numbers in front of the squares go on the diagonal, in the order {', '.join(names)}. The others are split into two halves.", _table(m)), ("The eigenvalues tell the signs.", shown)], note


# --- singular values ---------------------------------------------------------

def _singular(m: list) -> tuple[list, bool, list]:
    """The eigenvalues above zero of A^T*A with their vectors, whether they are exact, and A^T*A."""
    if all(is_zero(e) for r in m for e in r):
        raise MathDomainError("This matrix has only zeros in it.")
    square = mx.mat_mul(mx.transpose(m), m)
    found, exact = _spread(square)
    return found[:len(mx.rref(m)[1])], exact, square


def _table_of_numbers(m) -> list:
    m = mx.check(m)
    _only_numbers(*m)
    return m


def _fapply(m: list, w: list[float]) -> list[float]:
    return [_sum(evalf(e) * x for e, x in zip(r, w)) for r in m]


def svd(m) -> tuple:
    """Any matrix as U*S*V^T: a turn, a stretch along the axes, and another turn."""
    m = _table_of_numbers(m)
    found, exact, square = _singular(m)
    steps = [("Multiply the transpose by the matrix. The result is symmetric.", _table(square))]
    if exact:
        values = [power(v, HALF) for v, _ in found]
        right = [_unit(w) for _, w in found]
        left = [[mx.tidy(div(mx.dot(r, w), s)) for r in m] for w, s in zip(right, values)]
        u, s, v = _table(mx.transpose(left)), _table(_diagonal(values)), _table(mx.transpose(right))
        steps.append(("Find its eigenvalues above 0. Their roots are the singular values.", ("seq", *(tree_of(v) for v, _ in found))))
    else:
        roots = [math.sqrt(v) for v, _ in found]
        right = [w for _, w in found]
        left = [[e / s for e in _fapply(m, w)] for w, s in zip(right, roots)]
        u, s, v = _dtable(mx.transpose(left)), _dtable(_diagonal(roots, 0.0)), _dtable(mx.transpose(right))
        steps += [(ROUNDED, None), ("Find its eigenvalues above 0. Their roots are the singular values.", ("seq", *(_dec(v) for v, _ in found)))]
    steps += [("The singular values go on the diagonal of S, the largest first.", _is("S", s)), ("The unit eigenvectors are the columns of V.", _is("V", v)),
              ("Use the matrix on each of them, and divide by the singular value. These are the columns of U.", _is("U", u))]
    return ("seq", u, s, v), steps, "U times S times the transpose of V is the matrix."


def lowrank(m, k) -> tuple:
    """The matrix with this rank that comes closest."""
    m = _table_of_numbers(m)
    n = int(k.args[0]) if isinstance(k, Expr) and k.kind == "n" and k.args[0].denominator == 1 else 0
    if not 1 <= n <= mx.MAX_SIZE:
        raise MathSyntaxError("The rank is a whole number, and at least 1.", hint="Write lowrank([[1, 2], [2, 3]], 1).")
    found, exact, _ = _singular(m)
    if n >= len(found):
        return m, [], f"The rank of this matrix is {len(found)}, so nothing changes."
    keep = found[:n]
    if exact:
        pieces = [[[mx.tidy(div(mul(mx.dot(r, w), e), mx.dot(w, w))) for e in w] for r in m] for _, w in keep]
        out = [[mx.tidy(add(*(p[i][j] for p in pieces))) for j in range(len(m[0]))] for i in range(len(m))]
        steps = [("These are the squares of the singular values.", ("seq", *(tree_of(v) for v, _ in found))), ("Keep only the largest ones, with these directions.", _all([_row(w) for _, w in keep]))]
        shown, value = [_table(p) for p in pieces], out
        sizes = [evalf(v) for v, _ in found]
        gone = _say(add(*(v for v, _ in found[n:])))
    else:
        parts = [[[a * e for e in w] for a in _fapply(m, w)] for _, w in keep]
        out = [[_sum(p[i][j] for p in parts) for j in range(len(m[0]))] for i in range(len(m))]
        steps = [(ROUNDED, None), ("These are the squares of the singular values.", ("seq", *(_dec(v) for v, _ in found))), ("Keep only the largest ones, with these directions.", _all([_drow(w) for _, w in keep]))]
        shown, value = [_dtable(p) for p in parts], _dtable(out)
        sizes = [v for v, _ in found]
        gone = decimal(_sum(sizes[n:]), DIGITS)
    steps.append(("For each direction, multiply the matrix by the vector, and each result by the vector's numbers, divided by the square of its length.", _all(shown)))
    if n > 1:
        steps.append(("Add these matrices.", _table(out) if exact else value))
    share = decimal(100 * _sum(sizes[:n]) / _sum(sizes), 4)
    return value, steps, f"It keeps {share}% of the sum of all squares. The squares of the gaps add up to {gone}."


def pca(points) -> tuple:
    """The directions in which a cloud of points is widest."""
    rows = _table_of_numbers(points)
    n = len(rows)
    if n < 2:
        raise MathShapeError("This needs at least two points.", hint="Write pca([1, 2], [2, 4], [3, 5]).")
    middle = [mx.tidy(div(add(*c), num(n))) for c in zip(*rows)]
    moved = [[mx.tidy(sub(e, c)) for e, c in zip(r, middle)] for r in rows]
    if all(is_zero(e) for r in moved for e in r):
        raise MathDomainError("All the points are the same, so there's no direction.")
    cov = mx.scale(div(ONE, num(n - 1)), mx.mat_mul(mx.transpose(moved), moved))
    found, exact = _spread(cov)
    found = found[:len(mx.rref(moved)[1])]
    steps = [("Find the mean of each column.", _row(middle)), ("Take it away from every point.", _table(moved)),
             (f"Multiply the transpose of this table by the table, and divide by {n - 1}. These are the variances and covariances.", _table(cov))]
    sizes = [evalf(v) if exact else v for v, _ in found]
    if exact:
        ways = [_unit(w) for _, w in found]
        value, names = ways, [(to_text(_row(w)), _say(v)) for w, (v, _) in zip(ways, found)]
        steps.append(("Find the eigenvectors, the one with the largest eigenvalue first.", ("seq", *(_row(w) for _, w in found))))
    else:
        value, names = _dtable([w for _, w in found]), [(_text(w), _clean(v)) for v, w in found]
        steps.append((ROUNDED, None))
    whole = _sum(sizes)
    table = {"head": ["direction", "variance", "share"], "rows": [[*pair, f"{decimal(100 * v / whole, 4)}%"] for pair, v in zip(names, sizes)]}
    return value, steps, f"The first direction holds {table['rows'][0][2]} of the spread.", table
