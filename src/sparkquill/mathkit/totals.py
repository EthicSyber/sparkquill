"""Sums without an end, as real analysis looks at them: telescopes, blocks that double, the rest after N terms, roots and ratios,
other orders of the same terms, products, and the sets that short intervals can cover or leave behind.

A function gives back its value, the steps in words, a note and a table. Mirrored in web/assets/js/core/math/totals.js.
"""
from __future__ import annotations

import math
from fractions import Fraction as Q

from ..errors import MathDomainError, MathError, MathLimitError
from .endless import _apart, converges
from .expr import Expr, add, as_float, decimal, evalf, exactly, fn, is_num, letters, mul, num, power, subs, sym, tree_of
from .nearness import _error, _far, _Parts, _period, _read, _say, _search, _shift, _sign, _size, _sum

MAX_GAP = 60            # how far apart the poles of a telescope can be
MAX_ORDER = 500         # terms of a sum in another order
MAX_PRODUCT = 30
MAX_WALK = 3000         # steps on the way into the Cantor set
REST_KIND = "This works for c/(n + h)^p with p above 1, for geometric sums, and for sums with changing signs whose terms fall to 0."
REST_HINT = "Some examples: 1/n^2, 1/3^n, (-1)^n/n."


def _about(q: Q, places: int = 6) -> str:
    return decimal(as_float(q), places)


# --- telescopes and blocks ----------------------------------------------------

def telescope(e: Expr, start: int = 1) -> tuple:
    """The term as one thing minus the same thing one place further, so that almost everything cancels."""
    names = letters(e)
    if len(names) > 1:
        raise MathDomainError("This needs a formula with one counting letter.", hint="An example: telescope(1/(n(n + 1))).")
    x = names[0] if names else "n"
    f = _read(e, x, 1) if _period(e, x) == 1 else {}
    if set(f) != {Q(1)}:
        raise MathDomainError("This needs a fraction of polynomials.", hint="An example: telescope(1/(n(n + 1))).")
    if abs(start) > 1000:
        raise MathLimitError("The start has to be between -1000 and 1000.")
    found = _apart(*f[Q(1)])
    if found is None:
        raise MathDomainError("The number below the line has a factor that can't be taken apart into (n + h).")
    whole, poles = found
    if any(whole):
        raise MathDomainError("The terms don't go to 0, so the sum has no end value.")
    if any(h.denominator == 1 and -h >= start for h, _, _ in poles):
        raise MathDomainError(f"There is no value at {x} = {max(int(-h) for h, _, _ in poles if h.denominator == 1 and -h >= start)}.")
    groups: dict = {}
    for h, j, c in poles:
        groups.setdefault((j, h - math.floor(h)), []).append((h, c))
    if any(sum(c for _, c in g) for g in groups.values()):
        raise MathDomainError("The parts don't cancel, so this isn't a telescope.", hint="converges(1/n^2) says whether a sum has an end value.")
    parts: dict = {}
    for (j, _), g in groups.items():
        last = max(h for h, _ in g)
        if last - min(h for h, _ in g) > MAX_GAP:
            raise MathLimitError("The parts are too far apart here.")
        for h, c in g:
            for i in range(int(last - h)):
                parts[j, h + i] = parts.get((j, h + i), Q(0)) + c
    keys = sorted(k for k in parts if parts[k])
    b = add(*(mul(num(parts[k]), power(add(sym(x), num(k[1])), num(-k[0]))) for k in keys))
    apart = add(*(mul(num(c), power(add(sym(x), num(h)), num(-j))) for h, j, c in sorted(poles)))
    total = sum((parts[j, h] / (start + h) ** j for j, h in keys), Q(0))
    steps = [("Take the term apart:", tree_of(apart)),
             (f"So the term is b({x}) - b({x} + 1) with this b({x}):", tree_of(b)),
             (f"In a sum from {start} to N, everything in the middle cancels. What stays is b({start}) - b(N + 1).", None),
             (f"b(N + 1) goes to 0, so the sum is b({start}) = {_say(total)}.", None)]
    return num(total), steps, "", None


