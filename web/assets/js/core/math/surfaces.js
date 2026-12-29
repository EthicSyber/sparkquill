/**
 * Functions of several letters: slopes in every direction, tangent planes, level
 * curves, limits in the plane and the chain rule. Mirrors
 * src/sparkquill/mathkit/surfaces.py. Every function that is exported gives back
 * [value, steps, note, table]. A value that is an equation comes as its two sides.
 */
import { MathDomainError, MathError, MathLimitError, MathShapeError, MathSyntaxError, MathUnsolvedError } from '../errors.js';
import { asFraction, coefficients, equation, onlyThese, polyDiff, polyDiv, polyGcd, polyRoots, simplify } from './algebra.js';
import { diff, limit } from './calculus.js';
import { derivative } from './derivatives.js';
// prettier-ignore
import { ZERO, add, decimal, div, evalf, expand, fn, has, isNum, isZero, letters, mul, neg, num, power, sameValue, sub, subs, sym, treeOf } from './expr.js';
import * as mx from './matrix.js';
import { row, say, table } from './spans.js';

const MAX_LETTERS = 6;
/** These jump, so putting the numbers in proves nothing. */
const STEPS_IN = ['floor', 'ceil', 'round', 'sign'];
const [X, Y, Z] = ['x', 'y', 'z'].map(sym);
const NOTHING = ['num', '0'];
const LEVEL = 'Every slope is 0, so the surface is level there.';

const said = (words) => [words, null];
const place = (p) => `(${p.map(say).join(', ')})`;
export const slope = (e, x) => simplify(diff(e, x));
const summed = (trees) => (trees.length > 1 ? ['add', ...trees] : (trees[0] ?? NOTHING));
const together = (names, values) => Object.fromEntries(names.map((n, i) => [n, values[i]]));

/** What `make` gives, or null if that can't be worked out. */
const attempt = (make, ...classes) => {
  try {
    return make();
  } catch (err) {
    onlyThese(err, ...(classes.length ? classes : [MathError]));
    return null;
  }
};

/** The letters of a function in the order of its coordinates: x and y, x, y and z, or its own ones. */
export function namesOf(e, count = null) {
  const own = letters(e);
  for (const usual of [['x', 'y'], ['x', 'y', 'z']]) if ((count === null || count === usual.length) && own.every((n) => usual.includes(n))) return usual; // prettier-ignore
  if (count !== null && own.length !== count) {
    const s = (n) => (n === 1 ? '' : 's');
    throw new MathShapeError(`The function has ${own.length} letter${s(own.length)}, and the point has ${count} coordinate${s(count)}.`);
  }
  if (own.length > MAX_LETTERS) throw new MathLimitError(`A function can have at most ${MAX_LETTERS} letters here.`);
  return own;
}

export function numbers(p) {
  if (p.some((v) => letters(v).length)) throw new MathDomainError('The point needs numbers, not letters.');
  return p;
}

export function put(e, at) {
  const v = simplify(subs(e, at));
  if (has(v, '#inf')) throw new MathDomainError(`There is no value at ${place(Object.values(at))}.`);
  return v;
}

function others(names, x) {
  const rest = names.filter((n) => n !== x);
  if (!rest.length) return '';
  return rest.length === 1 ? `Treat ${rest[0]} like a number.` : `Treat ${rest.slice(0, -1).join(', ')} and ${rest.at(-1)} like numbers.`;
}

// --- partial derivatives ----------------------------------------------------

/** The derivative for one letter after the other, while the rest stay put. */
export function partial(e, names) {
  if (names.length < 1 || names.length > 8) throw new MathLimitError('From 1 to 8 letters can be used, one for each derivative.');
  if (names.length === 1) {
    const [x] = names;
    const [out, steps] = derivative(e, x);
    const words = others(letters(e), x);
    return [out, words && has(e, x) ? [said(words), ...steps] : steps, '', null];
  }
  let out = e;
  const steps = [];
  for (const x of names) {
    const words = others(letters(out), x);
    out = slope(out, x);
    steps.push([`The derivative with respect to ${x}.${words && ` ${words}`}`, treeOf(out)]);
  }
  const isMixed = new Set(names).size > 1 && sameValue(names.reduceRight(slope, e), out);
  return [out, steps, isMixed ? 'In the opposite order, the result is the same.' : '', null];
}

