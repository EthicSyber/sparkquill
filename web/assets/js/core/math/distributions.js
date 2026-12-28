/**
 * Distributions: hits in n tries, waiting for the first one, rare events,
 * waiting times and the bell curve. Mirrors
 * src/sparkquill/mathkit/distributions.py. Every function that is exported
 * gives back [value, steps, note, table].
 */
import { MathDomainError, MathLimitError } from '../errors.js';
import { numberTree, simplify } from './algebra.js';
import { cell, chances, less, writer } from './chance.js';
import { digits, is, plus, score, treeFor } from './data.js';
import { HALF, MINUS, ONE, ZERO, add, decimal, div, evalf, fn, isZero, letters, mul, neg, num, power, sub } from './expr.js';
import * as nt from './numbers.js';
import { toText } from './syntax.js';

const MAX_TRIES = 1000;
const MAX_ADDED = 300; // chances that are added up exactly
const MAX_WHOLE = 100; // tries whose whole distribution fits in a table
const MAX_ROWS = 25;

const rounded = (left, v) => ['rel', '≈', left, numberTree(decimal(v, 5))];
/** `left = v` where the value is short, and `left ≈ 0.13865` where it isn't. */
export const near = (left, v, w) => (toText(w(v)).length <= 9 ? is(left, w(v)) : rounded(left, evalf(v)));
const powers = (base, n) => (n === 1 ? base : ['pow', base, digits(n)]);
const tooLarge = () => new MathLimitError('That number is too large.');
const percent = (v) => `${decimal(100 * v, 4)}%`;

/** A chance, or a letter for one. */
function tryChance(p) {
  if (!letters(p).length) chances([p]);
}

// --- hits in n tries ---------------------------------------------------------

function exact(n, p, k) {
  if (k < 0 || k > n) return ZERO;
  const out = [num(nt.combinations(BigInt(n), BigInt(k)))];
  if (k) out.push(power(p, num(k)));
  if (n - k) out.push(power(sub(ONE, p), num(n - k)));
  return simplify(mul(...out));
}

/** The chance of exactly k hits in n tries that don't influence each other. */
export function exactly(n, p, k) {
  tryChance(p);
  if (n > MAX_TRIES) throw tooLarge();
  const out = exact(n, p, k);
  const canBe = k >= 0 && k <= n;
  if (letters(p).length || n < 1 || !canBe) return [out, [], canBe ? '' : "That can't happen."];
  const w = writer(p);
  const miss = simplify(sub(ONE, p));
  const ways = digits(nt.combinations(BigInt(n), BigInt(k)));
  const one = simplify(mul(k ? power(p, num(k)) : ONE, n - k ? power(miss, num(n - k)) : ONE));
  const each = k ? [powers(w(p), k)] : [];
  if (n - k) each.push(powers(w(miss), n - k));
  const steps = [
    ['In how many ways can the hits be spread over the tries?', is(['call', 'comb', digits(n), digits(k)], ways)],
    [`Each of these ways has the same chance. Hits: ${k}. Misses: ${n - k}.`, near(each.length === 1 ? each[0] : ['mul', ...each], one, w)],
    ['Multiply.', near(['mul', ways, ...each], out, w)],
  ];
  return [out, steps];
}

function hitsTable(w, first, list) {
  if (list.length > MAX_ROWS) return undefined;
  return { head: ['hits', 'chance'], rows: list.map((c, i) => [String(first + i), cell(w)(c)]) };
}

/** The chance of a number of hits from `low` to `high`, both included. */
export function fromTo(n, p, low, high) {
  tryChance(p);
  if (n > MAX_ADDED) throw tooLarge();
  if (low > high) {
    throw new MathDomainError('The first number of hits must be the smaller one.', {
      hint: 'From 3 to 5 hits in 10 tries: binombetween(10, 1/2, 3, 5).',
    });
  }
  const [first, last] = [Math.max(low, 0), Math.min(high, n)];
  const [inside, others] = [[], []];
  for (let k = 0; k <= n; k += 1) (k >= first && k <= last ? inside : others).push(exact(n, p, k));
  const out = simplify(add(...inside, ZERO));
  if (letters(p).length || !inside.length) return [out, [], inside.length ? '' : "That can't happen."];
  const w = writer(p);
  const cut = (v) => (toText(w(v)).length <= 9 ? w(v) : numberTree(decimal(evalf(v), 5)));
  const adding = (list, total) => (list.length <= 5 ? near(plus(list.map(cut)), total, w) : cut(total));
  const table = hitsTable(w, first, inside);
  if (inside.length > others.length && others.length) {
    const rest = simplify(add(...others));
    const words =
      others.length === 1
        ? "Only one other number of hits is left. It's shorter to start with its chance."
        : `It's shorter to add the other chances. There are ${others.length} of them.`;
    const steps = [
      [words, adding(others, rest)],
      ['Everything together makes 1, so take that away.', near(less(digits(1), cut(rest)), out, w)],
    ];
    return [out, steps, '', table];
  }
  const words = last > first ? `Add the chances from ${first} to ${last} hits.` : `Only ${first} ${first === 1 ? 'hit counts' : 'hits count'}.`;
  return [out, [[words, adding(inside, out)]], '', table];
}

