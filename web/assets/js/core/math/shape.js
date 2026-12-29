/**
 * What a derivative says about a curve: where it climbs, bends and turns, its
 * highest and lowest values, and the tools built from tangents. Mirrors
 * src/sparkquill/mathkit/shape.py. Every function that is exported gives back
 * [value, steps, note, table], apart from `extremes`.
 */
import { MathConvergenceError, MathDomainError, MathError, MathLimitError, MathUnsolvedError } from '../errors.js';
// prettier-ignore
import { NEG_INF, Solutions, asFraction, between, borders, equation, factor, onlyThese, pickLetter, rangeTree, simplify, solve,
  solveInequality } from './algebra.js';
import { diff, limit } from './calculus.js';
// prettier-ignore
import { E, INF, MINUS, ZERO, add, compileReal, decimal, div, evalf, expand, fn, has, isZero, letters, mul, power, sameValue, sub, subs, sym,
  treeOf, walk } from './expr.js';
import { sortBy } from './rational.js';
import { toText } from './syntax.js';
import { inRange } from './trig.js';

const SHOWN = 7; // figures of a decimal in a table
const MAX_TIMES = 50;
const MAX_ROUNDS = 8; // so often L'Hôpital's rule is used

const { abs, max, min } = Math;
const isFloat = (v) => typeof v === 'number';
const say = (v) => (isFloat(v) ? decimal(v) : toText(treeOf(v)));
const sizeOf = (v) => (isFloat(v) ? v : evalf(v));
const slopeOf = (e, x) => simplify(diff(e, x));
const said = (words) => [words, null];
const isEndless = (e) => has(e, '#inf');
const attempt = (make, ...classes) => {
  try {
    return make();
  } catch (err) {
    onlyThese(err, ...classes);
    return null;
  }
};

/** The value at a place, or null if there is none. */
function valueAt(e, x, at) {
  const v = attempt(() => simplify(subs(e, { [x]: at })), MathDomainError, MathLimitError);
  return v && !isEndless(v) ? v : null;
}

/** The same for a place that may be a rounded number. */
const heightAt = (e, x, at) => (isFloat(at) ? attempt(() => evalf(e, { [x]: at }), MathDomainError) : valueAt(e, x, at));

// --- signs ------------------------------------------------------------------

const SAME_SIGN = said('Between those places the sign stays the same, so test one number in each part.');

/** Two ranges that meet at a place where the curve goes on are one. */
function joined(ranges, e, x) {
  const out = [];
  for (const r of ranges) {
    const before = out.at(-1);
    const goesOn = before && before[1].key === r[0].key && !letters(r[0]).length && valueAt(e, x, r[0]);
    if (goesOn) out[out.length - 1] = [before[0], r[1], before[2], r[3]];
    else out.push(r);
  }
  return out;
}

/** A number between two ends. One of them may be infinite. */
function middleOf(low, high) {
  const [a, b] = [low, high].map((p) => evalf(subs(p, { n: ZERO })));
  if (Number.isFinite(a)) return Number.isFinite(b) ? (a + b) / 2 : a + 1;
  return Number.isFinite(b) ? b - 1 : 0;
}

/** The parts of the ranges where the curve has a value: `1/x` is below 0 left of 0, but `ln(x)` has no slope there. */
function onCurve(ranges, curve, x) {
  const marks = borders([curve], x).map(([p]) => p);
  if (!marks.length) return ranges;
  const run = compileReal(curve);
  return ranges.flatMap(([low, high, lowIn, highIn]) => {
    const repeats = [low, high, ...marks].some((p) => letters(p).length);
    const cuts = repeats ? [] : inRange(marks, low, high, false, false);
    const ends = [low, ...cuts, high];
    return ends
      .slice(1)
      .map((b, i) => [ends[i], b, lowIn && i === 0, highIn && b === high])
      .filter(([a, b]) => attempt(() => run({ [x]: middleOf(a, b) }), MathDomainError) !== null);
  });
}

