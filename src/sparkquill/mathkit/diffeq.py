"""Differential equations: equations that say how something changes, and leave you to find out what it is.

Mirrors ``web/assets/js/core/math/diffeq.js``. The equations come as trees, because ``y(0) = 3`` is no equation about numbers.
Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table. A solution is only given
when it fits: its derivatives are put into the equation, and both sides are compared.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction as Q

from ..errors import MathConvergenceError, MathDomainError, MathError, MathLimitError, MathSyntaxError, MathUnsolvedError
from . import algebra as al
from .algebra import coefficients, factor, number_tree, simplify, together
from .calculus import diff
from .expr import (E, HALF, MINUS, ONE, TWO, ZERO, Expr, add, compile_real, content, decimal, div, evalf, expand, fn, from_tree, has, is_int, is_num, is_zero, letters,
                   mul, neg, num, power, same_value, split_coef, sub, subs, sym, terms_of, tree_of, walk)
from .integrals import integrate
from .syntax import to_text

HOW = "Write it like dsolve(y' = 2x*y), or with a start: dsolve(y' = 2x*y, y(0) = 3)."
UNKNOWN = "SparkQuill can't solve this equation with a formula."
NUMBERS = "euler and ode still find numbers, and a graph can show the slopes."
MAX_STEPS = 1000
MAX_ROWS = 20
CONSTANTS = "CABDEFGHK"
TRIAL = "KLMNPQRSTUVW"   # the numbers to find for a force from outside
FITS = (0.4, 0.9, 1.3, 1.7, 2.2, 0.15)   # where a solution is put back into its equation


def _say(e: Expr) -> str:
    return to_text(tree_of(e))


def _eq(left, right):
    return ("rel", "=", left if isinstance(left, tuple) else tree_of(left), right if isinstance(right, tuple) else tree_of(right))


# --- reading ------------------------------------------------------------------

@dataclass(frozen=True)
class _Problem:
    """An equation with ``y'`` in it: the letters, and the start. ``whole`` is the left side minus the right side."""

    y: str
    x: str
    order: int
    whole: Expr
    tree: tuple
    start: tuple = ()   # (which derivative, at, value)

    @property
    def names(self) -> list[str]:
        return [self.y + "'" * n for n in range(self.order + 1)]

    def constants(self, count: int) -> list[str]:
        """Letters for the numbers that stay open: C, or A and B."""
        taken = {*letters(self.whole), self.x, self.y, *(n for _, a, b in self.start for n in (*letters(a), *letters(b)))}
        free = [c for c in (CONSTANTS if count == 1 else CONSTANTS[1:]) if c not in taken]
        return free[:count]


def _marks(t) -> set[str]:
    """The letters with a mark for a derivative."""
    if t[0] == "sym":
        return {t[1]} if "'" in t[1] else set()
    return set().union(*(_marks(x) for x in t if isinstance(x, tuple)), {t[1]} if t[0] == "call" and "'" in t[1] else set())


def has_marks(t) -> bool:
    """Whether a derivative such as ``y'`` stands somewhere in the tree."""
    return bool(_marks(t))


def read(trees: tuple, most: int = 2) -> _Problem:
    """The equation and what is known about its start."""
    trees = list(trees)
    x = trees.pop()[1] if len(trees) > 1 and trees[-1][0] == "sym" and "'" not in trees[-1][1] else None
    first = trees[0]
    marks = _marks(first)
    if first[0] == "rel" and first[2][0] == "call" and len(first[2][1].rstrip("'")) == 1:
        raise MathSyntaxError("That's only a start. The equation comes first.", hint=HOW)
    if first[0] != "rel" or first[1] != "=" or not marks:
        raise MathSyntaxError("This needs an equation with a derivative in it, such as y' = 2x*y.", hint=HOW)
    ys = {m.rstrip("'") for m in marks}
    if len(ys) != 1:
        raise MathUnsolvedError("There are derivatives of two letters. SparkQuill solves one equation for one letter.")
    y = ys.pop()
    order = max(len(m) - 1 for m in marks)
    if order > most:
        raise MathUnsolvedError("SparkQuill only knows equations with y'." if most == 1 else "SparkQuill solves equations with y' and y'', not with higher derivatives.")
    whole = sub(from_tree(first[2]), from_tree(first[3]))
    others = [n for n in letters(whole) if n.rstrip("'") != y]
    if x is None:
        x = "x" if "x" in others or y != "x" and "t" not in others and y == "y" else "t"
    if x == y:
        raise MathSyntaxError(f"The letter {x} can't stand for both.", hint=HOW)
    return _Problem(y, x, order, whole, first, tuple(_condition(t, y, x) for t in trees[1:]))


def _condition(t, y: str, x: str) -> tuple:
    if t[0] == "rel" and t[1] == "=" and t[2][0] == "call" and t[2][1].rstrip("'") == y and len(t[2]) == 3:
        at, value = from_tree(t[2][2]), from_tree(t[3])
        if not has(at, x) and not has(value, x):
            return len(t[2][1]) - 1, at, value
    raise MathSyntaxError(f"A start is written like {y}(0) = 3.", hint=HOW)


def _by_itself(p: _Problem) -> Expr:
    """What ``y'`` is equal to."""
    if p.order != 1:
        raise MathUnsolvedError("This needs an equation with y' and no higher derivative.")
    cs = coefficients(p.whole, p.y + "'")
    if cs is None or len(cs) != 2:
        raise MathUnsolvedError(f"SparkQuill can't get {p.y}' alone on one side.")
    return simplify(neg(div(cs[0], cs[1])))


# --- writing solutions --------------------------------------------------------

