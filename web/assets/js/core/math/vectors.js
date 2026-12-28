/**
 * Vectors, polar coordinates, and complex numbers in polar form, with the
 * steps. Mirrors src/sparkquill/mathkit/vectors.py. Angles are exact where they
 * are a neat part of a turn. The functions that tools call give back
 * [value, steps, note, table].
 */
import { MathDomainError, MathLimitError, MathShapeError, MathUnsolvedError } from '../errors.js';
import { Solutions, coefficients, complexTree, numberTree, simplify } from './algebra.js';
// prettier-ignore
import { Expr, HALF, I, PI, TWO, add, decimal, div, evalf, expand, fn, has, isInt, isNum, isZero, letters, mul, neg, num, partsOf, power, sub, sym, treeOf, walk } from './expr.js';
import * as mx from './matrix.js';
import { toText } from './syntax.js';

const MAX_ROOTS = 24;
const MAX_POWER = 200;
const NO_DIRECTION = 'The zero vector has no direction.';

const say = (e) => toText(treeOf(e));
const equal = (left, right) => ['rel', '=', left, right];
const inDegrees = (angle) => simplify(div(mul(num(180), angle), PI));
const about = (v) => decimal(v, 8);
const isNeat = (angle) => isNum(simplify(div(angle, PI)));
const aboutOr = (angle) => (isInt(inDegrees(angle)) ? '' : 'about ');

function degrees(angle) {
  const size = inDegrees(angle);
  return `${isInt(size) ? say(size) : about(evalf(size))}°`;
}

function angleTree(angle) {
  const size = inDegrees(angle);
  const t = isNum(size) ? treeOf(size) : numberTree(about(evalf(size)));
  return t[0] === 'neg' ? ['neg', ['deg', t[1]]] : ['deg', t];
}

function ordinal(n) {
  const end = n % 100 > 10 && n % 100 < 14 ? 'th' : (['th', 'st', 'nd', 'rd'][n % 10] ?? 'th');
  return `${n}${end}`;
}

// --- vectors ----------------------------------------------------------------

const joined = (kind, trees) => (trees.length > 1 ? [kind, ...trees] : trees[0]);
const isReal = (...vs) => !vs.some((v) => v.some((e) => has(e, '#i')));

export function lengthTree(a) {
  const squares = a.map((v) => ['pow', treeOf(v), ['num', '2']]);
  return ['call', 'sqrt', joined('add', squares)];
}

export function lengthOf(a) {
  const size = simplify(mx.norm(a));
  if (isZero(size)) throw new MathDomainError(NO_DIRECTION);
  return size;
}

export function length(given) {
  const a = mx.vector(given);
  const steps = isReal(a) ? [['Square each part, add the squares and take the root.', lengthTree(a)]] : [];
  return [mx.norm(a), steps, '', null];
}

export function unit(given) {
  const a = mx.vector(given);
  const size = lengthOf(a);
  const first = ['This is the length.', lengthTree(a)];
  return [a.map((v) => simplify(div(v, size))), isReal(a) ? [first, [`Divide each part by ${say(size)}.`, null]] : [], '', null];
}

export const dotTree = (a, b) =>
  joined(
    'add',
    a.map((x, i) => ['mul', treeOf(x), treeOf(b[i])]),
  );

function signNote(a, b, out) {
  if (letters(add(out, ...a, ...b)).length || !isReal(a, b)) return '';
  if (isZero(out)) return a.every(isZero) || b.every(isZero) ? '' : 'It is 0, so the vectors are perpendicular.';
  if (evalf(out) > 0) return 'It is positive, so the angle between them is less than 90°.';
  return 'It is negative, so the angle between them is more than 90°.';
}

export function dot(p, q) {
  const [a, b] = [mx.vector(p), mx.vector(q)];
  const out = mx.dot(a, b);
  return [out, [['Multiply the parts that belong together, and add.', dotTree(a, b)]], signNote(a, b, out), null];
}

