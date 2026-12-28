/**
 * Tests: could it be just luck? One share or mean, two groups, shuffled
 * labels, tables of counts, and how good a test is. Mirrors
 * src/sparkquill/mathkit/hypotheses.py. Every function that is exported gives
 * back [value, steps, note, table]. The value of a test is its p-value for a
 * difference in either direction, and the table has both sides, too.
 */
import { MathDomainError, MathLimitError } from '../errors.js';
import { createRng } from '../random.js';
import { simplify } from './algebra.js';
import { less } from './chance.js';
import { digits, is, treeFor } from './data.js';
import { needNumbers } from './distributions.js';
import { HALF, add, decimal, div, evalf, mul, num, power, sub } from './expr.js';
import * as nt from './numbers.js';
import {
  aboveZero,
  checkHits,
  checkSize,
  checkSpread,
  errorOfShare,
  errorStep,
  figure,
  inside,
  root,
  rounded,
  sideBySide,
  squared,
  twoErrors,
} from './samples.js';

const MAX_TRIES = 1000;
/** Ways to deal out the labels that are counted one by one. */
const MAX_COUNTED = 5000;
const MAX_RUNS = 5000;
const MAX_LIST = 200;
const MAX_FIELDS = 60;
/** Two chances this close count as equal. */
const SAME = 1 + 1e-7;

const { abs, floor, max, min, sqrt } = Math;
const sum = (list) => list.reduce((total, v) => total + v, 0);
const ONE = ['num', '1'];
/** Six decimals are more than enough for a p-value, and they're the same everywhere. */
const chance = (v) => floor(min(1, max(0, v)) * 1e6 + 0.5) / 1e6;
export const degrees = (df, text = df) => `${text} ${df === 1 ? 'degree' : 'degrees'} of freedom`;

function says(p) {
  if (p === 0) return "That's less than one in a million, so it's written as 0. Luck alone hardly explains this.";
  if (p <= 0.05) return "That's at most 5%: if it were just luck, a result like this would be rare.";
  return "That's more than 5%: luck alone can do this. But that's no proof that it was luck.";
}

function verdict([more, fewer, both], steps, note = '') {
  const p = chance(both);
  const rows = [
    ['more', more],
    ['less', fewer],
    ['different', both],
  ].map(([word, v]) => [word, decimal(chance(v), 6)]);
  return [p, steps, `${says(p)} ${note}`.trim(), { head: ['Is it really', 'p-value'], rows }];
}

const twice = (tail) => ['rel', '≈', ['mul', ['num', '2'], figure(chance(tail))], figure(chance(2 * tail))];

/** The end of every test with a bell curve. */
function bell(z, steps, note) {
  const tail = nt.normalCdf(-abs(z));
  const last = ['How much of a bell curve is at least that far out, on both sides together?', twice(tail)];
  return verdict([nt.normalCdf(-z), nt.normalCdf(z), 2 * tail], [...steps, last], note);
}

/** How many standard errors a result is away from what luck expects. */
const farOut = (gap, size, error) => ['How many standard errors is that away?', rounded(['div', gap, figure(error)], size)];

// --- hits --------------------------------------------------------------------

function claim(p) {
  needNumbers(p);
  const size = evalf(p);
  if (!(size > 0 && size < 1)) {
    throw new MathDomainError('The chance you want to test must be between 0 and 1.', {
      hint: '16 hits in 20 tries of a fair coin: binomtest(16, 20, 1/2).',
    });
  }
  return size;
}

