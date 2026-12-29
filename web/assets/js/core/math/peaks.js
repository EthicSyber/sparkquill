/**
 * Peaks, valleys and passes of functions of several letters, on the whole plane,
 * on an edge and inside a region. Mirrors src/sparkquill/mathkit/peaks.py. Every
 * function that is exported gives back [value, steps, note, table].
 */
import { MathConvergenceError, MathError, MathLimitError, MathShapeError, MathUnsolvedError } from '../errors.js';
import { asFraction, coefficients, equation, onlyThese, simplify, solve, solveSystem } from './algebra.js';
import { diff } from './calculus.js';
// prettier-ignore
import { ZERO, add, compileReal, decimal, div, evalf, expand, has, isNum, isZero, letters, mul, num, power, sub, subs, sym, treeOf, walk } from './expr.js';
import * as mx from './matrix.js';
import { Q } from './rational.js';
import { row, say, table } from './spans.js';
import { namesOf, numbers, put } from './surfaces.js';

const TWO = num(2);
const MAX_STEPS = 200;
/** These have corners, edges or jumps, where no slope exists. */
const STEPS_OR_CORNERS = ['abs', 'floor', 'ceil', 'round', 'sign', 'min', 'max'];
const ROUGH = "The function has a corner, an edge or a jump. A peak or a valley right there isn't found this way.";

const place = (p) => `(${p.map(say).join(', ')})`;
const slope = (e, x) => simplify(diff(e, x));
const together = (names, values) => Object.fromEntries(names.map((n, i) => [n, values[i]]));
const several = (trees) => (trees.length > 1 ? ['seq', ...trees] : trees[0]);
const allZero = (es) => several(es.map((e) => equation(e, ZERO)));
const rounded = (v) => num(Q.parse(decimal(v)));
const range = (n) => Array.from({ length: n }, (_, k) => k);

/** The letters of a function and its rules, in the order of the coordinates. */
function sharedNames(parts) {
  const own = [...new Set(parts.flatMap(letters))].sort();
  for (const usual of [['x', 'y'], ['x', 'y', 'z']]) if (own.every((n) => usual.includes(n))) return usual; // prettier-ignore
  if (own.length > 4) throw new MathLimitError('This works with at most 4 letters.');
  return own;
}

/** Whether a function can have places without a slope: a root is one, too. */
function isRough(e) {
  const isRoot = (p) => p.kind === '^' && isNum(p.args[1]) && p.args[1].q.d > 1n && letters(p.args[0]).length > 0;
  return [...walk(e)].some((p) => (p.kind === 'f' && STEPS_OR_CORNERS.includes(p.name)) || isRoot(p));
}

/** The points where all the rules are 0 and they and the function have a value, from left to right. */
function levelPlaces(rules, names, whole) {
  // what has to be 0 so that a fraction is 0
  const tops = rules.map((r) => simplify(expand(asFraction(r)[0])));
  const steps = [];
  if (rules.some((r, i) => tops[i].key !== r.key && asFraction(r)[1].key !== '1')) steps.push(['A fraction is 0 if its top is 0.', allZero(tops)]);
  const [found, how] = solveSystem(tops.map((t) => [t, ZERO]), names); // prettier-ignore
  const out = new Map();
  for (const answer of found) {
    const p = names.map((n) => simplify(answer[n] ?? sym(n)));
    try {
      [whole, ...rules].forEach((part) => put(part, together(names, p)));
    } catch (err) {
      onlyThese(err, MathError);
      continue;
    }
    out.set(place(p), p);
  }
  const size = (v) => (letters(v).length ? Infinity : Math.round(evalf(v) * 1e9) / 1e9);
  const places = [...out.values()].map((p) => [p, p.map(size)]);
  places.sort(([, a], [, b]) => {
    const i = a.findIndex((v, k) => v !== b[k]);
    return i < 0 ? 0 : a[i] < b[i] ? -1 : 1;
  });
  return [places.map(([p]) => p), [...steps, ...how]];
}

// --- places where it's level --------------------------------------------------