/** The slope of z for one letter, where an equation ties z to the others. */
export function partialOfEquation(left, right, x) {
  const f = sub(left, right);
  if (x === 'z' || !has(f, 'z') || !has(f, x)) {
    throw new MathUnsolvedError('This needs an equation with z and the letter of the derivative.', { hint: 'An example: partial(x^2 + y^2 + z^2 = 9, x).' });
  }
  const [dx, dz] = [slope(f, x), slope(f, 'z')];
  if (isZero(dz)) throw new MathDomainError('This equation has no z left, so there is no slope to find.');
  const out = simplify(neg(div(dx, dz)));
  const steps = [
    ['Bring everything to one side.', ['rel', '=', treeOf(f), NOTHING]],
    [`The derivative of the left side with respect to ${x}, while z stays put:`, treeOf(dx)],
    ['The derivative with respect to z:', treeOf(dz)],
    ['If the left side stays 0, z has to make up for it: divide, and turn the sign around.', treeOf(out)],
  ];
  return [out, steps, 'This is the slope of z at a point (x, y, z) of the surface.', null];
}

/** All the partial derivatives as one arrow. */
export function gradient(e, point = null) {
  const names = namesOf(e, point && point.length);
  const parts = names.map((x) => slope(e, x));
  const steps = parts.map((d, i) => [`The derivative with respect to ${names[i]}:`, treeOf(d)]);
  if (!point) return [parts, steps, 'It points straight uphill, and its length is the slope in that direction.', null];
  const at = together(names, numbers(point));
  put(e, at);
  const out = parts.map((d) => put(d, at));
  steps.push([`Put in the point ${place(point)}.`, row(out)]);
  if (out.every(isZero)) return [out, steps, LEVEL, null];
  return [out, steps, `The steepest slope there is ${say(mx.norm(out))}, in the direction of this arrow.`, null];
}

/** The slope in one direction: the gradient times an arrow of length 1. */
export function slopeToward(e, point, way) {
  mx.sameLength(point, way);
  if (way.every(isZero)) throw new MathDomainError('The zero vector has no direction.');
  const [g, steps] = gradient(e, point);
  const size = mx.norm(way);
  const one = way.map((v) => mx.tidy(div(v, size)));
  const out = mx.dot(g, one);
  if (size.key !== '1') steps.push([`The arrow has the length ${say(size)}. Divide by it, so that it has the length 1.`, row(one)]);
  steps.push(['Multiply the gradient and this arrow: the dot product is the slope.', treeOf(out)]);
  if (letters(out).length) return [out, steps, '', null];
  const v = evalf(out);
  return [out, steps, Math.abs(v) < 1e-12 ? 'That way, it stays level at first.' : `That way, it goes ${v > 0 ? 'up' : 'down'}.`, null];
}

/** Which way is up, how steep it is there, and where it stays level. */
export function steepest(e, point) {
  const [g, steps] = gradient(e, point);
  if (g.every(isZero)) return [ZERO, steps, LEVEL, null];
  const size = mx.norm(g);
  const rows = [
    ['steepest way up', place(g), say(size)],
    ['steepest way down', place(g.map(neg)), say(neg(size))],
  ];
  if (g.length === 2) rows.push(['level', place([neg(g[1]), g[0]]), '0'], ['level', place([g[1], neg(g[0])]), '0']);
  steps.push(['The steepest slope is the length of the gradient.', treeOf(size)]);
  return [size, steps, '', { head: ['way', 'direction', 'slope'], rows }];
}

// --- planes instead of surfaces ---------------------------------------------

