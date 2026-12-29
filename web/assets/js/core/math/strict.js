/**
 * Slopes and areas with proof: slopes from both sides, places that a theorem
 * promises, sums from above and from below, and rests of polynomials. Mirrors
 * src/sparkquill/mathkit/strict.py. A function gives back
 * [value, steps, note, table].
 */
import { MathDomainError, MathLimitError, MathUnsolvedError } from '../errors.js';
import { Solutions, between, equation, onlyThese, simplify, solve } from './algebra.js';
import { diff, limit, nsolve, taylor, withoutBars } from './calculus.js';
// prettier-ignore
import { ZERO, add, compileReal, decimal, div, evalf, has, isNum, isZero, letters, mul, neg, num, power, sameValue, sub, subs, sym,
  treeOf } from './expr.js';
// prettier-ignore
import { attempt, checkEnds, checkPlace, exists, isEndless, isExpr, letterOf, show, sizeOf, steepest, valueAt, word } from './gaps.js';
import { errorOf, line, say, simplest } from './nearness.js';
import { Q, sortBy } from './rational.js';
import { cornersOf, stretch, turning } from './shape.js';

const MAX_CUTS = 40;
const MAX_POPCORN = 2000;
const MAX_ORDER = 12;
const LONG = 1_000_000_000n; // a sum with a longer number below the line is shown as a decimal
const LOOKS = 200; // so many places are tried for an equation without an exact method
const NONE = 'none';
const WILD = 'wild';
const NO_SLOPE = word('no slope');
const NO_PLACE = word('no place');

const { abs, max, min, floor } = Math;
const slopeOf = (e, x) => simplify(diff(e, x));
const lessThan = (a, b) => evalf(a) < evalf(b);

// --- slopes -----------------------------------------------------------------

const beside = (run, x, at, way) => [4, 5, 6].some((k) => exists(run, x, evalf(at) + way * 10 ** -k));

/** The slope from one side: a number, endless, `none` without values, or `wild`. */
function sideSlope(e, x, at, height, way) {
  if (!beside(compileReal(e), x, at, way)) return NONE;
  const plain = withoutBars(e, x, evalf(at), way);
  const [here, slope] = [valueAt(plain, x, at), valueAt(diff(plain, x), x, at)];
  if (here && slope && sameValue(here, height)) return slope;
  return attempt(() => limit(div(sub(plain, height), sub(sym(x), at)), x, at, way), MathDomainError) ?? WILD;
}

/** Whether the values from one side go to the value at the place. */
function joins(e, x, at, height, way) {
  const plain = withoutBars(e, x, evalf(at), way);
  const here = valueAt(plain, x, at) ?? attempt(() => limit(plain, x, at, way), MathDomainError);
  return here !== null && sameValue(here, height);
}

/** Two sides without one number for the slope: [value, note]. */
function noSlope(real) {
  const endless = real.filter(isEndless);
  if (endless.length < real.length) return [NO_SLOPE, 'From one side, the slopes grow without end.'];
  if (real.length === 2 && real[0].key !== real[1].key) {
    return [word('a tip'), 'The slopes grow without end on both sides, one up and one down.'];
  }
  return [word('an upright tangent'), "The slopes grow without end, so there's no number for the slope."];
}

