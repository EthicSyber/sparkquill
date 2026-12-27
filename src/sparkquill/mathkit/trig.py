"""Formulas for sine, cosine and tangent: angles taken apart and put together, and proofs of identities.

Mirrors ``web/assets/js/core/math/trig.js``. Every formula is reduced to the sine and cosine of the smallest angle that all of it is made
of. There, ``sin^2 = 1 - cos^2`` leaves exactly one way to write a polynomial, so two sides are equal if they look the same.
"""
from __future__ import annotations

from fractions import Fraction as Q
from math import ceil, comb, floor, lcm

from ..errors import MathDomainError, MathLimitError, MathUnsolvedError
from . import algebra as al
from .expr import (HALF, ONE, PI, ZERO, Expr, add, div, evalf, expand, fn, has, is_int, is_num, letters, mul, neg, num, power, split_coef, sub, subs,
                   sym, terms_of, tree_of, walk)
from .syntax import to_text

CIRCULAR = ("sin", "cos", "tan")
INVERSE = ("asin", "acos", "atan")
MAX_TIMES = 12    # the largest multiple of an angle that is taken apart
MAX_ANGLES = 4    # different angles in one formula
MAX_SIZE = 240    # characters; a longer expression isn't reduced by simplify
MAX_SUM = 120     # terms above and below the line; more of them take too long to reduce

SUMS = {
    "sin": "The sine of a sum: sin(a + b) = sin(a)cos(b) + cos(a)sin(b).",
    "cos": "The cosine of a sum: cos(a + b) = cos(a)cos(b) - sin(a)sin(b).",
    "tan": "The tangent of a sum: tan(a + b) = (tan(a) + tan(b))/(1 - tan(a)tan(b)).",
}
PRODUCTS = {
    "ss": "Two sines: sin(a)sin(b) = (cos(a - b) - cos(a + b))/2.",
    "cc": "Two cosines: cos(a)cos(b) = (cos(a - b) + cos(a + b))/2.",
    "sc": "A sine and a cosine: sin(a)cos(b) = (sin(a + b) + sin(a - b))/2.",
}


def _is_open(e: Expr) -> bool:
    """A sine, cosine or tangent of something with a letter."""
    return e.kind == "f" and e.name in CIRCULAR and bool(letters(e.args[0]))


def has_angles(e: Expr) -> bool:
    return any(_is_open(f) for f in walk(e))


def _parts(angle: Expr) -> list[tuple[Q, Expr]]:
    return [split_coef(t) for t in terms_of(expand(angle))]


def _smallest(*es: Expr) -> dict[str, int]:
    """For each angle, the number of pieces it has to be cut into, such as 2 for x next to x/2."""
    out: dict[str, int] = {}
    for e in es:
        for f in walk(e):
            if _is_open(f):
                for c, rest in _parts(f.args[0]):
                    if rest.key != "#pi":
                        out[rest.key] = lcm(out.get(rest.key, 1), c.denominator)
    if len(out) > MAX_ANGLES:
        raise MathLimitError("There are too many different angles.")
    return out


def _times(base: Expr, n: int) -> tuple[Expr, Expr]:
    """Sine and cosine of n times an angle, from the powers of (cos + i*sin)."""
    if n > MAX_TIMES:
        raise MathLimitError("That is too many times the same angle.", hint=f"Up to {MAX_TIMES} times an angle can be taken apart.")
    s, c = fn("sin", base), fn("cos", base)
    out = [ZERO, ZERO]
    for k in range(n + 1):
        out[k % 2] = add(out[k % 2], mul(num(comb(n, k) * (-1 if k % 4 > 1 else 1)), power(c, num(n - k)), power(s, num(k))))
    return out[1], out[0]


def _sine_and_cosine(angle: Expr, cut: dict[str, int]) -> tuple[Expr, Expr]:
    s, c = ZERO, ONE
    for k, rest in _parts(angle):
        if rest.key == "#pi":
            a, b = fn("sin", mul(num(k), PI)), fn("cos", mul(num(k), PI))
        else:
            pieces = cut.get(rest.key, k.denominator)
            a, b = _times(mul(num(1, pieces), rest), abs(int(k * pieces)))
            a = a if k > 0 else neg(a)
        s, c = expand(add(mul(s, b), mul(c, a))), expand(sub(mul(c, b), mul(s, a)))
    return s, c


