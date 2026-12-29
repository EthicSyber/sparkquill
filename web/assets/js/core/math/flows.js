/**
 * Flux and the theorems of Green, Stokes and Gauss: across a curve, through a
 * surface, and what the edge knows about the inside. Mirrors
 * src/sparkquill/mathkit/flows.py. Every function that is exported gives back
 * [value, steps, note, table]. A surface is a list of three formulas in two
 * letters. Its normal is the cross product of the two tangents, in the order
 * of the alphabet.
 */
import { MathDomainError, MathShapeError } from '../errors.js';
import { simplify } from './algebra.js';
import { TWO, add, div, evalf, has, letters, mul, neg, sameValue, sub, sym, treeOf } from './expr.js';
import { added, alongIt, axes, hasHoles, isStill, norm, onCurve, place, samePoint, short, sized, slopesOf, swirl, workOnLines } from './fields.js';
import { cross } from './matrix.js';
import { row, say } from './spans.js';
import { numbers, put, slope } from './surfaces.js';
import { callOf, checked, floatOf, inNew, integral, plain, signs, spaceOf } from './volumes.js';

const LEFT_TO_RIGHT = "Arrows that cross from left to right count with a plus. For a loop that runs counterclockwise, that's out of the inside.";

const told = (words) => [words, null];
const isRounded = (v) => typeof v === 'number';
const brief = (note) => note.split(' In another')[0];
const sentences = (...notes) => notes.filter(Boolean).join(' ');
/** a times b, part by part, and added. */
const dot = (a, b) => add(...a.map((p, i) => mul(p, b[i])));

// --- in the plane -------------------------------------------------------------

function flat(field) {
  if (field.length !== 2) throw new MathShapeError('This needs a field with two parts, for the plane.', { hint: 'In space, use flux with a surface.' });
  axes(field);
  return field;
}

/** How much of a field flows across a curve. */
export function fluxAcross(field, curve, r) {
  const [here, v] = alongIt(flat(field), sized(curve, 'A curve'), r);
  const side = [v[1], simplify(neg(v[0]))];
  const whole = onCurve(dot(here, side), [], [], r);
  const steps = [
    ['The field on the curve:', row(here)],
    ['The velocity along the curve:', row(v)],
    ['Turn it by a quarter to the right. This arrow points across the curve:', row(side)],
    ['The dot product of the field and this arrow:', treeOf(whole)],
    ['Integrate it over the time.', callOf(whole, r)],
  ];
  const [out, how, note] = added(whole, r);
  return [out, [...steps, ...how], sentences(note, LEFT_TO_RIGHT), null];
}

/** The same for straight ways from one point to the next. */
export function fluxAcrossLines(field, corners) {
  const [p, q] = flat(field);
  const turned = [simplify(neg(q)), p];
  const [out, steps, , table] = workOnLines(turned, corners);
  return [out, [['Turn the field by a quarter to the left. What crosses the way now points along it.', row(turned)], ...steps], LEFT_TO_RIGHT, table];
}

/** An area is never negative. The sign only says which way the edge runs. */
function asArea(value, steps, note) {
  let out = value;
  if ((isRounded(out) || !letters(out).length) && floatOf(out) < -1e-12) {
    out = isRounded(out) ? -out : simplify(neg(out));
    steps.push(['The edge runs clockwise, so change the sign.', isRounded(out) ? null : treeOf(out)]);
  }
  return [out, steps, note, null];
}

/** The area inside of a closed curve, from its edge alone. */
export function enclosed(curve, r) {
  if (curve.length !== 2) throw new MathShapeError('This needs a curve in the plane, with two parts.');
  const [t, a, b] = r;
  if (!curve.every((p) => sameValue(put(p, { [t]: a }), put(p, { [t]: b }))))
    throw new MathDomainError("This curve doesn't end where it starts, so there's no inside.");
  const v = slopesOf(curve, t);
  const whole = onCurve(div(sub(mul(curve[0], v[1]), mul(curve[1], v[0])), TWO), [], [], r);
  const steps = [
    ['The velocity along the curve:', row(v)],
    ["Half of x times y' minus y times x':", treeOf(whole)],
    ['Integrate it once around.', callOf(whole, r)],
  ];
  const [out, how, note] = added(whole, r);
  return asArea(out, [...steps, ...how], note);
}

