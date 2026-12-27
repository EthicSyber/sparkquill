"""Derivatives, integrals, limits, series and numeric methods. Mirrors ``web/assets/js/core/math/calculus.js``."""
from __future__ import annotations

import math
from fractions import Fraction as Q
from typing import Callable

from ..errors import MathConvergenceError, MathDomainError, MathLimitError, MathUnsolvedError
from .algebra import (NEG_INF, as_fraction, coefficients, factor_poly, poly_diff, poly_div, poly_expr, poly_mul, poly_of,
                      simplify, solve, together)
from .expr import (E, HALF, INF, MINUS, ONE, TWO, ZERO, Expr, add, compile_real, div, evalf, expand, fn, has, is_int, is_num, is_zero, letters, mul, neg,
                   num, power, same_value, split_coef, sub, subs, sym, walk)


def diff(e: Expr, x: str) -> Expr:
    """The derivative with respect to ``x``."""
    if not has(e, x):
        return ZERO
    if e.kind == "s":
        return ONE
    if e.kind == "+":
        return add(*(diff(a, x) for a in e.args))
    if e.kind == "*":
        return add(*(mul(*(f for j, f in enumerate(e.args) if j != i), diff(f, x)) for i, f in enumerate(e.args)))
    if e.kind == "^":
        b, p = e.args
        if not has(p, x):
            return mul(p, power(b, add(p, MINUS)), diff(b, x))
        if not has(b, x):
            return mul(e, fn("ln", b), diff(p, x))
        return mul(e, add(mul(diff(p, x), fn("ln", b)), mul(p, diff(b, x), power(b, MINUS))))
    a = e.args[0]
    d = diff(a, x)
    if e.name == "log":
        if has(e.args[1], x):
            return diff(div(fn("ln", a), fn("ln", e.args[1])), x)
        return div(d, mul(a, fn("ln", e.args[1])))
    square = power(a, TWO)
    outer = {
        "sin": lambda: fn("cos", a), "cos": lambda: neg(fn("sin", a)), "tan": lambda: power(fn("cos", a), num(-2)),
        "asin": lambda: power(sub(ONE, square), num(-1, 2)), "acos": lambda: neg(power(sub(ONE, square), num(-1, 2))),
        "atan": lambda: power(add(ONE, square), MINUS), "ln": lambda: power(a, MINUS),
        "sinh": lambda: fn("cosh", a), "cosh": lambda: fn("sinh", a), "tanh": lambda: power(fn("cosh", a), num(-2)),
        "asinh": lambda: power(add(square, ONE), num(-1, 2)), "acosh": lambda: power(add(square, MINUS), num(-1, 2)),
        "atanh": lambda: power(sub(ONE, square), MINUS), "abs": lambda: div(a, e),
    }.get(e.name)
    if outer is None:
        raise MathUnsolvedError(f"SparkQuill has no derivative for {e.name}.")
    return mul(outer(), d)


# --- integrals ----------------------------------------------------------------

def integrate(e: Expr, x: str) -> Expr:
    """An antiderivative, without the ``+ C``. It is checked by taking its derivative."""
    out = _integral(e, x, 0)
    if out is None:
        raise MathUnsolvedError("SparkQuill can't find this integral in exact form.", hint="With two limits, nint gives it as a decimal.")
    out = simplify(out)
    if not same_value(diff(out, x), e):
        raise MathUnsolvedError("SparkQuill can't find this integral in exact form.", hint="With two limits, nint gives it as a decimal.")
    return out


def _linear(e: Expr, x: str) -> Expr | None:
    """``a`` when ``e`` is ``a*x + b``."""
    cs = coefficients(e, x)
    return cs[1] if cs and len(cs) == 2 else None