/** `5 + 2(x - 1) - 3(y - 2)` without the parts that change nothing. */
function moved(names, point, slopes, first) {
  const parts = isZero(first) ? [] : [treeOf(first)];
  names.forEach((n, i) => {
    if (isZero(slopes[i])) return;
    const way = treeOf(sub(sym(n), point[i]));
    const isDown = evalf(slopes[i]) < 0;
    const size = isDown ? simplify(neg(slopes[i])) : slopes[i];
    const t = size.key === '1' ? way : ['mul', treeOf(size), way];
    parts.push(isDown ? ['neg', t] : t);
  });
  return summed(parts);
}

/** What stands in for a function close to a point, with the steps. */
function flatAt(e, point) {
  const names = namesOf(e, point.length);
  const at = together(names, numbers(point));
  const height = put(e, at);
  const slopes = names.map((x) => put(slope(e, x), at));
  const flat = simplify(expand(add(height, ...names.map((n, i) => mul(slopes[i], sub(sym(n), point[i]))))));
  const steps = [
    said(`The value at ${place(point)} is ${say(height)}.`),
    ...names.map((x, i) => said(`The derivative with respect to ${x} is ${say(slope(e, x))}, and there it's ${say(slopes[i])}.`)),
    ['Start at that value, and add each slope times the way in its direction.', moved(names, point, slopes, height)],
  ];
  return [names, slopes, flat, steps];
}

/** The plane that touches `z = e`. */
export function tangentPlane(e, point) {
  if (point.length !== 2) {
    throw new MathShapeError('The point needs two coordinates, such as (1, 2).', { hint: 'For an equation with x, y and z, the point needs three.' });
  }
  const [names, slopes, flat, steps] = flatAt(e, point);
  if (names[0] !== 'x' || names[1] !== 'y') {
    throw new MathUnsolvedError('This needs a function of x and y.', { hint: 'An example: tangentplane(x^2 + y^2, (1, 2)).' });
  }
  return [[Z, flat], [...steps, ['Tidy up.', equation(Z, flat)]], `The arrow ${place([...slopes, num(-1)])} is perpendicular to it.`, null];
}

/** The plane that touches a surface given by an equation: the gradient is perpendicular to it. */
export function tangentPlaneOfEquation(left, right, point) {
  if (point.length !== 3) throw new MathShapeError('A point in space needs three coordinates, such as (1, 2, 2).');
  const f = sub(left, right);
  const names = ['x', 'y', 'z'];
  if (letters(f).some((n) => !names.includes(n))) {
    throw new MathUnsolvedError('This needs an equation with x, y and z.', { hint: 'An example: tangentplane(x^2 + y^2 + z^2 = 9, (1, 2, 2)).' });
  }
  const at = together(names, numbers(point));
  if (!sameValue(subs(left, at), subs(right, at))) throw new MathDomainError(`The point ${place(point)} isn't on this surface.`);
  const whole = names.map((x) => slope(f, x));
  const g = whole.map((d) => put(d, at));
  if (g.every(isZero)) {
    throw new MathDomainError(`The gradient is zero at ${place(point)}, so there may be a tip, and no single plane that touches it.`);
  }
  const side = simplify(add(...g.map((m, i) => mul(m, sym(names[i])))));
  const far = mx.dot(g, point);
  const steps = [
    ['The gradient of the left side minus the right side:', row(whole)],
    [`At ${place(point)}, this arrow is perpendicular to the surface, and to the plane.`, row(g)],
    ['Its numbers go in front of x, y and z. Put in the point for the right side.', equation(side, far)],
  ];
  return [[side, far], steps, '', null];
}