/** Could this many hits be luck, if each try is a hit with the chance p? All chances are added up. */
export function exactHits(hits, n, p) {
  checkHits(hits, n);
  if (n > MAX_TRIES) throw new MathLimitError(`At most ${MAX_TRIES} tries are added up.`, { hint: `For more, there is proptest(${hits}, ${n}, 1/2).` });
  const size = claim(p);
  const { lgamma } = nt;
  const ways = (k) => lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1);
  const each = Array.from({ length: n + 1 }, (_, k) => Math.exp(ways(k) + k * Math.log(size) + (n - k) * Math.log(1 - size)));
  const [more, fewer] = [sum(each.slice(hits)), sum(each.slice(0, hits + 1))];
  const both = sum(each.filter((c) => c <= each[hits] * SAME));
  const isHigh = hits >= n * size;
  let end = isHigh ? `${hits} or more hits` : `${hits} or fewer hits`;
  if (isHigh && hits === n) end = `${hits} hits`;
  if (!isHigh && hits === 0) end = 'no hits';
  const steps = [
    ['With only luck, you expect this many hits.', is(['mul', digits(n), treeFor(p)], treeFor(simplify(mul(num(n), p))))],
    [`How likely are ${end} then?`, figure(chance(isHigh ? more : fewer))],
    ["Add everything on the other side that's just as unlikely, or even less likely.", figure(chance(both))],
  ];
  return verdict([more, fewer, both], steps);
}

/** The same question for many tries, with a bell curve. */
export function oneShare(hits, n, p) {
  checkHits(hits, n);
  const size = claim(p);
  const [seen, error] = [hits / n, errorOfShare(size, n)];
  const z = (seen - size) / error;
  const isSmall = min(n * size, n * (1 - size)) < 10;
  const note = isSmall ? `With luck, you'd expect fewer than 10 hits or misses here, so a bell curve isn't good enough. Take binomtest(${hits}, ${n}, p).` : '';
  const steps = [
    ['The share in the sample.', rounded(['div', digits(hits), digits(n)], seen)],
    ['The standard error, if the claim is right.', rounded(root(['div', ['mul', treeFor(p), inside(less(ONE, treeFor(p)))], digits(n)]), error)],
    farOut(less(figure(seen), treeFor(p)), z, error),
  ];
  return bell(z, steps, note);
}

// --- means -------------------------------------------------------------------

/** Could this mean be luck, if the true one is `claimed` and you know the standard deviation? */
export function knownSpread(mean, claimed, sd, n) {
  needNumbers(mean, claimed);
  checkSpread(sd);
  checkSize(n);
  const [error, first] = errorStep(sd, n);
  const z = (evalf(mean) - evalf(claimed)) / error;
  return bell(z, [first, farOut(less(treeFor(mean), treeFor(claimed)), z, error)]);
}

export function tEnd(t, df, steps, note) {
  const tail = nt.tCdf(-abs(t), df);
  const [more, fewer] = t > 0 ? [tail, 1 - tail] : [1 - tail, tail];
  const words = `How much of the t curve with ${degrees(df, decimal(df, 5))} is at least that far out, on both sides together?`;
  return verdict([more, fewer, 2 * tail], [...steps, [words, twice(tail)]], note);
}

/** The same, if the standard deviation comes from the sample itself. */
export function fromSample(mean, claimed, sd, n) {
  needNumbers(mean, claimed);
  checkSpread(sd);
  checkSize(n, 2);
  const [error, first] = errorStep(sd, n);
  const t = (evalf(mean) - evalf(claimed)) / error;
  return tEnd(t, n - 1, [first, farOut(less(treeFor(mean), treeFor(claimed)), t, error)]);
}

/** The mean of a list, and its variance as a sample. */
function summary(vs) {
  checkSize(vs.length, 2);
  const mean = simplify(div(add(...vs), num(vs.length)));
  const spread = simplify(div(add(...vs.map((v) => power(sub(v, mean), num(2)))), num(vs.length - 1)));
  return [evalf(mean), evalf(spread)];
}

/** The same, from the values themselves. */
export function fromList(vs, claimed) {
  needNumbers(claimed);
  const [mean, spread] = summary(vs);
  const n = vs.length;
  const sd = sqrt(spread);
  if (sd <= 0) throw new MathDomainError("All values are the same, so there's no spread to go by.");
  const error = sd / sqrt(n);
  const t = (mean - evalf(claimed)) / error;
  const steps = [
    ['The mean of the sample.', figure(mean)],
    ['Its standard deviation. For a sample, you divide by one less than the number of values.', figure(sd)],
    ['The standard error: the standard deviation divided by the root of how many values there are.', rounded(['div', figure(sd), root(digits(n))], error)],
    farOut(less(figure(mean), treeFor(claimed)), t, error),
  ];
  return tEnd(t, n - 1, steps);
}

