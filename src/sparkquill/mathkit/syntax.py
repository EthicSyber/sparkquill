"""Reading and writing math the way people type it: ``2x + 3``, ``sqrt(2)/2``, ``1 1/2``, ``x = 3 or x = -1``.

Mirrors ``web/assets/js/core/math/syntax.js``; ``tests/fixtures/math.json`` is checked by both test suites.

:func:`parse` gives a *tree*: nested tuples that keep what was typed, in the order it was typed. Nothing is worked
out here, so ``2/4`` stays ``2/4``; :mod:`sparkquill.mathkit.expr` turns a tree into a value. :func:`to_text` and
:func:`to_tex` write a tree back.

Nodes::

    ("num", "0.5")  ("mixed", "1", "1", "2")  ("sym", "x")  ("const", "pi")
    ("add", a, b, ...)  ("neg", a)  ("mul", a, b, ...)  ("div", a, b)  ("pow", a, b)  ("pm", a, b)
    ("call", name, a, ...)  ("pct", a)  ("deg", a)
    ("rel", ops, a, b, ...)  ("not", a)  ("and", a, ...)  ("or", a, ...)  ("imp", a, b)  ("iff", a, b)
    ("group", open, close, a, ...)  ("seq", a, ...)  ("word", "no solution")

A derivative is a letter with its mark: ``("sym", "y'")``. In a line with ``y'``, the start ``y(0) = 3`` has ``("call", "y", a)`` on its left.
"""
from __future__ import annotations

import re
from typing import Iterable

from ..errors import MathLimitError, MathSyntaxError

MAX_MATH = 1000
MAX_DEPTH = 60

#: Functions with a value, in the names people use for them.
FUNCTIONS = ("sqrt", "cbrt", "root", "abs", "exp", "ln", "log", "sin", "cos", "tan", "sec", "csc", "cot",
             "asin", "acos", "atan", "sinh", "cosh", "tanh", "asinh", "acosh", "atanh",
             "floor", "ceil", "round", "sign", "factorial")
ALIASES = {"arcsin": "asin", "arccos": "acos", "arctan": "atan", "cosec": "csc", "sgn": "sign", "lg": "log", "ceiling": "ceil"}
INVERSE = {"sin": "asin", "cos": "acos", "tan": "atan", "sinh": "asinh", "cosh": "acosh", "tanh": "atanh"}
CONSTANTS = {"pi": "pi", "e": "e", "i": "i", "inf": "inf", "infinity": "inf"}
GREEK = ("alpha", "beta", "gamma", "delta", "epsilon", "theta", "lambda", "mu", "rho", "sigma", "tau", "phi", "omega")
#: Answers in words, and what they mean.
WORDS = {
    "no solution": "no solution", "no solutions": "no solution", "none": "no solution", "no real solution": "no solution",
    "no real solutions": "no solution", "empty set": "no solution", "{}": "no solution", "∅": "no solution",
    "all real numbers": "all real numbers", "all reals": "all real numbers", "all numbers": "all real numbers",
    "every number": "all real numbers", "any number": "all real numbers", "infinitely many": "all real numbers",
    "infinitely many solutions": "all real numbers", "infinite solutions": "all real numbers", "ℝ": "all real numbers",
    "undefined": "undefined", "not defined": "undefined", "does not exist": "undefined", "dne": "undefined",
    "true": "true", "false": "false",
}
_SWAP = (("\u2212", "-"), ("\u2013", "-"), ("\u00d7", "*"), ("\u00b7", "*"), ("\u22c5", "*"), ("\u00f7", "/"), ("\u2264", "<="),
         ("\u2265", ">="), ("\u2260", "!="), ("=<", "<="), ("=>", ">="), ("==", "="), ("**", "^"), ("+/-", "\u00b1"), ("+-", "\u00b1"),
         ("\u03c0", " pi "), ("\u221e", " inf "), ("\u221a", " sqrt "), ("\u03b8", " theta "), ("\u00bd", " 1/2"), ("\u00bc", " 1/4"),
         ("\u00be", " 3/4"), ("\u2227", " and "), ("\u2228", " or "), ("\u00ac", " not "), ("\u2192", "->"), ("\u2194", "<->"),
         ("\u00a0", " "), ("\u2061", ""), ("\u2019", "'"), ("\u2032", "'"), ("\u2033", "''"))
