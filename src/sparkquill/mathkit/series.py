"""Rows of numbers: finding their rule, going on with them, and adding them up. Mirrors ``web/assets/js/core/math/series.js``.

Every function gives back ``(value, steps, note)``. A step is ``(what was done, tree or None)``.
"""
from __future__ import annotations

from fractions import Fraction as Q
from math import comb, factorial, gcd, lcm

from ..errors import MathDomainError, MathLimitError, MathShapeError, MathUnsolvedError
from .algebra import coefficients, factor, poly_expr, simplify, trim
from .expr import (MINUS, ONE, ZERO, Expr, add, div, evalf, expand, has, is_int, is_num, is_zero, letters, mul, neg, num, power, sub, subs,
                   sym, terms_of, tree_of)
from .syntax import to_text

MAX_SHOWN = 200     # numbers in one list
MAX_WRITTEN = 6     # a sum with more terms than this isn't written out as a step
MAX_POWER = 12
ORDINAL = ("numbers", "squares", "cubes")
ROUNDS = ("", "one round", "two rounds", "three rounds")


def _say(e: Expr) -> str:
    return to_text(tree_of(e))


def _list(vs: list[Expr]) -> str:
    return ", ".join(_say(v) for v in vs)


def _row(vs: list[Expr]):
    return ("group", "[", "]", *(tree_of(v) for v in vs))


# --- adding up ----------------------------------------------------------------


def power_sum(p: int) -> list[Q]:
    """The sum of ``k^p`` for ``k`` from 1 to ``n``, as a polynomial in ``n`` (lowest power first)."""
    found: list[list[Q]] = []
    for m in range(p + 1):
        out = [Q(comb(m + 1, j)) for j in range(m + 2)]
        out[0] -= 1
        for j, lower in enumerate(found):
            for i, c in enumerate(lower):
                out[i] -= comb(m + 1, j) * c
        found.append(trim([c / (m + 1) for c in out]))
    return found[p]


def _ratio(t: Expr, k: str) -> Expr | None:
    """What each value of ``t`` is multiplied by to get the next one, when that is always the same."""
    if is_zero(t):
        return None
    r = simplify(div(subs(t, {k: add(sym(k), ONE)}), t))
    return None if has(r, k) else r


def _formula(p: int, n: Expr):
    """The well-known formula for the sum of the first numbers, squares or cubes, the way books write it."""
    t, up = tree_of(n), ("add", tree_of(n), ("num", "1"))
    if p == 1:
        return ("div", ("mul", t, up), ("num", "2"))
    if p == 2:
        return ("div", ("mul", t, up, ("add", ("mul", ("num", "2"), t), ("num", "1"))), ("num", "6"))
    return ("div", ("mul", ("pow", t, ("num", "2")), ("pow", up, ("num", "2"))), ("num", "4"))


def _geometric(t: Expr, r: Expr, k: str, a: int, count: Expr):
    """The sum of ``count`` terms that are each ``r`` times the one before, and how it is worked out."""
    first = simplify(subs(t, {k: num(a)}))
    full = ("pow", tree_of(r), tree_of(count))
    if not letters(r) and evalf(r) > 1:
        top, low, say = ("add", full, ("neg", ("num", "1"))), ("add", tree_of(r), ("neg", ("num", "1"))), f"({_say(r)}^m - 1)/({_say(r)} - 1)"
    else:
        by = _say(r) if _say(r).isalnum() else f"({_say(r)})"
        top, low, say = ("add", ("num", "1"), ("neg", full)), ("add", ("num", "1"), ("neg", tree_of(r))), f"(1 - {by}^m)/(1 - {_say(r) if is_num(r) and evalf(r) > 0 else by})"
    out = simplify(div(mul(first, sub(ONE, power(r, count))), sub(ONE, r)))
    put = ("div", top if first.key == "1" else ("mul", tree_of(first), top), low)
    return out, [(f"Each term is {_say(r)} times the one before. With m terms, the sum is the first term times {say}.", put)]


