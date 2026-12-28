"""Adding, subtracting, multiplying and dividing by hand: digit by digit, with everything that is carried over.

Mirrors ``web/assets/js/core/math/columns.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
"""
from __future__ import annotations

from fractions import Fraction

from ..errors import MathDomainError, MathLimitError, MathSyntaxError
from .data import _is, _plus
from .wholes import _times, _w

MAX_DIGITS = 15
MAX_LINES = 12      # so many numbers in one sum
MAX_OPERATIONS = 30
PLACES = ("ones", "tens", "hundreds", "thousands", "ten thousands", "hundred thousands", "millions", "ten millions", "hundred millions",
          "billions", "ten billions", "hundred billions", "trillions", "ten trillions", "hundred trillions")
SMALL = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen",
         "fifteen", "sixteen", "seventeen", "eighteen", "nineteen")
TENS = ("", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")
LOW = ("tenths", "hundredths", "thousandths", "ten-thousandths", "hundred-thousandths", "millionths", "ten-millionths", "hundred-millionths", "billionths")
GROUPS = ("", "thousand", "million", "billion", "trillion")


def _checked(n: int) -> int:
    if n < 0:
        raise MathDomainError("This works with whole numbers from 0 up.")
    if n >= 10**MAX_DIGITS:
        raise MathLimitError(f"This works for numbers with up to {MAX_DIGITS} digits.")
    return n


def _digits(n: int) -> list[int]:
    """The digits, the ones first."""
    return [int(d) for d in reversed(str(n))]


def _place(i: int) -> str:
    """The name of a place. -1 is the first one after the point."""
    return PLACES[i] if i >= 0 else LOW[-i - 1]


def _named(place: int) -> str:
    return _place(place).capitalize() if place < len(PLACES) else f"Place {place + 1}"


def _short(n: int) -> str:
    """The value of a place, for the head of a table: 1000, and 10^6 from there on."""
    if n < 0:
        return "0." + "0" * (-n - 1) + "1" if n > -5 else f"10^{n}"
    return str(10**n) if n < 6 else f"10^{n}"


def _point(n: int, after: int) -> str:
    """A number that is written without its point, with the point again: 375 with 2 digits after it is 3.75."""
    text = str(n).zfill(after + 1)
    return f"{text[:-after]}.{text[-after:]}" if after else text


def _cells(n: int, width: int, after: int = 0) -> list[str]:
    text = str(n).zfill(after + 1)
    return [""] * (width - len(text)) + list(text)


# --- what the digits are worth ----------------------------------------------------

def places(n: int) -> tuple:
    """What each digit of a number is worth."""
    ds = _digits(_checked(n))
    worth = [(d * 10**i, d, i) for i, d in reversed(list(enumerate(ds)))]
    steps = [(f"{_named(i)}: the {d} is worth {v}." if d else f"{_named(i)}: the 0 is worth nothing, but it holds the place.", None) for v, d, i in worth]
    note = "" if len(ds) < 4 else f"In words: {_said(n)}."
    return _plus([_w(v) for v, d, _ in worth if d] or [_w(0)]), steps, note, {"head": ["Digit", "Place", "Worth"], "rows": [[str(d), PLACES[i], str(v)] for v, d, i in worth]}


def _said(n: int) -> str:
    if n < 20:
        return SMALL[n]
    if n < 100:
        return TENS[n // 10] + (f"-{SMALL[n % 10]}" if n % 10 else "")
    if n < 1000:
        return f"{SMALL[n // 100]} hundred" + (f" {_said(n % 100)}" if n % 100 else "")
    parts, i = [], 0
    while n:
        if n % 1000:
            parts.append(f"{_said(n % 1000)} {GROUPS[i]}".strip())
        n, i = n // 1000, i + 1
    return " ".join(reversed(parts))


def words(n: int) -> tuple:
    """A number in words."""
    _checked(n)
    steps, left, i = [], n, 0
    while n >= 1000 and left:
        if left % 1000:
            steps.append((f"{left % 1000}{f' {GROUPS[i]}' if i else ''}: {_said(left % 1000)}{f' {GROUPS[i]}' if i else ''}.", None))
        left, i = left // 1000, i + 1
    steps.reverse()
    return ("word", _said(n)), [("Make groups of three digits, starting at the right.", None), *steps] if steps else [], "", None


def compare(a: int, b: int) -> tuple:
    """Which of two numbers is larger, and which digit decides it."""
    x, y = _digits(_checked(a)), _digits(_checked(b))
    sign = "<" if a < b else ">" if a > b else "="
    if len(x) != len(y):
        steps = [(f"{a} has {len(x)} digit{'s' if len(x) > 1 else ''}, and {b} has {len(y)}. The number with more digits is larger.", None)]
    elif a == b:
        steps = [("All the digits are the same.", None)]
    else:
        i = max(k for k in range(len(x)) if x[k] != y[k])
        same = " The digits before them are the same." if i < len(x) - 1 else ""
        steps = [(f"Both have {len(x)} digit{'s' if len(x) > 1 else ''}, so compare them from the left.", None),
                 (f"{_named(i)}: {x[i]} is {'less' if x[i] < y[i] else 'more'} than {y[i]}, and that decides it.{same}", None)]
    return ("rel", sign, _w(a), _w(b)), steps, "", None


def nearest(n: int, unit: int) -> tuple:
    """A number rounded to a multiple of 10, 100 or any other unit. A number in the middle goes up."""
    _checked(n)
    if unit < 1:
        raise MathDomainError("Round to 10, 100 or another number above 0.")
    low = n // unit * unit
    high = low + unit
    if low == n:
        return n, [(f"{n} is a multiple of {unit} already.", None)], "", None
    half = f"{(low + high) // 2}{'.5' if unit % 2 else ''}"
    up = 2 * (n - low) >= unit
    where = "exactly in the middle, and that goes up" if 2 * (n - low) == unit else f"{'above' if up else 'below'} the middle, so {high if up else low} is closer"
    return high if up else low, [(f"{n} is between {low} and {high}.", None), (f"The middle is {half}. {n} is {where}.", None)], "", None


# --- in columns -------------------------------------------------------------------

def _grid(width: int, rows: list[tuple[str, list[str]]], after: int = 0) -> dict:
    return {"head": ["", *(_short(i - after) for i in reversed(range(width)))], "rows": [[name, *cells] for name, cells in rows]}


def add_up(ns: list[int], after: int = 0) -> tuple:
    """A sum in columns. With digits after a point, the numbers come without their points."""
    if len(ns) > MAX_LINES:
        raise MathLimitError(f"At most {MAX_LINES} numbers can stand in the columns.")
    total = sum(map(_checked, ns))
    width, carry, steps, carried = max(len(str(total)), after + 1), 0, [], []
    lines = [_digits(n) for n in ns]
    for i in range(max(map(len, lines))):
        column = [d[i] for d in lines if i < len(d)]
        s = sum(column) + carry
        shown = " + ".join(map(str, [*column, *([carry] if carry else [])]))
        said = f"{_named(i - after)}: {shown} = {s}." if len(column) + bool(carry) > 1 else f"{_named(i - after)}: {s}."
        carried.append(str(carry) if carry else "")
        carry = s // 10
        steps.append((said + (f" Write {s % 10} and carry {carry}." if carry and i + 1 < max(map(len, lines)) else ""), None))
    rows = [("carried", [""] * (width - len(carried)) + carried[::-1])] if any(carried) else []
    rows += [("+" if k else "", _cells(n, width, after)) for k, n in enumerate(ns)]
    return total, steps, "", _grid(width, [*rows, ("=", _cells(total, width, after))], after)


def take_away(a: int, b: int, after: int = 0) -> tuple:
    """A difference in columns. With digits after a point, the numbers come without their points."""
    _checked(a), _checked(b)
    turned = a < b
    if turned:
        a, b = b, a
    steps = [(f"{_point(a, after)} is the larger number, so take {_point(b, after)} away from {_point(a, after)}, and put a minus in front at the end.", None)] if turned else []
    x, y, lent = _digits(a), _digits(b), 0
    y += [0] * (len(x) - len(y))
    tops = []
    for i, (p, q) in enumerate(zip(x, y)):
        have = p - lent
        need = have < q
        name, now, left = _place(i + 1 - after).removesuffix("s") if need else "", have + 10 * need, have + 10 * need - q
        if have < 0:
            said = f"0 has nothing to give, so take 1 {name}. That makes 10, 1 of them is given away, and 9 stays."
        elif need:
            said = (f"{p} gave 1 away, so {have} stays. That's" if lent else f"{p} is") + f" less than {q}, so take 1 {name}, which makes {now}."
        else:
            said = f"{p} gave 1 away, so {have} stays." if lent else ""
        said += f" {now} - {q} = {left}." if q or not lent else ""
        tops.append(str(now))
        steps.append((f"{_named(i - after)}: {said.strip()}", None))
        lent = int(need)
    width = max(len(x), after + 1)
    regrouped = [("regrouped", ["0"] * (width - len(x)) + tops[::-1])] if tops != list(map(str, x)) else []
    rows = [("", _cells(a, width, after)), *regrouped, ("-", _cells(b, width, after)), ("=", _cells(a - b, width, after))]
    return b - a if turned else a - b, steps, f"Check: {_point(a - b, after)} + {_point(b, after)} = {_point(a, after)}.", _grid(width, rows, after)


def _row(a: int, d: int) -> str:
    """How a number is multiplied by one digit, from the ones on."""
    carry, out = 0, []
    for i, p in enumerate(_digits(a)):
        v = p * d + carry
        more = i + 1 < len(str(a))
        out.append(f"{p} * {d}{f' + {carry}' if carry else ''} = {v}" + (f", write {v % 10}, carry {v // 10}" if v > 9 and more else ""))
        carry = v // 10
    return "; ".join(out)


def multiply(a: int, b: int) -> tuple:
    """A product in columns, one line for each digit of the second number."""
    if _checked(a) * _checked(b) >= 10**MAX_DIGITS:
        raise MathLimitError(f"This works for products with up to {MAX_DIGITS} digits.")
    if len(str(a)) < len(str(b)):
        a, b = b, a
    total, width, steps, lines = a * b, max(len(str(a * b)), len(str(a)), len(str(b))), [], []
    for i, d in enumerate(_digits(b)):
        if not d:
            continue
        lines.append(a * d * 10**i)
        then = f" The {d} stands for {d * 10**i}, so write {i} zero{'s' if i > 1 else ''} at the end: {lines[-1]}." if i else ""
        steps.append((f"Times {d}: {_row(a, d)}. That's {a * d}.{then}", None))
    if len(lines) > 1:
        steps.append(("Add the lines.", _is(_plus([_w(v) for v in lines]), _w(total))))
    rows = [("", _cells(a, width)), ("*", _cells(b, width)), *((("+" if k else ""), _cells(v, width)) for k, v in enumerate(lines if len(lines) > 1 else [])), ("=", _cells(total, width))]
    return total, steps, "", _grid(width, rows)


def boxes(a: int, b: int) -> tuple:
    """A product as the area of a rectangle that is cut at the tens, hundreds and so on."""
    if _checked(a) * _checked(b) >= 10**MAX_DIGITS:
        raise MathLimitError(f"This works for products with up to {MAX_DIGITS} digits.")
    one, two = ([d * 10**i for i, d in reversed(list(enumerate(_digits(n)))) if d] or [0] for n in (a, b))
    parts = [[x * y for x in one] for y in two]
    steps = [("Cut both numbers at their places.", _is(("mul", _w(a), _w(b)), ("mul", _plus([_w(x) for x in one]), _plus([_w(y) for y in two]))))] if len(one) + len(two) > 2 else []
    steps += [(f"The {'row' if len(two) > 1 else 'boxes'} for {y}:", _is(("mul", _w(y), _plus([_w(x) for x in one])), _plus([_w(v) for v in row]))) for y, row in zip(two, parts)]
    if len(one) * len(two) > 1:
        steps.append(("Add all the boxes.", _is(_plus([_w(v) for row in parts for v in row]), _w(a * b))))
    return a * b, steps, "", {"head": ["", *map(str, one)], "rows": [[str(y), *map(str, row)] for y, row in zip(two, parts)]}


def long_division(a: int, b: int) -> tuple:
    """A division by hand, digit by digit, with what is left over at the end."""
    _checked(a), _checked(b)
    if not b:
        raise MathDomainError("You can't divide by 0.")
    text, at = str(a), 1
    while at < len(text) and int(text[:at]) < b:
        at += 1
    now, steps, rows = int(text[:at]), [], []
    while True:
        q = now // b
        goes = "doesn't fit" if not q else "goes in once" if q == 1 else f"goes in {q} times"
        steps.append((f"How often does {b} go into {now}? It {goes}." + (f" Take away {q * b}, and {now % b} is left." if q else f" Write 0, and {now} is left."), None))
        rows.append([str(now), str(q), str(q * b), str(now % b)])
        now %= b
        if at == len(text):
            break
        steps.append((f"Bring down the next digit, {text[at]}: {now * 10 + int(text[at])}.", None))
        now, at = now * 10 + int(text[at]), at + 1
    q = a // b
    part = _times(_w(q), _w(b)) if q else _w(0)
    steps.append(("Check: multiply back." if not now else "Check: multiply back and add the rest.", _is(("add", ("mul", _w(q), _w(b)), _w(now)) if now else part, _w(a))))
    return (("word", f"{q} rest {now}") if now else q), steps, "", {"head": ["You have", f"{b} goes in", "Take away", "Left"], "rows": rows}


# --- what comes first --------------------------------------------------------------

def _value(t) -> int | None:
    """The whole number that a tree is, if it is one already."""
    if t[0] == "num" and t[1].isdigit():
        return int(t[1])
    return -int(t[1][1]) if t[0] == "neg" and t[1][0] == "num" and t[1][1].isdigit() else None


def has_point(t) -> bool:
    """Whether a number in a tree is written with a point."""
    return "." in t[1] if t[0] == "num" else any(has_point(x) for x in t[1:] if isinstance(x, tuple))


def _after(v: Fraction) -> int | None:
    """How many digits a number has after the point. Nothing if they never end, or if there are too many."""
    return next((k for k in range(MAX_DIGITS + 1) if 10**k % v.denominator == 0), None)


def _say(v: Fraction) -> str:
    """A number with its point, if it ends."""
    after = _after(v)
    return str(v) if not after else ("-" if v < 0 else "") + _point(int(abs(v) * 10**after), after)


def _tree(v: Fraction) -> tuple:
    return ("neg", ("num", _say(-v))) if v < 0 else ("num", _say(v))


def _number(t) -> Fraction | None:
    """The number that a tree is, if it is one already."""
    if t[0] == "neg":
        return -_number(t[1]) if t[1][0] == "num" else None
    return Fraction(t[1]) if t[0] == "num" else None


def _work_out(t, points: bool):
    """The first operation that can be done in a tree, from the left: the tree after it, what was done, and where. Nothing if it can't be done with whole numbers, or with decimals that end if there are points."""
    kind, parts = t[0], t[1:]
    if kind == "add":
        shown = [x[1] if x[0] == "neg" else x for x in parts]
        signs = [x[0] == "neg" for x in parts]
        for i, x in enumerate(shown):
            if _number(x) is None:
                found = _work_out(x, points)
                if not found:
                    return None
                new, said, where = found
                changed = ("neg", new) if signs[i] else new
                return (kind, *parts[:i], changed, *parts[i + 1:]), said, where
        one = -_number(shown[0]) if signs[0] else _number(shown[0])
        two = _number(shown[1])
        out = one - two if signs[1] else one + two
        new = _tree(out) if len(parts) == 2 else (kind, _tree(out), *parts[2:])
        return new, ("Subtract" if signs[1] else "Add", (one, "-" if signs[1] else "+", two), out), ""
    if kind == "neg":
        found = _work_out(parts[0], points)
        return found and (("neg", found[0]), found[1], found[2])
    if kind not in ("mul", "div", "pow"):
        return None
    for i, x in enumerate(parts):
        if _number(x) is None:
            found = _work_out(x, points)
            if not found:
                return None
            new, said, where = found
            inside = "" if x[0] not in ("add", "mul", "div") else ("Above the bar" if i == 0 else "Below the bar") if kind == "div" else "In the brackets" if x[0] == "add" or kind == "pow" else ""
            return (kind, *parts[:i], new, *parts[i + 1:]), said, where or inside
    one, two = _number(parts[0]), _number(parts[1])
    if kind == "mul":
        out = one * two
    elif kind == "div":
        if not two:
            raise MathDomainError("You can't divide by zero.")
        out = one / two
    else:
        if two < 0 or two.denominator > 1 or not one and not two or two * len(_say(abs(one))) > 4 * MAX_DIGITS:
            return None
        out = one ** int(two)
    if abs(out) >= 10 ** (2 * MAX_DIGITS) or (_after(out) is None if points else out.denominator > 1):
        return None
    name, sign = {"mul": ("Multiply", "·"), "div": ("Divide", "÷"), "pow": ("Take the power", "^")}[kind]
    return _tree(out) if len(parts) == 2 else (kind, _tree(out), *parts[2:]), (name, (one, sign, two), out), ""


def in_order(t) -> list[tuple] | None:
    """The steps of a calculation, one operation at a time. Without points, it has to stay whole and have more than one operation. With points, every decimal has to end."""
    steps, start, points = [], t, has_point(t)
    while _number(t) is None:
        found = _work_out(t, points) if len(steps) < MAX_OPERATIONS else None
        if not found:
            return None
        t, (name, (one, sign, two), out), where = found
        first = f"{where}, {name[0].lower()}{name[1:]}" if where else name
        left, right = f"({_say(one)})" if one < 0 and sign == "^" else _say(one), f"({_say(two)})" if two < 0 else _say(two)
        steps.append((f"{first}: {left}{'^' if sign == '^' else f' {sign} '}{right} = {_say(out)}.", t if steps else _is(start, t)))
    return steps if len(steps) > (0 if points else 1) else None


def column(t) -> tuple:
    """A sum, a difference or a product as it's written by hand, one number under the other."""
    ns = [_value(x[1] if x[0] == "neg" else x) for x in t[1:]] if t[0] in ("add", "mul", "div") else []
    if not ns or None in ns or min(ns) < 0:
        raise MathSyntaxError("This needs whole numbers with one sign between them.", hint="Try 347 + 586, 1000 - 347 or 47 * 36.")
    minus = [x[0] == "neg" for x in t[1:]]
    if t[0] == "div":
        return long_division(*ns)
    if t[0] == "add" and not any(minus):
        return add_up(ns)
    if len(ns) == 2 and minus == [False, t[0] == "add"]:
        return take_away(*ns) if t[0] == "add" else multiply(*ns)
    raise MathSyntaxError("Only a sum can have more than two numbers here.", hint="Do one step after the other.")