/** Peak, valley or pass from the second derivatives at a level place, and the determinants that say so. */
function sortOf(second) {
  const small = second.map((_, k) => simplify(mx.det(second.slice(0, k + 1).map((r) => r.slice(0, k + 1)))));
  if (small.some((v) => letters(v).length)) return ['level all along', small];
  const signs = small.map((v) => (isZero(v) ? 0 : evalf(v) > 0 ? 1 : -1));
  if (signs.at(-1) === 0) return ['unclear', small];
  if (signs.every((s) => s > 0)) return ['valley', small];
  return [signs.every((s, k) => s === (k % 2 ? 1 : -1)) ? 'peak' : 'pass', small];
}

const secondOf = (e, names) => names.map((x) => names.map((y) => slope(slope(e, x), y)));

/** Every place where the surface is level, and what it is. */
export function critical(e) {
  const names = namesOf(e);
  if (names.length < 2 || names.length > 4) throw new MathShapeError('This needs a function of 2 to 4 letters, such as x^2 + y^2.');
  const slopes = names.map((x) => slope(e, x));
  const [places, how] = levelPlaces(slopes, names, e);
  const steps = [['At a level place, every slope is 0.', allZero(slopes)], ...how];
  if (!places.length)
    return ['none', [...steps, ['There is no such place.', null]], isRough(e) ? ROUGH : 'This function has no peak, no valley and no pass.', null];
  const second = secondOf(e, names);
  const rows = places.map((p) => {
    const at = together(names, p);
    const [kind, small] = sortOf(second.map((r) => r.map((v) => put(v, at))));
    const along = kind === 'unclear' && p.some((v) => letters(v).length);
    return [place(p), say(put(e, at)), say(small.at(-1)), along ? 'level all along' : kind];
  });
  steps.push(['The second derivatives tell peaks, valleys and passes apart.', table(second)]);
  let note = '';
  if (rows.some((r) => r[3] === 'unclear')) note = "Where the determinant is 0, the test can't tell. Try secondtest for this point.";
  else if (rows.some((r) => r[3] === 'level all along')) note = "Here, it's level along a whole curve.";
  else if (isRough(e)) note = ROUGH;
  return [rows.map((r) => r[0]).join(' or '), steps, note, { head: ['point', 'value', 'determinant', "it's a"], rows }];
}

/** What `run` gives, or null where there is no value. */
function valueOf(run, at) {
  try {
    const v = run(at);
    return Number.isNaN(v) || Math.abs(v) > 1e200 ? null : v;
  } catch (err) {
    onlyThese(err, MathError, RangeError);
    return null;
  }
}

/** What the values on a small circle around a point look like. */
function around(e, [x, y], point) {
  const f = compileReal(e);
  const [a, b] = point.map((v) => evalf(v));
  const here = f({ [x]: a, [y]: b });
  let [up, down] = [0, 0];
  for (let k = 0; k < 72; k += 1) {
    const t = (Math.PI * k) / 36;
    const v = valueOf(f, { [x]: a + 0.1 * Math.cos(t), [y]: b + 0.1 * Math.sin(t) });
    if (v === null) return '';
    if (v > here + 1e-13 * (1 + Math.abs(here))) up += 1;
    if (v < here - 1e-13 * (1 + Math.abs(here))) down += 1;
  }
  if (up === 72 || down === 72) {
    return `On a small circle around it, all the values are ${up ? 'higher' : 'lower'}. That looks like a ${up ? 'valley' : 'peak'}, but it's no proof.`;
  }
  if (up && down) return "On a small circle around it, some values are higher and some are lower, so it's neither a peak nor a valley.";
  return up || down ? `On a small circle around it, no value is ${up ? 'lower' : 'higher'}, but some are the same.` : "It's level all around.";
}