def _tangent(angle: Expr) -> Expr:
    """The tangent of a sum, from the tangents of its parts."""
    top, low = ZERO, ONE
    for k, rest in _parts(angle):
        whole = rest.key == "#pi"
        t = fn("tan", mul(num(k), PI) if whole else mul(num(1, k.denominator), rest))
        times = 1 if whole else abs(k.numerator)
        if times > MAX_TIMES:
            raise MathLimitError("That is too many times the same angle.", hint=f"Up to {MAX_TIMES} times an angle can be taken apart.")
        if not whole and k < 0:
            t = neg(t)
        for _ in range(times):
            top, low = expand(add(top, mul(t, low))), expand(sub(low, mul(t, top)))
    return div(top, low)


def take_apart(e: Expr) -> tuple[Expr, list]:
    """``sin(x + y)`` and ``cos(2x)`` with single angles inside."""
    steps: list = []

    def change(f: Expr) -> Expr:
        if not _is_open(f):
            return f
        parts = _parts(f.args[0])
        if len(parts) == 1 and abs(parts[0][0].numerator) == 1:
            return f
        out = _tangent(f.args[0]) if f.name == "tan" else _sine_and_cosine(f.args[0], {})[0 if f.name == "sin" else 1]
        words = SUMS[f.name] if len(parts) > 1 else f"{al._by(f.args[0])} is a sum of equal angles. {SUMS[f.name]}"
        line = (words, al.equation(f, out))
        if line not in steps:
            steps.append(line)
        return out
    out = al._map(e, change)
    flat = expand(out)
    return (out if al._size(out) < al._size(flat) else flat), steps


def _ratio(e: Expr, cut: dict[str, int]) -> tuple[Expr, Expr]:
    """Top and bottom, with only the sine and the cosine of the smallest angles."""
    def change(f: Expr) -> Expr:
        if not _is_open(f):
            return f
        s, c = _sine_and_cosine(f.args[0], cut)
        return s if f.name == "sin" else c if f.name == "cos" else div(s, c)
    top, low = al.as_fraction(al._map(e, change))
    return expand(top), expand(low)


def _reduce(e: Expr) -> Expr:
    """At most one sine in each product."""
    return al.squares(e, "sin", "cos")


def is_nothing(e: Expr) -> bool:
    """Whether ``e`` is 0 for every angle, shown with formulas and not with numbers."""
    try:
        top, low = _ratio(e, _smallest(e))
        return _reduce(top).key == "0" and _reduce(low).key != "0"
    except (MathDomainError, MathLimitError):
        return False


def shorter(e: Expr) -> Expr:
    """One fraction in the sine and cosine of the smallest angle, with what both parts share divided out."""
    if al._size(e) > MAX_SIZE:
        return e
    top, low = _ratio(e, _smallest(e))
    if len(top.args) + len(low.args) > MAX_SUM:
        return e
    if _reduce(top).key == "0" and _reduce(low).key != "0":
        return ZERO
    best = e
    for one, other in (("sin", "cos"), ("cos", "sin")):
        a, b = (al.squares(k, one, other) for k in (top, low))
        found = sorted({f.key: f for k in (a, b) for f in walk(k) if f.kind == "f" and f.name in ("sin", "cos")}.items())
        names = {f"_{i}": f for i, (_, f) in enumerate(found)}
        hide = {f.key: sym(name) for name, f in names.items()}
        a, b = (al._map(k, lambda f: hide.get(f.key, f)) for k in (a, b))
        out = subs(al.together(div(a, b)), names)
        if al._size(out) < al._size(best):
            best = out
    return best


