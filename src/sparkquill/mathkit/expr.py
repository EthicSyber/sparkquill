"""Exact math values: fractions of any size, roots, pi, e, i, letters and functions of them.

Mirrors ``web/assets/js/core/math/expr.js``. An :class:`Expr` never changes, and is tidied as it is made: like terms are
collected, ``sqrt(12)`` becomes ``2*sqrt(3)`` and ``sin(pi/6)`` becomes ``1/2``. Two expressions with the same ``key``
are the same; :func:`same_value` also finds the ones that only look different.
"""
from __future__ import annotations

import cmath
import math
from decimal import ROUND_HALF_UP, Context
from fractions import Fraction
from typing import Callable, Iterable, Iterator

from ..errors import MathDomainError, MathLimitError, MathSyntaxError
from .syntax import FUNCTIONS, parse, to_tex, to_text

MAX_BITS = 20000     # of a whole number
MAX_TERMS = 1500     # of a sum while multiplying out
MAX_EXPAND = 40      # the largest power that is multiplied out
TRIAL = 2000         # primes up to here are pulled out of roots

Q = Fraction


class Expr:
    """``kind`` is ``n`` number, ``s`` letter, ``c`` constant, ``+`` sum, ``*`` product, ``^`` power or ``f`` function."""

    __slots__ = ("kind", "args", "key", "name")

    def __init__(self, kind: str, args: tuple, key: str, name: str = ""):
        self.kind, self.args, self.key, self.name = kind, args, key, name

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Expr) and self.key == other.key

    def __hash__(self) -> int:
        return hash(self.key)

    def __str__(self) -> str:
        return to_text(tree_of(self))

    def __repr__(self) -> str:
        return f"Expr({str(self)!r})"

    @property
    def tex(self) -> str:
        return to_tex(tree_of(self))

    # Python's own signs work on expressions, for people who use this as a library.
    def __add__(self, other): return add(self, _as(other))
    def __radd__(self, other): return add(_as(other), self)
    def __sub__(self, other): return sub(self, _as(other))
    def __rsub__(self, other): return sub(_as(other), self)
    def __mul__(self, other): return mul(self, _as(other))
    def __rmul__(self, other): return mul(_as(other), self)
    def __truediv__(self, other): return div(self, _as(other))
    def __rtruediv__(self, other): return div(_as(other), self)
    def __pow__(self, other): return power(self, _as(other))
    def __neg__(self): return neg(self)


def _as(value) -> Expr:
    if isinstance(value, Expr):
        return value
    if isinstance(value, (int, Fraction)) and not isinstance(value, bool):
        return num(value)
    if isinstance(value, str):
        return expr(value)
    raise MathSyntaxError(f"A {type(value).__name__} can't be used in an expression.", hint="Use a whole number, a Fraction or text.")


def num(value, below: int = 1) -> Expr:
    q = Q(value, below) if below != 1 else Q(value)
    if q.numerator.bit_length() > MAX_BITS or q.denominator.bit_length() > MAX_BITS:
        raise MathLimitError("That number has too many digits.")
    return Expr("n", (q,), str(q))


def sym(name: str) -> Expr:
    return Expr("s", (), name, name)


ZERO, ONE, TWO, MINUS, HALF = num(0), num(1), num(2), num(-1), num(1, 2)
PI, E, I, INF = (Expr("c", (), "#" + n, n) for n in ("pi", "e", "i", "inf"))


def is_num(e: Expr) -> bool:
    return e.kind == "n"


def is_int(e: Expr) -> bool:
    return e.kind == "n" and e.args[0].denominator == 1


def split_coef(e: Expr) -> tuple[Fraction, Expr]:
    """``6*x`` as 6 and ``x``."""
    if e.kind == "n":
        return e.args[0], ONE
    if e.kind == "*" and e.args[0].kind == "n":
        rest = e.args[1:]
        return e.args[0].args[0], rest[0] if len(rest) == 1 else _product(rest)
    return Q(1), e


def _product(args) -> Expr:
    return Expr("*", tuple(args), "(* " + " ".join(a.key for a in args) + ")")


def add(*terms: Expr) -> Expr:
    total = Q(0)
    parts: dict[str, list] = {}
    stack = list(reversed(terms))
    while stack:
        t = stack.pop()
        if t.kind == "+":
            stack.extend(reversed(t.args))
            continue
        c, rest = split_coef(t)
        if rest.key == "1":
            total += c
        elif rest.key in parts:
            parts[rest.key][0] += c
        else:
            parts[rest.key] = [c, rest]
    out = []
    for key in sorted(parts):
        c, rest = parts[key]
        if c == 1:
            out.append(rest)
        elif c != 0:
            out.append(_product((num(c), *(rest.args if rest.kind == "*" else (rest,)))))
    if total != 0 or not out:
        out.insert(0, num(total))
    if len(out) == 1:
        return out[0]
    if len(out) > MAX_TERMS:
        raise MathLimitError("That expression has too many terms.")
    return Expr("+", tuple(out), "(+ " + " ".join(a.key for a in out) + ")")


