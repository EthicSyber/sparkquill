"""Calculating with few digits: rounding, errors, base 2, the numbers in a computer, and how a small error grows.

Mirrors ``web/assets/js/core/math/rounding.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
Rounded numbers are exact fractions here, and true values have about 60 digits, so nothing depends on the machine that runs this.
"""
from __future__ import annotations

from fractions import Fraction as Q

from ..errors import MathDomainError, MathLimitError, MathShapeError, MathSyntaxError
from . import precise as pr
from .algebra import coefficients, number_tree, pick_letter, simplify
from .calculus import diff
from .expr import Expr, div, fn, is_num, letters, mul, num, subs, sym, tree_of
from .syntax import to_text

MAX_FIGURES = 50    # so many digits of a value can be shown
MAX_KEPT = 15       # a calculation can keep so many digits
MAX_BITS = 60       # so many digits in base 2 after the point
MAX_ITEMS = 40
MAX_OPERATIONS = 60
BITS = 52           # a number in a computer has so many digits in base 2 after its first 1
LOWEST, HIGHEST = -1022, 1023


# --- how numbers are written -----------------------------------------------------------

def _figures(v: Q, figures: int, zeros: bool = False) -> str:
    """Rounded to so many figures, such as 0.00314 or 3.14e-9. ``zeros`` keeps the zeros at the end."""
    if not v:
        return "0"
    v = pr.nearest(v, figures)
    exp = pr.lead(v)
    digits = str(int(abs(v) / pr.ten(exp - figures + 1)))
    digits = digits if zeros else digits.rstrip("0")
    sign = "-" if v < 0 else ""
    if exp < -6 or exp >= 15:
        return f"{sign}{digits[0]}{'.' + digits[1:] if len(digits) > 1 else ''}e{exp}"
    if exp < 0:
        return f"{sign}0.{'0' * (-exp - 1)}{digits}"
    return sign + digits.ljust(exp + 1, "0") if len(digits) <= exp + 1 else f"{sign}{digits[:exp + 1]}.{digits[exp + 1:]}"


def _words(text: str) -> str:
    """In a sentence, 3.14e-9 is 3.14*10^-9."""
    return text.replace("e", "*10^")


def _short(v: Q, figures: int = 4) -> str:
    return _words(_figures(v, figures))


def _ends(v: Q) -> int | None:
    """How many digits a number has after the point, or nothing if they never end."""
    below, twos, fives = v.denominator, 0, 0
    while below % 2 == 0:
        below, twos = below // 2, twos + 1
    while below % 5 == 0:
        below, fives = below // 5, fives + 1
    return max(twos, fives) if below == 1 else None


def _whole_text(v: Q) -> str:
    """Every digit of a number that ends."""
    after = _ends(v)
    digits = str(int(abs(v) * 10**after)).zfill(after + 1)
    return ("-" if v < 0 else "") + (digits[:-after] + "." + digits[-after:] if after else digits)


def _long(v: Q, figures: int) -> str:
    """Every digit if there are only a few more than ``figures``, and otherwise the first ones with dots."""
    many = figures + 4
    if v == pr.nearest(v, many):
        return _words(_figures(v, many))
    cut = pr.nearest(v, many)
    if abs(cut) > abs(v):
        cut -= pr.ten(pr.lead(v) - many + 1) * (1 if v > 0 else -1)
    text = _figures(cut, many, True)
    head, e, tail = text.partition("e")
    return _words(head + ("…" if "." in head or e else "") + e + tail)


def _tree(v: Q):
    """A number the way people write it: with all its digits if there are few of them."""
    after = _ends(v)
    return tree_of(num(v)) if after is None or after > 12 else number_tree(_whole_text(v))


def _rough(e: Expr):
    """A fraction with a long bar below isn't worth reading, so it's rounded."""
    return number_tree(_figures(e.args[0], 6)) if is_num(e) and e.args[0].denominator > 1000 else tree_of(e)