/** Where `d`, the derivative of `e`, is above 0, and where it is below, as far as there is a curve. */
function signs(d, e, x, curve) {
  if (!has(d, x)) {
    const whole = [[NEG_INF, INF, false, false]];
    const size = isZero(d) ? 0 : evalf(d);
    return [size > 0 ? whole : [], size < 0 ? whole : []];
  }
  return ['>', '<'].map((op) => joined(onCurve(solveInequality(d, ZERO, op, x).ranges, curve, x), e, x));
}

function rangeText(x, r) {
  const isWhole = r[0].key === NEG_INF.key && r[1].key === '#inf';
  return isWhole ? 'everywhere' : toText(rangeTree(['sym', x], ...r));
}

/** The ranges as one line. */
function rangesOf(x, ranges) {
  if (!ranges.length) return ['word', 'nowhere'];
  const s = new Solutions(x, ranges);
  s.everything = ranges.length === 1 && rangeText(x, ranges[0]) === 'everywhere';
  return s;
}

function derivativeSteps(d, x, words = 'Take the derivative.') {
  const names = letters(d);
  const f = names.length === 1 && names[0] === x ? factor(d) : d;
  return [[words, treeOf(d)], ...(f.key === d.key ? [] : [['Factor it, to see where it is 0.', treeOf(f)]])];
}

function zeroStep(d, x, curve) {
  const zeros = has(d, x) ? solve(d, ZERO, x) : null;
  if (zeros) zeros.exact = zeros.exact.filter((p) => letters(p).length || valueAt(curve, x, p));
  if (!zeros || !(zeros.exact.length || zeros.rounded.length || zeros.everything)) return said('It is never 0.');
  return ['It is 0 here:', zeros.tree()];
}

/** The rows of a table about signs, from left to right. */
function signRows(x, [up, down], [forUp, forDown]) {
  const rows = [...up.map((r) => [r, [rangeText(x, r), 'above 0', forUp]]), ...down.map((r) => [r, [rangeText(x, r), 'below 0', forDown]])];
  return sortBy(rows, ([r, row]) => [evalf(subs(r[0], { n: ZERO })), row[0]]).map((r) => r[1]);
}

/** Where a curve goes up, and in a table where it goes down. */
export function climbs(e) {
  const x = pickLetter(e);
  const d = slopeOf(e, x);
  const both = signs(d, e, x, e);
  const steps = [...derivativeSteps(d, x), zeroStep(d, x, e), SAME_SIGN];
  const rows = signRows(x, both, ['climbs', 'falls']);
  if (!rows.length) return [['word', 'nowhere'], steps.slice(0, 1), 'The curve is level everywhere.', null];
  const note = both[0].length ? 'The curve climbs there.' : 'The curve never climbs.';
  return [rangesOf(x, both[0]), steps, note, { head: [x, 'derivative', 'curve'], rows }];
}

/** The inflection points, and in a table which way the curve bends. */
export function bends(e) {
  const x = pickLetter(e);
  const first = slopeOf(e, x);
  const d = slopeOf(first, x);
  const [up, down] = signs(d, first, x, e);
  const steps = [['Take the derivative.', treeOf(first)], ...derivativeSteps(d, x, 'Take the derivative once more.'), zeroStep(d, x, e), SAME_SIGN];
  const rows = signRows(x, [up, down], ['upward', 'downward']);
  if (!rows.length) return [['word', 'none'], steps.slice(0, 2), "A line doesn't bend.", null];
  const table = { head: [x, 'second derivative', 'bends'], rows };
  const all = [...up, ...down];
  if (all.some((r) => letters(r[0]).length || letters(r[1]).length)) return [solve(d, ZERO, x), steps, 'There the curve changes the way it bends.', table];
  const meets = (p, r, others) => r[0].key === p.key && others.some((o) => o[1].key === p.key);
  const places = [...up.filter((r) => meets(r[0], r, down)), ...down.filter((r) => meets(r[0], r, up))].map((r) => r[0]);
  const found = sortBy(
    places.filter((p) => valueAt(e, x, p)),
    (p) => [evalf(p)],
  );
  if (!found.length) {
    const note = up.length && down.length ? 'The bending changes only where the curve breaks.' : 'The curve never changes the way it bends.';
    return [['word', 'none'], steps, note, table];
  }
  const spots = found.map((p) => `(${say(p)}, ${say(valueAt(e, x, p))})`).join(', ');
  return [found, steps, `Inflection point${found.length > 1 ? 's' : ''}: ${spots}.`, table];
}

