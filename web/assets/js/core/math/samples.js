/**
 * Samples: how much a mean or a share jumps, intervals around them, how many
 * to ask, and drawing again from the same data. Mirrors
 * src/sparkquill/mathkit/samples.py. Every function that is exported gives
 * back [value, steps, note, table].
 */
import { MathDomainError, MathLimitError } from '../errors.js';
import { createRng } from '../random.js';
import { numberTree, simplify } from './algebra.js';
import { chances, less } from './chance.js';
import { digits, is, plus, treeFor } from './data.js';
import { near, needNumbers } from './distributions.js';
import { HALF, ONE, add, decimal, div, evalf, mul, num, power, sub } from './expr.js';
import * as nt from './numbers.js';

const MAX_SAMPLE = 1e9;
const MAX_RUNS = 5000;
const MAX_LIST = 200;

const { hypot, max, min, sqrt } = Math;
export const figure = (v) => numberTree(decimal(v, 5));
/** `left ≈ 2.1909`, or `left = 2` where nothing had to be cut off. */
export const rounded = (left, v) => ['rel', decimal(v, 5) === decimal(v, 10) ? '=' : '≈', left, figure(v)];
export const share = (level) => `${decimal(100 * level, 6)}%`;
export const root = (tree) => ['call', 'sqrt', tree];
export const inside = (tree) => ['group', '(', ')', tree];
export const sideBySide = (...trees) => ['seq', ...trees];
export const squared = (tree) => ['pow', tree, ['num', '2']];
export const ends = (low, high) => [low, high].map((v) => Number(decimal(v, 6)));

export function checkSize(n, least = 1) {
  if (n < least) throw new MathDomainError(least === 1 ? 'A sample needs at least one value.' : `This needs at least ${least} values.`);
  if (n > MAX_SAMPLE) throw new MathLimitError('That number is too large.');
}

/** How sure an interval should be, such as 0.95. */
export function sureness(v) {
  needNumbers(v);
  const size = evalf(v);
  if (!(size > 0 && size < 1)) {
    throw new MathDomainError('How sure you want to be is a number between 0 and 1.', { hint: 'For 95%, type 0.95.' });
  }
  return size;
}

export function aboveZero(v, words) {
  needNumbers(v);
  if (evalf(v) <= 0) throw new MathDomainError(words);
}

export const checkSpread = (sd) => aboveZero(sd, 'A standard deviation must be above 0.');

/** How many standard errors an interval of this level goes to each side, on the standard bell curve. */
function critical(level) {
  const z = nt.normalInverse((1 + level) / 2);
  return [z, [`The middle ${share(level)} of a bell curve go this many standard errors to each side.`, figure(z)]];
}

export const reach = (times, error) => ["Multiply them. That's the margin of error.", rounded(['mul', figure(times), figure(error)], times * error)];

export function bothWays(middle, center, margin) {
  const [low, high] = [center - margin, center + margin].map((v) => (Math.abs(v) < 1e-12 ? 0 : v));
  return ['Go that far to both sides.', sideBySide(rounded(less(middle, figure(margin)), low), rounded(['add', middle, figure(margin)], high))];
}

// --- standard errors ---------------------------------------------------------

/** How much the mean of n values usually misses the true mean. */
export function meanError(sd, n) {
  checkSpread(sd);
  checkSize(n);
  const out = simplify(div(sd, power(num(n), HALF)));
  const step = near(['div', treeFor(sd), root(digits(n))], out, treeFor);
  const note = 'Four times as many values make this half as large.';
  return [out, [['Divide the standard deviation by the root of how many values there are.', step]], note];
}

export const errorOfShare = (p, n) => sqrt((p * (1 - p)) / n);

/** How much the share in a sample of n usually misses the true share. */
export function shareError(p, n) {
  chances([p]);
  checkSize(n);
  const miss = simplify(sub(ONE, p));
  const spread = simplify(mul(p, miss));
  const out = simplify(power(div(spread, num(n)), HALF));
  const steps = [
    ['One answer is a hit or a miss. That has the variance p(1 - p).', is(['mul', treeFor(p), treeFor(miss)], treeFor(spread))],
    ['Divide by how many you ask, and take the root.', near(root(['div', treeFor(spread), digits(n)]), out, treeFor)],
  ];
  return [out, steps, 'Four times as many people make this half as large.'];
}

// --- intervals ---------------------------------------------------------------

export function errorStep(sd, n) {
  const error = evalf(sd) / sqrt(n);
  const words = 'The standard error: the standard deviation divided by the root of how many values there are.';
  return [error, [words, rounded(['div', treeFor(sd), root(digits(n))], error)]];
}

