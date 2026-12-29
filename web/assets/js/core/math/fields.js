/**
 * Curves and fields of arrows: speed, length, bends, integrals along a curve,
 * the function behind a field, divergence and curl. Mirrors
 * src/sparkquill/mathkit/fields.py. Every function that is exported gives back
 * [value, steps, note, table]. A curve is a list of two or three formulas in
 * one letter, and a field is one in x, y and z.
 */
import { MathConvergenceError, MathDomainError, MathError, MathLimitError, MathShapeError, MathUnsolvedError } from '../errors.js';
import { factor, onlyThese, simplify } from './algebra.js';
// prettier-ignore
import { HALF, ONE, TWO, ZERO, add, compileReal, div, evalf, expand, fn, has, isInt, isNum, isZero, letters, mul, num, power, sameValue, splitCoef, sub, subs, sym, treeOf, walk } from './expr.js';
import { integrate } from './integrals.js';
import { cross } from './matrix.js';
import { shown } from './peaks.js';
import { row, say } from './spans.js';
import { numbers, put, slope } from './surfaces.js';
import { callOf, floatOf, inNew, integral, plain, show } from './volumes.js';

const NAMES = ['x', 'y', 'z'];
const MAX_STEPS = 1000;
const NOT_FOUND = "SparkQuill can't find this integral in exact form.";
const TRIED = [-7.3, -2.1, -1, -0.4, 0, 0.3, 1, 1.7, 5.9];
/** These functions don't have a value everywhere. */
const PICKY = ['ln', 'log', 'tan', 'cot', 'sec', 'csc', 'asin', 'acos', 'sqrt'];

const told = (words) => [words, null];
export const place = (p) => `(${p.map(say).join(', ')})`;
const range = (n) => [...Array(n).keys()];
export const isStill = (v) => v.every(isZero);
const partsOf = (e, kind) => (e.kind === kind ? e.args : [e]);
const together = (names, values) => Object.fromEntries(names.map((n, i) => [n, values[i]]));
const isEven = (e) => isInt(e) && evalf(e) % 2 === 0;
/** Only the first sentence of a note about decimals. */
const brief = (note) => note.split(' In another')[0];

// --- helpers ------------------------------------------------------------------

export function sized(p, what) {
  if (p.length !== 2 && p.length !== 3) throw new MathShapeError(`${what} needs two or three parts, one for each coordinate.`);
  return p;
}

/** The letter a curve runs with. */
function letterOf(p) {
  const names = [...new Set(p.flatMap(letters))];
  if (names.includes('t')) return 't';
  if (names.length === 1) return names[0];
  const problem = names.length ? 'Use t for the letter that the curve runs with.' : 'This curve has no letter that it runs with.';
  throw new MathDomainError(problem, { hint: 'An example: (cos(t), sin(t)).' });
}

/** As short as it gets, with sin(t)^2 + cos(t)^2 = 1. */
export const short = (e) => inNew(e, {}, []);

/** Whether something is above 0 wherever it's tried. */
function isAbove(e) {
  const names = letters(e);
  if (names.length > 1) return false;
  try {
    const run = compileReal(e);
    return TRIED.every((v) => run(names.length ? { [names[0]]: v } : {}) > 0);
  } catch (err) {
    onlyThese(err, MathError);
    return false;
  }
}

/** A square root with every square taken out, as the absolute value of what was squared. */
function root(whole) {
  const e = short(whole);
  if (e.kind === '+' && e.args.length === 2) {
    // 1 - cos(t) is 2sin(t/2)^2, and 1 + cos(t) is 2cos(t/2)^2
    const [first, wave] = isNum(e.args[0]) ? e.args : [...e.args].reverse();
    const [size, rest] = splitCoef(wave);
    if (isNum(first) && rest.kind === 'f' && rest.name === 'cos' && evalf(first) > 0 && Math.abs(size.toNumber()) === evalf(first)) {
      const half = simplify(div(rest.args[0], TWO));
      return simplify(mul(power(mul(TWO, first), HALF), fn('abs', fn(size.toNumber() > 0 ? 'cos' : 'sin', half))));
    }
  }
  let parted = e;
  try {
    parted = factor(e);
  } catch (err) {
    onlyThese(err, MathError);
  }
  const [inside, outside] = [[], []];
  for (const f of partsOf(parted, '*')) {
    if (f.kind === '^' && isEven(f.args[1])) {
      const one = power(f.args[0], num(evalf(f.args[1]) / 2));
      outside.push(isAbove(one) ? one : fn('abs', one));
    } else inside.push(f);
  }
  return outside.length ? simplify(mul(...outside, power(mul(...inside), HALF))) : simplify(power(e, HALF));
}

