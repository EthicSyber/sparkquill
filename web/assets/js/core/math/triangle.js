/**
 * A triangle from any three of its parts: the law of sines, the law of cosines
 * and Heron's formula, with the steps. Mirrors
 * src/sparkquill/mathkit/triangle.py. The sides are a, b and c, and the angles
 * A, B and C are across from them. Sides stay exact, and an angle that has no
 * exact size is given in degrees as a decimal. Every function gives back
 * [value, steps, note, table].
 */
import { MathDomainError, MathShapeError, MathSyntaxError } from '../errors.js';
import { simplify } from './algebra.js';
// prettier-ignore
import { Expr, HALF, PI, TWO, add, decimal, div, evalf, expand, fn, has, isInt, isNum, letters, mul, num, power, sub, treeOf } from './expr.js';
import { toText } from './syntax.js';

export const SIDES = ['a', 'b', 'c'];
export const ANGLES = ['A', 'B', 'C'];
export const HOW = 'Name them, as in triangle(a = 5, b = 7, C = 60°). Angle A is across from side a, and so on.';
const NO_SIDES = 'No triangle has those sides: the two shorter ones must be longer than the third together.';
const CORNERS = [0, 1, 2];

/** 1, 0 or -1. Exact for fractions, and with a little room for everything else. */
function sign(e) {
  const s = simplify(e);
  const v = evalf(s);
  return !isNum(s) && Math.abs(v) < 1e-10 ? 0 : Math.sign(v);
}

const say = (e) => toText(treeOf(e));
const inDegrees = (angle) => simplify(div(mul(num(180), angle), PI));
const about = (e) => decimal(evalf(e), 8);
const squared = (t) => ['pow', t, ['num', '2']];
const equal = (left, right) => ['rel', '=', left, right];
const named = (name) => ['sym', name];
const call = (name, t) => ['call', name, t];
const minus = (t) => ['neg', t];
const swapped = (list, k, v) => list.map((x, i) => (i === k ? v : x));
const others = (k) => CORNERS.filter((i) => i !== k);

function degrees(angle) {
  const size = inDegrees(angle);
  return `${isInt(size) ? say(size) : about(size)}°`;
}

function angleTree(angle) {
  const size = inDegrees(angle);
  return isNum(size) ? ['deg', treeOf(size)] : treeOf(angle);
}

function numberOf(v, what) {
  if (!(v instanceof Expr) || letters(v).length || has(v, '#i') || has(v, '#inf')) throw new MathDomainError(`${what} needs a number.`);
  return simplify(v);
}

function checkSide(given, name) {
  const v = numberOf(given, name ? `The side ${name}` : 'A side');
  if (sign(v) <= 0) throw new MathDomainError('A side of a triangle must be longer than 0.');
  return v;
}

function checkAngle(given, name) {
  const v = numberOf(given, `The angle ${name}`);
  if (sign(v) <= 0) throw new MathDomainError('An angle of a triangle must be larger than 0°.');
  if (sign(sub(PI, v)) <= 0) {
    const hint = isNum(v) ? { hint: `Without the sign °, a number is in radians. Did you mean ${name} = ${say(v)}°?` } : {};
    throw new MathDomainError('An angle of a triangle must be smaller than 180°.', hint);
  }
  return v;
}

/** The place of the longest side, the first one if there are several. */
function longest(sides) {
  const sizes = sides.map((x) => evalf(x));
  return sizes.indexOf(Math.max(...sizes));
}

function checkSides(sides) {
  if (sign(sub(add(...sides), mul(TWO, sides[longest(sides)]))) <= 0) throw new MathDomainError(NO_SIDES);
}

/** The cosine of the angle across from side k. */
function cosineAt(sides, k) {
  const [q, r] = others(k).map((n) => sides[n]);
  return simplify(div(sub(add(power(q, TWO), power(r, TWO)), power(sides[k], TWO)), mul(TWO, q, r)));
}

const asDegrees = (cosine) => `${decimal(Math.acos(Math.max(-1, Math.min(1, evalf(cosine)))) * (180 / Math.PI), 8)}°`;

function kindOf(sides) {
  const square = sign(sub(add(...sides.map((x) => power(x, TWO))), mul(TWO, power(sides[longest(sides)], TWO))));
  if (square === 0) return 'right';
  return square > 0 ? 'acute' : 'obtuse';
}

/** The area from the sides, and the steps. */
function heron(sides) {
  const half = simplify(div(add(...sides), TWO));
  const area = simplify(power(expand(mul(half, ...sides.map((x) => sub(half, x)))), HALF));
  const line = call('sqrt', ['mul', treeOf(half), ...sides.map((x) => ['add', treeOf(half), minus(treeOf(x))])]);
  const steps = [
    [`Half of the perimeter is ${say(half)}. Heron's formula gives the area.`, line],
    ['That is the area.', treeOf(area)],
  ];
  return { half, area, steps };
}