def _table(e: Expr, x: str) -> Expr | None:
    """One function of ``a*x + b``."""
    if e.kind == "^":
        b, p = e.args
        if not has(p, x):
            a = _linear(b, x)
            if a is not None:
                if p.key == "-1":
                    return div(fn("ln", fn("abs", b)), a)
                up = add(p, ONE)
                return div(power(b, up), mul(a, up))
            if b.kind == "f" and p.key == "-2" and b.name in ("cos", "sin"):
                a = _linear(b.args[0], x)
                if a is not None:
                    tan = fn("tan", b.args[0])
                    return div(tan if b.name == "cos" else neg(power(tan, MINUS)), a)
            if p.key == "-1" and b.kind == "f" and b.name in ("cos", "sin"):
                a = _linear(b.args[0], x)
                if a is not None:
                    s, c = fn("sin", b.args[0]), fn("cos", b.args[0])
                    return div(fn("ln", fn("abs", div(add(ONE, s), c) if b.name == "cos" else div(sub(ONE, c), s))), a)
            if b.kind == "f" and b.name in ("sin", "cos") and is_int(p) and p.args[0] == 2:
                a = _linear(b.args[0], x)
                if a is not None:
                    wave = div(fn("sin", mul(TWO, b.args[0])), mul(num(4), a))
                    return add(div(sym(x), TWO), neg(wave) if b.name == "sin" else wave)
            if b.kind == "f" and b.name in ("sin", "cos") and is_int(p) and 2 < p.args[0] <= 12:
                n, u = p.args[0].numerator, b.args[0]
                other = fn("cos" if b.name == "sin" else "sin", u)
                if n % 2:  # one stays to undo the chain rule, the rest becomes the other one
                    return _integral(expand(mul(b, power(sub(ONE, power(other, TWO)), num(n // 2)))), x, 1)
                wave = fn("cos", mul(TWO, u))
                return _integral(expand(power(div(add(ONE, neg(wave) if b.name == "sin" else wave), TWO), num(n // 2))), x, 1)
            cs = poly_of(b, x)
            if cs and len(cs) == 3 and p.key == "-1/2" and cs[1] == 0:
                r = num(abs(cs[2]))
                if cs[2] < 0 and cs[0] > 0:
                    return div(fn("asin", mul(sym(x), power(div(r, num(cs[0])), HALF))), power(r, HALF))
                if cs[2] > 0:
                    return div(fn("ln", fn("abs", add(mul(power(r, HALF), sym(x)), power(b, HALF)))), power(r, HALF))
            return None
        a = _linear(p, x)
        return div(e, mul(a, fn("ln", b))) if a is not None and not has(b, x) else None
    if e.kind != "f":
        return None
    u = e.args[0]
    a = _linear(u, x)
    if a is None or (e.name == "log" and has(e.args[1], x)):
        return None
    ln = lambda v: fn("ln", fn("abs", v))  # noqa: E731
    made = {
        "sin": lambda: neg(fn("cos", u)), "cos": lambda: fn("sin", u), "tan": lambda: neg(ln(fn("cos", u))),
        "ln": lambda: sub(mul(u, fn("ln", u)), u), "log": lambda: div(sub(mul(u, fn("ln", u)), u), fn("ln", e.args[-1])),
        "sinh": lambda: fn("cosh", u), "cosh": lambda: fn("sinh", u), "tanh": lambda: fn("ln", fn("cosh", u)),
        "asin": lambda: add(mul(u, e), power(sub(ONE, power(u, TWO)), HALF)),
        "acos": lambda: sub(mul(u, e), power(sub(ONE, power(u, TWO)), HALF)),
        "atan": lambda: sub(mul(u, e), mul(HALF, fn("ln", add(ONE, power(u, TWO))))),
        "abs": lambda: div(mul(u, e), TWO),
    }.get(e.name)
    return div(made(), a) if made else None


def _integral(e: Expr, x: str, depth: int) -> Expr | None:
    if depth > 6:
        return None
    if not has(e, x):
        return mul(e, sym(x))
    if e.key == x:
        return div(power(e, TWO), TWO)
    if e.kind == "+":
        out = [_integral(t, x, depth) for t in e.args]
        return None if any(t is None for t in out) else add(*out)
    fixed = [f for f in e.args if not has(f, x)] if e.kind == "*" else []
    if fixed:
        inner = _integral(mul(*(f for f in e.args if has(f, x))), x, depth)
        return None if inner is None else mul(*fixed, inner)
    out = _table(e, x)
    if out is not None:
        return out
    out = _rational(e, x)
    if out is not None:
        return out
    # u for an inner piece whose derivative is there too
    pieces: dict[str, Expr] = {}
    for t in walk(e):
        if has(t, x) and t.key not in (x, e.key):
            pieces[t.key] = t
        for a in t.args if t.kind in "f^" else ():
            if has(a, x) and a.key != x:
                pieces[a.key] = a
    u = sym("_u")
    for t in sorted(pieces.values(), key=lambda t: (len(t.key), t.key)):
        try:
            d = diff(t, x)
            if d.key == "0":
                continue
            rest = subs(simplify(div(e, d)), {t.key: u})
            if t.kind == "^" and is_num(t.args[1]):
                continue
            if has(rest, x) and t.kind == "+":
                lead = t.args[-1]
                if lead.key == x:
                    rest = expand(subs(rest, {x: sub(u, sub(t, lead))}))
        except (MathUnsolvedError, MathDomainError, MathLimitError):
            continue
        if not has(rest, x) and has(rest, "_u") or not letters(rest):
            inner = _integral(rest, "_u", depth + 1)
            if inner is not None:
                return subs(inner, {"_u": t})
    # by parts: a polynomial, or a logarithm, times something with a known integral
    if e.kind == "*":
        for first in ("ln", "log", "asin", "acos", "atan", "poly"):
            for f in e.args:
                poly = coefficients(f, x) if first == "poly" else None
                if (first == "poly" and not poly) or (first != "poly" and not (f.kind == "f" and f.name == first)):
                    continue
                other = mul(*(g for g in e.args if g is not f))
                g = _integral(other, x, depth + 1)
                if g is None or g.key == e.key:
                    continue
                left = _integral(expand(mul(g, diff(f, x))), x, depth + 1)
                if left is not None:
                    return sub(mul(f, g), left)
        waves = [f for f in e.args if f.kind == "f" and f.name in ("sin", "cos")]
        rest = mul(*(f for f in e.args if f not in waves))
        if len(waves) == 1 and rest.kind == "^" and not has(rest.args[0], x):  # e^(ax) times a wave
            a, b = _linear(mul(rest.args[1], fn("ln", rest.args[0])), x), _linear(waves[0].args[0], x)
            if a is not None and b is not None:
                s, c = fn("sin", waves[0].args[0]), fn("cos", waves[0].args[0])
                top = sub(mul(a, s), mul(b, c)) if waves[0].name == "sin" else add(mul(a, c), mul(b, s))
                return div(mul(rest, top), add(mul(a, a), mul(b, b)))
    flat = expand(e)
    return _integral(flat, x, depth + 1) if flat.kind == "+" else None


def _rational(e: Expr, x: str) -> Expr | None:
    """Partial fractions."""
    top, low = as_fraction(e)
    a, b = poly_of(top, x), poly_of(low, x)
    if not a or not b or len(b) < 2:
        return None
    whole, a = poly_div(a, b)
    out = [mul(num(c / (k + 1)), power(sym(x), num(k + 1))) for k, c in enumerate(whole)]
    if a == [0]:
        return add(*out)
    c, fs = factor_poly(b)
    if any(len(f) > 3 for f, _ in fs) or any(len(f) == 3 and k > 1 for f, k in fs):
        return None
    # unknowns: A/(f^j) for first-degree factors, (Ax + B)/f for quadratic ones
    n = len(b) - 1
    columns, made = [], []
    for f, k in fs:
        for j in range(1, k + 1):
            rest = [c]
            for g, m in fs:
                for _ in range(m - j if g is f else m):
                    rest = poly_mul(rest, g)
            columns.append(rest)
            made.append((f, j, 0))
            if len(f) == 3:
                columns.append(poly_mul(rest, [Q(0), Q(1)]))
                made.append((f, j, 1))
    rows = [[(col[i] if i < len(col) else Q(0)) for col in columns] + [a[i] if i < len(a) else Q(0)] for i in range(n)]
    for i in range(n):  # the matrix is always invertible here
        k = next(r for r in range(i, n) if rows[r][i])
        rows[i], rows[k] = rows[k], rows[i]
        rows[i] = [v / rows[i][i] for v in rows[i]]
        for r in range(n):
            if r != i and rows[r][i]:
                rows[r] = [v - rows[r][i] * w for v, w in zip(rows[r], rows[i])]
    found = [row[-1] for row in rows]
    for i, (f, j, up) in enumerate(made):
        if up:
            continue
        fx = poly_expr(f, x)
        if len(f) == 2:
            v = num(found[i] / f[1])
            out.append(mul(v, fn("ln", fn("abs", fx))) if j == 1 else mul(v, num(1, 1 - j), power(fx, num(1 - j))))
            continue
        q, p = found[i], found[i + 1]
        d = num(4 * f[2] * f[0] - f[1] ** 2)
        out.append(mul(num(p / (2 * f[2])), fn("ln", fn("abs", fx))))
        if d.args[0] > 0:
            root = power(d, HALF)
            out.append(mul(num(2 * (q - p * f[1] / (2 * f[2]))), power(root, MINUS), fn("atan", div(poly_expr(poly_diff(f), x), root))))
        else:
            root = power(neg(d), HALF)
            s = poly_expr(poly_diff(f), x)
            out.append(mul(num(q - p * f[1] / (2 * f[2])), power(root, MINUS), fn("ln", fn("abs", div(sub(s, root), add(s, root))))))
    return add(*out)


def definite(e: Expr, x: str, a: Expr, b: Expr) -> tuple[Expr, Expr]:
    """The exact integral from ``a`` to ``b`` and the antiderivative used, checked against a numeric one."""
    f = integrate(e, x)

    def end(p: Expr, side: int) -> Expr:
        try:
            if not has(p, "#inf"):
                return subs(f, {x: p})
        except MathDomainError:  # an open end, such as ln(x) at 0
            pass
        return limit(f, x, p, side)
    ends = [end(a, 1), end(b, -1)]
    if any(has(v, "#inf") for v in ends):
        raise MathDomainError("This integral does not settle on a value: it grows without end.")
    out = simplify(sub(ends[1], ends[0]))
    if not letters(out) and not letters(a) and not letters(b) and coefficients(e, x) is None:  # a polynomial has a value everywhere
        try:
            guess = quad(compile_real(e), x, evalf(a), evalf(b))
        except (MathDomainError, MathConvergenceError):
            raise MathDomainError("The function has no value somewhere between the limits, so this integral does not exist.") from None
        if abs(guess - evalf(out)) > 1e-4 * max(1, abs(guess)):
            raise MathDomainError("The function has no value somewhere between the limits, so this integral does not exist.")
    return out, f


def quad(run: Callable[[dict], float], x: str, a: float, b: float) -> float:
    """The area under a curve as a decimal: Simpson's rule, with smaller steps where the curve bends."""
    if a == b:
        return 0.0
    if a > b:
        return -quad(run, x, b, a)
    if a == -math.inf or b == math.inf:  # squeeze the endless part into 0 to 1
        def bent(env):
            t = env[x]
            if t <= 0 or t >= 1:
                return 0.0
            if a == -math.inf and b == math.inf:
                s = 2 * t - 1
                if abs(s) >= 1:
                    return 0.0
                return run({x: s / (1 - s * s)}) * (1 + s * s) / (1 - s * s) ** 2 * 2
            v = a + t / (1 - t) if b == math.inf else b - t / (1 - t)
            return run({x: v}) / (1 - t) ** 2
        return quad(bent, x, 0.0, 1.0)
    budget = [40000]

    def f(v: float) -> float:
        budget[0] -= 1
        if budget[0] < 0:
            raise MathConvergenceError("The area does not settle on a value.")
        try:
            y = run({x: v})
        except MathDomainError:
            if v in (a, b):  # an open end, such as 1/sqrt(x) at 0
                y = run({x: v + (b - a) * (1e-12 if v == a else -1e-12)})
            else:
                raise
        if y != y or abs(y) == math.inf:
            raise MathDomainError("The function has no value there.")
        return y

    def part(lo: float, hi: float, fl: float, fm: float, fh: float, whole: float, eps: float, depth: int) -> float:
        mid = (lo + hi) / 2
        fa, fb = f((lo + mid) / 2), f((mid + hi) / 2)
        left, right = (mid - lo) / 6 * (fl + 4 * fa + fm), (hi - mid) / 6 * (fm + 4 * fb + fh)
        gap = left + right - whole
        if abs(gap) <= max(15 * eps, 1e-12 * (abs(left) + abs(right))) or depth <= 0:  # a large area can't be closer than its own figures
            if depth <= 0 and abs(gap) > 1e-6 * max(1.0, abs(whole)):
                raise MathConvergenceError("The area does not settle on a value.")
            return left + right + gap / 15
        return part(lo, mid, fl, fa, fm, left, eps / 2, depth - 1) + part(mid, hi, fm, fb, fh, right, eps / 2, depth - 1)

    parts = []
    n = 16
    for k in range(n):
        lo, hi = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
        fl, fm, fh = f(lo), f((lo + hi) / 2), f(hi)
        parts.append((lo, hi, fl, fm, fh, (hi - lo) / 6 * (fl + 4 * fm + fh)))
    eps = max(1e-11, 1e-13 * sum(abs(p[5]) for p in parts[1:-1]))  # the ends may be open, and say nothing about the size
    total = 0.0
    for p in parts:
        total += part(*p, eps, 40)
    return total


# --- limits and series --------------------------------------------------------

def limit(e: Expr, x: str, at: Expr, side: int = 0) -> Expr:
    """What ``e`` gets close to as ``x`` goes to ``at``: exact where it can be checked, or a MathUnsolvedError."""
    out = _limit(e, x, at, 0 if has(at, "#inf") else side, 0)
    if out is None:
        sides = [1 if split_coef(at)[0] > 0 else -1] if has(at, "#inf") else [side] if side else [-1, 1]
        if letters(e) == [x] and not letters(at) and not any(_near(compile_real(e), x, evalf(at), s) for s in sides):
            raise MathDomainError("There are no values close to that place, so there is no limit.")
        raise MathUnsolvedError("SparkQuill can't work out this limit.", hint="Put in values close by, or draw it.")
    if has(at, "#inf") and any(k.kind == "^" and is_num(k.args[0]) and k.args[0].args[0] < 0 and has(k.args[1], x) for k in walk(e)):
        _settles(e, x, evalf(at), out)
    return out


def _settles(e: Expr, x: str, at: float, out: Expr) -> None:
    """A negative number to a growing power changes its sign all the time, so look at even and at odd powers."""
    run = compile_real(e)
    try:
        far = [run({x: math.copysign(v, at)}) for v in (400, 401)]
        fine = not has(out, "#inf") and all(abs(y - evalf(out)) < 0.05 * max(1, abs(evalf(out))) for y in far)
    except MathDomainError:
        fine = False
    if not fine:
        raise MathDomainError("The sign keeps changing, so this doesn't get close to one number.")


def _near(run: Callable[[dict], float], x: str, at: float, side: int) -> list[float]:
    out = []
    for k in (3, 4, 5):
        v = side * 10.0 ** (k - 1) if abs(at) == math.inf else at + side * 10.0 ** -k
        try:
            out.append(run({x: v}))
        except MathDomainError:
            return []
    return out


WAVES = "This goes up and down without end, so it doesn't get close to one number."
APART = "There is no limit: the two sides go to different values."


def conjugate(e: Expr) -> Expr | None:
    """``a - b`` for ``a + b`` with a square root in it, or None."""
    if e.kind != "+":
        return None
    roots = [t for t in e.args if any(f.kind == "^" and f.args[1].key == HALF.key for f in (t.args if t.kind == "*" else (t,)))]
    rest = [t for t in e.args if t not in roots]
    if not roots or len(roots) > 2 or len(roots) == 2 and rest:
        return None
    first, second = roots if len(roots) == 2 else (roots[0], add(*rest))
    return sub(first, second) if split_coef(first)[0] > 0 else sub(second, first)


def rationalized(e: Expr) -> tuple[Expr, Expr, Expr] | None:
    """A fraction with a root above or below, made longer by the conjugate: what it was made longer with, the new top and the new bottom."""
    top, low = as_fraction(e)
    for part, other in ((top, low), (low, top)):
        c = conjugate(part)
        if c is not None:
            square = expand(mul(part, c))
            return (c, square, mul(other, c)) if part is top else (c, mul(other, c), square)
    return None


def _shortened(top: Expr, low: Expr, x: str, at: Expr) -> Expr | None:
    """The limit of a fraction of polynomials in ``x``, whatever its other letters are: both without the factor ``x - at`` they share."""
    a, b = (coefficients(subs(p, {x: add(sym(x), at)}), x) for p in (top, low))
    if a is None or b is None:
        return None
    first = [next((i for i, c in enumerate(cs) if not is_zero(simplify(c))), len(cs)) for cs in (a, b)]
    if first[0] < first[1]:
        return None
    return simplify(div(a[first[1]] if first[1] < len(a) else ZERO, b[first[1]]))


def _with_letters(e: Expr, x: str, at: Expr) -> Expr | None:
    """The limit of an expression with more letters: put the value in, if need be after making the fraction shorter."""
    try:
        return simplify(subs(e, {x: at}))
    except MathDomainError:
        pass
    top, low = as_fraction(together(e))
    out = _shortened(top, low, x, at)
    made = rationalized(div(top, low)) if out is None else None
    if made is None:
        return out
    for way in (div(made[1], made[2]), simplify(div(made[1], made[2]))):
        try:
            return simplify(subs(way, {x: at}))
        except MathDomainError:
            continue
    return None


def _at_a_gap(a: list[Q], b: list[Q], at: Q, side: int) -> Expr | None:
    """The limit of a shortened fraction of polynomials at a zero of its bottom, or None where the bottom isn't 0."""
    times = 0
    while True:
        b, rest = poly_div(b, [-at, Q(1)])
        if rest != [0]:
            break
        times += 1
    if not times:
        return None
    above = poly_div(a, [-at, Q(1)])[1][0] * rest[0] > 0
    if not side and times % 2:
        raise MathDomainError(APART)
    return INF if above == (side >= 0 or times % 2 == 0) else NEG_INF


def _wild(e: Expr, x: str, at: Expr, side: int) -> bool:
    """Whether ``e`` holds a wave whose angle grows without end."""
    for t in walk(e):
        if t.kind == "f" and t.name in ("sin", "cos", "tan") and has(t, x):
            if has(at, "#inf"):
                return True
            for s in [side] if side else [1, -1]:
                n = _near(compile_real(t.args[0]), x, evalf(at), s)
                if n and abs(n[2]) > abs(n[1]) * 1.05 > abs(n[0]) and abs(n[2]) > 3:
                    return True
    return False


def _wave_size(e: Expr, x: str, at: Expr, side: int, depth: int) -> Expr | None:
    """What the factors around a wave that never settles go to, or None when there is no such wave or it isn't a plain factor."""
    factors = e.args if e.kind == "*" else (e,)
    waves = []
    for f in factors:
        base = f.args[0] if f.kind == "^" and is_int(f.args[1]) and f.args[1].args[0] > 0 else f
        if base.kind == "f" and base.name in ("sin", "cos") and _wild(f, x, at, side):
            waves.append(f)
    rest = mul(*(f for f in factors if f not in waves))
    if not waves or _wild(rest, x, at, side):
        return None
    try:
        return _limit(rest, x, at, side, depth + 1)
    except MathDomainError:
        return INF


def _wave_limit(e: Expr, x: str, at: Expr, side: int, depth: int) -> Expr | None:
    """The limit of an expression with a wave that never settles: something squeezes it, something larger wins, or there is none."""
    if depth > 7:
        return None
    short = simplify(e)
    if not _wild(short, x, at, side):
        return _limit(short, x, at, side, depth + 1)
    for flat in (e, expand(e)):
        parts = flat.args if flat.kind == "+" else (flat,)
        wild = [t for t in parts if _wild(t, x, at, side)]
        sizes = [_wave_size(t, x, at, side, depth) for t in wild]
        if any(v is None for v in sizes):
            continue
        end = _limit(add(*(t for t in parts if t not in wild)), x, at, side, depth + 1)
        moving = [v for v in sizes if not is_zero(v)]
        if end is None or not moving or has(end, "#inf") and not any(has(v, "#inf") for v in moving):
            return end
        if len(moving) == 1 and not has(end, "#inf"):
            raise MathDomainError(WAVES)
    return None


def _exponential(e: Expr, x: str, at: Expr, side: int, depth: int) -> Expr | None:
    """The limit of ``b^f(x)``, each side on its own."""
    base, exp = e.args
    if evalf(base) <= 0:
        return None
    found = []
    for s in [side] if side or has(at, "#inf") else [-1, 1]:
        to = _limit(exp, x, at, s, depth + 1)
        if to is None:
            return None
        if not has(to, "#inf"):
            found.append(simplify(power(base, to)))
        elif evalf(base) == 1:
            found.append(ONE)
        else:
            found.append(INF if (to.key == INF.key) == (evalf(base) > 1) else ZERO)
    if any(f.key != found[0].key for f in found):
        raise MathDomainError(APART)
    return found[0]


def _race(e: Expr, x: str, up: int) -> Expr | None:
    """Far out, a power such as 2^x beats every polynomial."""
    if e.kind != "*":
        return None
    speed, rest = 0.0, []
    for f in e.args:
        steps = coefficients(f.args[1], x) if f.kind == "^" and has(f.args[1], x) and not has(f.args[0], x) else None
        if steps is None:
            rest.append(f)
        elif len(steps) != 2 or evalf(f.args[0]) <= 0:
            return None
        else:
            speed += evalf(steps[1]) * math.log(evalf(f.args[0])) * up
    top, low = as_fraction(together(mul(*rest)))
    a, b = poly_of(top, x), poly_of(low, x)
    if not a or not b or abs(speed) < 1e-9:
        return None
    if speed < 0:
        return ZERO
    return INF if (a[-1] / b[-1] > 0) == (up > 0 or (len(a) - len(b)) % 2 == 0) else NEG_INF


def _root_race(e: Expr, x: str, up: int) -> Expr | None:
    """Far out, ``ax + b`` against ``c*sqrt(dx^2 + ex + f)``: multiply by the conjugate."""
    c = conjugate(e)
    if c is None:
        return None
    # the conjugate has the same root or the opposite one
    half, root = mul(HALF, sub(e, c)), mul(HALF, add(e, c))
    if poly_of(half, x) is None:
        half, root = root, half
    line, inside = poly_of(half, x), poly_of(expand(mul(root, root)), x)
    if not line or not inside or len(line) != 2 or len(inside) != 3 or inside[2] <= 0:
        return None
    if line[1] ** 2 != inside[2]:
        return None
    top = 2 * line[0] * line[1] - inside[1]
    grows = _near(compile_real(root), x, math.inf * up, up)
    if not grows or (grows[2] > 0) == (line[1] * up > 0):  # both have the same sign, so nothing cancels
        return None
    return num(top / (2 * line[1]))


def _limit(e: Expr, x: str, at: Expr, side: int, depth: int) -> Expr | None:
    if not has(e, x):
        return e
    endless = has(at, "#inf")
    if letters(e) != [x] or letters(at):
        return None if endless else _with_letters(e, x, at)
    if not endless:
        try:
            v = simplify(subs(e, {x: at}))
            w = evalf(v)
            near = _near(compile_real(e), x, evalf(at), side or 1) + _near(compile_real(e), x, evalf(at), side or -1)
            if abs(w) != math.inf and near and all(abs(y - w) < 0.05 * max(1, abs(w)) or abs(near[2] - w) < abs(near[0] - w) for y in near):
                return v
        except (MathDomainError, MathLimitError):
            pass
    if _wild(e, x, at, side):
        return _wave_limit(e, x, at, side, depth)
    if depth < 8 and e.kind == "f" and e.name in ("atan", "tanh", "sin", "cos", "ln", "abs"):
        inner = _limit(e.args[0], x, at, side, depth + 1)
        if inner is not None and e.name in ("ln", "abs") and inner.key == INF.key:
            return INF
        if inner is not None and e.name == "ln" and is_zero(inner):
            return NEG_INF if any(_near(compile_real(e), x, evalf(at), s) for s in ([side] if side else [1 if split_coef(at)[0] > 0 else -1] if endless else [-1, 1])) else None
        if inner is not None and (not has(inner, "#inf") or e.name == "atan"):
            return fn(e.name, inner)
    if depth < 8 and e.kind == "^" and not has(e.args[0], x):
        out = _exponential(e, x, at, side, depth)
        if out is not None:
            return out
    if depth < 8 and e.kind == "*" and is_num(e.args[0]):
        inner = _limit(mul(*e.args[1:]), x, at, side, depth + 1)
        if inner is not None and has(inner, "#inf"):
            return inner if e.args[0].args[0] > 0 else neg(inner)
        return None if inner is None else mul(e.args[0], inner)
    if endless:
        up = 1 if split_coef(at)[0] > 0 else -1
        out = _race(e, x, up) or (_root_race(e, x, up) if e.kind == "+" else None)
        if out is not None:
            return out
    if depth < 8 and e.kind == "+" and endless:
        try:
            out = [_limit(t, x, at, side, depth + 1) for t in e.args]
        except MathDomainError:
            out = [None]
        if all(t is not None and not has(t, "#inf") for t in out):
            return add(*out)
        for t, end in zip(e.args, out):  # what grows fastest wins
            if end is not None and has(end, "#inf") and all(v is not None for v in out):
                share = _limit(expand(div(e, t)), x, at, side, depth + 2)
                if share is not None and is_num(share) and not is_zero(share):
                    return end if share.args[0] > 0 else neg(end)
    top, low = as_fraction(together(e))
    a, b = poly_of(top, x), poly_of(low, x)
    if a and b and endless:
        up = split_coef(at)[0] > 0
        gap = len(a) - len(b)
        if gap < 0:
            return ZERO
        if gap == 0:
            return num(a[-1] / b[-1])
        grows = (a[-1] / b[-1] > 0) == (up or gap % 2 == 0)
        return at if grows == up else neg(at)
    if a and b and is_num(at):
        out = _at_a_gap(a, b, at.args[0], side)
        return simplify(subs(div(top, low), {x: at})) if out is None else out
    run = compile_real(e)
    # L'Hopital: both parts go to 0, or both grow without end
    if depth < 5:
        parts = [top, low]
        if low.kind == "n" and e.kind == "*":
            small = [f for f in e.args if f.kind == "^" and split_coef(f.args[1])[0] < 0]
            logs = [f for f in e.args if f.kind == "f" and f.name == "ln"]
            if small:
                low = power(mul(*small), MINUS)
                parts = [mul(*(f for f in e.args if f not in small)), low]
            elif logs:
                low = power(mul(*(f for f in e.args if f not in logs)), MINUS)
                parts = [mul(*logs), low]
        if has(parts[1], x):
            s = side or (1 if endless and split_coef(at)[0] > 0 else -1 if endless else 1)
            n1, n2 = (_near(compile_real(p), x, evalf(at), s) for p in parts)
            falls = bool(n1 and n2) and all(abs(n[2]) < abs(n[0]) * 0.5 + 1e-15 and abs(n[2]) < 0.2 for n in (n1, n2))
            grow = bool(n1 and n2) and all(abs(n[2]) > abs(n[0]) + 1 for n in (n1, n2))
            if falls or grow:
                try:
                    out = _limit(simplify(div(diff(parts[0], x), diff(parts[1], x))), x, at, side, depth + 1)
                except (MathUnsolvedError, MathDomainError, MathLimitError):
                    out = None
                if out is not None:
                    return out
    if e.kind == "^" and has(e.args[1], x) and has(e.args[0], x):  # f^g is e^(g ln f)
        inner = _limit(mul(e.args[1], fn("ln", e.args[0])), x, at, side, depth + 1) if depth < 5 else None
        return None if inner is None else ZERO if inner.key == NEG_INF.key else inner if inner.key == "#inf" else power(E, inner)
    sides = [side] if side else [1 if split_coef(at)[0] > 0 else -1] if endless else [-1, 1]
    found = []
    for s in sides:
        near = _near(run, x, evalf(at), s)
        if not near:
            return None
        grows = abs(near[2]) > abs(near[1]) * 1.05 > abs(near[0]) and abs(near[2]) > 3
        if grows:
            found.append(1 if near[2] > 0 else -1)
        elif abs(near[2]) < abs(near[1]) * 0.7 < abs(near[0]) and abs(near[2]) < 0.05:
            found.append(0)
        elif abs(near[2] - near[1]) < 1e-3 * max(1, abs(near[2])):
            r = near[2]
            q = Q(r).limit_denominator(60)
            found.append(float(q) if abs(q - r) < 1e-4 else math.nan)
        else:
            return None
    if any(v != v for v in found):
        return None
    if len(found) == 2 and found[0] != found[1]:
        raise MathDomainError(APART)
    if grows:
        return INF if found[0] > 0 else NEG_INF
    return num(Q(found[0]).limit_denominator(60))


def taylor(e: Expr, x: str, at: Expr, order: int) -> Expr:
    """The Taylor polynomial up to ``(x - at)^order``."""
    if not 0 <= order <= 20:
        raise MathLimitError("The order must be from 0 to 20.")
    out = []
    d = e
    k = 1
    for n in range(order + 1):
        if n:
            d = simplify(diff(d, x))
            k *= n
        out.append(mul(num(1, k), subs(d, {x: at}), power(sub(sym(x), at), num(n)) if n else ONE))
    return add(*out)


def nsolve(e: Expr, x: str, low: float, high: float) -> float:
    """A zero between two points where the sign changes, as a decimal (halving)."""
    run = compile_real(e)
    a, b = run({x: low}), run({x: high})
    if a == 0:
        return low
    if b == 0:
        return high
    if (a > 0) == (b > 0):  # look for a change of sign in between
        n = 200
        last, at = a, low
        for k in range(1, n + 1):
            v = low + (high - low) * k / n
            try:
                y = run({x: v})
            except MathDomainError:
                continue
            if (y > 0) != (last > 0):
                low, high, a = at, v, last
                break
            last, at = y, v
        else:
            raise MathConvergenceError("The two sides don't cross between those points.", hint="Draw the equation to see where to look.")
    for _ in range(200):
        mid = (low + high) / 2
        if mid in (low, high):
            break
        y = run({x: mid})
        if y == 0:
            return mid
        if (y > 0) == (a > 0):
            low = mid
        else:
            high = mid
    if abs(run({x: low})) > 1e6:
        raise MathConvergenceError("The function jumps there instead of crossing zero.")
    return (low + high) / 2


def ode(e: Expr, x0: float, y0: float, x1: float, steps: int) -> list[tuple[float, float]]:
    """Points of the solution of ``y' = e`` from ``(x0, y0)`` to ``x1`` (Runge and Kutta's method)."""
    if not 1 <= steps <= 10000:
        raise MathLimitError("The number of steps must be from 1 to 10000.")
    run = compile_real(e)
    h = (x1 - x0) / steps
    x, y = x0, y0
    out = [(x, y)]
    for n in range(steps):
        a = run({"x": x, "y": y})
        b = run({"x": x + h / 2, "y": y + h / 2 * a})
        c = run({"x": x + h / 2, "y": y + h / 2 * b})
        d = run({"x": x + h, "y": y + h * c})
        y += h / 6 * (a + 2 * b + 2 * c + d)
        x = x0 + (n + 1) * h
        if y != y or abs(y) == math.inf:
            raise MathConvergenceError("The solution grows without end before that point.")
        out.append((x, y))
    return out


def extremes(e: Expr, x: str) -> list[tuple[Expr | float, Expr | float, str]]:
    """Where the derivative is zero: the point, the value there (floats when there is no exact one), and ``minimum``, ``maximum`` or ``flat``."""
    d = simplify(diff(e, x))
    found = solve(d, ZERO, x)
    if found.periodic or found.everything:
        raise MathUnsolvedError("There are endlessly many such points.", hint="Draw it to see them.")
    out = []
    run = compile_real(d)
    points = sorted([*((evalf(p), p) for p in found.exact), *((v, v) for v in found.rounded)], key=lambda t: t[0])
    marks = [at for at, _ in points]
    for at, p in points:
        gap = min([1.0, *(abs(at - m) for m in marks if m != at)]) / 2
        try:
            a, b = run({x: at - gap}), run({x: at + gap})
        except MathDomainError:
            a = b = 0.0
        value = simplify(subs(e, {x: p})) if isinstance(p, Expr) else evalf(e, {x: p})
        out.append((p, value, "minimum" if a < 0 < b else "maximum" if a > 0 > b else "flat"))
    return out


__all__ = ["APART", "conjugate", "definite", "diff", "extremes", "integrate", "limit", "nsolve", "ode", "quad", "rationalized", "taylor"]
