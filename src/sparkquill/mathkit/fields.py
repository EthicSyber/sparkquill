"""Curves and fields of arrows: speed, length, bends, integrals along a curve, the function behind a field, divergence and curl.

Mirrors ``web/assets/js/core/math/fields.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
A curve is a list of two or three formulas in one letter. A field is a list of two or three formulas in x, y and z.
"""
from __future__ import annotations

from ..errors import MathConvergenceError, MathDomainError, MathError, MathLimitError, MathShapeError, MathUnsolvedError
from . import integrals as it
from . import volumes as vo
from .algebra import factor, simplify
from .expr import ZERO, Expr, add, compile_real, div, evalf, expand, fn, has, is_int, is_num, is_zero, letters, mul, num, power, same_value, split_coef, sub, subs, sym, tree_of, walk
from .matrix import cross as crossed
from .peaks import _shown
from .spans import _row, _say
from .surfaces import _is, _numbers, _place, _put, _slope

ONE, TWO, HALF = num(1), num(2), num(1, 2)
MAX_STEPS = 1000
FALLBACK = "t"


# --- helpers ----------------------------------------------------------------------

def _sized(p: list[Expr], what: str) -> list[Expr]:
    if len(p) not in (2, 3):
        raise MathShapeError(f"{what} needs two or three parts, one for each coordinate.")
    return p


def _letter_of(p: list[Expr]) -> str:
    """The letter a curve runs with."""
    names = sorted({n for e in p for n in letters(e)})
    if len(names) == 1 or FALLBACK in names:
        return FALLBACK if FALLBACK in names else names[0]
    raise MathDomainError("This curve has no letter that it runs with." if not names else "Use t for the letter that the curve runs with.", hint="An example: (cos(t), sin(t)).")


def _short(e: Expr) -> Expr:
    """As short as it gets, with sin(t)^2 + cos(t)^2 = 1."""
    return vo._in(e, {}, [])


