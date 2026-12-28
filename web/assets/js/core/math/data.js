/**
 * Lists of numbers: averages, spread, quarters, tables of how often, and values
 * that stand far apart. Mirrors src/sparkquill/mathkit/data.py. Every function
 * that is exported gives back [value, steps, note, table]. A list has been
 * checked before it gets here: it isn't empty, and there are only letters in it
 * where a function can take them.
 */
import { MathDomainError, MathLimitError, MathShapeError } from '../errors.js';
import { numberTree, simplify } from './algebra.js';
import { HALF, ONE, TWO, add, decimal, div, evalf, fn, isNum, isZero, letters, mul, neg, num, power, sameValue, sub, treeOf } from './expr.js';
import { absBig, floorDiv } from './rational.js';
import { toText } from './syntax.js';

const MAX_GROUPS = 60;
const MAX_SHOWN = 12; // a list longer than this isn't written out in a sum
const FAR = num(3, 2); // how many box lengths away a value stands apart

/** A number as people write it in a list: 2.5, and not 5/2. Fractions that never end stay fractions. */
export function treeFor(v) {
  if (isNum(v)) {
    let below = v.q.d;
    for (const p of [2n, 5n]) while (below % p === 0n) below /= p;
    if (below === 1n && v.q.d <= 1000000n && absBig(v.q.n) < 1000000000n * v.q.d) return numberTree(decimal(evalf(v), 15));
  }
  return treeOf(v);
}

const say = (v) => toText(treeFor(v));

/** For a table: exact where that is short, and rounded to five figures where it isn't. */
export function short(v) {
  const text = say(v);
  const t = treeFor(v);
  const isPlain = (t[0] === 'neg' ? t[1] : t)[0] === 'num';
  return letters(v).length || (isPlain && text.length <= 9) ? text : `≈ ${decimal(evalf(v), 5)}`;
}

export const sameTree = (a, b) => (Array.isArray(a) ? a.length === b?.length && a.every((x, i) => sameTree(x, b[i])) : a === b);
export const digits = (n) => ['num', String(n)];
export const listOf = (vs) => ['group', '[', ']', ...vs.map(treeFor)];
export const is = (left, right) => (sameTree(left, right) ? left : ['rel', '=', left, right]);
export const plus = (trees) => (trees.length === 1 ? trees[0] : ['add', ...trees]);
const minus = (a, b, out) => is(['add', treeFor(a), treeFor(neg(b))], treeFor(out));

function inOrder(vs) {
  return vs
    .map((v) => [evalf(v), v])
    .sort((a, b) => a[0] - b[0])
    .map(([, v]) => v);
}

const times = (n) => (n === 1 ? 'once' : n === 2 ? 'twice' : `${n} times`);
const all = (n) => (n === 2 ? 'both values' : `all ${n} values`);
const th = (n) => `${n}${[11, 12, 13].includes(n % 100) ? 'th' : ({ 1: 'st', 2: 'nd', 3: 'rd' }[n % 10] ?? 'th')}`;

// --- averages ---------------------------------------------------------------

export const average = (vs) => simplify(div(add(...vs), num(vs.length)));

export function mean(vs) {
  const total = simplify(add(...vs));
  const m = average(vs);
  const n = vs.length;
  if (n === 1) return [m, []];
  const adding = n <= MAX_SHOWN ? is(plus(vs.map(treeFor)), treeFor(total)) : treeFor(total);
  const steps = [
    [`Add ${all(n)}.`, adding],
    [`Share the total equally: divide by ${n}.`, is(['div', treeFor(total), digits(n)], treeFor(m))],
  ];
  return [m, steps];
}

function middle(vs) {
  const k = Math.floor(vs.length / 2);
  return vs.length % 2 ? vs[k] : simplify(div(add(vs[k - 1], vs[k]), TWO));
}

/** How the middle of a list in order is found. */
function middleStep(vs, what) {
  const n = vs.length;
  const k = Math.floor(n / 2);
  if (n % 2) return [`${what} has ${n} ${n === 1 ? 'value' : 'values'}, so the ${th(k + 1)} one is in the middle.`, treeFor(vs[k])];
  return [
    `${what} has ${n} values, so the middle is halfway between the ${th(k)} and the ${th(k + 1)} one.`,
    is(['div', ['add', treeFor(vs[k - 1]), treeFor(vs[k])], digits(2)], treeFor(middle(vs))),
  ];
}