function lawOfCosines(sides, k) {
  const [p, q, r] = [k, ...others(k)].map((n) => treeOf(sides[n]));
  return equal(call('cos', named(ANGLES[k])), ['div', ['add', squared(q), squared(r), minus(squared(p))], ['mul', ['num', '2'], q, r]]);
}

/** The area and the angles of a triangle from its three sides. */
export function fromSides(values) {
  const sides = values.map((v) => checkSide(v, ''));
  checkSides(sides);
  const sizes = CORNERS.map((k) => asDegrees(cosineAt(sides, k)));
  const big = longest(sides);
  const [i, j] = others(big);
  const { area, steps } = heron(sides);
  return [
    area,
    [
      [`The largest angle is across from the longest side. The law of cosines gives ${ANGLES[big]} = ${sizes[big]}.`, lawOfCosines(sides, big)],
      [`In the same way, ${ANGLES[i]} = ${sizes[i]}.`, lawOfCosines(sides, i)],
      [`The angles make 180° together, so ${ANGLES[j]} = ${sizes[j]}.`, null],
      ...steps,
    ],
    `That is the area. The triangle is ${kindOf(sides)}. Angle A is across from the first side.`,
    { head: ['angle', 'size'], rows: CORNERS.map((k) => [ANGLES[k], sizes[k]]) },
  ];
}

/** The lines of the law of sines: a side from its angle, and the sine of an angle from its side. */
const sineOver = (known, top, below) => ['div', ['mul', treeOf(known), call('sin', angleTree(top))], below];

function tableOf(found) {
  const row = (name, pick) => [name, ...found.map(pick)];
  return {
    head: found.length === 1 ? ['part', 'size'] : ['part', 'first triangle', 'second triangle'],
    rows: [
      ...SIDES.map((name, k) => row(name, (t) => about(t.sides[k]))),
      ...ANGLES.map((name, k) => row(name, (t) => t.angles[k])),
      row('area', (t) => about(t.area)),
    ],
  };
}

function areaOf(sides, angle, k) {
  const [p, q] = others(k).map((n) => sides[n]);
  return simplify(mul(HALF, p, q, fn('sin', angle)));
}

/** Every angle in degrees: the one that is known, and the others from the sides. */
const sizesOf = (sides, angle, k) => CORNERS.map((n) => (n === k ? degrees(angle) : asDegrees(cosineAt(sides, n))));

/** Two sides and the angle between them. */
function twoSidesAndBetween(given, angles, k) {
  const [i, j] = others(k);
  const [p, q, angle] = [given[i], given[j], angles[k]];
  const third = simplify(power(simplify(sub(add(power(p, TWO), power(q, TWO)), mul(TWO, p, q, fn('cos', angle)))), HALF));
  const sides = swapped(given, k, third);
  const [tp, tq] = [treeOf(p), treeOf(q)];
  const line = ['add', squared(tp), squared(tq), minus(['mul', ['num', '2'], tp, tq, call('cos', angleTree(angle))])];
  const sizes = sizesOf(sides, angle, k);
  const [small, last] = evalf(p) <= evalf(q) ? [i, j] : [j, i];
  const steps = [
    [`You know two sides and the angle between them. The law of cosines gives ${SIDES[k]}.`, equal(squared(named(SIDES[k])), line)],
    [isNum(third) ? 'Take the root.' : `Take the root. ${SIDES[k]} is about ${about(third)}.`, equal(named(SIDES[k]), treeOf(third))],
    [
      `The law of sines gives the smaller one of the other angles, which can't be obtuse: ${ANGLES[small]} = ${sizes[small]}.`,
      equal(call('sin', named(ANGLES[small])), sineOver(sides[small], angle, treeOf(third))),
    ],
    [`The angles make 180° together, so ${ANGLES[last]} = ${sizes[last]}.`, null],
  ];
  return [[{ sides, angles: sizes, area: areaOf(sides, angle, k) }], steps];
}

/** Two angles and one side. */
function oneSide(given, known, k) {
  const missing = known.findIndex((x) => !x);
  const third = simplify(sub(PI, add(...others(missing).map((n) => known[n]))));
  if (sign(third) <= 0) throw new MathDomainError('No triangle has those angles: together, two of them must be less than 180°.');
  const angles = swapped(known, missing, third);
  const sides = [...given];
  const steps = [[`The angles make 180° together, so ${ANGLES[missing]} = ${degrees(third)}.`, null]];
  for (const n of others(k)) {
    sides[n] = simplify(div(mul(sides[k], fn('sin', angles[n])), fn('sin', angles[k])));
    const line = equal(named(SIDES[n]), sineOver(sides[k], angles[n], call('sin', angleTree(angles[k]))));
    steps.push([`The law of sines gives ${SIDES[n]} = ${about(sides[n])}.`, line]);
  }
  return [[{ sides, angles: angles.map(degrees), area: areaOf(sides, angles[k], k) }], steps];
}