/** Could the difference of two small groups be luck? This is the test of Welch, which doesn't need equal spreads. */
export function twoLists(first, second) {
  const [[m1, v1], [m2, v2]] = [summary(first), summary(second)];
  const [n1, n2] = [first.length, second.length];
  const [a, b] = [v1 / n1, v2 / n2];
  if (a + b <= 0) throw new MathDomainError("All values in each group are the same, so there's no spread to go by.");
  const [error, joined] = twoErrors(sqrt(a), sqrt(b));
  const t = (m1 - m2) / error;
  const df = (a + b) ** 2 / ((a * a) / (n1 - 1) + (b * b) / (n2 - 1));
  const steps = [
    ['The means of both groups.', sideBySide(figure(m1), figure(m2))],
    ['The standard errors of both groups.', sideBySide(figure(sqrt(a)), figure(sqrt(b)))],
    joined,
    farOut(less(figure(m1), figure(m2)), t, error),
  ];
  return tEnd(t, df, steps, "The degrees of freedom come from a formula by Welch, so they needn't be whole.");
}

/** Could the difference of two means be luck? */
export function twoMeans(m1, sd1, n1, m2, sd2, n2) {
  needNumbers(m1, m2);
  checkSpread(sd1);
  checkSpread(sd2);
  checkSize(n1, 2);
  checkSize(n2, 2);
  const [a, b] = [evalf(sd1) / sqrt(n1), evalf(sd2) / sqrt(n2)];
  const [error, joined] = twoErrors(a, b);
  const z = (evalf(m1) - evalf(m2)) / error;
  const note =
    min(n1, n2) < 30 ? 'With fewer than 30 values in a group, this p-value is a little too small. If you have the values, ttest with two lists is better.' : '';
  const each = (sd, n, e) => rounded(['div', treeFor(sd), root(digits(n))], e);
  const steps = [
    ['The standard errors of both groups.', sideBySide(each(sd1, n1, a), each(sd2, n2, b))],
    joined,
    farOut(less(treeFor(m1), treeFor(m2)), z, error),
  ];
  return bell(z, steps, note);
}

/** Could the difference of two shares be luck? */
export function twoShares(h1, n1, h2, n2) {
  checkHits(h1, n1);
  checkHits(h2, n2);
  const [hits, n] = [h1 + h2, n1 + n2];
  if (hits === 0 || hits === n) throw new MathDomainError("Nobody in either group is different from the others, so there's nothing to compare.");
  const [p, q, both] = [h1 / n1, h2 / n2, hits / n];
  const error = sqrt(both * (1 - both) * (1 / n1 + 1 / n2));
  const z = (p - q) / error;
  const isSmall = min(both, 1 - both) * min(n1, n2) < 5;
  const groups = ['add', ['div', ONE, digits(n1)], ['div', ONE, digits(n2)]];
  const formula = root(['mul', figure(both), inside(less(ONE, figure(both))), inside(groups)]);
  const steps = [
    ['The shares of both groups.', sideBySide(rounded(['div', digits(h1), digits(n1)], p), rounded(['div', digits(h2), digits(n2)], q))],
    ["If there's no difference, both groups are one large group with this share.", rounded(['div', digits(hits), digits(n)], both)],
    ['The standard error of the difference, with that share.', rounded(formula, error)],
    farOut(less(figure(p), figure(q)), z, error),
  ];
  return bell(z, steps, isSmall ? `The numbers are small, so fisher(${h1}, ${n1 - h1}, ${h2}, ${n2 - h2}) is better.` : '');
}

// --- dealing out the labels again ---------------------------------------------

/** In how many ways you can choose k of n, exactly. */
function choose(n, k) {
  let out = 1n;
  for (let i = 1; i <= min(k, n - k); i += 1) out = (out * BigInt(n - i + 1)) / BigInt(i);
  return out;
}