// --- highest and lowest -----------------------------------------------------

const CORNER = said('The curve has a corner or a tip where the derivative has no value. Such a place counts, too.');

/** Places where the slope has no value but the curve has one, between two ends if they are given. */
export function cornersOf(e, d, x, ...ends) {
  const found = borders([d], x).map(([p]) => p);
  const places = ends.length ? inRange(found, ...ends, false, false) : found.filter((p) => !letters(p).length);
  return places.filter((p) => !valueAt(d, x, p) && valueAt(e, x, p));
}

export function turning(d, x) {
  const found = has(d, x) ? solve(d, ZERO, x) : new Solutions(x);
  if (found.everything || isZero(d)) throw new MathUnsolvedError('The curve is level everywhere, so every place would count.');
  return found;
}

/** Hills and valleys: the place, the value there (floats when there is no exact one), and `minimum`, `maximum` or `flat`. */
export function extremes(e, x) {
  const d = slopeOf(e, x);
  const found = turning(d, x);
  if (found.periodic) {
    throw new MathUnsolvedError('There are endlessly many such points.', { hint: 'Give two ends, such as extremes(sin(x), 0, 2pi).' });
  }
  const corners = cornersOf(e, d, x);
  const run = compileReal(d);
  const points = sortBy([...found.exact, ...corners, ...found.rounded], (p) => [sizeOf(p)]);
  const breaks = borders([d, e], x).filter(([p]) => !letters(p).length);
  const marks = [...points.map(sizeOf), ...breaks.map(([p]) => evalf(p))];
  const out = [];
  for (const p of points) {
    const at = sizeOf(p);
    const gap = min(1, ...marks.filter((m) => m !== at).map((m) => abs(at - m))) / 2;
    const [a, b] = attempt(() => [run({ [x]: at - gap }), run({ [x]: at + gap })], MathDomainError) || [0, 0];
    let kind = 'flat';
    if (a < 0 && b > 0) kind = 'minimum';
    else if (a > 0 && b < 0) kind = 'maximum';
    const height = heightAt(e, x, p);
    if (height !== null && (kind !== 'flat' || !corners.includes(p))) out.push([p, height, kind]);
  }
  return out;
}

/** Hills and valleys, told step by step. */
export function turningPoints(e) {
  const x = pickLetter(e);
  const found = extremes(e, x);
  const d = slopeOf(e, x);
  const steps = [...derivativeSteps(d, x), zeroStep(d, x, e)];
  if (found.some(([p]) => !isFloat(p) && !valueAt(d, x, p))) steps.push(CORNER);
  if (!found.length) return [['word', 'none'], steps, 'There are no hills and no valleys.', null];
  steps.push(said("From plus to minus is a hill, and from minus to plus is a valley. Without a change of sign, it's neither."));
  return [found.map((f) => f[0]), steps, '', { head: [x, 'value', 'kind'], rows: found.map(([p, v, kind]) => [say(p), say(v), kind]) }];
}