def closed_sum(e: Expr, k: str, a: int, b: Expr) -> tuple[Expr, list, str]:
    """The sum of ``e`` for ``k`` from ``a`` to ``b`` as one formula. ``b`` can hold letters."""
    if has(b, k):
        raise MathDomainError(f"The letter {k} counts the terms, so the last number can't have it.")
    e = expand(e)
    plain, rows = [], []
    for t in terms_of(e):
        if coefficients(t, k) is not None:
            plain.append(t)
            continue
        r = _ratio(t, k)
        if r is None:
            raise MathUnsolvedError("SparkQuill has no formula for this sum.", hint="It knows powers of the counting letter, such as k^2, and terms such as 3*2^k.")
        rows.append((t, r))
    count = sub(b, num(a - 1))
    out, steps = [], []
    cs = coefficients(add(*plain), k) if plain else []
    if len(cs) - 1 > MAX_POWER:
        raise MathLimitError(f"The power of {k} can be at most {MAX_POWER} here.")
    show = len(cs) <= 4 and (a == 1 or not cs or a == 0 and is_zero(cs[0]))
    for p, c in enumerate(cs):
        if is_zero(c):
            continue
        whole = power_sum(p)
        out.append(mul(c, sub(subs(poly_expr(whole, k), {k: b}), num(sum(q * (a - 1) ** i for i, q in enumerate(whole))))))
        if show and p == 0:
            steps.append((f"The number {_say(c)}, added {_say(b)} times:", tree_of(mul(c, b))))
        elif show:
            steps.append((f"The sum of the {ORDINAL[p - 1]} from 1 to {_say(b)}:", _formula(p, b)))
    for t, r in rows:
        s, how = _geometric(t, r, k, a, count)
        out.append(s)
        steps += how
    total = simplify(add(*out)) if out else ZERO
    if not rows and len(letters(total)) == 1:
        total = factor(total)
    if len(out) > 1 or (cs and show and any(c.key != "1" for c in cs if not is_zero(c)) and len(cs) > 1):
        steps.append(("Multiply each sum by the number in front of it, and add them up.", tree_of(total)) if cs and len(cs) > 1 else
                     ("Add them up.", tree_of(total)))
    elif steps and to_text(steps[-1][1]) != _say(total):
        steps.append(("Work it out.", tree_of(total)))
    if not show:
        steps = []
    names = [x for _, r in rows for x in letters(r)]
    note = f"This is true for every whole number {_say(b)} from {a} on." if letters(b) else ""
    if names:
        note = f"This is true when {_say(rows[0][1])} isn't 1."
    return total, steps, note


def sum_steps(e: Expr, k: str, a: int, b: int, total: Expr) -> list:
    """How a sum of numbers is worked out: written out when it is short, with a formula when it is long."""
    count = b - a + 1
    if count < 2 or any(x != k for x in letters(e)):
        return []
    first, last = (simplify(subs(e, {k: num(v)})) for v in (a, b))
    if count <= MAX_WRITTEN:
        ts = [simplify(subs(e, {k: num(v)})) for v in range(a, b + 1)]
        return [("Put in each number and add.", ("add", *(tree_of(t) for t in ts)))]
    cs = coefficients(e, k)
    if cs is not None and len(cs) == 2:
        return [(f"The {count} terms go from {_say(first)} to {_say(last)} in equal steps. "
                 "Add the first and the last, multiply by the number of terms, and take half.",
                 ("div", ("mul", tree_of(num(count)), ("add", tree_of(first), tree_of(last))), ("num", "2")))]
    r = _ratio(e, k)
    if r is not None and r.key != "1":
        return _geometric(e, r, k, a, num(count))[1]
    if cs is not None and a == 1 and len(cs) <= 4 and all(is_num(c) for c in cs):
        return closed_sum(e, k, a, num(b))[1]
    return []