_SUPER = {"\u2070": "0", "\u00b9": "1", "\u00b2": "2", "\u00b3": "3", "\u2074": "4", "\u2075": "5", "\u2076": "6", "\u2077": "7",
          "\u2078": "8", "\u2079": "9", "\u207b": "-"}
_SUPER_RUN = re.compile("[" + "".join(_SUPER) + "]+")
_TIMES_TEN = re.compile(r"(?<=[0-9]) ?x ?10 ?\^")  # 4.2x10^-4
_DEGREES = re.compile(r"(?<=[0-9)]) ?deg(?:rees?)?(?![A-Za-z_]| ?\()")  # 30 deg
_THOUSANDS = re.compile(r"(?<![0-9.,])[0-9]{1,3}(?:,[0-9]{3})+(?![0-9]|,[0-9])")
_TOKEN = re.compile(r"[ \t\r\n]*(?:([0-9]+(?:\.[0-9]+)?|\.[0-9]+)|([A-Za-z]+)((?:_[A-Za-z0-9]+)?)|(<->|->|<=|>=|!=|'+|[-+*/^=<>(),;\[\]{}|!%\u00b0\u00b1]))")
_RATE = re.compile(r"(?<![A-Za-z])d([A-Za-z]) ?/ ?d([a-z])(?![A-Za-z])")   # dy/dx
_RATE_2 = re.compile(r"(?<![A-Za-z])d\^\(?2\)? ?([A-Za-z]) ?/ ?d ?([a-z]) ?\^(?:\(2\)|2)")
_PRIMED = re.compile(r"([A-Za-z])'")
_LOG_BASE = re.compile(r"([0-9]+)(?= *\()")
_RELS = ("=", "<", ">", "<=", ">=", "!=")
#: ``f(x) = ``, ``g(t) = ``: the names a function can have in a line of math.
DEFINES = re.compile(r"^ *([fghFGH]) *\( *([a-z]) *\) *=(?!=)(.+)$", re.S)
BACK = re.compile(r"(?<![A-Za-z])([fghFGH]) ?(?:\^ ?\(? ?-1 ?\)?|\u207b\u00b9)(?= ?\()")
SLOPE = re.compile(r"(?<![A-Za-z])([fghFGH]) ?('{1,3})(?= ?\()")   # f'(3)
_FUNCTION_NAME = re.compile(r"^[fghFGH](?:inverse|(?:prime){1,3})?$")
_CLOSE = {"(": ")]", "[": "])", "{": "}"}


def _in_list(text: str, start: int, end: int, lists: Iterable[str]) -> bool:
    """Whether the commas of ``text[start:end]`` divide a list, as in ``gcd(12,180)`` and ``[5,125,250]``, and not the thousands of a number.
    ``lists`` are the functions that take more than one value. A group such as 000, or a space after another comma, means thousands."""
    if ",0" in text[start:end]:
        return False
    depth, at = 0, start - 1
    while at >= 0 and (depth or text[at] not in "([{"):
        depth += (text[at] in ")]}") - (text[at] in "([{")
        at -= 1
    if at < 0:
        return False
    depth, stop = 0, end
    while stop < len(text) and (depth or text[stop] not in ")]}"):
        depth += (text[stop] in "([{") - (text[stop] in ")]}")
        stop += 1
    if ", " in text[at:stop]:
        return False
    if text[at] != "(":
        return True
    word = re.search(r"[A-Za-z0-9_]*$", text[:at]).group(0)
    return word in lists if word else (at + 1, stop) == (start, end) and text[at - 1:at] in ("(", ",", "[")


def plain_input(text: str, thousands: bool = True, lists: Iterable[str] = ()) -> str:
    """``text`` with the signs of a keyboard: ``×`` becomes ``*``, ``x²`` becomes ``x^(2)``, ``1,000`` becomes ``1000``,
    ``30 deg`` becomes ``30°``, ``dy/dx`` becomes ``y'``, and in ``4.2x10^3`` the x is a times sign."""
    out = text
    for a, b in _SWAP:
        out = out.replace(a, b)
    out = _SUPER_RUN.sub(lambda m: "^(" + "".join(_SUPER[c] for c in m.group(0)) + ")", out)
    out = _TIMES_TEN.sub("*10^", out)
    out = _RATE_2.sub(lambda m: m.group(1) + "''" if (m.group(1) == "y") == (m.group(2) == "x") else m.group(0), out)
    out = _RATE.sub(lambda m: m.group(1) + "'" if (m.group(1) == "y") == (m.group(2) == "x") else m.group(0), out)
    out = _DEGREES.sub("\u00b0", out)
    if thousands:
        whole = out
        out = _THOUSANDS.sub(lambda m: m.group(0) if _in_list(whole, m.start(), m.end(), lists) else m.group(0).replace(",", ""), whole)
    return re.sub(r"[ \t\r\n]+", " ", out).strip(" ")