def _nice(e: Expr, open_: tuple):
    """The tree of a solution the way people write it: ``5 + C*e^(-2x)`` and not ``C/e^(2x) + 5``."""
    if e.kind == "+":
        plain = [t for t in terms_of(e) if not any(has(t, c) for c in open_)]
        rest = sorted((t for t in terms_of(e) if any(has(t, c) for c in open_)), key=lambda t: min(open_.index(c) for c in open_ if has(t, c)))
        plain = sorted(plain, key=_fades)   # what fades away comes last
        ts = [_nice(t, open_) for t in plain], [_nice(t, open_) for t in rest]
        if ts[0] and ts[0][0][0] == "neg" and ts[1] and ts[1][0][0] != "neg":
            ts = ts[1], ts[0]
        ts = [*ts[0], *ts[1]]
        first = next((i for i, t in enumerate(ts) if t[0] != "neg"), 0)
        return ("add", ts[first], *ts[:first], *ts[first + 1:])
    if e.kind == "^" and is_num(e.args[1]) and e.args[0].kind == "+":
        q = e.args[1].args[0]
        base = _nice(e.args[0], open_)
        if q == 1:
            return base
        if q < 0:
            return ("div", ("num", "1"), _nice(power(e.args[0], num(-q)), open_))
        if q == Q(1, 2):
            return ("call", "sqrt", base)
        if q == Q(1, 3):
            return ("call", "cbrt", base)
        return ("pow", base, tree_of(num(q)))
    if e.kind == "^" and e.args[0].key == E.key and split_coef(e.args[1])[0] < 0:
        return ("pow", ("const", "e"), tree_of(e.args[1]))
    if e.kind != "*":
        return tree_of(e)
    exps = [f for f in e.args if f.kind == "^" and f.args[0].key == E.key]
    sums = [f for f in e.args if f.kind == "+"]
    lows = [f for f in e.args if f.kind == "^" and f.args[0].kind == "+" and is_num(f.args[1]) and f.args[1].args[0] < 0]
    if not lows and not any(split_coef(f.args[1])[0] < 0 for f in exps) and not any(has(s, c) for s in sums for c in open_):
        return tree_of(e)
    used = {f.key for f in (*exps, *sums, *lows)}
    front = tree_of(mul(*(f for f in e.args if f.key not in used)))
    minus = front[0] == "neg"
    if minus:
        front = front[1]
    below = []
    if front[0] == "div":
        front, below = front[1], [front[2]]
    out = [] if front == ("num", "1") else list(front[1:]) if front[0] == "mul" else [front]
    out += [_nice(f, open_) for f in exps] + [_nice(f, open_) for f in sums]
    top = ("num", "1") if not out else out[0] if len(out) == 1 else ("mul", *out)
    if lows:
        below += [_nice(power(f.args[0], neg(f.args[1])), open_) for f in lows]
    if below:
        top = ("div", top, below[0] if len(below) == 1 else ("mul", *below))
    return ("neg", top) if minus else top


def _fades(e: Expr) -> bool:
    """Whether a term has e to a negative power in it."""
    return any(f.kind == "^" and f.args[0].key == E.key and split_coef(f.args[1])[0] < 0 for f in (e.args if e.kind == "*" else (e,)))


def _no_bars(e: Expr) -> Expr:
    """Without absolute values: the open number takes care of the sign."""
    return simplify(subs(e, {t.key: t.args[0] for t in walk(e) if t.kind == "f" and t.name == "abs"}))


def _fits(p: _Problem, f: Expr) -> bool:
    """Whether the function solves the equation."""
    changes, d = {p.y: f}, f
    for name in p.names[1:]:
        d = diff(d, p.x)
        changes[name] = d
    left = subs(p.whole, changes)
    try:
        if same_value(left, ZERO):
            return True
    except MathError:
        pass
    # the samples can all lie where the function has no value, so look at more places
    names = [n for n in letters(left) if n != p.x]
    run, size, good = compile_real(left), compile_real(d), 0
    for at in (*FITS, *(-v for v in FITS)):
        for c in (0.8, 3.1, -1.6):
            env = {p.x: at, **{n: c + 0.3 * k for k, n in enumerate(names)}}
            try:
                off, big = run(env), size(env)
            except (MathError, OverflowError, ZeroDivisionError):
                continue
            if off != off or abs(off) == math.inf or big != big:
                continue
            if abs(off) > 1e-7 * max(1.0, abs(big)):
                return False
            good += 1
    return good > 1


# --- first order ---------------------------------------------------------------

@dataclass
class _Found:
    """A solution: ``value`` for y with the open number ``c``, or ``rule``, an equation that can't be solved for y."""

    steps: list
    value: Expr | None = None
    rule: tuple | None = None      # (left side with y, right side with x and c)
    note: str = ""
    sign: Expr | None = None       # y is this, plus or minus a root: the middle
    pinned: bool = False           # the start is already in it
    ready: bool = False            # the value is in its best form


def _apart(f: Expr, x: str, y: str) -> tuple[Expr, Expr] | None:
    """``g(x)`` and ``h(y)`` with ``f = g*h``, or None."""
    g, h, left = ONE, ONE, ONE
    whole = factor(together(f))
    for t in whole.args if whole.kind == "*" else (whole,):
        if t.kind == "^" and not has(t.args[0], x) and not has(t.args[0], y) and t.args[1].kind == "+":
            for part in t.args[1].args:
                one = power(t.args[0], part)
                g, h, left = (g, h, mul(left, one)) if has(one, x) and has(one, y) else (g, mul(h, one), left) if has(one, y) else (mul(g, one), h, left)
        elif has(t, x) and has(t, y):
            left = mul(left, t)
        elif has(t, y):
            h = mul(h, t)
        else:
            g = mul(g, t)
    if left.key == "1":
        return g, h
    for a in (ONE, TWO, HALF):
        for b in (ONE, TWO, HALF):
            try:
                c = simplify(subs(left, {x: a, y: b}))
                only_x, only_y = simplify(subs(left, {y: b})), simplify(subs(left, {x: a}))
                if not is_zero(c) and same_value(mul(left, c), mul(only_x, only_y)):
                    return simplify(mul(g, div(only_x, c))), simplify(mul(h, only_y))
            except MathError:
                continue
    return None


def _separated(p: _Problem, g: Expr, h: Expr, c: str) -> _Found:
    x, y = p.x, p.y
    cs = coefficients(h, y)
    if p.start and is_zero(subs(h, {y: p.start[0][2]})):
        v = p.start[0][2]
        return _Found([(f"At {y} = {_say(v)}, the slope is 0. So {y} never moves away from there.", _eq(sym(y), v))], v, pinned=True)
    if cs is not None and len(cs) == 2:
        a, slope = simplify(neg(div(cs[0], cs[1]))), simplify(mul(cs[1], g))
        gap = sub(sym(y), a)
        inner = integrate(slope, x)
        steps = [(f"Everything with {y} goes to the left, everything with {x} to the right.", _eq(div(sym(y + "'"), gap), slope)),
                 (f"Integrate both sides over {x}. On the left, {y}' d{x} is d{y}.", _eq(fn("ln", fn("abs", gap)), ("add", tree_of(inner), ("sym", c)))),
                 (f"Take e to the power of both sides. e^{c} and the sign of the absolute value go into a new {c}.", _eq(gap, _nice(mul(sym(c), _no_bars(power(E, inner))), (c,))))]
        if a.key == "0":
            steps[-1] = (steps[-1][0], _eq(sym(y), _nice(mul(sym(c), _no_bars(power(E, inner))), (c,))))
        return _Found(steps, add(a, mul(sym(c), _no_bars(power(E, inner)))))
    if cs is not None and len(cs) == 3 and (roots := _two_rests(cs, h, y)):
        low, high = roots
        slope = simplify(mul(cs[2], g))
        inner = simplify(mul(sub(high, low), integrate(slope, x)))
        part = div(sub(high, sym(y)), sub(sym(y), low))
        grown = mul(sym(c), _no_bars(power(E, inner)))
        both = mul(sub(sym(y), low), sub(high, sym(y)))
        steps = [(f"Everything with {y} goes to the left, everything with {x} to the right.", _eq(div(sym(y + "'"), both), simplify(neg(slope)))),
                 (f"Partial fractions and logarithms on the left. Multiplied by {_say(simplify(sub(low, high)))}, it's one logarithm.",
                  _eq(fn("ln", fn("abs", part)), ("add", tree_of(inner), ("sym", c)))),
                 (f"Take e to the power of both sides, with a new {c}.", _eq(part, _nice(grown, (c,)))), (f"Solve for {y}.", None)]
        if p.start:
            _, at, want = p.start[0]
            here = simplify(subs(_no_bars(power(E, inner)), {x: at}))
            k = simplify(div(sub(high, want), mul(sub(want, low), here)))
            steps[-1:] = [(f"Put in the start, {y}({_say(at)}) = {_say(want)}.", _eq(sym(c), k)), steps[-1]]
            up, under = (num(k.args[0].numerator), num(k.args[0].denominator)) if is_num(k) else (k, ONE)
            grown = _no_bars(power(E, inner))
            top, low_ = (simplify_terms(add(mul(under, v), mul(up, w, grown))) for v, w in ((high, low), (ONE, ONE)))
            if _below_zero(low_):
                top, low_ = simplify_terms(neg(top)), simplify_terms(neg(low_))
            share = content(top) if top.key != "0" else Q(1)
            other = content(low_)
            both = _shared(share, other)
            return _Found(steps, div(mul(num(1 / both), expand(top)) if top.kind != "+" else expand(mul(num(1 / both), top)), expand(mul(num(1 / both), low_))), pinned=True, ready=True)
        top = add(high, mul(low, grown))
        return _Found(steps, div(top, add(ONE, grown)), note=_lost(y, [low]))
    up, right = integrate(simplify(div(ONE, h)), y), integrate(g, x)
    steps = [(f"Everything with {y} goes to the left, everything with {x} to the right.", _eq(mul(sym(y + "'"), simplify(div(ONE, h))), g)),
             (f"Integrate both sides. One + {c} is enough.", _eq(up, _plus(right, c)))]
    note = ""
    try:
        zeros = al.solve(h, ZERO, y)
        note = "" if zeros.everything or zeros.periodic else _lost(y, zeros.exact)
    except MathError:
        pass
    return _undone(p, up, right, c, steps, note)