/** Two ends in order, or an error if the curve breaks between them. */
export function stretch(e, x, from, to) {
  if ([from, to].some((p) => letters(p).length || isEndless(p))) {
    throw new MathDomainError('The two ends have to be numbers.', { hint: 'An example: extremes(x^3 - 3x, -3, 2).' });
  }
  if (sameValue(from, to)) throw new MathDomainError('The two ends have to be different.');
  const unknown = letters(e).find((v) => v !== x);
  if (unknown) throw new MathDomainError(`The value of ${unknown} is not known.`, { hint: 'Put a number in its place.' });
  const [a, b] = evalf(from) < evalf(to) ? [from, to] : [to, from];
  const inside = inRange(borders([e], x).map(([p]) => p), a, b, false, false); // prettier-ignore
  const places = [a, ...inside, b];
  for (const p of places) if (!valueAt(e, x, p)) throw new MathDomainError(`The curve has no value at ${x} = ${say(p)}, so it breaks there.`);
  const run = compileReal(e);
  const ends = places.map((p) => evalf(p));
  for (const [i, q] of ends.slice(1).entries()) {
    const middle = (ends[i] + q) / 2;
    if (attempt(() => run({ [x]: middle }), MathDomainError) === null) {
      throw new MathDomainError(`The curve has no value at ${x} = ${decimal(middle)}, so it breaks between the two ends.`);
    }
  }
  return [a, b];
}

/** The smallest and the largest value between two ends. */
export function highestAndLowest(e, from, to) {
  const x = pickLetter(e);
  const [a, b] = stretch(e, x, from, to);
  const d = slopeOf(e, x);
  const found = between(turning(d, x), a, b, false, false);
  const corners = cornersOf(e, d, x, a, b);
  const zeros = [...found.exact, ...found.rounded];
  const places = [[a, 'end'], ...zeros.map((p) => [p, 'slope 0']), ...corners.map((p) => [p, 'corner']), [b, 'end']]; // prettier-ignore
  const rows = sortBy(places, ([p]) => [sizeOf(p)]).map(([p, what]) => [p, heightAt(e, x, p), what]);
  const sizes = rows.map((r) => sizeOf(r[1]));
  const near = 1e-9 * max(1e-6, ...sizes.map(abs));
  const [small, large] = [min(...sizes), max(...sizes)];
  const [isLow, isHigh] = [sizes.map((s) => s - small <= near), sizes.map((s) => large - s <= near)];
  const where = (marks) =>
    rows
      .filter((_, i) => marks[i])
      .map((r) => say(r[0]))
      .join(' and ');
  const out = [rows[isLow.indexOf(true)][1], rows[isHigh.indexOf(true)][1]];
  const shown = rows.map(([p, v, what], i) => [say(p), say(v), what + (isLow[i] ? ', lowest' : '') + (isHigh[i] ? ', highest' : '')]);
  const steps = [
    ...derivativeSteps(d, x),
    zeros.length ? ['Between the ends, the slope is 0 here:', found.tree()] : said('Between the ends, the slope is never 0.'),
    ...(corners.length ? [CORNER] : []),
    said('Work out the value at each of these places and at both ends, and compare.'),
  ];
  const note = `The smallest value is ${say(out[0])}, at ${x} = ${where(isLow)}. The largest is ${say(out[1])}, at ${x} = ${where(isHigh)}.`;
  return [out, steps, note, { head: [x, 'value', 'what'], rows: shown }];
}

/** Where the slope is as large as it is on average between two ends. */
export function meanValue(e, from, to) {
  const x = pickLetter(e);
  const [a, b] = stretch(e, x, from, to);
  const [low, high] = [a, b].map((p) => simplify(subs(e, { [x]: p })));
  const m = simplify(div(sub(high, low), sub(b, a)));
  const d = slopeOf(e, x);
  const less = (p, q) => ['add', treeOf(p), ['neg', treeOf(q)]];
  const average = ['rel', '=', ['div', less(high, low), less(b, a)], treeOf(m)];
  const steps = [
    ['The slope from end to end is the change of the value, divided by the change of the letter.', average],
    ['Take the derivative.', treeOf(d)],
    ['Where is it equal to that slope?', equation(d, m)],
  ];
  const found = has(d, x) ? between(solve(d, m, x), a, b, false, false) : new Solutions(x, [[a, b, false, false]]);
  if (!(found.exact.length || found.rounded.length || found.ranges?.length)) {
    throw new MathDomainError(`No place in between has the slope ${say(m)}.`, {
      hint: 'The curve needs a slope everywhere between the ends. Look for a corner or a jump.',
    });
  }
  if (found.ranges?.length) return [found, steps, 'On a line, the slope is the same everywhere.', null];
  return [found, steps, `There the tangent has the slope ${say(m)}, just like the line from end to end.`, null];
}