def _ended(text: str) -> str:
    """A sentence that ends with a number. After dots, there's no other one."""
    return text if text.endswith("…") else text + "."


def _say(e: Expr) -> str:
    return to_text(tree_of(e))


def _many(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def _kept(n: int) -> int:
    if not 1 <= n <= MAX_KEPT:
        raise MathLimitError(f"This works with 1 to {MAX_KEPT} digits.")
    return n


# --- rounding and errors ---------------------------------------------------------------

def many_digits(e: Expr, n: int) -> tuple:
    """The value of an expression with up to 50 digits."""
    if not 1 <= n <= MAX_FIGURES:
        raise MathLimitError(f"This shows 1 to {MAX_FIGURES} digits.")
    v = pr.fine(e)
    exact = pr.nearest(v, n) == v and is_num(e)
    return number_tree(_figures(v, n, not exact)), [], "That's exact." if exact else f"Rounded to {_many(n, 'digit')}.", None


def significant(e: Expr, n: int) -> tuple:
    """A number rounded to so many digits that count."""
    v = pr.fine(e)
    _kept(n)
    if not v:
        return num(0), [("0 stays 0. It has no first digit that counts.", None)], "", None
    k, out = pr.lead(v), pr.nearest(v, n)
    digits = str(int(abs(v) * pr.ten(n - k)))
    steps = [(f"Start at the first digit that isn't 0. That's the {digits[0]}.", None)]
    if out == v:
        steps.append((f"The number has no more than {_many(n, 'digit')} from there on, so nothing changes.", None))
    else:
        up = abs(out) > abs(v)
        steps.append((f"Keep {_many(n, 'digit')}: {digits[:n]}. The next one is {digits[n]}, so round {'up' if up else 'down'}.", None))
    text = _figures(out, n, True)
    plain = "e" not in text and "." not in text and text.endswith("0") and k >= n
    note = f"The zeros at the end only hold the place. Written as {_words(_sci(out, n))}, everybody sees which digits count." if plain else ""
    return number_tree(text), steps, note, None


def _sci(v: Q, n: int) -> str:
    k = pr.lead(v)
    digits = str(int(abs(v) / pr.ten(k - n + 1)))
    return f"{'-' if v < 0 else ''}{digits[0]}{'.' + digits[1:] if n > 1 else ''}e{k}"


def _right_digits(gap: Q, true: Q) -> int:
    """How many digits of a rounded number are right: the error is at most half a unit in the last of them."""
    n = 0
    while n < MAX_FIGURES and 2 * gap <= pr.ten(pr.lead(true) - n):
        n += 1
    return n


def _errors(near: Expr, true: Expr, relative: bool) -> tuple:
    a, b = pr.fine(near), pr.fine(true)
    exact = is_num(near) and is_num(true)
    gap = abs(a - b)
    show = lambda v: _tree(v) if exact else number_tree(_figures(v, 6))  # noqa: E731
    text = lambda v: _short(v, 6)  # noqa: E731
    steps = [(f"The absolute error is the distance from the true value: |{_long(a, 8)} - {_held(_long(b, 8))}| = {text(gap)}.", None)]
    rows = [["Absolute error", text(gap)]]
    if not b:
        if relative:
            raise MathDomainError("There's no relative error if the true value is 0.", hint="Use offby for the absolute error.")
        return show(gap), steps, "The true value is 0, so there's no relative error.", {"head": ["Error", "Size"], "rows": rows}
    part = gap / abs(b)
    steps.append((f"The relative error compares it with the true value: {text(gap)} ÷ {_long(abs(b), 8)} = {text(part)}. That's {_short(100 * part)}%.", None))
    right = _right_digits(gap, b)
    rows += [["Relative error", text(part)], ["In percent", f"{_short(100 * part)}%"], ["Digits that are right", "all" if not gap else str(right)]]
    return show(part if relative else gap), steps, "", {"head": ["Error", "Size"], "rows": rows}


def _held(text: str) -> str:
    return f"({text})" if text.startswith("-") else text


def off_by(near: Expr, true: Expr) -> tuple:
    """The absolute error of a value, and everything else there is to say about it."""
    return _errors(near, true, False)


def relative_error(near: Expr, true: Expr) -> tuple:
    """The error as a part of the true value."""
    return _errors(near, true, True)


# --- base 2 ----------------------------------------------------------------------------

def _base_two(n: int) -> str:
    return format(n, "b")


def binary(v: Q, places: int | None = None) -> tuple:
    """A number in base 2, also with digits after the point."""
    if places is not None and not 1 <= places <= MAX_BITS:
        raise MathLimitError(f"This shows 1 to {MAX_BITS} digits after the point.")
    if abs(v) >= 2**64:
        raise MathLimitError("This works for numbers below 2^64.")
    sign, size = "-" if v < 0 else "", abs(v)
    whole = int(size)
    left, out, seen, rows = size - whole, "", {}, []
    steps = [(f"The whole number: {whole} is {_base_two(whole)} in base 2.", None)]
    block = None
    if left:
        steps.append(("After the point: double what's left, again and again. If it gets to 1 or more, write a 1 and take the 1 away. If not, write a 0.", None))
    while left and len(out) < (places or MAX_BITS):
        if left in seen:
            block = out[seen[left]:]
            break
        seen[left] = len(out)
        double = 2 * left
        digit = int(double)
        rows.append([str(left), str(double), str(digit)])
        out, left = out + str(digit), double - digit
    table = {"head": ["What's left", "Doubled", "Digit"], "rows": rows} if rows else None
    start = f"{sign}{_base_two(whole)}"
    if not left:
        return ("word", start + ("." + out if out else "")), steps, "It ends, so this is exact." if out else "", table
    if block and places is None:
        steps.append((f"{list(seen)[seen[left]]} was left before, so from here on, everything repeats.", None))
        shown = out + block
        while len(shown) < 8:
            shown += block
        return ("word", f"{start}.{shown}…"), steps, f"The {'digit' if len(block) == 1 else 'digits'} {block} {'repeats' if len(block) == 1 else 'repeat'} without end.", table
    if block:
        while len(out) < places:
            out += block
        out = out[:places]
    return ("word", f"{start}.{out}…"), steps, "It goes on. In base 2, only fractions with 2, 4, 8, 16 and so on below the bar end.", table


def from_binary(t) -> tuple:
    """The value of a number that's written in base 2."""
    minus = t[0] == "neg"
    text = (t[1] if minus else t)[1] if (t[1] if minus else t)[0] == "num" else ""
    if not text or set(text) - set("01."):
        raise MathSyntaxError("This needs a number in base 2, with the digits 0 and 1.", hint="Try frombinary(101.011).")
    if len(text) > 2 * MAX_BITS:
        raise MathLimitError(f"This works with up to {2 * MAX_BITS} digits.")
    whole, _, tail = text.partition(".")
    v = Q(int(whole + tail, 2), 2 ** len(tail))
    ones = [len(whole) - 1 - i for i, d in enumerate(whole + tail) if d == "1"]
    steps = []
    if ones and len(ones) <= 16:
        tree = [_power_of_two(k) for k in ones]
        steps = [("Each 1 is worth a power of two. Before the point it's 1, 2, 4, 8 and so on, and after it 1/2, 1/4, 1/8 and so on.", None), ("Add what the ones are worth:", ("add", *tree) if len(tree) > 1 else tree[0])]
    after = _ends(v)
    out = num(-v if minus else v)
    return out, steps, f"As a decimal, that's {_whole_text(-v if minus else v)}." if after and after <= 24 else "", None


def _power_of_two(k: int):
    return ("num", str(2**k)) if k >= 0 else ("div", ("num", "1"), ("num", str(2**-k)))


def _two_to(k: int):
    return ("pow", ("num", "2"), ("neg", ("num", str(-k))) if k < 0 else ("num", str(k)))


def _nearest_even(v: Q) -> int:
    """The nearest whole number of a number from 0 up. A half goes to the even one, as in a computer."""
    n = int(v)
    rest = 2 * (v - n)
    return n + (rest > 1 or rest == 1 and n % 2)


def _doubled(v: Q) -> tuple[int, int]:
    """A number from 0 up as m * 2^(e - 52), with m between 2^52 and 2^53: the way a computer keeps it."""
    e = v.numerator.bit_length() - v.denominator.bit_length()
    if v < Q(2) ** e:
        e -= 1
    m = _nearest_even(v / Q(2) ** (e - BITS))
    if m == 2 ** (BITS + 1):
        m, e = m // 2, e + 1
    if e > HIGHEST:
        raise MathLimitError("That's more than a computer can keep in 64 bits. It would say infinity.", hint="The largest number is about 1.8*10^308.")
    if e < LOWEST:
        raise MathLimitError("That's too close to 0 for this tool.", hint="It works from about 2.2*10^-308 up.")
    return m, e


def stored(v: Q) -> tuple:
    """The number that a computer keeps in 64 bits instead of the one you type."""
    if not v:
        return num(0), [("0 has its own pattern: 64 zeros.", None)], "It's stored exactly.", None
    m, e = _doubled(abs(v))
    out = m * Q(2) ** (e - BITS) * (1 if v > 0 else -1)
    first = abs(v) / Q(2) ** e
    steps = [(f"Write it as a number from 1 to 2, times a power of two: {_long(first, 8)}*2^{e}.", None),
             (f"In base 2, keep {BITS} digits after the point, and round the last one. That gives {m}*2^{e - BITS}.", None)]
    bits = _base_two(m)[1:]
    rows = [["Sign", "1" if v < 0 else "0", "minus" if v < 0 else "plus"], ["Exponent", _base_two(e + HIGHEST).zfill(11), f"{e + HIGHEST} - {HIGHEST} = {e}"], ["Digits", f"{bits[:26]} {bits[26:]}", f"after 1. in base 2, {BITS} of them"]]
    gap = out - v
    note = f"It's stored {_short(abs(gap), 3)} too {'high' if gap > 0 else 'low'}." if gap else "It's stored exactly."
    text = _whole_text(out)
    if len(text) > 120:
        text = _figures(out, 40)
        note += " Only the first 40 digits are shown."
    return number_tree(text), steps, note, {"head": ["Part", "Bits", "Meaning"], "rows": rows}


def spacing(v: Q) -> tuple:
    """How far it is from a number in a computer to the next one."""
    if not v:
        raise MathDomainError("This needs a number that isn't 0.")
    m, e = _doubled(abs(v))
    k = e - BITS
    steps = [(f"The number lies between 2^{e} and 2^{e + 1}.", None), (f"With {BITS} digits after the first one, the last digit is worth 2^{e} ÷ 2^{BITS} = 2^{k}.", None)]
    return _two_to(k), steps, f"That's about {_short(Q(2) ** k, 3)}, or about {_short(Q(2) ** k / (m * Q(2) ** k), 2)} of the number.", None


# --- a calculation with few digits -----------------------------------------------------

class _Few:
    """Works out a tree, and rounds after every operation to so many digits. Without a number of digits, it keeps about 60."""

    def __init__(self, digits: int | None, known: dict[str, Q]) -> None:
        self.digits, self.known, self.steps, self.count = digits, known, [], 0

    def keep(self, said: str, v: Q) -> Q:
        """The result of one operation, rounded."""
        if self.digits is None:
            return pr.nearest(v, pr.FIGURES) if v.denominator.bit_length() > 200 else v
        self.count += 1
        if self.count > MAX_OPERATIONS:
            raise MathLimitError(f"This works with up to {MAX_OPERATIONS} operations.")
        out = pr.nearest(v, self.digits)
        text = f"{said} = {_long(v, self.digits)}"
        self.steps.append((f"{text}." if out == v else f"{_ended(text)} Rounded: {self.show(out)}.", None))
        return out

    def show(self, v: Q) -> str:
        return _words(_figures(v, self.digits or 12))

    def start(self, said: str, v: Q) -> Q:
        """A number that goes in. It's rounded too, if it has more digits."""
        if self.digits is None:
            return v
        out = pr.nearest(v, self.digits)
        if out != v:
            self.steps.append((f"{said} is kept as {self.show(out)}.", None))
        return out

    def two(self, a: Q, sign: str, b: Q, v: Q) -> Q:
        first = _held(self.show(a)) if sign == "^" else self.show(a)
        return self.keep(f"{first}{sign}{_held(self.show(b))}" if sign == "^" else f"{first} {sign} {_held(self.show(b))}", v)

    def work(self, t) -> Q:
        kind = t[0]
        if kind == "num":
            return self.start(t[1], Q(t[1]))
        if kind == "const" and t[1] in ("pi", "e"):
            return self.start(t[1], pr.pi() if t[1] == "pi" else pr.exp(Q(1)))
        if kind == "sym":
            if t[1] not in self.known:
                raise MathSyntaxError(f"The value of {t[1]} is not known.", hint="Say what it is after the number of digits: fewdigits(x^2 - 2, 4, x = 1.41).")
            return self.start(t[1], self.known[t[1]])
        if kind == "mixed":
            return self.start(f"{t[1]} {t[2]}/{t[3]}", Q(int(t[1])) + Q(int(t[2]), int(t[3])))
        if kind == "pct":
            return self.work(t[1]) / 100
        if kind == "neg":
            return -self.work(t[1])
        if kind == "add":
            out = self.work(t[1])
            for x in t[2:]:
                minus = x[0] == "neg"
                v = self.work(x[1] if minus else x)
                out = self.two(out, "-" if minus else "+", v, out - v if minus else out + v)
            return out
        if kind == "mul":
            out = self.work(t[1])
            for x in t[2:]:
                v = self.work(x)
                out = self.two(out, "·", v, out * v)
            return out
        if kind == "div":
            a, b = self.work(t[1]), self.work(t[2])
            if not b:
                raise MathDomainError("You can't divide by zero.", hint="With so few digits, the number below the bar became 0." if self.digits else "")
            return self.two(a, "÷", b, a / b)
        if kind == "pow":
            a, b = self.work(t[1]), self.work(t[2])
            return self.two(a, "^", b, pr.power(a, b))
        if kind == "call" and len(t) > 2:
            vs = [self.work(x) for x in t[2:]]
            if t[1] == "sqrt":
                if vs[0] < 0:
                    raise MathDomainError("An even root of a negative number is not real.")
                v = pr.root(vs[0])
            elif t[1] == "exp":
                v = pr.exp(vs[0])
            elif t[1] in pr.WORK and len(vs) == 1:
                v = pr.WORK[t[1]](vs[0])
            else:
                v = pr.fine(fn(t[1], *map(num, vs)))
            return self.keep(f"{t[1]}({', '.join(map(self.show, vs))})", v)
        raise MathSyntaxError("This needs a calculation with numbers.", hint="Try fewdigits(sqrt(101) - 10, 4).")


def few_digits(t, n: int, known: dict[str, Q]) -> tuple:
    """A calculation where only so many digits are kept after every operation."""
    few = _Few(_kept(n), known)
    out = few.work(t)
    if not few.steps:
        raise MathSyntaxError("This needs a calculation, with an operation in it.", hint="Try fewdigits(sqrt(101) - 10, 4).")
    true = _Few(None, known).work(t)
    gap = abs(out - true)
    if not gap:
        note = "That's exactly right."
    else:
        note = f"With all the digits, it's {_ended(_long(true, 6))}"
        note += f" The relative error is {_short(100 * gap / abs(true), 3)}%." if true else f" The error is {_short(gap, 3)}."
    return number_tree(_figures(out, n)), few.steps, note, None


def add_up(vs: list[Q], n: int) -> tuple:
    """A long sum with few digits: in the order that's given, from small to large, and with a correction."""
    _kept(n)
    if not 2 <= len(vs) <= MAX_ITEMS:
        raise MathShapeError(f"This needs from 2 to {MAX_ITEMS} numbers.")
    vs = [pr.nearest(v, n) for v in vs]
    show = lambda v: _words(_figures(v, n))  # noqa: E731
    steps = []

    def run(values: list[Q], told: bool = False) -> Q:
        total = values[0]
        for v in values[1:]:
            new = pr.nearest(total + v, n)
            if told:
                exact = total + v
                steps.append((_ended(f"{show(total)} + {_held(show(v))} = {_long(exact, n + 6)}") + ("" if exact == new else f" Rounded: {show(new)}."), None))
            total = new
        return total

    given = run(vs, True)
    small = run(sorted(vs, key=abs))
    total, lost = Q(0), Q(0)
    for v in vs:
        y = pr.nearest(v - lost, n)
        new = pr.nearest(total + y, n)
        lost = pr.nearest(pr.nearest(new - total, n) - y, n)
        total = new
    true = sum(vs, Q(0))
    row = lambda name, v: [name, show(v), "0" if v == true else _short(abs(v - true), 3)]  # noqa: E731
    table = {"head": ["Way", "Sum", "Off by"], "rows": [row("In this order", given), row("From small to large", small), row("With a correction", total), ["The true sum", _long(true, n + 6), ""]]}
    best = "The correction keeps what gets lost in one step, and puts it back in the next one."
    return number_tree(_figures(given, n)), steps, best if abs(total - true) < abs(given - true) else "", table


# --- how errors grow ---------------------------------------------------------------------

def condition(e: Expr, at: Expr | None = None) -> tuple:
    """How much larger a small relative error gets when it goes through a function."""
    x = pick_letter(e)
    slope = simplify(diff(e, x))
    whole = simplify(div(mul(sym(x), slope), e))
    steps = [("The derivative says how much the result moves:", tree_of(slope)), (f"Relative errors compare with {x} and with the result, so it's {x} times the derivative, divided by the function:", tree_of(whole))]
    if at is None:
        out = simplify(fn("abs", whole))
        return out, steps, "A small relative error of the number that goes in gets so many times as large.", None
    if letters(at):
        raise MathDomainError("This needs a number for the letter.")
    if abs(pr.fine(e, {x: pr.fine(at)})) < pr.ten(-40):
        raise MathDomainError("The function is 0 there, so there's no relative error of the result.", hint="Try a place close by.")
    v = simplify(subs(whole, {x: at}))
    steps.append((f"Put in {x} = {to_text(_tree(at.args[0])) if is_num(at) else _say(at)}:", _rough(v)))
    out = simplify(fn("abs", v))
    size = pr.fine(out)
    said = f"If {x} is off by 1%, the result is off by about {_short(size, 3)}%."
    lost = pr.lead(size) if size else 0
    return _rough(out), steps, said + (f" You lose about {_many(lost, 'digit')}: a touchy question." if lost > 0 else ""), None


def horner(e: Expr, at: Expr) -> tuple:
    """The value of a polynomial with as few multiplications as possible."""
    x = pick_letter(e)
    cs = coefficients(e, x)
    if cs is None or len(cs) < 2 or any(letters(c) for c in cs) or letters(at):
        raise MathDomainError("This needs a polynomial with one letter, and a number.", hint="Try horner(2x^3 - 6x^2 + 2x - 1, 3).")
    if len(cs) > MAX_ITEMS:
        raise MathLimitError(f"This works up to the power {MAX_ITEMS - 1}.")
    total, rows = cs[-1], [[_say(cs[-1]), "", _say(cs[-1])]]
    steps = [(f"Start with the first coefficient: {_say(cs[-1])}.", None)]
    for c in reversed(cs[:-1]):
        times = simplify(mul(total, at))
        new = simplify(times + c)
        steps.append((f"Times {_say(at)}, plus {_say(c)}: {_say(times)} + {_held(_say(c))} = {_say(new)}.", None))
        rows.append([_say(c), _say(times), _say(new)])
        total = new
    n = len(cs) - 1
    note = f"That's {_many(n, 'multiplication')}. With every power on its own, it can take {n * (n + 1) // 2}." if n > 1 else ""
    return total, steps, note, {"head": ["Coefficient", f"Times {_say(at)}", "Sum"], "rows": rows}


def order_of(errors: list[Expr], by: Expr | None = None) -> tuple:
    """The order of a method, from the errors that it makes while the step shrinks."""
    vs = [abs(pr.fine(e)) for e in errors]
    ratio = pr.fine(by) if by else Q(2)
    if len(vs) < 2 or len(vs) > MAX_ITEMS:
        raise MathShapeError("This needs at least two errors.", hint="Try orderof([0.1, 0.025, 0.00625]).")
    if not all(vs):
        raise MathDomainError("An error of 0 says nothing about the order.", hint="Try a larger step.")
    if ratio <= 1:
        raise MathDomainError("The last number says how many times smaller the step gets, so it has to be more than 1.")
    rows, p = [["1", _short(vs[0], 5), "", ""]], Q(0)
    for i, (a, b) in enumerate(zip(vs, vs[1:])):
        p = pr.ln(a / b) / pr.ln(ratio) if a != b else Q(0)
        rows.append([str(i + 2), _short(b, 5), _short(a / b, 4), _short(p, 4)])
    q = vs[-2] / vs[-1]
    size = _short(ratio, 4)
    steps = [(f"Divide each error by the next one. The last time, that's {_short(vs[-2], 5)} ÷ {_short(vs[-1], 5)} = {_short(q, 4)}.", None), (f"Which power of {size} is that? The order is ln({_short(q, 4)}) ÷ ln({size}) = {_short(p, 4)}.", None)]
    whole = pr.nearest(p, pr.lead(p) + 1) if p >= Q(1, 2) else Q(0)
    near = whole and abs(p - whole) <= Q(1, 5)
    note = f"That's close to {int(whole)}: with a step that's {size} times smaller, the error is about {_short(ratio ** int(whole), 4)} times smaller." if near else ""
    return number_tree(_figures(p, 4)), steps, note, {"head": ["Try", "Error", "Error before ÷ this one", "Order"], "rows": rows}


def tiny_steps(e: Expr, at: Expr, n: int) -> tuple:
    """A slope from two values with few digits, for smaller and smaller steps: first it gets better, and then worse."""
    _kept(n)
    x = pick_letter(e)
    if letters(at):
        raise MathDomainError("This needs a number for the letter.")
    a = pr.fine(at)
    true = pr.fine(simplify(diff(e, x)), {x: a})
    f = lambda v: pr.nearest(pr.fine(e, {x: v}), n)  # noqa: E731
    start, rows, best = f(a), [], None
    for k in range(1, n + 2):
        h = pr.ten(-k)
        slope = pr.nearest(pr.nearest(f(a + h) - start, n) / h, n)
        gap = abs(slope - true)
        rows.append([_words(_figures(h, 1)) if k < 4 else f"10^-{k}", _words(_figures(slope, n)), "0" if not gap else _short(gap, 3)])
        if best is None or gap < best[1]:
            best = (k, gap)
    steps = [(f"The true slope is {_ended(_long(true, 6))}", None), (f"Work out (f({x} + h) - f({x})) ÷ h, and keep {_many(n, 'digit')} each time.", None)]
    note = f"A large step isn't close enough, and with a tiny one, the digits cancel. Here, h = 10^-{best[0]} is best."
    return number_tree(_figures(pr.ten(-best[0]), 1)), steps, note, {"head": ["h", "Slope", "Error"], "rows": rows}