def _below_zero(e: Expr) -> bool:
    """Whether most of the terms are subtracted."""
    return sum(1 if split_coef(t)[0] > 0 else -1 for t in terms_of(e)) < 0


def _shared(a: Q, b: Q) -> Q:
    """The largest number that both are whole multiples of."""
    low = math.lcm(a.denominator, b.denominator)
    return Q(math.gcd(int(a * low), int(b * low)), low)


def _lost(y: str, values: list) -> str:
    if not values or any(has(v, "#i") for v in values):
        return ""
    names = [f"{y} = {_say(v)}" for v in values]
    said = " and ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names)
    return f"{said} {'is a solution' if len(values) == 1 else 'are solutions'}, too. Dividing lost {'it' if len(values) == 1 else 'them'}, because there you divide by 0."


def _plus(e: Expr, c: str):
    if e.key == "0":
        return ("sym", c)
    t = tree_of(e)
    return ("add", *(t[1:] if t[0] == "add" else (t,)), ("sym", c))


def _two_rests(cs: list, h: Expr, y: str) -> tuple[Expr, Expr] | None:
    """The two places where a quadratic slope is 0."""
    if cs[0].key == "0":
        return None if cs[1].key == "0" else (ZERO, simplify(neg(div(cs[1], cs[2]))))
    if not all(is_num(c) for c in cs):
        return None
    found = al.solve(h, ZERO, y).exact
    if len(found) != 2 or any(has(r, "#i") for r in found):
        return None
    return tuple(sorted(found, key=evalf))


def _undone(p: _Problem, up: Expr, right: Expr, c: str, steps: list, note: str) -> _Found:
    """Solves ``up(y) = right(x) + C`` for y, one step after the other."""
    x, y = p.x, p.y
    left = up
    # what is only multiplied or added goes first, and C takes it in
    while True:
        k, rest = _number_in_front(left, y)
        if left.kind == "+":
            loose = [t for t in left.args if not has(t, y)]
            if loose:
                left = sub(left, add(*loose))
                right = sub(right, add(*loose))
                continue
        if k.key != "1":
            left, right = rest, expand(div(right, k))
            continue
        break
    right = simplify(right) if right.key != "0" else ZERO
    opened = add(right, sym(c))
    if left.key != up.key:
        steps.append((f"Tidy up. A number times {c} is just another {c}.", _eq(left, _plus(right, c))))
    value: Expr | None = None
    if p.start:
        _, at, want = p.start[0]
        value = simplify(sub(subs(left, {y: want}), subs(right, {x: at})))
        steps.append((f"Put in the start, {y}({_say(at)}) = {_say(want)}.", _eq(sym(c), value)))
        opened = add(right, value)
        if right.key == "0":
            opened = value
    out, middle = _peel(left, opened, y, p.start[0][2] if p.start else None)
    pinned = bool(p.start)
    if out is None:
        said = _plus(right, c) if not pinned else tree_of(simplify(opened))
        if middle is not None:
            return _Found(steps, None, (tree_of(left), said), note or f"With a start, you know which of the two roots {y} is.", pinned=pinned)
        return _Found(steps, None, (tree_of(left), said), note or f"This can't be solved for {y} with the functions here, so the equation is the answer.", pinned=pinned)
    return _Found(steps, out, note=note, pinned=pinned)


def _number_in_front(e: Expr, y: str) -> tuple[Expr, Expr]:
    if e.kind != "*":
        return ONE, e
    free = [f for f in e.args if not has(f, y)]
    return mul(*free), mul(*(f for f in e.args if has(f, y)))


def _peel(left: Expr, right: Expr, y: str, start: Expr | None) -> tuple[Expr | None, Expr | None]:
    """``y`` from ``left(y) = right``. The second value is given when only the sign of a root is open."""
    while left.key != y:
        k, rest = _number_in_front(left, y)
        if k.key != "1":
            left, right = rest, div(right, k)
        elif left.kind == "+":
            mine = [t for t in left.args if has(t, y)]
            if len(mine) != 1:
                return None, None
            left, right = mine[0], sub(right, add(*(t for t in left.args if not has(t, y))))
        elif left.kind == "^" and left.args[0].key == E.key:
            left, right = left.args[1], fn("ln", right)
        elif left.kind == "^" and is_num(left.args[1]):
            q = left.args[1].args[0]
            root = power(right, num(1 / q))
            if q.numerator % 2 == 0:
                if start is None:
                    return None, root
                if evalf(subs(left.args[0], {y: start})) < 0:
                    root = neg(root)
            left, right = left.args[0], root
        elif left.kind == "f" and left.name in ("ln", "atan", "asin", "asinh", "tanh", "sinh") and left.args[0].kind != "f":
            back = {"ln": lambda v: power(E, v), "atan": lambda v: fn("tan", v), "asin": lambda v: fn("sin", v), "asinh": lambda v: fn("sinh", v),
                    "tanh": lambda v: fn("atanh", v), "sinh": lambda v: fn("asinh", v)}[left.name]
            left, right = left.args[0], back(right)
        else:
            return None, None
    return right, None