export const norm = (v) => root(add(...v.map((p) => power(p, TWO))));
export const slopesOf = (v, t) => v.map((p) => slope(p, t));
const putAll = (v, t, at) => v.map((p) => put(p, { [t]: at }));

function moment(at) {
  if (letters(at).length) throw new MathDomainError('The moment has to be a number.');
  return at;
}

export function axes(field) {
  const names = NAMES.slice(0, sized(field, 'A field').length);
  if (names.length === 2 && field.some((p) => has(p, 'z')))
    throw new MathShapeError('A field with two parts can only use x and y.', { hint: 'In space, give it a third part, such as (y, z, 0).' });
  return names;
}

export const onCurve = (e, names, curve, r) => inNew(e, together(names, curve), [r]);
export const samePoint = (at, names) => {
  if (at.length !== names.length) throw new MathShapeError('The field and the point need the same number of parts.');
  return together(names, numbers(at));
};

/** The integral with the steps that say how, without the first one if it says nothing new. */
export function added(whole, r) {
  const [out, how, note] = integral(whole, [r]);
  return [out, how.slice(how.length > 1 ? 1 : 0), brief(note)];
}

// --- curves -------------------------------------------------------------------

/** How a point moves: the arrow of its velocity, its speed and its acceleration. */
export function velocity(curve, at = null) {
  const t = letterOf(sized(curve, 'A curve'));
  let v = slopesOf(curve, t);
  let a = slopesOf(v, t);
  const steps = [['The derivative of each coordinate is the velocity:', row(v)]];
  let speed = norm(v);
  if (at) {
    v = putAll(v, t, moment(at));
    a = putAll(a, t, at);
    putAll(curve, t, at);
    speed = norm(v);
    steps.push([`Put in ${t} = ${say(at)}.`, row(v)]);
  }
  steps.push(['The speed is the length of this arrow:', treeOf(speed)], ['The derivative of the velocity is the acceleration:', row(a)]);
  const rows = [
    ['velocity', place(v)],
    ['speed', say(speed)],
    ['acceleration', place(a)],
  ];
  const note = isStill(v) ? 'The point stands still at this moment, so there is no direction.' : '';
  return [v, steps, note, { head: ['what', 'value'], rows }];
}

/** The line that touches a curve, for a point that keeps its velocity. */
export function tangentLine(curve, at) {
  const t = letterOf(sized(curve, 'A curve'));
  const v = slopesOf(curve, t);
  const here = putAll(curve, t, moment(at));
  const way = putAll(v, t, at);
  if (isStill(way)) throw new MathDomainError('The point stands still at this moment, so its velocity gives no line.');
  const line = here.map((p, i) => simplify(add(p, mul(way[i], sym(t)))));
  const steps = [
    [`The point at ${t} = ${say(at)}:`, row(here)],
    ['The velocity:', row(v)],
    ['The velocity there:', row(way)],
    [`Start at the point, and go along the arrow. Here, ${t} counts from the moment of touching.`, row(line)],
  ];
  return [place(line), steps, '', null];
}

/** The length of a curve: speed times time, added up. */
export function curveLength(curve, r) {
  const v = slopesOf(sized(curve, 'A curve'), r[0]);
  const speed = plain(norm(v), [r]);
  const steps = [
    ['The velocity:', row(v)],
    ['The speed is its length:', treeOf(speed)],
    ['Integrate the speed over the time.', callOf(speed, r)],
  ];
  const [out, how, note] = added(speed, r);
  return [out, [...steps, ...how], note, null];
}