/** The tangent plane as a stand-in for the function close to a point. */
export function nearby(e, point, goal = null) {
  const [names, , flat, steps] = flatAt(e, point);
  steps.push(['Tidy up.', treeOf(flat)]);
  if (!goal) return [flat, steps, `A good stand-in for ${say(e)} as long as the point is close to ${place(point)}.`, null];
  mx.sameLength(point, goal);
  const at = together(names, numbers(goal));
  const out = put(flat, at);
  steps.push([`Put in ${place(goal)}.`, treeOf(out)]);
  const exact = evalf(put(e, at));
  const off = decimal(Math.abs(exact - evalf(out)), 3);
  return [out, steps, `The true value is about ${decimal(exact)}, so this is off by ${off}.`, null];
}

/** How far off a result can be, if every value that goes in can be a little off. */
export function errorOf(e, point, off) {
  mx.sameLength(point, off);
  const names = namesOf(e, point.length);
  const at = together(names, numbers(point));
  if (numbers(off).some((v) => evalf(v) < 0)) throw new MathDomainError('How far a value can be off is never below zero.');
  const height = put(e, at);
  const steps = [said(`The result is ${say(height)}.`)];
  const rows = [];
  const parts = names.map((x, i) => {
    const whole = slope(e, x);
    const m = put(whole, at);
    const part = simplify(mul(fn('abs', m), off[i]));
    rows.push([x, say(m), say(off[i]), say(part)]);
    const makes = `So ${say(off[i])} more or less makes a difference of about ${say(part)}.`;
    steps.push(said(`The derivative with respect to ${x} is ${say(whole)}, and there it's ${say(m)}. ${makes}`));
    return part;
  });
  const out = simplify(add(...parts));
  steps.push(['In the worst case, everything goes in the same direction. Add them up.', treeOf(out)]);
  const share = isZero(height) ? '' : ` That's about ${decimal((100 * evalf(out)) / Math.abs(evalf(height)), 2)}% of the result.`;
  const note = `Off by at most about this much, as long as the errors are small.${share}`;
  return [out, steps, note, { head: ['letter', 'slope', 'off by', 'makes'], rows }];
}

/** All the second derivatives in a square. */
export function hessian(e, point = null) {
  const names = namesOf(e, point && point.length);
  const first = names.map((x) => slope(e, x));
  const whole = first.map((d) => names.map((y) => slope(d, y)));
  const steps = [
    ['The first derivatives:', row(first)],
    ['One row for each of them, with its own derivatives:', table(whole)],
  ];
  if (!point) return [whole, steps, "The matrix is its own mirror image, because the order of the two derivatives doesn't matter.", null];
  const at = together(names, numbers(point));
  const out = whole.map((r) => r.map((v) => put(v, at)));
  return [out, [...steps, [`Put in the point ${place(point)}.`, table(out)]], '', null];
}

// --- level curves and cuts --------------------------------------------------

/** The curve, or the surface, on which a function has one value. `height` is this value, or a point on it. */
export function level(e, height) {
  if (!Array.isArray(height)) return [[e, height], [[`All the points where the value is ${say(height)}:`, equation(e, height)]], '', null];
  const names = namesOf(e, height.length);
  const at = together(names, numbers(height));
  const c = put(e, at);
  const steps = [said(`The value at ${place(height)} is ${say(c)}.`), ['All the points with the same value:', equation(e, c)]];
  const g = attempt(() => names.map((x) => put(slope(e, x), at)), MathDomainError, MathLimitError);
  let note = '';
  if (g?.every(isZero)) note = 'The gradient is zero there, so this may be a single point, or a place where the curve crosses itself.';
  else if (g) note = `The gradient ${place(g)} is perpendicular to it there.`;
  return [[e, c], steps, note, null];
}