const comb = (n, k) => ['call', 'comb', digits(n), digits(k)];
/** A number of ways, written out as long as somebody can read it. */
const huge = (left, n) => (n < 1_000_000_000_000n ? ['rel', '=', left, digits(n)] : left);

/** Two rows of hits and misses: every way to deal out the hits is counted. */
export function fisher(a, b, c, d) {
  if (min(a, b, c, d) < 0 || a + b < 1 || c + d < 1) {
    throw new MathDomainError('This needs the hits and misses of two groups, and nobody can be counted less than 0 times.', {
      hint: '3 of 4 against 1 of 4: fisher(3, 1, 1, 3).',
    });
  }
  const [n, hits, group] = [a + b + c + d, a + c, a + b];
  if (n > MAX_TRIES) {
    throw new MathLimitError(`At most ${MAX_TRIES} people are counted.`, { hint: `For more, there is proptest(${a}, ${a + b}, ${c}, ${c + d}).` });
  }
  const ways = [];
  for (let k = max(0, group - (n - hits)); k <= min(hits, group); k += 1) ways.push([k, choose(hits, k) * choose(n - hits, group - k)]);
  const total = choose(n, group);
  const seen = ways.find(([k]) => k === a)[1];
  const count = (isIn) => ways.filter(isIn).reduce((all, [, w]) => all + w, 0n);
  const both = count(([, w]) => w <= seen);
  const shares = [count(([k]) => k >= a), count(([k]) => k <= a), both].map((w) => Number(w) / Number(total));
  const steps = [
    [`Shuffle all ${n} results, and give ${group} of them to the first group. In how many ways can you do that?`, huge(comb(n, group), total)],
    [`In how many of them does the first group get exactly ${a} ${a === 1 ? 'hit' : 'hits'}?`, huge(['mul', comb(hits, a), comb(n - hits, group - a)], seen)],
    ["Count every way that's as rare as this one, or rarer, and divide by all the ways.", figure(chance(shares[2]))],
  ];
  const [p, , note, table] = verdict(shares, steps);
  return [total < 1_000_000_000n ? simplify(div(num(both), num(total))) : p, steps, note, table];
}

/** Every way to choose k of n places. */
function* allPlaces(n, k) {
  const places = Array.from({ length: k }, (_, i) => i);
  for (;;) {
    yield places;
    let i = k - 1;
    while (i >= 0 && places[i] === n - k + i) i -= 1;
    if (i < 0) return;
    places[i] += 1;
    for (let j = i + 1; j < k; j += 1) places[j] = places[j - 1] + 1;
  }
}

/** Shuffle the values of two groups, and see how often their means are as far apart as in real life. */
export function shuffle(first, second, runs, seed) {
  if (!first.length || !second.length) throw new MathDomainError('Each group needs at least one value.');
  const all = [...first, ...second].map(evalf);
  const [n, k] = [all.length, first.length];
  if (n > MAX_LIST) throw new MathLimitError(`At most ${MAX_LIST} values.`);
  if (runs < 100 || runs > MAX_RUNS) throw new MathDomainError(`The number of runs goes from 100 to ${MAX_RUNS}.`);
  const seen = sum(all.slice(0, k));
  const middle = (sum(all) * k) / n;
  const slack = 1e-9 * max(1, max(...all.map(abs)) * n);
  const ways = choose(n, k);
  const isExact = ways <= MAX_COUNTED;
  const count = isExact ? Number(ways) : runs;
  let [more, fewer, both] = [0, 0, 0];
  const look = (got) => {
    if (got >= seen - slack) more += 1;
    if (got <= seen + slack) fewer += 1;
    if (abs(got - middle) >= abs(seen - middle) - slack) both += 1;
  };
  if (isExact) for (const places of allPlaces(n, k)) look(sum(places.map((i) => all[i])));
  else {
    const luck = createRng(seed);
    for (let run = 0; run < runs; run += 1) {
      const left = [...all];
      let got = 0;
      for (let i = 0; i < k; i += 1) {
        const j = i + floor(luck() * (n - i));
        [left[i], left[j]] = [left[j], left[i]];
        got += left[i];
      }
      look(got);
    }
  }
  const means = [first, second].map((vs) => div(add(...vs), num(vs.length)));
  const todo = isExact
    ? `There are ${count} ways to deal out the values to groups of ${k} and ${n - k}.`
    : `Shuffle all the values, and deal them out to groups of ${k} and ${n - k}. Do that ${count} times.`;
  const steps = [
    ['The difference of the two means.', figure(evalf(simplify(sub(...means))))],
    [`${todo} How often are the means at least that far apart?`, digits(both)],
    ['Divide by all of them.', rounded(['div', digits(both), digits(count)], both / count)],
  ];
  const parts = [more, fewer, both].map((v) => v / count);
  const [, , note, table] = verdict(parts, steps, isExact ? '' : 'With another number at the end, you get other luck.');
  const words = both === 0 ? `It never happened in ${count} runs. Luck alone hardly explains this.` : note;
  return [simplify(div(num(both), num(count))), steps, words, table];
}