def put_together(e: Expr) -> tuple[Expr, list]:
    """Products and powers of sines and cosines as a sum without products."""
    used: list[str] = []
    out = []
    for t in terms_of(expand(e)):
        front, waves = [], []
        for f in t.args if t.kind == "*" else (t,):
            base, n = (f.args[0], f.args[1]) if f.kind == "^" else (f, ONE)
            if base.kind == "f" and base.name in ("sin", "cos") and is_int(n) and n.args[0] > 0:
                if n.args[0] > MAX_TIMES:
                    raise MathLimitError("That power is too large.")
                waves += [(base.name[0], base.args[0])] * n.args[0].numerator
            else:
                front.append(f)
        if len(waves) < 2:
            out.append(t)
            continue
        made = [(mul(*front), *waves[0])]
        for kind, b in waves[1:]:
            more = []
            for size, first, a in made:
                size = mul(size, HALF)
                both, apart = add(a, b), sub(a, b)
                name = first + kind if first == kind else "sc"
                if name not in used:
                    used.append(name)
                if first == kind:
                    more += [(size, "c", apart), (size if kind == "c" else neg(size), "c", both)]
                else:  # sin(a)cos(b), or cos(a)sin(b)
                    more += [(size, "s", both), (size if first == "s" else neg(size), "s", apart)]
            made = more
            if len(made) > 512:
                raise MathLimitError("That product is too long.")
        out += [mul(size, fn("sin" if kind == "s" else "cos", expand(a))) for size, kind, a in made]
    return expand(add(*out)), [(PRODUCTS[name], None) for name in used]


def proof(left: Expr, right: Expr) -> list | None:
    """The steps that make both sides the same, or None."""
    cut = _smallest(left, right)
    (a, b), (c, d) = _ratio(left, cut), _ratio(right, cut)
    open_angles = has_angles(left) or has_angles(right)
    steps: list = []
    last = al.equation(left, right)

    def show(words: str, one: Expr, other: Expr) -> None:
        nonlocal last
        line = al.equation(one, other)
        if line != last:
            steps.append((words, line))
        last = line
    show("Write everything with the sine and the cosine of the same angle, and multiply out." if open_angles else "Write each side as one fraction, and multiply out.", div(a, b), div(c, d))
    a, b, c, d = (_reduce(k) for k in (a, b, c, d))
    if b.key == "0" or d.key == "0":
        return None
    show("Use sin(a)^2 = 1 - cos(a)^2.", div(a, b), div(c, d))
    if last[2] == last[3]:
        return steps
    p, q = _reduce(mul(a, d)), _reduce(mul(c, b))
    show("Multiply both sides by both denominators, and do the same again.", p, q)
    return steps if p.key == q.key else None


def different_at(left: Expr, right: Expr) -> tuple[dict[str, Expr], Expr, Expr] | None:
    """A place where the two sides have different values."""
    names = sorted({*letters(left), *letters(right)})
    sizes = [div(PI, num(k)) for k in (6, 4, 3)] if has_angles(left) or has_angles(right) else []
    tries = [*sizes, *(num(k) for k in (1, 2, 3, -1, 5)), HALF]
    for i in range(len(tries)):
        env = {name: tries[(i + j) % len(tries)] for j, name in enumerate(names)}
        try:
            a, b = (al.simplify(subs(side, env)) for side in (left, right))
            if abs(evalf(a) - evalf(b)) > 1e-9 * max(1, abs(evalf(a))):
                return env, a, b
        except (MathDomainError, MathLimitError):
            continue
    return None


def may_break(e: Expr) -> bool:
    """Whether there can be places without a value: a tangent, or a letter below a line."""
    return any(f.kind == "f" and f.name not in ("sin", "cos") or f.kind == "^" and bool(letters(f.args[0])) and (not is_int(f.args[1]) or f.args[1].args[0] < 0)
               for f in walk(e) if letters(f))


def one_wave(a: Expr, b: Expr) -> tuple[Expr, Expr]:
    """``a*sin(x) + b*cos(x)`` as ``size*sin(x + angle)``."""
    size = al.simplify(power(add(mul(a, a), mul(b, b)), HALF))
    if a.key == "0":
        return size, mul(num(1 if evalf(b) > 0 else -1, 2), PI)
    angle = fn("atan", al.simplify(div(b, a)))
    if evalf(a) < 0:
        angle = add(angle, PI if evalf(b) >= 0 else neg(PI))
    return size, al.simplify(angle)


# --- inverse functions --------------------------------------------------------