def _root(e: Expr) -> Expr:
    """A square root with every square taken out, as the absolute value of what was squared."""
    e = _short(e)
    if e.kind == "+" and len(e.args) == 2:   # 1 - cos(t) is 2sin(t/2)^2, and 1 + cos(t) is 2cos(t/2)^2
        first, wave = sorted(e.args, key=lambda t: not is_num(t))
        size, rest = split_coef(wave)
        if is_num(first) and rest.kind == "f" and rest.name == "cos" and abs(size) == abs(evalf(first)) and evalf(first) > 0:
            half = simplify(div(rest.args[0], TWO))
            return simplify(mul(power(mul(TWO, first), HALF), fn("abs", fn("cos" if size > 0 else "sin", half))))
    try:
        parted = factor(e)
    except MathError:
        parted = e
    inside, outside = [], []
    for f in parted.args if parted.kind == "*" else (parted,):
        if f.kind == "^" and is_int(f.args[1]) and int(evalf(f.args[1])) % 2 == 0:
            root = power(f.args[0], num(int(evalf(f.args[1])) // 2))
            outside.append(root if _is_above(root) else fn("abs", root))
        else:
            inside.append(f)
    out = simplify(mul(*outside, power(mul(*inside), HALF))) if outside else simplify(power(e, HALF))
    return out


def _is_above(e: Expr) -> bool:
    """Whether something is above 0 wherever it's tried."""
    names = letters(e)
    if len(names) > 1:
        return False
    try:
        run = compile_real(e)
        return all(run({names[0]: v} if names else {}) > 0 for v in (-7.3, -2.1, -1.0, -0.4, 0.0, 0.3, 1.0, 1.7, 5.9))
    except (MathError, ArithmeticError, ValueError):
        return False


def _norm(v: list[Expr]) -> Expr:
    return _root(add(*(power(p, TWO) for p in v)))


def _dot(a: list[Expr], b: list[Expr]) -> Expr:
    return _short(add(*(mul(p, q) for p, q in zip(a, b, strict=True))))


def _at(v: list[Expr], x: str, at: Expr) -> list[Expr]:
    return [_put(p, {x: at}) for p in v]


def _time(at: Expr) -> Expr:
    if letters(at):
        raise MathDomainError("The moment has to be a number.")
    return at


def _axes(field: list[Expr]) -> list[str]:
    names = ["x", "y", "z"][:len(_sized(field, "A field"))]
    if len(names) == 2 and any(has(p, "z") for p in field):
        raise MathShapeError("A field with two parts can only use x and y.", hint="In space, give it a third part, such as (y, z, 0).")
    return names


def _on(e: Expr, names: list[str], curve: list[Expr], r: tuple) -> Expr:
    return vo._in(e, dict(zip(names, curve)), [r])


def _is_there(p: list[Expr]) -> list[Expr]:
    for v in p:
        if has(v, "#inf"):
            raise MathDomainError(f"There is no value at {_place(p)}.")
    return p


# --- curves ------------------------------------------------------------------------------

def velocity(curve: list[Expr], at: Expr | None = None) -> tuple:
    """How a point moves: the arrow of its velocity, its speed and its acceleration."""
    t = _letter_of(_sized(curve, "A curve"))
    v = [_slope(p, t) for p in curve]
    a = [_slope(p, t) for p in v]
    steps, speed = [("The derivative of each coordinate is the velocity:", _row(v))], _norm(v)
    if at is not None:
        v, a = _at(v, t, _time(at)), _at(a, t, at)
        _at(curve, t, at)
        speed = _norm(v)
        steps.append((f"Put in {t} = {_say(at)}.", _row(v)))
    steps += [("The speed is the length of this arrow:", tree_of(speed)), ("The derivative of the velocity is the acceleration:", _row(a))]
    return v, steps, "The point stands still at this moment, so there is no direction." if all(map(is_zero, v)) else "", {"head": ["what", "value"], "rows": [["velocity", f"({', '.join(map(_say, v))})"], ["speed", _say(speed)], ["acceleration", f"({', '.join(map(_say, a))})"]]}


def tangent_line(curve: list[Expr], at: Expr) -> tuple:
    """The line that touches a curve, for a point that keeps its velocity."""
    t = _letter_of(_sized(curve, "A curve"))
    v = [_slope(p, t) for p in curve]
    here, way = _at(curve, t, _time(at)), _at(v, t, at)
    steps = [(f"The point at {t} = {_say(at)}:", _row(here)), ("The velocity:", _row(v)), ("The velocity there:", _row(way))]
    if all(map(is_zero, way)):
        raise MathDomainError("The point stands still at this moment, so its velocity gives no line.")
    line = [simplify(add(p, mul(q, sym(t)))) for p, q in zip(here, way)]
    steps.append((f"Start at the point, and go along the arrow. Here, {t} counts from the moment of touching.", _row(line)))
    return _place(line), steps, "", None


def curve_length(curve: list[Expr], r: tuple) -> tuple:
    """The length of a curve: speed times time, added up."""
    t = r[0]
    v = [_slope(p, t) for p in _sized(curve, "A curve")]
    speed = vo._plain(_norm(v), [r])
    steps = [("The velocity:", _row(v)), ("The speed is its length:", tree_of(speed)), ("Integrate the speed over the time.", vo._call(speed, r))]
    out, how, note = vo._integral(speed, [r])
    return out, steps + how[len(how) > 1:], note.split(" In another")[0], None


def curvature(curve: list[Expr], at: Expr | None = None) -> tuple:
    """How sharply a curve turns: 1 divided by the radius of the circle that fits best."""
    t = _letter_of(_sized(curve, "A curve"))
    v = [_slope(p, t) for p in curve]
    a = [_slope(p, t) for p in v]
    steps = [("The velocity and the acceleration:", ("seq", _row(v), _row(a)))]
    if at is not None:
        v, a = _at(v, t, _time(at)), _at(a, t, at)
        steps.append((f"At {t} = {_say(at)}:", ("seq", _row(v), _row(a))))
    flat = len(curve) == 2
    turn = [_short(sub(mul(v[0], a[1]), mul(v[1], a[0])))] if flat else [_short(p) for p in crossed(v, a)]
    speed = _norm(v)
    if is_zero(speed):
        raise MathDomainError("The point stands still there, so the formula has no value.")
    size = simplify(fn("abs", turn[0])) if flat else _norm(turn)
    steps += [("x' times y'' minus y' times x'':" if flat else "Their cross product:", tree_of(turn[0]) if flat else _row(turn)), ("The speed:", tree_of(speed))]
    low = _short(mul(speed, speed, speed)) if letters(speed) else simplify(power(speed, num(3)))
    out = _short(div(size, low))
    steps.append((f"Take the {'size' if flat else 'length'}, and divide by the speed to the power of 3.", tree_of(out)))
    note = "" if letters(out) else "It doesn't bend at all there." if at is not None and is_zero(out) else "It never bends." if is_zero(out) else f"The circle that fits best {'there ' if at is not None else ''}has the radius {_say(simplify(div(ONE, out)))}."
    return out, steps, note, None


def motion(push: list[Expr], v0: list[Expr], start: list[Expr]) -> tuple:
    """Where something is at the time t, from its acceleration, its velocity at the start and the place of the start."""
    if not len(_sized(push, "The acceleration")) == len(v0) == len(start):
        raise MathShapeError("The acceleration, the velocity and the place need the same number of parts.")
    if {n for p in push for n in letters(p)} & {"x", "y", "z"}:
        raise MathDomainError("The acceleration can only depend on t here.")

    def grown(e: Expr, first: Expr) -> Expr:
        f = it.integrate(e, "t") if not is_zero(e) else ZERO
        return simplify(expand(add(sub(f, _put(f, {"t": ZERO})), first)))

    v = [grown(e, c) for e, c in zip(push, v0)]
    p = [grown(e, c) for e, c in zip(v, start)]
    steps = [("Integrate the acceleration, and add the velocity at the start:", _row(v)), ("Integrate the velocity, and add the place at the start:", _row(p))]
    return _place(p), steps, "", None


# --- integrals along a curve --------------------------------------------------------------------

def along_curve(e: Expr, curve: list[Expr], r: tuple) -> tuple:
    """A function, added up along a curve: height times length, piece by piece."""
    names = ["x", "y", "z"][:len(_sized(curve, "A curve"))]
    v = [_slope(p, r[0]) for p in curve]
    speed, here = vo._plain(_norm(v), [r]), _on(e, names, curve, r)
    whole = _on(mul(here, speed), [], [], r)
    steps = [("The function on the curve:", tree_of(here)), ("A small piece of the curve is the speed times a small time. The speed:", tree_of(speed)), ("Multiply, and integrate:", vo._call(whole, r))]
    out, how, note = vo._integral(whole, [r])
    return out, steps + how[len(how) > 1:], note.split(" In another")[0], None


def _along(field: list[Expr], curve: list[Expr], r: tuple) -> tuple:
    names = _axes(field)
    if len(curve) != len(field):
        raise MathShapeError("The field and the curve need the same number of parts.")
    here = [_on(p, names, curve, r) for p in field]
    v = [_slope(p, r[0]) for p in curve]
    whole = _on(add(*(mul(p, q) for p, q in zip(here, v))), [], [], r)
    return here, v, whole


def work(field: list[Expr], curve: list[Expr], r: tuple) -> tuple:
    """What a field does along a curve: only the part of each arrow that points along the way counts."""
    here, v, whole = _along(field, _sized(curve, "A curve"), r)
    steps = [("The field on the curve:", _row(here)), ("The velocity along the curve:", _row(v)), ("Their dot product:", tree_of(whole)), ("Integrate it over the time.", vo._call(whole, r))]
    out, how, note = vo._integral(whole, [r])
    return out, steps + how[len(how) > 1:], " ".join(filter(None, [note.split(" In another")[0], _about(field)])), None


def work_on_lines(field: list[Expr], corners: list[list[Expr]]) -> tuple:
    """The same for straight ways from one point to the next."""
    steps, total = [], []
    for a, b in zip(corners, corners[1:]):
        if not len(a) == len(b) == len(field):
            raise MathShapeError("The field and the points need the same number of parts.")
        way = [simplify(add(p, mul(sym("t"), sub(q, p)))) for p, q in zip(a, b)]
        r = ("t", ZERO, ONE)
        whole = _along(field, way, r)[2]
        value = vo._integral(whole, [r])[0]
        total.append(value)
        steps.append((f"From {_place(a)} to {_place(b)}, the way is {_place(way)}, for t from 0 to 1. The integral of {_say(whole)} is {vo._show(value)}.", None))
    out = sum(map(vo._float, total)) if any(isinstance(v, float) for v in total) else simplify(add(*total))
    if len(total) > 1:
        steps.append(("Add the pieces.", None if isinstance(out, float) else tree_of(out)))
    return out, steps, _about(field), None


def _swirl(field: list[Expr]) -> list[Expr]:
    names = _axes(field)
    d = lambda i, j: _slope(field[i], names[j])  # noqa: E731
    if len(field) == 2:
        return [_short(sub(d(1, 0), d(0, 1)))]
    return [_short(sub(d(2, 1), d(1, 2))), _short(sub(d(0, 2), d(2, 0))), _short(sub(d(1, 0), d(0, 1)))]


def _has_holes(field: list[Expr]) -> bool:
    """Whether a field may have no value at some places."""
    def is_safe(t: Expr) -> bool:
        if t.kind == "^" and letters(t.args[0]):
            return is_int(t.args[1]) and evalf(t.args[1]) > 0 or _never_zero(t.args[0])
        return not (t.kind == "f" and letters(t) and t.name in ("ln", "log", "tan", "cot", "sec", "csc", "asin", "acos", "sqrt")) or t.name in ("ln", "sqrt") and _never_zero(t.args[0])
    return any(not is_safe(t) for p in field for t in walk(p))


def _never_zero(e: Expr) -> bool:
    """A sum of even powers and a positive number is never 0."""
    if e.kind == "c" or is_num(e):
        return evalf(e) > 0
    return _never_below(e) and any(is_num(t) for t in (e.args if e.kind == "+" else (e,)))


def _never_below(e: Expr) -> bool:
    """A sum of even powers is never below 0."""
    for t in e.args if e.kind == "+" else (e,):
        size, rest = split_coef(t)
        even = (rest.args if rest.kind == "*" else (rest,)) if rest.key != "1" else ()
        if size <= 0 or not all(f.kind == "^" and is_int(f.args[1]) and int(evalf(f.args[1])) % 2 == 0 and evalf(f.args[1]) > 0 for f in even):
            return False
    return True


def _about(field: list[Expr]) -> str:
    """What the way has to do with it."""
    try:
        if not all(is_zero(p) for p in _swirl(field)):
            return "The curl of this field isn't 0, so another way between the same points can give another number."
    except MathError:
        return ""
    return "The curl of this field is 0, but it has places without a value. A loop around such a place can still give something." if _has_holes(field) else "This field has a potential, so only the first and the last point count."


# --- potentials, divergence and curl ----------------------------------------------------------------

def potential(field: list[Expr]) -> tuple:
    """The function whose gradient is this field, if there is one."""
    names, turn = _axes(field), _swirl(field)
    flat = len(field) == 2
    if flat:
        steps = [("The derivative of the second part for x, and the one of the first part for y:", ("seq", tree_of(_slope(field[1], "x")), tree_of(_slope(field[0], "y"))))]
    else:
        steps = [("The curl of the field:", _row(turn))]
    if not all(is_zero(p) for p in turn):
        return "none", [*steps, ("They're not the same." if flat else "It isn't 0.", None)], "In a gradient, mixed derivatives are always the same. So this field is no gradient.", None
    steps.append(("They're the same, so there is one." if flat else "It's 0, so there is one.", None))
    f = ZERO
    for i, (x, part) in enumerate(zip(names, field)):
        rest = _short(sub(part, _slope(f, x)))
        if has(rest, x) or not is_zero(rest):
            if any(has(rest, n) for n in names[:i]):
                raise MathUnsolvedError(it.NOT_FOUND)
            new = it.integrate(rest, x)
            f = simplify(add(f, new))
            later = names[i + 1:]
            more = f" What's missing can only depend on {' and '.join(later)}." if later else ""
            words = f"Integrate the first part for {x}.{more}" if i == 0 else f"The derivative for {x} still needs {_say(rest)}, so integrate that for {x}, and add it.{more}"
            steps.append((words, tree_of(f)))
        else:
            steps.append((f"The derivative for {x} is right already." if i else f"The first part is 0, so nothing depends on {x} so far.", None))
    f = simplify(f)
    for t in [t for t in walk(f) if t.kind == "f" and t.name == "abs" and _never_below(t.args[0])]:
        f = simplify(subs(f, {t.key: t.args[0]}))
        steps.append(("What's inside the absolute value is never below 0.", tree_of(f)))
    if not all(same_value(_slope(f, x), p) for x, p in zip(names, field)):
        raise MathUnsolvedError(it.NOT_FOUND)
    note = "Any constant can be added."
    if _has_holes(field):
        note += " The field has places without a value, so be careful with loops around them."
    return f, steps, note, None


def divergence(field: list[Expr], at: list[Expr] | None = None) -> tuple:
    """How much more flows out of a small spot than into it."""
    names = _axes(field)
    parts = [_slope(p, x) for p, x in zip(field, names)]
    out = _short(add(*parts))
    steps = [("Each part gets the derivative for its own letter:", _row(parts)), ("Add them.", tree_of(out))]
    if at is not None:
        if len(at) != len(names):
            raise MathShapeError("The field and the point need the same number of parts.")
        out = _put(out, dict(zip(names, _numbers(at))))
        steps.append((f"Put in the point {_place(at)}.", tree_of(out)))
    if letters(out):
        return out, steps, "", None
    v = evalf(out)
    where = "There" if at is not None else "Wherever it has a value" if _has_holes(field) else "Everywhere"
    return out, steps, f"{where}, as much flows in as out." if abs(v) < 1e-12 else f"{where}, more flows out than in: a source." if v > 0 else f"{where}, more flows in than out: a sink.", None


def curl(field: list[Expr], at: list[Expr] | None = None) -> tuple:
    """How a field makes a small wheel spin."""
    names, turn = _axes(field), _swirl(field)
    d = lambda i, j: tree_of(_slope(field[i], names[j]))  # noqa: E731
    if len(field) == 2:
        steps = [("The derivative of the second part for x, minus the one of the first part for y:", ("add", d(1, 0), ("neg", d(0, 1))))]
    else:
        steps = [("For x: the third part for y, minus the second part for z.", _is("a", ("add", d(2, 1), ("neg", d(1, 2))))), ("For y: the first part for z, minus the third part for x.", _is("b", ("add", d(0, 2), ("neg", d(2, 0))))),
                 ("For z: the second part for x, minus the first part for y.", _is("c", ("add", d(1, 0), ("neg", d(0, 1)))))]
    if at is not None:
        if len(at) != len(names):
            raise MathShapeError("The field and the point need the same number of parts.")
        steps.append(("Together:", tree_of(turn[0]) if len(turn) == 1 else _row(turn)))
        turn = [_put(p, dict(zip(names, _numbers(at)))) for p in turn]
        steps.append((f"Put in the point {_place(at)}.", tree_of(turn[0]) if len(turn) == 1 else _row(turn)))
    note = ""
    if all(is_zero(p) for p in turn):
        note = "A small wheel doesn't spin there." if at is not None else "Wherever the field has a value, a small wheel doesn't spin." if _has_holes(field) else "A small wheel spins nowhere in this field."
    elif len(turn) == 1 and not letters(turn[0]):
        note = "A small wheel spins counterclockwise." if evalf(turn[0]) > 0 else "A small wheel spins clockwise."
    elif len(turn) == 3 and at is not None:
        note = "A small wheel spins fastest if its axis points along this arrow."
    return turn[0] if len(turn) == 1 else turn, steps, note, None


def drift(field: list[Expr], start: list[Expr], size: Expr, count: int) -> tuple:
    """Where a leaf goes that follows the arrows, in small steps."""
    names = _axes(field)
    if len(start) != len(names):
        raise MathShapeError("The field and the point need the same number of parts.")
    _numbers([*start, size])
    if not 1 <= count <= MAX_STEPS:
        raise MathLimitError(f"The number of steps is a whole number from 1 to {MAX_STEPS}.")
    runs, p, h, rows = [compile_real(e) for e in field], [evalf(v) for v in start], evalf(size), []
    show = {*range(count + 1)} if count <= 12 else {(2 * k * count + 10) // 20 for k in range(11)}
    for k in range(count + 1):
        at = dict(zip(names, p))
        arrow = [run(at) for run in runs]
        if any(v != v or abs(v) > 1e12 for v in (*p, *arrow)):
            raise MathConvergenceError("The way leads to a place where the field has no value, or far away.")
        if k in show:
            rows.append([str(k), *map(_shown, p), f"({', '.join(map(_shown, arrow))})"])
        if k < count:
            q = [v + h / 2 * w for v, w in zip(p, arrow)]
            half = [run(dict(zip(names, q))) for run in runs]
            p = [v + h * w for v, w in zip(p, half)]
    steps = [(f"In each step, go half of it along the arrow, and look at the arrow there. Then do the whole step of {_say(size)} with this second arrow.", None)]
    return f"({', '.join(map(_shown, p))})", steps, "These are decimals, rounded to 6 digits.", {"head": ["step", *names, "arrow"], "rows": rows}


__all__ = ["along_curve", "curl", "curvature", "curve_length", "divergence", "drift", "motion", "potential", "tangent_line", "velocity", "work", "work_on_lines"]