/** The whole distribution of the hits in n tries. The value is how many you expect. */
export function hits(n, p) {
  chances([p]);
  if (n < 1) throw new MathDomainError('There must be at least one try.');
  if (n > MAX_WHOLE) {
    throw new MathLimitError(`At most ${MAX_WHOLE} tries fit in one table.`, {
      hint: 'For a single number of hits, there is binompdf(1000, 1/2, 500).',
    });
  }
  const w = writer(p);
  const miss = simplify(sub(ONE, p));
  const mean = simplify(mul(num(n), p));
  const spread = simplify(mul(mean, miss));
  const rows = [];
  let total = ZERO;
  let isCut = false;
  for (let k = 0; k <= n; k += 1) {
    const c = exact(n, p, k);
    total = simplify(add(total, c));
    if (evalf(c) < 0.0001 && n > 12) isCut = true;
    else rows.push([String(k), percent(evalf(c)), percent(evalf(total))]);
  }
  const steps = [
    ['How many hits do you expect? The number of tries times the chance.', is(['mul', digits(n), w(p)], w(mean))],
    ['The variance is that times the chance of a miss.', is(['mul', w(mean), w(miss)], w(spread))],
    ['The standard deviation is its square root.', near(['call', 'sqrt', w(spread)], simplify(power(spread, HALF)), w)],
  ];
  const note = isCut ? 'Numbers of hits with a chance below 0.01% are left out of the table.' : '';
  return [mean, steps, note, { head: ['hits', 'exactly', 'at most'], rows }];
}

// --- waiting for the first hit -----------------------------------------------

function waitChecks(p, k) {
  tryChance(p);
  if (k < 1) throw new MathDomainError('The first try has the number 1.', { hint: 'The first six on the third roll: geompdf(1/6, 3).' });
  if (k > MAX_TRIES) throw tooLarge();
}

/** The chance that the first hit comes exactly on try number k. */
export function firstAt(p, k) {
  waitChecks(p, k);
  const miss = simplify(sub(ONE, p));
  const out = k > 1 ? simplify(mul(power(miss, num(k - 1)), p)) : p;
  if (letters(p).length) return [out, []];
  const w = writer(p);
  if (k === 1) return [out, [['The first try has to be a hit.', w(p)]]];
  const never = powers(w(miss), k - 1);
  const steps = [
    [`First you miss ${k - 1} ${k === 2 ? 'time' : 'times'} in a row.`, near(never, simplify(power(miss, num(k - 1))), w)],
    ['And then you hit.', near(['mul', never, w(p)], out, w)],
  ];
  return [out, steps];
}

/** The chance that the first hit comes on try number k or earlier. */
export function firstBy(p, k) {
  waitChecks(p, k);
  const miss = simplify(sub(ONE, p));
  const never = simplify(power(miss, num(k)));
  const out = simplify(sub(ONE, never));
  if (letters(p).length) return [out, []];
  const w = writer(p);
  const missed = powers(w(miss), k);
  const steps = [
    [`It takes longer only if you miss ${k} ${k === 1 ? 'time' : 'times'} in a row.`, near(missed, never, w)],
    ['Everything else is a hit by then.', near(less(digits(1), missed), out, w)],
  ];
  const usual = isZero(p) ? '' : cell(w)(simplify(div(ONE, p))).replace('≈ ', 'about ');
  return [out, steps, usual && `On average, the first hit comes on try number ${usual}.`];
}

// --- rare events -------------------------------------------------------------

function eventsChecks(m, k) {
  if (k < 0 || evalf(m) <= 0) throw new MathDomainError('The mean must be above 0 and the count 0 or more.');
  if (k > MAX_TRIES) throw tooLarge();
}

const noneOf = (m) => ['pow', ['const', 'e'], ['neg', treeFor(m)]];
const overFactorial = (k) => power(simplify(fn('factorial', num(k))), MINUS);

/** The chance of exactly k events, if there are m on average. */
export function events(m, k) {
  eventsChecks(m, k);
  const out = mul(k ? power(m, num(k)) : ONE, power(fn('exp', m), MINUS), overFactorial(k));
  const steps = [['The chance that nothing happens at all.', rounded(noneOf(m), Math.exp(-evalf(m)))]];
  if (k) {
    const top = powers(treeFor(m), k);
    const times = k === 1 ? top : ['div', top, ['call', 'factorial', digits(k)]];
    const words = k === 1 ? 'For 1 event, multiply by the mean.' : `For ${k} events, multiply by the mean ${k} times, and divide by ${k}!.`;
    steps.push([words, rounded(['mul', times, noneOf(m)], evalf(out))]);
  }
  return [out, steps];
}

