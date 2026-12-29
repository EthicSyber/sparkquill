"""Flux and the theorems of Green, Stokes and Gauss: across a curve, through a surface, and what the edge knows about the inside.

Mirrors ``web/assets/js/core/math/flows.js``. Every function whose name doesn't start with ``_`` gives back a value, steps, a note and a table.
A surface is a list of three formulas in two letters. Its normal is the cross product of the two tangents, in the order of the alphabet.
"""
from __future__ import annotations

from ..errors import MathDomainError, MathShapeError
from . import fields as fi
from . import volumes as vo
from .algebra import simplify
from .expr import Expr, add, div, evalf, is_zero, letters, mul, neg, num, same_value, sub, sym, tree_of
from .matrix import cross as crossed
from .spans import _row, _say
from .surfaces import _numbers, _place, _put, _slope

TWO = num(2)
LEFT_TO_RIGHT = "Arrows that cross from left to right count with a plus. For a loop that runs counterclockwise, that's out of the inside."


# --- in the plane ---------------------------------------------------------------------------

def _flat(field: list[Expr]) -> list[Expr]:
    if len(field) != 2:
        raise MathShapeError("This needs a field with two parts, for the plane.", hint="In space, use flux with a surface.")
    fi._axes(field)
    return field


def _across(field: list[Expr]) -> list[Expr]:
    """The field turned by a quarter, so that what crosses the way points along it."""
    return [simplify(neg(field[1])), field[0]]


def flux_across(field: list[Expr], curve: list[Expr], r: tuple) -> tuple:
    """How much of a field flows across a curve."""
    here, v, _ = fi._along(_flat(field), fi._sized(curve, "A curve"), r)
    side = [v[1], simplify(neg(v[0]))]
    whole = fi._on(add(mul(here[0], side[0]), mul(here[1], side[1])), [], [], r)
    steps = [("The field on the curve:", _row(here)), ("The velocity along the curve:", _row(v)), ("Turn it by a quarter to the right. This arrow points across the curve:", _row(side)),
             ("The dot product of the field and this arrow:", tree_of(whole)), ("Integrate it over the time.", vo._call(whole, r))]
    out, how, note = vo._integral(whole, [r])
    return out, steps + how[len(how) > 1:], " ".join(filter(None, [note.split(" In another")[0], LEFT_TO_RIGHT])), None


def flux_across_lines(field: list[Expr], corners: list[list[Expr]]) -> tuple:
    """The same for straight ways from one point to the next."""
    turned = _across(_flat(field))
    out, steps, _, table = fi.work_on_lines(turned, corners)
    return out, [("Turn the field by a quarter to the left. What crosses the way now points along it.", _row(turned)), *steps], LEFT_TO_RIGHT, table


def _as_area(out: Expr | float, steps: list, note: str) -> tuple:
    """An area is never negative. The sign only says which way the edge runs."""
    if isinstance(out, float) or not letters(out):
        if vo._float(out) < -1e-12:
            out = -out if isinstance(out, float) else simplify(neg(out))
            steps.append(("The edge runs clockwise, so change the sign.", None if isinstance(out, float) else tree_of(out)))
    return out, steps, note, None


def enclosed(curve: list[Expr], r: tuple) -> tuple:
    """The area inside of a closed curve, from its edge alone."""
    if len(curve) != 2:
        raise MathShapeError("This needs a curve in the plane, with two parts.")
    t, a, b = r
    if not all(same_value(_put(p, {t: a}), _put(p, {t: b})) for p in curve):
        raise MathDomainError("This curve doesn't end where it starts, so there's no inside.")
    x, y = curve
    v = [_slope(p, t) for p in curve]
    whole = fi._on(div(sub(mul(x, v[1]), mul(y, v[0])), TWO), [], [], r)
    steps = [("The velocity along the curve:", _row(v)), ("Half of x times y' minus y times x':", tree_of(whole)), ("Integrate it once around.", vo._call(whole, r))]
    out, how, note = vo._integral(whole, [r])
    return _as_area(out, steps + how[len(how) > 1:], note.split(" In another")[0])