def _linear(p: _Problem, f: Expr, cs: list, c: str) -> _Found:
    x, y = p.x, p.y
    lean, push = simplify(neg(cs[1])), simplify(cs[0])
    total = integrate(lean, x)
    helper = _no_bars(power(E, total))
    both = simplify(mul(helper, push))
    inner = integrate(both, x)
    steps = [(f"Bring it into the form {y}' + p*{y} = q.", _eq(("add", ("sym", y + "'"), *_signed(mul(lean, sym(y)))), push)),
             (f"The helpful factor is e to the power of the integral of p, which is {_say(total)}.", tree_of(helper)),
             (f"Multiply by it. The left side is now the derivative of the factor times {y}.", _eq(("call", "diff", tree_of(mul(helper, sym(y))), ("sym", x)), both)),
             ("Integrate both sides.", _eq(mul(helper, sym(y)), _plus(inner, c))),
             (f"Divide by {_say(helper)}.", None)]
    first = expand(simplify(div(inner, helper)))
    return _Found(steps, add(first, mul(sym(c), simplify(div(ONE, helper)))))


def _signed(e: Expr) -> tuple:
    return (tree_of(e),)


def _bernoulli(p: _Problem, f: Expr, c: str) -> _Found | None:
    """``y' = p*y + q*y^n``: with v = y^(1 - n) it becomes linear."""
    x, y = p.x, p.y
    found: dict[str, tuple[Q, list]] = {}
    for t in terms_of(expand(f)):
        n, rest = Q(0), []
        for part in t.args if t.kind == "*" else (t,):
            if part.key == y:
                n += 1
            elif part.kind == "^" and part.args[0].key == y and is_num(part.args[1]):
                n += part.args[1].args[0]
            elif has(part, y):
                return None
            else:
                rest.append(part)
        found.setdefault(str(n), (n, []))[1].append(mul(*rest))
    powers = [n for n, _ in found.values()]
    if len(powers) != 2 or Q(1) not in powers or Q(0) in powers:
        return None
    n = next(v for v in powers if v != 1)
    one, other = (add(*found[str(v)][1]) for v in (Q(1), n))
    k = num(1 - n)
    v = next(letter for letter in "vuw" if letter not in (x, y, c))
    eq = _Problem(v, x, 1, sub(sym(v + "'"), mul(k, add(mul(one, sym(v)), other))), ())
    inside = _first(eq, c)
    if inside.value is None:
        return None
    steps = [(f"With the new letter {v} = {_say(power(sym(y), k))}, the equation becomes linear. {v}' is {_say(mul(k, power(sym(y), num(-n))))}*{y}'.",
              _eq(sym(v + "'"), _by_itself(eq))), *inside.steps, ("So:", _eq(sym(v), _nice(inside.value, (c,))))]
    return _back(p, power(sym(y), k), inside.value, c, steps, f"{y} = 0 is a solution, too." if n > 0 else "")


def _back(p: _Problem, left: Expr, value: Expr, c: str, steps: list, note: str) -> _Found:
    """From a new letter back to y, when ``left`` is what the letter stands for."""
    x, y = p.x, p.y
    steps.append((f"Put {y} back in.", _eq(left, _nice(value, (c,)))))
    if p.start:
        _, at, want = p.start[0]
        k = _open_number(subs(value, {x: at}), simplify(subs(left, {y: want, x: at})), c)
        steps.append((f"Put in the start, {y}({_say(at)}) = {_say(want)}.", _eq(sym(c), k)))
        value = simplify(subs(value, {c: k}))
    out, middle = _peel(left, value, y, p.start[0][2] if p.start else None)
    if out is None:
        return _Found(steps, None, (tree_of(left), _nice(value, (c,))), note, pinned=bool(p.start))
    return _Found(steps, out, note=note, pinned=bool(p.start))


def _open_number(e: Expr, want: Expr, c: str) -> Expr:
    """The number c that makes ``e`` equal to ``want``."""
    found = al.solve(e, want, c)
    if found.everything or not found.exact:
        raise MathDomainError("No solution of this kind goes through the start.")
    return found.exact[0]


def _same_scale(p: _Problem, f: Expr, c: str) -> _Found | None:
    """A slope that only depends on y/x: the new letter v = y/x."""
    x, y = p.x, p.y
    v = next(letter for letter in "vuw" if letter not in (x, y, c))
    inside = subs(f, {y: mul(sym(v), sym(x))})
    shape = simplify(inside)
    if has(shape, x):
        shape = simplify(subs(inside, {x: ONE}))
        if not same_value(shape, inside):
            return None
    eq = _Problem(v, x, 1, sub(sym(v + "'"), div(sub(shape, sym(v)), sym(x))), ())
    found = _first(eq, c)
    steps = [(f"The slope only depends on {y}/{x}. Call it {v}, so {y} = {x}*{v} and {y}' = {v} + {x}*{v}'.", _eq(sym(v + "'"), _by_itself(eq))), *found.steps]
    ratio = div(sym(y), sym(x))
    if found.value is not None:
        steps.append(("So:", _eq(sym(v), _nice(found.value, (c,)))))
        return _back(p, ratio, found.value, c, steps, found.note.replace(f"{v} = ", f"{y}/{x} = "))
    left, right = (from_tree(t) for t in found.rule)
    left = subs(left, {v: ratio})
    if p.start:
        _, at, want = p.start[0]
        k = _open_number(subs(right, {x: at}), simplify(subs(left, {y: want, x: at})), c)
        steps.append((f"Put in the start, {y}({_say(at)}) = {_say(want)}.", _eq(sym(c), k)))
        right = simplify(subs(right, {c: k}))
        out, _ = _peel(left, right, y, want)
        if out is not None:
            return _Found(steps, simplify(out), pinned=True)
    return _Found(steps, None, (tree_of(left), _nice(right, (c,))), found.note.replace(f"{v} = ", f"{y}/{x} = "), pinned=bool(p.start))


def _exact(p: _Problem, c: str) -> _Found | None:
    """``M + N*y' = 0`` when M and N are the slopes of one function of x and y."""
    x, y = p.x, p.y
    m, n = coefficients(p.whole, y + "'")
    if not same_value(diff(m, y), diff(n, x)):
        up, n = al.as_fraction(together(_by_itself(p)))
        m = neg(up)
        if not same_value(diff(m, y), diff(n, x)):
            return None
    part = integrate(m, x) if has(m, x) else mul(m, sym(x))
    rest = simplify(sub(n, diff(part, y)))
    whole = expand(simplify(add(part, integrate(rest, y) if rest.key != "0" else ZERO)))
    steps = [(f"Everything on one side: M + N*{y}' = 0.", _eq(("add", tree_of(m), ("mul", tree_of(n), ("sym", y + "'"))), ZERO)),
             (f"The derivative of M for {y} and of N for {x} are the same, so both come from one function F.", _eq(sym("F"), whole)),
             ("The equation says that F never changes.", _eq(whole, sym(c)))]
    if whole.kind == "+" and content(whole) != 1:
        whole = expand(div(whole, num(content(whole))))
        steps.append((f"Tidy up. A number times {c} is just another {c}.", _eq(whole, sym(c))))
    right: Expr = sym(c)
    if p.start:
        _, at, want = p.start[0]
        right = simplify(subs(whole, {x: at, y: want}))
        steps.append((f"Put in the start, {y}({_say(at)}) = {_say(want)}.", _eq(sym(c), right)))
    return _Found(steps, None, (tree_of(whole), tree_of(right)), pinned=bool(p.start))