class _Parser:
    def __init__(self, text: str, names: frozenset[str]):
        self.names = names
        self.toks: list[tuple[str, str, int, bool]] = []  # kind, text, position, space before
        self.at = 0
        self.depth = 0
        self.bars = 0
        self.text = text
        self.unknown = frozenset(_PRIMED.findall(text))   # y in y' = 2y
        self._read()

    # --- tokens

    def _read(self) -> None:
        pos = 0
        text = self.text
        while pos < len(text):
            m = _TOKEN.match(text, pos)
            if not m:
                if not text[pos:].strip(" "):
                    break
                bad = text[pos:].strip(" ")[0]
                raise MathSyntaxError(f'"{bad}" can\'t be read as math.', details={"position": pos})
            space = m.group(0)[0] == " "
            if m.group(2) and not m.group(3) and m.group(2).lower() in ("log", "lg") and m.group(2) not in self.names:
                base = _LOG_BASE.match(text, m.end())
                if base:  # log2(8)
                    self.toks += [("fn", "log", pos, space), ("base", base.group(1), pos, False)]
                    pos = base.end()
                    continue
            if m.group(1):
                self.toks.append(("num", m.group(1), pos, space))
            elif m.group(2):
                self._word(m.group(2), m.group(3), pos, space)
            elif m.group(4)[0] == "'":
                last = self.toks[-1] if self.toks else ("", "", 0, False)
                if last[0] != "sym" or len(last[1]) != 1 or space:
                    raise MathSyntaxError('"\'" can\'t be read as math.', details={"position": pos})
                self.toks[-1] = ("sym", last[1] + m.group(4), last[2], last[3])
            else:
                self.toks.append(("op", m.group(4), pos, space))
            pos = m.end()

    def _name(self, word: str, called: bool = False) -> tuple[str, str] | None:
        if word in self.names and (called or len(word) != 2):   # qr and lu are tools in front of a bracket, and letters elsewhere
            return ("fn", word)
        low = word.lower()
        low = ALIASES.get(low, low)
        if low in FUNCTIONS:
            return ("fn", low)
        if word in CONSTANTS or (len(word) > 1 and low in CONSTANTS):
            return ("const", CONSTANTS[low])
        if low in ("and", "or", "not", "mod"):
            return ("op", low)
        if word in GREEK:
            return ("sym", word)
        return None

    def _word(self, word: str, sub: str, pos: int, space: bool) -> None:
        if not sub and word.lower() in ("true", "false"):
            self.toks.append(("word", word.lower(), pos, space))
            return
        after = self.text[pos:].lstrip(" ")[len(word) + len(sub):].lstrip(" ")
        called = after[:1] == "("
        whole = self._name(word, called) if not sub else None
        if whole:
            self.toks.append((*whole, pos, space))
            return
        root = 4 < len(word) < 7 and word[-4:] in ("sqrt", "cbrt")   # isqrt(3) is i*sqrt(3)
        if self.names and len(word) > 2 and not root and called and not sub and not any(self._name(word[:n]) for n in range(len(word), 1, -1)):
            raise MathSyntaxError(f'There is no function called "{word}".', details={"position": pos},
                                  hint="Look it up in the list of tools, or put * between letters that are multiplied.")
        i = 0
        while i < len(word):
            for n in range(len(word) - i, 0, -1):
                if n == 1 or (i or n < len(word) or sub) and self._name(word[i:i + n]) and self._name(word[i:i + n])[0] != "op":
                    break
            part = word[i:i + n]
            i += n
            last = i >= len(word)
            found = self._name(part) if not (last and sub) else None
            if last and not found and self._name(part) == ("fn", "log"):  # log_2(8)
                self.toks += [("fn", "log", pos, space and i == n), ("base", sub[1:], pos, False)]
                continue
            self.toks.append((*(found or ("sym", part + (sub if last else ""))), pos, space and i == n))

    def peek(self) -> tuple[str, str, int, bool]:
        return self.toks[self.at] if self.at < len(self.toks) else ("end", "", len(self.text), False)

    def is_op(self, *ops: str) -> bool:
        t = self.peek()
        return t[0] == "op" and t[1] in ops

    def take(self) -> tuple[str, str, int, bool]:
        t = self.peek()
        self.at += 1
        return t

    def fail(self, message: str, hint: str = "") -> MathSyntaxError:
        return MathSyntaxError(message, hint=hint or None, details={"position": self.peek()[2]})

    # --- grammar, loosest first

    def top(self):
        items = [self.logic()]
        while self.is_op(",", ";"):
            self.take()
            items.append(self.logic())
        if self.peek()[0] != "end":
            t = self.peek()[1]
            if t in (")", "]", "}"):
                raise self.fail(f'There is a "{t}" with nothing to close.')
            raise self.fail(f'"{t}" is not expected there.')
        return items[0] if len(items) == 1 else ("seq", *items)

    def logic(self):
        self.depth += 1
        if self.depth > MAX_DEPTH:
            raise MathLimitError("There are too many brackets inside each other.")
        left = self.any_of()
        if self.is_op("->", "<->"):
            op = self.take()[1]
            left = ("imp" if op == "->" else "iff", left, self.logic())
        self.depth -= 1
        return left

    def any_of(self):
        items = [self.all_of()]
        while self.is_op("or"):
            self.take()
            items.append(self.all_of())
        return items[0] if len(items) == 1 else ("or", *items)

    def all_of(self):
        items = [self.negated()]
        while self.is_op("and"):
            self.take()
            items.append(self.negated())
        return items[0] if len(items) == 1 else ("and", *items)

    def negated(self):
        if self.is_op("not"):
            self.take()
            self.depth += 1
            if self.depth > MAX_DEPTH:
                raise MathLimitError("There are too many brackets inside each other.")
            out = ("not", self.negated())
            self.depth -= 1
            return out
        return self.relation()

    def _value_at(self):
        """``y(0)`` in ``y(0) = 3``, when y is what an equation with y' looks for."""
        t = self.peek()
        if t[0] != "sym" or t[1].rstrip("'") not in self.unknown or self.toks[self.at + 1:self.at + 2] == [] or self.toks[self.at + 1][1] != "(":
            return None
        end, depth = self.at + 2, 1
        while end < len(self.toks) and depth:
            kind, text = self.toks[end][:2]
            if kind == "sym" and text.rstrip("'") in self.unknown:
                return None
            depth += (text == "(") - (text == ")")
            end += 1
        if depth or self.toks[end:end + 1] == [] or self.toks[end][1] != "=":
            return None
        self.take()
        return ("call", t[1], *self.group()[2])

    def relation(self):
        items = [self._value_at() or self.sum()]
        ops = []
        while self.is_op(*_RELS):
            ops.append(self.take()[1])
            items.append(self.sum())
        return ("rel", " ".join(ops), *items) if ops else items[0]

    def sum(self):
        if self.is_op("\u00b1"):
            self.take()
            left = ("pm", ("num", "0"), self.product())
        else:
            left = self.product()
        terms = [left]
        while self.is_op("+", "-", "\u00b1"):
            op = self.take()[1]
            right = self.product()
            if op == "\u00b1":
                terms = [("pm", terms[0] if len(terms) == 1 else ("add", *terms), right)]
            else:
                terms.append(("neg", right) if op == "-" else right)
        return terms[0] if len(terms) == 1 else ("add", *terms)

    def starts_atom(self) -> bool:
        kind, text, _, _ = self.peek()
        if kind == "op":
            return text in ("(", "[", "{") or (text == "|" and not self.bars)
        return kind in ("sym", "const", "fn", "num")

    def product(self):
        if self.is_op("-"):  # -3x is -(3x), not (-3)x
            self.take()
            self.depth += 1
            if self.depth > MAX_DEPTH:
                raise MathLimitError("There are too many signs in a row.")
            inner = self.product()
            self.depth -= 1
            return ("neg", inner)
        left = self.unary()
        factors = [left]

        def joined():
            return factors[0] if len(factors) == 1 else ("mul", *factors)

        while True:
            if self.is_op("*"):
                self.take()
                factors.append(self.unary())
            elif self.is_op("/"):
                self.take()
                factors = [("div", joined(), self.unary())]
            elif self.is_op("mod"):
                self.take()
                factors = [("call", "mod", joined(), self.unary())]
            elif self.starts_atom():
                kind, text, _, _ = self.peek()
                if kind == "num" and self.toks[self.at - 1][0] in ("num", "sym", "const"):
                    before = self.toks[self.at - 1][1]
                    raise self.fail(f'"{before}{text}" can\'t be read.', f"Write {before}^{text} for a power, or put a sign between them.")
                factors.append(self.power())
            else:
                return joined()

    def unary(self):
        if self.is_op("-", "+"):
            sign = self.take()[1]
            self.depth += 1
            if self.depth > MAX_DEPTH:
                raise MathLimitError("There are too many signs in a row.")
            inner = self.unary()
            self.depth -= 1
            return ("neg", inner) if sign == "-" else inner
        return self.power()

    def power(self):
        base = self.postfix()
        if self.is_op("^"):
            self.take()
            return ("pow", base, self.unary())
        return base

    def postfix(self):
        out = self.atom()
        while True:
            if self.is_op("!"):
                self.take()
                out = ("call", "factorial", out)
            elif self.is_op("\u00b0"):
                self.take()
                out = ("deg", out)
            elif self.is_op("%"):
                self.take()
                out = ("pct", out)
            else:
                return out

    def group(self):
        opened = self.take()[1]
        items = []
        bars, self.bars = self.bars, 0
        if not (self.peek()[0] == "op" and self.peek()[1] in _CLOSE[opened]):
            items.append(self.logic())
            while self.is_op(",", ";"):
                self.take()
                items.append(self.logic())
        t = self.peek()
        if t[0] != "op" or t[1] not in _CLOSE[opened]:
            if t[0] == "end":
                raise self.fail(f'A "{opened}" is never closed.')
            raise self.fail(f'"{t[1]}" is not expected there.')
        self.take()
        self.bars = bars
        return opened, t[1], items

    def argument(self, one: bool):
        """What a function without brackets applies to: ``sin 2x`` is sin(2x), but ``sqrt 2x`` is sqrt(2) times x."""
        if self.is_op("-"):
            self.take()
            return ("neg", self.argument(one))
        if not self.starts_atom():
            raise self.fail("A function needs something in brackets.", "Write it like sin(x) or sqrt(2).")
        parts = [self.postfix() if one else self.power()]
        while not one and self.starts_atom() and self.peek()[0] in ("sym", "const"):
            parts.append(self.power())
        return parts[0] if len(parts) == 1 else ("mul", *parts)

    def atom(self):
        kind, text, pos, _ = self.peek()
        if kind == "num":
            self.take()
            nxt = self.toks[self.at:self.at + 3]
            if (len(nxt) == 3 and "." not in text and nxt[0][0] == "num" and nxt[0][3] and "." not in nxt[0][1]
                    and nxt[1][1] == "/" and nxt[2][0] == "num" and "." not in nxt[2][1]):
                self.at += 3
                return ("mixed", text, nxt[0][1], nxt[2][1])
            return ("num", text)
        if kind in ("sym", "const", "word"):
            self.take()
            return (kind, text)
        if kind == "fn":
            return self.function()
        if kind == "op" and text == "|":
            self.take()
            self.bars += 1
            inner = self.sum()
            self.bars -= 1
            if not self.is_op("|"):
                raise self.fail('A "|" is never closed.')
            self.take()
            return ("call", "abs", inner)
        if kind == "op" and text in _CLOSE:
            opened, closed, items = self.group()
            if opened == "(" and closed == ")" and len(items) == 1:
                return items[0]
            if not items and opened == "(":
                raise self.fail("There is nothing between the brackets.")
            return ("group", opened, closed, *items)
        if kind == "end":
            raise self.fail("Something is missing at the end.")
        raise self.fail(f'Something is missing before "{text}".')

    def function(self):
        name = self.take()[1]
        power = None
        if self.is_op("^") and name in FUNCTIONS:
            self.take()
            power = self.unary_power()
        base = None
        if self.peek()[0] == "base":
            text = self.take()[1]
            base = ("num", text) if text.isdigit() else ("const", "e") if text == "e" else ("sym", text)
            if len(text) > 1 and not text.isdigit():
                raise self.fail("This base can't be read.", "Write log(8, 2) for the base-2 logarithm of 8.")
        if self.is_op("("):
            _, closed, args = self.group()
            if closed != ")":
                raise self.fail(f"The brackets of {name} don't match.")
        elif name in self.names:
            raise self.fail(f"{name} needs brackets.", f"Write {name}(...).")
        else:
            args = [self.argument(name in ("sqrt", "cbrt"))]
        if base:
            if len(args) != 1:
                raise self.fail("This logarithm has two bases.", "Write log_2(8) or log(8, 2).")
            args = [*args, base]
        if name in FUNCTIONS and name not in self.names:
            most = 2 if name in ("log", "root", "round") else 1
            if not (2 if name == "root" else 1) <= len(args) <= most:
                raise self.fail(f"{name} takes {'2 values' if name == 'root' else 'one value' if most == 1 else '1 or 2 values'}.")
        out = ("call", name, *args)
        if power is None:
            return out
        if power == ("neg", ("num", "1")) and name in INVERSE:
            return ("call", INVERSE[name], *args)
        return ("pow", out, power)

    def unary_power(self):
        if self.is_op("-"):
            self.take()
            return ("neg", self.atom())
        return self.atom()