def _of_inverse(f: Expr) -> tuple[Expr, Expr] | None:
    """Sine and cosine of ``asin(u)`` and so on, from a right triangle."""
    u = f.args[0]
    other = power(sub(ONE, mul(u, u)), HALF)
    if f.name == "atan":
        side = power(add(ONE, mul(u, u)), neg(HALF))
        return mul(u, side), side
    return (u, other) if f.name == "asin" else (other, u)


def without_inverse(e: Expr) -> Expr:
    """``sin(acos(u))`` as ``sqrt(1 - u^2)``. Works for sums and multiples of such angles, too."""
    if e.kind != "f" or e.name not in CIRCULAR or not any(f.kind == "f" and f.name in INVERSE for f in walk(e.args[0])):
        return e
    s, c = ZERO, ONE
    try:
        for k, rest in _parts(e.args[0]):
            if rest.key == "#pi":
                a, b = fn("sin", mul(num(k), PI)), fn("cos", mul(num(k), PI))
            elif k.denominator != 1 or rest.kind != "f" or rest.name not in INVERSE:
                return e
            else:
                hidden = sym("_")
                a, b = (subs(v, {fn(name, hidden).key: one for name, one in zip(("sin", "cos"), _of_inverse(rest))}) for v in _times(hidden, abs(k.numerator)))
                a = a if k > 0 else neg(a)
            s, c = expand(add(mul(s, b), mul(c, a))), expand(sub(mul(c, b), mul(s, a)))
        return s if e.name == "sin" else c if e.name == "cos" else div(s, c)
    except (MathDomainError, MathLimitError):
        return e


# --- equations ----------------------------------------------------------------

def _angle_of(e: Expr, x: str) -> tuple[Expr, Expr] | None:
    """``2x + pi/3`` as its number and the number in front of the letter."""
    cs = al.coefficients(expand(e), x)
    return (cs[0], cs[1]) if cs and len(cs) == 2 and not letters(cs[0]) and not letters(cs[1]) else None


def _is_trig_only(f: Expr, x: str) -> bool:
    """Whether the letter stands only inside sines, cosines and tangents of angles such as 2x + 1."""
    if letters(f) != [x]:
        return False
    if any(_is_open(g) and _angle_of(g.args[0], x) is None for g in walk(f)):
        return False
    return x not in letters(al._map(f, lambda g: ONE if _is_open(g) else g))


def equation_answers(left: Expr, right: Expr, x: str, out: al.Solutions) -> bool:
    """Solve an equation in which different functions of angles meet, such as ``sin(2x) = cos(x)``. False if this is something else."""
    f = sub(left, right)
    if not _is_trig_only(f, x) or len({g.key for g in walk(f) if _is_open(g)}) < 2:
        return False
    ways = []
    for way in (_with_one_angle, _with_two_functions):
        trial = al.Solutions(x)
        try:
            found = way(left, right, x, trial)
        except (MathDomainError, MathLimitError, MathUnsolvedError):
            continue
        if found is None or trial.rounded:
            continue
        ways.append((found, trial))
        if not any(g.kind == "f" for e in found for g in walk(e)):
            break  # exact angles: it doesn't get better than that
    if not ways:
        return False
    found, trial = min(ways, key=lambda w: any(g.kind == "f" for e in w[0] for g in walk(e)))
    out.steps += trial.steps
    out.periodic = trial.periodic
    out.exact = found
    return True


def _with_one_angle(left: Expr, right: Expr, x: str, out: al.Solutions) -> list[Expr] | None:
    f = sub(left, right)
    cut = _smallest(f)
    if list(cut) != [x]:
        return None
    top, low = _ratio(f, cut)
    top = _upright(top)
    angle = mul(num(1, cut[x]), sym(x))
    if al.equation(expand(f), ZERO) != al.equation(top, ZERO):
        words = "Write everything with the sine and the cosine of one angle, and bring it to one side."
        if letters(low):
            words = "Write everything with the sine and the cosine of one angle, over one denominator. A fraction is zero when its top is zero."
        out.steps.append((words, al.equation(top, ZERO)))
    elif right.key != "0":
        out.steps.append(("Bring everything to one side.", al.equation(top, ZERO)))
    return _zeros(top, angle, x, out, 0)


def _upright(p: Expr) -> Expr:
    """The same equation without a minus at the front."""
    other = expand(neg(p))
    return other if to_text(tree_of(p))[0] == "-" != to_text(tree_of(other))[0] else p