def enclosed_corners(corners: list[list[Expr]]) -> tuple:
    """The area of a polygon from its corners."""
    if any(len(p) != 2 for p in corners):
        raise MathShapeError("This needs points in the plane, with two parts.")
    if len(corners) > 3 and all(same_value(p, q) for p, q in zip(corners[0], corners[-1])):
        corners = corners[:-1]
    if len(corners) < 3:
        raise MathShapeError("This needs at least three corners.")
    steps, parts = [], []
    for a, b in zip(corners, corners[1:] + corners[:1]):
        parts.append(simplify(sub(mul(a[0], b[1]), mul(b[0], a[1]))))
        steps.append((f"From {_place(a)} to {_place(b)}: the first x times the second y, minus the second x times the first y. That gives {_say(parts[-1])}.", None))
    out = simplify(div(add(*parts), TWO))
    steps.append(("Add them, and take half of it.", tree_of(out)))
    return _as_area(out, steps, "")


# --- the edge and the inside ---------------------------------------------------------------------

def _inside(e: Expr, ranges: list[tuple], steps: list, field: list[Expr], about: str) -> tuple:
    """Adds something up over a region or a solid, also in round coordinates."""
    new, factor, _, more = vo._space(ranges)
    turned = vo._in(e, new, ranges)
    if turned.key != e.key:
        more.append(("With the new letters, it's:", tree_of(turned)))
    out, how, note = vo._integral(simplify(mul(turned, factor)), ranges)
    if fi._has_holes(field):
        about = "The field has places without a value. If one of them is inside, the edge tells something else."
    return out, [*steps, *more, *how], " ".join(filter(None, [note.split(" In another")[0], vo._signs(ranges), about])), None


def circulation(field: list[Expr], ranges: list[tuple]) -> tuple:
    """The integral of a field around a region, from the curl inside. That's the theorem of Green."""
    turn = fi._swirl(_flat(field))[0]
    if len(ranges) != 2:
        raise MathShapeError("A region in the plane needs two ranges.")
    return _inside(turn, ranges, [("The curl of the field:", tree_of(turn)), ("By Green's theorem, add it up over the region.", None)], field, "That's the integral along the edge, counterclockwise.")


def outflow(field: list[Expr], ranges: list[tuple]) -> tuple:
    """How much flows out of a region or a solid, from the divergence inside. That's the theorem of Gauss."""
    names = fi._axes(field)
    if len(ranges) != len(names):
        raise MathShapeError("A field with two parts needs two ranges, and a field with three parts needs three.")
    spread = fi._short(add(*(_slope(p, x) for p, x in zip(field, names))))
    what = "region" if len(names) == 2 else "solid"
    steps = [("The divergence of the field:", tree_of(spread)), (f"By {'Green' if len(names) == 2 else 'Gauss'}'s theorem, add it up over the {what}.", None)]
    return _inside(spread, ranges, steps, field, f"That's what flows out across the whole {'edge' if len(names) == 2 else 'surface'}.")


# --- surfaces with two letters ---------------------------------------------------------------------

def _patch(surface: list[Expr], names: list[str]) -> tuple[list[Expr], list]:
    """The normal arrow of a surface, and the steps to it."""
    if len(surface) != 3:
        raise MathShapeError("A surface needs three parts, one for each coordinate.")
    if len(names) != 2 or names[0] == names[1]:
        raise MathDomainError("A surface needs two letters.", hint="An example: (r*cos(t), r*sin(t), r^2).")
    u, v = sorted(names)
    along, up = [_slope(p, u) for p in surface], [_slope(p, v) for p in surface]
    normal = [fi._short(p) for p in crossed(along, up)]
    return normal, [(f"The arrow along the surface if only {u} grows:", _row(along)), (f"The one if only {v} grows:", _row(up)), ("Their cross product stands at a right angle to both. Its length says how large a small piece is:", _row(normal))]


def normal_to(surface: list[Expr], at: list[Expr] | None = None) -> tuple:
    """The arrow at a right angle to a surface."""
    names = sorted({n for p in surface for n in letters(p)})
    normal, steps = _patch(surface, names)
    if at is None:
        return normal, steps, "", None
    if len(at) != 2:
        raise MathShapeError(f"This needs a value for {names[0]} and one for {names[1]}.")
    spot = dict(zip(names, _numbers(at)))
    here, normal = [_put(p, spot) for p in surface], [_put(p, spot) for p in normal]
    steps.append((f"Put in {names[0]} = {_say(at[0])} and {names[1]} = {_say(at[1])}.", _row(normal)))
    if all(map(is_zero, normal)):
        return normal, steps, "The arrow is 0 here, so the two letters give no direction at this place.", None
    flat = simplify(add(*(mul(p, sym(x)) for p, x in zip(normal, "xyz"))))
    level = simplify(add(*(mul(p, q) for p, q in zip(normal, here))))
    steps.append((f"The plane through {_place(here)} with this normal touches the surface:", ("rel", "=", tree_of(flat), tree_of(level))))
    return normal, steps, "", None


