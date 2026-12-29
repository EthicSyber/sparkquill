"""Values with many digits. Everything is a whole number divided by a power of ten here, so Python and JavaScript get the same digits.

Mirrors ``web/assets/js/core/math/precise.js``. An ordinary decimal number holds about 16 digits. That's too few to say how wrong a
calculation with rounded numbers is, so the true values come from here.
"""
from __future__ import annotations

from fractions import Fraction as Q
from functools import lru_cache

from ..errors import MathDomainError, MathLimitError, MathSyntaxError
from .expr import Expr, int_root

FIGURES = 60           # a value keeps so many digits
WIDE = 90              # the sums inside work with so many digits after the point
ONE = 10**WIDE
MAX_POWER = 700        # e^700 has 305 digits
MAX_TURNS = 10**20     # larger angles aren't worked out


def lead(v: Q) -> int:
    """The place of the first digit that isn't 0: 2 for 345, 0 for 3.45 and -3 for 0.00345."""
    top, below = abs(v.numerator), v.denominator
    k = len(str(top)) - len(str(below))
    return k if (top >= below * 10**k if k >= 0 else top * 10**-k >= below) else k - 1


def ten(k: int) -> Q:
    return Q(10) ** k


def nearest(v: Q, figures: int) -> Q:
    """Rounded to so many figures. A half goes away from zero."""
    if not v:
        return v
    unit = ten(lead(v) - figures + 1)
    n = (2 * abs(v) / unit + 1) // 2
    return n * unit if v > 0 else -n * unit


def _keep(v: Q) -> Q:
    return nearest(v, FIGURES) if v.denominator > 1 and v.denominator.bit_length() > 200 else v


def _cut(a: int, b: int) -> int:
    """A whole division toward zero."""
    return a // b if (a < 0) == (b < 0) else -(-a // b)


def _in(v: Q) -> int:
    return _cut(v.numerator * ONE, v.denominator)


def _times(a: int, b: int) -> int:
    return _cut(a * b, ONE)


def _arc_small(x: int, sign: int) -> int:
    """x - x^3/3 + x^5/5 and so on for the arc tangent, and with plus signs for the inverse of tanh."""
    out, term, k, square = 0, x, 1, _times(x, x)
    while term:
        out += _cut(term, k)
        term, k = sign * _times(term, square), k + 2
    return out