def _first(p: _Problem, c: str) -> _Found:
    """A way that works for an equation with y'."""
    x, y = p.x, p.y
    f = _by_itself(p)
    if not has(f, y):
        inner = integrate(f, x) if f.key != "0" else ZERO
        return _Found([(f"There's no {y} on the right side, so integrate.", _eq(sym(y), _plus(inner, c)))], add(inner, sym(c)))
    tries = []
    if (split := _apart(f, x, y)) is not None:
        tries.append(lambda: _separated(p, *split, c))
    cs = coefficients(f, y)
    if cs is not None and len(cs) == 2:
        tries.append(lambda: _linear(p, f, cs, c))
    tries += [lambda: _bernoulli(p, f, c), lambda: _exact(p, c), lambda: _same_scale(p, f, c)]
    rule = None
    for way in tries:
        try:
            found = way()
        except (MathUnsolvedError, MathLimitError):
            continue
        if found is not None and found.value is None:
            rule = rule or found   # good, but a formula for y is better
        elif found is not None and _fits(p, found.value):
            return found
    if rule is not None:
        return rule
    raise MathUnsolvedError(UNKNOWN, hint=NUMBERS)


def _solve_first(p: _Problem) -> tuple:
    if len(p.start) > 1 or p.start and p.start[0][0]:
        raise MathSyntaxError(f"An equation with {p.y}' needs one start, such as {p.y}(0) = 3.")
    c = p.constants(1)[0]
    f = _by_itself(p)
    found = _first(p, c)
    steps = found.steps
    if not (p.tree[2] == ("sym", p.y + "'")):
        steps = [(f"Get {p.y}' alone.", _eq(sym(p.y + "'"), f)), *steps]
    if found.value is None:
        value = ("rel", "=", *found.rule)
        return value, [*steps, ("So this is the answer:", value)] if steps[-1][1] != value else steps, found.note, None
    out, open_ = found.value, (c,)
    if p.start and not found.pinned:
        _, at, want = p.start[0]
        here = simplify(subs(out, {p.x: at}))
        k = _open_number(here, want, c)
        steps.append((f"{_general(p, out, c)} Put in the start, {p.y}({_say(at)}) = {_say(want)}.", _eq(here, want)))
        steps.append((f"Solve for {c}.", _eq(sym(c), k)))
        out = subs(out, {c: k})
    if p.start:
        out, open_ = out if found.ready else _short(out), ()
        found.note = ""
    value = _eq(sym(p.y), _nice(out, open_))
    if steps and steps[-1][1] is None:
        steps[-1] = (steps[-1][0], value)
    elif steps[-1][1] != value:
        steps.append(("So this is the function:" if p.start else "So these are all the solutions:" if not found.note else "So:", value))
    return value, steps, found.note, None


def _general(p: _Problem, out: Expr, c: str) -> str:
    return f"All solutions together: {p.y} = {to_text(_nice(out, (c,)))}."


def _short(e: Expr) -> Expr:
    """A solution without open numbers, tidied, as long as it still says the same."""
    out = simplify(e)
    if out.kind in ("*", "^") and any(f.kind == "^" and f.args[0].kind == "+" and is_num(f.args[1]) and f.args[1].args[0] < 0 for f in (out.args if out.kind == "*" else (out,))):
        out = _whole_below(out)
    wide = expand(out)
    return wide if wide.kind == "+" and len(str(wide)) <= len(str(out)) else out


def _whole_below(e: Expr) -> Expr:
    """``100/(1 + 4e^(-x))`` and not ``1/(1/100 + e^(-x)/25)``: whole numbers below, and as small as they can be."""
    front, rest = split_coef(e)
    parts = list(rest.args) if rest.kind == "*" else [rest]
    for i, f in enumerate(parts):
        if f.kind == "^" and f.args[0].kind == "+" and f.args[1].key == "-1" and any(is_num(t) for t in f.args[0].args):
            shared = content(f.args[0]) * (-1 if next(t for t in f.args[0].args if is_num(t)).args[0] < 0 else 1)
            q = front / shared   # the number below is positive
            parts[i] = power(add(*(mul(num(q.denominator / shared), t) for t in f.args[0].args)), MINUS)
            return mul(num(q.numerator), *parts)
    return e


# --- second order ---------------------------------------------------------------

def _pull(e: Expr, x: str) -> list[tuple] | None:
    """The force from outside in pieces ``(power of x, alpha, beta, number in front of cos, and of sin)``, or None."""
    out = []
    for t in terms_of(expand(e)):
        n, alpha, beta, wave, rest = 0, ZERO, ZERO, "", [ONE]
        for f in t.args if t.kind == "*" else (t,):
            if not has(f, x):
                rest.append(f)
            elif f.key == x:
                n += 1
            elif f.kind == "^" and f.args[0].key == x and is_int(f.args[1]) and 0 < f.args[1].args[0] <= 8:
                n += int(f.args[1].args[0])
            elif f.kind == "^" and f.args[0].key == E.key and (cs := coefficients(f.args[1], x)) is not None and len(cs) == 2:
                alpha = add(alpha, cs[1])
                rest.append(power(E, cs[0]))
            elif f.kind == "f" and f.name in ("sin", "cos") and not wave and (cs := coefficients(f.args[0], x)) is not None and len(cs) == 2 and cs[0].key == "0":
                wave, beta = f.name, cs[1]
            else:
                return None
        k = mul(*rest)
        out.append((n, alpha, beta, ZERO if wave == "sin" else k, k if wave == "sin" else ZERO))
    return out


def _times_i(a: tuple, b: tuple) -> tuple:
    return add(mul(a[0], b[0]), neg(mul(a[1], b[1]))), add(mul(a[0], b[1]), mul(a[1], b[0]))


def _over(a: tuple, b: tuple) -> tuple:
    size = add(mul(b[0], b[0]), mul(b[1], b[1]))
    top = _times_i(a, (b[0], neg(b[1])))
    return simplify(div(top[0], size)), simplify(div(top[1], size))