def _piece(surface: list[Expr], ranges: list[tuple]) -> tuple[Expr, list]:
    """How large a small piece of the surface is."""
    normal, steps = _patch(surface, [n for n, _, _ in vo._ranges(ranges)])
    size = vo._plain(fi._norm(normal), ranges)
    return size, [*steps, ("The length of this arrow:", tree_of(size))]


def surface_area(surface: list[Expr], ranges: list[tuple]) -> tuple:
    """The area of a bent surface."""
    size, steps = _piece(surface, ranges)
    out, how, note = vo._integral(size, ranges)
    return out, steps + how, note.split(" In another")[0], None


def over_surface(e: Expr, surface: list[Expr], ranges: list[tuple]) -> tuple:
    """A function, added up over a surface."""
    size, steps = _piece(surface, ranges)
    here = vo._in(e, dict(zip("xyz", surface)), ranges)
    whole = vo._in(mul(here, size), {}, ranges)
    out, how, note = vo._integral(whole, ranges)
    return out, [*steps, ("The function on the surface:", tree_of(here)), ("Multiply them.", tree_of(whole)), *how], note.split(" In another")[0], None


def _through(field: list[Expr], surface: list[Expr], ranges: list[tuple]) -> tuple:
    normal, steps = _patch(surface, [n for n, _, _ in vo._ranges(ranges)])
    here = [vo._in(p, dict(zip("xyz", surface)), ranges) for p in field]
    whole = vo._in(add(*(mul(p, q) for p, q in zip(here, normal))), {}, ranges)
    out, how, note = vo._integral(whole, ranges)
    return out, [*steps, ("The field on the surface:", _row(here)), ("The dot product of the field and the normal:", tree_of(whole)), *how], note.split(" In another")[0]


def _spatial(field: list[Expr]) -> list[Expr]:
    if len(field) != 3:
        raise MathShapeError("This needs a field with three parts, for space.", hint="In the plane, use fluxacross or circulation.")
    return field


def flux(field: list[Expr], surface: list[Expr], ranges: list[tuple]) -> tuple:
    """How much of a field flows through a surface."""
    out, steps, note = _through(_spatial(field), surface, ranges)
    return out, steps, " ".join(filter(None, [note, "What flows along the normal counts with a plus. For the other side, change the sign."])), None


def stokes(field: list[Expr], surface: list[Expr], ranges: list[tuple]) -> tuple:
    """The integral along the edge of a surface, from the curl on it. That's the theorem of Stokes."""
    turn = fi._swirl(_spatial(field))
    out, steps, note = _through(turn, surface, ranges)
    steps = [("The curl of the field:", _row(turn)), ("By Stokes' theorem, its flux through the surface is the integral along the edge.", None), *steps]
    about = "The field has places without a value. The theorem only works if none of them is on the surface." if fi._has_holes(field) else "Seen from the tip of the normal, the edge runs counterclockwise."
    return out, steps, " ".join(filter(None, [note, about])), None


# --- the Laplacian --------------------------------------------------------------------------------

def laplacian(e: Expr, at: list[Expr] | None = None) -> tuple:
    """The divergence of the gradient: whether a value lies above or below the values around it."""
    names = ["x", "y", "z"][:len(at) if at else 3 if "z" in letters(e) else 2]
    if "z" in letters(e) and len(names) < 3 or len(names) < 2 or at is not None and len(at) > 3:
        raise MathShapeError("The point needs a number for each letter.")
    slopes = [_slope(e, x) for x in names]
    seconds = [_slope(p, x) for p, x in zip(slopes, names)]
    out = fi._short(add(*seconds))
    steps = [("The gradient:", _row(slopes)), ("Each part gets the derivative for its own letter:", _row(seconds)), ("Add them.", tree_of(out))]
    if at is not None:
        out = _put(out, dict(zip(names, _numbers(at))))
        steps.append((f"Put in the point {_place(at)}.", tree_of(out)))
    if letters(out):
        return out, steps, "", None
    v = evalf(out)
    if abs(v) < 1e-12:
        note = "The value here is balanced with the values around it." if at is not None else f"This function is harmonic{', wherever it has a value' if fi._has_holes(slopes) else ''}: each value is the average of the values around it."
    else:
        note = f"The values around are {'higher' if v > 0 else 'lower'} on average."
    return out, steps, note, None


__all__ = ["circulation", "enclosed", "enclosed_corners", "flux", "flux_across", "flux_across_lines", "laplacian", "normal_to", "outflow", "over_surface", "stokes", "surface_area"]
