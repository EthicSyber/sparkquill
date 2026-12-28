/**
 * Chance: joining probabilities, turning them around, counting, what to expect,
 * and trying things out. Mirrors src/sparkquill/mathkit/chance.py. Every
 * function that is exported and not a small helper gives back [value, steps, note, table].
 */
import { MathDomainError, MathLimitError, MathShapeError } from '../errors.js';
import { createRng } from '../random.js';
import { numberTree, simplify } from './algebra.js';
import { digits, is, plus, short, treeFor } from './data.js';
import { HALF, ONE, TWO, ZERO, add, decimal, div, evalf, isNum, isZero, letters, mul, num, power, sameValue, sub, treeOf } from './expr.js';
import * as nt from './numbers.js';
import { toText } from './syntax.js';

const MAX_DICE = 12;
const MAX_SUMS = 60;
const MAX_TRIES = 100000;
const MAX_WRITTEN = 12; // longer products aren't written out

/** Whether a fraction ends as a decimal, and people would write it that way: 3/10, but not 1/2. */
function ends(v) {
  if (!isNum(v)) return false;
  let rest = v.q.d;
  for (const p of [2n, 5n]) while (rest % p === 0n) rest /= p;
  return rest === 1n && v.q.d >= 10n;
}

/** Chances given as decimals stay decimals, and the ones given as fractions stay fractions. */
export const writer = (...vs) => (vs.some(ends) ? treeFor : treeOf);
/** How a table shows a chance: as people typed it where that is short, and rounded where it isn't. */
export const cell = (w) => (v) => (isNum(v) && toText(w(v)).length <= 7 ? toText(w(v)) : short(v));
export const less = (a, b) => ['add', a, ['neg', b]];
const above = (a, b) => !sameValue(a, b) && evalf(a) > evalf(b);

export function chances(vs) {
  for (const v of vs) if (letters(v).length || !(evalf(v) >= 0 && evalf(v) <= 1)) throw new MathDomainError('A probability must be from 0 to 1.');
}

/** The chance that at least one of two things happens. */
export function either(a, b, both) {
  chances([a, b, both]);
  if (above(both, a) || above(both, b)) {
    throw new MathDomainError("Both can't be more likely than one of them.", {
      hint: 'The last number is the chance that both happen: either(1/2, 1/3, 1/6).',
    });
  }
  const out = simplify(sub(add(a, b), both));
  if (above(out, ONE)) throw new MathDomainError("These three chances don't fit together: one of the two would be more than certain.");
  const w = writer(a, b, both);
  if (isZero(both)) return [out, [["They can't both happen, so add the chances.", is(['add', w(a), w(b)], w(out))]]];
  const total = simplify(add(a, b));
  const steps = [
    ['Add the two chances. What belongs to both gets counted twice.', is(['add', w(a), w(b)], w(total))],
    ['Take away once what was counted twice.', is(less(w(total), w(both)), w(out))],
  ];
  return [out, steps];
}

/** The chance of A, if you already know that B happened. */
export function given(both, known) {
  chances([both, known]);
  if (isZero(known)) {
    throw new MathDomainError("What never happens can't be known to have happened.", {
      hint: 'The second number is the chance of what you know: given(1/6, 1/2).',
    });
  }
  if (above(both, known)) {
    throw new MathDomainError("Both can't be more likely than one of them.", { hint: 'The first number is the chance that both happen: given(1/6, 1/2).' });
  }
  const w = writer(both, known);
  const out = simplify(div(both, known));
  const said = 'Only the cases where you know that it happened are left. Divide the chance of both by the chance of what you know.';
  return [out, [[said, is(['div', w(both), w(known)], w(out))]]];
}