/** Peak, valley or pass at one point. */
export function secondTest(e, point) {
  const names = namesOf(e, point.length);
  if (names.length < 2) throw new MathShapeError('This needs a function of at least two letters.');
  const at = together(names, numbers(point));
  put(e, at);
  const first = names.map((x) => slope(e, x));
  const here = first.map((d) => put(d, at));
  const steps = [
    ['The slopes:', row(first)],
    [`At ${place(point)}, they are:`, row(here)],
  ];
  if (!here.every(isZero)) return ['not level', steps, 'Only a level place can be a peak, a valley or a pass.', null];
  const whole = secondOf(e, names);
  const second = whole.map((r) => r.map((v) => put(v, at)));
  const [kind, small] = sortOf(second);
  steps.push(["It's level there. The second derivatives:", table(whole)], [`At ${place(point)}:`, table(second)]);
  let words;
  if (names.length === 2) {
    const [[a, b], [, d]] = second;
    const formula = ['add', ['mul', treeOf(a), treeOf(d)], ['neg', ['pow', treeOf(b), ['num', '2']]]];
    steps.push(['Multiply the ones for the two axes, and take away the square of the mixed one.', ['rel', '=', ['sym', 'D'], formula]]);
    steps.push([`D is ${say(small.at(-1))}.`, null]);
    words = {
      pass: 'D is below 0, so it bends up one way and down another way: a pass.',
      valley: "D is above 0, so it bends the same way in every direction. The first number is above 0: up, so it's a valley.",
      peak: "D is above 0, so it bends the same way in every direction. The first number is below 0: down, so it's a peak.",
      unclear: "D is 0, and then this test can't tell.",
    }[kind];
  } else {
    steps.push([`The determinants of the squares in the upper left corner, from small to large: ${small.map(say).join(', ')}.`, null]);
    words = {
      valley: 'All of them are above 0: a valley.',
      peak: 'Their signs take turns, and the first one is below 0: a peak.',
      pass: 'They fit neither a valley nor a peak: a pass.',
      unclear: "The last one is 0, and then this test can't tell.",
    }[kind];
  }
  return [kind, [...steps, [words, null]], kind === 'unclear' && names.length === 2 ? around(e, names, point) : '', null];
}

/** The best stand-in of second degree close to a point. */
export function closeUp(e, point) {
  const names = namesOf(e, point.length);
  const at = together(names, numbers(point));
  const height = put(e, at);
  const first = names.map((x) => slope(e, x));
  const slopes = first.map((d) => put(d, at));
  const second = first.map((d) => names.map((y) => put(slope(d, y), at)));
  const ways = names.map((n, i) => sub(sym(n), point[i]));
  const parts = [height, ...slopes.map((m, i) => mul(m, ways[i]))];
  const bent = [];
  names.forEach((_, i) =>
    names.forEach((__, j) => {
      if (j < i) return;
      const size = i < j ? second[i][j] : simplify(div(second[i][j], TWO));
      if (isZero(size)) return;
      bent.push(i === j ? ['mul', treeOf(size), ['pow', treeOf(ways[i]), ['num', '2']]] : ['mul', treeOf(size), treeOf(ways[i]), treeOf(ways[j])]);
      parts.push(mul(size, ways[i], ways[j]));
    }),
  );
  const out = simplify(expand(add(...parts)));
  const steps = [
    [`The value at ${place(point)} is ${say(height)}, and the slopes are ${slopes.map(say).join(' and ')}.`, null],
    [`The second derivatives at ${place(point)}:`, table(second)],
    ['Half of each one on the diagonal goes with a square, and the mixed ones count in full.', bent.length > 1 ? ['add', ...bent] : (bent[0] ?? ['num', '0'])],
    ['Add the tangent plane, and tidy up.', treeOf(out)],
  ];
  return [out, steps, `It has the same value, the same slopes and the same bends at ${place(point)}.`, null];
}