def _zeros(p: Expr, angle: Expr, x: str, out: al.Solutions, depth: int) -> list[Expr]:
    """The angles that make a polynomial in the sine and the cosine of one angle zero."""
    s, c = fn("sin", angle), fn("cos", angle)
    hide, show = {s.key: sym("_s"), c.key: sym("_c")}, {"_s": s, "_c": c}

    def names(e: Expr) -> list[str]:
        return [k for k, g in (("_s", s), ("_c", c)) if any(t.key == g.key for t in walk(e))]

    if depth > 4:
        raise MathUnsolvedError("That is too deep.")
    if not names(p):
        return []
    if len(names(p)) == 1:
        return al._solve_zero(p, x, out, 1)
    for one, other in (("sin", "cos"), ("cos", "sin")):
        q = _upright(al.squares(p, one, other))
        if len(names(q)) == 1:
            out.steps.append((f"Use {one}(a)^2 = 1 - {other}(a)^2, so that only one function is left.", al.equation(q, ZERO)))
            return al._solve_zero(q, x, out, 1)
    for q in (p, al.squares(p, "sin", "cos"), al.squares(p, "cos", "sin")):
        done = al.factor(al._map(q, lambda g: hide.get(g.key, g)))
        parts = [g.args[0] if g.kind == "^" and is_int(g.args[1]) else g for g in (done.args if done.kind == "*" else (done,)) if letters(g)]
        if len(parts) > 1 or done.kind == "^":
            back = subs(done, show)
            if al.equation(back, ZERO) != (out.steps[-1][1] if out.steps else None):
                out.steps.append(("Factor.", al.equation(back, ZERO)))
            out.steps.append(("A product is zero when one of its factors is zero.", None))
            return [e for g in parts for e in _zeros(_upright(subs(g, show)), angle, x, out, depth + 1)]
    terms: dict[tuple[int, int], Expr] = {}
    for t in terms_of(expand(p)):
        i = j = 0
        front = []
        for g in t.args if t.kind == "*" else (t,):
            base, n = (g.args[0], g.args[1].args[0].numerator) if g.kind == "^" and is_int(g.args[1]) else (g, 1)
            if base.key == s.key:
                i = n
            elif base.key == c.key:
                j = n
            else:
                front.append(g)
        if any(has(g, x) for g in front):
            raise MathUnsolvedError("Another function of the angle is in the way.")
        terms[i, j] = add(terms.get((i, j), ZERO), mul(*front))
    degree = max(i + j for i, j in terms)
    if degree == 1 and (0, 0) in terms:
        a, b, end = terms[1, 0], terms[0, 1], neg(terms[0, 0])
        size, turn = one_wave(a, b)
        if evalf(turn) < 0:
            end = neg(end)
            size, turn = one_wave(neg(a), neg(b))
        wave = mul(size, fn("sin", add(angle, turn)))
        out.steps.append(("Put the sine and the cosine together. They make one wave.", al.equation(wave, end)))
        return al._undo(wave, end, x, out, 1)
    if all((degree - i - j) % 2 == 0 for i, j in terms):
        flat: dict[int, Expr] = {}
        for (i, j), k in terms.items():  # 1 is sin^2 + cos^2
            more = (degree - i - j) // 2
            for m in range(more + 1):
                flat[i + 2 * m] = add(flat.get(i + 2 * m, ZERO), mul(k, num(comb(more, m))))
        flat = {i: expand(k) for i, k in flat.items()}
        if flat.get(degree, ZERO).key != "0":  # where the cosine is 0, the sine isn't, so the left side isn't 0 there
            t = fn("tan", angle)
            q = _upright(expand(add(*(mul(k, power(t, num(i))) for i, k in flat.items()))))
            words = f"Divide by {al._by(c)}{f'^{degree}' if degree > 1 else ''}, which can't be 0 here. The sine divided by the cosine is the tangent."
            if min(i + j for i, j in terms) < degree:
                words = "Write sin(a)^2 + cos(a)^2 for 1. " + words
            out.steps.append((words, al.equation(q, ZERO)))
            return al._solve_zero(q, x, out, 1)
    half = fn("tan", mul(HALF, angle))
    t = sym("_t")
    low = add(ONE, mul(t, t))
    q = expand(add(*(mul(k, power(mul(num(2), t), num(i)), power(sub(ONE, mul(t, t)), num(j)), power(low, num(degree - i - j))) for (i, j), k in terms.items())))
    out.steps.append((f"Write t for {al._by(half)}. Then the sine is 2t/(1 + t^2), and the cosine is (1 - t^2)/(1 + t^2).", al.equation(subs(q, {"_t": sym("t")}), ZERO)))
    found = al._solve_zero(subs(q, {"_t": half}), x, out, 1) if letters(q) else []
    if expand(subs(p, {s.key: ZERO, c.key: neg(ONE)})).key == "0":
        cs = _angle_of(angle, x)
        out.periodic = True
        end = expand(div(add(PI, mul(num(2), PI, sym("n"))), cs[1]))
        out.steps.append(("Half a turn has no such t, so check it on its own. It works, too.", al.equation(sym(x), end)))
        found.append(end)
    return found