def _answer_to(pieces: list, a: Expr, b: Expr, c: Expr, x: str) -> tuple[Expr, list, list]:
    """One solution for a push of the form polynomial times e^(alpha*x) times a wave, worked out with complex numbers.
    Gives the function, the trial function as a tree, and the values of its letters."""
    groups: dict[str, list] = {}
    for piece in pieces:
        groups.setdefault(f"{piece[1].key}|{piece[2].key}", []).append(piece)
    total, trial, values, names = ZERO, [], [], iter(TRIAL)
    for group in groups.values():
        alpha, beta = group[0][1:3]
        top = max(g[0] for g in group)
        want = [(add(*(g[3] for g in group if g[0] == n)), neg(add(*(g[4] for g in group if g[0] == n)))) for n in range(top + 1)]
        s = (alpha, beta)
        square = _times_i(s, s)
        at = tuple(simplify(add(mul(a, square[i]), mul(b, s[i]), c if i == 0 else ZERO)) for i in (0, 1))
        slope = tuple(simplify(add(mul(TWO, a, s[i]), b if i == 0 else ZERO)) for i in (0, 1))
        bend = (mul(TWO, a), ZERO)
        hits = 0 if not (is_zero(at[0]) and is_zero(at[1])) else 1 if not (is_zero(slope[0]) and is_zero(slope[1])) else 2
        d = [(ZERO, ZERO)] * (top + 5)
        for k in range(top, -1, -1):   # x^k on both sides gives the number in front of x^(k + hits)
            j = k + hits
            rest = want[k]
            for order, factor_ in ((1, slope), (2, bend)):
                if order <= hits or j - hits + order > top + hits:
                    continue
                m = num(math.perm(k + order, order))
                part = _times_i(d[k + order], factor_)
                part = tuple(mul(m, num(1, math.factorial(order)), v) for v in part)
                rest = (sub(rest[0], part[0]), sub(rest[1], part[1]))
            lead = (at, slope, bend)[hits]
            m = num(math.perm(j, hits), math.factorial(hits))
            d[j] = _over(rest, (mul(m, lead[0]), mul(m, lead[1])))
        grow = power(E, mul(alpha, sym(x)))
        cos, sin = (fn(w, mul(beta, sym(x))) for w in ("cos", "sin"))
        still = beta.key == "0"
        for part, wave in ((0, None),) if still else ((0, cos), (1, sin)):
            row = []
            for k in range(top + hits, hits - 1, -1):
                v = d[k][0] if part == 0 else neg(d[k][1])
                letter = next(names, None)
                if letter is None:
                    raise MathLimitError("That is too long for a trial function.")
                values.append(_eq(sym(letter), simplify(v)))
                row.append(mul(sym(letter), power(sym(x), num(k - hits))))
                total = add(total, mul(v, power(sym(x), num(k)), grow, *(() if wave is None else (wave,))))
            t = ("add", *(tree_of(r) for r in row)) if len(row) > 1 else tree_of(row[0])
            front = [] if hits == 0 else [tree_of(power(sym(x), num(hits)))]
            back = [] if alpha.key == "0" else [_nice(grow, ())]
            back += [] if wave is None else [tree_of(wave)]
            made = [*front, t, *back]
            trial.append(made[0] if len(made) == 1 else ("mul", *made))
    return simplify_terms(total), trial, values


def simplify_terms(e: Expr) -> Expr:
    """Each term on its own, so that sums of waves stay sums of waves."""
    return add(*(mul(simplify(split_coef(t)[1]), num(split_coef(t)[0])) for t in terms_of(expand(e))))


def _characteristic(a: Expr, b: Expr, c: Expr, x: str) -> tuple[Expr, Expr, list, tuple]:
    """The two building blocks of the solutions, and how they were found."""
    r = "r"
    line = add(mul(a, power(sym(r), TWO)), mul(b, sym(r)), c)
    steps = [(f"Try e^({r}*{x}). Every derivative brings down one {r}, so {r} has to solve this:", _eq(line, ZERO))]
    under = simplify(sub(mul(b, b), mul(num(4), a, c)))
    if letters(under):
        raise MathUnsolvedError("The numbers in front have to be known, so that SparkQuill can tell which case it is.")
    middle = simplify(div(neg(b), mul(TWO, a)))
    v = sym(x)
    size = evalf(under)
    if is_zero(under):
        steps.append((f"There's only one {r}. Then x times the function is the second one.".replace("x times", f"{x} times"), _eq(sym(r), middle)))
        one = power(E, mul(middle, v))
        return one, mul(v, one), steps, (1, middle, ZERO)
    gap = simplify(div(power(under if size > 0 else neg(under), HALF), mul(TWO, a)))
    if evalf(gap) < 0:
        gap = simplify(neg(gap))
    if size > 0:
        high, low = simplify(add(middle, gap)), simplify(sub(middle, gap))
        steps.append(("Two solutions, so two building blocks.", ("or", _eq(sym(r), high), _eq(sym(r), low))))
        return power(E, mul(high, v)), power(E, mul(low, v)), steps, (2, high, low)
    root = ("mul", tree_of(gap), ("const", "i")) if gap.key != "1" else ("const", "i")
    steps.append((f"Two complex solutions. By Euler's formula, {'the real part gives e to a power, and ' if middle.key != '0' else ''}the i gives waves.",
                  _eq(sym(r), ("pm", tree_of(middle), root))))
    grow = power(E, mul(middle, v))
    return mul(grow, fn("cos", mul(gap, v))), mul(grow, fn("sin", mul(gap, v))), steps, (0, middle, gap)


def _together(u: Expr, w: Expr, kind: tuple, x: str, names: list) -> Expr:
    """``A*u + B*w`` with what both share in front."""
    a, b = (n if isinstance(n, Expr) else sym(n) for n in names)
    if kind[0] == 1:
        return mul(add(a, mul(b, sym(x))), power(E, mul(kind[1], sym(x))))
    if kind[0] == 0 and kind[1].key != "0":
        v = mul(kind[2], sym(x))
        return mul(power(E, mul(kind[1], sym(x))), add(mul(a, fn("cos", v)), mul(b, fn("sin", v))))
    return add(mul(a, u), mul(b, w))