def parse(text: str, names: Iterable[str] = (), *, thousands: bool = True, lists: Iterable[str] = ()):
    """The tree of ``text``. ``names`` are more function names to know, and ``lists`` those that take more than one value. Raises :class:`MathSyntaxError` with a hint."""
    if not isinstance(text, str):
        raise MathSyntaxError("Math has to be text.")
    if len(text) > MAX_MATH:
        raise MathLimitError(f"That is too long to read as math (at most {MAX_MATH} characters).")
    clean = plain_input(text, thousands, lists)
    if clean.endswith(".") and not clean.endswith(".."):
        clean = clean[:-1].rstrip(" ")
    if not clean:
        raise MathSyntaxError("There is nothing to read.", hint="Type a number or an expression, such as 2x + 3.")
    word = WORDS.get(clean.lower())
    if word:
        return ("word", word)
    return _Parser(clean, frozenset(names)).top()


# --- writing a tree -----------------------------------------------------------

_LEVEL = {"seq": 0, "imp": 1, "iff": 1, "or": 2, "and": 3, "not": 4, "rel": 5, "add": 6, "pm": 6, "neg": 7, "mul": 8, "div": 8, "pct": 10,
          "deg": 10, "pow": 9, "mixed": 8}


def level(t) -> int:
    return _LEVEL.get(t[0], 11)