/** Two sides and an angle that is across from one of them: none, one or two triangles. */
function sideAcross(given, angles, k) {
  const q = others(k).find((n) => given[n]);
  const r = 3 - k - q;
  const [p, other, angle] = [given[k], given[q], angles[k]];
  const height = simplify(mul(other, fn('sin', angle)));
  const room = sign(sub(p, height));
  if (room < 0) {
    const size = about(div(height, p));
    throw new MathDomainError(`There is no such triangle: the sine of ${ANGLES[q]} would be ${size}, and no sine is more than 1.`);
  }
  const foot = mul(other, fn('cos', angle));
  const gap = power(simplify(sub(power(p, TWO), power(height, TWO))), HALF);
  const thirds = (room === 0 ? [foot] : [add(foot, gap), sub(foot, gap)]).map((x) => simplify(x)).filter((x) => sign(x) > 0);
  if (!thirds.length) {
    throw new MathDomainError(`There is no such triangle: across from an angle of ${degrees(angle)}, ${SIDES[k]} must be the longest side.`);
  }
  const found = thirds.map((x) => {
    const sides = swapped(given, r, x);
    return { sides, angles: sizesOf(sides, angle, k), area: areaOf(sides, angle, k) };
  });
  const [first, second] = found.map((t) => t.angles[q]);
  let words = `So ${ANGLES[q]} = ${first}. The other angle with this sine, 180° minus this one, leaves no room for ${ANGLES[r]}.`;
  if (second) words = `Two angles have this sine: ${first} and ${second}. Both leave room for ${ANGLES[r]}, so there are two triangles.`;
  else if (room === 0) words = `The sine is 1, so ${ANGLES[q]} is a right angle.`;
  const steps = [
    [
      `The angle ${ANGLES[k]} is across from ${SIDES[k]}. The law of sines gives the sine of ${ANGLES[q]}.`,
      equal(call('sin', named(ANGLES[q])), sineOver(other, angle, treeOf(p))),
    ],
    [words, null],
    ...found.map((t) => [
      `The rest of 180° is ${ANGLES[r]} = ${t.angles[r]}, and ${SIDES[r]} is about ${about(t.sides[r])}.`,
      equal(named(SIDES[r]), treeOf(t.sides[r])),
    ]),
  ];
  return [found, steps];
}

/** A triangle from three named parts, such as a = 5, b = 7 and C = pi/3, as [name, value] pairs. */
export function fromParts(given) {
  const known = new Map();
  for (const [name, v] of given) {
    if (known.has(name)) throw new MathSyntaxError(`${name} is given twice.`);
    known.set(name, SIDES.includes(name) ? checkSide(v, name) : checkAngle(v, name));
  }
  if (known.size !== 3) throw new MathShapeError('A triangle needs three parts.', { hint: HOW });
  const [sides, angles] = [SIDES, ANGLES].map((names) => names.map((n) => known.get(n) ?? null));
  const count = sides.filter(Boolean).length;
  if (!count) {
    throw new MathDomainError('Three angles only give the shape of a triangle, and not its size.', { hint: 'Give at least one side.' });
  }
  if (count === 3) return fromSides(sides);
  let solve = oneSide;
  let k = sides.findIndex(Boolean);
  if (count === 2) {
    k = angles.findIndex(Boolean);
    solve = sides[k] ? sideAcross : twoSidesAndBetween;
  }
  const [found, steps] = solve(sides, angles, k);
  const values = found.map((t) => t.sides);
  if (values.length === 1) {
    return [values[0], steps, `Those are the sides a, b and c. The triangle is ${kindOf(values[0])}.`, tableOf(found)];
  }
  return [values, steps, 'Two triangles have these parts. Those are the sides a, b and c of each.', tableOf(found)];
}

/** The radius of the circle through the three corners. */
export function around(values) {
  const sides = values.map((v) => checkSide(v, ''));
  checkSides(sides);
  const { area, steps } = heron(sides);
  const line = ['div', ['mul', ...sides.map((x) => treeOf(x))], ['mul', ['num', '4'], treeOf(area)]];
  return [
    simplify(div(mul(...sides), mul(num(4), area))),
    [...steps, ['Multiply the sides, and divide by four times the area.', line]],
    'Each side, divided by the sine of the angle across from it, is twice this radius.',
    null,
  ];
}

/** The radius of the circle that touches the three sides from inside. */
export function inside(values) {
  const sides = values.map((v) => checkSide(v, ''));
  checkSides(sides);
  const { half, area, steps } = heron(sides);
  return [
    simplify(div(area, half)),
    [...steps, ['Divide the area by half of the perimeter.', ['div', treeOf(area), treeOf(half)]]],
    'The center of this circle is where the lines that halve the angles meet.',
    null,
  ];
}