/** What a surface looks like where one letter has a fixed value, or follows a rule. Without `right`, the surface is `z = left`. */
export function cut(left, right, name, by) {
  const at = { [name]: by };
  if (!right) {
    if (name === 'z') return [[left, by], [[`Where the height is ${say(by)}:`, equation(left, by)]], 'This is a level curve.', null];
    if (!has(left, name)) throw new MathDomainError(`There is no ${name} in this function, so every cut looks the same.`);
    const out = simplify(expand(subs(left, at)));
    const steps = [
      [`Put in ${name} = ${say(by)}.`, equation(Z, subs(left, at))],
      ['Tidy up.', equation(Z, out)],
    ];
    return [[Z, out], steps, '', null];
  }
  const f = expand(sub(subs(left, at), subs(right, at)));
  const parts = f.kind === '+' ? f.args : [f];
  const rest = simplify(add(...parts.filter((p) => letters(p).length)));
  const far = simplify(neg(add(...parts.filter((p) => !letters(p).length))));
  const steps = [
    [`Put in ${name} = ${say(by)}.`, equation(subs(left, at), subs(right, at))],
    ['The numbers go to the right side.', equation(rest, far)],
  ];
  return [[rest, far], steps, '', null];
}

// --- limits in the plane ----------------------------------------------------

/** The parts of an expression that have both letters in them, from the outside in. */
function inner(e) {
  if (!'+*^f'.includes(e.kind)) return [];
  return [...(has(e, 'x') && has(e, 'y') ? [e] : []), ...e.args.flatMap(inner)];
}

/** A polynomial in x and y as a map from `[power of x, power of y]` to its number. */
function spreadOut(e) {
  const cs = coefficients(expand(e), 'x');
  if (!cs) return null;
  const out = [];
  for (const [i, c] of cs.entries()) {
    const ds = coefficients(expand(c), 'y');
    if (!ds || ds.some((d) => !isNum(d))) return null;
    ds.forEach((d, j) => isZero(d) || out.push([i, j, d.q]));
  }
  return out;
}

/** The power of r that `e` is made of close to the origin, if what stands beside it never gets to 0. null if that isn't clear. */
function neverZero(e) {
  if (e.kind === '*') {
    const parts = e.args.map(neverZero);
    return parts.includes(null) ? null : parts.reduce((a, b) => a + b, 0);
  }
  if (e.kind === '^' && isNum(e.args[1])) {
    const inside = neverZero(e.args[0]);
    return inside === null ? null : inside * e.args[1].q.toNumber();
  }
  const form = spreadOut(e);
  if (!form?.length) return null;
  const least = Math.min(...form.map(([i, j]) => i + j));
  if (!least) return 0;
  const p = Array.from({ length: least + 1 }, (_, j) => form.find((t) => t[0] === least - j && t[1] === j)?.[2] ?? ZERO.q);
  if (!p.at(-1).sign) return null;
  const once = polyDiv(p, polyGcd(p, polyDiff(p)))[0]; // each root once
  return polyRoots(once).some(([, im]) => Math.abs(im) < 1e-6) ? null : least;
}

/** A power of r that `e` stays below, times some number, close to the origin. */
function atMost(e) {
  if (e.kind === '+') return Math.min(...e.args.map(atMost));
  if (e.kind === '*') return e.args.reduce((sum, a) => sum + atMost(a), 0);
  if (e.kind === 's') return 1;
  if (e.kind === '^' && isNum(e.args[1])) {
    const p = e.args[1].q.toNumber();
    const inside = p > 0 ? atMost(e.args[0]) : neverZero(e.args[0]);
    return inside === null ? -Infinity : inside * p;
  }
  if (e.kind === 'f' && ['sin', 'tan', 'asin', 'atan', 'abs'].includes(e.name) && atMost(e.args[0]) > 0) return atMost(e.args[0]);
  if (!letters(e).length) return 0;
  return e.kind === 'f' && ['sin', 'cos', 'atan'].includes(e.name) ? 0 : -Infinity;
}

/** Where the values go on one path to the origin, from both sides. */
function along(f, words, moves, x) {
  const on = attempt(() => simplify(subs(f, moves)));
  if (!on) return [];
  const [a, b] = [1, -1].map((side) => attempt(() => simplify(limit(on, x, ZERO, side))));
  if (a && b && a.key !== b.key) return [[`${words}, from ${x} > 0`, a], [`${words}, from ${x} < 0`, b]]; // prettier-ignore
  return a || b ? [[words, a ?? b]] : [];
}