// --- tangents at work -------------------------------------------------------

/** `2 + 1/4*(x - 4)` without the parts that change nothing. */
function lineTree(y, m, x, at) {
  const way = treeOf(sub(sym(x), at));
  const part = m.key === '1' ? way : ['mul', treeOf(m), way];
  if (isZero(m)) return treeOf(y);
  return isZero(y) ? part : ['add', treeOf(y), part];
}

/** The tangent as a stand-in for the function, and what it says about a place close by. */
export function linearize(e, at, value = null) {
  const x = pickLetter(e);
  const [y, d] = [valueAt(e, x, at), slopeOf(e, x)];
  const m = y && valueAt(d, x, at);
  if (!m) throw new MathDomainError(`The curve has no tangent with a slope at ${x} = ${say(at)}.`);
  const line = simplify(expand(add(y, mul(m, sub(sym(x), at)))));
  const steps = [
    said(`At ${x} = ${say(at)}, the value is ${say(y)} and the slope is ${say(m)}.`),
    ['Close to that place, the tangent is almost the curve: the value plus the slope times the way you go.', lineTree(y, m, x, at)],
  ];
  if (!value) return [line, steps, `A good stand-in for ${say(e)} as long as ${x} is close to ${say(at)}.`, null];
  const out = simplify(subs(line, { [x]: value }));
  steps.push([`Put in ${x} = ${say(value)}.`, treeOf(out)]);
  const exact = compileReal(e)({ [x]: evalf(value) });
  const off = decimal(abs(exact - evalf(out)), 3);
  return [out, steps, `The true value is about ${decimal(exact)}, so the tangent is off by ${off}.`, null];
}

/** Follow the tangent down to the axis, again and again. */
export function newton(e, start, times) {
  const x = pickLetter(e);
  if (times < 1 || times > MAX_TIMES) throw new MathLimitError(`The number of steps has to be from 1 to ${MAX_TIMES}.`);
  if (letters(start).length) throw new MathDomainError('The start has to be a number.', { hint: 'An example: newton(x^2 - 2, 1).' });
  const d = slopeOf(e, x);
  const [run, slope] = [compileReal(e), compileReal(d)];
  let [at, settled, before, runs] = [evalf(start), false, Infinity, false];
  const rows = [];
  for (let k = 1; k <= times && !settled; k += 1) {
    const here = attempt(() => [run({ [x]: at }), slope({ [x]: at })], MathDomainError);
    if (!here) {
      throw new MathConvergenceError(`Step ${k} leads to ${x} = ${decimal(at, SHOWN)}, where the curve or its slope has no value.`, {
        hint: 'Start at another place.',
      });
    }
    const [y, m] = here;
    if (y === 0) {
      settled = true;
      break;
    }
    if (m === 0) {
      throw new MathConvergenceError(`The tangent at ${x} = ${decimal(at, SHOWN)} is level, so it never meets the axis.`, { hint: 'Start at another place.' });
    }
    const next = at - y / m;
    if (abs(next) > 1e12) throw new MathConvergenceError('The steps run away without end.', { hint: 'Start closer to the zero.' });
    const isTiny = abs(y) <= 1e-9 * max(1, abs(m)); // only what rounding has left over
    rows.push([String(k), decimal(at), isTiny ? 'about 0' : decimal(y, SHOWN), decimal(m, SHOWN), decimal(next)]);
    const way = abs(next - at);
    [settled, runs, before, at] = [way <= 1e-10 * max(1, abs(next)), way >= before, way, next];
  }
  const step = ['add', ['sym', x], ['neg', ['div', treeOf(e), treeOf(d)]]];
  let note = 'The places still move a little. Take more steps to get closer.';
  if (settled) note = 'The places have settled, so this is a zero.';
  else if (runs) note = "The steps don't get any smaller. Start at another place.";
  const steps = [['Each step goes down the tangent to the axis: take away the value divided by the slope.', step]];
  return [at, steps, note, rows.length ? { head: ['step', x, 'value', 'slope', 'next'], rows } : null];
}