def _wrap(t, least: int) -> str:
    s = to_text(t)
    return f"({s})" if level(t) < least else s


def _mark(name: str, back: str) -> str:
    """What stands after the letter of a function: a mark for each derivative, or the sign of the inverse."""
    return back if name.endswith("inverse") else "'" * name.count("prime")


def to_text(t) -> str:
    """The tree as plain text that :func:`parse` reads back to the same thing."""
    kind = t[0]
    if kind in ("num", "sym", "const", "word"):
        return t[1]
    if kind == "mixed":
        return f"{t[1]} {t[2]}/{t[3]}"
    if kind == "add":
        out = _wrap(t[1], 7)
        for x in t[2:]:
            out += f" - {_wrap(x[1], 8)}" if x[0] == "neg" else f" + {_wrap(x, 7)}"
        return out
    if kind == "pm":
        return (f"{to_text(t[1])} \u00b1 " if t[1] != ("num", "0") else "\u00b1") + _wrap(t[2], 8)
    if kind == "neg":
        return "-" + _wrap(t[1], 8)
    if kind == "mul":
        out = _wrap(t[1], 8 if t[1][0] != "div" else 9)
        for i in range(2, len(t)):
            s = _wrap(t[i], 9)
            tight = t[i - 1][0] == "num" and not s[0].isdigit() and s[0] != "." or (out[-1] == ")" and s[0] == "(")
            out += s if tight else "*" + s
        return out
    if kind == "div":
        return f"{_wrap(t[1], 8)}/{_wrap(t[2], 9)}"
    if kind == "pow":
        return f"{_wrap(t[1], 10)}^{_wrap(t[2], 10)}"
    if kind == "pct":
        return (to_text(t[1]) if t[1][0] == "mixed" else _wrap(t[1], 10)) + "%"
    if kind == "deg":
        return _wrap(t[1], 10) + "\u00b0"
    if kind == "call":
        if t[1] == "factorial":
            return _wrap(t[2], 11) + "!"
        if _FUNCTION_NAME.match(t[1]):
            return f"{t[1][0]}{_mark(t[1], '^-1')}({', '.join(to_text(x) for x in t[2:])})"
        return f"{t[1]}({', '.join(to_text(x) for x in t[2:])})"
    if kind == "rel":
        ops = t[1].split(" ")
        out = _wrap(t[2], 6)
        for op, x in zip(ops, t[3:]):
            out += f" {op} {_wrap(x, 6)}"
        return out
    if kind == "not":
        return "not " + _wrap(t[1], 4)
    if kind in ("and", "or"):
        return f" {kind} ".join(_wrap(x, _LEVEL[kind] + 1) for x in t[1:])
    if kind in ("imp", "iff"):
        return f"{_wrap(t[1], 2)} {'->' if kind == 'imp' else '<->'} {_wrap(t[2], 2)}"
    if kind == "group":
        return t[1] + ", ".join(to_text(x) for x in t[3:]) + t[2]
    if kind == "seq":
        return ", ".join(to_text(x) for x in t[1:])
    raise MathSyntaxError(f'A "{kind}" can\'t be written as math.')