const NO_LIMIT = 'no limit';

/** A power of r. Its exponent is whole, or has a half or a third in it. */
const ofR = (v) => say(power(sym('r'), div(num(Math.round(v * 12)), num(12))));

/** Parts of a function that may hold all of its x and y, and the function with u in their place. */
function inOneLetter(f) {
  const u = sym('u');
  const [x2, y2] = [X, Y].map((v) => power(v, num(2)));
  const tries = [
    [add(x2, y2), () => subs(f, { [x2.key]: sub(u, y2) })],
    [mul(X, Y), () => subs(f, { y: div(u, X) })],
    ...inner(f)
      .filter((p) => p.key !== f.key)
      .map((p) => [p, () => subs(f, { [p.key]: u })]),
  ];
  return tries.map(([part, make]) => [part, attempt(() => simplify(expand(make())))]).filter(([, g]) => g && !has(g, 'x') && !has(g, 'y'));
}

/** The paths that are tried, each with where the values go. */
function paths(f) {
  const m = sym('m');
  const to = (words, moves, x) => along(f, words, moves, x);
  const slanted = to('y = m*x', { y: mul(m, X) }, 'x');
  const rows = [...to('y = 0', { y: ZERO }, 'x'), ...to('x = 0', { x: ZERO }, 'y'), ...slanted];
  if (!slanted.length) rows.push(...to('y = x', { y: X }, 'x'), ...to('y = -x', { y: neg(X) }, 'x'));
  if (new Set(rows.map(([, v]) => v.key)).size < 2) {
    const [x3, y2] = [power(X, num(3)), power(Y, num(2))];
    rows.push(...to('y = x^2', { y: power(X, num(2)) }, 'x'), ...to('x = y^2', { x: y2 }, 'y'), ...to('y = x^3', { y: x3 }, 'x'));
    rows.push(...to('y = x + x^3', { y: add(X, x3) }, 'x'), ...to('y = x^3 - x', { y: sub(x3, X) }, 'x'));
  }
  return rows;
}

/** Why a function goes to `out` on every path, as steps, or null. */
function proof(f, out) {
  const [above, below] = asFraction(simplify(sub(f, out)));
  const low = neverZero(below);
  const top = low === null ? 0 : atMost(above);
  if (low !== null && top > low) {
    const bottom = low ? `${ofR(low)}, next to something that ` : 'none: it ';
    return [
      ["Here's one. This is the distance from the limit:", treeOf(div(above, below))],
      said(
        `Write x = r*cos(t) and y = r*sin(t). The top has at least ${ofR(top)} as a factor, and the bottom ${bottom}never gets to 0. ` +
          `So the distance is at most a number times ${ofR(top - low)}, and it goes to 0, whatever t is.`,
      ),
    ];
  }
  for (const [part, u] of inOneLetter(f)) {
    const goal = attempt(() => put(part, { x: ZERO, y: ZERO }));
    const side = goal && isZero(goal) && neverZero(part) ? 1 : 0; // a sum of squares comes from above
    const found = goal && attempt(() => simplify(limit(u, 'u', goal, side)));
    if (found && sameValue(found, out)) {
      const where = `On every path, u goes to ${say(goal)}, so this is a limit with one letter.`;
      return [[`Here's one: x and y only show up together, as u = ${say(part)}. ${where}`, treeOf(u)]];
    }
  }
  return null;
}