/** The angle between two vectors. */
export function between(v, w) {
  const [a, b] = [mx.vector(v), mx.vector(w)];
  const over = mx.dot(a, b);
  const [p, q] = [lengthOf(a), lengthOf(b)];
  const out = fn('acos', simplify(div(over, mul(p, q))));
  if (letters(out).length || !isReal(a, b)) return [out, [], '', null];
  const under = [p, q].filter((e) => e.key !== '1').map(treeOf);
  const steps = [
    ['Multiply the parts that belong together, and add. That is the dot product.', equal(dotTree(a, b), treeOf(over))],
    [`The lengths are ${say(p)} and ${say(q)}.`, null],
    ['The dot product, divided by both lengths, is the cosine of the angle.', ['div', treeOf(over), under.length ? joined('mul', under) : ['num', '1']]],
  ];
  return [out, steps, `In degrees, it is ${aboutOr(out)}${degrees(out)}.`, null];
}

/** The part of one vector along another. */
export function shadow(v, w) {
  const [a, b] = [mx.vector(v), mx.vector(w)];
  const size = mx.dot(b, b);
  if (isZero(size)) throw new MathDomainError(NO_DIRECTION);
  const over = mx.dot(a, b);
  const c = simplify(div(over, size));
  const steps = [
    ['This is the dot product of both.', equal(dotTree(a, b), treeOf(over))],
    ['This is the dot product of the second one with itself.', equal(dotTree(b, b), treeOf(size))],
    [`Divide them, and multiply the second vector by the result, ${say(c)}.`, ['div', treeOf(over), treeOf(size)]],
  ];
  return [b.map((x) => simplify(mul(c, x))), steps, '', null];
}

// --- polar coordinates ------------------------------------------------------

/** The same angle as a fraction of pi, when it is one. The size of a turn that isn't is never this close to a fraction. */
function neat(angle) {
  const part = evalf(angle) / Math.PI;
  for (let q = 1; q <= 360; q += 1) {
    const p = Math.floor(part * q + 0.5);
    if (Math.abs(part - p / q) < 1e-12) return mul(num(p), num(1, q), PI);
  }
  return angle;
}

/** The direction of a point, more than minus half a turn and up to half a turn. */
export function angleOf(x, y) {
  if (letters(add(x, y)).length || has(x, '#i') || has(y, '#i')) throw new MathDomainError('This needs a number.');
  if (isZero(x) && isZero(y)) throw new MathDomainError('0 has no angle.');
  if (isZero(x)) return mul(num(evalf(y) > 0 ? 1 : -1, 2), PI);
  let t = fn('atan', simplify(div(y, x)));
  if (evalf(x) < 0) t = simplify(add(t, evalf(y) >= 0 || isZero(y) ? PI : neg(PI)));
  return isNum(x) && isNum(y) ? t : neat(t);
}

/** Both coordinates of a point or a complex number, and whether it was a number. */
function placeOf(z) {
  if (z instanceof Expr) return [...partsOf(z).map(simplify), true];
  if (!Array.isArray(z) || typeof z[0] === 'string') {
    throw new MathShapeError('This needs a complex number or a point.', { hint: 'Two examples: polar(1 + i) and polar([1, 1]).' });
  }
  if (mx.vector(z).length !== 2) throw new MathShapeError('A point in the plane has two coordinates.');
  return [...z.map(simplify), false];
}

const hasTrig = (e) => walk(e).some((f) => f.kind === 'f' && ['sin', 'cos', 'tan'].includes(f.name));

function distance(x, y) {
  const size = simplify(power(expand(add(mul(x, x), mul(y, y))), HALF));
  if (hasTrig(x) || hasTrig(y)) {
    // such as sqrt(cos(20°)^2 + sin(20°)^2)
    const square = evalf(size) ** 2;
    const near = num(Math.floor(square * 720 + 0.5), 720);
    if (Math.abs(evalf(near) - square) < 1e-12 * Math.max(1, square)) return power(near, HALF);
  }
  return size;
}

function polarTree(size, angle) {
  const a = angleTree(angle);
  const turn = ['add', ['call', 'cos', a], ['mul', ['const', 'i'], ['call', 'sin', a]]];
  return size.key === '1' ? turn : ['mul', treeOf(size), turn];
}

/** The steps to the angle of a point. */
function wayTo(x, y, angle) {
  if (isZero(x) || isZero(y)) {
    let side = evalf(y) > 0 ? 'straight above' : 'straight below';
    if (isZero(y)) side = evalf(x) > 0 ? 'to the right of' : 'to the left of';
    return [[`It is ${side} 0, so the angle is ${degrees(angle)}.`, null]];
  }
  const slope = simplify(div(y, x));
  const first = degrees(neat(fn('atan', slope)));
  const start = ['The tangent of the angle is the second part, divided by the first.', ['div', treeOf(y), treeOf(x)]];
  if (evalf(x) > 0) return [start, [`The inverse tangent gives ${first}. The point is to the right of 0, so that is the angle.`, null]];
  const turn = evalf(y) > 0 ? 'Add' : 'Take away';
  return [start, [`The inverse tangent gives ${first}. But the point is to the left of 0. ${turn} 180°: ${degrees(angle)}.`, null]];
}