def _with_two_functions(left: Expr, right: Expr, x: str, out: al.Solutions) -> list[Expr] | None:
    """``sin(5x) = cos(2x)``: the angles themselves are equal, or they belong to the same point."""
    terms = terms_of(expand(sub(left, right)))
    if len(terms) != 2:
        return None
    (k, f), (m, g) = (split_coef(t) for t in terms)
    if abs(k) != abs(m) or not _is_open(f) or not _is_open(g) or (f.name == "tan") != (g.name == "tan"):
        return None
    same, turn = k == -m, sym("n")
    a, b = expand(f.args[0]), expand(g.args[0])
    if f.name == "tan":
        b = b if same else neg(b)
        ways = [al.equation(a, add(b, mul(PI, turn)))]
        pairs = [(a, add(b, mul(PI, turn)))]
        words = "Equal tangents belong to angles that are half turns apart."
    else:
        quarter = mul(HALF, PI)
        name = "sin" if f.name == g.name == "sin" else "cos"
        if name == "cos":
            a, b = (sub(quarter, v) if h.name == "sin" else v for v, h in ((a, f), (b, g)))
        if not same:
            b = neg(b) if name == "sin" else sub(PI, b)
        if al.equation(f, g if same else neg(g)) != al.equation(fn(name, a), fn(name, b)) or f.name != g.name:
            out.steps.append((f"Write both sides as a {'sine' if name == 'sin' else 'cosine'}.", ("rel", "=", ("call", name, tree_of(expand(a))), ("call", name, tree_of(expand(b))))))
        whole = mul(num(2), PI, turn)
        pairs = [(a, add(b, whole)), (a, add(neg(b) if name == "cos" else sub(PI, b), whole))]
        ways = [al.equation(p, expand(q)) for p, q in pairs]
        words = "Equal cosines belong to equal or opposite angles." if name == "cos" else "Equal sines belong to equal angles, or to angles that make half a turn together."
    out.steps.append((words, ("or", *ways) if len(ways) > 1 else ways[0]))
    out.periodic = True
    found = []
    for p, q in pairs:
        cs = _angle_of(sub(p, q), x) if letters(sub(p, q)) == [x] else al.coefficients(expand(sub(p, q)), x)
        if not cs or len(cs) != 2 or letters(cs[1]):
            continue  # the letter cancels out, and what is left is never true
        found.append(expand(div(neg(cs[0]), cs[1])))
    return found


def _family(e: Expr) -> tuple[Expr, Expr] | None:
    """``pi/6 + 2pi*n`` as its start and its step."""
    cs = al.coefficients(expand(e), "n")
    return (cs[0], cs[1]) if cs and len(cs) == 2 and not letters(cs[0]) and not letters(cs[1]) else None


def tidy_line(e: Expr) -> Expr:
    """``pi/3 - 2pi*n`` with a plus, and ``2pi*n - pi`` as ``2pi*n + pi``. The whole number n can be anything, so the angles stay the same."""
    line = _family(e)
    if line is None:
        return e
    start, step = line
    if evalf(step) < 0:
        step = neg(step)
    if evalf(start) <= -evalf(step) / 2 + 1e-9:
        start = add(start, step)
    parts = evalf(start) / evalf(PI) * 24
    if any(f.kind == "f" for f in walk(start)) and abs(parts - round(parts)) < 1e-10:  # atan(1/3) - asin(sqrt(10)/10) is 0
        start = mul(num(round(parts), 24), PI)
    return al.simplify(add(start, mul(step, sym("n"))))