/** What a function of x and y gets close to, whichever way you come. */
export function planeLimit(e, point) {
  if (point.length !== 2 || namesOf(e, 2).join('') !== 'xy') throw new MathShapeError('This needs a function of x and y, and a point such as (0, 0).');
  const [a, b] = numbers(point);
  const v = attempt(() => put(e, { x: a, y: b }), MathDomainError, MathLimitError);
  if (v && !STEPS_IN.some((n) => say(e).includes(`${n}(`))) {
    return [v, [[`The function has a value at ${place(point)} and doesn't jump there. Put in the numbers.`, treeOf(v)]], '', null];
  }
  const steps = [said(`At ${place(point)} itself, there is no value. Try different ways to get there.`)];
  let f = e;
  if (!isZero(a) || !isZero(b)) {
    f = simplify(subs(e, { x: add(X, a), y: add(Y, b) }));
    steps.push([`Move the point to the origin: x is ${say(a)} plus a small step, and y is ${say(b)} plus a small step.`, treeOf(f)]);
  }
  const rows = paths(f);
  if (!rows.length) throw new MathUnsolvedError("SparkQuill can't work out this limit.", { hint: 'Put in points close by, or draw level curves.' });
  const shown = { head: ['path', 'goes to'], rows: rows.map(([w, x]) => [w, say(x)]) };
  if (new Set(rows.map(([, x]) => x.key)).size > 1) {
    const way = rows.find(([, x]) => letters(x).length);
    steps.push(way ? ['The result depends on the direction m.', treeOf(way[1])] : said('Two paths go to different numbers.'));
    return [NO_LIMIT, steps, 'If two paths disagree, there is no limit.', shown];
  }
  const out = rows[0][1];
  if (has(out, '#inf')) return [NO_LIMIT, steps, "The values grow without end, so they don't get close to a number.", shown];
  steps.push(said(`Every one of these paths goes to ${say(out)}. That's no proof yet, because there are endlessly many others.`));
  const why = proof(f, out);
  if (why) return [out, [...steps, ...why], '', shown];
  return [`probably ${say(out)}`, steps, "Every path that was tried goes to this number. That's a good sign, but not a proof.", shown];
}

// --- the chain rule ---------------------------------------------------------

/** The derivative of a function whose letters depend on others. One value for each of the letters at the end. */
export function chain(e, inside) {
  const names = inside.map(([n]) => n);
  const rules = Object.fromEntries(inside);
  if (new Set(names).size < names.length) throw new MathSyntaxError('Every letter can have only one rule.');
  const ends = [...new Set(inside.flatMap(([, v]) => letters(v)))].sort();
  if (!ends.length) throw new MathUnsolvedError('The rules need a letter that they depend on.', { hint: 'An example: chain(x^2*y, x = t^2, y = t^3).' });
  if (ends.some((n) => names.includes(n))) throw new MathSyntaxError("A letter can't be inside and outside at the same time.");
  const missing = letters(e).find((n) => !names.includes(n) && !ends.includes(n));
  if (missing) throw new MathSyntaxError(`There is no rule for "${missing}".`, { hint: `Add one, such as ${missing} = t^2.` });
  const outer = names.map((n) => [n, slope(e, n)]);
  const steps = outer.map(([n, d]) => [`The derivative with respect to ${n}:`, treeOf(d)]);
  const out = ends.map((t) => {
    const ways = outer.map(([n, d]) => [n, d, slope(rules[n], t)]);
    for (const [n, , w] of ways) steps.push(said(`${n} = ${say(rules[n])}, so its derivative with respect to ${t} is ${say(w)}.`));
    const straight = slope(e, t);
    const parts = ways.filter(([, d, w]) => !isZero(d) && !isZero(w)).map(([, d, w]) => ['mul', treeOf(d), treeOf(w)]);
    if (!isZero(straight)) parts.push(treeOf(straight));
    const total = simplify(expand(subs(add(straight, ...ways.map(([, d, w]) => mul(d, w))), rules)));
    steps.push([`Multiply along each way to ${t}, and add the ways.`, summed(parts)]);
    steps.push([ends.length === 1 ? `Put in the rules, so that only ${t} is left.` : 'Put in the rules.', treeOf(total)]);
    return total;
  });
  if (out.length === 1) return [out[0], steps, '', null];
  return [out, steps, `The derivatives with respect to ${ends.join(' and ')}, in this order.`, null];
}