/** The area of a polygon from its corners. */
export function enclosedCorners(points) {
  if (points.some((p) => p.length !== 2)) throw new MathShapeError('This needs points in the plane, with two parts.');
  const isClosed = points.length > 3 && points[0].every((p, i) => sameValue(p, points.at(-1)[i]));
  const corners = isClosed ? points.slice(0, -1) : points;
  if (corners.length < 3) throw new MathShapeError('This needs at least three corners.');
  const parts = [];
  const steps = corners.map((a, i) => {
    const b = corners[(i + 1) % corners.length];
    parts.push(simplify(sub(mul(a[0], b[1]), mul(b[0], a[1]))));
    const words = 'the first x times the second y, minus the second x times the first y';
    return told(`From ${place(a)} to ${place(b)}: ${words}. That gives ${say(parts.at(-1))}.`);
  });
  const out = simplify(div(add(...parts), TWO));
  steps.push(['Add them, and take half of it.', treeOf(out)]);
  return asArea(out, steps, '');
}

// --- the edge and the inside ----------------------------------------------------

/** Adds something up over a region or a solid, also in round coordinates. */
function inside(e, ranges, steps, field, about) {
  const [fresh, factor, , more] = spaceOf(ranges);
  const turned = inNew(e, fresh, ranges);
  if (turned.key !== e.key) more.push(["With the new letters, it's:", treeOf(turned)]);
  const [out, how, note] = integral(simplify(mul(turned, factor)), ranges);
  const warn = 'The field has places without a value. If one of them is inside, the edge tells something else.';
  return [out, [...steps, ...more, ...how], sentences(brief(note), signs(ranges), hasHoles(field) ? warn : about), null];
}

/** The integral of a field around a region, from the curl inside. That's the theorem of Green. */
export function circulation(field, ranges) {
  const [turn] = swirl(flat(field));
  if (ranges.length !== 2) throw new MathShapeError('A region in the plane needs two ranges.');
  const steps = [['The curl of the field:', treeOf(turn)], told("By Green's theorem, add it up over the region.")];
  return inside(turn, ranges, steps, field, "That's the integral along the edge, counterclockwise.");
}

/** How much flows out of a region or a solid, from the divergence inside. That's the theorem of Gauss. */
export function outflow(field, ranges) {
  const names = axes(field);
  if (ranges.length !== names.length) throw new MathShapeError('A field with two parts needs two ranges, and a field with three parts needs three.');
  const spread = short(add(...field.map((p, i) => slope(p, names[i]))));
  const [who, what, edge] = names.length === 2 ? ['Green', 'region', 'edge'] : ['Gauss', 'solid', 'surface'];
  const steps = [['The divergence of the field:', treeOf(spread)], told(`By ${who}'s theorem, add it up over the ${what}.`)];
  return inside(spread, ranges, steps, field, `That's what flows out across the whole ${edge}.`);
}

// --- surfaces with two letters ----------------------------------------------------

/** The normal arrow of a surface, and the steps to it. */
function patch(surface, names) {
  if (surface.length !== 3) throw new MathShapeError('A surface needs three parts, one for each coordinate.');
  if (names.length !== 2 || names[0] === names[1])
    throw new MathDomainError('A surface needs two letters.', { hint: 'An example: (r*cos(t), r*sin(t), r^2).' });
  const [u, v] = [...names].sort();
  const [along, up] = [slopesOf(surface, u), slopesOf(surface, v)];
  const normal = cross(along, up).map(short);
  const steps = [
    [`The arrow along the surface if only ${u} grows:`, row(along)],
    [`The one if only ${v} grows:`, row(up)],
    ['Their cross product stands at a right angle to both. Its length says how large a small piece is:', row(normal)],
  ];
  return [normal, steps];
}

/** The arrow at a right angle to a surface. */
export function normalTo(surface, at = null) {
  const names = [...new Set(surface.flatMap(letters))].sort();
  const [general, steps] = patch(surface, names);
  if (!at) return [general, steps, '', null];
  if (at.length !== 2) throw new MathShapeError(`This needs a value for ${names[0]} and one for ${names[1]}.`);
  const values = numbers(at);
  const spot = { [names[0]]: values[0], [names[1]]: values[1] };
  const here = surface.map((p) => put(p, spot));
  const normal = general.map((p) => put(p, spot));
  steps.push([`Put in ${names[0]} = ${say(at[0])} and ${names[1]} = ${say(at[1])}.`, row(normal)]);
  if (isStill(normal)) return [normal, steps, 'The arrow is 0 here, so the two letters give no direction at this place.', null];
  const left = simplify(dot(normal, ['x', 'y', 'z'].map(sym)));
  const right = simplify(dot(normal, here));
  steps.push([`The plane through ${place(here)} with this normal touches the surface:`, ['rel', '=', treeOf(left), treeOf(right)]]);
  return [normal, steps, '', null];
}