/** How likely something is after a sign for it: the chance before, the chance of the sign if it's true, and if it isn't. */
export function bayes(prior, hit, alarm) {
  chances([prior, hit, alarm]);
  const w = writer(prior, hit, alarm);
  const rest = simplify(sub(ONE, prior));
  const yes = simplify(mul(prior, hit));
  const no = simplify(mul(rest, alarm));
  const seen = simplify(add(yes, no));
  if (isZero(seen)) throw new MathDomainError("This sign never shows up, so it can't tell you anything.");
  const out = simplify(div(yes, seen));
  const rows = [
    ["it's true", yes, simplify(sub(prior, yes)), prior],
    ["it isn't true", no, simplify(sub(rest, no)), rest],
    ['together', seen, simplify(sub(ONE, seen)), ONE],
  ].map(([name, ...row]) => [name, ...row.map(cell(w))]);
  const steps = [
    ["It's true, and the sign shows up.", is(['mul', w(prior), w(hit)], w(yes))],
    ["It isn't true, and the sign shows up anyway.", is(['mul', w(rest), w(alarm)], w(no))],
    ['Add both ways to see the sign.', is(['add', w(yes), w(no)], w(seen))],
    ['Which share of that is the first way?', is(['div', w(yes), w(seen)], w(out))],
  ];
  return [out, steps, '', { head: ['', 'sign', 'no sign', 'together'], rows }];
}

/** The chance that something happens at least once in some tries that don't influence each other. */
export function atLeastOne(p, n) {
  chances([p]);
  if (n < 1) throw new MathDomainError('There must be at least one try.');
  if (n > 1000) throw new MathLimitError('That number is too large.');
  const w = writer(p);
  const no = simplify(sub(ONE, p));
  const never = simplify(power(no, num(n)));
  const out = simplify(sub(ONE, never));
  const steps = [
    ["The chance that it doesn't happen in one try.", is(less(digits(1), w(p)), w(no))],
    [`It never happens in ${n} ${n === 1 ? 'try' : 'tries'}.`, is(['pow', w(no), digits(n)], w(never))],
    ['Everything else is at least once.', is(less(digits(1), w(never)), w(out))],
  ];
  return [out, steps];
}

// --- counting ---------------------------------------------------------------

const allTimes = (ns) => (ns.length === 1 ? digits(ns[0]) : ['mul', ...ns.map(digits)]);
const falling = (n, k) => allTimes(Array.from({ length: k }, (_, i) => n - i));

function factorial(n) {
  let out = 1n;
  for (let k = 2n; k <= BigInt(n); k += 1n) out *= k;
  return out;
}

export function arrangements(n, k) {
  const out = nt.permutations(BigInt(n), BigInt(k));
  if (k < 1 || k > Math.min(n, MAX_WRITTEN)) return [num(out), []];
  return [num(out), [[`There are ${n} ways for the first place, and one less for each place after it.`, is(falling(n, k), digits(out))]]];
}

export function choices(n, k) {
  const out = nt.combinations(BigInt(n), BigInt(k));
  const j = Math.min(k, n - k);
  if (k < 1 || k > n || j < 1 || j > MAX_WRITTEN) return [num(out), []];
  const top = nt.permutations(BigInt(n), BigInt(j));
  const steps = j < k ? [[`Choosing ${k} is the same as leaving out ${j}, so count that.`, null]] : [];
  steps.push([j > 1 ? `Put ${j} of the ${n} in order.` : `There are ${n} ways to choose one.`, is(falling(n, j), digits(top))]);
  if (j > 1) {
    const below = factorial(j);
    steps.push([`Each choice of ${j} was counted once for every order.`, is(falling(j, j), digits(below))]);
    steps.push(['Divide.', is(['div', digits(top), digits(below)], digits(out))]);
  }
  return [num(out), steps];
}

