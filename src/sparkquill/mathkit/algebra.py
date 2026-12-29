"""Polynomials, factoring, simplifying and solving, with the steps written out.

Mirrors ``web/assets/js/core/math/algebra.js``. A polynomial is a list of fractions, lowest power first.
A solution set is a :class:`Solutions`; a step is ``(what was done, tree or None)``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from fractions import Fraction as Q

from ..errors import MathDomainError, MathLimitError, MathSyntaxError, MathUnsolvedError
from . import trig
from .expr import (E, HALF, I, INF, MINUS, ONE, PI, ZERO, Expr, add, as_float, compile_real, content, decimal, div, evalf, expand, fn,
                   has, is_int, is_num, is_zero, letters, mul, neg, num, parts_of, power, rebuild, same_value, split_coef, sub, subs, sym,
                   terms_of, tree_of, walk)
from .syntax import to_text

MAX_DEGREE = 12
MAX_COEF = 10 ** 12
MAX_TERMS = 24   # more than this is no help as a step


# --- polynomials --------------------------------------------------------------

def coefficients(e: Expr, x: str) -> list[Expr] | None:
    """``[c0, c1, ...]`` with ``e = c0 + c1*x + ...``, or None when ``e`` is not a polynomial in ``x``."""
    out: dict[int, list[Expr]] = {}
    e = expand(e)
    for t in e.args if e.kind == "+" else (e,):
        n = 0
        rest = []
        for f in t.args if t.kind == "*" else (t,):
            if f.key == x:
                n += 1
            elif f.kind == "^" and f.args[0].key == x and is_int(f.args[1]) and f.args[1].args[0] > 0:
                n += f.args[1].args[0].numerator
            elif has(f, x):
                return None
            else:
                rest.append(f)
        if n > 200:
            raise MathLimitError("That power is too large.")
        out.setdefault(n, []).append(mul(*rest))
    return trim([add(*out.get(k, [ZERO])) for k in range(max(out) + 1)])


def trim(p: list) -> list:
    p = list(p)
    while len(p) > 1 and (p[-1] == 0 if isinstance(p[-1], Q) else p[-1].key == "0"):
        p.pop()
    return p


def poly_of(e: Expr, x: str) -> list[Q] | None:
    """The coefficients as fractions, or None."""
    cs = coefficients(e, x)
    return [c.args[0] for c in cs] if cs is not None and all(is_num(c) for c in cs) else None


def poly_expr(p: list[Q], x: str) -> Expr:
    s = sym(x)
    return add(*(mul(num(c), power(s, num(k))) if k else num(c) for k, c in enumerate(p)))


def poly_mul(a: list[Q], b: list[Q]) -> list[Q]:
    out = [Q(0)] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] += x * y
    return trim(out)


def poly_div(a: list[Q], b: list[Q]) -> tuple[list[Q], list[Q]]:
    """Quotient and remainder."""
    if b == [0]:
        raise MathDomainError("You can't divide by zero.")
    rest = list(a)
    out = [Q(0)] * max(1, len(a) - len(b) + 1)
    while len(rest) >= len(b) and rest != [0]:
        k = len(rest) - len(b)
        c = rest[-1] / b[-1]
        out[k] = c
        for i, y in enumerate(b):
            rest[i + k] -= c * y
        rest = trim(rest[:-1] or [Q(0)])
    return trim(out), rest


def poly_gcd(a: list[Q], b: list[Q]) -> list[Q]:
    while b != [0]:
        a, b = b, poly_div(a, b)[1]
    return [c / a[-1] for c in a] if a != [0] else a


def poly_diff(p: list[Q]) -> list[Q]:
    return [c * k for k, c in enumerate(p)][1:] or [Q(0)]


def primitive(p: list[Q]) -> tuple[Q, list[Q]]:
    """The content, with the sign of the first term, and the polynomial with whole coefficients that is left."""
    top, below = 0, 1
    for c in p:
        top = math.gcd(top, c.numerator)
        below = below * c.denominator // math.gcd(below, c.denominator)
    if not top:
        return Q(1), p
    c = Q(top, below) * (-1 if p[-1] < 0 else 1)
    return c, [x / c for x in p]


def poly_roots(p: list[Q]) -> list[complex]:
    """Every root as a decimal, for a polynomial without repeated roots (Durand and Kerner's method)."""
    n = len(p) - 1
    if n < 1:
        return []
    cs = [as_float(c / p[-1]) for c in p]
    size = 1 + max(abs(c) for c in cs[:-1])
    size = min(size, 2 * max(abs(c) ** (1 / (n - k)) for k, c in enumerate(cs[:-1]))) or 1.0
    roots = []
    z = complex(size * 0.4, size * 0.9)
    turn = complex(math.cos(2.4), math.sin(2.4))
    for k in range(n):
        roots.append(z * (1 - 0.3 * k / n))
        z *= turn

    def at(v: complex) -> complex:
        out = 0j
        for c in reversed(cs):
            out = out * v + c
        return out

    for _ in range(800):
        moved = 0.0
        for i in range(n):
            d = 1 + 0j
            for j in range(n):
                if j != i:
                    d *= roots[i] - roots[j]
            if d == 0:
                d = 1e-12 + 0j
            step = at(roots[i]) / d
            roots[i] -= step
            moved = max(moved, abs(step) / (1e-9 + abs(roots[i])))
        if moved < 1e-15:
            break
    return sorted((complex(r.real, 0 if abs(r.imag) < 1e-9 * (1 + abs(r)) else r.imag) for r in roots),
                  key=lambda r: (round(r.real, 8), round(r.imag, 8)))


def _split(p: list[Q]) -> list[list[Q]]:
    """The irreducible factors of a whole, primitive polynomial without repeated ones.

    Roots are found as decimals, groups of them are multiplied to a candidate with whole coefficients, and only a
    candidate that divides evenly counts, so a factor is never wrong.
    """
    out = []
    while len(p) - 1 > 1:
        n = len(p) - 1
        if n > MAX_DEGREE or max(abs(c) for c in p) > MAX_COEF:
            raise MathLimitError("That polynomial is too large to factor.")
        roots = poly_roots(p)
        found = None
        for d in range(1, n // 2 + 1):
            for pick in _choose(n, d):
                cand = [complex(float(p[-1]))]
                for i in pick:
                    nxt = [0j] * (len(cand) + 1)
                    for k, c in enumerate(cand):
                        nxt[k + 1] += c
                        nxt[k] -= c * roots[i]
                    cand = nxt
                if any(abs(c.imag) > 0.01 or abs(c.real - math.floor(c.real + 0.5)) > 0.01 for c in cand):
                    continue
                whole = primitive([Q(math.floor(c.real + 0.5)) for c in cand])[1]
                if len(whole) - 1 == d and poly_div(p, whole)[1] == [0]:
                    found = whole
                    break
            if found:
                break
        if not found:
            break
        out.append(found)
        p = primitive(poly_div(p, found)[0])[1]
    if len(p) > 1:
        out.append(p)
    return out


def _choose(n: int, d: int):
    pick = list(range(d))
    while True:
        yield list(pick)
        i = d - 1
        while i >= 0 and pick[i] == n - d + i:
            i -= 1
        if i < 0:
            return
        pick[i] += 1
        for j in range(i + 1, d):
            pick[j] = pick[j - 1] + 1


def factor_poly(p: list[Q]) -> tuple[Q, list[tuple[list[Q], int]]]:
    """The number in front, and each irreducible factor with how often it comes."""
    c, p = primitive(p)
    if len(p) == 1:
        return c * p[0], []
    out = []
    k = 0
    while p[0] == 0:
        p = p[1:]
        k += 1
    if k:
        out.append(([Q(0), Q(1)], k))
    if len(p) > 1:
        g = poly_gcd(p, poly_diff(p))
        flat = poly_div(p, g)[0]
        n = 1
        while len(flat) > 1:  # Yun: pull the factors out by how often they come
            shared = poly_gcd(flat, g)
            alone = poly_div(flat, shared)[0]
            if len(alone) > 1:
                out += [(f, n) for f in _split(primitive(alone)[1])]
            flat, g = shared, poly_div(g, shared)[0]
            n += 1
    out.sort(key=lambda f: (len(f[0]), [abs(x) for x in reversed(f[0])], f[0]))
    return c, out


def as_fraction(e: Expr) -> tuple[Expr, Expr]:
    """``e`` as one numerator over one denominator."""
    if e.kind == "n":
        return num(e.args[0].numerator), num(e.args[0].denominator)
    if e.kind == "^" and split_coef(e.args[1])[0] < 0:
        top, low = as_fraction(power(e.args[0], neg(e.args[1])))
        return low, top
    if e.kind == "^" and is_int(e.args[1]):
        top, low = as_fraction(e.args[0])
        return power(top, e.args[1]), power(low, e.args[1])
    if e.kind == "*":
        pairs = [as_fraction(f) for f in e.args]
        return mul(*(p[0] for p in pairs)), mul(*(p[1] for p in pairs))
    if e.kind == "+":
        top, low = ZERO, ONE
        for t in e.args:
            a, b = as_fraction(t)
            if a.key == "0":
                continue
            if b.key == low.key:
                top = add(top, a)
                continue
            extra = div(b, low)  # what b has that low lacks, when it is that simple
            up, under = as_fraction(extra) if extra.kind != "+" else (b, low)
            top = add(mul(top, up), mul(a, under))
            low = mul(low, up)
        return top, low
    return e, ONE


def together(e: Expr) -> Expr:
    """One fraction, with what the top and bottom share divided out."""
    top, low = as_fraction(e)
    top, low = expand(top), expand(low)
    names = sorted({*letters(top), *letters(low)})
    if len(names) == 1 and low.kind != "n":
        a, b = poly_of(top, names[0]), poly_of(low, names[0])
        if a and b and b != [0]:
            g = poly_gcd(a, b)
            if len(g) > 1:
                a, b = poly_div(a, g)[0], poly_div(b, g)[0]
            ca, a = primitive(a)
            cb, b = primitive(b)
            c = ca / cb
            return div(mul(num(c.numerator), poly_expr(a, names[0])), mul(num(c.denominator), poly_expr(b, names[0])))
    if len(names) > 1 and top.kind == low.kind == "+" and len(top.args) + len(low.args) <= MAX_TERMS and all(k.kind in "ns+*^" for t in (top, low) for k in walk(t)):
        (c, a), (d, b) = _pieces(factor(top)), _pieces(factor(low))
        shared = _share([a, b])
        if shared:
            return div(expand(_without(c, a, shared)), expand(_without(d, b, shared)))
    return div(top, low)


def cancel_steps(e: Expr) -> tuple[list, str]:
    """How a fraction of polynomials gets shorter, and which values are left out because of it."""
    if e.kind not in "*^":
        return [], ""
    top, low = as_fraction(e)
    names = sorted({*letters(top), *letters(low)})
    if not letters(low) or not all(k.kind in "ns+*^" for t in (top, low) for k in walk(t)):
        return [], ""
    a, b = factor(top), factor(low)
    shared = _share([_pieces(a)[1], _pieces(b)[1]])
    if not shared:
        return [], ""
    steps = []
    if a.key != top.key or b.key != low.key:
        steps.append(("Factor above and below the line.", ("div", tree_of(a), tree_of(b))))
    g = mul(*(power(f, num(n)) for f, n in shared.values()))
    steps.append((f"Divide above and below by {_by(g)}.", tree_of(together(e))))
    note = ""
    if len(names) == 1:
        zeros = sorted({-p[0] / p[1] for f, _ in shared.values() if (p := poly_of(f, names[0])) and len(p) == 2})
        if zeros:
            note = f"Only where the first fraction has a value: {names[0]} can't be {' or '.join(str(z) for z in zeros)}."
    return steps, note


def factor(e: Expr) -> Expr:
    """``e`` as a product of factors that can't be split further, with whole numbers."""
    names = letters(e)
    top, low = as_fraction(e)
    if low.kind != "n" and letters(low):
        c = together(e)
        a, b = as_fraction(c)
        return div(factor(a), factor(b))
    if len(names) == 1:
        p = poly_of(e, names[0])
        if p:
            c, fs = factor_poly(p)
            return mul(num(c), *(power(poly_expr(f, names[0]), num(k)) for f, k in fs))
    return _factor_many(expand(e))


def _factor_many(e: Expr, steps: list | None = None) -> Expr:
    """Several letters: the common factor, then what whole groups share, then a form in one or two of the letters."""
    if e.kind != "+":
        return e
    shared: list[Expr] = []
    for name in letters(e):
        low = None
        for t in e.args:
            k = 0
            for f in t.args if t.kind == "*" else (t,):
                if f.key == name:
                    k = 1
                elif f.kind == "^" and f.args[0].key == name and is_int(f.args[1]):
                    k = f.args[1].args[0].numerator
            low = k if low is None else min(low, k)
        if low:
            shared.append(power(sym(name), num(low)))
    c = content(e)
    # e^x or sin(x) in every term
    more = _share([{k: v for k, v in _pieces(t)[1].items() if v[0].kind in "f^"} for t in e.args])
    out = mul(num(c), *shared, *(power(f, num(n)) for f, n in more.values()))
    rest = expand(div(e, out))
    steps = [] if steps is None else steps

    def put(say: str, now) -> None:
        steps.append((say, now if out.key == "1" else ("mul", tree_of(out), now)))

    if out.key != "1":
        steps.append((f"Take out {_by(out)}, which is in every term.", tree_of(mul(out, rest))))
    if rest.kind != "+" or not all(k.kind in "ns+*^" for k in walk(rest)) or len(rest.args) > MAX_TERMS:
        return mul(out, rest)
    if len(letters(rest)) == 1 and poly_of(rest, letters(rest)[0]):
        found = factor(rest)
        if found.key != rest.key:
            steps.append(("Factor what is left.", tree_of(mul(out, found))))
        return mul(out, found)
    names = letters(rest)
    for name in names:
        groups = _groups(rest, name)
        if groups:
            g, left, raw = groups
            put(f"Group the terms by {name}, and factor each group.", raw)
            steps.append((f"Every group has {_by(g)}, so take it out.", tree_of(mul(out, g, left))))
            a, b = factor(g), factor(left)
            whole = mul(out, a, b)
            if a.key != g.key or b.key != left.key:
                steps.append(("Factor what is left.", tree_of(whole)))
            return whole
    found = _in_two_letters(rest, names)
    if found is None:
        for name in names:
            cs = coefficients(rest, name)
            if cs and len(cs) == 3:
                d = _exact_root(expand(sub(mul(cs[1], cs[1]), mul(num(4), cs[2], cs[0]))))
                if d is not None and is_num(cs[2]):
                    x = sym(name)
                    two = mul(num(2), cs[2])
                    l1, l2 = expand(add(mul(two, x), cs[1], neg(d))), expand(add(mul(two, x), cs[1], d))
                    k1, k2 = content(l1), content(l2)
                    k = k1 * k2 / (4 * cs[2].args[0])
                    found = mul(num(k), expand(mul(num(1 / k1), l1)), expand(mul(num(1 / k2), l2)))
                    break
    if found is None:
        return mul(out, rest)
    whole = mul(out, found)
    ts = terms_of(rest)
    a, b = (_exact_root(ts[0]), _exact_root(neg(ts[1]))) if len(ts) == 2 else (None, None)
    say = f"Factor it like a polynomial in {names[0]}, with the other letters as numbers."
    if a is not None and b is not None:
        say = f"This is a difference of squares, of {_by(a)} and {_by(b)}."
    elif len(ts) == 3 and found.kind == "^":
        say = "This is a square: two squares, and twice their product in the middle."
    steps.append((say, tree_of(whole)))
    return whole


def _pieces(e: Expr) -> tuple[Expr, dict[str, tuple[Expr, int]]]:
    """A factored product as its number and its other factors with their exponents. ``y - x`` counts as ``-(x - y)``."""
    front, out = ONE, {}
    for f in e.args if e.kind == "*" else (e,):
        base, n = (f.args[0], f.args[1].args[0].numerator) if f.kind == "^" and is_int(f.args[1]) and f.args[1].args[0] > 0 else (f, 1)
        if base.kind == "n":
            front = mul(front, f)
            continue
        if base.kind == "+" and split_coef(terms_of(base)[0])[0] < 0:
            base = expand(neg(base))
            front = mul(front, num((-1) ** n))
        out[base.key] = (base, out.get(base.key, (base, 0))[1] + n)
    return front, out


def _share(parts: list[dict]) -> dict[str, tuple[Expr, int]]:
    """The factors that all of them have."""
    return {k: (f, min(p[k][1] for p in parts)) for k, (f, _) in parts[0].items() if all(k in p for p in parts)}


def _without(front: Expr, part: dict, shared: dict) -> Expr:
    return mul(front, *(power(f, num(n - shared.get(k, (f, 0))[1])) for k, (f, n) in part.items()))


def _groups(e: Expr, name: str):
    """What every coefficient of ``name`` shares, what is left without it, and the sorted sum. None when they share nothing."""
    cs = coefficients(e, name)
    if not cs or len(cs) < 2:
        return None
    x = sym(name)
    factored = [(k, factor(c)) for k, c in reversed(list(enumerate(cs))) if c.key != "0"]
    parts = [_pieces(f) for _, f in factored]
    shared = _share([p[1] for p in parts])
    if not shared:
        return None
    g = mul(*(power(f, num(n)) for f, n in shared.values()))
    left = expand(add(*(mul(_without(front, part, shared), power(x, num(k))) for (k, _), (front, part) in zip(factored, parts))))
    return g, left, ("add", *(tree_of(mul(power(x, num(k)), f)) for k, f in factored))


def _in_two_letters(e: Expr, names: list[str]) -> Expr | None:
    """``x^3 - y^3``: two letters, and the same degree in every term. It's a polynomial in one letter in disguise."""
    if len(names) != 2:
        return None
    x, y = names
    degrees = {sum(f.args[1].args[0].numerator if f.kind == "^" else int(f.kind == "s") for f in (t.args if t.kind == "*" else (t,)))
               for t in e.args if all(f.kind != "^" or is_int(f.args[1]) for f in (t.args if t.kind == "*" else (t,)))}
    p = poly_of(subs(e, {y: ONE}), x)
    if len(degrees) != 1 or not p or expand(sub(_two(p, x, y, max(degrees)), e)).key != "0":
        return None
    c, fs = factor_poly(p)
    if len(fs) == 1 and fs[0][1] == 1:
        return None
    return mul(num(c), *(power(_two(f, x, y, len(f) - 1), num(k)) for f, k in fs))


def _two(p: list[Q], x: str, y: str, degree: int) -> Expr:
    return add(*(mul(num(c), power(sym(x), num(k)), power(sym(y), num(degree - k))) for k, c in enumerate(p) if c))


def factor_steps(e: Expr) -> list:
    """How ``e`` is factored. Empty when it is factored already, or can't be."""
    names = letters(e)
    done = factor(e)
    if done.key == e.key or not names or letters(as_fraction(e)[1]):
        return []
    flat = expand(e)
    start = [] if flat.key == e.key or flat.key == done.key else [("Multiply out and collect like terms.", tree_of(flat))]
    if len(names) == 1:
        p = poly_of(e, names[0])
        steps = poly_factor_steps(p, names[0]) if p else []
    else:
        steps = []
        _factor_many(flat, steps)
    return start + steps if steps else []


def poly_factor_steps(p: list[Q], x: str) -> list:
    """The school way to factor a polynomial in one letter."""
    fs = factor_poly(p)[1]
    if len(p) > 1 + MAX_DEGREE or not fs:
        return []
    k = next(i for i, c in enumerate(p) if c)
    c, rest = primitive(p[k:])
    front = mul(num(c), power(sym(x), num(k)))
    steps: list = []
    if len(rest) < 2:
        return []
    done: list[list[Q]] = []
    todo = [rest]

    def put(say: str, raw=None) -> None:
        others = [front, *(poly_expr(f, x) for f in (*done, *todo))]
        if raw is None:
            steps.append((say, tree_of(mul(*others))))
            return
        t = mul(*others)
        steps.append((say, raw if t.key == "1" else ("mul", tree_of(t), raw)))

    if front.key == "-1":
        put("Take out -1, so that the first term is positive.")
    elif front.kind == "n" and c.denominator > 1:
        put(f"Take out {_by(front)}, so that only whole numbers are left.")
    elif front.key != "1":
        put(f"Take out {_by(front)}, which is in every term.")
    while todo:
        q = todo.pop(0)
        found = _split_once(q, x)
        if found is None:
            done.append(q)
            continue
        lines, new = found
        for say, raw in lines[:-1]:
            put(say, raw)
        todo = new + todo
        put(lines[-1][0])
    return steps


def _exact(q: Q, n: int) -> Q | None:
    """The whole number whose power is ``q``."""
    r = power(num(abs(q)), num(1, n))
    return None if not is_int(r) or q < 0 and n % 2 == 0 else r.args[0] * (-1 if q < 0 else 1)


def _split_once(q: list[Q], x: str) -> tuple[list, list[list[Q]]] | None:
    """One step of factoring: the lines to say, the last one without a tree, and the pieces."""
    fs = factor_poly(q)[1]
    if len(fs) == 1 and fs[0][1] == 1:
        return None
    n = len(q) - 1
    a, c = q[-1], q[0]

    def at(h: int, top: Q, low: Q) -> list[Q]:
        return [low, *[Q(0)] * (h - 1), top]

    def by(p: list[Q]) -> str:
        return _by(poly_expr(p, x))

    def grouped(h: int, g: list[Q], one: Q, two: Q):
        """``one*x^h*(g) + two*(g)``"""
        inner = tree_of(poly_expr(g, x))
        last = ("mul", ("num", str(abs(two))), inner)
        return ("add", ("mul", tree_of(poly_expr(at(h, one, Q(0)), x)), inner), ("neg", last) if two < 0 else last)

    h = n // 2 if n % 2 == 0 and not any(v for i, v in enumerate(q) if i not in (0, n // 2, n)) else 0
    if h:
        b = q[h]
        root = _exact(b * b - 4 * a * c, 2)
        if root is not None:
            u = by(at(h, Q(1), Q(0)))
            if not b:
                one, two = _exact(a, 2), _exact(-c, 2)
                return [(f"This is a difference of squares, of {by(at(h, one, Q(0)))} and {two}.", None)], [at(h, one, two), at(h, one, -two)]
            if not root:
                one, two = _exact(a, 2), _exact(c, 2)
                f = at(h, one, two if b > 0 else -two)
                return [(f"This is a square: {by(at(h, one, Q(0)))} and {two} are squared, and the middle is twice their product.", None)], [f, f]
            r, s = (b + root) / 2, (b - root) / 2
            if abs(r) < abs(s):
                r, s = s, r
            read = f"Read it as a quadratic in {u}. " if h > 1 else ""
            if a == 1:
                return [(f"{read}Two numbers with the product {c} and the sum {b}: {r} and {s}.", None)], [at(h, Q(1), r), at(h, Q(1), s)]
            k1, g = primitive(at(h, a, r))
            k2 = s / g[-1]
            middle = [tree_of(poly_expr(at(k, v, Q(0)), x)) for k, v in ((n, a), (h, r), (h, s))]
            return [(f"{read}Two numbers with the product {a}*({c}) = {a * c} and the sum {b}: {r} and {s}. Split the middle term with them.",
                     ("add", *middle, tree_of(num(c)))),
                    ("Take out what each pair shares.", grouped(h, g, k1, k2)),
                    (f"Both parts have {by(g)}, so take it out.", None)], [g, at(h, k1, k2)]
    if n % 3 == 0 and not any(q[1:-1]):
        one, two = _exact(a, 3), _exact(c, 3)
        if one is not None and two is not None:
            h = n // 3
            kind = "sum" if two > 0 else "difference"
            return [(f"This is a {kind} of cubes, of {by(at(h, one, Q(0)))} and {abs(two)}.", None)], [
                at(h, one, two), [two * two, *[Q(0)] * (h - 1), -one * two, *[Q(0)] * (h - 1), one * one]]
    if n == 3 and all(q) and q[3] * q[0] == q[2] * q[1]:
        k1, g = primitive([q[2], q[3]])
        k2 = q[1] / g[1]
        return [("Group the terms in pairs, and take out what each pair shares.", grouped(2, g, k1, k2)),
                (f"Both parts have {by(g)}, so take it out.", None)], [g, [k2, Q(0), k1]]
    lines = [f for f, _ in fs if len(f) == 2]
    if lines:
        f = min(lines, key=lambda f: (f[1], abs(f[0]), f[0]))
        return [(f"{x} = {-f[0] / f[1]} makes it 0, so {by(f)} is a factor. Divide by it.", None)], [f, poly_div(q, f)[0]]
    return [("No whole number and no fraction makes it 0, but it still splits.", None)], [f for f, k in fs for _ in range(k)]


def _exact_root(e: Expr) -> Expr | None:
    """``s`` with ``s^2 = e``, when it is a polynomial."""
    if e.key == "0":
        return ZERO
    if e.kind != "+":
        s = power(e, HALF)
        parts = [f.args[0] if f.kind == "f" and f.name == "abs" else f for f in (s.args if s.kind == "*" else (s,))]
        return None if any(f.kind == "f" or f.kind == "^" and not is_int(f.args[1]) or f.key == "#i" for f in parts) else mul(*parts)
    names = letters(e)
    cs = coefficients(e, names[0]) if names else None
    if cs and len(cs) == 3:
        a, c = _exact_root(cs[2]), _exact_root(cs[0])
        if a is not None and c is not None:
            for sign in (c, neg(c)):
                s = add(mul(a, sym(names[0])), sign)
                if expand(sub(mul(s, s), e)).key == "0":
                    return s
    return None


# --- simplify -----------------------------------------------------------------

def _size(e: Expr) -> int:
    return len(to_text(tree_of(e)))


def _map(e: Expr, change) -> Expr:
    if e.kind in ("n", "s", "c"):
        return change(e)
    return change(rebuild(e, [_map(a, change) for a in e.args]))


def squares(e: Expr, one: str, other: str) -> Expr:
    """``sin(a)^2`` as ``1 - cos(a)^2``, or the other way round."""
    def change(x: Expr) -> Expr:
        if x.kind == "^" and x.args[0].kind == "f" and x.args[0].name == one and is_int(x.args[1]) and x.args[1].args[0] >= 2:
            k = x.args[1].args[0].numerator
            a = x.args[0].args[0]
            return mul(power(x.args[0], num(k % 2)), power(sub(ONE, power(fn(other, a), num(2))), num(k // 2)))
        return x
    return expand(_map(expand(e), change))


def _without_turns(e: Expr) -> Expr:
    """``sin(pi - x)`` as ``sin(x)``: half and quarter turns next to a letter leave the brackets."""
    if e.kind != "f" or e.name not in ("sin", "cos", "tan") or e.args[0].kind != "+":
        return e
    for t in e.args[0].args:
        c, rest = split_coef(t)
        if rest.key != "#pi" or (2 * c).denominator != 1:
            continue
        a = sub(e.args[0], t)
        quarters = int(2 * c) % 4
        if e.name == "tan":
            return neg(power(fn("tan", a), MINUS)) if quarters % 2 else fn("tan", a)
        if e.name == "cos":  # a quarter turn ahead of the sine
            quarters = (quarters + 1) % 4
        turned = fn("cos" if quarters % 2 else "sin", a)
        return neg(turned) if quarters >= 2 else turned
    return e


def simplify(e: Expr) -> Expr:
    """The shortest of the forms SparkQuill knows how to write ``e`` in."""
    if has(e, "#i"):
        try:
            re, im = parts_of(e)
            return add(re, mul(im, power(num(-1), HALF)))
        except (MathDomainError, MathLimitError):
            pass
    names = {f.name for f in walk(e) if f.kind == "f"}
    if names & {"sin", "cos", "tan"}:
        if names & {"asin", "acos", "atan"}:
            e = _map(e, trig.without_inverse)
        e = _map(e, _without_turns)
    best = e
    forms = [lambda: expand(e), lambda: together(e)]
    if e.kind != "n" and not letters(e):
        forms.append(lambda: _clear_root(e))
    if names & {"sin", "cos"}:
        def quotient(x: Expr) -> Expr:
            if x.kind != "*":
                return x
            for f in x.args:
                if f.kind == "f" and f.name == "sin":
                    cos = power(fn("cos", f.args[0]), MINUS)
                    if any(g.key == cos.key for g in x.args):
                        return mul(*(g for g in x.args if g.key not in (f.key, cos.key)), fn("tan", f.args[0]))
            return x
        forms += [lambda: squares(e, "sin", "cos"), lambda: squares(e, "cos", "sin"), lambda: _map(e, quotient)]
    if names & {"tan"}:
        forms.append(lambda: expand(_map(e, lambda x: div(fn("sin", x.args[0]), fn("cos", x.args[0])) if x.kind == "f" and x.name == "tan" else x)))
    if trig.has_angles(e):
        forms.append(lambda: trig.shorter(e))
    if names & {"ln", "log"}:
        forms += [lambda: _map(expand(e), _join_logs), lambda: _map(e, _change_base), lambda: _map(e, _whole_front)]
    if len(letters(e)) == 1 and not names:
        forms.append(lambda: factor(e))
    for make in forms:
        try:
            f = make()
        except (MathDomainError, MathLimitError):
            continue
        if _size(f) < _size(best):
            best = f
    return best


def _clear_root(e: Expr) -> Expr:
    """``1/(1 + sqrt(2))`` without the root below the line."""
    top, low = as_fraction(e)
    low = expand(low)
    if low.kind == "+" and len(low.args) == 2:
        other = add(low.args[0], neg(low.args[1]))
        flat = expand(mul(low, other))
        if flat.kind == "n" and flat.key != "0":
            return expand(div(expand(mul(top, other)), flat))
    return e


def log_parts(t: Expr) -> tuple[Q, Expr, Expr] | None:
    """The number in front, the base and what is inside, for a term such as ``3 log(x, 2)``."""
    c, f = split_coef(t)
    if f.kind != "f" or f.name not in ("ln", "log"):
        return None
    return c, E if f.name == "ln" else f.args[1], f.args[0]


def _join_logs(x: Expr) -> Expr:
    if x.kind != "+":
        return x
    groups: dict[str, list] = {}
    rest = []
    for t in x.args:
        p = log_parts(t)
        if p:
            groups.setdefault(p[1].key, []).append((t, p))
        else:
            rest.append(t)
    for g in groups.values():
        rest.append(fn("log", mul(*(power(a, num(c)) for _, (c, _, a) in g)), g[0][1][1]) if len(g) > 1 else g[0][0])
    return add(*rest)


def _whole_front(x: Expr) -> Expr:
    """``ln(4)/2`` is ``ln(2)``."""
    p = log_parts(x) if x.kind == "*" else None
    if not p or p[0].denominator == 1 or p[2].kind != "n":
        return x
    a = power(p[2], num(1, p[0].denominator))
    return mul(num(p[0].numerator), fn("log", a, p[1])) if a.kind == "n" else x


def _change_base(x: Expr) -> Expr:
    """``ln(8)/ln(2)`` is the logarithm of 8 with the base 2."""
    if x.kind != "*":
        return x
    for low in x.args:
        if low.kind == "^" and low.args[1].key == "-1" and (b := log_parts(low.args[0])) and b[0] == 1 and not letters(b[2]) and evalf(b[2]) != 1:
            for top in x.args:
                a = log_parts(top)
                if a and a[0] == 1 and a[1].key == b[1].key:
                    return mul(*(t for t in x.args if t is not low and t is not top), fn("log", a[2], b[2]))
    return x


def split_logs(e: Expr) -> tuple[Expr, list]:
    """``ln(x^2/y)`` as ``2 ln(x) - ln(y)``, and the steps. It is true where every piece is above zero."""
    def pieces(x: Expr) -> Expr:
        p = log_parts(x) if x.kind == "f" else None
        if not p:
            return x
        top, low = as_fraction(p[2])
        parts = [(f, 1) for f in (top.args if top.kind == "*" else (top,))] + [(f, -1) for f in (low.args if low.kind == "*" else (low,))]
        return add(*(mul(num(s), fn("log", f, p[1])) for f, s in parts if f.key != "1"))

    def fronts(x: Expr) -> Expr:
        p = log_parts(x) if x.kind == "f" else None
        return mul(p[2].args[1], fn("log", p[2].args[0], p[1])) if p and p[2].kind == "^" else x

    one = _map(e, pieces)
    two = expand(_map(one, fronts))
    steps = []
    if one.key != e.key:
        steps.append(("A product becomes a sum, and a quotient becomes a difference.", tree_of(one)))
    if two.key != one.key:
        steps.append(("An exponent comes to the front.", tree_of(two)))
    return two, steps


def join_logs(e: Expr) -> tuple[Expr, list]:
    """``2 ln(x) - ln(y)`` as ``ln(x^2/y)``, and the steps."""
    e = expand(e)
    parts = [(t, log_parts(t)) for t in (e.args if e.kind == "+" else (e,))]
    into = [t if not p or abs(p[0]) == 1 else mul(num(1 if p[0] > 0 else -1), fn("log", power(p[2], num(abs(p[0]))), p[1])) for t, p in parts]
    out = _join_logs(e) if len(parts) > 1 else add(*into)
    steps = []
    if any(p and abs(p[0]) != 1 for _, p in parts):
        steps.append(("A number in front goes into the exponent.", tree_of(add(*into))))
    if len(parts) > 1 and out.key != e.key:
        steps.append(("A sum becomes a product, and a difference becomes a quotient.", tree_of(out)))
    return out, steps


# --- solving ------------------------------------------------------------------

@dataclass
class Solutions:
    """What solves an equation or inequality in one letter."""

    letter: str
    exact: list[Expr] = field(default_factory=list)
    rounded: list[float] = field(default_factory=list)   # found as decimals only
    ranges: list[tuple[Expr, Expr, bool, bool]] | None = None   # low, high, low counts, high counts
    side: tuple[str, Expr] | None = None   # an inequality with more letters: the sign, and what stands on the other side
    everything: bool = False
    periodic: bool = False   # an answer has a whole number n in it
    every: bool = False   # complex numbers count as well
    same: bool = False   # both sides are equal wherever they have a value
    complex: list[tuple[float, float]] = field(default_factory=list)   # rounded ones: real part, imaginary part
    start: str = ""   # what stood on the left when the right side was 0
    steps: list[tuple[str, tuple | None]] = field(default_factory=list)

    def tree(self):
        x = ("sym", self.letter)
        if self.everything:
            return ("word", "all real numbers")
        if self.side:
            return ("rel", self.side[0], x, tree_of(self.side[1]))
        if self.ranges is not None:
            if not self.ranges:
                return ("word", "no solution")
            gaps = self.gaps() if self.same else []
            if gaps:
                return gaps[0] if len(gaps) == 1 else ("and", *gaps)
            out = [range_tree(x, *r) for r in self.ranges]
            return out[0] if len(out) == 1 else ("or", *out)
        out = [("rel", "=", x, tree_of(e)) for e in self.exact]
        out += [("rel", "=", x, number_tree(decimal(v))) for v in self.rounded]
        out += [("rel", "=", x, complex_tree(*v)) for v in self.complex]
        if not out:
            return ("word", "no solution")
        return out[0] if len(out) == 1 else ("or", *out)

    def gaps(self) -> list:
        """``x != 2`` and so on when the ranges are all numbers but a few, else nothing."""
        rs = self.ranges
        if self.everything or not rs or len(rs) < 2 or rs[0][0].key != NEG_INF.key or rs[-1][1].key != "#inf" or any(a[1].key != b[0].key for a, b in zip(rs, rs[1:])):
            return []
        return [("rel", "!=", ("sym", self.letter), tree_of(r[1])) for r in rs[:-1]]


def number_tree(text: str):
    """A decimal such as ``-1.5`` or ``2e-7`` as a tree."""
    if text == "undefined":
        return ("word", text)
    if text[0] == "-":
        return ("neg", number_tree(text[1:]))
    if "e" in text:
        a, b = text.split("e")
        return ("mul", ("num", a), ("pow", ("num", "10"), number_tree(b)))
    return ("const", "inf") if text == "inf" else ("num", text)


def complex_tree(re: float, im: float):
    """Two decimals as ``1.5 - 2i``."""
    text = decimal(abs(im))
    size = ("const", "i") if text == "1" else ("mul", number_tree(text), ("const", "i"))
    size = ("neg", size) if im < 0 else size
    return ("add", number_tree(decimal(re)), size) if abs(re) > 1e-9 * abs(im) else size


def _end_tree(e: Expr):
    """An end that was found as a decimal is shown as one."""
    if is_num(e) and e.args[0].denominator > 10 ** 6:
        text = decimal(evalf(e))
        if Q(text) == e.args[0]:
            return number_tree(text)
    return tree_of(e)


def range_tree(x, low: Expr, high: Expr, low_in: bool, high_in: bool):
    a, b = _end_tree(low), _end_tree(high)
    if low.key == high.key:
        return ("rel", "=", x, a)
    if low.key == NEG_INF.key:
        return ("rel", "<=" if high_in else "<", x, b)
    if high.key == "#inf":
        return ("rel", ">=" if low_in else ">", x, a)
    return ("rel", f"{'<=' if low_in else '<'} {'<=' if high_in else '<'}", a, x, b)


NEG_INF = neg(INF)
_FLIP = {"<": ">", ">": "<", "<=": ">=", ">=": "<="}


def merge_ranges(rs: list) -> list:
    """Ranges in order, with the ones that touch joined."""
    rs = sorted(rs, key=lambda r: (evalf(r[0]), not r[2]))
    out: list = []
    for r in rs:
        if out:
            a = out[-1]
            gap = evalf(r[0]) - evalf(a[1])
            if gap < 0 or (gap == 0 and (a[3] or r[2])):
                later = evalf(r[1]) - evalf(a[1])
                if later > 0 or (later == 0 and r[3]):
                    out[-1] = (a[0], r[1], a[2], r[3])
                continue
        out.append(r)
    return out


def share_ranges(a: list, b: list) -> list:
    """What two lists of ranges have in common."""
    out = []
    for p in a:
        for q in b:
            dl, dh = evalf(p[0]) - evalf(q[0]) if p[0].key != q[0].key else 0, evalf(p[1]) - evalf(q[1]) if p[1].key != q[1].key else 0
            low, li = (p[0], p[2]) if dl > 0 else (q[0], q[2]) if dl < 0 else (p[0], p[2] and q[2])
            high, hi = (p[1], p[3]) if dh < 0 else (q[1], q[3]) if dh > 0 else (p[1], p[3] and q[3])
            gap = evalf(high) - evalf(low) if high.key != low.key else 0
            if gap > 0 or (gap == 0 and li and hi):
                out.append((low, high, li, hi))
    return out


def equation(left: Expr, right: Expr, op: str = "="):
    return ("rel", op, tree_of(left), tree_of(right))


def _by(c: Expr) -> str:
    return to_text(tree_of(c))


def _brackets(t: Expr) -> tuple[Expr, list[Expr]] | None:
    """A product as what stands in front and its brackets, a power of a bracket written out. None when it isn't that simple."""
    front, sums = [], []
    for f in t.args if t.kind == "*" else (t,):
        base, n = (f.args[0], f.args[1].args[0]) if f.kind == "^" and f.args[0].kind == "+" and is_int(f.args[1]) else (f, 1)
        if expand(base).key != base.key or n > 6:
            return None
        if n < 0:
            return None
        if base.kind == "+":
            sums += [base] * int(n)
        else:
            front.append(f)
    return mul(*front), sorted(sums, key=lambda s: (len(s.key), s.key))


def expand_steps(e: Expr) -> list:
    """How the brackets in ``e`` are multiplied out: every single product first, then the like terms. Empty when there is nothing to show."""
    done = expand(e)
    parts = [_brackets(t) for t in terms_of(e)]
    if any(p is None for p in parts) or not any(p[1] for p in parts):
        return []
    if len(parts) > 1:
        raw = [k for t in terms_of(e) for k in terms_of(expand(t))]
        if len(raw) > MAX_TERMS:
            return []
        steps = [("Multiply out each product.", _sum(raw))]
        if len(raw) != len(terms_of(done)):
            steps.append(("Collect like terms.", tree_of(done)))
        return _in_order(steps, done)
    front, rest = parts[0]
    if len(rest) > 3 and len(terms_of(rest[0])) == 2 and len({s.key for s in rest}) == 1:
        return _in_order(_binomial_steps(front, rest[0], len(rest)), done)
    steps = []

    def put(say: str, *now) -> None:
        fs = [*([] if front.key == "1" else [tree_of(front)]), *now, *(tree_of(s) for s in rest)]
        steps.append((say, fs[0] if len(fs) == 1 else ("mul", *fs)))

    if len(rest) != len({s.key for s in rest}):
        put("Write the power as a product.")
    now, rest = rest[0], rest[1:]
    while rest:
        raw = [mul(a, b) for a in terms_of(now) for b in terms_of(rest[0])]
        now, rest = add(*raw), rest[1:]
        if len(raw) > MAX_TERMS or any(t.kind == "+" for t in raw) or expand(now).key != now.key:
            return []
        put("Multiply every term of one bracket by every term of the other.", _sum(raw))
        if len(raw) != len(terms_of(now)):
            put("Collect like terms.", tree_of(now))
    if front.key != "1":
        raw = [mul(front, t) for t in terms_of(now)]
        say = f"Multiply every term by {_by(front)}."
        front = ONE
        put(say, _sum(raw))
    return _in_order(steps, done)


def _binomial_steps(front: Expr, base: Expr, n: int) -> list:
    """A high power of two terms with a row of Pascal's triangle."""
    a, b = terms_of(base)
    row = [math.comb(n, k) for k in range(n + 1)]

    def term(k: int):
        fs = [("num", str(row[k]))] if row[k] > 1 else []
        for f, m in ((a, n - k), (b, k)):
            if m and f.key != "1":
                fs.append(tree_of(f) if m == 1 else ("pow", tree_of(f), ("num", str(m))))
        return fs[0] if len(fs) == 1 else ("mul", *fs) if fs else ("num", "1")

    raw = [mul(num(row[k]), power(a, num(n - k)), power(b, num(k))) for k in range(n + 1)]
    steps = [(f"Row {n} of Pascal's triangle is {', '.join(map(str, row))}. The powers of {_by(a)} go down from {n}, and the powers of {_by(b)} go up from 0.",
              ("add", *(term(k) for k in range(n + 1)))), ("Work out each term.", _sum(raw))]
    if front.key != "1":
        steps.append((f"Multiply every term by {_by(front)}.", _sum([mul(front, t) for t in raw])))
    return steps


def _in_order(steps: list, done: Expr) -> list:
    """The steps, ending with the result as it is written."""
    last = tree_of(done)
    if to_text(steps[-1][1]) != to_text(last):
        if len(terms_of(done)) < 3:
            steps[-1] = (steps[-1][0], last)
        else:
            steps.append(("Put the terms in order.", last))
    return steps


def _sum(ts: list[Expr]):
    return tree_of(ts[0]) if len(ts) == 1 else ("add", *(tree_of(t) for t in ts))


def division_steps(p: list[Q], q: list[Q], x: str) -> list:
    """Long division, one line for each term of the quotient."""
    whole, rest = poly_div(p, q)
    if len(p) < len(q) or sum(1 for c in whole if c) > MAX_TERMS:
        return []
    steps = []
    left, by = list(p), poly_expr(q, x)
    for k in range(len(whole) - 1, -1, -1):
        if not whole[k]:
            continue
        t = poly_expr([Q(0)] * k + [whole[k]], x)
        lead, first = poly_expr([Q(0)] * (len(q) - 1 + k) + [whole[k] * q[-1]], x), poly_expr([Q(0)] * (len(q) - 1) + [q[-1]], x)
        take = poly_mul([Q(0)] * k + [whole[k]], q)
        left = trim([c - (take[i] if i < len(take) else 0) for i, c in enumerate(left)])
        steps.append((f"{_by(lead)} divided by {_by(first)} is {_by(t)}. Subtract {_by(t)} times the divisor, which is {_by(poly_expr(take, x))}. This is left:",
                      tree_of(poly_expr(left, x))))
    product = ("mul", tree_of(by), tree_of(poly_expr(whole, x)))
    steps.append(("Check: the divisor times the quotient, plus the remainder, is what you started with.",
                  ("rel", "=", tree_of(poly_expr(p, x)), product if rest == [0] else ("add", product, tree_of(poly_expr(rest, x))))))
    return steps


def linear_steps(left: Expr, right: Expr, x: str, op: str = "=") -> list | None:
    """The school way to solve an equation or inequality of the first degree with plain numbers."""
    a, b = poly_of(left, x), poly_of(right, x)
    if not a or not b or a[2:] != b[2:]:
        return None
    flip = _FLIP
    steps = []
    s = sym(x)

    def put(text: str) -> None:
        steps.append((text, equation(poly_expr(a, x), poly_expr(b, x), op)))

    if poly_expr(a, x).key != left.key or poly_expr(b, x).key != right.key:
        put("Multiply out the brackets and collect like terms.")
    same = [Q(0), Q(0), *a[2:]]
    a, b = [*a, Q(0)][:2], [*b, Q(0)][:2]
    if len(same) > 2:
        put(f"{_by(poly_expr(same, x))} is on both sides, so take it away.")
    low = 1
    for c in (*a, *b):
        low = low * c.denominator // math.gcd(low, c.denominator)
    if low > 1 and (a[1].denominator > 1 or b[1].denominator > 1) and (a[0] or b[1]):
        a, b = [c * low for c in a], [c * low for c in b]
        put(f"Multiply both sides by {low} to clear the fractions.")
    if b[1]:
        if not a[1] and not a[0]:
            a, b = b, a
            op = flip.get(op, op)
            put("Swap the sides.")
        else:
            c = b[1]
            a, b = [a[0], a[1] - c], [b[0], Q(0)]
            put(f"{'Subtract' if c > 0 else 'Add'} {_by(mul(num(abs(c)), s))} {'from' if c > 0 else 'to'} both sides.")
    if not a[1]:
        return steps
    if a[0]:
        c = a[0]
        a, b = [Q(0), a[1]], [b[0] - c, Q(0)]
        put(f"{'Subtract' if c > 0 else 'Add'} {_by(num(abs(c)))} {'from' if c > 0 else 'to'} both sides.")
    c = a[1]
    if c != 1:
        turned = c < 0 and op in flip
        a, b = [Q(0), Q(1)], [b[0] / c, Q(0)]
        if turned:
            op = flip[op]
        more = " A negative number turns the sign around." if turned else ""
        if abs(c.numerator) == 1 and c.denominator > 1:
            put(f"Multiply both sides by {_by(num(1 / c))}.{more}")
        else:
            put(f"Divide both sides by {_by(num(c))}.{more}")
    return steps


def chain_steps(low: Expr, middle: Expr, high: Expr, ops: list[str], x: str) -> list | None:
    """``-3 <= 2x + 1 < 7``, solved in all three parts at once."""
    ends, m = [poly_of(low, x), poly_of(high, x)], poly_of(middle, x)
    if ops[0][0] != ops[1][0] or ops[0][0] not in "<>" or not m or len(m) != 2 or any(e is None or len(e) > 1 for e in ends):
        return None
    a, b = (e[0] if e else Q(0) for e in ends)
    steps = []

    def put(text: str) -> None:
        steps.append((text, ("rel", " ".join(ops), tree_of(num(a)), tree_of(poly_expr(m, x)), tree_of(num(b)))))

    if poly_expr(m, x).key != middle.key:
        put("Multiply out the brackets and collect like terms.")
    if m[0]:
        c = m[0]
        a, b, m = a - c, b - c, [Q(0), m[1]]
        put(f"{'Subtract' if c > 0 else 'Add'} {_by(num(abs(c)))} {'from' if c > 0 else 'to'} all three parts.")
    c = m[1]
    if c != 1:
        a, b, m = a / c, b / c, [Q(0), Q(1)]
        if c < 0:
            ops = [_FLIP[op] for op in ops]
        more = " A negative number turns the signs around." if c < 0 else ""
        put(f"Multiply all three parts by {_by(num(1 / c))}.{more}" if abs(c.numerator) == 1 and c.denominator > 1 else f"Divide all three parts by {_by(num(c))}.{more}")
    if ops[0][0] == ">":
        a, b, ops = b, a, [_FLIP[ops[1]], _FLIP[ops[0]]]
        put("Read it from the smaller number to the larger one.")
    return steps


def pick_letter(e: Expr, wanted: str | None = None) -> str:
    names = letters(e)
    if wanted:
        return wanted
    if len(names) == 1:
        return names[0]
    if "x" in names:
        return "x"
    if not names:
        return "x"
    raise MathSyntaxError("There are several letters.", hint="Say which one to solve for, such as solve(a*b = c, b).")


def solve(left: Expr, right: Expr, x: str | None = None) -> Solutions:
    """Every real solution of ``left = right``, exactly where that is possible."""
    f = sub(left, right)
    x = pick_letter(f, x)
    out = Solutions(x)
    d = expand(f)
    if not has(d, x):
        if has(f, x) and not is_zero(d):
            out.steps.append((f"Every {x} cancels out.", equation(d, ZERO)))
        out.everything = is_zero(d)
        if out.everything:
            _always_equal(left, right, x, out)
        else:
            out.steps.append(("What is left is never true.", None))
        return out
    lines = linear_steps(left, right, x)
    if lines is not None:
        p = poly_of(d, x)
        out.exact = [num(-p[0] / p[1])]
        out.steps = lines
        return out
    if trig.has_angles(d) and trig.is_nothing(f):
        _always_equal(left, right, x, out)
        return out
    if trig.has_angles(d) and trig.equation_answers(left, right, x, out):
        out.exact, dropped = trig.tidy_families([trig.tidy_line(e) for e in out.exact], f, x, lambda e: _fits(left, right, x, e))
        if dropped:
            out.steps.append(("Leave out the angles where a side has no value.", out.tree()))
        elif out.exact and out.steps[-1][1] != out.tree():
            out.steps.append((f"So these are all values of {x}.", out.tree()))
        return out
    same = _same_base(left, right, x, out) if has(left, x) and has(right, x) else None
    if same:
        inner = solve(*same, x)
        inner.steps = out.steps + inner.steps
        return inner
    cleared = _clear_fractions(left, right, x, out)
    if cleared:
        a, b = cleared
        if a.key == b.key:
            _always_equal(left, right, x, out)
            return out
        inner = solve(a, b, x)
        out.steps += inner.steps
        for e in inner.exact:
            if _fits(left, right, x, e):
                out.exact.append(e)
            else:
                out.steps.append((f"{x} = {_by(e)} makes a denominator 0, so it is left out.", None))
        out.rounded = [v for v in inner.rounded if _fits_float(left, right, x, v)]
        return out
    if _log_equation(left, right, x, out) or _two_bases(left, right, x, out):
        return out
    top, low = as_fraction(f)
    if has(low, x):
        top, low = as_fraction(together(f)) if len(letters(f)) == 1 else (top, low)
        out.steps.append(("Bring everything to one side, over one denominator.", equation(div(top, low), ZERO)))
        out.steps.append(("A fraction is zero when its top is zero.", equation(expand(top), ZERO)))
    p = None if has(low, x) else poly_of(d, x)
    if p and len(p) == 3:
        found = _one_square(left, right, x, out)
        if found is not None:
            out.exact = found
            return out
    if p and right.key != "0" and any(p[1:-1]):
        if p[-1] < 0:  # the other side is the better one to bring it to
            d = top = expand(neg(d))
        out.steps.append(("Bring everything to one side.", equation(d, ZERO)))
    if right.key == "0":
        out.start = left.key
    once = None if has(low, x) or poly_of(top, x) is not None or coefficients(top, x) else _in_one_place(left, right, x)
    found = _undo(*once, x, out, 0) if once else _zeros(top, x, out)
    for e in found:
        if has(e, "#i"):
            continue
        if not _fits(left, right, x, e):
            out.steps.append((f"{x} = {_by(e)} does not work in the original equation, so it is left out.", None))
        elif all(k.key != e.key for k in out.exact):
            out.exact.append(e)
    out.exact.sort(key=lambda e: (evalf(e), e.key) if not letters(e) else (math.inf, e.key))
    if out.periodic:
        out.exact = [trig.tidy_line(e) for e in out.exact]
    if out.periodic and len(out.exact) > 1:
        fewer, _ = trig.tidy_families(out.exact, f, x, lambda e: _fits(left, right, x, e))
        if len(fewer) < len(out.exact):
            out.exact = fewer
            out.steps.append(("Angles that are half a turn apart go on one line.", out.tree()))
    out.rounded = sorted(v for v in out.rounded if _fits_float(left, right, x, v))
    return out


def _log_equation(left: Expr, right: Expr, x: str, out: Solutions) -> bool:
    """Solve an equation where every ``x`` is inside a logarithm, when these can be put together into one."""
    if not any(t.kind == "f" and t.name in ("ln", "log") and has(t, x) for t in walk(sub(left, right))) or _in_one_place(left, right, x):
        return False
    logs, rest, base = [], ZERO, None
    for t in _terms(expand(sub(left, right))):
        p = log_parts(t)
        k = 1
        if p and p[1].kind == "n":
            b, k = _root_base(p[1].args[0])
            p = (p[0] / k, num(b), p[2])
        if p and (p[1].key == E.key or p[1].kind == "n") and (has(t, x) or base is None or base.key == p[1].key):
            logs.append(p)
            if has(t, x):
                if has(p[1], x) or base is not None and base.key != p[1].key:
                    return False
                base = p[1]
        elif has(t, x):
            return False
        else:
            rest = sub(rest, t)
    if base is None:
        return False
    for c, b, a in logs:
        if b.key != base.key:
            rest = sub(rest, mul(num(c), fn("log", a, b)))
    logs = [p for p in logs if p[1].key == base.key]
    size = math.lcm(*(c.denominator for c, _, _ in logs))
    if max(abs(c * size) for c, _, _ in logs) > 12:
        return False
    top = mul(*(power(a, num(c * size)) for c, _, a in logs if c > 0))
    low = mul(*(power(a, num(-c * size)) for c, _, a in logs if c < 0))
    rest = simplify(mul(num(size), rest))
    if not has(top, x):
        top, low, rest = low, top, simplify(neg(rest))
    say = out.steps.append
    if size > 1:
        say((f"Multiply both sides by {size}, and write every logarithm with the base {_by(base)}.", None))
    if rest.key == "0":
        if low.key != "1":
            both = equation(fn("log", top, base), fn("log", low, base))
            if both != equation(left, right):
                say(("Put the logarithms on each side together.", both))
            say(("The logarithms are equal, so what is inside is equal, too.", equation(top, low)))
        else:
            say(("Put the logarithms together.", equation(fn("log", top, base), ZERO)))
            say(("Only the logarithm of 1 is 0.", equation(top, ONE)))
        a, b = top, low
    else:
        whole = div(top, low)
        if not letters(whole) and evalf(whole) <= 0:
            say((f"No {x} makes everything inside the logarithms larger than 0.", None))
            return True
        if len(logs) > 1:
            say(("Put the logarithms together.", equation(fn("log", whole, base), rest)))
        value = power(base, rest)
        say((f"Raise {_by(base)} to both sides.", equation(div(top, low), value)))
        a, b = top, mul(value, low)
        if low.key != "1":
            say((f"Multiply both sides by {_by(low)}.", equation(a, b)))
    inner = solve(a, b, x)
    if inner.periodic:
        raise MathUnsolvedError("SparkQuill has no exact method for this equation.", hint="Try nsolve, or draw it.")
    out.steps += [s for s in inner.steps if s[1] != out.steps[-1][1]]
    if inner.everything or inner.same:
        out.steps = []
        _always_equal(left, right, x, out)
        return True
    inside = [t.args[0] for t in (*walk(left), *walk(right)) if t.kind == "f" and t.name in ("ln", "log") and has(t, x)]
    for e in inner.exact:
        if letters(e) or all(evalf(subs(t, {x: e})) > 1e-12 for t in inside):
            out.exact.append(e)
        else:
            say((f"{x} = {_by(e)} is left out: it would need the logarithm of a number that is not above 0.", None))
    out.rounded = [v for v in inner.rounded if all(evalf(t, {x: v}) > 1e-9 for t in inside)]
    return True


def _terms(e: Expr) -> tuple[Expr, ...]:
    return e.args if e.kind == "+" else (e,)


def _two_bases(left: Expr, right: Expr, x: str, out: Solutions) -> bool:
    """Solve ``5 * 2^x = 3^(x + 1)``: one product of powers on each side, with ``x`` in the exponents only."""
    f = sub(left, right)
    if letters(f) != [x] or _in_one_place(left, right, x) or not any(t.kind == "^" and has(t.args[1], x) for t in walk(f)):
        return False
    if left.kind == "+" or right.kind == "+" or right.key == "0":
        ts = _terms(expand(f))
        if len(ts) != 2:
            return False
        left, right = ts[0], neg(ts[1])
        if split_coef(left)[0] < 0:
            left, right = neg(left), neg(right)
    sides = []
    for side in (left, right):
        total = ZERO
        for t in side.args if side.kind == "*" else (side,):
            if has(t, x):
                if t.kind != "^" or has(t.args[0], x):
                    return False
                total = add(total, mul(t.args[1], fn("ln", t.args[0])))
            elif evalf(t) <= 0:
                return False
            else:
                total = add(total, fn("ln", t))
        sides.append(total)
    cs = coefficients(expand(sub(*sides)), x)
    if not cs or len(cs) != 2 or abs(evalf(cs[1])) < 1e-12:
        return False
    a, b = simplify(cs[1]), simplify(neg(cs[0]))
    if evalf(a) < 0:
        a, b = simplify(neg(cs[1])), simplify(cs[0])
    out.steps.append(("Take the logarithm of both sides, and bring the exponents to the front.", equation(*sides)))
    out.steps.append((f"Bring everything with {x} to one side.", equation(mul(sym(x), a), b)))
    e = div(b, a)
    out.steps.append((f"Divide both sides by {_by(a)}.", equation(sym(x), e)))
    out.exact = [e]
    return True


def all_zeros(left: Expr, right: Expr, x: str | None = None) -> tuple[Solutions, str]:
    """Every solution of a polynomial equation, complex ones included, and a note on those that count more than once."""
    d = expand(sub(left, right))
    x = pick_letter(d, x)
    p = poly_of(d, x)
    if p is None:
        raise MathUnsolvedError("This needs a polynomial with numbers, such as x^3 - 8.")
    if len(p) < 2:
        raise MathUnsolvedError("A number on its own has no zeros to look for." if p and p[0] else "Here, every number is a zero.")
    out = Solutions(x, every=True)
    if right.key == "0":
        out.start = left.key
    else:
        out.steps.append(("Bring everything to one side.", equation(d, ZERO)))
    found = _solve_poly(p, x, out)
    out.exact = sorted({e.key: e for e in found}.values(), key=lambda e: (has(e, "#i"), *(round(evalf(simplify(v)), 9) for v in parts_of(e))))
    out.rounded.sort()
    more = [f"The factor {to_text(tree_of(poly_expr(f, x)))} is there {'twice' if k == 2 else f'{k} times'}, so {'its zero counts' if len(f) == 2 else 'each of its zeros counts'} "
            f"{'twice' if k == 2 else f'{k} times'}." for f, k in factor_poly(p)[1] if k > 1]
    return out, " ".join(more)


def _in_one_place(left: Expr, right: Expr, x: str) -> tuple[Expr, Expr] | None:
    """The side with the only ``x`` first, when there is one."""
    counts = [sum(1 for t in walk(e) if t.key == x) for e in (left, right)]
    return (left, right) if counts == [1, 0] else (right, left) if counts == [0, 1] else None


def _always_equal(left: Expr, right: Expr, x: str, out: Solutions) -> None:
    """Both sides are the same: every number solves it, if both sides have a value there."""
    try:
        marks = borders((left, right), x) if letters(add(left, right)) == [x] else []
    except (MathDomainError, MathLimitError, MathUnsolvedError):
        marks = []
    if any(letters(e) for e, _ in marks):  # it repeats forever
        marks = []
    runs = [compile_real(side) for side in (left, right)]

    def has_value(v: float) -> bool:
        try:
            return all(y == y for y in (run({x: v}) for run in runs))
        except MathDomainError:
            return False

    ranges = _ranges(sorted(((e, may and _fits(left, right, x, e)) for e, may in marks), key=lambda m: evalf(m[0])), has_value)
    if not marks or len(ranges) == 1 and ranges[0][0].key == NEG_INF.key and ranges[0][1].key == "#inf":
        out.everything = True
        broken = trig.has_angles(add(left, right)) and (trig.may_break(left) or trig.may_break(right))
        out.steps.append(("Both sides are equal wherever they have a value." if broken else "Both sides are always equal.", None))
        return
    out.everything, out.same, out.ranges = False, True, ranges
    out.steps.append(("Both sides are equal wherever they have a value.", None))


def _clear_fractions(left: Expr, right: Expr, x: str, out: Solutions) -> tuple[Expr, Expr] | None:
    """Both sides times the common denominator, when there is an ``x`` below a line and nothing but polynomials."""
    if letters(sub(left, right)) != [x]:
        return None
    sides, common, size = [], [Q(1)], 1
    for side in (left, right):
        parts = []
        for t in side.args if side.kind == "+" else (side,):
            top, low = as_fraction(t)
            p, q = poly_of(expand(top), x), poly_of(expand(low), x)
            if p is None or not q or q == [0]:
                return None
            c, q = primitive(q)
            p = [k / c for k in p]
            common = primitive(poly_mul(common, poly_div(q, poly_gcd(common, q))[0]))[1]
            for k in p:
                size = size * k.denominator // math.gcd(size, k.denominator)
            parts.append((p, q))
        sides.append(parts)
    if len(common) == 1:
        return None
    zeros = solve(poly_expr(common, x), ZERO, x)
    bad = [_by(e) for e in zeros.exact] + [decimal(v) for v in zeros.rounded]
    if bad:
        out.steps.append((f"{x} can't be {' or '.join(bad)}, because a denominator would be 0.", None))
    both = []
    for parts in sides:
        total = ZERO
        for p, q in parts:
            total = add(total, poly_expr([k * size for k in poly_mul(p, poly_div(common, q)[0])], x))
        both.append(expand(total))
    by = mul(num(size), factor(poly_expr(common, x)))
    out.steps.append((f"Multiply both sides by the common denominator, {to_text(tree_of(by))}.", equation(*both)))
    return both[0], both[1]


def _fits(left: Expr, right: Expr, x: str, e: Expr) -> bool:
    if has(e, "#i"):
        return False
    try:
        a, b = subs(left, {x: e}), subs(right, {x: e})
        if letters(e):
            return True if letters(e) != ["n"] else same_value(subs(a, {"n": num(2)}), subs(b, {"n": num(2)}))
        return same_value(a, b) and not has(a, "#i")
    except MathDomainError:
        return False


def _has_value(left: Expr, right: Expr, x: str, e: Expr) -> bool:
    try:
        return not any(has(subs(side, {x: e}), "#i") for side in (left, right))
    except MathDomainError:
        return False


def _fits_float(left: Expr, right: Expr, x: str, v: float) -> bool:
    try:
        a, b = evalf(left, {x: v}), evalf(right, {x: v})
        return abs(a - b) <= 1e-6 * max(1.0, abs(a), abs(b))
    except MathDomainError:
        return False


def _zeros(f: Expr, x: str, out: Solutions) -> list[Expr]:
    """What makes ``f`` zero, as it stands or as a product."""
    steps, rounded = len(out.steps), len(out.rounded)
    try:
        return _solve_zero(f, x, out, 0)
    except MathUnsolvedError:
        g = factor(f) if letters(f) == [x] else f
        if g.kind != "*" or g.key == f.key:
            raise
        del out.steps[steps:], out.rounded[rounded:]
        out.steps.append(("Factor it.", equation(g, ZERO)))
        return _solve_zero(g, x, out, 0)


def _solve_zero(f: Expr, x: str, out: Solutions, depth: int) -> list[Expr]:
    """What makes ``f`` zero. Decimals go into ``out.rounded``."""
    if depth > 6:
        raise MathUnsolvedError("SparkQuill has no exact method for this equation.", hint="Try nsolve, or draw it.")
    p = poly_of(f, x)
    if p:
        return _solve_poly(p, x, out)
    cs = coefficients(f, x)
    if cs and len(cs) == 2:
        turn = not letters(cs[1]) and evalf(cs[1]) < 0
        e = simplify(div(expand(cs[0]), expand(neg(cs[1])))) if turn else simplify(div(expand(neg(cs[0])), cs[1]))
        out.steps.append((f"Get {x} on its own.", equation(sym(x), e)))
        return [e]
    if cs and len(cs) == 3:
        return _quadratic(cs[2], cs[1], cs[0], x, out)
    if f.kind == "*":
        found = []
        out.steps.append(("A product is zero when one of its factors is zero.", None))
        for g in f.args:
            if has(g, x):
                found += _solve_zero(g.args[0] if g.kind == "^" and is_num(g.args[1]) else g, x, out, depth + 1)
        return found
    # x in one place only: undo what is done to it, from the outside in
    if sum(1 for t in walk(f) if t.key == x) == 1:
        return _undo(f, ZERO, x, out, depth)
    cases = _abs_cases(f, x, out)
    if cases:
        found = []
        for g in cases:
            if has(g, x):
                found += _solve_zero(g, x, out, depth + 1)
            elif is_zero(g):
                raise MathUnsolvedError("This equation is true for a whole range of numbers.", hint="Draw both sides to see where they meet.")
        return found
    # 4^x and 2^x are powers of the same number
    powers = [t for t in walk(f) if t.kind == "^" and has(t.args[1], x) and t.args[0].kind == "n" and t.args[0].args[0] > 0]
    roots = {_root_base(t.args[0].args[0])[0] for t in powers}
    if len(roots) == 1 and len({t.args[0].key for t in powers}) > 1:
        root = num(roots.pop())
        g = _map(f, lambda e: power(root, expand(mul(num(_root_base(e.args[0].args[0])[1]), e.args[1])))
                 if e.kind == "^" and has(e.args[1], x) and e.args[0].kind == "n" and e.args[0].args[0] > 0 else e)
        if g.key != f.key:
            out.steps.append((f"Write every power with the base {_by(root)}.", equation(g, ZERO)))
            return _solve_zero(g, x, out, depth + 1)
    # 3^(x + 1) is 3 * 3^x
    def split(e: Expr) -> Expr:
        if e.kind != "^" or e.args[1].kind != "+" or not has(e.args[1], x) or has(e.args[0], x):
            return e
        still, moving = _split_exponent(e, x)
        return mul(power(e.args[0], still), power(e.args[0], moving))

    g = expand(_map(f, split))
    if g.key != f.key:
        out.steps.append(("A sum in an exponent is a product of powers.", equation(g, ZERO)))
        return _solve_zero(g, x, out, depth + 1)
    # the same piece everywhere: solve for the piece first
    for t in sorted({t.key: t for t in walk(f) if t.kind in "f^" and has(t, x)}.values(), key=lambda t: (-len(t.key), t.key)):
        u = sym("u")
        g = subs(f, {t.key: u})
        if t.kind == "^" and not is_num(t.args[1]):  # e^(2x) is (e^x)^2
            still, moving = _split_exponent(t, x)
            t = power(t.args[0], moving)
            if t.kind != "^" or any((_ratio(power(e.args[0], _split_exponent(e, x)[1]), t) or Q(1)).denominator != 1 for e in walk(f) if e.kind == "^" and has(e.args[1], x)):
                continue

            def swap(e: Expr) -> Expr:
                if e.kind != "^" or not has(e.args[1], x):
                    return e
                still, moving = _split_exponent(e, x)
                k = _ratio(power(e.args[0], moving), t)
                return mul(power(e.args[0], still), power(u, num(k))) if k else e

            g = _map(f, swap)
        if t.kind == "^" and is_num(t.args[1]) and t.args[1].args[0].denominator > 1:
            if t.args[0].key == x:
                q = math.lcm(*(e.args[1].args[0].denominator for e in walk(f) if e.kind == "^" and is_num(e.args[1]) and e.args[0].key == x))
                g = _map(f, lambda e: power(u, num(e.args[1].args[0] * q)) if e.kind == "^" and is_num(e.args[1]) and e.args[0].key == x else e)
                g = expand(subs(g, {x: power(u, num(q))}))
                t = power(sym(x), num(1, q))
            elif t.args[1].key == "1/2":
                g = _isolate_root(f, t, x, out)
                if g is not None:
                    return _solve_zero(g, x, out, depth + 1)
                continue
        if not has(g, x) and has(g, "u"):
            out.steps.append((f"Write u for {_by(t)}.", equation(g, ZERO)))
            inner = Solutions("u")
            found = []
            for v in _solve_zero(expand(g), "u", inner, depth + 1):
                if not has(v, "#i"):
                    out.steps.append((f"u = {_by(v)}, so:", equation(t, v)))
                    found += _undo(t, v, x, out, depth + 1)
            if inner.rounded:
                raise MathUnsolvedError("SparkQuill has no exact method for this equation.", hint="Try nsolve, or draw it.")
            return found
    top, low = as_fraction(together(f))
    if has(low, x) and not (top.key == f.key):
        return _solve_zero(expand(top), x, out, depth + 1)
    raise MathUnsolvedError("SparkQuill has no exact method for this equation.", hint="Try nsolve, or draw it.")


def _abs_cases(f: Expr, x: str, out: Solutions) -> list[Expr]:
    """``|a| = |b|``, or an absolute value next to another x: the two equations without that absolute value."""
    found = {t.key: t for t in walk(f) if t.kind == "f" and t.name == "abs" and has(t, x)}
    if not found:
        return []
    if f.kind == "+" and len(f.args) == 2:
        (c, a), (d, b) = (split_coef(t) for t in f.args)
        if c == -d and a.key in found and b.key in found:
            a, b = a.args[0], b.args[0]
            out.steps.append(("Two absolute values are equal when what is inside is the same or opposite.", ("or", equation(a, b), equation(a, neg(b)))))
            return [expand(sub(a, b)), expand(add(a, b))]
    t = min(found.values(), key=lambda t: (-len(t.key), t.key))
    if not has(subs(f, {t.key: sym("u")}), x):
        return []
    cases = [expand(subs(f, {t.key: a})) for a in (t.args[0], neg(t.args[0]))]
    out.steps.append((f"{_by(t)} is what is inside or its opposite, so there are two cases.", ("or", *(equation(g, ZERO) for g in cases))))
    return cases


def _isolate_root(f: Expr, root: Expr, x: str, out: Solutions) -> Expr | None:
    """``a*sqrt(u) + b = 0`` squared: ``a^2*u - b^2``."""
    cs = coefficients(subs(f, {root.key: sym("u")}), "u")
    if not cs or len(cs) != 2:
        return None
    side = expand(div(neg(cs[0]), cs[1])) if is_num(cs[1]) else None
    if side is not None:
        out.steps.append(("Get the root on its own.", equation(root, side)))
    g = sub(expand(mul(cs[1], cs[1], root.args[0])), expand(mul(cs[0], cs[0])))
    g = expand(g)
    p = poly_of(g, x)
    if p and p[-1] < 0:
        g = neg(g)
    out.steps.append(("Square both sides. This can add answers that don't work, so check at the end.", equation(expand(g), ZERO)))
    return expand(g)


def _split_exponent(e: Expr, x: str) -> tuple[Expr, Expr]:
    """The exponent of ``b^(2x + 1)`` as the part without ``x`` and the part with it."""
    parts = _terms(expand(e.args[1]))
    return add(*(t for t in parts if not has(t, x))), add(*(t for t in parts if has(t, x)))


def _ratio(e: Expr, t: Expr) -> Q | None:
    if e.args[0].key != t.args[0].key:
        return None
    a, b = split_coef(e.args[1]), split_coef(t.args[1])
    return a[0] / b[0] if a[1].key == b[1].key else None


def _solve_poly(p: list[Q], x: str, out: Solutions) -> list[Expr]:
    if len(p) == 1:
        return []
    if len(p) == 2:
        e = num(-p[0] / p[1])
        out.steps.append((f"Get {x} on its own.", equation(sym(x), e)))
        return [e]
    c, fs = factor_poly(p)
    if len(p) == 3 and (p[0] and not p[1] or len(fs) == 1 and fs[0][1] == 1):
        return _quadratic(num(p[2]), num(p[1]), num(p[0]), x, out)
    if len(fs) > 1 or fs[0][1] > 1:
        whole = mul(num(c), *(power(poly_expr(f, x), num(k)) for f, k in fs))
        if whole.key != out.start:
            how = poly_factor_steps(p, x)
            out.steps += [(say, ("rel", "=", t, ("num", "0"))) for say, t in how] if how else [("Factor it.", equation(whole, ZERO))]
        out.steps.append(("A product is zero when one of its factors is zero.",
                          ("or", *(equation(poly_expr(f, x), ZERO) for f, _ in fs)) if len(fs) > 1 else equation(poly_expr(fs[0][0], x), ZERO)))
    found = []
    for f, _ in fs:
        if len(f) == 2:
            found.append(num(-f[0] / f[1]))
        elif len(f) == 3:
            found += _quadratic(num(f[2]), num(f[1]), num(f[0]), x, out)
        else:
            found += _solve_high(f, x, out)
    return found


def _solve_high(f: list[Q], x: str, out: Solutions) -> list[Expr]:
    """An irreducible factor of degree 3 or more."""
    n = len(f) - 1
    step = math.gcd(*(k for k, c in enumerate(f) if c and k))
    if step == n:  # a*x^n + c
        v = -f[0] / f[-1]
        if out.every and n < 5:
            return _all_roots(v, n, x, out)
        if n % 2 == 0 and v < 0 and not out.every:
            return []
        if out.every:
            return _as_decimals(f, out)
        r = power(num(v), num(1, n))
        out.steps.append((f"Take the {ordinal(n)} root of both sides.", equation(power(sym(x), num(n)), num(v))))
        return [r] if n % 2 else [neg(r), r]
    if step > 1 and n // step == 2 and not (out.every and (step > 2 or f[step] ** 2 < 4 * f[0] * f[n])):  # a quadratic in x^step
        out.steps.append((f"This is a quadratic in {x}^{step}.", equation(poly_expr(f, x), ZERO)))
        found = []
        for v in _quadratic(num(f[2 * step]), num(f[step]), num(f[0]), f"{x}^{step}", out):
            if not out.every and (has(v, "#i") or step % 2 == 0 and evalf(v) < 0):
                continue
            r = power(v, num(1, step)) if step % 2 or evalf(v) >= 0 else mul(I, simplify(power(expand(neg(v)), HALF)))
            found += [r] if step % 2 else [neg(r), r]
        return found
    return _as_decimals(f, out)


def _as_decimals(f: list[Q], out: Solutions) -> list[Expr]:
    out.steps.append(("There is no short exact answer, so the solutions are found as decimals.", None))
    roots = poly_roots(f)
    out.rounded += [r.real for r in roots if r.imag == 0]
    if out.every:
        out.complex += [(r.real, r.imag) for r in roots if r.imag]
    return []


def _all_roots(v: Q, n: int, x: str, out: Solutions) -> list[Expr]:
    """The three solutions of ``x^3 = v``, or the four of ``x^4 = v``."""
    out.steps.append((f"Get the {'cube' if n == 3 else 'fourth power'} on its own.", equation(power(sym(x), num(n)), num(v))))
    r = power(num(abs(v)), num(1, n))
    if n == 3:
        r = r if v > 0 else neg(r)
        side = mul(num(1, 2), power(num(3), HALF), I)
        out.steps.append((f"One solution is the cube root. For the other two, multiply it by {_by(add(num(-1, 2), side))} and {_by(add(num(-1, 2), neg(side)))}, because the cube of both is 1.", None))
        return [r, *(simplify(expand(mul(r, add(num(-1, 2), s)))) for s in (side, neg(side)))]
    if v > 0:
        out.steps.append(("One solution is the fourth root. For the others, multiply it by i again and again, because i^4 is 1.", None))
        return [r, neg(r), mul(r, I), neg(mul(r, I))]
    out.steps.append(("The fourth power of 1 + i is -4. So take the fourth root of a quarter of the size, times 1 + i, and multiply by i again and again.", None))
    s = simplify(power(num(-v / 4), num(1, 4)))
    return [add(mul(a, s), mul(b, s, I)) for a in (ONE, MINUS) for b in (ONE, MINUS)]


def ordinal(n: int) -> str:
    return {2: "square", 3: "cube", 4: "fourth", 5: "fifth", 6: "sixth", 7: "seventh", 8: "eighth", 9: "ninth"}.get(n, f"{n}th")


def _one_square(left: Expr, right: Expr, x: str, out: Solutions) -> list[Expr] | None:
    """``2(x - 3)^2 + 1 = 19``: with x in one square only, take the root instead of multiplying out. None for anything else."""
    if has(right, x):
        left, right = right, left
    if has(right, x) or right.kind != "n":
        return None
    parts = left.args if left.kind == "+" else (left,)
    inside = [t for t in parts if has(t, x)]
    if len(inside) != 1 or any(t.kind != "n" for t in parts if not has(t, x)):
        return None
    a, square = split_coef(inside[0])
    p = poly_of(square.args[0], x) if square.kind == "^" and square.args[1].key == "2" else None
    if not p or len(p) != 2 or not p[0]:
        return None
    r = (right.args[0] - sum(t.args[0] for t in parts if t.kind == "n")) / a
    if not r and len(parts) == 1:
        return None  # a product that is zero
    if a != 1 or len(parts) > 1:
        out.steps.append(("Get the square on its own.", equation(square, num(r))))
    return _root_steps(p, r, x, out)


def _root_steps(p: list[Q], r: Q, x: str, out: Solutions) -> list[Expr]:
    """``(p1*x + p0)^2 = r``, from there to the solutions."""
    if r < 0:
        out.steps.append(("A square is never negative, so no real number works.", None))
        return []
    base = poly_expr(p, x)
    if not r:
        out.steps.append(("Only 0 has the square 0.", equation(base, ZERO)))
        return [num(-p[0] / p[1])]
    root = power(num(r), HALF)

    def put(say: str, side: Expr, middle: Expr, away: Expr) -> None:
        out.steps.append((say, ("rel", "=", tree_of(side), ("pm", tree_of(middle), tree_of(away)))))

    put("Take the square root of both sides. There are two: plus and minus.", base, ZERO, root)
    if p[0]:
        put(f"{'Subtract' if p[0] > 0 else 'Add'} {_by(num(abs(p[0])))} {'from' if p[0] > 0 else 'to'} both sides.", mul(num(p[1]), sym(x)), num(-p[0]), root)
    if p[1] != 1:
        put(f"Divide both sides by {_by(num(p[1]))}.", sym(x), num(-p[0] / p[1]), simplify(div(root, num(abs(p[1])))))
    found = sorted((simplify(div(add(num(-p[0]), s), num(p[1]))) for s in (neg(root), root)), key=evalf)
    if is_num(root):
        out.steps.append(("Work out both.", ("or", *(equation(sym(x), e) for e in found))))
    return found


def complete_and_solve(left: Expr, right: Expr, x: str) -> Solutions:
    """A quadratic equation, solved by completing the square."""
    p = poly_of(expand(sub(left, right)), x)
    if not p or len(p) != 3:
        raise MathUnsolvedError("Completing the square needs a quadratic, such as x^2 + 6x + 5.")
    out = Solutions(x)
    c, b, a = p
    now = (left.key, right.key)

    def put(say: str, side: Expr, r: Q) -> None:
        nonlocal now
        if now != (side.key, num(r).key):
            now = (side.key, num(r).key)
            out.steps.append((say, equation(side, num(r))))

    put(f"Bring everything with {x} to the left and the plain number to the right.", poly_expr([Q(0), b, a], x), -c)
    c, b = c / a, b / a
    put(f"Divide both sides by {_by(num(a))}.", poly_expr([Q(0), b, Q(1)], x), -c)
    h = b / 2
    if h:
        put(f"Half of {_by(num(b))} is {_by(num(h))}, and its square is {_by(num(h * h))}. Add that to both sides.", poly_expr([h * h, b, Q(1)], x), h * h - c)
        put("Now the left side is a square.", power(poly_expr([h, Q(1)], x), num(2)), h * h - c)
    out.exact = _root_steps([h, Q(1)], h * h - c, x, out)
    return out


def square_steps(p: list[Q], x: str) -> list:
    """How ``2x^2 + 12x + 5`` becomes ``2(x + 3)^2 - 13``."""
    c, b, a = p
    h = b / (2 * a)
    if not h:
        return []
    steps, tail = [], [tree_of(num(c))] if c else []
    square, linear = tree_of(power(sym(x), num(2))), tree_of(mul(num(b / a), sym(x)))
    s = ("pow", tree_of(poly_expr([h, Q(1)], x)), ("num", "2"))
    minus = ("neg", tree_of(num(h * h)))

    def whole(t):
        t = t if abs(a) == 1 else ("mul", tree_of(num(abs(a))), t)
        return ("neg", t) if a < 0 else t

    if a != 1:
        steps.append((f"Take out {_by(num(a))} from the terms with {x}.", ("add", whole(("add", square, linear)), *tail) if tail else whole(("add", square, linear))))
    inner = (square, linear, tree_of(num(h * h)), minus)
    steps.append((f"Half of {_by(num(b / a))} is {_by(num(h))}, and its square is {_by(num(h * h))}. Add it and take it away again.",
                  ("add", *inner, *tail) if a == 1 else ("add", whole(("add", *inner)), *tail) if tail else whole(("add", *inner))))
    out = tree_of(num(-a * h * h))
    steps.append(("The first three terms are a square." if a == 1 else f"The first three terms are a square. The last one comes out, times {_by(num(a))}.", ("add", whole(s), out, *tail)))
    if tail:
        k = c - a * h * h
        steps.append(("Put the numbers together.", ("add", whole(s), tree_of(num(k))) if k else whole(s)))
    return steps


def _quadratic(a: Expr, b: Expr, c: Expr, x: str, out: Solutions) -> list[Expr]:
    d = expand(sub(mul(b, b), mul(num(4), a, c)))
    s = sym(x) if "^" not in x else ("pow", ("sym", x.split("^")[0]), ("num", x.split("^")[1]))
    left = tree_of(s) if isinstance(s, Expr) else s
    if b.key == "0":
        r = simplify(div(neg(c), a))
        out.steps.append(("Get the square on its own.", ("rel", "=", ("pow", left, ("num", "2")), tree_of(r))))
        if is_num(r) and r.args[0] < 0:
            out.steps.append(("The root of a negative number has an i in it." if out.every else "A square is never negative, so no real number works.", None))
        if not is_num(r) and not letters(r) and evalf(r) < 0:
            out.steps.append(("A square is never negative, so no real number works.", None))
            return []
        root = power(r, HALF)
        if out.every or not has(root, "#i"):
            out.steps.append(("Take the square root of both sides. There are two: plus and minus.", ("rel", "=", left, ("pm", ("num", "0"), tree_of(root)))))
        return [neg(root), root]
    out.steps.append(("Use the quadratic formula.", ("rel", "=", left, ("div", ("pm", ("neg", ("sym", "b")), ("call", "sqrt", (
        "add", ("pow", ("sym", "b"), ("num", "2")), ("neg", ("mul", ("num", "4"), ("sym", "a"), ("sym", "c")))))), ("mul", ("num", "2"), ("sym", "a"))))))
    out.steps.append((f"Here a = {_by(a)}, b = {_by(b)} and c = {_by(c)}, so b^2 - 4ac = {_by(d)}.", None))
    if out.every and d.args[0] < 0:
        out.steps.append((f"That is negative, so its root has an i in it: {_by(power(d, HALF))}.", None))
    elif not letters(d) and evalf(d) < 0:
        out.steps.append(("That is negative, and a negative number has no real square root, so no real number works.", None))
        if not is_num(d):
            return []
    root = power(d, HALF)
    two = mul(num(2), a)
    if all(is_num(e) for e in (a, b, c)) and (out.every or d.args[0] >= 0):
        size = num(abs(two.args[0]))
        filled = ("pm", tree_of(neg(b)), tree_of(root) if d.args[0] < 0 else ("call", "sqrt", tree_of(d)))
        out.steps.append(("Put the numbers in.", ("rel", "=", left, ("div", filled, tree_of(two)))))
        short = ("pm", tree_of(simplify(div(neg(b), two))), tree_of(simplify(div(root, size))))
        if split_coef(root)[0] != 1:
            out.steps.append(("Divide both parts, and make the root as simple as you can.", ("rel", "=", left, short)))
    return [simplify(div(sub(neg(b), root), two)), simplify(div(add(neg(b), root), two))]


def _root_base(b: Q) -> tuple[Q, int]:
    """``8`` is ``2^3`` and ``1/9`` is ``3^-2``: the smallest base, and the power."""
    top, low = b.numerator, b.denominator
    for k in range(max(top, low).bit_length(), 0, -1):
        p, q = round(top ** (1 / k)) if top < 1 << 1000 else 0, round(low ** (1 / k)) if low < 1 << 1000 else 0
        if p ** k == top and q ** k == low:
            return (Q(q), -k) if p == 1 else (Q(p, q), k)
    return b, 1


def _power_of(e: Expr, p: Q) -> Expr | None:
    """``n`` in ``e = p^n``, or None."""
    if e.kind == "^" and is_num(e.args[0]):
        n = _power_of(e.args[0], p)
        return expand(mul(n, e.args[1])) if n is not None else None
    if e.kind == "*":
        found = [_power_of(t, p) for t in e.args]
        return None if any(n is None for n in found) else expand(add(*found))
    if not is_num(e) or e.args[0] <= 0:
        return None
    v = e.args[0]
    if v == 1:
        return ZERO
    b, k = _root_base(v)
    b0, _ = _root_base(p)
    if b == p:
        return num(k)
    return num(-k) if b0 == p and b * p == 1 else None


def _same_base(left: Expr, right: Expr, x: str, out: Solutions) -> tuple[Expr, Expr] | None:
    """The exponents of both sides of ``4^x = 8``, when both are powers of the same number."""
    base = next((t.args[0] for t in (*walk(left), *walk(right)) if t.kind == "^" and has(t.args[1], x) and is_num(t.args[0])), None)
    if base is None or base.args[0] <= 0 or base.args[0] == 1:
        return None
    p, _ = _root_base(base.args[0])
    a, b = _power_of(left, p), _power_of(right, p)
    if a is None or b is None:
        return None
    root = tree_of(num(p))
    out.steps.append((f"Write both sides as powers of {_by(num(p))}.", ("rel", "=", ("pow", root, tree_of(a)), ("pow", root, tree_of(b)))))
    out.steps.append(("The bases are the same, so the exponents are too.", equation(a, b)))
    return a, b


def _undo(f: Expr, v: Expr, x: str, out: Solutions, depth: int) -> list[Expr]:
    """Solve ``f = v`` by undoing one thing after another. Where ``x`` turns up in two places, the other methods go on."""
    say = out.steps.append
    for _ in range(40):
        if f.key == x:
            return [simplify(v)]
        if f.kind in "+*" and sum(has(t, x) for t in f.args) > 1:
            return _solve_zero(expand(sub(f, v)), x, out, depth + 1)
        if f.kind == "+":
            rest = add(*(t for t in f.args if not has(t, x)))
            f = next(t for t in f.args if has(t, x))
            v = expand(sub(v, rest))
            c = split_coef(rest)[0]
            say((f"{'Subtract' if c > 0 else 'Add'} {_by(rest if c > 0 else neg(rest))} {'from' if c > 0 else 'to'} both sides." if rest.kind != "+"
                 else "Move the rest to the other side.", equation(f, v)))
        elif f.kind == "*":
            rest = mul(*(t for t in f.args if not has(t, x)))
            f = next(t for t in f.args if has(t, x))
            v = simplify(div(v, rest))
            say((f"Divide both sides by {_by(rest)}.", equation(f, v)))
        elif f.kind == "^" and not has(f.args[1], x):
            b, e = f.args
            if not is_num(e):
                f, v = b, power(v, power(e, MINUS))
                say(("Undo the power.", equation(f, v)))
                continue
            q = e.args[0]
            if v.key == "0" and q < 0:
                return []
            if q.numerator % 2 == 0:
                if not letters(v) and evalf(v) < 0:
                    say(("An even power is never negative, so no real number works.", None))
                    return []
                r = power(v, num(1 / q))
                say((f"Take the {ordinal(abs(q.numerator))} root of both sides. There are two: plus and minus."
                     if q.denominator == 1 else "Undo the power.", ("rel", "=", tree_of(b), ("pm", ("num", "0"), tree_of(r)))))
                more = [r] if r.key == "0" else [neg(r), r]
                return [y for w in more for y in _undo(b, w, x, out, depth + 1)]
            if q.denominator % 2 == 0 and not letters(v) and evalf(v) < 0:
                say((f"{'A square root' if q.denominator == 2 else 'An even root'} is never negative, so no real number works.", None))
                return []
            f, v = b, expand(power(v, num(1 / q)))
            say(("Turn both sides upside down." if q == -1 else f"Raise both sides to the power {_by(num(1 / q))}." if q.numerator == 1 else f"Take the {ordinal(abs(q.numerator))} root of both sides."
                 if q.denominator == 1 else "Undo the power.", equation(f, v)))
        elif f.kind == "^":
            b, e = f.args
            if has(b, x):
                raise MathUnsolvedError("SparkQuill has no exact method for this equation.", hint="Try nsolve, or draw it.")
            if not letters(v) and evalf(v) <= 0:
                say(("A power of a positive number is never zero or negative, so no real number works.", None))
                return []
            same = _same_base(f, v, x, out)
            if same:
                f, v = same
                if poly_of(f, x) is None:
                    continue
                inner = solve(f, v, x)
                out.steps += inner.steps
                out.rounded += inner.rounded
                return inner.exact
            f, v = e, (fn("ln", v) if b.key == "#e" else fn("log", v, b))
            say(("Take the logarithm of both sides.", equation(f, v)))
        else:
            name = f.name
            a = f.args[0]
            real = not letters(v)
            if name == "ln":
                f, v = a, power(E, v)
                say(("Raise e to both sides.", equation(f, v)))
            elif name == "log" and not has(f.args[1], x):
                v, f = power(f.args[1], v), a
                say(("Raise the base to both sides.", equation(f, v)))
            elif name == "abs":
                if real and evalf(v) < 0:
                    say(("An absolute value is never negative, so no real number works.", None))
                    return []
                say(("What is inside is either the number or its opposite.", ("or", equation(a, v), equation(a, neg(v))) if v.key != "0" else equation(a, v)))
                return [y for w in ([v] if v.key == "0" else [neg(v), v]) for y in _undo(a, w, x, out, depth + 1)]
            elif name in ("asin", "acos", "atan"):
                f, v = a, fn(name[1:], v)
                say((f"Take the {name[1:]} of both sides.", equation(f, v)))
            elif name in ("sin", "cos", "tan") and real:
                if name != "tan" and abs(evalf(v)) > 1:
                    say((f"{name} is never outside -1 to 1, so no real number works.", None))
                    return []
                out.periodic = True
                base = fn("a" + name, v)
                turn = mul(num(1 if name == "tan" or (v.key == "0") else 2), PI, sym("n"))
                if name == "cos" and v.key == "0":
                    turn = mul(PI, sym("n"))
                bases = [base] if name == "tan" or v.key in ("0", "1", "-1") else [base, sub(PI, base) if name == "sin" else neg(base)]
                say((f"{name} repeats, so n can be any whole number.", ("or", *(equation(a, add(w, turn)) for w in bases)) if len(bases) > 1
                     else equation(a, add(bases[0], turn))))
                return [y for w in bases for y in _undo(a, add(w, turn), x, out, depth + 1)]
            else:
                raise MathUnsolvedError("SparkQuill has no exact method for this equation.", hint="Try nsolve, or draw it.")
    raise MathUnsolvedError("SparkQuill has no exact method for this equation.")


def _ranges(points: list[tuple[Expr, bool]], holds) -> list[tuple[Expr, Expr, bool, bool]]:
    """Where ``holds`` is true. It can only change at ``points``, which say whether they count themselves."""
    out: list = []
    ends = [evalf(m[0]) for m in points]
    tests = [ends[0] - 1, *((a + b) / 2 for a, b in zip(ends, ends[1:])), ends[-1] + 1] if ends else [0.7310585786]
    for k, t in enumerate(tests):
        low = points[k - 1] if k else (NEG_INF, False)
        high = points[k] if k < len(points) else (INF, False)
        if holds(t):
            if out and out[-1][1].key == low[0].key and (out[-1][3] or low[1]):
                a = out.pop()
                out.append((a[0], high[0], a[2], high[1]))
            else:
                out.append((low[0], high[0], low[1], high[1]))
        elif high[1] and k < len(points) and not holds(tests[k + 1]):
            out.append((high[0], high[0], True, True))
    return out


def between(s: Solutions, low: Expr, high: Expr, low_in: bool, high_in: bool) -> Solutions:
    """The solutions of an equation from ``low`` to ``high``."""
    x = s.letter
    out = Solutions(x, steps=s.steps)
    if s.everything or s.ranges is not None:
        out.ranges = share_ranges([(NEG_INF, INF, False, False)] if s.everything else s.ranges, [(low, high, low_in, high_in)])
        return out
    out.exact = trig.in_range(s.exact, low, high, low_in, high_in)
    a, b = evalf(low), evalf(high)
    out.rounded = [v for v in s.rounded if a < v < b]
    if s.periodic:
        out.steps.append((f"Put in whole numbers for n, and keep what is in the range for {x}.", out.tree()))
    return out


def _forever(marks: list[tuple[Expr, bool]], turn: Expr, holds) -> list[tuple[Expr, Expr, bool, bool]]:
    """The ranges of one period, with ``+ 2pi*n`` at both ends."""
    first, may = marks[0]
    end = simplify(add(first, turn))
    a, b = evalf(first), evalf(end)
    found = _ranges([*marks, (end, may)], lambda v: a < v < b and holds(v))
    if len(found) == 1 and found[0][0].key == first.key and found[0][1].key == end.key and may:
        return [(NEG_INF, INF, False, False)]
    if len(found) > 1 and found[0][0].key == first.key and found[-1][1].key == end.key and may:  # one range runs over the end
        found = [*found[1:-1], (found[-1][0], simplify(add(found[0][1], turn)), found[-1][2], found[0][3])]
    elif len(found) > 1 and found[-1][0].key == found[-1][1].key == end.key:
        found.pop()
    more = mul(turn, sym("n"))
    out = []
    for low, high, *ends in found:
        if evalf(high) > evalf(turn) * (1 + 1e-9):
            low, high = simplify(sub(low, turn)), simplify(sub(high, turn))
        out.append((low, high, *ends))
    return [(add(low, more), add(high, more), *ends) for low, high, *ends in sorted(out, key=lambda r: evalf(r[0]))]


def solve_inequality(left: Expr, right: Expr, op: str, x: str | None = None, ends: tuple[Expr, Expr, bool, bool] | None = None) -> Solutions:
    """The ranges where ``left op right`` holds, everywhere or between two ends."""
    f = sub(left, right)
    x = "y" if x is None and {"x", "y"} <= set(letters(f)) else pick_letter(f, x)
    if letters(f) not in ([x], []):
        return _alone(left, right, op, x)
    out = Solutions(x, ranges=[])
    always_equal = is_zero(expand(f))
    if always_equal and op in ("<=", ">="):
        _always_equal(left, right, x, out)
        out.ranges = out.ranges or [(NEG_INF, INF, False, False)]
        return out

    def holds(v: float) -> bool | None:
        try:
            y = run[0]({x: v}) - run[1]({x: v})
        except MathDomainError:
            return None
        if y != y or always_equal:
            return None
        return y < 0 if op in ("<", "<=") else y > 0 if op in (">", ">=") else y != 0

    run = [compile_real(side) for side in (left, right)]
    lines = linear_steps(left, right, x, op)
    if lines is not None:
        out.steps = lines
    marks: dict[str, tuple[Expr, bool]] = {}
    if has(expand(f), x):
        inner = solve(left, right, x)
        if trig.has_angles(f):
            return _repeating(left, right, op, x, inner, ends, holds)
        for e in inner.exact:
            marks[e.key] = (e, op in ("<=", ">="))
        for v in inner.rounded:
            e = num(Q(decimal(v)))
            marks[e.key] = (e, op in ("<=", ">="))
        if lines is None and marks:
            out.steps += [*inner.steps, ("The two sides are equal there. Between those points, one side stays larger, so test one number in each part.", None)]
    # points where f stops being defined count as borders too
    for e, may in borders((left, right), x):
        marks.setdefault(e.key, (e, may and bool(holds(evalf(e))) and _has_value(left, right, x, e)))
    out.ranges = _ranges(sorted(marks.values(), key=lambda m: evalf(m[0])), holds)
    if len(out.ranges) == 1 and out.ranges[0][0].key == NEG_INF.key and out.ranges[0][1].key == "#inf":
        out.everything = True
    return out


def _repeating(left: Expr, right: Expr, op: str, x: str, inner: Solutions, ends, holds) -> Solutions:
    """An inequality with sines, cosines or tangents."""
    out = Solutions(x, ranges=[])
    turn = trig.period_of(sub(left, right), x)
    if turn is None or inner.rounded or inner.everything or inner.ranges is not None:
        raise MathUnsolvedError("SparkQuill can't solve this inequality.", hint="Draw it to see where it holds.")
    low, high, low_in, high_in = ends or (ZERO, turn, True, False)
    marks = {e.key: (e, op in ("<=", ">=")) for e in trig.in_range(inner.exact, low, high, True, True)}
    for e, may in borders((left, right), x):
        for v in trig.in_range([e], low, high, True, True):
            marks.setdefault(v.key, (v, may and bool(holds(evalf(v))) and _has_value(left, right, x, v)))
    if inner.exact:
        out.steps += [*inner.steps, ("The two sides are equal there. Between those points, one side stays larger, so test one number in each part.", None)]
    if ends:
        for e, may in ((low, low_in), (high, high_in)):
            known = marks.get(e.key)
            marks[e.key] = (e, may and (known[1] if known else bool(holds(evalf(e)))))
        a, b = evalf(low), evalf(high)
        out.ranges = _ranges(sorted(marks.values(), key=lambda m: evalf(m[0])), lambda v: a < v < b and holds(v))
        return out
    marks.pop(turn.key, None)
    if marks:
        out.ranges = _forever(sorted(marks.values(), key=lambda m: evalf(m[0])), turn, holds)
        out.everything = len(out.ranges) == 1 and out.ranges[0][0].key == NEG_INF.key
    else:
        out.everything = bool(holds(0.7310585786))
        out.ranges = [(NEG_INF, INF, False, False)] if out.everything else []
    out.periodic = bool(out.ranges) and not out.everything
    return out


def _alone(left: Expr, right: Expr, op: str, x: str) -> Solutions:
    """An inequality with several letters, with ``x`` on its own."""
    cs = coefficients(expand(sub(left, right)), x)
    if not cs or len(cs) != 2 or not is_num(cs[1]):
        raise MathUnsolvedError(f"SparkQuill can only get {x} on its own here when it has a plain number in front.")
    out = Solutions(x)
    c, rest = cs[1].args[0], expand(neg(cs[0]))
    if has(right, x) or left.key != mul(cs[1], sym(x)).key:
        out.steps.append((f"Bring the terms with {x} to one side and the rest to the other.", equation(mul(cs[1], sym(x)), rest, op)))
    if c != 1:
        rest = expand(mul(num(1 / c), rest))
        op = _FLIP.get(op, op) if c < 0 else op
        more = " A negative number turns the sign around." if c < 0 and op in _FLIP else ""
        out.steps.append((f"Divide both sides by {_by(cs[1])}.{more}", equation(sym(x), rest, op)))
    out.side = (op, rest)
    return out


def combine(kind: str, parts: list[Solutions], x: str) -> Solutions:
    """What solves all of the parts (``and``) or at least one of them (``or``)."""
    sets = []
    for p in parts:
        if p.periodic or p.rounded:
            raise MathUnsolvedError("SparkQuill can't join these parts exactly.", hint="Solve each part on its own.")
        sets.append([(NEG_INF, INF, False, False)] if p.everything else p.ranges if p.ranges is not None else [(e, e, True, True) for e in p.exact])
    found = sets[0]
    for r in sets[1:]:
        found = share_ranges(found, r) if kind == "and" else [*found, *r]
    out = Solutions(x, ranges=merge_ranges(found))
    out.everything = len(out.ranges) == 1 and out.ranges[0][0].key == NEG_INF.key and out.ranges[0][1].key == "#inf"
    return out


def borders(sides: tuple[Expr, ...], x: str) -> list[tuple[Expr, bool]]:
    """Where a part of the sides stops having a value, and whether it may still have one right there."""
    out: dict[str, tuple[Expr, bool]] = {}
    for t in (t for side in sides for t in walk(side)):
        inner = None
        if t.kind == "^" and is_num(t.args[1]) and has(t.args[0], x) and (t.args[1].args[0] < 0 or t.args[1].args[0].denominator % 2 == 0):
            inner = t.args[0]
        elif t.kind == "f" and t.name in ("ln", "log") and has(t.args[0], x):
            inner = t.args[0]
        elif t.kind == "f" and t.name == "tan" and has(t.args[0], x):
            inner = fn("cos", t.args[0])
        if inner is not None:
            found = solve(inner, ZERO, x)
            may = t.kind == "^" and t.args[1].args[0] > 0
            for e in found.exact + [num(Q(decimal(v))) for v in found.rounded]:
                out[e.key] = (e, may and out.get(e.key, (e, True))[1])
    return list(out.values())


def _without_a_letter(fs: list[Expr], names: list[str]) -> tuple[int, int, str, Expr] | None:
    """Two equations that lose a letter, or all their squares, when a multiple of one is taken away from the other."""
    found = None
    for i, f in enumerate(fs):
        for j, g in enumerate(fs):
            for n in names if i != j else ():
                a, b = coefficients(f, n), coefficients(g, n)
                if not a or not b or len(a) != len(b) or len(a) < 2 or not is_num(b[-1]) or not is_num(a[-1]):
                    continue
                left = expand(sub(f, mul(div(a[-1], b[-1]), g)))
                if not has(left, n):
                    return i, j, n, left
                parts = [coefficients(left, m) for m in names]
                if found is None and all(p and len(p) <= 2 and (len(p) < 2 or is_num(p[1])) for p in parts):
                    found = i, j, "", left
    return found


def _in_parts(fs: list[Expr], names: list[str]) -> tuple[int, list[Expr]] | None:
    """An equation that's a product: it's 0 if one of these parts is 0. A power such as e^x never is."""
    for i, f in enumerate(fs):
        whole = factor(f)
        parts, simpler = {}, False
        for p in whole.args if whole.kind == "*" else (whole,):
            if not any(has(p, n) for n in names):
                continue
            if p.kind == "^":
                simpler = True
                if not any(has(p.args[0], n) for n in names) or is_num(p.args[1]) and p.args[1].args[0] < 0:
                    continue
                p = p.args[0]
            parts[p.key] = p
        if simpler or len(parts) > 1:
            return i, [*parts.values()]
    return None


def _over_a_letter(fs: list[Expr], names: list[str]):
    """An equation such as xy = 12: neither letter can be 0, so x = 12/y."""
    for i, f in enumerate(fs):
        for n in names:
            cs = coefficients(f, n)
            if cs and len(cs) == 2 and is_num(cs[0]) and cs[0].key != "0":
                return None, i, n, [simplify(div(neg(cs[0]), cs[1]))]
    return None


def solve_system(equations: list[tuple[Expr, Expr]], names: list[str] | None = None) -> tuple[list[dict[str, Expr]], list, list[str]]:
    """Values for several letters: a list of answers (empty when there is none), the steps, and the free letters."""
    fs = [expand(sub(a, b)) for a, b in equations]
    names = names or sorted({n for f in fs for n in letters(f)})
    if len(names) > 8 or len(fs) > 12:
        raise MathLimitError("That is too many letters or equations.")
    steps: list = []
    cases = 0
    order = {n: k for k, n in enumerate(names)}

    def go(fs: list[Expr], known: dict[str, Expr], depth: int) -> list[dict[str, Expr]]:
        nonlocal cases
        fs = [f for f in fs if not is_zero(f)]
        if any(not any(has(f, n) for n in names) for f in fs):
            return []
        if not fs:
            return [known]
        # the easiest letter to get on its own: first degree, with a plain number in front if possible
        best = None
        for i, f in enumerate(fs):
            for n in names:
                if not has(f, n):
                    continue
                cs = coefficients(f, n)
                if not cs or len(cs) != 2:
                    continue
                c = cs[1]
                cost = (not is_num(c), not (is_num(c) and abs(c.args[0]) == 1), i, order[n])
                if (best is None or cost < best[0]) and (is_num(c) or not any(has(c, m) for m in names)):
                    best = (cost, i, n, [expand(div(neg(cs[0]), c))])
        if best is None:
            for i, f in enumerate(fs):
                inside = [n for n in names if has(f, n)]
                if len(inside) == 1:
                    s = solve(f, ZERO, inside[0])
                    if s.periodic or s.rounded:
                        break
                    best = (None, i, inside[0], s.exact)
                    break
        if best is None and depth <= 12 and cases < 60 and (split := _in_parts(fs, names)):
            i, parts = split
            out = []
            for k, p in enumerate(parts):
                cases += 1
                steps.append((f"Equation {i + 1} is a product, so one of its parts is 0. {'One' if k == 0 else 'Another'} case:" if len(parts) > 1 else f"Equation {i + 1} is only 0 if this part is 0.", equation(p, ZERO)))
                out += go([p if j == i else f for j, f in enumerate(fs)], known, depth + 1)
            return out
        if best is None and depth <= 12 and (better := _without_a_letter(fs, names)):
            i, j, n, f = better
            steps.append((f"Take a multiple of equation {j + 1} away from equation {i + 1}, so that {f'{n} is' if n else 'the squares are'} gone.", equation(f, ZERO)))
            return go([f if k == i else g for k, g in enumerate(fs)], known, depth + 1)
        if best is None and depth <= 12:
            best = _over_a_letter(fs, names)
        if best is None or depth > 12:
            raise MathUnsolvedError("SparkQuill has no exact method for this system.")
        _, i, n, values = best
        out = []
        for v in values:
            steps.append((f"Equation {i + 1 if len(fs) > 1 else 1} gives {n}." if len(fs) > 1 else f"The last equation gives {n}.", equation(sym(n), v)))
            rest = [simplify(expand(subs(f, {n: v}))) for k, f in enumerate(fs) if k != i]
            if any(has(e, "#inf") for e in rest) or any(has(subs(e, {n: v}), "#inf") for e in known.values()):
                steps.append(("That would divide by 0, so it's no solution.", None))
                continue
            if rest and any(has(f, n) for k, f in enumerate(fs) if k != i):
                steps.append((f"Put that in place of {n} in the rest.", ("seq", *(equation(f, ZERO) for f in rest)) if len(rest) > 1 else equation(rest[0], ZERO)))
            changed = {k: expand(subs(e, {n: v})) for k, e in known.items()}
            out += go(rest, {**changed, n: v}, depth + 1)
        return out

    answers = list({tuple(sorted((k, e.key) for k, e in a.items())): a for a in go(fs, {}, 0)}.values())
    free = [n for n in names if any(n not in a for a in answers)]
    if not answers:
        steps.append(("What is left is never true, so there is no solution.", None))
    return answers, steps, free