/** The slope at one place, from both sides: a number, a corner, a tip, an upright tangent, or no slope at all. */
export function slopeKind(e, at) {
  const x = letterOf(e);
  checkPlace(at);
  const value = valueAt(e, x, at);
  const height = value ?? limit(e, x, at);
  const where = `${x} = ${say(at)}`;
  if (!value && isEndless(height)) throw new MathDomainError(`There's a pole at ${where}, so there's no slope.`);
  const steps = [
    line(value ? `At ${where}, the value is ${say(height)}.` : `There is no value at ${where}. The limit there is ${say(height)}, so take that as the value.`),
  ];
  const run = compileReal(e);
  if (value && [-1, 1].some((way) => beside(run, x, at, way) && !joins(e, x, at, height, way))) {
    return [NO_SLOPE, steps, "There's a gap at this place, and where there's a slope, there's no gap."];
  }
  const sides = [-1, 1].map((way) => sideSlope(e, x, at, height, way));
  steps.push(
    line('Look at the slope of the line from this point to a point close by, and let the other point come closer:', [
      'div',
      treeOf(sub(e, height)),
      treeOf(sub(sym(x), at)),
    ]),
  );
  const words = { [NONE]: 'no values', [WILD]: 'no limit' };
  const table = { head: ['from the left', 'from the right'], rows: [sides.map((s) => (isExpr(s) ? say(s) : words[s]))] };
  const real = sides.filter((s) => s !== NONE);
  if (!real.length) throw new MathDomainError('The function has no values around this place.');
  if (real.includes(WILD)) return [NO_SLOPE, steps, 'From at least one side, the slopes of these lines never settle down.', table];
  if (real.some(isEndless)) {
    const [kind, note] = noSlope(real);
    return [kind, steps, note, table];
  }
  if (real.length === 2 && !sameValue(...real)) return [word('a corner'), steps, 'Both sides have a slope, but not the same one.', table];
  const alone = 'The function only has values on one side, and this is the slope from there.';
  return [real[0], steps, real.length === 2 ? 'Both sides agree.' : alone, table];
}

const GLUE_HINT = { hint: 'An example: smoothglue(x^2, a*x + b, 3).' };

/** The two numbers that make two pieces meet at a place, with the same value and the same slope. */
export function smoothGlue(left, right, at) {
  checkPlace(at);
  const names = [...new Set([...letters(left), ...letters(right)])].sort();
  const x = names.includes('x') ? 'x' : (names[0] ?? 'x');
  const rest = names.filter((n) => n !== x);
  if (rest.length !== 2) throw new MathDomainError('This needs two more letters, for the numbers that you look for.', GLUE_HINT);
  const pairs = () => [[left, right], [left, right].map((p) => diff(p, x))].map((pair) => pair.map((p) => simplify(subs(p, { [x]: at }))));
  const sides = attempt(pairs, MathDomainError);
  if (!sides) throw new MathDomainError(`One of the pieces has no value or no slope at ${x} = ${say(at)}.`);
  const rows = sides.map(([a, b]) => {
    const gap = simplify(sub(a, b));
    const parts = rest.map((n) => simplify(diff(gap, n)));
    if (parts.some((p) => letters(p).length)) throw new MathUnsolvedError('The two numbers may only be multiplied by something, and added.', GLUE_HINT);
    return [...parts, simplify(neg(subs(gap, Object.fromEntries(rest.map((n) => [n, ZERO])))))];
  });
  const [[a, b, u], [c, d, v]] = rows;
  const steps = [
    line('The two values have to be the same:', ['rel', '=', ...sides[0].map(treeOf)]),
    line('The two slopes have to be the same, too:', ['rel', '=', ...sides[1].map(treeOf)]),
  ];
  const whole = simplify(sub(mul(a, d), mul(b, c)));
  if (isZero(whole)) throw new MathDomainError("These two conditions don't fix the two numbers.", GLUE_HINT);
  const out = [sub(mul(u, d), mul(b, v)), sub(mul(a, v), mul(c, u))].map((p) => simplify(div(p, whole)));
  steps.push(line('Two equations and two letters: solve them together.'));
  return [out, steps, `${rest[0]} = ${say(out[0])} and ${rest[1]} = ${say(out[1])}. Now there's no gap and no corner.`];
}

// --- places that a theorem promises -----------------------------------------

/** The zeros where the sign changes, as decimals, for an equation without an exact method. */
function roundedPlaces(d, x, low, high) {
  const [run, a, width] = [compileReal(d), evalf(low), evalf(high) - evalf(low)];
  const marks = Array.from({ length: LOOKS }, (_, k) => a + (width * (k + 0.5)) / LOOKS);
  const heights = marks.map((v) => attempt(() => run({ [x]: v }), MathDomainError) ?? 0);
  const out = new Solutions(x);
  out.rounded = marks.slice(1).flatMap((q, i) => (heights[i] * heights[i + 1] < 0 ? [nsolve(d, x, marks[i], q)] : []));
  return out;
}