_TEX_REL = {"=": "=", "<": "<", ">": ">", "<=": r"\le", ">=": r"\ge", "!=": r"\ne", "≈": r"\approx"}
_TEX_FN = ("sin", "cos", "tan", "sec", "csc", "cot", "ln", "log", "exp", "sinh", "cosh", "tanh")


def _tex_wrap(t, least: int) -> str:
    s = to_tex(t)
    return rf"\left({s}\right)" if level(t) < least else s


def _tex_name(name: str) -> str:
    base, _, sub = name.partition("_")
    out = "\\" + base if base in GREEK else base
    return f"{out}_{{{sub}}}" if sub else out


def _names(t) -> set[str]:
    return {t[1]} if t[0] == "sym" else {n for a in t if isinstance(a, tuple) for n in _names(a)}


def _tex_integral(args: tuple) -> str:
    """The integral sign, if it is clear which letter runs."""
    ends = args[-2:] if len(args) > 2 else ()
    names = _names(args[0])
    if len(args) in (2, 4):
        name = args[1][1] if args[1][0] == "sym" else ""
    else:
        name = "x" if "x" in names or not names else names.pop() if len(names) == 1 else ""
    if not name or len(args) > 4:
        return ""
    limits = rf"_{{{to_tex(ends[0])}}}^{{{to_tex(ends[1])}}}" if ends else ""
    return rf"\int{limits} {_tex_wrap(args[0], 8)} \, d{_tex_name(name)}"