def _solve_second(p: _Problem) -> tuple:
    x, y = p.x, p.y
    top = coefficients(p.whole, y + "''")
    if top is None or len(top) != 2:
        raise MathUnsolvedError(f"SparkQuill can't get {y}'' alone on one side.")
    middle = coefficients(top[0], y + "'")
    low = coefficients(middle[0], y) if middle is not None and len(middle) < 3 else None
    b = middle[1] if middle is not None and len(middle) == 2 else ZERO
    if low is None or len(low) > 2 or any(has(v, n) for v in (top[1], b) for n in (y, y + "'")) or has(low[-1], y):
        raise MathUnsolvedError(f"SparkQuill solves equations with {y}'' only when {y}, {y}' and {y}'' stand alone, with numbers in front.")
    a, c, push = simplify(top[1]), low[1] if len(low) == 2 else ZERO, simplify(neg(low[0]))
    names = p.constants(2)
    if len(p.start) not in (0, 2):
        raise MathSyntaxError(f"An equation with {y}'' needs two facts to start from, such as {y}(0) = 1 and {y}'(0) = 0.")
    if any(has(v, x) for v in (a, b, c)):
        u, w, steps, kind = _with_powers(p, a, b, c, push)
    else:
        if split_coef(a)[0] < 0:
            a, b, c, push = neg(a), neg(b), neg(c), neg(push)
        if not is_zero(b) or not is_zero(c):
            u, w, steps, kind = _characteristic(a, b, c, x)
        else:
            return _twice(p, simplify(div(push, a)), names)
    extra = ZERO
    if push.key != "0":
        said = _eq(sym(y), _nice(_together(u, w, kind, x, names), tuple(names)))
        steps.append((f"Without {_say(push)} on the right side, these are the solutions.", said))
        pieces = _pull(push, x)
        if pieces is not None:
            extra, trial, values = _answer_to(pieces, a, b, c, x)
            shown = trial[0] if len(trial) == 1 else ("add", *trial)
            why = f" The usual trial function already solves the left side, so there's an extra {x}." if any(t[0] == "mul" and t[1] in (("sym", x), ("pow", ("sym", x), ("num", "2"))) for t in trial) else ""
            steps.append((f"One more function is enough for the right side. Try one of the same kind, with open numbers.{why}", _eq(sym(y), shown)))
            steps.append(("Put it in and compare both sides.", values[0] if len(values) == 1 else ("seq", *values)))
        else:
            extra = _varied(u, w, a, push, x, steps)
    out = add(extra, _together(u, w, kind, x, names))
    if not _fits(p, out):
        raise MathUnsolvedError(UNKNOWN, hint=NUMBERS)
    return _with_start(p, out, u, w, kind, extra, names, steps)


def _twice(p: _Problem, push: Expr, names: list) -> tuple:
    once = integrate(push, p.x) if push.key != "0" else ZERO
    both = integrate(once, p.x) if once.key != "0" else ZERO
    a, b = sym(names[0]), sym(names[1])
    out = add(both, mul(a, sym(p.x)), b)
    steps = [(f"There's no {p.y} and no {p.y}' in it, so integrate twice.", _eq(sym(p.y + "'"), _plus(once, names[0])))]
    if not _fits(p, out):
        raise MathUnsolvedError(UNKNOWN, hint=NUMBERS)
    return _with_start(p, out, sym(p.x), ONE, None, both, names, steps)


def _with_powers(p: _Problem, a: Expr, b: Expr, c: Expr, push: Expr) -> tuple:
    """``a*x^2*y'' + b*x*y' + c*y = 0``: powers of x solve it."""
    x = sym(p.x)
    a0, b0, c0 = simplify(div(a, power(x, TWO))), simplify(div(b, x)), simplify(c)
    if any(has(v, p.x) for v in (a0, b0, c0)) or push.key != "0" or letters(add(a0, b0, c0)):
        raise MathUnsolvedError(f"SparkQuill solves equations with {p.y}'' only when there are numbers in front of {p.y}, {p.y}' and {p.y}''.", hint=NUMBERS)
    r = sym("r")
    line = expand(add(mul(a0, r, sub(r, ONE)), mul(b0, r), c0))
    steps = [(f"The powers of {p.x} fit the derivatives, so try {p.x}^r.", _eq(line, ZERO))]
    _, h1, h0 = (*reversed(coefficients(line, "r")),)
    under = simplify(sub(mul(h1, h1), mul(num(4), a0, h0)))
    middle = simplify(div(neg(h1), mul(TWO, a0)))
    log = fn("ln", x)
    if is_zero(under):
        steps.append((f"There's only one r. Then ln({p.x}) times the function is the second one.", _eq(r, middle)))
        return power(x, middle), mul(log, power(x, middle)), steps, (3,)
    if evalf(under) < 0:
        gap = simplify(div(power(neg(under), HALF), mul(TWO, a0)))
        gap = gap if evalf(gap) > 0 else neg(gap)
        steps.append((f"Two complex solutions, so there are waves of ln({p.x}).", _eq(r, ("pm", tree_of(middle), ("mul", tree_of(gap), ("const", "i"))))))
        return mul(power(x, middle), fn("cos", mul(gap, log))), mul(power(x, middle), fn("sin", mul(gap, log))), steps, (3,)
    gap = simplify(div(power(under, HALF), mul(TWO, a0)))
    gap = gap if evalf(gap) > 0 else neg(gap)
    high, low = simplify(add(middle, gap)), simplify(sub(middle, gap))
    steps.append(("Two solutions, so two building blocks.", ("or", _eq(r, high), _eq(r, low))))
    return power(x, high), power(x, low), steps, (3,)


def _varied(u: Expr, w: Expr, a: Expr, push: Expr, x: str, steps: list) -> Expr:
    """One solution for any push: the numbers in front of the building blocks become functions."""
    wronskian = simplify(sub(mul(u, diff(w, x)), mul(w, diff(u, x))))
    share = simplify(div(push, mul(a, wronskian)))
    one, two = (integrate(simplify(mul(f, share)), x) for f in (w, u))
    steps.append((f"No trial function fits {_say(push)}. Let the numbers in front of the building blocks change with {x}. These are the two functions, from integrals:",
                  ("seq", tree_of(simplify(neg(one))), tree_of(two))))
    return simplify(sub(mul(two, w), mul(one, u)))


def _with_start(p: _Problem, out: Expr, u: Expr, w: Expr, kind: tuple | None, extra: Expr, names: list, steps: list) -> tuple:
    x, y = p.x, p.y
    value = _eq(sym(y), _nice(out, tuple(names)))
    if not p.start:
        steps.append(("So these are all the solutions:", value))
        return value, steps, "", None
    steps.append(("All solutions together:", value))
    rows = []
    for order, at, want in p.start:
        if order > 1:
            raise MathSyntaxError(f"A start is a value of {y} or {y}'.")
        fs = [f if order == 0 else diff(f, x) for f in (u, w, extra, out)]
        here = [simplify(subs(f, {x: at})) for f in fs]
        rows.append((here[0], here[1], simplify(sub(want, here[2]))))
        steps.append((f"Put in {y}{chr(39) * order}({_say(at)}) = {_say(want)}.", _eq(_nice(add(here[2], mul(here[0], sym(names[0])), mul(here[1], sym(names[1]))), tuple(names)), want)))
    (a, b, e), (c, d, f) = rows
    det = simplify(sub(mul(a, d), mul(b, c)))
    if is_zero(det):
        free = is_zero(sub(mul(a, f), mul(c, e))) and is_zero(sub(mul(b, f), mul(d, e)))
        raise MathUnsolvedError("Infinitely many solutions fit both facts." if free else "No solution fits both facts.")
    first, second = simplify(div(sub(mul(e, d), mul(b, f)), det)), simplify(div(sub(mul(a, f), mul(e, c)), det))
    steps.append((f"Solve for {names[0]} and {names[1]}.", ("seq", _eq(sym(names[0]), first), _eq(sym(names[1]), second))))
    done = add(extra, _together(u, w, kind, x, [first, second])) if kind is not None and kind[0] != 3 else add(extra, mul(first, u), mul(second, w))
    value = _eq(sym(y), _nice(done, ()))
    steps.append(("Put them in.", value))
    return value, steps, "", None