function placesOf(left, right, x, low, high) {
  const d = simplify(sub(left, right));
  if (!has(d, x)) return isZero(d) ? new Solutions(x, [[low, high, false, false]]) : new Solutions(x);
  try {
    return between(solve(left, right, x), low, high, false, false);
  } catch (err) {
    onlyThese(err, MathUnsolvedError);
    const found = roundedPlaces(d, x, low, high);
    if (!found.rounded.length) throw err;
    return found;
  }
}

const isAny = (s) => Boolean(s.exact.length || s.rounded.length || s.ranges?.length);

/** Where a function is level between two ends with the same value. */
export function rolle(e, from, to) {
  const x = letterOf(e);
  checkEnds(from, to);
  const [low, high] = stretch(e, x, from, to);
  const values = [low, high].map((p) => valueAt(e, x, p));
  const steps = [line(`At ${x} = ${say(low)}, the value is ${say(values[0])}. At ${x} = ${say(high)}, it's ${say(values[1])}.`)];
  if (!sameValue(...values)) {
    const note = "The two values are different, so Rolle's theorem says nothing. The mean value theorem does: try meanvalue.";
    return [word('no promise'), steps, note];
  }
  const d = slopeOf(e, x);
  const found = placesOf(d, ZERO, x, low, high);
  steps.push(line('The two values are the same. Take the derivative:', treeOf(d)), line('Where is it 0?', equation(d, ZERO)));
  if (found.ranges?.length) return [found, steps, 'The function is level everywhere.'];
  const corners = cornersOf(e, d, x, low, high);
  const where = corners.length ? ` There's no slope at ${x} = ${corners.map(say).join(', ')}.` : '';
  if (!isAny(found)) return [NO_PLACE, steps, `The theorem needs a slope at every place in between.${where}`];
  const promise = 'Between two places with the same value, a function with a slope everywhere is level somewhere.';
  return [found, steps, corners.length ? `Here it's level, though the theorem promised nothing.${where}` : promise];
}

/** Where the slopes of two functions have the same ratio as their changes from end to end. */
export function cauchyMean(f, g, low, high) {
  const names = [...new Set([...letters(f), ...letters(g)])];
  if (names.length !== 1) {
    throw new MathDomainError('This needs two functions with the same letter.', { hint: 'An example: cauchymean(x^3, x^2, 0, 2).' });
  }
  const [x] = names;
  checkEnds(low, high);
  const changes = [f, g].map((e) => {
    if (letters(e).length) stretch(e, x, low, high);
    return simplify(sub(valueAt(e, x, high), valueAt(e, x, low)));
  });
  const slopes = [f, g].map((e) => slopeOf(e, x));
  const [left, right] = [mul(slopes[0], changes[1]), mul(slopes[1], changes[0])].map((p) => simplify(p));
  const steps = [
    line(`From end to end, the first function changes by ${say(changes[0])}, and the second one by ${say(changes[1])}.`),
    line('The derivative of the first one:', treeOf(slopes[0])),
    line('The derivative of the second one:', treeOf(slopes[1])),
    line('Now each derivative times the change of the other function:', equation(left, right)),
  ];
  const found = placesOf(left, right, x, low, high);
  if (!isAny(found)) return [NO_PLACE, steps, 'The theorem needs a slope of both functions at every place in between.'];
  if (found.ranges?.length) return [found, steps, "Here it's true everywhere."];
  const ratio = isZero(changes[1]) ? '' : ` The changes have the ratio ${say(simplify(div(...changes)))}.`;
  return [found, steps, `There, the two slopes have the same ratio as the two changes.${ratio}`];
}