/** An interval for the true mean, if you know the standard deviation of everybody. */
export function knownSpread(mean, sd, n, level) {
  needNumbers(mean);
  checkSpread(sd);
  checkSize(n);
  const sure = sureness(level);
  const [error, first] = errorStep(sd, n);
  const [z, second] = critical(sure);
  const middle = evalf(mean);
  return [ends(middle - z * error, middle + z * error), [first, second, reach(z, error), bothWays(treeFor(mean), middle, z * error)]];
}

/** An interval for the true mean, if the standard deviation comes from the sample itself. */
export function fromSample(mean, sd, n, level) {
  needNumbers(mean);
  checkSpread(sd);
  checkSize(n, 2);
  const sure = sureness(level);
  const [error, first] = errorStep(sd, n);
  const t = nt.tInverse((1 + sure) / 2, n - 1);
  const middle = evalf(mean);
  const freedom = `${n - 1} ${n === 2 ? 'degree' : 'degrees'} of freedom, one less than the number of values`;
  const words = `The standard deviation is only an estimate, so take the t curve with ${freedom}. Its middle ${share(sure)} go this many standard errors to each side.`;
  return [ends(middle - t * error, middle + t * error), [first, [words, figure(t)], reach(t, error), bothWays(treeFor(mean), middle, t * error)]];
}

/** The same, from the values themselves. */
export function fromList(vs, level) {
  const n = vs.length;
  checkSize(n, 2);
  const mean = simplify(div(add(...vs), num(n)));
  const spread = simplify(div(add(...vs.map((v) => power(sub(v, mean), num(2)))), num(n - 1)));
  const sd = simplify(power(spread, HALF));
  if (evalf(sd) <= 0) throw new MathDomainError("All values are the same, so there's no spread to go by.");
  const [out, steps] = fromSample(mean, sd, n, level);
  const error = evalf(sd) / sqrt(n);
  steps[0] = [steps[0][0], rounded(['div', figure(evalf(sd)), root(digits(n))], error)];
  steps[steps.length - 1] = bothWays(figure(evalf(mean)), evalf(mean), nt.tInverse((1 + sureness(level)) / 2, n - 1) * error);
  const added = n <= 12 ? ['div', plus(vs.map(treeFor)), digits(n)] : treeFor(mean);
  const before = [
    ['The mean of the sample.', near(added, mean, treeFor)],
    ['Its standard deviation. For a sample, you divide by one less than the number of values.', figure(evalf(sd))],
  ];
  return [out, [...before, ...steps]];
}

export function checkHits(hits, n) {
  checkSize(n);
  if (hits < 0 || hits > n) {
    throw new MathDomainError('The number of hits goes from 0 to the size of the sample.', { hint: '540 of 1000 people say yes: propinterval(540, 1000).' });
  }
}

/** An interval for the true share, from the hits in a sample. */
export function forShare(hits, n, level) {
  checkHits(hits, n);
  const sure = sureness(level);
  const p = hits / n;
  if (hits === 0 || hits === n) {
    throw new MathDomainError(`With ${hits === 0 ? 'no hits' : 'nothing but hits'}, this interval has no width.`, {
      hint: `There is a better one for that: wilson(${hits}, ${n}).`,
    });
  }
  const error = errorOfShare(p, n);
  const [z, second] = critical(sure);
  const few = min(hits, n - hits);
  const isHit = hits <= n - hits;
  const name = few === 1 ? (isHit ? 'hit' : 'miss') : isHit ? 'hits' : 'misses';
  const note =
    few < 10
      ? `There ${few === 1 ? 'is' : 'are'} only ${few} ${name}. Below 10, this interval misses the truth too often, and wilson(${hits}, ${n}) is better.`
      : '';
  const steps = [
    ['The share in the sample.', near(['div', digits(hits), digits(n)], simplify(div(num(hits), num(n))), treeFor)],
    ['The standard error of a share.', rounded(root(['div', ['mul', figure(p), inside(less(['num', '1'], figure(p)))], digits(n)]), error)],
    second,
    reach(z, error),
    bothWays(figure(p), p, z * error),
  ];
  return [ends(p - z * error, p + z * error), steps, note];
}