def endless_sum(e: Expr, k: str, a: int) -> tuple[Expr, list, str]:
    """The sum of ``e`` for ``k`` from ``a`` on without end, when every part of it is geometric."""
    whole = _ratio(e, k)
    parts = [(e, whole)] if whole is not None else [(t, _ratio(t, k)) for t in terms_of(expand(e))]
    if is_zero(e):
        return ZERO, [], ""
    if any(r is None for _, r in parts):
        if coefficients(e, k) is not None:
            raise MathDomainError("This series has no sum: its terms don't shrink.")
        raise MathUnsolvedError("Only a geometric series can be added up without end here.")
    if any(not letters(r) and abs(evalf(r)) >= 1 for _, r in parts):
        raise MathDomainError("This series has no sum: its terms don't shrink.")
    out, steps, note = [], [], ""
    for t, r in parts:
        first = simplify(subs(t, {k: num(a)}))
        out.append(simplify(div(first, sub(ONE, r))))
        steps.append((f"Each term is {_say(r)} times the one before, so the sum is the first term divided by 1 minus {_say(r)}.",
                      ("div", tree_of(first), ("add", ("num", "1"), ("neg", tree_of(r))))))
        if letters(r):
            note = f"This is true when {_say(r)} is between -1 and 1."
    total = simplify(add(*out))
    if len(out) > 1:
        steps.append(("Add them up.", tree_of(total)))
    return total, steps, note


# --- rows of numbers ----------------------------------------------------------


def terms(e: Expr, k: str, a: int, b: int) -> list[Expr]:
    """The values of ``e`` for ``k`` from ``a`` to ``b``."""
    if b < a:
        raise MathDomainError("The last number must not be below the first.")
    if b - a >= MAX_SHOWN:
        raise MathLimitError(f"At most {MAX_SHOWN} numbers can be listed.")
    return [simplify(subs(e, {k: num(v)})) for v in range(a, b + 1)]


def iterate(e: Expr, names: list[str], start: list[Expr], count: int) -> list[Expr]:
    """``count`` numbers that begin with ``start``. ``e`` makes the next one from the last ones, oldest first; ``n`` in it is the place."""
    if len(names) != len(start) or len(set(names)) != len(names):
        raise MathShapeError("Each letter needs one number to start with.", hint="An example: iterate(a + b, [a, b], [1, 1], 10).")
    if not len(start) <= count <= MAX_SHOWN:
        raise MathLimitError(f"The number of terms must be from {len(start)} to {MAX_SHOWN}.")
    out = list(start)
    while len(out) < count:
        put = dict(zip(names, out[-len(names):]))
        if "n" not in put:
            put["n"] = num(len(out) + 1)
        out.append(simplify(subs(e, put)))
    return out


def _differences(vs: list[Expr]) -> list[Expr]:
    return [simplify(sub(b, a)) for a, b in zip(vs, vs[1:])]


def _same(vs: list[Expr]) -> bool:
    return len({v.key for v in vs}) == 1


def _steady(vs: list[Expr], n: Expr):
    """Equal steps."""
    d = _differences(vs)
    if not _same(d):
        return None
    if is_zero(d[0]):
        return vs[0], [("Every number is the same.", None)]
    gone = sub(n, ONE)
    rule = simplify(expand(add(vs[0], mul(gone, d[0]))))
    down = not letters(d[0]) and evalf(d[0]) < 0
    by = f"{_say(neg(d[0]))} less" if down else f"{_say(d[0])} more"
    steps = [(f"Each number is {by} than the one before.", None),
             (f"The number at place {_say(n)} is the first number and {_say(gone)} steps.", ("add", tree_of(vs[0]), ("mul", tree_of(gone), tree_of(d[0]))))]
    return rule, steps + [("Multiply out and collect.", tree_of(rule))]


def _times(vs: list[Expr], n: Expr):
    """Equal factors."""
    if any(is_zero(v) for v in vs):
        return None
    r = [simplify(div(b, a)) for a, b in zip(vs, vs[1:])]
    if not _same(r):
        return None
    gone = sub(n, ONE)
    rule = power(r[0], n) if vs[0].key == r[0].key else mul(vs[0], power(r[0], gone))
    steps = [(f"Each number is {_say(r[0])} times the one before.", None),
             (f"The number at place {_say(n)} is the first number, multiplied {_say(gone)} times.",
              tree_of(power(r[0], gone)) if vs[0].key == "1" else ("mul", tree_of(vs[0]), tree_of(power(r[0], gone))))]
    if to_text(steps[-1][1]) != _say(rule):
        steps.append(("Write it shorter.", tree_of(rule)))
    return rule, steps