/** The places between two ends where a function has a certain slope. */
export function whereSlope(e, slope, from, to) {
  const x = letterOf(e);
  checkPlace(slope);
  checkEnds(from, to);
  const [low, high] = stretch(e, x, from, to);
  const d = slopeOf(e, x);
  const ends = [low, high].map((p) => valueAt(d, x, p));
  const steps = [line('Take the derivative:', treeOf(d))];
  let isPromised = false;
  if (ends.every(Boolean)) {
    const [a, b, m] = [...ends, slope].map((v) => evalf(v));
    const isBetween = min(a, b) < m && m < max(a, b);
    isPromised = isBetween && !cornersOf(e, d, x, low, high).length;
    steps.push(line(`At the two ends, the slope is ${say(ends[0])} and ${say(ends[1])}. ${say(slope)} is ${isBetween ? '' : 'not '}between them.`));
  }
  steps.push(line('Solve this:', equation(d, slope)));
  const found = placesOf(d, slope, x, low, high);
  if (!isAny(found)) return [NO_PLACE, steps, 'No theorem promised one.'];
  const promise = "A derivative never skips a number, even if it has gaps. That's Darboux's theorem.";
  return [found, steps, isPromised ? promise : "No theorem promised this place, but it's there."];
}

const factorial = (n) => (n < 2 ? 1 : n * factorial(n - 1));

/** The place in between where the next derivative gives the rest of a Taylor polynomial exactly. */
export function restPlace(e, at, order, place) {
  const x = letterOf(e);
  checkPlace(at);
  checkPlace(place);
  if (order < 0 || order > MAX_ORDER) throw new MathDomainError(`The degree has to be a whole number from 0 to ${MAX_ORDER}.`);
  if (sameValue(at, place)) throw new MathDomainError('The two places have to be different.');
  const ends = lessThan(at, place) ? [at, place] : [place, at];
  stretch(e, x, ...ends);
  const n = order + 1;
  const p = taylor(e, x, at, order);
  let d = e;
  for (let k = 0; k < n; k += 1) d = slopeOf(d, x);
  const [guess, truth] = [p, e].map((k) => simplify(subs(k, { [x]: place })));
  const rest = simplify(sub(truth, guess));
  const goal = simplify(div(mul(rest, num(factorial(n))), power(sub(place, at), num(n))));
  const way = say(simplify(sub(place, at)));
  const steps = [
    line('The Taylor polynomial:', treeOf(p)),
    line(`At ${x} = ${say(place)}, it gives ${say(guess)}, and the function gives ${say(truth)}. The rest is ${say(rest)}.`),
    line(
      `The rest is the derivative number ${n} at a place in between, times (${way})^${n}/${n}!. So that derivative has to be ${say(goal)} there:`,
      equation(d, goal),
    ),
  ];
  const found = placesOf(d, goal, x, ...ends);
  if (!isAny(found)) return [NO_PLACE, steps, `The theorem needs a derivative number ${n} everywhere in between.`];
  const every = 'This derivative is the same everywhere, so every place in between works.';
  return [found, steps, found.ranges?.length ? every : "Taylor's theorem promises such a place between the two."];
}

// --- sums from above and from below -----------------------------------------

/** A sum, exact as long as all parts are fractions. */
function summed(parts) {
  if (parts.every((p) => isExpr(p) && isNum(p))) {
    const total = parts.reduce((t, p) => t.add(p.q), new Q(0));
    return total.d < LONG ? num(total) : Number(decimal(total.toNumber()));
  }
  const out = parts.reduce((t, p) => t + sizeOf(p), 0);
  return abs(out) < 1e-12 ? 0 : Number(decimal(out));
}

const heightAt = (e, x, at) => (isExpr(at) ? valueAt(e, x, at) : compileReal(e)({ [x]: at }));
const times = (v, width) => (isExpr(v) ? simplify(mul(v, width)) : v * evalf(width));
const opposite = (v) => (isExpr(v) ? simplify(neg(v)) : -v);

function cutsOf(low, high, n) {
  if (n < 1 || n > MAX_CUTS) throw new MathLimitError(`The number of pieces has to be from 1 to ${MAX_CUTS}.`);
  checkEnds(low, high);
  return Array.from({ length: n + 1 }, (_, k) => simplify(add(low, mul(sub(high, low), num(new Q(k, n))))));
}