/** A quadratic in two letters as squares. */
export function complete(e) {
  const names = letters(e);
  const wrong = () => new MathUnsolvedError('This needs a quadratic with two letters, such as x^2 + 4x*y + 5y^2.');
  if (names.length !== 2) throw wrong();
  const steps = [];
  const squares = [];
  let rest = expand(e);
  let left = [...names];
  while (left.length) {
    const shapes = Object.fromEntries(left.map((n) => [n, coefficients(rest, n)]));
    if (Object.values(shapes).some((c) => !c || c.length > 3 || (c.length === 3 && !isNum(c[2])))) throw wrong();
    const x = left.find((n) => shapes[n].length === 3);
    if (!x) break;
    const [, b, a] = shapes[x];
    const inside = simplify(add(sym(x), simplify(div(b, mul(TWO, a)))));
    const square = mul(a, power(inside, TWO));
    rest = expand(sub(rest, expand(square)));
    squares.push([a, inside]);
    left = left.filter((n) => n !== x);
    steps.push([`Everything with ${x} goes into one square.`, treeOf(square)], ["What's left over:", treeOf(simplify(rest))]);
  }
  if (!squares.length) throw new MathUnsolvedError('There is no square in it.', { hint: 'A product such as x*y is a pass: ((x + y)/2)^2 - ((x - y)/2)^2.' });
  const out = add(...squares.map(([a, s]) => mul(a, power(s, TWO))), rest);
  const signs = new Set(squares.map(([a]) => evalf(a) > 0));
  let note = `The ${signs.has(true) ? 'lowest' : 'highest'} value is ${say(rest)}, where every square is 0.`;
  if (letters(rest).length) note = 'One letter is left without a square, so it goes up and down without end.';
  else if (signs.size === 2) note = "One square is added and one is taken away, so it's a pass: there's no lowest and no highest value.";
  return [out, steps, note, null];
}

// --- on an edge ---------------------------------------------------------------

/** Places from about -60 to 60, close together in the middle. */
const spread = (k, n) => Math.tan((1.55 * (2 * k - n)) / n);

/** The lowest and the highest value that turns up when many places on the edge, or in the region, are tried. */
function further(e, rules, names, inside) {
  if (rules.length !== 1 || names.length < 2 || names.length > 3) return null;
  const [f, g] = [compileReal(e), compileReal(rules[0])];
  const flat = names.length === 2;
  const last = names.at(-1);
  const line = range(flat ? 161 : 61).map((k) => spread(k, flat ? 160 : 60));
  const side = range(flat ? 61 : 17).map((k) => spread(k, flat ? 60 : 16) + 0.0137);
  let [low, high] = [Infinity, -Infinity];
  for (const first of flat ? side.map((a) => [a]) : side.flatMap((a) => side.map((b) => [a, b]))) {
    const at = together(names.slice(0, -1), first);
    const size = (v) => valueOf(g, { ...at, [last]: v });
    let [before, was] = [null, 0];
    for (const v of line) {
      const now = size(v);
      let goal = null;
      if (inside) goal = now !== null && now <= 0 ? v : null;
      else if (now !== null && before !== null && now < 0 !== before < 0) {
        let [a, b] = [was, v];
        for (let i = 0; i < 40; i += 1) {
          const middle = (a + b) / 2;
          const s = size(middle);
          if (s === null) break;
          if (s < 0 === before < 0) a = middle;
          else b = middle;
        }
        const s = size(a);
        goal = s !== null && Math.abs(s) < 1e-6 * (1 + Math.abs(a)) ? a : null;
      }
      const height = goal === null ? null : valueOf(f, { ...at, [last]: goal });
      if (height !== null) [low, high] = [Math.min(low, height), Math.max(high, height)];
      [before, was] = [now, v];
    }
  }
  return [low, high];
}

/** The smallest and the largest of some values in words, unless there are smaller or larger ones further out. */
function summary(e, rows, seen, where) {
  const ordered = rows.map(([, v]) => [v, evalf(v)]).sort((a, b) => a[1] - b[1]);
  const [[small, from], [large, to]] = [ordered[0], ordered.at(-1)];
  const [low, high] = seen ?? [Infinity, -Infinity];
  const room = (v) => 1e-6 * (1 + Math.abs(v));
  const [hasLow, hasHigh] = [low >= from - room(from), high <= to + room(to)];
  if (!(hasLow && hasHigh) && (isRough(e) || where === 'inside the corners')) {
    throw new MathUnsolvedError(
      "Somewhere here, the function has a corner, a jump or no value. SparkQuill can't find the smallest and the largest value then.",
    );
  }
  if (hasLow && hasHigh) return [`smallest ${say(small)}, largest ${say(large)}`, ''];
  if (hasLow || hasHigh) {
    const words = `There is no ${hasLow ? 'largest' : 'smallest'} value: ${where}, the values keep ${hasLow ? 'growing' : 'falling'}, or come closer and closer to a number without reaching it.`;
    return [hasLow ? `smallest ${say(small)}` : `largest ${say(large)}`, words];
  }
  const words = `These are only the best places close by. Elsewhere ${where}, there are smaller and larger values.`;
  return [rows.map(([p, v]) => `${say(v)} at ${place(p)}`).join(' or '), words];
}