// --- tables of counts --------------------------------------------------------

function counted(vs) {
  const sizes = vs.map(evalf);
  if (sizes.some((v) => v < 0 || !Number.isInteger(v))) throw new MathDomainError('What you counted must be whole numbers, not percentages.');
  if (sum(sizes) > 1e9) throw new MathLimitError('These numbers are too large.');
  return sizes;
}

function chiEnd(parts, df, steps, smallest, table) {
  const size = sum(parts);
  const p = chance(1 - nt.chi2Cdf(size, df));
  const note = smallest < 5 ? "One of the expected numbers is below 5, so don't trust this too much." : '';
  const added = parts.length <= 8 ? rounded(['add', ...parts.map(figure)], size) : figure(size);
  const last = [
    ['For each field, take the distance, square it, and divide by the expected number. Add all of these.', added],
    [`How much of the chi-squared curve with ${degrees(df)} is to the right of that?`, figure(p)],
  ];
  return [p, [...steps, ...last], `${says(p)} ${note}`.trim(), table];
}

const distance = (seen, wanted) => (seen - wanted) ** 2 / wanted;

/** Do these counts fit to the shares that somebody claims? */
export function fits(seen, shares) {
  const counts = counted(seen);
  const [k, total] = [counts.length, sum(counts)];
  if (k < 2 || k > MAX_FIELDS) throw new MathDomainError(`This needs from 2 to ${MAX_FIELDS} counts.`);
  if (total < 1) throw new MathDomainError('Nothing was counted.');
  const weights = shares ? shares.map(evalf) : counts.map(() => 1);
  if (weights.length !== k) {
    throw new MathDomainError(`There are ${k} counts, but ${weights.length} ${weights.length === 1 ? 'share' : 'shares'}.`);
  }
  if (min(...weights) <= 0) throw new MathDomainError('Each share must be above 0.');
  const all = sum(weights);
  const expected = weights.map((w) => (w * total) / all);
  const parts = counts.map((o, i) => distance(o, expected[i]));
  const rows = counts.map((o, i) => [String(o), decimal(expected[i], 5), decimal(parts[i], 5)]);
  const steps = [
    ['All together.', digits(total)],
    ["What you'd expect of each kind.", shares ? sideBySide(...expected.slice(0, 12).map(figure)) : figure(expected[0])],
  ];
  return chiEnd(parts, k - 1, steps, min(...expected), { head: ['counted', 'expected', 'share of chi-squared'], rows });
}