function checkCuts(points) {
  if (points.length < 2 || points.length > MAX_CUTS + 1) throw new MathLimitError(`This needs a list of 2 to ${MAX_CUTS + 1} places.`);
  points.forEach(checkPlace);
  if (points.slice(1).some((b, i) => !lessThan(points[i], b))) throw new MathDomainError('The places have to get larger from left to right.');
}

/** The places between two ends where a function turns or has a corner. */
function turnsOf(e, x, low, high) {
  const d = slopeOf(e, x);
  const found = isZero(d) ? new Solutions(x) : between(turning(d, x), low, high, false, false);
  return [...found.exact, ...found.rounded, ...cornersOf(e, d, x, low, high)];
}

/** The lower and the upper sum: in each piece, the lowest and the highest value times the width. */
export function darboux(e, points) {
  const x = letterOf(e);
  checkCuts(points);
  const turns = letters(e).length ? turnsOf(e, x, ...stretch(e, x, points[0], points[points.length - 1])) : [];
  const [rows, lows, highs] = [[], [], []];
  for (const [i, b] of points.slice(1).entries()) {
    const a = points[i];
    const inside = turns.filter((p) => evalf(a) < sizeOf(p) && sizeOf(p) < evalf(b));
    const values = sortBy([a, ...inside, b].map((p) => heightAt(e, x, p)), sizeOf); // prettier-ignore
    const [low, high] = [values[0], values[values.length - 1]];
    const width = simplify(sub(b, a));
    lows.push(times(low, width));
    highs.push(times(high, width));
    rows.push([say(a), say(b), show(low), show(high)]);
  }
  const out = [summed(lows), summed(highs)];
  const gap = summed([...highs, ...lows.map(opposite)]);
  const steps = [
    line('In each piece, find the lowest and the highest value.'),
    line('Add up width times value, once with all the lowest and once with all the highest ones.'),
  ];
  const [from, to, apart] = [...out, gap].map((v) => (isExpr(v) ? show(v) : decimal(v)));
  const note = `With ${rows.length} piece${rows.length === 1 ? '' : 's'}, the integral is from ${from} to ${to}. The two sums are ${apart} apart.`;
  return [out, steps, note, { head: ['from', 'to', 'lowest', 'highest'], rows }];
}

export const darbouxEven = (e, low, high, n) => darboux(e, cutsOf(low, high, n));

/** The room between the two sums times the number of pieces, for a function that only goes one way. */
function oneWay(low, high, width, small) {
  const change = simplify(sub(high, low));
  const size = evalf(change) >= 0 ? change : simplify(neg(change));
  const room = simplify(mul(size, width));
  const why = 'In each piece, the lowest and the highest value are at the ends, so the differences add up to the whole change';
  const steps = [
    line(`The function only goes one way. ${why}, ${say(size)}.`),
    line(`With n pieces, the two sums are (${say(room)})/n apart. That has to be below ${say(small)}.`),
  ];
  return [room, steps, "One less isn't enough."];
}

/** The same for any function, from its steepest place. */
function anyWay(e, low, high, width, small) {
  const [most, more] = steepest(e, low, high);
  const room = isExpr(most) ? simplify(mul(most, power(width, num(2)))) : most * evalf(width) ** 2;
  const why = `The slope never has a larger size than ${show(most)}. So in a piece of the width w`;
  const steps = [
    ...more,
    line(`${why}, the lowest and the highest value are at most (${show(most)})*w apart.`),
    line(`With n pieces, the two sums are at most (${show(room)})/n apart. That has to be below ${say(small)}.`),
  ];
  return [room, steps, "That's enough for sure. Often, fewer pieces do it, too."];
}