export function median(list) {
  const vs = inOrder(list);
  if (vs.length === 1) return [vs[0], []];
  return [middle(vs), [['Put the values in order.', listOf(vs)], middleStep(vs, 'The list')]];
}

/** Every value once, in order, with how often it comes. */
function counts(vs) {
  const out = [];
  for (const v of inOrder(vs)) {
    if (out.length && sameValue(out.at(-1)[0], v)) out.at(-1)[1] += 1;
    else out.push([v, 1]);
  }
  return out;
}

const percent = (part, whole) => `${short(num(100 * part, whole))}%`;

export function mostOften(vs) {
  const found = counts(vs);
  const most = Math.max(...found.map(([, n]) => n));
  if (most === 1 && vs.length > 1) return [null, [], 'Every value comes once, so there is no mode.'];
  const best = found.filter(([, n]) => n === most).map(([v]) => v);
  return [best, [], vs.length === 1 ? '' : `${best.length === 1 ? 'It comes' : 'Each of them comes'} ${times(most)}.`];
}

export function frequencies(vs) {
  const found = counts(vs);
  if (found.length > MAX_GROUPS) {
    throw new MathLimitError(`That is more than ${MAX_GROUPS} different values.`, { hint: 'Put them into groups: bins([3, 8, 12, 17], 5).' });
  }
  let soFar = 0;
  const rows = found.map(([v, n]) => {
    soFar += n;
    return [short(v), String(n), percent(n, vs.length), String(soFar)];
  });
  const note = `There are ${vs.length} values${found.length < vs.length ? `, and ${found.length} of them are different.` : ', all different.'}`;
  return [num(vs.length), [], note, { head: ['value', 'how often', 'share', 'up to here'], rows }];
}

/** The whole number at or below a number, with exact fractions where possible. */
function floor(v) {
  if (isNum(v)) return Number(floorDiv(v.q.n, v.q.d));
  const near = Math.round(evalf(v));
  return sameValue(v, num(near)) ? near : Math.floor(evalf(v));
}

export function bins(vs, width) {
  if (letters(width).length || evalf(width) <= 0) {
    throw new MathDomainError('The width of a group must be above 0.', { hint: 'An example: bins([3, 8, 12, 17], 5).' });
  }
  const places = vs.map((v) => floor(div(v, width)));
  const [low, high] = [Math.min(...places), Math.max(...places)];
  if (high - low >= MAX_GROUPS) throw new MathLimitError(`That makes more than ${MAX_GROUPS} groups.`, { hint: 'Choose a larger width.' });
  const edge = (k) => say(simplify(mul(num(k), width)));
  const rows = Array.from({ length: high - low + 1 }, (_, i) => {
    const n = places.filter((p) => p === low + i).length;
    return [`${edge(low + i)} to under ${edge(low + i + 1)}`, String(n), percent(n, vs.length)];
  });
  return [num(vs.length), [], 'A value on a border belongs to the group above it.', { head: ['group', 'how many', 'share'], rows }];
}

export function weighted(vs, ws) {
  if (ws.some((w) => letters(w).length || evalf(w) < 0) || ws.every(isZero)) {
    throw new MathDomainError("A weight can't be negative, and at least one must be above 0.", {
      hint: 'An example: wmean([90, 80], [3, 1]) counts the 90 three times.',
    });
  }
  const total = simplify(add(...vs.map((v, i) => mul(v, ws[i]))));
  const weight = simplify(add(...ws));
  const m = simplify(div(total, weight));
  const isShort = vs.length <= MAX_SHOWN;
  const steps = [
    ['Multiply each value by its weight, and add.', isShort ? is(plus(vs.map((v, i) => ['mul', treeFor(v), treeFor(ws[i])])), treeFor(total)) : treeFor(total)],
    ['Add the weights.', isShort ? is(plus(ws.map(treeFor)), treeFor(weight)) : treeFor(weight)],
    ['Divide the first total by the second.', is(['div', treeFor(total), treeFor(weight)], treeFor(m))],
  ];
  return [m, steps];
}

function aboveZero(vs, what) {
  if (vs.some((v) => letters(v).length || evalf(v) <= 0)) throw new MathDomainError(`${what} needs numbers above 0.`);
}