// --- L'Hôpital's rule -------------------------------------------------------

const endOf = (e, x, at, side) => attempt(() => limit(e, x, at, side), MathError);
const isBig = (v) => Boolean(v) && isEndless(v);

/** `0/0` or `infinity over infinity`, or nothing if the fraction can be decided. */
function undecided(top, low, x, at, side) {
  if (!has(low, x)) return '';
  const [a, b] = [top, low].map((e) => endOf(e, x, at, side));
  if (!a || !b) return '';
  if (isZero(a) && isZero(b)) return '0/0';
  return isBig(a) && isBig(b) ? 'infinity over infinity' : '';
}

/** A product of something that goes to 0 and something that grows without end is a fraction, too. */
function asQuotient(e, x, at, side, steps) {
  const parts = asFraction(e);
  if (has(parts[1], x) || e.kind !== '*') return parts;
  const ends = e.args.map((f) => [f, endOf(f, x, at, side)]);
  const goesToZero = ([, v]) => Boolean(v) && isZero(v);
  let small = mul(...ends.filter(goesToZero).map((p) => p[0]));
  let rest = mul(...ends.filter((p) => !goesToZero(p)).map((p) => p[0]));
  if (small.key === '1' || !isBig(endOf(rest, x, at, side))) return parts;
  if ([...walk(small)].some((k) => k.kind === 'f')) [small, rest] = [rest, small]; // what is turned upside down should be the simpler one
  const low = simplify(power(small, MINUS));
  steps.push(['One factor goes to 0 and the other one grows without end. Write the product as a fraction.', ['div', treeOf(rest), treeOf(low)]]);
  return [rest, low];
}

/** A limit with derivatives above and below. */
export function lhopital(typed, x, at, wanted = 0) {
  let e = typed;
  const side = isEndless(at) ? 0 : wanted;
  const steps = [];
  if (e.kind === '^' && has(e.args[0], x) && has(e.args[1], x)) {
    const inner = simplify(mul(e.args[1], fn('ln', e.args[0])));
    steps.push([`${x} is below and above. Take the logarithm first, and find the limit of that.`, treeOf(inner)]);
    const [found, more] = lhopital(inner, x, at, side);
    const out = limit(e, x, at, side);
    const last = isEndless(found) ? treeOf(out) : ['rel', '=', ['pow', treeOf(E), treeOf(found)], treeOf(out)];
    return [out, [...steps, ...more, [`The logarithm goes to ${say(found)}, so take e to that power.`, last]], '', null];
  }
  let [top, low] = asQuotient(e, x, at, side, steps);
  const out = limit(e, x, at, side);
  let kind = undecided(top, low, x, at, side);
  if (!kind) {
    throw new MathDomainError(`This isn't 0/0 or infinity over infinity, so the rule doesn't fit. The limit is ${say(out)}.`, {
      hint: 'An example: lhopital(sin(x)/x, x, 0).',
    });
  }
  for (let k = 0; k < MAX_ROUNDS; k += 1) {
    const [a, b] = [slopeOf(top, x), slopeOf(low, x)];
    const now = b.key === '1' ? treeOf(a) : ['div', treeOf(a), treeOf(b)];
    steps.push([`It goes to ${kind}. Take the derivative above and below, each on its own.`, now]);
    e = simplify(div(a, b));
    [top, low] = asFraction(e);
    if (!has(low, x)) [top, low] = asQuotient(e, x, at, side, []);
    if (has(e, x) && toText(treeOf(e)) !== toText(now)) steps.push(['Simplify.', treeOf(e)]);
    kind = undecided(top, low, x, at, side);
    if (!kind) return [out, [...steps, [`Now it can be decided: let ${x} go to ${say(at)}.`, treeOf(out)]], '', null];
  }
  throw new MathUnsolvedError('The rule goes around in circles here.', { hint: 'Try limit, which knows other ways.' });
}