/** Do the rows of a table have anything to do with its columns? */
export function connected(rows) {
  const counts = rows.map(counted);
  const [down, across] = [counts.length, counts[0].length];
  if (min(down, across) < 2 || down * across > MAX_FIELDS) {
    throw new MathDomainError('This needs a table with at least 2 rows and 2 columns.', { hint: 'Row by row: chisqtable([[30, 20], [15, 35]]).' });
  }
  const sums = counts.map(sum);
  const below = counts[0].map((_, i) => sum(counts.map((row) => row[i])));
  const total = sum(sums);
  if (min(...sums, ...below) < 1) throw new MathDomainError('A row or a column has only zeros. Leave it out.');
  const expected = sums.map((r) => below.map((c) => (r * c) / total));
  const parts = counts.flatMap((row, i) => row.map((o, j) => distance(o, expected[i][j])));
  const df = (down - 1) * (across - 1);
  const table = {
    head: ['expected', ...below.map((_, i) => `column ${i + 1}`)],
    rows: expected.map((row, i) => [`row ${i + 1}`, ...row.map((e) => decimal(e, 5))]),
  };
  const field =
    "If the rows and columns have nothing to do with each other, you expect in each field: its row, times its column, divided by all. For the first field, that's";
  const free = ['mul', inside(less(digits(down), ONE)), inside(less(digits(across), ONE))];
  const steps = [
    [field, rounded(['div', ['mul', digits(sums[0]), digits(below[0])], digits(total)], expected[0][0])],
    ['The degrees of freedom: one less than the rows, times one less than the columns.', is(free, digits(df))],
  ];
  return chiEnd(parts, df, steps, min(...expected.flat()), table);
}

/** The value of the chi-squared curve with the area p to its left. */
export function chiValue(p, df) {
  needNumbers(p, df);
  return [nt.chi2Inverse(evalf(p), evalf(df)), []];
}

// --- how good is the test? ----------------------------------------------------

function lineStep(alpha) {
  needNumbers(alpha);
  const size = evalf(alpha);
  if (!(size > 0 && size < 1)) {
    throw new MathDomainError('The line for a false alarm is a number between 0 and 1.', { hint: 'For 5%, type 0.05.' });
  }
  const z = nt.normalInverse(1 - size / 2);
  return [z, [`With a line at ${decimal(100 * size, 6)}%, a result counts if it's this many standard errors away.`, figure(z)]];
}

const NO_GAP = 'The difference you want to find must be above 0.';

/** How likely a test finds a real difference of this size. */
export function powerOf(gap, sd, n, alpha) {
  aboveZero(gap, NO_GAP);
  checkSpread(sd);
  checkSize(n);
  const [z, first] = lineStep(alpha);
  const [error, second] = errorStep(sd, n);
  const far = evalf(gap) / error;
  const out = chance(nt.normalCdf(far - z) + nt.normalCdf(-far - z));
  const steps = [
    second,
    first,
    ['How many standard errors is the real difference?', rounded(['div', treeFor(gap), figure(error)], far)],
    ['How much of a bell curve around it is beyond the line?', figure(out)],
  ];
  return [out, steps, `So a test like this misses the difference with the chance ${decimal(chance(1 - out), 5)}.`];
}

/** How many values you need to find a real difference of this size. */
export function sizeFor(gap, sd, sureness, alpha) {
  aboveZero(gap, NO_GAP);
  checkSpread(sd);
  const [z, first] = lineStep(alpha);
  needNumbers(sureness);
  const sure = evalf(sureness);
  if (!(sure >= evalf(HALF) && sure < 1)) {
    throw new MathDomainError('How sure you want to be to find the difference is a number from 0.5 to 1.', { hint: 'For 80%, type 0.8.' });
  }
  const more = nt.normalInverse(sure);
  const size = (((z + more) * evalf(sd)) / evalf(gap)) ** 2;
  if (size > 1e9) throw new MathLimitError('That would take more than a billion.');
  const out = max(1, Math.ceil(size - 1e-9));
  const words = `To get beyond it in ${decimal(100 * sure, 6)}% of all cases, the real difference has to be this many standard errors further out.`;
  const formula = squared(inside(['div', ['mul', inside(['add', figure(z), figure(more)]), treeFor(sd)], treeFor(gap)]));
  const steps = [
    first,
    [words, figure(more)],
    ['How many values make the standard error small enough?', rounded(formula, size)],
    ["Round up, so that it's enough.", digits(out)],
  ];
  return [num(out), steps, 'This is for one group against a fixed number. To compare two groups, each of them needs twice as many.'];
}