export function geometric(vs) {
  aboveZero(vs, 'The geometric mean');
  const n = vs.length;
  const total = simplify(mul(...vs));
  const m = simplify(power(total, num(1, n)));
  if (n === 1) return [m, []];
  const steps = [
    [`Multiply ${all(n)}.`, n <= MAX_SHOWN ? is(['mul', ...vs.map(treeFor)], treeFor(total)) : treeFor(total)],
    [n === 2 ? 'Take the square root.' : `Take the ${th(n)} root.`, treeOf(m)],
  ];
  return [m, steps, 'This is the average for things that multiply, such as growth from year to year.'];
}

export function harmonic(vs) {
  aboveZero(vs, 'The harmonic mean');
  const n = vs.length;
  const total = simplify(add(...vs.map((v) => div(ONE, v))));
  const m = simplify(div(num(n), total));
  if (n === 1) return [m, []];
  const steps = [
    ['Add one over each value.', n <= MAX_SHOWN ? is(plus(vs.map((v) => ['div', digits(1), treeFor(v)])), treeOf(total)) : treeOf(total)],
    [`Divide ${n} by that.`, is(['div', digits(n), treeOf(total)], treeFor(m))],
  ];
  return [m, steps, 'This is the average speed over stretches of the same length.'];
}

// --- spread -----------------------------------------------------------------

export function reach(list) {
  const vs = inOrder(list);
  const out = simplify(sub(vs.at(-1), vs[0]));
  return [out, vs.length > 1 ? [['The highest value minus the lowest.', minus(vs.at(-1), vs[0], out)]] : []];
}

/** The five-number summary of a list in order. With an odd count, the median belongs to neither half. */
function five(vs) {
  const half = Math.floor(vs.length / 2);
  return [vs[0], middle(vs.slice(0, half)), middle(vs), middle(vs.slice(-half)), vs.at(-1)];
}

function forQuarters(vs) {
  if (vs.length < 2) throw new MathShapeError('Quartiles need at least two values.');
  return inOrder(vs);
}

function quarterSteps(vs) {
  const half = Math.floor(vs.length / 2);
  const out = [['Put the values in order.', listOf(vs)], middleStep(vs, 'The list')];
  if (vs.length % 2) out.push([`Leave the median out. There are ${half} ${half === 1 ? 'value' : 'values'} on each side of it.`, null]);
  return [...out, middleStep(vs.slice(0, half), 'The lower half'), middleStep(vs.slice(-half), 'The upper half')];
}

export function quartiles(list) {
  const vs = forQuarters(list);
  return [five(vs), quarterSteps(vs), 'The lowest value, the first quartile, the median, the third quartile and the highest value.'];
}

export function boxLength(list) {
  const vs = forQuarters(list);
  const [, low, , high] = five(vs);
  const out = simplify(sub(high, low));
  const steps = [...quarterSteps(vs), ['The third quartile minus the first.', minus(high, low, out)]];
  return [out, steps, 'The middle half of the values lies in a stretch of this length.'];
}

function fences(vs) {
  const [, low, , high] = five(vs);
  const gap = simplify(mul(FAR, sub(high, low)));
  const ends = [simplify(sub(low, gap)), simplify(add(high, gap))];
  const isIn = (v) => sameValue(v, ends[0]) || sameValue(v, ends[1]) || (evalf(ends[0]) < evalf(v) && evalf(v) < evalf(ends[1]));
  return { low, high, gap, ends, found: vs.filter((v) => !isIn(v)) };
}

export function outliers(list) {
  const {
    low,
    high,
    gap,
    ends: [first, last],
    found,
  } = fences(forQuarters(list));
  const box = simplify(sub(high, low));
  const steps = [
    ['Find the quartiles and the length of the box between them.', minus(high, low, box)],
    ['Take 1.5 times that length.', is(['mul', ['num', '1.5'], treeFor(box)], treeFor(gap))],
    ['Go that far down from the first quartile.', minus(low, gap, first)],
    ['Go that far up from the third quartile.', is(['add', treeFor(high), treeFor(gap)], treeFor(last))],
  ];
  const span = `from ${say(first)} to ${say(last)} is close enough`;
  if (!found.length) return [null, steps, `Every value ${span} to the rest.`];
  const note = `Look at values like that before you use them. They can be mistakes, or the most interesting ones. Everything ${span}.`;
  return [found, steps, note];
}

function variance(vs, isSample) {
  if (isSample && vs.length < 2) throw new MathShapeError('A sample needs at least two values.');
  const m = average(vs);
  const total = simplify(add(...vs.map((v) => power(sub(v, m), TWO))));
  return [m, total, simplify(div(total, num(isSample ? vs.length - 1 : vs.length)))];
}