/** How sharply a curve turns: 1 divided by the radius of the circle that fits best. */
export function curvature(curve, at = null) {
  const t = letterOf(sized(curve, 'A curve'));
  let v = slopesOf(curve, t);
  let a = slopesOf(v, t);
  const steps = [['The velocity and the acceleration:', ['seq', row(v), row(a)]]];
  if (at) {
    v = putAll(v, t, moment(at));
    a = putAll(a, t, at);
    steps.push([`At ${t} = ${say(at)}:`, ['seq', row(v), row(a)]]);
  }
  const isFlat = curve.length === 2;
  const turn = isFlat ? [short(sub(mul(v[0], a[1]), mul(v[1], a[0])))] : cross(v, a).map(short);
  const speed = norm(v);
  if (isZero(speed)) throw new MathDomainError('The point stands still there, so the formula has no value.');
  const size = isFlat ? simplify(fn('abs', turn[0])) : norm(turn);
  steps.push(isFlat ? ["x' times y'' minus y' times x'':", treeOf(turn[0])] : ['Their cross product:', row(turn)], ['The speed:', treeOf(speed)]);
  const low = letters(speed).length ? short(mul(speed, speed, speed)) : simplify(power(speed, num(3)));
  const out = short(div(size, low));
  steps.push([`Take the ${isFlat ? 'size' : 'length'}, and divide by the speed to the power of 3.`, treeOf(out)]);
  let note = '';
  if (isZero(out)) note = at ? "It doesn't bend at all there." : 'It never bends.';
  else if (!letters(out).length) note = `The circle that fits best ${at ? 'there ' : ''}has the radius ${say(simplify(div(ONE, out)))}.`;
  return [out, steps, note, null];
}

/** Where something is at the time t, from its acceleration, its velocity at the start and the place of the start. */
export function motion(push, v0, start) {
  if (sized(push, 'The acceleration').length !== v0.length || v0.length !== start.length)
    throw new MathShapeError('The acceleration, the velocity and the place need the same number of parts.');
  if (push.some((p) => NAMES.some((n) => has(p, n)))) throw new MathDomainError('The acceleration can only depend on t here.');
  const grown = (e, first) => {
    const f = isZero(e) ? ZERO : integrate(e, 't');
    return simplify(expand(add(sub(f, put(f, { t: ZERO })), first)));
  };
  const v = push.map((e, i) => grown(e, v0[i]));
  const p = v.map((e, i) => grown(e, start[i]));
  const steps = [
    ['Integrate the acceleration, and add the velocity at the start:', row(v)],
    ['Integrate the velocity, and add the place at the start:', row(p)],
  ];
  return [place(p), steps, '', null];
}

// --- integrals along a curve ----------------------------------------------------

/** A function, added up along a curve: height times length, piece by piece. */
export function alongCurve(e, curve, r) {
  const names = NAMES.slice(0, sized(curve, 'A curve').length);
  const speed = plain(norm(slopesOf(curve, r[0])), [r]);
  const here = onCurve(e, names, curve, r);
  const whole = inNew(mul(here, speed), {}, [r]);
  const steps = [
    ['The function on the curve:', treeOf(here)],
    ['A small piece of the curve is the speed times a small time. The speed:', treeOf(speed)],
    ['Multiply, and integrate:', callOf(whole, r)],
  ];
  const [out, how, note] = added(whole, r);
  return [out, [...steps, ...how], note, null];
}

export function alongIt(field, curve, r) {
  const names = axes(field);
  if (curve.length !== field.length) throw new MathShapeError('The field and the curve need the same number of parts.');
  const here = field.map((p) => onCurve(p, names, curve, r));
  const v = slopesOf(curve, r[0]);
  return [here, v, inNew(add(...here.map((p, i) => mul(p, v[i]))), {}, [r])];
}

/** What a field does along a curve: only the part of each arrow that points along the way counts. */
export function work(field, curve, r) {
  const [here, v, whole] = alongIt(field, sized(curve, 'A curve'), r);
  const steps = [
    ['The field on the curve:', row(here)],
    ['The velocity along the curve:', row(v)],
    ['Their dot product:', treeOf(whole)],
    ['Integrate it over the time.', callOf(whole, r)],
  ];
  const [out, how, note] = added(whole, r);
  return [out, [...steps, ...how], [note, about(field)].filter(Boolean).join(' '), null];
}

/** The same for straight ways from one point to the next. */
export function workOnLines(field, corners) {
  const [steps, total] = [[], []];
  for (const [i, b] of corners.slice(1).entries()) {
    const a = corners[i];
    if (a.length !== b.length || b.length !== field.length) throw new MathShapeError('The field and the points need the same number of parts.');
    const way = a.map((p, k) => simplify(add(p, mul(sym('t'), sub(b[k], p)))));
    const r = ['t', ZERO, ONE];
    const whole = alongIt(field, way, r)[2];
    const [value] = integral(whole, [r]);
    total.push(value);
    const words = `From ${place(a)} to ${place(b)}, the way is ${place(way)}, for t from 0 to 1.`;
    steps.push(told(`${words} The integral of ${say(whole)} is ${show(value)}.`));
  }
  const isRounded = total.some((v) => typeof v === 'number');
  const out = isRounded ? total.map(floatOf).reduce((p, q) => p + q, 0) : simplify(add(...total));
  if (total.length > 1) steps.push(['Add the pieces.', isRounded ? null : treeOf(out)]);
  return [out, steps, about(field), null];
}