/** In how many orders a row can stand when some of the things look the same. */
export function groups(sizes) {
  if (sizes.some((k) => k < 0) || !sizes.some((k) => k > 0)) {
    throw new MathDomainError('Counting needs whole numbers from 0 up.', { hint: 'MISSISSIPPI has four i, four s, two p and one m: rearrange(4, 4, 2, 1).' });
  }
  const n = sizes.reduce((a, b) => a + b, 0);
  if (n > 1000) throw new MathLimitError('That number is too large.');
  const out = sizes.reduce((a, k) => a / factorial(k), factorial(n));
  const below = sizes.filter((k) => k > 1).map((k) => ['call', 'factorial', digits(k)]);
  const steps = [[`Things in all: ${n}. If all of them looked different, there would be ${n}! orders.`, ['call', 'factorial', digits(n)]]];
  if (below.length) {
    const said = 'Things that look the same can trade places without a change. Divide by the orders of each kind.';
    steps.push([said, is(['div', ['call', 'factorial', digits(n)], below.length === 1 ? below[0] : ['mul', ...below]], digits(out))]);
  }
  return [num(out), steps];
}

/** The chance of so many good ones when you draw without putting back. */
export function draw(good, everything, draws, hits) {
  if (Math.min(good, everything, draws, hits) < 0 || good > everything || draws > everything) {
    throw new MathDomainError("These numbers don't fit together.", { hint: 'Two aces in five cards out of 52, with 4 aces in it: draws(4, 52, 5, 2).' });
  }
  if (everything > 1000) throw new MathLimitError('That number is too large.');
  const others = everything - good;
  if (hits > good || hits > draws || draws - hits > others) return [ZERO, [], "That can't happen."];
  const [a, b, c] = [[good, hits], [others, draws - hits], [everything, draws]].map(([n, k]) => nt.combinations(BigInt(n), BigInt(k))); // prettier-ignore
  const out = simplify(div(num(a * b), num(c)));
  const pick = (n, k, ways) => ['rel', '=', ['call', 'comb', digits(n), digits(k)], digits(ways)];
  const steps = [
    [`Ways to get ${hits} of the ${good} good ones.`, pick(good, hits, a)],
    [`Ways to get the other ${draws - hits} from the ${others} that are left.`, pick(others, draws - hits, b)],
    [`All ways to draw ${draws} of ${everything}.`, pick(everything, draws, c)],
    ['Multiply the first two, and divide by the last.', is(['div', ['mul', digits(a), digits(b)], digits(c)], treeOf(out))],
  ];
  return [out, steps];
}

/** The chance that at least two of them share a day. A rounded number, because the exact one is hundreds of digits long. */
export function birthday(people, days) {
  if (people < 1 || days < 1) throw new MathDomainError('This needs at least one person and one day.');
  if (people > 5000 || days > 1000000) throw new MathLimitError('That number is too large.');
  let none = 1;
  for (let k = 0; k < people; k += 1) none *= Math.max(0, days - k) / days;
  const pairs = (people * (people - 1)) / 2;
  const different = numberTree(decimal(none, 10));
  const steps = [
    ['Look at the days one after the other. The first is free, and each one after that has to miss all the days before.', null],
    ['The chance that all the days are different.', different],
  ];
  if (people > 1) steps.push(['Everything else is at least one match.', less(digits(1), different)]);
  return [1 - none, steps, `There ${pairs === 1 ? 'is 1 pair' : `are ${pairs} pairs`}, and each of them could match.`];
}

// --- what to expect ---------------------------------------------------------

function addUp(ps) {
  chances(ps);
  const total = simplify(add(...ps));
  if (sameValue(total, ONE)) return;
  throw new MathShapeError(`The chances must add up to 1, and these make ${short(total).replace('≈ ', 'about ')}.`, {
    hint: 'An example: expected([0, 10], [3/4, 1/4]).',
  });
}

const average = (vs, ps) => simplify(add(...vs.map((v, i) => mul(v, ps[i]))));

export function expected(vs, ps) {
  addUp(ps);
  const w = writer(...ps, ...vs);
  const out = average(vs, ps);
  const adding = vs.length <= MAX_WRITTEN ? is(plus(vs.map((v, i) => ['mul', w(v), w(ps[i])])), w(out)) : w(out);
  return [out, [['Multiply each value by its chance, and add.', adding]], 'This is the average over many tries, and not what you get in a single one.'];
}