/** The variance or its root, for a sample (divided by n - 1) or for everyone (divided by n). */
export function spread(vs, isSample, isRoot) {
  const [m, total, v] = variance(vs, isSample);
  const out = isRoot ? simplify(power(v, HALF)) : v;
  const n = vs.length;
  let table = null;
  if (n <= 2 * MAX_SHOWN && !letters(total).length) {
    const rows = vs.map((x) => {
      const away = simplify(sub(x, m));
      return [short(x), short(away), short(simplify(power(away, TWO)))];
    });
    table = { head: ['value', 'away from the mean', 'squared'], rows };
  }
  const below = isSample ? n - 1 : n;
  const why = isSample ? `Divide by ${below}, one less than the number of values, because this is a sample.` : `Divide by ${n}, the number of values.`;
  const steps = [
    ['Find the mean.', treeFor(m)],
    ['Take the distance of each value from the mean, square it, and add all the squares.', treeFor(total)],
    [why, is(['div', treeFor(total), digits(below)], treeFor(v))],
  ];
  if (isRoot) steps.push(['Take the square root, to get back to the unit of the values.', treeOf(out)]);
  const other = isRoot ? (isSample ? 'pstdev' : 'stdev') : isSample ? 'pvar' : 'var';
  return [out, steps, isSample ? `If these are all the values there are, use ${other}.` : `If these values are only a sample, use ${other}.`, table];
}

export function score(x, m, sd) {
  if (!letters(sd).length && evalf(sd) <= 0) throw new MathDomainError('A standard deviation must be above 0.');
  const gap = simplify(sub(x, m));
  const out = simplify(div(gap, sd));
  let note = '';
  if (isNum(out)) {
    const size = short(fn('abs', out)).replace('≈ ', 'about ');
    const isOne = absBig(out.q.n) === out.q.d;
    note = isZero(out) ? 'This is exactly the mean.' : `That is ${size} standard deviation${isOne ? '' : 's'} ${evalf(out) > 0 ? 'above' : 'below'} the mean.`;
  }
  const steps = [
    ['How far is it from the mean?', minus(x, m, gap)],
    ['How many standard deviations is that?', is(['div', treeFor(gap), treeFor(sd)], treeFor(out))],
  ];
  return [out, steps, note];
}

export function percentile(list, p) {
  if (letters(p).length || !(evalf(p) > 0 && evalf(p) <= 100)) {
    throw new MathDomainError('A percentile goes from above 0 to 100.', { hint: 'An example: percentile([12, 15, 19, 30], 75).' });
  }
  const vs = inOrder(list);
  const share = simplify(div(mul(p, num(vs.length)), num(100)));
  const isWhole = sameValue(share, num(floor(share)));
  const place = floor(share) + (isWhole ? 0 : 1);
  const words = isWhole ? "That's a whole number, so count to it." : 'Round up, so that at least that many are included.';
  const steps = [
    ['Put the values in order.', listOf(vs)],
    [`Take ${say(p)}% of the ${vs.length} values.`, treeFor(share)],
    [`${words} It's the ${th(place)} value.`, treeFor(vs[place - 1])],
  ];
  return [vs[place - 1], steps, `At least ${say(p)}% of the values are at or below it. Other books and programs place it a little differently.`];
}

/** Everything about a list on one page. */
export function summary(list) {
  const vs = forQuarters(list);
  const [low, first, half, third, high] = five(vs);
  const often = mostOften(vs)[0];
  const { found } = fences(vs);
  const root = (isSample) => short(simplify(power(variance(vs, isSample)[2], HALF)));
  const rows = [
    ['how many', String(vs.length)],
    ['total', short(simplify(add(...vs)))],
    ['mean', short(average(vs))],
    ['median', short(half)],
    ['mode', often ? often.map(short).join(', ') : 'none'],
    ['lowest', short(low)],
    ['first quartile', short(first)],
    ['third quartile', short(third)],
    ['highest', short(high)],
    ['range', short(simplify(sub(high, low)))],
    ['box length (IQR)', short(simplify(sub(third, first)))],
    ['standard deviation, sample', root(true)],
    ['standard deviation, everyone', root(false)],
    ['outliers', found.map(short).join(', ') || 'none'],
  ];
  return [vs, [], 'The values in order, and what they have to say.', { head: ['what', 'answer'], rows }];
}