def _power_rule(vs: list[Expr], n: Expr):
    """A polynomial: after some rounds, the differences are all the same."""
    if not all(is_num(v) for v in vs):
        return None
    rows = [vs]
    while len(rows[-1]) > 1 and not _same(rows[-1]):
        rows.append(_differences(rows[-1]))
    deg = len(rows) - 1
    if deg < 2 or len(rows[-1]) < 2:
        return None
    # Newton's formula: the first number of each row, times (n - 1)(n - 2).../deg!
    out, part = [], ONE
    for i, row in enumerate(rows):
        out.append(mul(row[0], part))
        part = mul(part, sub(n, num(i + 1)), num(Q(1, i + 1)))
    rule = simplify(expand(add(*out)))
    lead = mul(div(rows[-1][0], num(factorial(deg))), power(n, num(deg)))
    steps = [("Take each number away from the next one.", _row(rows[1]))]
    steps += [("Do the same with those differences.", _row(row)) for row in rows[2:]]
    rounds = ROUNDS[deg] if deg < len(ROUNDS) else f"{deg} rounds"
    steps.append((f"They are all the same after {rounds}, so the highest power is {_say(power(n, num(deg)))}. "
                  f"The number in front of it is {_say(rows[-1][0])} divided by {deg}!, which is {factorial(deg)}.", tree_of(lead)))
    rest = simplify(sub(rule, lead))
    if not is_zero(rest):
        steps.append((f"Take {_say(lead)} away from every number. What is left has this rule.", tree_of(rest)))
        steps.append(("Add the two parts.", tree_of(rule)))
    return rule, steps


def _affine(vs: list[Expr], n: Expr):
    """Times the same number and then plus the same number."""
    if len(vs) < 4 or not all(is_num(v) for v in vs) or is_zero(sub(vs[1], vs[0])):
        return None
    r = simplify(div(sub(vs[2], vs[1]), sub(vs[1], vs[0])))
    c = simplify(sub(vs[1], mul(r, vs[0])))
    if r.key == "1" or is_zero(r) or any(simplify(add(mul(r, a), c)).key != b.key for a, b in zip(vs, vs[1:])):
        return None
    fixed = simplify(div(c, sub(ONE, r)))
    first = simplify(sub(vs[0], fixed))
    gone = sub(n, ONE)
    rule = add(power(r, n) if first.key == r.key else mul(first, power(r, gone)), fixed)
    then = f"plus {_say(c)}" if evalf(c) > 0 else f"minus {_say(neg(c))}"
    return rule, [(f"Each number is {_say(r)} times the one before, {then}.", None),
                  (f"The number {_say(fixed)} would stay the same under this rule. Take it away from every number, and each one is {_say(r)} times the one before.",
                   _row([simplify(sub(v, fixed)) for v in vs])),
                  ("So the rule has two parts.", tree_of(rule))]


def _fractions(vs: list[Expr], n: Expr):
    """Fractions with a rule on top and a rule below."""
    if not all(is_num(v) for v in vs) or all(is_int(v) for v in vs):
        return None
    top, low = ([num(getattr(v.args[0], part)) for v in vs] for part in ("numerator", "denominator"))
    found = [_steady(top, n) or _times(top, n) or _power_rule(top, n), _steady(low, n) or _times(low, n) or _power_rule(low, n)]
    if None in found:
        return None
    (a, _), (b, _) = found
    rule = div(a, b)
    return rule, [("Look at the tops of the fractions.", _row(top)), ("Their rule:", tree_of(a)), ("Look at the bottoms.", _row(low)), ("Their rule:", tree_of(b)),
                  ("Put one over the other.", tree_of(rule))]