@lru_cache(maxsize=1)
def _pi() -> int:
    return 16 * _arc_small(ONE // 5, -1) - 4 * _arc_small(ONE // 239, -1)


@lru_cache(maxsize=1)
def _ln2() -> int:
    return 2 * _arc_small(ONE // 3, 1)


def pi() -> Q:
    return Q(_pi(), ONE)


def root(v: Q, n: int = 2) -> Q:
    """The nth root of a number from 0 up."""
    if not v:
        return v
    k = WIDE - lead(v) // n
    return Q(int_root(v.numerator * 10 ** (n * k) // v.denominator, n)) / ten(k) if k >= 0 else Q(int_root(int(v / ten(-n * k)), n)) * ten(-k)


def exp(v: Q) -> Q:
    if abs(v) > MAX_POWER:
        raise MathLimitError("That number is too large or too small to work with here.")
    x = _in(v)
    k = (2 * x + _ln2()) // (2 * _ln2())
    x -= k * _ln2()
    out, term, n = 0, ONE, 0
    while term:
        out, n = out + term, n + 1
        term = _cut(_times(term, x), n)
    return Q(out, ONE) * Q(2) ** k


def ln(v: Q) -> Q:
    if v <= 0:
        raise MathDomainError("The logarithm of a number that isn't above zero is not defined.")
    k = v.numerator.bit_length() - v.denominator.bit_length()
    m = v / Q(2) ** k
    if 3 * m > 4:
        k, m = k + 1, m / 2
    return Q(2 * _arc_small(_in((m - 1) / (m + 1)), 1) + k * _ln2(), ONE)


def _turned(v: Q) -> tuple[int, int]:
    """An angle less a whole number of quarter turns, and that number."""
    if abs(v) > MAX_TURNS:
        raise MathLimitError("That angle is too large to work with here.")
    x, half = _in(v), _pi()
    k = (4 * x + half) // (2 * half)
    return x - _cut(k * half, 2), k % 4


def _wave(x: int, term: int, n: int) -> int:
    """The series of the sine from n = 1, and of the cosine from n = 0."""
    out, square = 0, _times(x, x)
    while term:
        out += term
        term, n = -_cut(_times(term, square), (n + 1) * (n + 2)), n + 2
    return out


def sin(v: Q, ahead: int = 0) -> Q:
    x, k = _turned(v)
    k = (k + ahead) % 4
    out = _wave(x, ONE, 0) if k % 2 else _wave(x, x, 1)
    return Q(-out if k > 1 else out, ONE)


def cos(v: Q) -> Q:
    return sin(v, 1)


def tan(v: Q) -> Q:
    below = cos(v)
    if not below:
        raise MathDomainError("The tangent is not defined there.")
    return sin(v) / below


def atan(v: Q) -> Q:
    if abs(v) > 1:
        return (1 if v > 0 else -1) * pi() / 2 - atan(1 / v)
    x = _keep(v)
    for _ in range(3):
        x = Q(_in(x / (1 + root(1 + x * x))), ONE)
    return Q(8 * _arc_small(_in(x), -1), ONE)


def asin(v: Q) -> Q:
    if abs(v) > 1:
        raise MathDomainError("asin needs a value from -1 to 1.")
    return (1 if v > 0 else -1) * pi() / 2 if abs(v) == 1 else atan(v / root(1 - v * v))


def acos(v: Q) -> Q:
    if abs(v) > 1:
        raise MathDomainError("acos needs a value from -1 to 1.")
    return pi() / 2 - asin(v)


def sinh(v: Q) -> Q:
    return (exp(v) - exp(-v)) / 2


def cosh(v: Q) -> Q:
    return (exp(v) + exp(-v)) / 2


def power(b: Q, x: Q) -> Q:
    """A power, also with a fraction on top."""
    if x.denominator == 1:
        n = int(x)
        if not b and n <= 0:
            raise MathDomainError("You can't divide by zero.")
        if b and abs(n) * (abs(lead(b)) + 1) > 1000:
            raise MathLimitError("That number is too large or too small to work with here.")
        return b**n if len(str(b.numerator)) + len(str(b.denominator)) < 8 and abs(n) <= 64 else _keep(_repeat(_keep(b if n >= 0 else 1 / b), abs(n)))
    if b < 0:
        if x.denominator % 2 == 0:
            raise MathDomainError("An even root of a negative number is not real.")
        return power(-b, x) * (-1 if x.numerator % 2 else 1)
    if not b:
        if x < 0:
            raise MathDomainError("You can't divide by zero.")
        return b
    if x.denominator <= 12 and abs(x.numerator) <= 12:
        return power(root(b, x.denominator), Q(x.numerator))
    return exp(x * ln(b))


def _repeat(b: Q, n: int) -> Q:
    out = Q(1)
    while n:
        if n % 2:
            out = _keep(out * b)
        b, n = _keep(b * b) if n > 1 else b, n // 2
    return out


def _floor(v: Q) -> Q:
    return Q(v.numerator // v.denominator)


WORK = {"sin": sin, "cos": cos, "tan": tan, "asin": asin, "acos": acos, "atan": atan, "sinh": sinh, "cosh": cosh, "tanh": lambda v: sinh(v) / cosh(v), "ln": ln, "abs": abs, "sign": lambda v: Q((v > 0) - (v < 0)),
        "floor": _floor, "ceil": lambda v: -_floor(-v)}


def fine(e: Expr, known: dict[str, Q] | None = None) -> Q:
    """The value of an expression to about 60 digits, or exactly if it's a fraction. ``known`` has the values of the letters."""
    if e.kind == "n":
        return e.args[0]
    if e.kind == "s":
        if e.name not in (known or {}):
            raise MathSyntaxError(f"The value of {e.name} is not known.", hint="This needs a number.")
        return known[e.name]
    if e.kind == "c":
        if e.name not in ("pi", "e"):
            raise MathDomainError("That is not a real number.")
        return pi() if e.name == "pi" else exp(Q(1))
    if e.kind == "^" and e.args[0].kind == "c" and e.args[0].name == "e":
        return _keep(exp(fine(e.args[1], known)))
    vs = [fine(a, known) for a in e.args]
    if e.kind == "+":
        return _keep(sum(vs, Q(0)))
    if e.kind == "*":
        out = Q(1)
        for v in vs:
            out = _keep(out * v)
        return out
    if e.kind == "^":
        return _keep(power(*vs))
    if e.name == "log":
        return _keep(ln(vs[0]) / ln(vs[1]))
    if e.name not in WORK or len(vs) > 1:
        raise MathSyntaxError(f"{e.name} can't be worked out with many digits here.")
    return _keep(WORK[e.name](vs[0]))