/** The chance of at most k events, if there are m on average. */
export function eventsUpTo(m, k) {
  eventsChecks(m, k);
  if (k > MAX_WHOLE) throw tooLarge();
  const sizes = Array.from({ length: k + 1 }, (_, j) => simplify(mul(j ? power(m, num(j)) : ONE, overFactorial(j))));
  const out = mul(simplify(add(...sizes)), power(fn('exp', m), MINUS));
  const quiet = Math.exp(-evalf(m));
  let sum = 0;
  const rows = sizes.map((size, j) => {
    const chance = evalf(size) * quiet;
    sum += chance;
    return [String(j), percent(chance), percent(sum)];
  });
  const steps = [
    ['The chance that nothing happens at all.', rounded(noneOf(m), quiet)],
    [k ? 'Add up the chances for each number of events.' : "That's the only number that counts.", numberTree(decimal(evalf(out), 5))],
  ];
  return [out, steps, '', k < MAX_ROWS ? { head: ['events', 'exactly', 'at most'], rows } : undefined];
}

/** The chance that the next event comes within x, if it takes m on average. */
export function waiting(m, x) {
  if (evalf(m) <= 0) {
    throw new MathDomainError('The mean must be above 0.', {
      hint: 'A bus every 10 minutes on average, and the chance that it comes within 5: expcdf(10, 5).',
    });
  }
  if (evalf(x) <= 0) return [ZERO, [], "The wait can't be shorter than that."];
  const share = simplify(div(x, m));
  const longer = power(fn('exp', share), MINUS);
  const out = sub(ONE, longer);
  const steps = [
    ['How many average waits is that?', near(['div', treeFor(x), treeFor(m)], share, treeFor)],
    ['The chance that it takes longer.', rounded(noneOf(share), evalf(longer))],
    ['Everything else is sooner.', rounded(less(digits(1), noneOf(share)), evalf(out))],
  ];
  return [out, steps];
}

// --- the bell curve ----------------------------------------------------------

/** The z-score of `x`, and the step that finds it. */
function scored(x, m, sd, words) {
  const [z] = score(x, m, sd);
  if (isZero(m) && evalf(sd) === 1) return [z, []];
  return [z, [[words, near(['div', ['group', '(', ')', ['add', treeFor(x), treeFor(neg(m))]], treeFor(sd)], z, treeFor)]]];
}

/** Refuses letters. */
export function needNumbers(...vs) {
  if (vs.some((v) => letters(v).length)) throw new MathDomainError('This needs a number.');
}

/** The area under a bell curve to the left of x. */
export function below(x, m, sd) {
  needNumbers(x, m, sd);
  const [z, steps] = scored(x, m, sd, 'How many standard deviations is it from the mean?');
  const out = nt.normalCdf(evalf(z));
  return [out, [...steps, ['The area under the standard bell curve to the left of that.', numberTree(decimal(out, 5))]]];
}

/** The area under a bell curve from one value to another. */
export function between(low, high, m, sd) {
  needNumbers(low, high, m, sd);
  if (evalf(low) > evalf(high)) {
    throw new MathDomainError('The first value must be the smaller one.', {
      hint: 'From 85 to 115 with the mean 100 and the standard deviation 15: normbetween(85, 115, 100, 15).',
    });
  }
  const [a, first] = scored(low, m, sd, 'The lower end, in standard deviations from the mean.');
  const [b, second] = scored(high, m, sd, 'The upper end.');
  const isFar = evalf(a) > 3; // both areas are nearly 1 there, so the difference is taken on the other side
  const areas = [a, b].map((z) => nt.normalCdf(isFar ? -evalf(z) : evalf(z))).sort((u, v) => u - v);
  const [small, large] = areas.map((v) => numberTree(decimal(v, 5)));
  const out = areas[1] - areas[0];
  const steps = [
    ...first,
    ...second,
    [`The areas under the standard bell curve to the ${isFar ? 'right' : 'left'} of both ends.`, ['seq', small, large]],
    ['Take the smaller area away from the larger one.', rounded(less(large, small), out)],
  ];
  return [out, steps];
}

/** The value of a bell curve with the area p to its left. */
export function valueAt(p, m, sd) {
  needNumbers(p, m, sd);
  if (evalf(sd) <= 0) throw new MathDomainError('A standard deviation must be above 0.');
  const z = nt.normalInverse(evalf(p));
  const out = evalf(m) + evalf(sd) * z;
  const short = numberTree(decimal(z, 5));
  const steps = [['On the standard bell curve, this value has that area to its left.', short]];
  if (!(isZero(m) && evalf(sd) === 1))
    steps.push(['Go that many standard deviations from the mean.', rounded(['add', treeFor(m), ['mul', short, treeFor(sd)]], out)]);
  return [out, steps];
}