def condense(e: Expr) -> tuple:
    """Cauchy's condensation: only the terms at 1, 2, 4, 8 ... count, each as often as its block is long."""
    names = letters(e)
    if len(names) != 1:
        raise MathDomainError("This needs a formula with one counting letter.", hint="An example: condense(1/n^2).")
    x = names[0]
    before = None
    for n in [*range(2, 41), 64, 100, 1000, 10 ** 4, 10 ** 6]:
        v = evalf(subs(e, {x: num(n)}))
        if isinstance(v, complex) or v < 0 or before is not None and v > before * (1 + 1e-12):
            raise MathDomainError("The terms have to be positive, and they may never rise.")
        before = v
    k = "k" if x != "k" else "j"
    made = _condensed(e, x, sym(k))
    steps = [(f"Put 2^{k} in place of {x}, and multiply by 2^{k}, the length of the block:", tree_of(made))]
    note = ""
    try:
        word = converges(made, k)[0]
        steps.append((f"The sum of these terms {word}.", None))
        note = f"So the sum of {_say(e)} {word}, too."
    except MathError:
        pass
    return made, steps, note, None


def _condensed(e: Expr, x: str, k: Expr) -> Expr:
    """2^k times the term at 2^k, with all powers of 2 put together."""
    two, out = num(1), []     # the exponent of 2, and the rest
    up = k
    for f in e.args if e.kind == "*" else [e]:
        base, by = f.args if f.kind == "^" else (f, two)
        if base.key == x:
            up = add(up, mul(by, k))
        elif base.kind == "f" and base.name == "ln" and base.args[0].key == x:
            out += [power(k, by), power(fn("ln", num(2)), by)]
        else:
            out.append(subs(f, {x: power(num(2), k)}))
    return mul(*([] if is_num(up) and up.args[0] == 0 else [power(num(2), up)]), *out) if out else power(num(2), up)


# --- the rest after N terms ---------------------------------------------------

class _Rest:
    """What is known about the sum of all terms after the first N."""

    def __init__(self, e: Expr):
        self.s = s = _Parts(e)
        self.kind = ""
        flat = all(len(p) == 1 and all(len(t) == len(u) == 1 for t, u in p.values()) for p in s.parts)
        if s.m <= 2 and flat and len({q for p in s.parts for q in p}) == 1:
            self.r = s.term(2) / s.term(1)
            if s.term(3) / s.term(2) == self.r and abs(self.r) < 1:
                self.kind, self.start = "geometric", 1
                return
        if s.m == 2 and all(s.parts):
            a, b = s.parts
            sides = [_far(a), _far(b)]
            sizes = [_sum({}, p, side) for p, (_, side) in zip(s.parts, sides)]
            falls = [_far(_sum(_shift(sizes[1 - i], 1), sizes[i], -1)) for i in (0, 1)]
            if sides[0][1] * sides[1][1] == -1 and all(w == -1 for _, w in falls) and all(w[2] == 0 for w in s.ways):
                n = max(s.calm, *(n for n, _ in (*sides, *falls)))
                good = lambda n: s.term(n) * s.term(n + 1) < 0 and abs(s.term(n + 1)) <= abs(s.term(n))  # noqa: E731
                while n > 1 and good(n - 1):
                    n -= 1
                self.kind, self.start = "alternating", max(1, n - 1)
                return
        if s.m == 1 and set(s.parts[0]) == {Q(1)}:
            top, low = s.parts[0][Q(1)]
            found = _apart(top, low) if len(top) == 1 and len(low) > 2 else None
            if found and len(found[1]) == 1:
                (self.h, self.p, self.c), = found[1]
                self.kind, self.start = "power", max(1, math.floor(-self.h) + 1)
                return
        raise MathDomainError(REST_KIND, hint=REST_HINT)

    def ends(self, n: int) -> tuple[Q, Q]:
        """Two numbers with the rest after ``n`` terms between them. They are the same if it's known exactly."""
        if self.kind == "geometric":
            v = self.s.term(n + 1) / (1 - self.r)
            return v, v
        if self.kind == "alternating":
            v = self.s.term(n + 1)
            return (Q(0), v) if v > 0 else (v, Q(0))
        a, b = (self.c / ((self.p - 1) * (m + self.h) ** (self.p - 1)) for m in (n + 1, n))
        return min(a, b), max(a, b)

    def size(self, n: int) -> Q:
        return max(abs(v) for v in self.ends(n))

    def why(self, n: int) -> str:
        if self.kind == "geometric":
            return f"Each term is {_say(self.r)} times the one before. So the rest is the next term divided by 1 - {_say(self.r) if self.r > 0 else f'({_say(self.r)})'}."
        if self.kind == "alternating":
            return f"The signs change and the terms fall to 0. So the rest has the sign of the next term, {_size(self.s.term(n + 1))}, and is smaller."
        return "The terms are boxes next to a falling curve. So the rest is between the area under the curve from N + 1 on and the area from N on."