def mul(*factors: Expr) -> Expr:
    coef = Q(1)
    parts: dict[str, list] = {}
    stack = list(reversed(factors))
    while stack:
        f = stack.pop()
        if f.kind == "*":
            stack.extend(reversed(f.args))
        elif f.kind == "n":
            coef *= f.args[0]
        else:
            base, exp = (f.args[0], f.args[1]) if f.kind == "^" else (f, ONE)
            if base.key in parts:
                parts[base.key][1].append(exp)
            else:
                parts[base.key] = [base, [exp]]
    if coef == 0:
        return ZERO
    out = []
    again = False
    for key in sorted(parts):
        base, exps = parts[key]
        t = power(base, add(*exps)) if len(exps) > 1 else (base if exps[0].key == "1" else Expr("^", (base, exps[0]), f"(^ {base.key} {exps[0].key})"))
        if len(exps) == 1 and base.key == "#i" and exps[0].key != "1":
            t = power(base, exps[0])
        if t.kind == "n":
            coef *= t.args[0]
            continue
        again = again or t.kind == "*" or (t.args[0] if t.kind == "^" else t).key != key
        out.append(t)
    if again:
        return mul(num(coef), *out)
    if not out:
        return num(coef)
    out.sort(key=lambda a: a.key)
    if coef != 1:
        num(coef)
        out.insert(0, num(coef))
    return out[0] if len(out) == 1 else _product(out)


def neg(a: Expr) -> Expr:
    return mul(MINUS, a)


def sub(a: Expr, b: Expr) -> Expr:
    return add(a, neg(b))


def div(a: Expr, b: Expr) -> Expr:
    return mul(a, power(b, MINUS))


def _root_of_int(n: int, p: int, d: int) -> list[Expr]:
    """``n^(p/d)`` for a whole n above 1, as factors: a number and powers of primes between 0 and 1."""
    out: list[Expr] = []
    whole = Q(1)

    def put(prime: int, count: int) -> None:
        nonlocal whole
        e = Q(count * p, d)
        k = math.floor(e)
        if abs(k) * prime.bit_length() > MAX_BITS:
            raise MathLimitError("That number has too many digits.")
        whole *= Q(prime) ** k
        if e != k:
            out.append(Expr("^", (num(prime), num(e - k)), f"(^ {prime} {e - k})"))

    f = 2
    while f <= TRIAL and f * f <= n:
        k = 0
        while n % f == 0:
            n //= f
            k += 1
        if k:
            put(f, k)
        f += 1 if f == 2 else 2
    if n > 1:
        k = 1
        for r in (2, 3, 5, 7):
            root = int_root(n, r)
            while root ** r == n:
                n, k = root, k * r
                root = int_root(n, r)
        put(n, k)
    return [num(whole), *out]