export function swirl(field) {
  const names = axes(field);
  const d = (i, j) => slope(field[i], names[j]);
  const flat = short(sub(d(1, 0), d(0, 1)));
  return field.length === 2 ? [flat] : [short(sub(d(2, 1), d(1, 2))), short(sub(d(0, 2), d(2, 0))), flat];
}

/** A sum of even powers is never below 0. */
const isNeverBelow = (e) =>
  partsOf(e, '+').every((t) => {
    const [size, rest] = splitCoef(t);
    if (size.toNumber() <= 0) return false;
    return rest.key === '1' || partsOf(rest, '*').every((f) => f.kind === '^' && isEven(f.args[1]) && evalf(f.args[1]) > 0);
  });

/** A sum of even powers and a positive number is never 0. */
const isNeverZero = (e) => (e.kind === 'c' || isNum(e) ? evalf(e) > 0 : isNeverBelow(e) && partsOf(e, '+').some(isNum));

/** Whether a field may have no value at some places. */
export function hasHoles(field) {
  const isSafe = (t) => {
    if (!letters(t).length) return true;
    if (t.kind === '^' && letters(t.args[0]).length) return (isInt(t.args[1]) && evalf(t.args[1]) > 0) || isNeverZero(t.args[0]);
    if (t.kind !== 'f' || !PICKY.includes(t.name)) return true;
    return ['ln', 'sqrt'].includes(t.name) && isNeverZero(t.args[0]);
  };
  return field.some((p) => ![...walk(p)].every(isSafe));
}

/** What the way has to do with it. */
function about(field) {
  let isGradient;
  try {
    isGradient = isStill(swirl(field));
  } catch (err) {
    onlyThese(err, MathError);
    return '';
  }
  if (!isGradient) return "The curl of this field isn't 0, so another way between the same points can give another number.";
  if (hasHoles(field)) return 'The curl of this field is 0, but it has places without a value. A loop around such a place can still give something.';
  return 'This field has a potential, so only the first and the last point count.';
}

// --- potentials, divergence and curl ----------------------------------------------

/** The function whose gradient is this field, if there is one. */
export function potential(field) {
  const names = axes(field);
  const turn = swirl(field);
  const isFlat = field.length === 2;
  const words = isFlat ? 'The derivative of the second part for x, and the one of the first part for y:' : 'The curl of the field:';
  const steps = [[words, isFlat ? ['seq', treeOf(slope(field[1], 'x')), treeOf(slope(field[0], 'y'))] : row(turn)]];
  if (!isStill(turn)) {
    steps.push(told(isFlat ? "They're not the same." : "It isn't 0."));
    return ['none', steps, 'In a gradient, mixed derivatives are always the same. So this field is no gradient.', null];
  }
  steps.push(told(isFlat ? "They're the same, so there is one." : "It's 0, so there is one."));
  let f = ZERO;
  for (const [i, x] of names.entries()) {
    const rest = short(sub(field[i], slope(f, x)));
    if (!has(rest, x) && isZero(rest)) {
      steps.push(told(i ? `The derivative for ${x} is right already.` : `The first part is 0, so nothing depends on ${x} so far.`));
      continue;
    }
    if (names.slice(0, i).some((n) => has(rest, n))) throw new MathUnsolvedError(NOT_FOUND);
    f = simplify(add(f, integrate(rest, x)));
    const later = names.slice(i + 1);
    const more = later.length ? ` What's missing can only depend on ${later.join(' and ')}.` : '';
    const start = i ? `The derivative for ${x} still needs ${say(rest)}, so integrate that for ${x}, and add it.` : `Integrate the first part for ${x}.`;
    steps.push([start + more, treeOf(f)]);
  }
  f = simplify(f);
  for (const t of [...walk(f)].filter((p) => p.kind === 'f' && p.name === 'abs' && isNeverBelow(p.args[0]))) {
    f = simplify(subs(f, { [t.key]: t.args[0] }));
    steps.push(["What's inside the absolute value is never below 0.", treeOf(f)]);
  }
  if (!names.every((x, i) => sameValue(slope(f, x), field[i]))) throw new MathUnsolvedError(NOT_FOUND);
  const warn = hasHoles(field) ? ' The field has places without a value, so be careful with loops around them.' : '';
  return [f, steps, `Any constant can be added.${warn}`, null];
}