def rest_after(e: Expr, n: int) -> tuple:
    """What the terms after the first N add up to: exactly, or between two numbers."""
    rest = _Rest(e)
    if not rest.start <= n <= 10 ** 9:
        raise MathDomainError(f"This works from N = {rest.start} to 1000000000 here.")
    low, high = rest.ends(n)
    steps = [(rest.why(n), None)]
    if n <= 300:
        have = sum((rest.s.term(k) for k in range(1, n + 1)), Q(0))
        steps.append((f"The first {n} terms add up to about {_about(have, 8)}." if n > 1 else f"The first term is {_say(have)}.", None))
        if low == high:
            steps.append((f"Together, that's {_size(have + low)}.", None))
        else:
            steps.append((f"So the whole sum is between about {_about(have + low, 8)} and about {_about(have + high, 8)}.", None))
    if low == high:
        return num(low), steps, "That's exact.", None
    return ("rel", "< <", tree_of(num(low)), ("word", "rest"), tree_of(num(high))), steps, "", None


def enough_terms(e: Expr, error: Expr) -> tuple:
    """How many terms are enough, so that the rest is surely smaller than an error."""
    rest, eps = _Rest(e), _error(error)
    if rest.kind == "geometric" and eps < Q(1, 10 ** 300):
        raise MathLimitError("This error is too small here.")
    n = _search(lambda k: rest.size(k) < eps, rest.start)
    steps = [(rest.why(n) if rest.kind != "alternating" else "The signs change and the terms fall to 0. So the rest is smaller than the next term.", None)]
    word = "is" if rest.kind == "geometric" else "can be as large as"
    if n > rest.start:
        steps.append((f"After {n - 1} term{'s' * (n > 2)}, the rest {word} {_size(rest.size(n - 1))}, without its sign. That isn't below {_say(eps)}.", None))
    steps.append((f"After {n} term{'s' * (n > 1)}, {'it is' if rest.kind == 'geometric' else 'it is at most'} {_size(rest.size(n))}.", None))
    return num(n), steps, "", None


# --- roots and ratios ---------------------------------------------------------

def _leading(f: dict) -> tuple[Q, int, Q]:
    """What a part is like far out: ``c * n^d * q^n`` as (q, d, c)."""
    q = max(f)
    top, low = f[q]
    return q, len(top) - len(low), top[-1] / low[-1]