export function toPolar(z) {
  const [x, y, isNumber] = placeOf(z);
  const angle = angleOf(x, y);
  const size = distance(x, y);
  const steps = [['The distance from 0 comes from the theorem of Pythagoras.', lengthTree([x, y])], ...wayTo(x, y, angle)];
  if (isNumber) steps.push(['This is the number in polar form.', polarTree(size, angle)]);
  const more = evalf(angle) < 0 ? ` The same direction is ${degrees(add(angle, mul(TWO, PI)))}.` : '';
  return [[size, angle], steps, `The distance from 0, then the angle in radians. In degrees, it is ${aboutOr(angle)}${degrees(angle)}.${more}`, null];
}

export function fromPolar(far, turn) {
  if (![far, turn].every((e) => e instanceof Expr && !has(e, '#i'))) {
    throw new MathShapeError('This needs a distance and an angle.', { hint: 'An example: frompolar(2, 60°).' });
  }
  const [size, angle] = [simplify(far), simplify(turn)];
  const a = letters(angle).length ? treeOf(angle) : angleTree(angle);
  const steps = [
    ['The way across is the distance times the cosine of the angle.', ['mul', treeOf(size), ['call', 'cos', a]]],
    ['The way up is the distance times the sine of the angle.', ['mul', treeOf(size), ['call', 'sin', a]]],
  ];
  const notes = [];
  if (!letters(size).length && evalf(size) < 0) notes.push('The distance is negative, so the point is on the other side of 0.');
  if (isNum(angle) && !isZero(angle)) notes.push(`Without the sign °, the angle is in radians: ${say(angle)} is about ${degrees(angle)}.`);
  return [['cos', 'sin'].map((name) => simplify(mul(size, fn(name, angle)))), steps, notes.join(' '), null];
}

// --- powers and roots of complex numbers ------------------------------------

const turned = (size, angle) => simplify(add(mul(size, fn('cos', angle)), mul(size, fn('sin', angle), I)));
const sizeAndAngle = (size, angle) => [`The size is ${say(size)} and the angle is ${degrees(angle)}.`, polarTree(size, angle)];

function start(z) {
  if (!(z instanceof Expr)) throw new MathShapeError('This needs a complex number.');
  const [x, y] = placeOf(z);
  const angle = angleOf(x, y);
  return { x, y, angle, size: distance(x, y) };
}

function whole(n, low, high, what) {
  if (!(n instanceof Expr) || !isInt(n)) throw new MathDomainError('This needs a whole number.', { hint: 'Only whole numbers work here.' });
  const k = n.args[0].n;
  if (k < low || k > high) throw new MathLimitError(`${what} goes from ${low} to ${high} here.`);
  return Number(k);
}

/** The same direction from 0 up to a full turn. */
function lessTurns(angle) {
  const turns = simplify(div(angle, mul(TWO, PI)));
  const count = isNum(turns) ? Number(turns.args[0].floor()) : Math.floor(evalf(turns));
  return simplify(sub(angle, mul(num(2 * count), PI)));
}

/** De Moivre's formula. */
export function toPower(z, n) {
  const { x, y, size, angle } = start(z);
  const k = whole(n, -MAX_POWER, MAX_POWER, 'The power');
  const [big, far] = [simplify(power(size, num(k))), simplify(mul(num(k), angle))];
  const rest = lessTurns(far);
  const same = rest.key === far.key ? '' : ` That is the same direction as ${degrees(rest)}.`;
  const value = isNeat(angle) ? turned(big, rest) : simplify(expand(power(add(x, mul(y, I)), num(k))));
  const steps = [
    sizeAndAngle(size, angle),
    [`The size gets the power ${k}.`, equal(['pow', treeOf(size), treeOf(num(k))], treeOf(big))],
    [`The angle is taken ${k} times: ${degrees(far)}.${same}`, polarTree(big, rest)],
  ];
  return [value, steps, '', null];
}