# --- the tools --------------------------------------------------------------------

def dsolve(*trees) -> tuple:
    """The functions that solve a differential equation, or the one through a start."""
    p = read(trees)
    return _solve_first(p) if p.order == 1 else _solve_second(p)


def is_solution(f, *trees) -> tuple:
    """Whether a function solves a differential equation: its derivatives are put in."""
    p = read(trees)
    if f[0] == "rel" and f[1] == "=" and f[2] == ("sym", p.y):
        f = f[3]
    e = from_tree(f)
    if has(e, p.y):
        raise MathSyntaxError(f"The function has to be written without {p.y}, such as {p.y} = {p.x}^2.")
    steps, changes, d = [], {p.y: e}, e
    for name in p.names[1:]:
        d = simplify(diff(d, p.x))
        changes[name] = d
        steps.append((f"Take the derivative{' again' if len(name) > len(p.y) + 1 else ''}.", _eq(sym(name), d)))
    left, right = (simplify(subs(from_tree(t), changes)) for t in p.tree[2:])
    good = same_value(left, right) or is_zero(simplify(sub(left, right)))
    steps.append(("Put everything into the equation. Both sides are the same for every " + p.x + "." if good else "Put everything into the equation. The two sides are not the same.", ("rel", "=" if good else "!=", tree_of(left), tree_of(right))))
    for order, at, want in p.start:
        g = e
        for _ in range(order):
            g = diff(g, p.x)
        here = simplify(subs(g, {p.x: at}))
        fine = same_value(here, want)
        good = good and fine
        steps.append((f"{'The start fits, too' if fine else 'The start does not fit'}: {p.y}{chr(39) * order}({_say(at)}) is {_say(here)}{'' if fine else ', not ' + _say(want)}.", None))
    return good, steps, "", None


def opening(eq, start, end, count) -> tuple:
    """What every method with steps needs: the problem, the slope as an expression, the start, the width and the number of steps."""
    p = read((eq, start), 1)
    f = _by_itself(p)
    if any(n not in (p.x, p.y) for n in letters(f)):
        raise MathSyntaxError(f"Only {p.x} and {p.y} can be in the equation.")
    end, count = from_tree(end), from_tree(count)
    if not is_int(count) or not 1 <= count.args[0] <= MAX_STEPS:
        raise MathLimitError(f"The number of steps is a whole number from 1 to {MAX_STEPS}.")
    n = int(count.args[0])
    order, at, want = p.start[0]
    if order:
        raise MathSyntaxError(f"A start is written like {p.y}(0) = 3.", hint=HOW)
    x0, y, last = evalf(at), evalf(want), evalf(end)
    return p, f, x0, y, (last - x0) / n, n


def shown_rows(n: int) -> set[int]:
    """Which of the lines 0 to n are in the table: all of them, or eleven."""
    return set(range(n + 1)) if n <= MAX_ROWS else {(2 * k * n + 10) // 20 for k in range(11)}


def euler(eq, start, end, count) -> tuple:
    """Small straight steps along the slopes, with a table."""
    p, f, x0, y, h, n = opening(eq, start, end, count)
    run, rows, show = compile_real(f), [], shown_rows(n)
    for k in range(n + 1):
        x = x0 + k * h
        if y != y or abs(y) > 1e300:
            raise MathConvergenceError("The steps run away to infinity before the end.")
        slope = run({p.x: x, p.y: y}) if k < n else 0.0
        if k in show:
            rows.append([decimal(x, 8), decimal(y, 8), decimal(slope, 8) if k < n else "", decimal(slope * h, 8) if k < n else ""])
        if k < n:
            y += slope * h
    steps = [(f"The slope at any point is {_say(f)}. {'One step is' if n == 1 else f'{n} steps, each'} {decimal(h, 8)} wide.", _eq(sym("h"), number_tree(decimal(h, 8)))),
             ("In each step, go along the slope at the start of the step: new y = y + h * slope.".replace("new y = y", f"new {p.y} = {p.y}"), None)]
    return float(decimal(y, 8)), steps, "This is close to the real value, not equal to it. More steps bring it closer.", {"head": [p.x, p.y, "slope", "step up"], "rows": rows}


def rests(*trees) -> tuple:
    """Where y stays the same forever, and whether it comes back when you push it a bit."""
    p = read(trees, 1)
    f = _by_itself(p)
    if has(f, p.x):
        raise MathUnsolvedError(f"The slope depends on {p.x}, so {p.y} can't rest. This needs an equation such as y' = y*(1 - y).")
    if any(n != p.y for n in letters(f)):
        raise MathSyntaxError(f"Only {p.y} can be on the right side.")
    found = al.solve(f, ZERO, p.y)
    if found.everything or found.periodic:
        raise MathUnsolvedError("There are places of rest without end.")
    places = sorted([e for e in found.exact if not has(e, "#i")] + list(found.rounded), key=lambda v: evalf(v) if isinstance(v, Expr) else v)
    steps = [(f"{p.y} rests where its slope is 0.", _eq(f, ZERO))]
    if not places:
        return "no solution", steps, f"{p.y}' is never 0, so nothing rests.", None
    at = [evalf(v) if isinstance(v, Expr) else v for v in places]
    run = compile_real(f)
    tests = [at[0] - 1, *((a + b) / 2 for a, b in zip(at, at[1:])), at[-1] + 1]
    signs = []
    for v in tests:
        try:
            s = run({p.y: v})
        except (MathError, OverflowError, ZeroDivisionError):
            s = 0.0
        signs.append((s > 0) - (s < 0))
    said = [_say(v) if isinstance(v, Expr) else decimal(v) for v in places]
    way = {1: "climbs", -1: "falls", 0: "has no slope"}
    rows, names = [], []
    for k, s in enumerate(signs):
        where = f"below {said[0]}" if k == 0 else f"above {said[-1]}" if k == len(said) else f"between {said[k - 1]} and {said[k]}"
        rows.append([where, way[s]])
        if k < len(said):
            kind = "stable" if (s, signs[k + 1]) == (1, -1) else "unstable" if (s, signs[k + 1]) == (-1, 1) else "stable from one side"
            names.append(kind)
            rows.append([f"{p.y} = {said[k]}", f"rests, {kind}"])
    steps.append((f"Look at the sign of {p.y}' between these places. Where {p.y} comes back from both sides, the rest is stable.", None))
    value = [v if isinstance(v, Expr) else number_tree(decimal(v)) for v in places]
    value = [("rel", "=", ("sym", p.y), tree_of(v) if isinstance(v, Expr) else v) for v in value]
    return value[0] if len(value) == 1 else ("or", *value), steps, "; ".join(f"{p.y} = {a} is {b}" for a, b in zip(said, names)) + ".", {"head": [p.y, "what happens"], "rows": rows}


__all__ = ["dsolve", "euler", "has_marks", "is_solution", "rests"]