def root_ratio(e: Expr) -> tuple:
    """The largest limits of the root and of the ratio, for the two tests."""
    s = _Parts(e)
    roots = [_leading(p)[0] if p else Q(0) for p in s.parts]
    root = max(roots)
    steps = [s.first_terms()]
    ratios: list = []
    if all(s.parts):
        for i, p in enumerate(s.parts):
            (q, d, c), (r, g, b) = _leading(p), _leading(_shift(s.parts[(i + 1) % s.m], 1))
            order = _sign(r - q) or _sign(Q(g - d))
            ratios.append(math.inf if order > 0 else Q(0) if order < 0 else abs(b / c))
        seen = sorted(set(ratios))
        said = [_say(v) if not isinstance(v, float) else "inf" for v in seen]
        steps.append((f"The size of a(n + 1)/a(n) goes to {said[0]}." if len(seen) == 1 else f"The size of a(n + 1)/a(n) comes back to {' and '.join(said) if len(said) == 2 else ', '.join(said)}.", None))
        sure = "it converges" if seen[-1] < 1 else "it diverges" if seen[0] > 1 else "the ratio test doesn't know"
        steps.append((f"So {sure}{', says the ratio test' if 'know' not in sure else ''}.", None))
    else:
        steps.append(("Some terms are 0, so there's no ratio to look at.", None))
    steps.append((f"The n-th root of the size of a(n) goes to {_say(root)}." if len(set(roots)) == 1 else f"The n-th root of the size of a(n) comes back to {' and '.join(_say(v) for v in sorted(set(roots)))}. The largest one counts: {_say(root)}.", None))
    note = "It's below 1, so the sum converges, even without its signs." if root < 1 else "It's above 1, so the sum diverges." if root > 1 else "It's 1, so the root test doesn't know, either."
    return num(root), steps, note, None


# --- another order ------------------------------------------------------------

def greedy(goal: Expr, count: int) -> tuple:
    """1 - 1/2 + 1/3 - ... in an order that goes to any number you like."""
    if letters(goal):
        raise MathDomainError("This needs a number to go to.", hint="An example: greedy(2, 20).")
    if not 1 <= count <= MAX_ORDER:
        raise MathLimitError(f"From 1 to {MAX_ORDER} terms.")
    g = goal.args[0] if is_num(goal) else exactly(evalf(goal))
    if abs(g) > 3:
        raise MathLimitError("The number has to be between -3 and 3, because the sum grows so slowly.")
    odd, even, total, rows = 1, 2, Q(0), []
    for i in range(1, count + 1):
        if total <= g:
            t, odd = Q(1, odd), odd + 2
        else:
            t, even = Q(-1, even), even + 2
        total += t
        if i <= 15 or i > count - 3:
            rows.append([str(i), _say(t), _about(total)])
    steps = [(f"As long as the sum isn't above {_say(goal)}, take the next one of 1, 1/3, 1/5 and so on.", None),
             ("When it's above, take the next one of -1/2, -1/4, -1/6 and so on.", None),
             (f"After {count} term{'s' * (count > 1)}, the sum is about {_about(total)}. That's {(odd - 1) // 2} positive and {(even - 2) // 2} negative.", None)]
    note = "Every term gets its turn, and the terms go to 0. So the sum goes to the number that you chose."
    return ("num", _about(total)), steps, note, {"head": ["step", "term", "sum"], "rows": rows}


def reorder(p: int, q: int) -> tuple:
    """1 - 1/2 + 1/3 - ... with p positive terms, then q negative ones, and so on."""
    if not (1 <= p <= 50 and 1 <= q <= 50):
        raise MathLimitError("Both numbers have to be from 1 to 50.")
    first = [_say(Q(1, 2 * i + 1)) for i in range(p)][:6]
    less = [_say(Q(1, 2 * i + 2)) for i in range(q)][:6]
    total = 0.0
    for b in range(1000):
        for i in range(p):
            total += 1 / (2 * (b * p + i) + 1)
        for i in range(q):
            total -= 1 / (2 * (b * q + i) + 2)
    out = mul(num(Q(1, 2)), fn("ln", num(Q(4 * p, q))))
    if p == q:
        out = fn("ln", num(2))
    steps = [(f"One block: {' + '.join(first)}{' + ...' * (p > 6)} - {' - '.join(less)}{' - ...' * (q > 6)}", None),
             (f"After 1000 blocks, the sum is about {decimal(total, 6)}.", None),
             ("In the limit, it's ln(2) + ln(p/q)/2.", None)]
    return out, steps, "The usual order has as many positive as negative terms, so nothing changes." if p == q else "These are the same terms as in 1 - 1/2 + 1/3 - ..., which adds up to ln(2). Only the order is another one.", None