def _odd(k: int) -> int:
    return k // (k & -k)


def _by_start(e: Expr) -> tuple[float, str]:
    line = _family(e)
    return (evalf(line[0]) if line else float("inf"), e.key)


def period_of(f: Expr, x: str) -> Expr | None:
    """After how much all functions in ``f`` start again together."""
    steps = []
    for g in walk(f):
        if _is_open(g):
            speed = _angle_of(g.args[0], x)
            if speed is None:
                return None
            steps.append(al.simplify(div(mul(num(1 if g.name == "tan" else 2), PI), speed[1])))
    return _shared(steps)


def _shared(steps: list[Expr]) -> Expr | None:
    """The shortest stretch into which whole steps of all lengths fit."""
    if not steps:
        return None
    sizes = []
    for e in steps:
        k = al.simplify(div(e, steps[0]))
        if not is_num(k):
            return None
        sizes.append(abs(k.args[0]))
    below = lcm(*(k.denominator for k in sizes))
    whole = Q(lcm(*(int(k * below) for k in sizes)), below)
    first = neg(steps[0]) if evalf(steps[0]) < 0 else steps[0]
    return al.simplify(mul(num(whole), first))


def tidy_families(found: list[Expr], f: Expr, x: str, works) -> tuple[list[Expr], bool]:
    """Fewer lines for the same angles, without those where the equation has no value, and whether there were any."""
    lines = [_family(e) for e in found]
    turn = period_of(f, x)
    whole = _shared([turn, *(step for _, step in lines)]) if turn is not None and lines and None not in lines else None
    if whole is None:
        return found, False
    size = evalf(whole)
    points: dict[int, Expr] = {}
    dropped = False
    odd = 1
    for start, step in lines:
        count = round(size / abs(evalf(step)))
        odd = lcm(odd, _odd(count))
        if len(points) + count > 400:
            return found, False
        for k in range(count):
            e = al.simplify(add(start, mul(num(k), step)))
            place = round((evalf(e) / size % 1) * 1e9) % 10 ** 9
            if place in points:
                continue
            if works(e):
                e = al.simplify(sub(e, mul(num(floor(evalf(e) / size + 1e-9)), whole)))
                points[place] = e
            else:
                dropped = True
    left = dict(sorted(points.items()))
    out = []
    while left:
        place = min(left)
        for count in range(len(left), 0, -1):
            if odd % _odd(count):  # three angles in thirds of a turn are easier to read on three lines
                continue
            same = [round((place + j * 1e9 / count)) % 10 ** 9 for j in range(count)]
            near = [next((p for p in (q, q - 1, q + 1) if p in left), None) for q in same]
            if None not in near:
                break
        out.append(add(left[place], mul(div(whole, num(count)), sym("n"))))
        for p in near:
            del left[p]
    return sorted(out if dropped or len(out) < len(found) else found, key=_by_start), dropped


def in_range(found: list[Expr], low: Expr, high: Expr, low_in: bool, high_in: bool) -> list[Expr]:
    """The numbers in ``pi/6 + 2pi*n`` and so on that lie between two ends."""
    a, b = evalf(low), evalf(high)
    out: dict[str, Expr] = {}
    for e in found:
        line = _family(e)
        if line is None:
            tries = [e]
        else:
            start, step = evalf(line[0]), evalf(line[1])
            first, last = sorted(((a - start) / step, (b - start) / step))
            if last - first > 200:
                raise MathLimitError("There are too many solutions in that range.", hint="Take a shorter one.")
            tries = [add(line[0], mul(num(k), line[1])) for k in range(ceil(first - 1e-9), floor(last + 1e-9) + 1)]
        for v in map(al.simplify, tries):
            size = evalf(v)
            at_low, at_high = abs(size - a) < 1e-9, abs(size - b) < 1e-9
            if (low_in if at_low else high_in if at_high else a < size < b):
                out[v.key] = v
    return sorted(out.values(), key=evalf)