/** How far off you should expect to be: the variance of something random, or its root. */
export function expectedSpread(vs, ps, isRoot) {
  addUp(ps);
  const w = writer(...ps, ...vs);
  const m = average(vs, ps);
  const away = vs.map((v) => simplify(sub(v, m)));
  const parts = away.map((d, i) => simplify(mul(power(d, TWO), ps[i])));
  const v = simplify(add(...parts));
  const out = isRoot ? simplify(power(v, HALF)) : v;
  let table = null;
  if (vs.length <= 2 * MAX_WRITTEN && !letters(v).length) {
    const rows = vs.map((x, i) => [x, ps[i], away[i], simplify(power(away[i], TWO)), parts[i]].map(cell(w)));
    table = { head: ['value', 'chance', 'away from the mean', 'squared', 'squared · chance'], rows };
  }
  const steps = [
    ['Find the expected value.', w(m)],
    ['Take the distance of each value from it, square it, multiply by the chance, and add.', w(v)],
  ];
  if (isRoot) steps.push(['Take the square root.', treeOf(out)]);
  return [out, steps, '', table];
}

/** In how many ways each sum of some dice comes, in order. */
export function sumsOf(count, sides) {
  if (count < 1 || sides < 2) throw new MathDomainError('This needs at least one die, with two sides or more.');
  if (count > MAX_DICE || count * (sides - 1) >= MAX_SUMS) {
    throw new MathLimitError('These are too many sums for one table.', { hint: `Up to ${MAX_SUMS} different sums fit, with at most ${MAX_DICE} dice.` });
  }
  let ways = new Map([[0, 1n]]);
  for (let i = 0; i < count; i += 1) {
    const after = new Map();
    for (const [total, n] of ways) for (let face = 1; face <= sides; face += 1) after.set(total + face, (after.get(total + face) ?? 0n) + n);
    ways = after;
  }
  return [...ways].sort((a, b) => a[0] - b[0]);
}

export function dice(count, sides) {
  const found = sumsOf(count, sides);
  const whole = BigInt(sides) ** BigInt(count);
  const rows = found.map(([total, n]) => {
    const share = simplify(div(num(n), num(whole)));
    return [String(total), String(n), String(share), `${decimal(evalf(simplify(mul(num(100), share))), 4)}%`];
  });
  const note =
    count === 1
      ? `There are ${sides} equally likely results.`
      : `There are ${whole} equally likely results, and the table shows how many of them give each sum.`;
  return [num(whole), [], note, { head: [count > 1 ? 'sum' : 'result', 'ways', 'chance', 'in percent'], rows }];
}

// --- trying it out ----------------------------------------------------------

/** Something with this chance, tried again and again. */
export function tries(p, n, seed) {
  chances([p]);
  if (n < 1) throw new MathDomainError('There must be at least one try.');
  if (n > MAX_TRIES) throw new MathLimitError(`At most ${MAX_TRIES} tries.`);
  const luck = createRng(Number(BigInt.asUintN(32, BigInt(seed))));
  const chance = evalf(p);
  const marks = new Set([10, 100, 1000, 10000, 100000].filter((k) => k < n).concat(n));
  const rows = [];
  let hits = 0;
  for (let k = 1; k <= n; k += 1) {
    if (luck() < chance) hits += 1;
    if (marks.has(k)) rows.push([String(k), String(hits), `${decimal((100 * hits) / k, 4)}%`, `${decimal(100 * (hits / k - chance), 3)}%`]);
  }
  const note = 'With another number at the end, you get other luck: tries(1/6, 1000, 2). The more tries, the closer the share gets to the chance.';
  return [num(hits), [], note, { head: ['tries', 'hits', 'share', 'off by'], rows }];
}