/** How much more flows out of a small spot than into it. */
export function divergence(field, at = null) {
  const names = axes(field);
  const parts = field.map((p, i) => slope(p, names[i]));
  let out = short(add(...parts));
  const steps = [
    ['Each part gets the derivative for its own letter:', row(parts)],
    ['Add them.', treeOf(out)],
  ];
  if (at) {
    out = put(out, samePoint(at, names));
    steps.push([`Put in the point ${place(at)}.`, treeOf(out)]);
  }
  if (letters(out).length) return [out, steps, '', null];
  const v = evalf(out);
  const all = hasHoles(field) ? 'Wherever it has a value' : 'Everywhere';
  let words = 'as much flows in as out.';
  if (Math.abs(v) >= 1e-12) words = v > 0 ? 'more flows out than in: a source.' : 'more flows in than out: a sink.';
  return [out, steps, `${at ? 'There' : all}, ${words}`, null];
}

function aboutWheel(turn, at, field) {
  if (isStill(turn)) {
    if (at) return "A small wheel doesn't spin there.";
    return hasHoles(field) ? "Wherever the field has a value, a small wheel doesn't spin." : 'A small wheel spins nowhere in this field.';
  }
  if (turn.length === 3) return at ? 'A small wheel spins fastest if its axis points along this arrow.' : '';
  if (letters(turn[0]).length) return '';
  return evalf(turn[0]) > 0 ? 'A small wheel spins counterclockwise.' : 'A small wheel spins clockwise.';
}

/** How a field makes a small wheel spin. */
export function curl(field, at = null) {
  const names = axes(field);
  let turn = swirl(field);
  const minus = ([i, j], [k, l]) => ['add', treeOf(slope(field[i], names[j])), ['neg', treeOf(slope(field[k], names[l]))]];
  const is = (name, t) => ['rel', '=', ['sym', name], t];
  const shape = () => (turn.length === 1 ? treeOf(turn[0]) : row(turn));
  const steps =
    turn.length === 1
      ? [['The derivative of the second part for x, minus the one of the first part for y:', minus([1, 0], [0, 1])]]
      : [
          ['For x: the third part for y, minus the second part for z.', is('a', minus([2, 1], [1, 2]))],
          ['For y: the first part for z, minus the third part for x.', is('b', minus([0, 2], [2, 0]))],
          ['For z: the second part for x, minus the first part for y.', is('c', minus([1, 0], [0, 1]))],
        ];
  if (at) {
    const spot = samePoint(at, names);
    steps.push(['Together:', shape()]);
    turn = turn.map((p) => put(p, spot));
    steps.push([`Put in the point ${place(at)}.`, shape()]);
  }
  return [turn.length === 1 ? turn[0] : turn, steps, aboutWheel(turn, at, field), null];
}

/** Where a leaf goes that follows the arrows, in small steps. */
export function drift(field, start, size, count) {
  const names = axes(field);
  samePoint(start, names);
  numbers([size]);
  if (!(count >= 1 && count <= MAX_STEPS)) throw new MathLimitError(`The number of steps is a whole number from 1 to ${MAX_STEPS}.`);
  const runs = field.map((e) => compileReal(e));
  const h = evalf(size);
  const arrowAt = (p) => runs.map((run) => run(together(names, p)));
  let p = start.map((v) => evalf(v));
  const rows = [];
  const seen = new Set(count <= 12 ? range(count + 1) : range(11).map((k) => Math.floor((2 * k * count + 10) / 20)));
  for (let k = 0; k <= count; k++) {
    const arrow = arrowAt(p);
    if ([...p, ...arrow].some((v) => Number.isNaN(v) || Math.abs(v) > 1e12))
      throw new MathConvergenceError('The way leads to a place where the field has no value, or far away.');
    if (seen.has(k)) rows.push([String(k), ...p.map(shown), `(${arrow.map(shown).join(', ')})`]);
    if (k < count) {
      const half = arrowAt(p.map((v, i) => v + (h / 2) * arrow[i]));
      p = p.map((v, i) => v + h * half[i]);
    }
  }
  const words = `In each step, go half of it along the arrow, and look at the arrow there. Then do the whole step of ${say(size)} with this second arrow.`;
  return [`(${p.map(shown).join(', ')})`, [told(words)], 'These are decimals, rounded to 6 digits.', { head: ['step', ...names, 'arrow'], rows }];
}
