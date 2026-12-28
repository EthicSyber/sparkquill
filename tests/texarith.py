"""Works out the formulas in the arithmetic lessons with fractions, without the math tools of SparkQuill."""
from __future__ import annotations

import math
import re
from fractions import Fraction

from .test_span_lessons import before_practice, formulas

SIGNS = ((r"\times", "*"), (r"\cdot", "*"), (r"\div", "/"), (r"\left", ""), (r"\right", ""), (r"\,", ""), (r"\%", "*F(1,100)"), ("^", "**"), (r"\qquad", " "), ("&", ""))
FRACTION = re.compile(r"\\frac\{([^{}]*)\}\{([^{}]*)\}")


def _root(m: re.Match) -> str:
    n = Fraction(m[1])
    top, below = math.isqrt(n.numerator), math.isqrt(n.denominator)
    assert Fraction(top, below) ** 2 == n, m[0]
    return f"F({top},{below})"


def value(tex: str) -> Fraction | None:
    """The number that a formula stands for, or None if there's a letter or an empty place in it."""
    code = re.sub(r"\\sqrt\{([\d.]+)\}", _root, tex)
    code = re.sub(r"(\d+)\\frac", r"\1+\\frac", code) if not re.search(r"[*]", code) else code
    code = re.sub(r"(\d+)\+\\frac\{([^{}]*)\}\{([^{}]*)\}", r"(\1+F(\2)/(\3))", code)
    while FRACTION.search(code):
        code = FRACTION.sub(r"((\1)/F(\2))", code)
    for sign, plain in SIGNS:
        code = code.replace(sign, plain)
    code = code.replace("{", "(").replace("}", ")")
    code = re.sub(r"(?<![\w.(])(\d+(?:\.\d+)?)|(?<=\()(\d+(?:\.\d+)?)", lambda m: f"F('{m[0]}')", code)
    if not re.search(r"\d", code) or re.search(r"\\|…|[A-EG-Za-z]", code):
        return None
    try:
        return Fraction(eval(re.sub(r"\|([^|]+)\|", r"abs(\1)", code), {"__builtins__": {}}, {"F": Fraction, "abs": abs}))
    except (SyntaxError, TypeError, ZeroDivisionError):
        return None


def holds(left: Fraction, sign: str, right: Fraction) -> bool:
    if sign == r"\approx":  # a guess: not further away than a quarter
        return abs(left - right) <= max(abs(left), abs(right)) / 4
    return {"=": left == right, "<": left < right, ">": left > right, r"\ne": left != right, r"\le": left <= right, r"\ge": left >= right}[sign]


def count_true(path, wrong: frozenset[str] = frozenset()) -> int:
    """How many lines with numbers on both sides a lesson has. Each one has to be true, in the text and in the answers."""
    count = 0
    for tex in formulas(before_practice(path)) + formulas(path.read_text(encoding="utf-8").split(":::solution")[1]):
        if tex in wrong:
            continue
        for line in tex.split(r"\qquad"):
            first, *more = re.split(r"(\\approx|\\ne\b|\\le\b|\\ge\b|=|<|>)", line)
            left = value(first)
            for sign, side in zip(more[::2], more[1::2]):
                right = value(side)
                if left is not None and right is not None:
                    assert holds(left, sign, right), (path.name, tex)
                    count += 1
                left = right
    return count


def tables(path) -> list[list[list[str]]]:
    """The tables of a lesson, row by row. Cells can be empty."""
    found, now = [], []
    for line in [*path.read_text(encoding="utf-8").splitlines(), ""]:
        if line.startswith("|"):
            if "---" not in line:
                now.append([c.strip() for c in line.strip()[1:-1].split("|")])
        elif now:
            found.append(now)
            now = []
    return found