/** An interval for a share that also works for few hits, or for none. */
export function wilson(hits, n, level) {
  checkHits(hits, n);
  const [z, first] = critical(sureness(level));
  const more = z * z;
  const center = (hits + more / 2) / (n + more);
  const margin = (z / (n + more)) * sqrt((hits * (n - hits)) / n + more / 4);
  const words = `Act as if you had asked z² = ${decimal(more, 5)} more people, and half of them were hits. That's the middle.`;
  const middle = ['div', ['add', digits(hits), figure(more / 2)], ['add', digits(n), figure(more)]];
  const steps = [
    first,
    [words, rounded(middle, center)],
    ['The margin of error, with the formula of Wilson.', figure(margin)],
    bothWays(figure(center), center, margin),
  ];
  return [ends(hits === 0 ? 0 : center - margin, hits === n ? 1 : center + margin), steps];
}

export function twoErrors(first, second) {
  const both = hypot(first, second);
  const words = 'The variances of two independent samples add, so the errors add like the sides of a right triangle.';
  return [both, [words, rounded(root(['add', squared(figure(first)), squared(figure(second))]), both)]];
}

function verdict(gap, margin, note = '') {
  const says =
    Math.abs(gap) <= margin
      ? "0 is inside, so it may well be that there's no difference at all."
      : '0 is outside, so chance alone hardly explains the difference.';
  return `${says} ${note}`.trim();
}

/** An interval for the difference of two true means. */
export function meanGap(m1, sd1, n1, m2, sd2, n2, level) {
  needNumbers(m1, m2);
  checkSpread(sd1);
  checkSpread(sd2);
  checkSize(n1, 2);
  checkSize(n2, 2);
  const sure = sureness(level);
  const difference = simplify(sub(m1, m2));
  const gap = evalf(difference);
  const [a, b] = [evalf(sd1) / sqrt(n1), evalf(sd2) / sqrt(n2)];
  const [error, joined] = twoErrors(a, b);
  const [z, second] = critical(sure);
  const note = min(n1, n2) < 30 ? 'With fewer than 30 values in a group, this is a little too narrow.' : '';
  const each = (sd, n, e) => rounded(['div', treeFor(sd), root(digits(n))], e);
  const steps = [
    ['The difference of the two means.', is(less(treeFor(m1), treeFor(m2)), treeFor(difference))],
    ['The standard errors of both groups.', sideBySide(each(sd1, n1, a), each(sd2, n2, b))],
    joined,
    second,
    reach(z, error),
    bothWays(treeFor(difference), gap, z * error),
  ];
  return [ends(gap - z * error, gap + z * error), steps, verdict(gap, z * error, note)];
}

/** An interval for the difference of two true shares. */
export function shareGap(h1, n1, h2, n2, level) {
  checkHits(h1, n1);
  checkHits(h2, n2);
  const sure = sureness(level);
  const [p, q] = [h1 / n1, h2 / n2];
  const gap = p - q;
  const [a, b] = [errorOfShare(p, n1), errorOfShare(q, n2)];
  if (a === 0 && b === 0) throw new MathDomainError('Nobody in either group is different from the others, so this interval has no width.');
  const [error, joined] = twoErrors(a, b);
  const [z, second] = critical(sure);
  const isFew = min(h1, n1 - h1, h2, n2 - h2) < 10;
  const steps = [
    ['The difference of the two shares.', rounded(less(['div', digits(h1), digits(n1)], ['div', digits(h2), digits(n2)]), gap)],
    ['The standard errors of both groups.', sideBySide(figure(a), figure(b))],
    joined,
    second,
    reach(z, error),
    bothWays(figure(gap), gap, z * error),
  ];
  const note = isFew ? "With fewer than 10 hits or misses in a group, don't trust this too much." : '';
  return [ends(gap - z * error, gap + z * error), steps, verdict(gap, z * error, note)];
}

// --- how many ----------------------------------------------------------------

function roundUp(size) {
  if (size > MAX_SAMPLE) throw new MathLimitError('That would take more than a billion.');
  return max(1, Math.ceil(size - 1e-9));
}

const NO_MARGIN = 'The margin of error must be above 0.';

/** How many values you need for a mean with this margin of error. */
export function sizeForMean(margin, sd, level) {
  aboveZero(margin, NO_MARGIN);
  checkSpread(sd);
  const [z, first] = critical(sureness(level));
  const size = ((z * evalf(sd)) / evalf(margin)) ** 2;
  const out = roundUp(size);
  const formula = squared(inside(['div', ['mul', figure(z), treeFor(sd)], treeFor(margin)]));
  return [num(out), [first, ['How many values make the margin of error this small?', rounded(formula, size)], ["Round up, so that it's enough.", digits(out)]]];
}

