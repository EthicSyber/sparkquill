"""Systems of equations as tables of numbers, matrices with the steps, and fractions taken apart.

Mirrors ``web/assets/js/core/math/systems.js``. Every function whose name doesn't start with ``_`` gives back a value, steps and a note.
"""
from __future__ import annotations

from ..errors import MathDomainError, MathLimitError, MathShapeError, MathSyntaxError, MathUnsolvedError
from . import matrix as mx
from .algebra import as_fraction, coefficients, factor_poly, pick_letter, poly_div, poly_expr, poly_mul, poly_of, simplify, together
from .expr import MINUS, ZERO, Expr, add, expand, is_zero, letters, mul, neg, num, power, sub, sym, tree_of
from .syntax import to_text

HOW_SYSTEM = "Write equations such as x + y = 5, x - y = 1, with only numbers in front of the letters."
HOW_FRACTION = "Write a fraction of two polynomials in one letter, such as apart((5x - 1)/(x^2 - 1))."
MAX_LETTERS = 8
MAX_ENTRIES = 9
MAX_BOTTOM = 10


def _say(e: Expr) -> str:
    return to_text(tree_of(e))


def _in(e: Expr) -> str:
    """A factor in a product written with words: brackets around everything but a plain number or letter."""
    said = _say(e)
    return said if said.isalnum() else f"({said})"


def _times(a: Expr, b: Expr) -> str:
    return f"{_in(a)}*{_in(b)}"


def _table(m: list):
    return ("group", "[", "]", *(("group", "[", "]", *map(tree_of, r)) for r in m))


def _is(name: str, e: Expr):
    return ("rel", "=", ("sym", name), tree_of(e))


def _row(items: list):
    return items[0] if len(items) == 1 else ("seq", *items)


def _and(words: list[str]) -> str:
    return " and ".join(filter(None, (", ".join(words[:-1]), words[-1])))


# --- systems as tables --------------------------------------------------------

def _numbers(sides: list[tuple[Expr, Expr]]) -> tuple[list[str], list[list[Expr]]]:
    """The letters in order, and one row for each equation, with the right side last."""
    fs = [expand(sub(a, b)) for a, b in sides]
    names = sorted({n for f in fs for n in letters(f)})
    if not names:
        raise MathSyntaxError("There is no letter to solve for.", hint=HOW_SYSTEM)
    if len(names) > MAX_LETTERS or len(fs) > MAX_LETTERS:
        raise MathLimitError(f"A system can have at most {MAX_LETTERS} letters and {MAX_LETTERS} equations here.")
    rows = []
    for rest in fs:
        row = []
        for n in names:
            cs = coefficients(rest, n)
            if not cs or len(cs) > 2 or any(letters(c) for c in cs[1:]):
                raise MathUnsolvedError("A table needs equations of the first degree, without powers or products of letters.", hint=HOW_SYSTEM)
            row.append(simplify(cs[1]) if len(cs) == 2 else ZERO)
            rest = cs[0]
        rows.append([*row, simplify(neg(rest))])
    return names, rows


def _header(names: list[str]) -> str:
    return f"One row for each equation. The columns are {', '.join(names)} and the right side."


def augmented(sides: list[tuple[Expr, Expr]]) -> tuple:
    names, m = _numbers(sides)
    return m, [], _header(names)


def _is_never(row: list[Expr]) -> bool:
    return all(is_zero(v) for v in row[:-1]) and not is_zero(row[-1])