def _tex_sum(name: str, args: tuple) -> str:
    """The sign for a sum or a product, with where it starts and ends."""
    if len(args) != 4 or args[1][0] != "sym":
        return ""
    sign = r"\sum" if name == "sum" else r"\prod"
    return rf"{sign}_{{{_tex_name(args[1][1])} = {to_tex(args[2])}}}^{{{to_tex(args[3])}}} {_tex_wrap(args[0], 8)}"


def to_tex(t) -> str:
    """The tree in LaTeX, in the part of it that :mod:`sparkquill.mathkit.tex` shows."""
    kind = t[0]
    if kind == "num":
        return t[1]
    if kind == "word":
        said = re.sub(r"[{}]", r"\\\g<0>", t[1])
        return rf"\text{{{said}}}"
    if kind == "sym":
        return _tex_name(t[1])
    if kind == "const":
        return {"pi": r"\pi", "inf": r"\infty"}.get(t[1], t[1])
    if kind == "mixed":
        return rf"{t[1]}\,\frac{{{t[2]}}}{{{t[3]}}}"
    if kind == "add":
        out = _tex_wrap(t[1], 7)
        for x in t[2:]:
            out += f" - {_tex_wrap(x[1], 8)}" if x[0] == "neg" else f" + {_tex_wrap(x, 7)}"
        return out
    if kind == "pm":
        return (f"{to_tex(t[1])} " if t[1] != ("num", "0") else "") + rf"\pm {_tex_wrap(t[2], 8)}"
    if kind == "neg":
        return "-" + _tex_wrap(t[1], 8)
    if kind == "mul":
        out = _tex_wrap(t[1], 8)
        for i in range(2, len(t)):
            s = _tex_wrap(t[i], 8)
            digit = t[i][0] in ("num", "mixed", "div") or s[0] in "0123456789"
            named = t[i - 1][0] == "call" and t[i][0] == "call" and out[-1] != ")" or (t[i - 1][0] == "div" and t[i][0] == "div")
            out += rf" \cdot {s}" if digit or named else rf" {s}" if s[0] == "\\" or out[-1].isalpha() else s
        return out
    if kind == "div":
        return rf"\frac{{{to_tex(t[1])}}}{{{to_tex(t[2])}}}"
    if kind == "pow":
        if t[1][0] == "call" and t[1][1] in _TEX_FN and len(t[1]) == 3 and t[2][0] == "num":
            return rf"\{t[1][1]}^{{{t[2][1]}}}\left({to_tex(t[1][2])}\right)"
        return f"{_tex_wrap(t[1], 11 if t[1][0] == 'call' and t[1][1] in _TEX_FN else 10)}^{{{to_tex(t[2])}}}"
    if kind == "pct":
        return (to_tex(t[1]) if t[1][0] == "mixed" else _tex_wrap(t[1], 10)) + r"\%"
    if kind == "deg":
        return _tex_wrap(t[1], 10) + r"^{\circ}"
    if kind == "call":
        name, args = t[1], t[2:]
        if name == "sqrt":
            return rf"\sqrt{{{to_tex(args[0])}}}"
        if name == "cbrt":
            return rf"\sqrt[3]{{{to_tex(args[0])}}}"
        if name == "root" and len(args) == 2:
            return rf"\sqrt[{to_tex(args[1])}]{{{to_tex(args[0])}}}"
        if name == "abs":
            return rf"\left|{to_tex(args[0])}\right|"
        if name == "floor":
            return rf"\left\lfloor {to_tex(args[0])}\right\rfloor"
        if name == "ceil":
            return rf"\left\lceil {to_tex(args[0])}\right\rceil"
        if name == "factorial":
            return _tex_wrap(args[0], 11) + "!"
        if name == "log" and len(args) == 2:
            return rf"\log_{{{to_tex(args[1])}}}\left({to_tex(args[0])}\right)"
        if _FUNCTION_NAME.match(name):  # one that a line of math defines
            return rf"{name[0]}{_mark(name, '^{-1}')}\left({', '.join(to_tex(x) for x in args)}\right)"
        if name in ("integrate", "nint") and (made := _tex_integral(args)):
            return made
        if name in ("sum", "product") and (made := _tex_sum(name, args)):
            return made
        if len(name.rstrip("'")) == 1:  # y(0), y'(0)
            return rf"{name}\left({', '.join(to_tex(x) for x in args)}\right)"
        head = {"asin": r"\sin^{-1}", "acos": r"\cos^{-1}", "atan": r"\tan^{-1}"}.get(name)
        head = head or (f"\\{name}" if name in _TEX_FN else rf"\operatorname{{{name.replace('_', '')}}}")
        return rf"{head}\left({', '.join(to_tex(x) for x in args)}\right)"
    if kind == "rel":
        out = _tex_wrap(t[2], 6)
        for op, x in zip(t[1].split(" "), t[3:]):
            out += f" {_TEX_REL[op]} {_tex_wrap(x, 6)}"
        return out
    if kind == "not":
        return r"\neg " + _tex_wrap(t[1], 4)
    if kind == "or" and any(x[0] in ("rel", "group") for x in t[1:]):
        return r" \text{ or } ".join(to_tex(x) for x in t[1:])
    if kind in ("and", "or"):
        return (r" \land " if kind == "and" else r" \lor ").join(_tex_wrap(x, _LEVEL[kind] + 1) for x in t[1:])
    if kind in ("imp", "iff"):
        return rf"{_tex_wrap(t[1], 2)} {chr(92)}{'to' if kind == 'imp' else 'leftrightarrow'} {_tex_wrap(t[2], 2)}"
    if kind == "group":
        rows = t[3:]
        if t[1] == "[" and t[2] == "]" and rows and all(r[0] == "group" and r[1] == "[" and len(r) == len(rows[0]) for r in rows):
            return r"\begin{bmatrix}" + r" \\ ".join(" & ".join(to_tex(x) for x in r[3:]) for r in rows) + r"\end{bmatrix}"
        opened, closed = {"{": r"\{"}.get(t[1], t[1]), {"}": r"\}"}.get(t[2], t[2])
        return rf"\left{opened}{', '.join(to_tex(x) for x in rows)}\right{closed}"
    if kind == "seq":
        return r",\; ".join(to_tex(x) for x in t[1:])
    raise MathSyntaxError(f'A "{kind}" can\'t be written as math.')