/** How many people you need to ask for a share with this margin of error. */
export function sizeForShare(margin, level, p) {
  aboveZero(margin, NO_MARGIN);
  if (evalf(margin) >= 1) {
    throw new MathDomainError('The margin of error of a share is a number below 1.', { hint: 'For 3 percentage points, type 0.03.' });
  }
  chances([p]);
  const [z, first] = critical(sureness(level));
  const miss = simplify(sub(ONE, p));
  const size = (z * z * evalf(p) * evalf(miss)) / evalf(margin) ** 2;
  const out = roundUp(size);
  const formula = ['div', ['mul', squared(figure(z)), treeFor(p), treeFor(miss)], squared(treeFor(margin))];
  const note = evalf(p) === 0.5 ? 'This is for the hardest case, a share of one half. If you know that the share is far from that, put it at the end.' : '';
  return [
    num(out),
    [first, ['How many people make the margin of error this small?', rounded(formula, size)], ["Round up, so that it's enough.", digits(out)]],
    note,
  ];
}

// --- the t curve -------------------------------------------------------------

/** The value of the t curve with the area p to its left. */
export function tValue(p, df) {
  needNumbers(p, df);
  return [nt.tInverse(evalf(p), evalf(df)), []];
}

// --- counting what you can't count -------------------------------------------

/** How many animals there are, from how many of the marked ones you catch again. */
export function recapture(marked, caught, again) {
  if (min(marked, caught) < 1 || again < 0 || again > min(marked, caught)) {
    throw new MathDomainError("You can't catch more marked ones than you marked, or than you caught.", {
      hint: 'Mark 50, catch 40 later, and 8 of them have a mark: recapture(50, 40, 8).',
    });
  }
  if (again === 0) throw new MathDomainError("Without a marked one in the second catch, there's nothing to go by. There must be many.");
  const out = simplify(div(mul(num(marked), num(caught)), num(again)));
  const part = simplify(div(num(again), num(caught)));
  const words = 'It should be about the share of marked ones among all of them. So divide the number you marked by it.';
  const steps = [
    ['The share of marked ones in the second catch.', is(['div', digits(again), digits(caught)], treeFor(part))],
    [words, near(['div', ['mul', digits(marked), digits(caught)], digits(again)], out, treeFor)],
  ];
  return [out, steps];
}

/** How many there are, if they're numbered from 1 and you've seen some of the numbers. */
export function tanks(largest, count) {
  if (count < 1 || largest < count) {
    throw new MathDomainError("The largest number can't be smaller than how many you've seen.", {
      hint: 'You see 4 numbers, and the largest is 60: tanks(60, 4).',
    });
  }
  const gap = simplify(sub(div(num(largest), num(count)), ONE));
  const out = simplify(add(num(largest), gap));
  const steps = [
    ["The numbers you've seen leave gaps. How large is a gap on average?", near(less(['div', digits(largest), digits(count)], ['num', '1']), gap, treeFor)],
    ['There should be such a gap above the largest one, too.', near(['add', digits(largest), treeFor(gap)], out, treeFor)],
  ];
  return [out, steps];
}

// --- drawing again -----------------------------------------------------------

/** Draw new samples from the sample itself, and look at how much their means jump. */
export function bootstrap(vs, runs, seed) {
  const n = vs.length;
  checkSize(n, 2);
  if (n > MAX_LIST) throw new MathLimitError(`At most ${MAX_LIST} values.`);
  if (runs < 100 || runs > MAX_RUNS) throw new MathDomainError(`The number of new samples goes from 100 to ${MAX_RUNS}.`);
  const sizes = vs.map(evalf);
  const luck = createRng(seed);
  const means = Array.from({ length: runs }, () => {
    let total = 0;
    for (let i = 0; i < n; i += 1) total += sizes[Math.floor(luck() * n)];
    return total / n;
  }).sort((a, b) => a - b);
  const rows = [50, 80, 90, 95, 99].map((part) => {
    const places = [100 - part, 100 + part].map((v) => means[max(0, Math.ceil((runs * v) / 200 - 1e-9) - 1)]);
    return [`${part}%`, ...places.map((v) => decimal(v, 5))];
  });
  const out = rows[3].slice(1).map(Number);
  const mean = simplify(div(add(...vs), num(n)));
  const words = `Draw ${n} of its values with putting back, and take their mean. Do that ${runs} times. The middle 95% of these means are your interval.`;
  const note = `With another number at the end, you get other luck: bootstrap([1, 2, 5], ${runs}, 2).`;
  const steps = [
    ['The mean of your sample.', figure(evalf(mean))],
    [words, ['group', '[', ']', ...out.map(figure)]],
  ];
  return [out, steps, note, { head: ['the middle', 'from', 'to'], rows }];
}