def gauss(sides: list[tuple[Expr, Expr]]) -> tuple:
    names, m = _numbers(sides)
    done, pivots, after = mx.rref(m)
    steps = [(_header(names), m), *after]
    if len(names) in pivots:
        end = next(k for k, (_, g) in enumerate(steps) if any(_is_never(r) for r in g))
        at = next(k for k, r in enumerate(steps[end][1]) if _is_never(r))
        last = (f"Row {at + 1} says 0 = {_say(steps[end][1][at][-1])}, and that is never true.", None)
        return ("word", "no solution"), [*((s, _table(g)) for s, g in steps[:end + 1]), last], ""
    if not pivots:
        return ("word", "all real numbers"), [(s, _table(g)) for s, g in steps], ""
    free = [n for k, n in enumerate(names) if k not in pivots]
    found = [_is(names[p], simplify(sub(done[r][-1], add(*(mul(done[r][k], sym(names[k])) for k in range(len(names)) if k not in pivots)))))
             for r, p in enumerate(pivots)]
    note = f"There are endlessly many solutions: {_and(free)} can be any number." if free else ""
    return _row(found), [(s, _table(g)) for s, g in steps], note


def cramer(sides: list[tuple[Expr, Expr]]) -> tuple:
    names, m = _numbers(sides)
    if len(names) != len(m):
        raise MathShapeError(f"Cramer's rule needs as many equations as letters, and yours are {len(m)} and {len(names)}.")
    main = mx.det([r[:-1] for r in m])
    if is_zero(main):
        raise MathDomainError("The determinant is 0, so there isn't exactly one solution.", hint="gauss(...) tells you whether there is none or endlessly many.")
    steps = [(f"{_header(names)} The determinant without the right side is {_say(main)}.", _table(m))]
    found = []
    for k, n in enumerate(names):
        swapped = [[*r[:k], r[-1], *r[k + 1:-1]] for r in m]
        d = mx.det(swapped)
        found.append(_is(n, simplify(mul(d, power(main, MINUS)))))
        steps.append((f"Put the right side in the column of {n}. The determinant is {_say(d)}, and divided by {_say(main)} it gives {n}.", found[-1]))
    return _row(found), steps, ""


# --- matrices with the steps --------------------------------------------------

def _small(m: list) -> Expr:
    return mx.tidy(sub(mul(m[0][0], m[1][1]), mul(m[0][1], m[1][0])))


def _crosswise(m: list) -> str:
    return f"{_times(m[0][0], m[1][1])} - {_times(m[0][1], m[1][0])}"


def determinant(m) -> tuple:
    out = mx.det(m)
    if len(m) == 2:
        return out, [(f"Multiply crosswise and subtract: {_crosswise(m)}.", tree_of(out))], ""
    if len(m) != 3:
        return out, [], ""
    parts = [_small([r[:j] + r[j + 1:] for r in m[1:]]) for j in range(3)]
    a, b, c = m[0]
    return out, [(f"Go along the first row. For each entry, leave out its row and its column. The small determinants are {_and([_say(p) for p in parts])}.", None),
                 (f"Multiply, with the signs plus, minus, plus: {_times(a, parts[0])} - {_times(b, parts[1])} + {_times(c, parts[2])}.", tree_of(out))], ""


def inverse(m) -> tuple:
    out = mx.inverse(m)
    if len(m) == 2:
        d = mx.det(m)
        return out, [(f"The determinant is {_crosswise(m)} = {_say(d)}.", None),
                     ("Swap the two numbers on the diagonal, and change the sign of the other two.", _table([[m[1][1], neg(m[0][1])], [neg(m[1][0]), m[0][0]]])),
                     (f"Divide everything by {_say(d)}.", _table(out))], ""
    wide = [r + i for r, i in zip(m, mx.identity(len(m)))]
    return out, [("Write the identity matrix next to it.", _table(wide)), *((s, _table(g)) for s, g in mx.rref(wide)[2]),
                 ("The left half is the identity now, so the right half is the inverse.", _table(out))], ""


def matmul(a, b) -> tuple:
    """The product of two matrices, or of a matrix and a vector, entry by entry."""
    flat = isinstance(b, list) and b and not isinstance(b[0], list)
    a, b = mx.check(a), [[v] for v in mx.vector(b)] if flat else mx.check(b)
    out = mx.mat_mul(a, b)
    steps = []
    if len(out) * len(out[0]) <= MAX_ENTRIES:
        steps = [(f"Row {i + 1} times column {j + 1}: {' + '.join(_times(x, r[j]) for x, r in zip(a[i], b))}.", tree_of(v))
                 for i, row in enumerate(out) for j, v in enumerate(row)]
    return [r[0] for r in out] if flat else out, steps, f"{len(a)} by {len(a[0])} times {len(b)} by {len(b[0])} is {len(out)} by {len(out[0])}."