def int_root(n: int, r: int) -> int:
    """The whole part of the r-th root of n."""
    if n < 2:
        return n
    x = 1 << (n.bit_length() // r + 1)
    while True:
        y = ((r - 1) * x + n // x ** (r - 1)) // r
        if y >= x:
            return x
        x = y


def is_positive(e: Expr) -> bool:
    """Surely above zero, whatever the letters are."""
    if e.kind == "n":
        return e.args[0] > 0
    if e.key in ("#pi", "#e", "#inf"):
        return True
    if e.kind == "^":
        return is_positive(e.args[0])
    if e.kind == "*":
        return all(is_positive(a) for a in e.args)
    return e.kind == "f" and e.name in ("exp", "cosh")


def power(b: Expr, e: Expr) -> Expr:
    if e.kind == "n":
        q = e.args[0]
        if q == 0:
            if b.key == "0":
                raise MathDomainError("0 to the power 0 is not defined.")
            return ONE
        if q == 1:
            return b
        whole = q.denominator == 1
        if b.kind == "n":
            v = b.args[0]
            if v == 0:
                if q < 0:
                    raise MathDomainError("You can't divide by zero.")
                return ZERO
            if v == 1:
                return ONE
            if whole:
                n = q.numerator
                if abs(n) * max(v.numerator.bit_length(), v.denominator.bit_length()) > 2 * MAX_BITS and v != -1:
                    raise MathLimitError("That number has too many digits.")
                return num(v ** n)
            if v < 0:
                if q.denominator == 2:
                    return mul(power(I, num(q.numerator)), power(num(-v), e))
                if q.denominator % 2:
                    return mul(num(-1 if q.numerator % 2 else 1), power(num(-v), e))
                return Expr("^", (b, e), f"(^ {b.key} {e.key})")
            parts = []
            if v.numerator > 1:
                parts += _root_of_int(v.numerator, q.numerator, q.denominator)
            if v.denominator > 1:
                parts += _root_of_int(v.denominator, -q.numerator, q.denominator)
            if len(parts) == 1 or (len(parts) == 2 and parts[0].key == "1"):
                return parts[-1]
            return mul(*parts)
        if b.key == "#i" and whole:
            return (ONE, I, MINUS, neg(I))[q.numerator % 4]
        if b.kind == "^":
            base, inner = b.args
            if whole or is_positive(base):
                return power(base, mul(inner, e))
            if inner.kind == "n" and inner.args[0].denominator == 1 and inner.args[0].numerator % 2 == 0 and not has(base, "#i"):
                return power(fn("abs", base), mul(inner, e))
        if b.kind == "*":
            if whole:
                return mul(*(power(f, e) for f in b.args))
            out, rest = [], []
            for f in b.args:
                if f.kind == "n" and f.args[0] < 0 and f.args[0] != -1:
                    out.append(power(num(-f.args[0]), e))
                    rest.append(MINUS)
                elif is_positive(f):
                    out.append(power(f, e))
                elif f.kind == "^" and f.args[1].kind == "n" and f.args[1].args[0].denominator == 1 and f.args[1].args[0].numerator % 2 == 0:
                    out.append(power(f, e))
                else:
                    rest.append(f)
            if out:
                return mul(*out, power(mul(*rest), e)) if rest else mul(*out)
        if b.kind == "f" and b.name == "abs" and whole and q.numerator % 2 == 0 and not has(b, "#i"):
            return power(b.args[0], e)
        if b.kind == "+" and not whole:
            c = content(b)
            if c != 1:
                pulled = power(num(c), e)
                if pulled.kind == "n":
                    return mul(pulled, power(add(*(mul(num(1 / c), t) for t in b.args)), e))
    elif b.key == "#e":
        if e.kind == "f" and e.name == "ln":
            return e.args[0]
        if e.kind == "*":
            turn = _turn(mul(e, neg(I)))  # e^(i*pi) is -1
            across, up = (None, None) if turn is None else (_sin_of(turn + Q(1, 2)), _sin_of(turn))
            if across and up:
                return add(across, mul(I, up))
            logs = [f for f in e.args if f.kind == "f" and f.name == "ln"]
            if len(logs) == 1:
                return power(logs[0].args[0], mul(*(f for f in e.args if f is not logs[0])))
        if e.kind == "+":  # e^(2 - ln(3)) is e^2/3
            logs = [t for t in e.args if t.kind == "f" and t.name == "ln" or t.kind == "*" and sum(f.kind == "f" and f.name == "ln" for f in t.args) == 1]
            if logs:
                return mul(power(E, add(*(t for t in e.args if t not in logs))), *(power(E, t) for t in logs))
    elif b.key == "1":
        return ONE
    elif b.kind == "^" and is_positive(b.args[0]):
        return power(b.args[0], mul(b.args[1], e))
    return Expr("^", (b, e), f"(^ {b.key} {e.key})")


def content(e: Expr) -> Fraction:
    """The largest positive number that divides every term of a sum evenly."""
    top, below = 0, 1
    for t in e.args if e.kind == "+" else (e,):
        c = split_coef(t)[0]
        top = math.gcd(top, abs(c.numerator))
        below = below * c.denominator // math.gcd(below, c.denominator)
    return Q(top, below) if top else Q(1)


# --- functions ----------------------------------------------------------------

_ROOT_2, _ROOT_6 = (mul(num(1, 4), power(num(k), HALF)) for k in (2, 6))
_SIN = {0: ZERO, 1: add(_ROOT_6, neg(_ROOT_2)), 2: HALF, 3: mul(HALF, power(TWO, HALF)), 4: mul(HALF, power(num(3), HALF)), 5: add(_ROOT_6, _ROOT_2), 6: ONE}  # in twelfths of pi
_TAN = {0: ZERO, 1: add(TWO, neg(power(num(3), HALF))), 2: power(num(3), num(-1, 2)), 3: ONE, 4: power(num(3), HALF), 5: add(TWO, power(num(3), HALF))}


def _turn(a: Expr) -> Fraction | None:
    """``a/pi`` when it is a plain number."""
    if a.key == "0":
        return Q(0)
    c, rest = split_coef(a)
    return c if rest.key == "#pi" else None


def _sin_of(turn: Fraction) -> Expr | None:
    n = turn * 12 % 24
    if n.denominator != 1:
        return None
    k = n.numerator
    sign = 1
    if k >= 12:
        k, sign = k - 12, -1
    v = _SIN.get(min(k, 12 - k))
    return None if v is None else v if sign > 0 else _flip(v)


def _negative(e: Expr) -> bool:
    """Whether to write ``-a`` instead: the first term has a minus."""
    lead = e.args[0] if e.kind == "+" else e
    if e.kind == "+" and lead.kind == "n":
        lead = e.args[1]
    return split_coef(lead)[0] < 0


def _flip(e: Expr) -> Expr:
    """``-e``, with the minus inside a sum."""
    return add(*(neg(t) for t in e.args)) if e.kind == "+" else neg(e)


def _look_up(table: dict[int, Expr], a: Expr) -> int | None:
    """The angle in twelfths of pi that has the value ``a``."""
    if letters(a):
        return None
    a = expand(a)
    for k, v in table.items():
        if v.key == a.key:
            return k
        if _flip(v).key == a.key:
            return -k
    return None


def _func(name: str, *args: Expr) -> Expr:
    return Expr("f", args, f"({name} {' '.join(a.key for a in args)})", name)


def fn(name: str, *args: Expr) -> Expr:
    a = args[0]
    if name == "sqrt":
        return power(a, HALF)
    if name == "cbrt":
        return power(a, num(1, 3))
    if name == "root":
        if args[1].key == "0":
            raise MathDomainError("There is no 0th root.")
        return power(a, power(args[1], MINUS))
    if name == "exp":
        return power(E, a)
    if name in ("sec", "csc", "cot"):
        if name == "cot":
            return div(fn("cos", a), fn("sin", a))
        return power(fn({"sec": "cos", "csc": "sin"}[name], a), MINUS)
    if name in ("sin", "cos", "tan"):
        turn = _turn(a)
        if turn is not None:
            if name == "tan":
                n = turn * 12 % 12
                if n == 6:
                    raise MathDomainError(f"tan({to_text(tree_of(a))}) is not defined.")
                if n.denominator == 1 and min(n.numerator, 12 - n.numerator) in _TAN:
                    v = _TAN[min(n.numerator, 12 - n.numerator)]
                    return _flip(v) if n > 6 else v
            else:
                v = _sin_of(turn if name == "sin" else turn + Q(1, 2))
                if v is not None:
                    return v
        if _negative(a):
            return _func(name, _flip(a)) if name == "cos" else neg(_func(name, _flip(a)))
        return _func(name, a)
    if name in ("asin", "acos", "atan"):
        if name == "atan":
            if a.kind != "n" and split_coef(a)[1].key == "#inf":
                return mul(num(1 if split_coef(a)[0] > 0 else -1, 2), PI)
            k = _look_up(_TAN, a)
            if k is not None:
                return mul(num(k, 12), PI)
        else:
            if a.kind == "n" and abs(a.args[0]) > 1:
                raise MathDomainError(f"{name}({a}) is not a real number: the value must be from -1 to 1.")
            k = _look_up(_SIN, a)
            if k is not None:
                return mul(num(Q(k if name == "asin" else 6 - k, 12)), PI)
        if _negative(a) and name != "acos":
            return neg(_func(name, _flip(a)))
        return _func(name, a)
    if name == "ln":
        if a.kind == "n":
            if a.args[0] <= 0:
                raise MathDomainError(f"The logarithm of {a} is not defined: it needs a number above zero.")
            if a.args[0] == 1:
                return ZERO
        if a.key == "#e":
            return ONE
        if a.kind == "^" and a.args[0].key == "#e":
            return a.args[1]
        if a.kind == "^" and is_positive(a.args[0]) and a.args[1].kind == "n":
            return mul(a.args[1], fn("ln", a.args[0]))
        return _func(name, a)
    if name == "log":
        base = args[1] if len(args) > 1 else num(10)
        if base.key == "#e":
            return fn("ln", a)
        if base.kind == "n" and (base.args[0] <= 0 or base.args[0] == 1):
            raise MathDomainError("The base of a logarithm must be above zero and not 1.")
        if a.key == "1":
            return ZERO
        if a.key == base.key:
            return ONE
        if a.kind == "n":
            if a.args[0] <= 0:
                raise MathDomainError(f"The logarithm of {a} is not defined: it needs a number above zero.")
            if base.kind == "n":
                k = math.log(as_float(a.args[0])) / math.log(as_float(base.args[0]))
                for below in (1, 2, 3, 4, 5, 6):
                    top = round_half(k * below)
                    if abs(k * below - top) < 1e-9 and abs(top) < 5000 and a.args[0] ** below == base.args[0] ** top:
                        return num(top, below)
        if a.kind == "^" and a.args[0].key == base.key:
            return a.args[1]
        return _func(name, a, base)
    if name == "abs":
        if has(a, "#i"):
            re, im = parts_of(a)
            return power(add(mul(re, re), mul(im, im)), HALF)
        if a.kind == "n":
            return num(abs(a.args[0]))
        if is_positive(a):
            return a
        if not letters(a) and not has(a, "#inf"):
            return a if evalf(a) >= 0 else neg(a)
        if a.kind == "f" and a.name == "abs":
            return a
        if a.kind == "*":
            return mul(*(_func("abs", f) if not is_positive(f) and f.kind != "n" and not (f.kind == "^") else fn("abs", f) for f in a.args))
        if a.kind == "^" and a.args[1].kind == "n":
            if a.args[1].args[0].denominator == 1 and a.args[1].args[0].numerator % 2 == 0:
                return a
            if a.args[1].args[0].denominator == 1:
                return power(fn("abs", a.args[0]), a.args[1])
        return _func("abs", _flip(a) if _negative(a) else a)
    if name in ("floor", "ceil", "round", "sign"):
        places = 0
        if name == "round" and len(args) > 1:
            if not is_int(args[1]) or abs(args[1].args[0]) > 100:
                raise MathDomainError("The number of decimals must be a whole number up to 100.")
            places = args[1].args[0].numerator
        if not letters(a):
            v = a.args[0] if a.kind == "n" else exactly(evalf(a))
            if name == "sign":
                return num((v > 0) - (v < 0))
            if name == "floor":
                return num(math.floor(v))
            if name == "ceil":
                return num(math.ceil(v))
            scale = Q(10) ** places
            v = v * scale
            return num(Q(math.floor(v + Q(1, 2)) if v >= 0 else math.ceil(v - Q(1, 2))) / scale)  # halves go away from zero
        return _func(name, *args)
    if name == "factorial":
        if a.kind == "n":
            if not is_int(a) or a.args[0] < 0:
                raise MathDomainError("Only whole numbers from 0 up have a factorial.")
            if a.args[0] > 1500:
                raise MathLimitError("That number has too many digits.")
            return num(math.factorial(a.args[0].numerator))
        return _func(name, a)
    if name in ("sinh", "tanh", "asinh", "atanh") and a.key == "0":
        return ZERO
    if name == "cosh" and a.key == "0":
        return ONE
    if name in ("sinh", "cosh", "tanh", "asinh", "atanh") and _negative(a):
        return _func(name, _flip(a)) if name == "cosh" else neg(_func(name, _flip(a)))
    if name in FUNCTIONS:
        return _func(name, *args)
    raise MathSyntaxError(f'There is no function called "{name}".')


def round_half(x: float) -> int:
    return math.floor(x + 0.5)


# --- looking inside -----------------------------------------------------------

def walk(e: Expr) -> Iterable[Expr]:
    yield e
    if e.kind != "n":
        for a in e.args:
            yield from walk(a)


def letters(e: Expr) -> list[str]:
    return sorted({x.name for x in walk(e) if x.kind == "s"})


def has(e: Expr, key: str) -> bool:
    return any(x.key == key for x in walk(e))


def rebuild(e: Expr, args) -> Expr:
    if e.kind == "+":
        return add(*args)
    if e.kind == "*":
        return mul(*args)
    if e.kind == "^":
        return power(*args)
    return fn(e.name, *args)


def subs(e: Expr, changes: dict[str, Expr]) -> Expr:
    """``e`` with every part whose key is in ``changes`` replaced."""
    if e.key in changes:
        return changes[e.key]
    if e.kind in ("n", "s", "c"):
        return e
    args = [subs(a, changes) for a in e.args]
    return e if all(a is b for a, b in zip(args, e.args)) else rebuild(e, args)


def parts_of(e: Expr) -> tuple[Expr, Expr]:
    """The real and the imaginary part, with every letter taken as real."""
    e = expand(e)
    re, im = [], []
    for t in e.args if e.kind == "+" else (e,):
        if not has(t, "#i"):
            re.append(t)
            continue
        fs = t.args if t.kind == "*" else (t,)
        rest = mul(*(f for f in fs if f.key != "#i"))
        if has(rest, "#i"):
            flat = expand(_no_i_below(t))
            if flat.key == t.key:
                raise MathDomainError("The real and imaginary parts of that can't be separated.")
            a, b = parts_of(flat)
            re.append(a)
            im.append(b)
        else:
            im.append(rest)
    return add(*re), add(*im)


def _no_i_below(t: Expr) -> Expr:
    """A term with ``i`` in a denominator, made real there with the conjugate."""
    out = []
    for f in t.args if t.kind == "*" else (t,):
        if f.kind == "^" and f.args[1].key == "-1" and has(f.args[0], "#i"):
            re, im = parts_of(f.args[0])
            out.append(mul(sub(re, mul(im, I)), power(expand(add(mul(re, re), mul(im, im))), MINUS)))
        else:
            out.append(f)
    return mul(*out)


# --- multiplying out ----------------------------------------------------------

def _terms(e: Expr) -> tuple:
    return e.args if e.kind == "+" else (e,)


def _times(a: Expr, b: Expr) -> Expr:
    ta, tb = _terms(a), _terms(b)
    if len(ta) * len(tb) > MAX_TERMS:
        raise MathLimitError("That expression has too many terms to multiply out.")
    return add(*(mul(x, y) for x in ta for y in tb))


def expand(e: Expr) -> Expr:
    """Every product of sums multiplied out."""
    if e.kind in ("n", "s", "c"):
        return e
    if e.kind == "+":
        return add(*(expand(a) for a in e.args))
    if e.kind == "*":
        out = ONE
        for f in e.args:
            out = _times(out, expand(f))
        return out
    if e.kind == "^":
        base, exp = expand(e.args[0]), expand(e.args[1])
        if base.kind == "+" and is_int(exp) and 1 < abs(exp.args[0]) <= MAX_EXPAND:
            n = abs(exp.args[0].numerator)
            out = ONE
            square = base
            while n:
                if n % 2:
                    out = _times(out, square)
                n //= 2
                if n:
                    square = _times(square, square)
            return power(out, MINUS) if exp.args[0] < 0 else out
        out = power(base, exp)
        return expand(out) if out.kind == "*" and out.key != e.key and any(f.kind == "+" or f.kind == "^" and f.args[0].kind == "+" and is_int(f.args[1]) and f.args[1].args[0] > 0 for f in out.args) else out
    return fn(e.name, *(expand(a) for a in e.args))


# --- decimals -----------------------------------------------------------------

def exactly(x: float) -> Fraction:
    """The exact value of a decimal number."""
    if x != x or abs(x) == math.inf:
        raise MathLimitError("That number is too large.")
    return Fraction(x)


def as_float(q: Fraction) -> float:
    try:
        return q.numerator / q.denominator
    except OverflowError:
        raise MathLimitError("That number is too large for a decimal.") from None


def evalf(e: Expr, env: dict[str, float] | None = None) -> float:
    """The real value as a decimal, with the letters of ``env``. Raises :class:`MathDomainError` where there is none."""
    return compile_real(e)(env or {})


def _bad(what: str) -> MathDomainError:
    return MathDomainError(what)


def compile_real(e: Expr) -> Callable[[dict[str, float]], float]:
    """A quick function for the real value of ``e``, for graphs and numeric methods."""
    if e.kind == "n":
        v = as_float(e.args[0])
        return lambda env: v
    if e.kind == "c":
        if e.name == "i":
            raise MathDomainError("That is not a real number.")
        v = {"pi": math.pi, "e": math.e, "inf": math.inf}[e.name]
        return lambda env: v
    if e.kind == "s":
        name = e.name

        def look(env):
            if name not in env:
                raise MathDomainError(f"The value of {name} is not known.")
            return env[name]
        return look
    fs = [compile_real(a) for a in e.args]
    if e.kind == "+":
        def total(env):
            out = 0.0
            for f in fs:
                out += f(env)
            return out
        return total
    if e.kind == "*":
        def times(env):
            out = 1.0
            for f in fs:
                out *= f(env)
            return out
        return times
    if e.kind == "^":
        fb, fe = fs
        q = e.args[1].args[0] if e.args[1].kind == "n" else None

        def pw(env):
            b = fb(env)
            x = fe(env)
            if b == 0 and x < 0:
                raise MathDomainError("You can't divide by zero.")
            if b < 0 and x != math.floor(x):
                if q is None or q.denominator % 2 == 0:
                    raise MathDomainError("An even root of a negative number is not real.")
                v = _pow(-b, x)
                return -v if q.numerator % 2 else v
            return _pow(b, x)
        return pw
    name = e.name
    fa = fs[0]
    if name == "log":
        fb = fs[1]
        return lambda env: _real("ln", fa(env)) / _real("ln", fb(env))
    if name == "round" and len(fs) > 1:
        fp = fs[1]

        def rounded(env):
            s = 10.0 ** fp(env)
            v = fa(env) * s
            return (math.floor(v + 0.5) if v >= 0 else math.ceil(v - 0.5)) / s
        return rounded
    return lambda env: _real(name, fa(env))


def _pow(b: float, x: float) -> float:
    try:
        return b ** x
    except OverflowError:
        return math.inf if b > 0 or x % 2 == 0 else -math.inf


def _real(name: str, x: float) -> float:
    if x != x:
        raise MathDomainError("That is not a number.")
    if name == "ln":
        if x <= 0:
            raise MathDomainError("The logarithm of a number that isn't above zero is not defined.")
        return math.log(x)
    if name in ("asin", "acos"):
        if abs(x) > 1:
            raise MathDomainError(f"{name} needs a value from -1 to 1.")
        return math.asin(x) if name == "asin" else math.acos(x)
    if name in ("sin", "cos", "tan"):
        if abs(x) == math.inf:
            raise MathDomainError("That is not a number.")
        return {"sin": math.sin, "cos": math.cos, "tan": math.tan}[name](x)
    if name in ("sinh", "cosh"):
        if abs(x) > 700:
            return math.inf if x > 0 or name == "cosh" else -math.inf
        return math.sinh(x) if name == "sinh" else math.cosh(x)
    if name == "abs":
        return abs(x)
    if name == "sign":
        return float((x > 0) - (x < 0))
    if name in ("floor", "ceil", "round"):
        if abs(x) == math.inf:
            return x
        return float(math.floor(x) if name == "floor" else math.ceil(x) if name == "ceil" else math.floor(x + 0.5) if x >= 0 else math.ceil(x - 0.5))
    if name == "acosh":
        if x < 1:
            raise MathDomainError("acosh needs a value of 1 or more.")
        return math.acosh(x)
    if name == "atanh":
        if abs(x) >= 1:
            raise MathDomainError("atanh needs a value between -1 and 1.")
        return math.atanh(x)
    if name == "factorial":
        if x < 0 or x != math.floor(x) or x > 170:
            raise MathDomainError("Only whole numbers from 0 to 170 have a factorial as a decimal.")
        return float(math.factorial(int(x)))
    return {"atan": math.atan, "tanh": math.tanh, "asinh": math.asinh}[name](x)


def eval_complex(e: Expr, env: dict[str, float]) -> complex:
    """The value as a complex number, for expressions with ``i``."""
    if e.key == "#i":
        return 1j
    if e.kind in ("n", "c", "s"):
        return complex(evalf(e, env))
    vs = [eval_complex(a, env) for a in e.args]
    if e.kind == "+":
        return sum(vs, 0j)
    if e.kind == "*":
        out = 1 + 0j
        for v in vs:
            out *= v
        return out
    if e.kind == "^":
        b, x = vs
        if b == 0:
            if x.real <= 0:
                raise MathDomainError("You can't divide by zero.")
            return 0j
        if x.imag == 0 and x.real == math.floor(x.real) and abs(x.real) <= 64:
            out = 1 + 0j
            for _ in range(int(abs(x.real))):
                out *= b
            return 1 / out if x.real < 0 else out
        return cmath.exp(x * cmath.log(b))
    if e.name == "ln" and vs[0] != 0:
        return cmath.log(vs[0])
    if e.name in ("sin", "cos"):
        a, b = cmath.exp(1j * vs[0]), cmath.exp(-1j * vs[0])
        return (a - b) / 2j if e.name == "sin" else (a + b) / 2
    if e.name == "abs":
        return complex(abs(vs[0]))
    if vs[0].imag == 0:
        return complex(_real(e.name, vs[0].real))
    raise MathDomainError(f"{e.name} is only worked out for real numbers here.")


def decimal(x: float, digits: int = 10) -> str:
    """A decimal with at most ``digits`` figures, without zeros at the end: ``0.3333333333``, ``1.5e-7``."""
    if x != x:
        return "undefined"
    if abs(x) == math.inf:
        return "inf" if x > 0 else "-inf"
    if x == 0:
        return "0"
    # an exact half goes up, as in JavaScript
    head, _, tail = f"{Context(prec=digits, rounding=ROUND_HALF_UP).create_decimal_from_float(x):.{digits - 1}e}".partition("e")
    exp = int(tail)
    sign, figures = ("-", head[1:]) if head[0] == "-" else ("", head)
    figures = figures.replace(".", "").rstrip("0")
    if exp < -6 or exp >= 15:
        return f"{sign}{figures[0]}{'.' + figures[1:] if len(figures) > 1 else ''}e{exp}"
    if exp < 0:
        return f"{sign}0.{'0' * (-exp - 1)}{figures}"
    if len(figures) <= exp + 1:
        return sign + figures + "0" * (exp + 1 - len(figures))
    return f"{sign}{figures[:exp + 1]}.{figures[exp + 1:]}"


# --- the same value -----------------------------------------------------------

SAMPLES = (0.7310585786, 1.6487212707, -0.5772156649, 2.5029078751, -1.3247179572, 3.3598856662, 0.2614972128, -2.6854520010)


#: Functions that change their rule somewhere, or don't take every number.
BENDS = frozenset(("abs", "sign", "floor", "ceil", "round", "ln"))


def _bends(*parts: Expr) -> list[tuple[str, float]]:
    """Where a corner lies or a root begins, for parts with one letter: ``|x - 7|`` gives ("x", 7.0)."""
    out: list[tuple[str, float]] = []
    seen = False
    for e in (x for p in parts for x in walk(p)):
        if not (e.kind == "f" and e.name in BENDS or e.kind == "^" and e.args[1].kind == "n" and e.args[1].args[0].denominator > 1):
            continue
        seen, inside = True, e.args[0]
        names = sorted(letters(inside))
        if len(names) != 1:
            continue
        try:
            p, q, s = (evalf(inside, {names[0]: v}) for v in (0.0, 1.0, 3.0))
        except (MathDomainError, MathLimitError, OverflowError, ZeroDivisionError):
            continue
        if q != p and abs(p + 3 * (q - p) - s) <= 1e-9 * (abs(p) + abs(q)):
            place = (names[0], -p / (q - p))
            if place not in out:
                out.append(place)
    return [*out[:12], ("", 0.0)] if seen else []


def _samples(names: list[str], bends: list[tuple[str, float]]) -> Iterator[dict[str, float]]:
    """The points at which two expressions are compared: eight fixed ones, then both sides of every corner, and far outside."""
    for n in range(len(SAMPLES) if names else 1):
        yield {name: SAMPLES[(n + 3 * k) % len(SAMPLES)] for k, name in enumerate(names)}
    for n, (letter, place) in enumerate(bends if names else ()):
        for step in (0.3719, -0.3719, 2.9173, -2.9173) if letter else (41.3127, -41.3127, 977.3581, -977.3581):
            yield {name: place + step if name == letter else step * (k + 1) if not letter else SAMPLES[(n + 3 * k) % len(SAMPLES)] for k, name in enumerate(names)}


def _noise(a: Expr, b: Expr, env: dict[str, float], imaginary: bool) -> float:
    """How much rounding can leave over when large terms cancel, as in 1000000/3 - 999999/3 - 1/3."""
    value = eval_complex if imaginary else evalf
    return 1e-13 * max(abs(value(t, env)) for side in (a, b) for t in (side.args if side.kind == "+" else (side,)))


def same_value(a: Expr, b: Expr) -> bool:
    """Whether two expressions are equal for every value of their letters.

    Fractions are compared exactly. The rest is multiplied out first, and what still looks different is
    compared at eight points, and near every corner, such as the one of ``|x - 7|``.
    """
    if a.key == b.key:
        return True
    try:
        d = expand(sub(a, b))
        if d.kind == "n":
            return d.args[0] == 0
    except MathLimitError:
        d = None
    if has(a, "#inf") or has(b, "#inf"):
        return False
    names = sorted({*letters(a), *letters(b)})
    imaginary = has(a, "#i") or has(b, "#i")
    good = 0
    for env in _samples(names, [] if imaginary else _bends(a, b)):
        try:
            if imaginary:
                x, y = eval_complex(a, env), eval_complex(b, env)
            else:
                x, y = evalf(a, env), evalf(b, env)
        except (MathDomainError, MathLimitError, OverflowError, ZeroDivisionError):
            continue
        size = max(abs(x), abs(y))
        if size != size or size == math.inf:
            continue
        if abs(x - y) > 1e-10 * max(size, 1e-3) and abs(x - y) > _noise(a, b, env, imaginary):
            return False
        good += 1
    return good >= (3 if names else 1)


def is_zero(e: Expr) -> bool:
    return e.key == "0" or (e.kind != "n" and same_value(e, ZERO))


# --- trees and values ---------------------------------------------------------

def from_tree(t) -> Expr:
    """The value of a tree from :func:`parse`."""
    kind = t[0]
    if kind == "value":  # already worked out
        return t[1]
    if kind == "num":
        return num(Q(t[1]))
    if kind == "mixed":
        if int(t[3]) == 0:
            raise MathDomainError("You can't divide by zero.")
        return num(int(t[1]) + Q(int(t[2]), int(t[3])))
    if kind == "sym":
        return sym(t[1])
    if kind == "const":
        return {"pi": PI, "e": E, "i": I, "inf": INF}[t[1]]
    if kind == "add":
        return add(*(from_tree(x) for x in t[1:]))
    if kind == "neg":
        return neg(from_tree(t[1]))
    if kind == "mul":
        return mul(*(from_tree(x) for x in t[1:]))
    if kind == "div":
        return div(from_tree(t[1]), from_tree(t[2]))
    if kind == "pow":
        return power(from_tree(t[1]), from_tree(t[2]))
    if kind == "pct":
        return mul(num(1, 100), from_tree(t[1]))
    if kind == "deg":
        return mul(num(1, 180), PI, from_tree(t[1]))
    if kind == "call" and t[1] in FUNCTIONS:
        return fn(t[1], *(from_tree(x) for x in t[2:]))
    if kind == "call" and t[1] == "mod":
        a, b = (from_tree(x) for x in t[2:])
        if a.kind != "n" or b.kind != "n":
            raise MathSyntaxError("mod works on numbers only.")
        if b.args[0] == 0:
            raise MathDomainError("You can't divide by zero.")
        return num(a.args[0] % b.args[0])
    what = {"rel": "An equation", "group": "A list", "seq": "A list", "word": "A word", "pm": "±"}.get(kind, "That")
    raise MathSyntaxError(f"{what} can't be used as a number here.")


def expr(text: str) -> Expr:
    """The value of what someone typed: ``expr("2x + 3x")`` is ``5x``."""
    return from_tree(parse(text))


def _degree(e: Expr) -> Fraction:
    if e.kind == "s":
        return Q(1)
    if e.kind == "^" and e.args[1].kind == "n" and letters(e.args[0]):
        return _degree(e.args[0]) * e.args[1].args[0] if e.args[0].kind == "s" else Q(1, 2)
    if e.kind == "*":
        return sum((_degree(a) for a in e.args), Q(0))
    if e.kind in ("f", "^", "+") and letters(e):
        return Q(1, 2)
    return Q(0) if not has(e, "#i") else Q(-1)


def _order(t: Expr) -> str:
    """Puts ``a^2``, ``a*b`` and ``b^2`` in that order."""
    rest = split_coef(t)[1]
    out = ""
    for f in rest.args if rest.kind == "*" else (rest,):
        if f.kind == "^" and f.args[0].kind == "s" and is_int(f.args[1]) and 0 < f.args[1].args[0] <= 30:
            out += (f.args[0].name + " ") * f.args[1].args[0].numerator
        else:
            out += (f.name if f.kind == "s" else f.key) + " "
    return out


def _num_tree(q: Fraction):
    top = ("num", str(abs(q.numerator)))
    t = top if q.denominator == 1 else ("div", top, ("num", str(q.denominator)))
    return ("neg", t) if q < 0 else t


def _pow_tree(b: Expr, q: Fraction):
    """``b^q`` for q above zero, with roots written as roots."""
    base = tree_of(b)
    if q == 1:
        return base
    if q.denominator == 1:
        return ("pow", base, ("num", str(q)))
    if b.kind == "+" and q.numerator > 1:
        return ("pow", base, _num_tree(q))
    inner = base if q.numerator == 1 else tree_of(power(b, num(q.numerator))) if b.kind == "n" else ("pow", base, ("num", str(q.numerator)))
    if q.denominator == 2:
        return ("call", "sqrt", inner)
    if q.denominator == 3:
        return ("call", "cbrt", inner)
    return ("pow", base, _num_tree(q))


def terms_of(e: Expr) -> list[Expr]:
    """The terms of a sum in the order people write them, or ``[e]``."""
    if e.kind != "+":
        return [e]
    plain = not letters(e)
    return sorted(e.args, key=lambda t: (not (plain and t.kind == "n"), -_degree(t), _order(t)))


def tree_of(e: Expr):
    """``e`` as a tree, in the order people write it: ``x^2 - 3x + 2``, ``(x + 1)/(x - 2)``."""
    if e.kind == "n":
        return _num_tree(e.args[0])
    if e.kind == "s":
        return ("sym", e.name)
    if e.kind == "c":
        return ("const", e.name)
    if e.kind == "+":
        plain = not letters(e)
        out = [tree_of(t) for t in terms_of(e)]
        if out[0][0] == "neg" and any(t[0] != "neg" for t in out) and plain and not has(e, "#i"):
            first = next(i for i, t in enumerate(out) if t[0] != "neg")
            out.insert(0, out.pop(first))
        if len(out) == 2 and out[0][0] == "neg" and out[1][0] != "neg" and not has(e, "#i"):
            out.reverse()  # 3 - x rather than -x + 3
        return ("add", *out)
    if e.kind == "f":
        if e.name == "log" and e.args[1].key == "10":
            return ("call", "log", tree_of(e.args[0]))
        return ("call", e.name, *(tree_of(a) for a in e.args))
    coef, rest = split_coef(e)
    above, below = [], []
    roots: dict[tuple, list] = {}
    for f in rest.args if rest.kind == "*" else (rest,):
        base, exp = f.args if f.kind == "^" else (f, ONE)
        c = split_coef(exp)[0]
        if exp.kind != "+" and c < 0:
            pile, q, up = below, None if exp.kind != "n" else -c, neg(exp)
        else:
            pile, q, up = above, None if exp.kind != "n" else c, exp
        if q is not None and base.kind == "n" and q.denominator > 1:
            roots.setdefault((pile is below, q.denominator), []).append((base.args[0] ** q.numerator, q))
        elif q is not None:
            if q.denominator in (2, 3) and q > 1 and base.kind not in ("n", "+"):  # x*sqrt(x) rather than sqrt(x^3)
                whole = q.numerator // q.denominator
                pile.append((base.kind != "c", base.kind != "s", len(base.key), base.key, _pow_tree(base, Q(whole))))
                q -= whole
            pile.append((base.kind not in ("c", "n"), base.kind != "s", len(base.key), base.key, _pow_tree(base, q)))
        else:
            pile.append((True, True, len(base.key), base.key, ("pow", tree_of(base), tree_of(up))))
    tops = [x[4] for x in sorted(above, key=lambda x: x[:4])]
    lows = [x[4] for x in sorted(below, key=lambda x: x[:4])]
    for (under, d), found in sorted(roots.items(), reverse=True):
        value = Q(1)
        for v, _ in found:
            value *= v
        t = _pow_tree(num(value), Q(1, d))
        (lows if under else tops).insert(0, t)
    if roots and ("const", "i") in tops:  # i*sqrt(3), so that the i doesn't seem to be under the root
        tops.remove(("const", "i"))
        tops.insert(0, ("const", "i"))
    if abs(coef.numerator) != 1 or not tops:
        tops.insert(0, ("num", str(abs(coef.numerator))))
    if coef.denominator != 1:
        lows.insert(0, ("num", str(coef.denominator)))
    t = tops[0] if len(tops) == 1 else ("mul", *tops)
    if lows:
        t = ("div", t, lows[0] if len(lows) == 1 else ("mul", *lows))
    return ("neg", t) if coef < 0 else t