/** How many pieces of the same width bring the upper and the lower sum closer together than the error. */
export function enoughPieces(e, from, to, error) {
  const [x, small] = [letterOf(e), errorOf(error)];
  checkEnds(from, to);
  const width = simplify(sub(to, from));
  if (!letters(e).length) return [num(1), [line('The function is level, so the two sums are the same.')], ''];
  const [low, high] = stretch(e, x, from, to);
  const turns = turnsOf(e, x, low, high).map(sizeOf);
  const [first, last] = [low, high].map((p) => valueAt(e, x, p));
  const run = compileReal(e);
  const heights = [evalf(first), ...sortBy(turns, (t) => t).map((t) => run({ [x]: t })), evalf(last)];
  const climbs = heights.slice(1).map((h, i) => h - heights[i]);
  const goesOneWay = climbs.every((c) => c >= -1e-12) || climbs.every((c) => c <= 1e-12);
  const [room, steps, note] = goesOneWay ? oneWay(first, last, width, small) : anyWay(e, low, high, width, small);
  const n = isExpr(room) && isNum(room) ? Number(room.q.div(small).floor()) + 1 : floor(sizeOf(room) / small.toNumber()) + 1;
  return [num(n), steps, n > 1 ? note : ''];
}

/** A Riemann sum with your own cuts and your own place in each piece. */
export function cutSum(e, points, tags) {
  const x = letterOf(e);
  checkCuts(points);
  const n = points.length - 1;
  if (tags.length !== n) throw new MathDomainError(`${n + 1} cuts make ${n} pieces, so this needs ${n} places to look at.`);
  const [rows, parts, widths] = [[], [], []];
  for (const [i, t] of tags.entries()) {
    const [a, b] = [points[i], points[i + 1]];
    checkPlace(t);
    if (evalf(t) < evalf(a) - 1e-12 || evalf(t) > evalf(b) + 1e-12) throw new MathDomainError(`${say(t)} isn't between ${say(a)} and ${say(b)}.`);
    const v = valueAt(e, x, t);
    if (!v) throw new MathDomainError(`There's no value at ${x} = ${say(t)}.`);
    const width = simplify(sub(b, a));
    widths.push(width);
    parts.push(times(v, width));
    rows.push([say(a), say(b), say(t), show(v)]);
  }
  const widest = widths.reduce((p, q) => (lessThan(p, q) ? q : p));
  const steps = [line('In each piece, take the width times the value at the place that you chose.'), line('Add them up.')];
  const note = `The widest piece has the width ${say(widest)}. If the widest piece goes to 0, such sums go to the integral.`;
  return [summed(parts), steps, note, { head: ['from', 'to', 'place', 'value'], rows }];
}

/** The upper sum of Thomae's function from 0 to 1 with n pieces of the same width. */
export function popcornSum(n) {
  if (n < 1 || n > MAX_POPCORN) throw new MathLimitError(`The number of pieces has to be from 1 to ${MAX_POPCORN}.`);
  const counts = new Map();
  for (let k = 0; k < n; k += 1) {
    const [a, b] = [new Q(k, n), new Q(k + 1, n)];
    const inside = k && k < n - 1 ? [a, b, simplest(a, b)].map((q) => q.d) : [1n];
    const bottom = inside.reduce((p, q) => (q < p ? q : p));
    counts.set(bottom, (counts.get(bottom) ?? 0) + 1);
  }
  const ordered = sortBy([...counts], ([q]) => Number(q));
  const total = ordered.reduce((t, [q, c]) => t.add(new Q(BigInt(c), q)), new Q(0)).div(new Q(n));
  const rows = ordered.slice(0, 8).map(([q, c]) => [say(new Q(1n, q)), String(c)]);
  const steps = [
    line('In each piece, the highest value is 1/q, where q is the smallest number below the line of all fractions in the piece.'),
    line(`Add up these values, and divide by ${n}.`),
  ];
  const why = 'The lower sum is always 0, because each piece has irrational numbers in it.';
  const out = total.d < LONG ? num(total) : Number(decimal(total.toNumber()));
  return [out, steps, `${why} The upper sum goes to 0, too, so the integral is 0.`, { head: ['highest value', 'pieces'], rows }];
}