def _shortened(vs: list[Expr], n: Expr):
    """Fractions that were shortened, such as 1/3, 1/2, 3/5, 2/3: equal steps on top and below, once they are written as 1/3, 2/4, 3/5, 4/6."""
    if len(vs) < 4 or not all(is_num(v) for v in vs) or all(is_int(v) for v in vs):
        return None
    # a*k + b - v*(c*k + d) = 0 for the first three places, by Cramer's rule
    rows = [(Q(k), Q(1), -v.args[0] * k, -v.args[0]) for k, v in enumerate(vs[:3], 1)]
    found = []
    for skip in range(4):
        (p, q, r), (s, t, u), (x, y, z) = ([c for i, c in enumerate(row) if i != skip] for row in rows)
        found.append((-1) ** skip * (p * (t * z - u * y) - q * (s * z - u * x) + r * (s * y - t * x)))
    a, b, c, d = found
    lead = c or d
    if not c or any(not c * k + d or a * k + b != v.args[0] * (c * k + d) for k, v in enumerate(vs, 1)):
        return None
    whole = lcm(*(f.denominator for f in found))
    shared = gcd(*(int(f * whole) for f in found))
    a, b, c, d = (f * whole / shared * (1 if lead > 0 else -1) for f in found)
    top, low = (add(mul(num(f), n), num(g)) for f, g in ((a, b), (c, d)))
    written = [("div", tree_of(num(a * k + b)), tree_of(num(c * k + d))) for k in range(1, len(vs) + 1)]
    rule = div(top, low)
    return rule, [("Some fractions were shortened. Written like this, the tops and the bottoms go in equal steps.", ("group", "[", "]", *written)),
                  ("Put the rule for the tops over the rule for the bottoms.", tree_of(rule))]


def _signs(vs: list[Expr], n: Expr):
    """The signs take turns."""
    if any(letters(v) or is_zero(v) for v in vs):
        return None
    below = [evalf(v) < 0 for v in vs]
    if any(a == b for a, b in zip(below, below[1:])):
        return None
    plain = [neg(v) if m else v for v, m in zip(vs, below)]
    found = next((f for f in (find(plain, n) for find in (_steady, _times, _power_rule, _fractions, _shortened)) if f), None)
    if not found:
        return None
    flip = power(MINUS, n if below[0] else add(n, ONE))
    rule = mul(flip, found[0])
    return rule, [("The signs take turns. Leave them out first.", _row(plain)), *found[1],
                  (f"{_say(flip)} gives the signs back.", tree_of(rule))]


def _two_back(vs: list[Expr]):
    """Each number from the two before it: the next three numbers, and the rule in words."""
    if len(vs) < 5 or not all(is_num(v) for v in vs):
        return None
    a, b, c, d = (v.args[0] for v in vs[:4])
    det = a * c - b * b
    if not det:
        return None
    q, p = (c * c - b * d) / det, (a * d - b * c) / det
    if any(q * x.args[0] + p * y.args[0] != z.args[0] for x, y, z in zip(vs, vs[1:], vs[2:])) or not q:
        return None
    out = list(vs)
    for _ in range(3):
        out.append(num(q * out[-2].args[0] + p * out[-1].args[0]))
    if p == q == 1:
        say = "Each number is the sum of the two before it."
    elif not p:
        say = f"Each number is {_say(num(q))} times the number two places before it."
    else:
        say = f"Each number is {_say(num(p))} times the one before it, plus {_say(num(q))} times the one before that."
    return out[-3:], [(say, None)]


def find_rule(vs: list[Expr]) -> tuple:
    """The rule of a row of numbers for the place ``n``, or the next three numbers when there is a rule without a short formula."""
    if len(vs) < 3:
        raise MathShapeError("Give at least three numbers.", hint="An example: sequence(2, 5, 8, 11).")
    if len(vs) > MAX_SHOWN:
        raise MathLimitError(f"At most {MAX_SHOWN} numbers can be looked at.")
    vs = [simplify(v) for v in vs]
    used = {x for v in vs for x in letters(v)}
    name = next(x for x in ("n", "k", "m", "j", "p", "q", "r", "s", "t", *(f"n_{i}" for i in range(MAX_SHOWN + 1))) if x not in used)
    n = sym(name)
    for find in (_steady, _times, _power_rule, _affine, _signs, _fractions, _shortened):
        found = find(vs, n)
        if found:
            rule, steps = found
            ahead: list[Expr] = []
            try:
                for i in (1, 2, 3):
                    ahead.append(simplify(subs(rule, {name: num(len(vs) + i)})))
                say = f"The next numbers are {_list(ahead)}."
            except MathDomainError:
                say = f"The rule has no value at place {len(vs) + len(ahead) + 1}."
            return rule, steps, f"{say} {_say(n)} is the place, and the first place is 1."
    found = _two_back(vs)
    if found:
        return *found, "These are the next three numbers."
    raise MathUnsolvedError("SparkQuill can't see a rule in these numbers.", hint="More numbers can help: it needs at least one more than the rule itself uses.")