/** The candidates on the edge: a point, its value and the multiplier, if there is just one rule. */
function edge(e, rules, names) {
  const f = names.map((x) => slope(e, x));
  const gs = rules.map((g) => names.map((x) => slope(g, x)));
  const steps = [
    ['The gradient of the function:', row(f)],
    ...gs.map((g, k) => [`The gradient of the ${gs.length === 1 ? 'rule' : `rules, number ${k + 1}`}:`, row(g)]),
  ];
  let turns;
  let words;
  if (rules.length === 1) {
    turns = names.flatMap((_, i) => names.slice(i + 1).map((__, k) => [i, i + 1 + k]));
    turns = turns.map(([i, j]) => simplify(expand(sub(mul(f[i], gs[0][j]), mul(f[j], gs[0][i])))));
    words = 'At the best places, both arrows lie on one line. Then multiplying crosswise gives the same.';
  } else if (rules.length === names.length - 1) {
    turns = [simplify(expand(mx.det([f, ...gs])))];
    words = 'At the best places, the first arrow is a mix of the others. Then their determinant is 0.';
  } else {
    throw new MathShapeError(`With ${names.length} letters, this takes one rule${names.length > 2 ? ` or ${names.length - 1}` : ''}.`);
  }
  turns = turns.filter((t) => !isZero(t));
  if (!turns.length) throw new MathUnsolvedError('The function has the same value everywhere on this edge, or on each of its pieces.');
  steps.push([words, allZero(turns)], [rules.length === 1 ? 'Together with the rule:' : 'Together with the rules:', allZero(rules)]);
  const [places, how] = levelPlaces([...turns, ...rules], names, e);
  if (places.some((p) => p.some((v) => letters(v).length))) {
    throw new MathUnsolvedError("The best places form a whole curve here, and SparkQuill can't list them.");
  }
  const out = places.map((p) => {
    const at = together(names, p);
    if (rules.length > 1) return [p, put(e, at), ''];
    const i = gs[0].findIndex((d) => !isZero(put(d, at)));
    return [p, put(e, at), i < 0 ? '-' : say(simplify(div(put(f[i], at), put(gs[0][i], at))))];
  });
  return [out, [...steps, ...how]];
}

/** The smallest and the largest value on a curve or a surface. */
export function lagrange(e, rules) {
  const gs = rules.map(([a, b]) => expand(sub(a, b)));
  const names = sharedNames([e, ...gs]);
  if (names.length < 2 || gs.some((g) => !letters(g).length)) {
    throw new MathShapeError('This needs a function and a rule with its letters, such as x + y = 10.');
  }
  const [found, steps] = edge(e, gs, names);
  if (!found.length) return ['none', [...steps, ['There is no such place.', null]], '', null];
  steps.push(['Compare the values at these places.', null]);
  const [value, note] = summary(e, found, further(e, gs, names, false), names.length === 2 ? 'on the curve' : 'on the surface');
  if (gs.length === 1) return [value, steps, note, { head: ['point', 'value', 'multiplier'], rows: found.map(([p, v, t]) => [place(p), say(v), t]) }];
  const rows = found.map(([p, v]) => [place(p), say(v)]);
  return [value, steps, names.length === 3 ? 'This is right as long as the curve is closed.' : note, { head: ['point', 'value'], rows }];
}

// --- inside a region ----------------------------------------------------------