# --- fractions taken apart ----------------------------------------------------

def _over(top, bottom: Expr):
    return ("div", top, tree_of(bottom))


def apart(e: Expr) -> tuple:
    names = letters(e)
    if len(names) != 1:
        raise MathUnsolvedError("Only a fraction with one letter can be taken apart.", hint=HOW_FRACTION)
    x = pick_letter(e)
    top, low = (poly_of(expand(v), x) for v in as_fraction(together(e)))
    if not top or not low:
        raise MathUnsolvedError("The top and the bottom must be polynomials.", hint=HOW_FRACTION)
    if len(low) == 1:
        return expand(together(e)), [], "There is no fraction left to take apart."
    if len(low) - 1 > MAX_BOTTOM:
        raise MathLimitError(f"The bottom can have at most degree {MAX_BOTTOM} here.")
    whole, rest = poly_div(top, low)
    front, factors = factor_poly(low)
    steps = []
    if any(whole):
        steps.append(("The top isn't smaller than the bottom, so divide first.", ("add", tree_of(poly_expr(whole, x)), _over(tree_of(poly_expr(rest, x)), poly_expr(low, x)))))
    if len(factors) == 1 and factors[0][1] == 1:
        done = add(poly_expr(whole, x), mul(poly_expr(rest, x), power(poly_expr(low, x), MINUS)))
        return done, steps, "The bottom has only one factor, so it can't be taken apart any further."
    # one place for each unknown number: its letter, its factor and power, and what it multiplies once the bottoms are gone
    free = [n for n in "ABCDEFGHKLM" if n != x]
    places, shown = [], []
    for f, times in factors:
        for k in range(1, times + 1):
            share = low
            for _ in range(k):
                share = poly_div(share, f)[0]
            mine = []
            for power_of in reversed(range(len(f) - 1)):
                places.append((free[len(places)], f, k, k == times, poly_mul(share, [0] * power_of + [1])))
                mine.append(mul(sym(places[-1][0]), power(sym(x), num(power_of))))
            shown.append(_over(tree_of(add(*mine)), power(poly_expr(f, x), num(k))))
    bottom = mul(num(front), *(power(poly_expr(f, x), num(k)) for f, k in factors))
    steps.append(("Factor the bottom.", tree_of(bottom)))
    why = "Give each factor a fraction of its own."
    if any(k > 1 for _, k in factors):
        why += " A factor with a power gets one for each power."
    if any(len(f) > 2 for f, _ in factors):
        why += f" A quadratic factor needs a letter times {x}, too."
    steps.append((why, ("add", *shown)))
    size = len(low) - 1
    at = lambda p, k: num(p[k]) if k < len(p) else ZERO  # noqa: E731
    m = [[*(at(p[4], k) for p in places), at(rest, k)] for k in range(size)]
    values = {p[0]: r[-1] for p, r in zip(places, mx.rref(m)[0])}
    left = []
    for name, f, _, is_last, _ in places:
        if len(f) == 2 and is_last:
            steps.append((f"Multiply by the whole bottom and put in {x} = {_say(num(-f[0] / f[1]))}. Only {name} is left.", _is(name, values[name])))
        else:
            left.append(name)
    if left:
        steps.append((f"Compare the numbers in front of each power of {x} for the rest.", _row([_is(n, values[n]) for n in left])))
    parts: dict = {}
    for name, f, k, _, _ in places:
        parts.setdefault((tuple(f), k), []).append(values[name])
    fractions = [mul(poly_expr([v.args[0] for v in reversed(vs)], x), power(poly_expr(list(f), x), num(-k))) for (f, k), vs in parts.items()]
    return add(poly_expr(whole, x), *fractions), steps, ""