const lettersOf = (ranges) => checked(ranges).map(([n]) => n);
const onSurface = (e, surface, ranges) => inNew(e, { x: surface[0], y: surface[1], z: surface[2] }, ranges);

/** How large a small piece of the surface is. */
function pieceOf(surface, ranges) {
  const [normal, steps] = patch(surface, lettersOf(ranges));
  const size = plain(norm(normal), ranges);
  return [size, [...steps, ['The length of this arrow:', treeOf(size)]]];
}

/** The area of a bent surface. */
export function surfaceArea(surface, ranges) {
  const [size, steps] = pieceOf(surface, ranges);
  const [out, how, note] = integral(size, ranges);
  return [out, [...steps, ...how], brief(note), null];
}

/** A function, added up over a surface. */
export function overSurface(e, surface, ranges) {
  const [size, steps] = pieceOf(surface, ranges);
  const here = onSurface(e, surface, ranges);
  const whole = inNew(mul(here, size), {}, ranges);
  const [out, how, note] = integral(whole, ranges);
  return [out, [...steps, ['The function on the surface:', treeOf(here)], ['Multiply them.', treeOf(whole)], ...how], brief(note), null];
}

function through(field, surface, ranges) {
  const [normal, steps] = patch(surface, lettersOf(ranges));
  const here = field.map((p) => onSurface(p, surface, ranges));
  const whole = inNew(dot(here, normal), {}, ranges);
  const [out, how, note] = integral(whole, ranges);
  steps.push(['The field on the surface:', row(here)], ['The dot product of the field and the normal:', treeOf(whole)], ...how);
  return [out, steps, brief(note)];
}

function spatial(field) {
  if (field.length !== 3) throw new MathShapeError('This needs a field with three parts, for space.', { hint: 'In the plane, use fluxacross or circulation.' });
  return field;
}

/** How much of a field flows through a surface. */
export function flux(field, surface, ranges) {
  const [out, steps, note] = through(spatial(field), surface, ranges);
  return [out, steps, sentences(note, 'What flows along the normal counts with a plus. For the other side, change the sign.'), null];
}

/** The integral along the edge of a surface, from the curl on it. That's the theorem of Stokes. */
export function stokes(field, surface, ranges) {
  const turn = swirl(spatial(field));
  const [out, how, note] = through(turn, surface, ranges);
  const steps = [['The curl of the field:', row(turn)], told("By Stokes' theorem, its flux through the surface is the integral along the edge."), ...how];
  const about = hasHoles(field)
    ? 'The field has places without a value. The theorem only works if none of them is on the surface.'
    : 'Seen from the tip of the normal, the edge runs counterclockwise.';
  return [out, steps, sentences(note, about), null];
}

// --- the Laplacian --------------------------------------------------------------

function aboutAverage(v, at, slopes) {
  if (Math.abs(v) >= 1e-12) return `The values around are ${v > 0 ? 'higher' : 'lower'} on average.`;
  if (at) return 'The value here is balanced with the values around it.';
  return `This function is harmonic${hasHoles(slopes) ? ', wherever it has a value' : ''}: each value is the average of the values around it.`;
}

/** The divergence of the gradient: whether a value lies above or below the values around it. */
export function laplacian(e, at = null) {
  const names = ['x', 'y', 'z'].slice(0, at ? at.length : has(e, 'z') ? 3 : 2);
  if ((has(e, 'z') && names.length < 3) || names.length < 2 || at?.length > 3) throw new MathShapeError('The point needs a number for each letter.');
  const slopes = names.map((x) => slope(e, x));
  const seconds = slopes.map((p, i) => slope(p, names[i]));
  let out = short(add(...seconds));
  const steps = [
    ['The gradient:', row(slopes)],
    ['Each part gets the derivative for its own letter:', row(seconds)],
    ['Add them.', treeOf(out)],
  ];
  if (at) {
    out = put(out, samePoint(at, names));
    steps.push([`Put in the point ${place(at)}.`, treeOf(out)]);
  }
  return [out, steps, letters(out).length ? '' : aboutAverage(evalf(out), at, slopes), null];
}