/** Whether a point is really inside a polygon, and not on its edge. */
function isInside([x, y], corners) {
  let inside = false;
  for (const [i, [a, b]] of corners.entries()) {
    const [c, d] = corners[(i + 1) % corners.length];
    const turn = (c - a) * (y - b) - (d - b) * (x - a);
    const between = (v, s, t) => Math.min(s, t) - 1e-9 <= v && v <= Math.max(s, t) + 1e-9;
    if (Math.abs(turn) < 1e-9 && between(x, a, c) && between(y, b, d)) return false;
    if (b > y !== d > y && x < ((c - a) * (y - b)) / (d - b) + a) inside = !inside;
  }
  return inside;
}

/** The level places inside a region. `isIn` tells whether a point is inside. */
function levelInside(e, names, isIn) {
  const slopes = names.map((x) => slope(e, x));
  const [places, how] = levelPlaces(slopes, names, e);
  if (places.some((p) => p.some((v) => letters(v).length))) {
    throw new MathUnsolvedError("The function is level along a whole curve here, and SparkQuill can't list these places.");
  }
  const inner = places.filter((p) => isIn(p.map((v) => evalf(v))));
  const words = places.length ? `${inner.length || 'None'} of these places ${inner.length === 1 ? 'is' : 'are'} inside the region.` : 'There is no such place.';
  const steps = [['First the inside. At a level place, every slope is 0.', allZero(slopes)], ...how, [words, null]];
  return [inner.map((p) => ['inside', p, put(e, together(names, p))]), steps];
}

/** The lowest and the highest value on a grid of points inside a polygon. */
function sampled(e, names, corners) {
  const f = compileReal(e);
  const [[left, right], [bottom, top]] = [0, 1].map((k) => corners.map((c) => c[k])).map((c) => [Math.min(...c), Math.max(...c)]);
  let [low, high] = [Infinity, -Infinity];
  for (let i = 0; i < 40; i += 1) {
    for (let j = 0; j < 40; j += 1) {
      const p = [left + ((right - left) * (i + 0.4871)) / 40, bottom + ((top - bottom) * (j + 0.5113)) / 40];
      if (!isInside(p, corners)) continue;
      const v = valueOf(f, together(names, p));
      if (v === null) return [-Infinity, Infinity];
      [low, high] = [Math.min(low, v), Math.max(high, v)];
    }
  }
  return [low, high];
}

function bestOf(e, rows, steps, seen, where) {
  if (!rows.length) return ['none', [...steps, ['There is no such place.', null]], '', null];
  const [value, note] = summary(e, rows.map(([, p, v]) => [p, v]), seen, where); // prettier-ignore
  const cells = { head: ['where', 'point', 'value'], rows: rows.map(([w, p, v]) => [w, place(p), say(v)]) };
  return [value, [...steps, ['Compare the values at all these places.', null]], note, cells];
}

/** The smallest and the largest value where `left <= right`. */
export function withinRule(e, left, right) {
  const rule = expand(sub(left, right));
  const names = sharedNames([e, rule]);
  const size = compileReal(rule);
  const [inner, steps] = levelInside(e, names, (p) => size(together(names, p)) < -1e-12);
  const [outer, more] = edge(e, [rule], names);
  const rows = [...inner, ...outer.map(([p, v]) => ['edge', p, v])];
  return bestOf(e, rows, [...steps, ['Now the edge.', equation(left, right)], ...more], further(e, [rule], names, true), 'in the region');
}