/** One root without an angle in it, if there is one: a square root, or one with fractions as its parts. */
function shortRoot({ x, y, size }, angle, n) {
  if (isNum(x) && isNum(y)) {
    const [r, t] = [evalf(size) ** (1 / n), evalf(angle) / n];
    const { key } = expand(add(x, mul(y, I)));
    for (let d = 1; d <= 12; d += 1) {
      const [a, b] = [r * Math.cos(t), r * Math.sin(t)].map((v) => num(Math.floor(v * d + 0.5), d));
      const w = add(a, mul(b, I));
      if (expand(power(w, num(n))).key === key) return w;
    }
  }
  if (n > 2) return null;
  const [a, b] = [add(size, x), sub(size, x)].map((e) => simplify(power(simplify(div(e, TWO)), HALF)));
  return add(mul(num(evalf(angle) > Math.PI ? -1 : 1), a), mul(b, I));
}

/** Every solution of `w^n = z`. */
export function roots(z, n) {
  const out = new Solutions('z');
  out.every = true;
  if (z instanceof Expr && !letters(z).length && isZero(z)) {
    out.exact = [num(0)];
    return [out, [], '0 is the only number with one root.', null];
  }
  const from = start(z);
  const k = whole(n, 2, MAX_ROOTS, 'The order of a root');
  const angle = lessTurns(from.angle);
  const small = simplify(power(from.size, num(1, k)));
  const part = simplify(div(angle, num(k)));
  const step = div(mul(TWO, PI), num(k));
  const turns = Array.from({ length: k }, (_, j) => mul(num(j), step));
  const angles = turns.map((t) => simplify(add(part, t)));
  const short = isNeat(angle) ? null : shortRoot(from, angle, k);
  if (isNeat(angle)) out.exact = angles.map((a) => turned(small, a));
  else if (short) out.exact = turns.map((t) => simplify(expand(mul(short, turned(num(1), t)))));
  const r = evalf(small);
  const flat = (v) => (Math.abs(v) < 1e-12 * r ? 0 : v);
  const spots = angles.map((a) => [flat(r * Math.cos(evalf(a))), flat(r * Math.sin(evalf(a)))]);
  if (!out.exact.length) out.complex = spots;
  const steps = [
    sizeAndAngle(from.size, angle),
    [`The ${ordinal(k)} root of the size is the size of every root.`, treeOf(small)],
    [`Divide the angle by ${k}: ${degrees(part)}. That is the angle of the first root.`, null],
    [`The next ones follow at equal steps of 360°/${k} = ${degrees(step)}.`, null],
  ];
  const rows = angles.map((a, j) => [degrees(a), toText(spots[j][1] ? complexTree(...spots[j]) : numberTree(about(spots[j][0])))]);
  const note = k === 2 ? 'They lie opposite each other.' : `They are the corners of a regular shape with ${k} sides, around 0.`;
  return [out, steps, note, { head: ['angle', 'root'], rows }];
}

/** The solutions of `z^n = c` with an `i` in it. Null for an equation without `i`, which `solve` takes. */
export function solveComplex(left, right, letter) {
  const f = simplify(sub(left, right));
  if (!has(f, '#i')) return null;
  const x = letter ?? letters(f)[0] ?? '';
  const p = letters(f).join() === x ? coefficients(f, x) : null;
  if (!p || p.length < 2 || p.slice(1, -1).some((c) => !isZero(c))) {
    throw new MathUnsolvedError('SparkQuill solves an equation with i in it only if there is one power of one letter.', {
      hint: 'Write it as a power of one letter, such as z^3 = 8i, or use roots, as in roots(3 + 4i, 2).',
    });
  }
  const n = p.length - 1;
  const value = simplify(div(neg(p[0]), p[n]));
  const alone = equal(treeOf(power(sym(x), num(n))), treeOf(value));
  const isThere = JSON.stringify(alone) === JSON.stringify(equal(treeOf(left), treeOf(right)));
  const first = isThere ? [] : [[`Get ${say(power(sym(x), num(n)))} on its own.`, alone]];
  if (n === 1) {
    const out = new Solutions(x);
    out.exact = [value];
    out.every = true;
    return [out, first, '', null];
  }
  const [out, steps, note, table] = roots(value, num(n));
  out.letter = x;
  return [out, [...first, ...steps], note, table];
}