def series_product(a: Expr, b: Expr, count: int) -> tuple:
    """The first terms of the Cauchy product of two series that start at 0."""
    names = sorted({*letters(a), *letters(b)})
    if len(names) > 1:
        raise MathDomainError("Both formulas need the same counting letter.", hint="An example: seriesproduct(1/2^n, 1/3^n, 5).")
    if not 1 <= count <= MAX_PRODUCT:
        raise MathLimitError(f"From 1 to {MAX_PRODUCT} terms.")
    x = names[0] if names else "n"
    lists = [[subs(e, {x: num(n)}) for n in range(count)] for e in (a, b)]
    if all(is_num(v) for vs in lists for v in vs):
        u, v = ([t.args[0] for t in vs] for vs in lists)
        made = [sum((u[i] * v[k - i] for i in range(k + 1)), Q(0)) for k in range(count)]
        show = [[_size(t).replace("about ", "") for t in vs] for vs in (u, v, made)]
        out = [tree_of(num(t)) for t in made]
    else:
        u, v = ([_real(t) for t in vs] for vs in lists)
        sums = [sum(u[i] * v[k - i] for i in range(k + 1)) for k in range(count)]
        show = [[decimal(t, 6) for t in vs] for vs in (u, v, sums)]
        out = [("neg", ("num", t[1:])) if t[0] == "-" else ("num", t) for t in show[2]]
    steps = [(f"The term c({x}) collects all products whose places add up to {x}: a(0)b({x}) + a(1)b({x} - 1) + ... + a({x})b(0).", None)]
    if count > 2:
        steps.append((f"c(2) = a(0)b(2) + a(1)b(1) + a(2)b(0) = {show[2][2]}", None))
    rows = [[str(k), show[0][k], show[1][k], show[2][k]] for k in range(count)]
    return ("group", "[", "]", *out), steps, "", {"head": [x, "a", "b", "c"], "rows": rows}


def _real(e: Expr) -> float:
    v = evalf(e)
    if isinstance(v, complex):
        raise MathDomainError("The terms have to be real numbers.")
    return v


# --- small sets ---------------------------------------------------------------

def cantor(value: Expr) -> tuple:
    """Whether a fraction is in the Cantor set, from its digits in base three."""
    if not is_num(value) or not 0 <= value.args[0] <= 1:
        raise MathDomainError("This needs a fraction from 0 to 1.", hint="An example: cantor(1/4).")
    x = value.args[0]
    if x.denominator > 10 ** 9:
        raise MathLimitError("The number below the line is too large here.")
    v, low, size, seen, digits, words = x, Q(0), Q(1), {}, "", []
    while v not in seen:
        if len(digits) > MAX_WALK:
            raise MathLimitError("The digits need too long until they repeat.")
        seen[v] = len(digits)
        size /= 3
        if Q(1, 3) < v < Q(2, 3):
            steps = [*((w, None) for w in words[:5]), (f"Step {len(digits) + 1} takes out everything between {_size(low + size)} and {_size(low + 2 * size)}. {_say(x)} is in there.", None)]
            return ("word", "no"), steps, "Every way to write it in base three has a digit 1.", None
        right = v >= Q(2, 3)
        low += 2 * size if right else 0
        digits += "2" if right else "0"
        words.append(f"Step {len(digits)}: it's in the {'right' if right else 'left'} third.")
        v = 3 * v - (2 if right else 0)
    turn = seen[v]
    before, again = digits[:turn], digits[turn:]
    steps = [*((w, None) for w in words[:5]), (f"After that, it goes on in the same way: in base three it's 0.{before if len(before) <= 40 else before[:40] + '...'}({again if len(again) <= 40 else again[:40] + '...'}), and what is in brackets repeats.", None)]
    note = "It's the end of a piece, so it stays forever." if again in ("0", "2") else "It isn't the end of any piece, and it still stays forever."
    return ("word", "yes"), steps, note, None