/** The same in a rectangle, from two opposite corners, or in a shape with straight edges. */
export function withinCorners(e, given) {
  const names = sharedNames([e]);
  if (names.length !== 2 || given.some((p) => p.length !== 2)) throw new MathShapeError('Corners need a function of two letters, and two coordinates each.');
  given.forEach(numbers);
  let corners = given;
  if (given.length === 2) {
    const [[a, b], [c, d]] = given;
    corners = [[a, b], [c, b], [c, d], [a, d]]; // prettier-ignore
  }
  if (corners.length > 12) throw new MathLimitError('A region can have at most 12 corners.');
  const flat = corners.map((p) => p.map((v) => evalf(v)));
  const next = (list, i) => list[(i + 1) % list.length];
  const area = flat.reduce((sum, [a, b], i) => sum + a * next(flat, i)[1] - b * next(flat, i)[0], 0);
  if (Math.abs(area) < 1e-12) throw new MathShapeError("These corners don't make a region.");
  const [rows, steps] = levelInside(e, names, (p) => isInside(p, flat));
  const t = sym('t');
  corners.forEach((p, i) => {
    const q = next(corners, i);
    const way = p.map((a, k) => simplify(sub(q[k], a)));
    const still = way.findIndex(isZero);
    const letter = still < 0 ? 't' : names[1 - still];
    const line = still < 0 ? together(names, p.map((a, k) => simplify(add(a, mul(t, way[k]))))) : { [names[still]]: p[still] }; // prettier-ignore
    const [low, high] = still < 0 ? [0, 1] : [evalf(p[1 - still]), evalf(q[1 - still])].sort((a, b) => a - b);
    const on = simplify(expand(subs(e, line)));
    const words = still < 0 ? `The edge from ${place(p)} to ${place(q)}, with t from 0 to 1:` : `The edge where ${names[still]} = ${say(p[still])}:`;
    steps.push([words, treeOf(on)]);
    const rise = slope(on, letter);
    if (isZero(rise)) return;
    const found = solve(rise, ZERO, letter);
    const turns = found.periodic ? found.exact.flatMap((v) => range(81).map((k) => simplify(subs(v, { n: num(k - 40) })))) : found.exact;
    for (const v of [...turns, ...found.rounded.map(rounded)]) {
      if (letters(v).length || has(v, '#i') || !(low + 1e-12 < evalf(v) && evalf(v) < high - 1e-12)) continue;
      const at = Object.fromEntries(names.map((n) => [n, line[n] ? simplify(subs(line[n], { [letter]: v })) : v]));
      rows.push(['edge', names.map((n) => at[n]), put(e, at)]);
      steps.push([`It's level at ${letter} = ${say(v)}.`, equation(rise, ZERO)]);
    }
  });
  rows.push(...corners.map((p) => ['corner', p, put(e, together(names, p))]));
  return bestOf(e, rows, steps, sampled(e, names, flat), 'inside the corners');
}

// --- downhill in small steps --------------------------------------------------

/** Six digits, and 0 for what's only left over from rounding. */
export const shown = (v) => (Math.abs(v) < 1e-9 ? '0' : decimal(v, 6));

/** Steps against the gradient, with a table. */
export function descend(e, start, size, count) {
  const names = namesOf(e, start.length);
  numbers([...start, size]);
  if (!(count >= 1 && count <= MAX_STEPS)) throw new MathLimitError(`The number of steps is a whole number from 1 to ${MAX_STEPS}.`);
  const slopes = names.map((x) => slope(e, x));
  const f = compileReal(e);
  const runs = slopes.map((d) => compileReal(d));
  const h = evalf(size);
  let p = start.map((v) => evalf(v));
  const rows = [];
  const show = new Set(count <= 12 ? range(count + 1) : range(11).map((k) => Math.floor((2 * k * count + 10) / 20)));
  for (let k = 0; k <= count; k += 1) {
    const at = together(names, p);
    const height = f(at);
    if (Number.isNaN(height) || Math.max(...[...p, height].map(Math.abs)) > 1e12) {
      throw new MathConvergenceError('The steps jump further and further away.', { hint: 'Take a smaller step size.' });
    }
    if (show.has(k)) rows.push([String(k), ...p.map(shown), shown(height)]);
    if (k < count) p = p.map((v, i) => v - h * runs[i](at));
  }
  const steps = [
    ['The gradient points uphill:', row(slopes)],
    [`So go against it. Each new point is the old one minus ${say(size)} times the gradient there.`, null],
  ];
  return [`(${p.map(shown).join(', ')})`, steps, 'These are decimals, rounded to 6 digits.', { head: ['step', ...names, 'value'], rows }];
}