def dust(n: int) -> tuple:
    """What is left after n steps of taking out the middle thirds."""
    if not 0 <= n <= 60:
        raise MathLimitError("From 0 to 60 steps.")
    rows = [[str(k), str(2 ** k), _say(Q(1, 3 ** k)), _say(Q(2 ** k, 3 ** k)), _about(Q(2 ** k, 3 ** k))] for k in range(min(n, 12) + 1)]
    left = Q(2 ** n, 3 ** n)
    steps = [(f"Every step makes two pieces of each one, so there {'is 1' if n == 0 else f'are {2 ** n}'}.", None),
             (f"Each one is {_say(Q(1, 3 ** n))} long.", None),
             (f"Together, that's (2/3)^{n}, about {_about(left)}. It goes to 0.", None)]
    return num(left), steps, "", {"head": ["step", "pieces", "length of one", "all together", "about"], "rows": rows}


def off_the_list(values: list[Expr]) -> tuple:
    """A number that isn't on a list of numbers, by Cantor's diagonal."""
    if not values or not all(is_num(v) and 0 <= v.args[0] < 1 for v in values):
        raise MathDomainError("This needs a list of numbers from 0 to 1, without the 1.", hint="An example: offthelist([0.31, 1/3, 0.777]).")
    if len(values) > 30:
        raise MathLimitError("At most 30 numbers.")
    size, made, rows = 10 ** len(values), "", []
    for i, v in enumerate(values):
        q = v.args[0]
        text = str(q.numerator * size // q.denominator).rjust(len(values), "0")
        made += "4" if text[i] == "5" else "5"
        rows.append([str(i + 1), f"0.{text}{'' if q * size % 1 == 0 else '...'}", text[i], made[-1]])
    steps = [("Go down the diagonal: look at digit 1 of number 1, digit 2 of number 2, and so on.", None),
             ("Write a 5 each time, or a 4 if the digit is a 5.", None),
             (f"0.{made} differs from number k at digit k, so it isn't any of them.", None)]
    return ("num", f"0.{made}"), steps, "No digit is a 0 or a 9, so it isn't one of them in another way of writing it, either.", {"head": ["number", "digits", "on the diagonal", "new digit"], "rows": rows}


def blanket(error: Expr, count: int) -> tuple:
    """Intervals around the fractions between 0 and 1 that are shorter than an error, all together."""
    eps = _error(error)
    if not 1 <= count <= 40:
        raise MathLimitError("From 1 to 40 fractions.")
    rows, below, above = [], 2, 1
    for k in range(1, count + 1):
        f, half = Q(above, below), eps / 2 ** (k + 1)
        rows.append([str(k), _say(f), _size(2 * half), _about(f - half), _about(f + half)])
        while True:
            above += 1
            if above == below:
                above, below = 1, below + 1
            if math.gcd(above, below) == 1:
                break
    total = eps * (1 - Q(1, 2 ** count))
    steps = [(f"Fraction number k gets an interval of the length {_say(eps)} divided by 2^k, with the fraction in the middle.", None),
             (f"The first {count} have the length {_size(total)} together." if count > 1 else f"The first one has the length {_say(total)}.", None),
             (f"All of them, without an end, add up to {_say(eps)}.", None)]
    note = f"So all fractions between 0 and 1 fit under a blanket of the length {_say(eps)}. The rest of the line, {_say(1 - eps)} or more, holds no fraction at all." if eps < 1 else "Try a smaller error, such as 1/100."
    return num(total), steps, note, {"head": ["k", "fraction", "length", "from about", "to about"], "rows": rows}


__all__ = ["blanket", "cantor", "condense", "dust", "enough_terms", "greedy", "off_the_list", "reorder", "rest_after", "root_ratio", "series_product", "telescope"]
