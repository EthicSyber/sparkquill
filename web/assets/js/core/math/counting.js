/**
 * Counting: choices with repeats, wrong hats, groups, sums, brackets and coins,
 * and formulas for numbers that build on each other. Mirrors
 * src/sparkquill/mathkit/counting.py. Every function that is exported gives
 * back [value, steps, note, table].
 */
import { MathDomainError, MathLimitError, MathShapeError, MathUnsolvedError } from '../errors.js';
import { factorPoly, simplify } from './algebra.js';
import { digits, is, plus } from './data.js';
import { HALF, ONE, TWO, ZERO, add, div, evalf, isZero, mul, neg, num, power, sub, sym, treeOf } from './expr.js';
import * as mx from './matrix.js';
import { Q } from './rational.js';
import { toText } from './syntax.js';

const MOST = 300;
const MAX_SHOWN = 12; // longer sums and tables aren't written out
const MAX_LISTED = 42; // so many sums or rows of brackets are shown one by one
const MAX_COINS = 20;
const MAX_BACK = 4; // a rule can look back so far

const callComb = (n, k) => ['call', 'comb', digits(n), digits(k)];
const total = (vs) => vs.reduce((a, b) => a + b, 0n);
const upTo = (n) => Array.from({ length: n + 1 }, (_, k) => k);
const things = (n, word = 'thing') => `${n} ${word}${n === 1 ? '' : 's'}`;

function check(ns, most = MOST) {
  if (Math.min(...ns) < 0) throw new MathDomainError('Counting needs whole numbers from 0 up.');
  if (Math.max(...ns) > most) throw new MathLimitError('That number is too large.');
}

function comb(n, k) {
  let out = 1n;
  for (let i = 1; i <= k; i += 1) out = (out * BigInt(n - i + 1)) / BigInt(i);
  return out;
}

const factorial = (n) => upTo(n).reduce((a, k) => a * BigInt(k || 1), 1n);
const signOf = (k) => (k % 2 ? -1n : 1n);

// --- choices with repeats, and drawers --------------------------------------

/** Ways to take k things of several kinds, as often as you like. */
export function multichoose(kinds, k) {
  check([kinds, k]);
  if (!kinds) return [num(k ? 0 : 1), []];
  const places = k + kinds - 1;
  const out = comb(places, k);
  const drawn = `Draw ${things(k, 'star')} for what you take, and ${things(kinds - 1, 'bar')} between the kinds. That makes ${things(places, 'place')}.`;
  return [num(out), [[drawn, null], ['Choose the places for the stars. The bars get the rest.', is(callComb(places, k), digits(out))]]]; // prettier-ignore
}

/** How many things the fullest hole has at least. */
export function pigeonhole(count, holes) {
  check([count, holes], 10 ** 15);
  if (!holes) throw new MathDomainError('There has to be a hole.');
  if (!count) return [ZERO, []];
  const out = (BigInt(count) + BigInt(holes) - 1n) / BigInt(holes);
  const less = out - 1n;
  const room = less * BigInt(holes);
  const steps = [
    [`If no hole had more than ${less}, there would be room for only ${room}.`, is(['mul', digits(holes), digits(less)], digits(room))],
    [`But there are ${count}. So some hole has at least ${out}.`, null],
  ];
  return [num(out), steps, 'It can be more. This is what you can be sure of.'];
}

// --- hats and boxes ---------------------------------------------------------

const signed = (values) => plus(values.map((v) => (v >= 0n ? digits(v) : ['neg', digits(-v)])));

/** In how many orders nobody gets their own thing. */
export function derange(n) {
  check([n]);
  const parts = upTo(n).map((k) => signOf(k) * comb(n, k) * factorial(n - k));
  const out = total(parts);
  if (n < 1 || n > MAX_SHOWN) return [num(out), []];
  const said = `Start with all ${n}! orders. Take away those where one person is right, put back those where two are right, and so on.`;
  const rows = parts.map((p, k) => [k, comb(n, k), factorial(n - k), p].map(String));
  const note = `That's ${toText(treeOf(num(out, factorial(n))))} of all ${factorial(n)} orders.`;
  return [num(out), [[said, is(signed(parts), digits(out))]], note, { head: ['right for sure', 'ways to choose them', 'orders of the rest', 'with its sign'], rows }]; // prettier-ignore
}

/** The rows 0 to n of the numbers of groupings: row m, place k is for m things in k groups. */
function groupsUpTo(n) {
  const rows = [[1n]];
  for (let m = 1; m <= n; m += 1) {
    const before = [...rows.at(-1), 0n];
    rows.push(upTo(m).map((k) => (k ? BigInt(k) * before[k] + before[k - 1] : 0n)));
  }
  return rows;
}

function triangle(rows) {
  const n = rows.length - 1;
  if (n < 1 || n > MAX_SHOWN) return null;
  const cells = (m) => upTo(n).map((k) => (k === 0 ? String(m) : k <= m ? String(rows[m][k]) : ''));
  return { head: upTo(n).map((k) => (k ? String(k) : 'things')), rows: upTo(n).slice(1).map(cells) }; // prettier-ignore
}

/** Ways to split n different things into k groups. */
export function stirling(n, k) {
  check([n, k]);
  const rows = groupsUpTo(n);
  const out = k <= n ? rows[n][k] : 0n;
  if (k <= 1 || k >= n) return [num(out), []];
  const [alone, joins] = rows[n - 1].slice(k - 1, k + 1);
  const joined = BigInt(k) * joins;
  const steps = [
    [`Take the last thing out, and split the other ${n - 1}. If they make ${k} groups, the last thing joins one of them.`, is(['mul', digits(k), digits(joins)], digits(joined))], // prettier-ignore
    [`If they make ${things(k - 1, 'group')}, the last thing is a group of its own.`, digits(alone)],
    ['Add both.', is(plus([digits(joined), digits(alone)]), digits(out))],
  ];
  return [num(out), steps, 'Neither the order of the groups nor the order inside of them counts.', triangle(rows)];
}

/** Ways to split n different things into groups, however many. */
export function bell(n) {
  check([n]);
  const rows = groupsUpTo(n);
  const out = total(rows[n]);
  const steps = n > 1 && n <= MAX_SHOWN ? [['Add the ways for 1 group, 2 groups and so on.', is(plus(rows[n].slice(1).map(digits)), digits(out))]] : [];
  return [num(out), steps, '', triangle(rows)];
}

/** Functions from n members to k goals that miss no goal. */
export function surjections(n, k) {
  check([n, k]);
  if (k > n) return [ZERO, [], `${things(n, 'arrow')} can't reach ${things(k, 'goal')}.`];
  const parts = upTo(k).map((j) => signOf(j) * comb(k, j) * BigInt(k - j) ** BigInt(n));
  const out = total(parts);
  if (k <= 1 || k > MAX_SHOWN || n > 30) return [num(out), []];
  const high = (j) => ['pow', digits(k - j), digits(n)];
  const shown = upTo(k - 1).map((j) => (j ? ['mul', digits(comb(k, j)), high(j)] : high(j)));
  const steps = [
    ['Start with all functions. Take away those that miss one goal, put back those that miss two, and so on.', plus(shown.map((t, j) => (j % 2 ? ['neg', t] : t)))], // prettier-ignore
    ['Work it out.', is(signed(parts.slice(0, -1)), digits(out))],
  ];
  return [num(out), steps];
}

// --- sums, brackets and coins -----------------------------------------------

/** Every way to write n as a sum of parts up to `most`, the largest part first. */
function sums(n, most, count) {
  if (!n) return count ? [] : [[]];
  if (count === 0) return [];
  const out = [];
  for (let first = Math.min(n, most); first > 0; first -= 1) {
    for (const rest of sums(n - first, first, count === null ? null : count - 1)) out.push([first, ...rest]);
  }
  return out;
}

/** Ways to write n as a sum of whole numbers from 1 up, where the order doesn't count. */
export function partitions(n, k = null) {
  check([n, k ?? 0]);
  let out;
  if (k === null) {
    const ways = upTo(n).map((i) => (i ? 0n : 1n));
    for (let part = 1; part <= n; part += 1) for (let sum = part; sum <= n; sum += 1) ways[sum] += ways[sum - part];
    out = ways[n];
  } else {
    const table = upTo(n).map((i) => upTo(k).map((j) => (i || j ? 0n : 1n)));
    for (let sum = 1; sum <= n; sum += 1) {
      for (let parts = 1; parts <= Math.min(k, sum); parts += 1) table[sum][parts] = table[sum - 1][parts - 1] + table[sum - parts][parts];
    }
    out = table[n][k];
  }
  if (!n || out < 1n || out > MAX_LISTED) return [num(out), []];
  return [num(out), [], "The order of the parts doesn't count.", { head: ['sum'], rows: sums(n, n, k).map((s) => [s.join(' + ')]) }];
}

function brackets(n) {
  if (!n) return [''];
  const out = [];
  for (let k = n - 1; k >= 0; k -= 1) for (const inside of brackets(k)) for (const after of brackets(n - 1 - k)) out.push(`(${inside})${after}`);
  return out;
}

/** Ways to write n pairs of brackets that match. */
export function catalan(n) {
  check([n]);
  const everything = comb(2 * n, n);
  const out = everything / BigInt(n + 1);
  if (!n) return [ONE, []];
  const steps = [
    [`Put ${n} opening brackets on ${2 * n} places, in any way.`, is(callComb(2 * n, n), digits(everything))],
    [`Only one in ${n + 1} of these rows never closes a bracket that isn't open.`, is(['div', digits(everything), digits(n + 1)], digits(out))],
  ];
  return [num(out), steps, '', out <= MAX_LISTED ? { head: ['row'], rows: brackets(n).map((row) => [row]) } : null];
}

/** Ways to pay an amount with these coins, each as often as you like. */
export function change(amount, given) {
  check([amount], 20_000);
  const coins = [...new Set(given)].sort((a, b) => a - b);
  if (!coins.length || coins[0] < 1) {
    throw new MathDomainError('A coin is worth a whole number from 1 up.', { hint: 'Write change(10, {1, 2, 5}).' });
  }
  if (coins.length > MAX_COINS) throw new MathLimitError(`That is more than ${MAX_COINS} coins.`);
  const short = amount <= MAX_SHOWN;
  const ways = upTo(amount).map((i) => (i ? 0n : 1n));
  const rows = [];
  for (const coin of coins) {
    for (let sum = coin; sum <= amount; sum += 1) ways[sum] += ways[sum - coin];
    if (short) rows.push([coin === coins[0] ? String(coin) : `and ${coin}`, ...ways.map(String)]);
  }
  if (!short) return [num(ways[amount]), []];
  const said = 'Add one coin after the other. Each amount can be paid as before, or with one more of the new coin, and then the rest is an amount to its left.'; // prettier-ignore
  return [num(ways[amount]), [[said, null]], '', { head: ['coins', ...upTo(amount).map(String)], rows }];
}

// --- numbers that build on each other ---------------------------------------

function givenFor(rule, starts, extra) {
  if (rule.length !== starts.length) {
    const hint = 'For a(n) = a(n-1) + a(n-2) with 0 and 1 at the start, write recur([1, 1], [0, 1]).';
    throw new MathShapeError('The rule and the start need the same length.', { hint });
  }
  if (rule.length > MAX_BACK) throw new MathLimitError(`The rule can look back ${MAX_BACK} numbers at most.`);
  if ([...rule, ...starts, extra ?? ZERO].some((v) => v.kind !== 'n')) throw new MathDomainError('This needs whole numbers or fractions.');
  return [rule.map((v) => v.q), starts.map((v) => v.q), (extra ?? ZERO).q];
}

function follow(rule, starts, extra, last) {
  const out = [...starts];
  while (out.length <= last) out.push(rule.reduce((sum, c, i) => sum.add(c.mul(out.at(-1 - i))), extra));
  return out.slice(0, last + 1);
}

const treeQ = (q) => treeOf(num(q));

/** The rule with the numbers before, as in 3*7 - 2*4. */
function shownRule(rule, extra, values) {
  const terms = [];
  rule.forEach((c, i) => {
    if (!c.sign) return;
    const v = treeQ(values[i]);
    const size = c.abs();
    const term = size.is(1) ? v : ['mul', treeQ(size), v];
    terms.push(c.sign < 0 ? ['neg', term] : term);
  });
  if (extra.sign) terms.push(extra.sign > 0 ? treeQ(extra) : ['neg', treeQ(extra.neg())]);
  return plus(terms.length ? terms : [treeOf(ZERO)]);
}

/** The numbers from place 0 to `last` when each one is made from the ones before. */
export function unroll(ruleGiven, startsGiven, last, extraGiven = null) {
  const [rule, starts, extra] = givenFor(ruleGiven, startsGiven, extraGiven);
  check([last]);
  const out = follow(rule, starts, extra, last);
  const k = rule.length;
  const steps = [];
  for (let i = k; i <= Math.min(last, k + 2); i += 1) {
    steps.push([`The number at place ${i}:`, is(shownRule(rule, extra, out.slice(i - k, i).reverse()), treeQ(out[i]))]);
  }
  return [out.map((v) => num(v)), steps, 'The first number is at place 0.'];
}

const largestFirst = (roots) => roots.sort((a, b) => evalf(b[0]) - evalf(a[0]));

/** The real roots of x^k = c1 x^(k-1) + ... + ck with how often they come, the largest first. */
function rootsOf(rule) {
  const out = [];
  for (const [f, many] of factorPoly([...[...rule].reverse().map((c) => c.neg()), new Q(1n)])[1]) {
    if (f.length === 2) {
      out.push([num(f[0].neg().div(f[1])), many]);
      continue;
    }
    const [c, b, a] = f.length === 3 ? f.map((v) => num(v)) : [ONE, ZERO, ONE];
    const under = sub(mul(b, b), mul(num(4), a, c));
    if (under.q.sign < 0) {
      const hint = 'unroll shows the numbers themselves.';
      throw new MathUnsolvedError('This rule has no formula with real numbers that SparkQuill can write.', { hint });
    }
    const root = power(under, HALF);
    for (const r of [root, neg(root)]) out.push([simplify(div(add(neg(b), r), mul(TWO, a))), many]);
  }
  return largestFirst(out);
}

/** A formula for the number at place n when each one is made from the ones before. */
export function recur(ruleGiven, startsGiven, extraGiven = null) {
  const [rule, starts, extra] = givenFor(ruleGiven, startsGiven, extraGiven);
  if (!rule.at(-1).sign) {
    throw new MathDomainError("The last number of the rule can't be 0.", { hint: 'Leave it out, and one number at the start, too.' });
  }
  const x = sym('x');
  const n = sym('n');
  const k = rule.length;
  const left = add(power(x, num(k)), ...rule.map((c, i) => neg(mul(num(c), power(x, num(k - 1 - i))))));
  let roots = rootsOf(rule);
  const steps = [
    ['Try a power: put x^n in the place of the number at n. After you divide by the smallest power, this is left.', is(treeOf(left), digits(0))],
    ['Solve it.', ['seq', ...roots.map(([r]) => is(['sym', 'x'], treeOf(r)))]],
  ];
  if (roots.some(([, many]) => many > 1)) steps.push(['A root that comes twice also gives n times its power.', null]);
  if (extra.sign) {
    steps.push(['The same number is added every time. That works like one more root, 1.', null]);
    const at = roots.findIndex(([r]) => r.kind === 'n' && r.q.is(1));
    if (at < 0) roots = largestFirst([...roots, [ONE, 1]]);
    else {
      roots[at] = [ONE, roots[at][1] + 1];
      steps.push(['But 1 is a root already, so it comes once more, with one more n in front.', null]);
    }
  }
  const kinds = roots.flatMap(([r, many]) => Array.from({ length: many }, (_, j) => [r, j]));
  const names = kinds.map((_, i) => sym('ABCDE'[i]));
  const partOf = (c, [r, j]) => mul(c, j ? power(n, num(j)) : ONE, power(r, n));
  steps.push(['So the formula has this form.', plus(names.map((name, i) => treeOf(partOf(name, kinds[i]))))]);
  const rows = follow(rule, starts, extra, kinds.length - 1).map((v, i) => [...kinds.map(([r, j]) => mul(num(i ** j), i ? power(r, num(i)) : ONE)), num(v)]);
  const done = mx.rref(rows.map((row) => row.map(mx.tidy)))[0];
  const found = done.map((row) => simplify(row.at(-1)));
  const asked = rows.map((row) => is(treeOf(add(...names.map((name, i) => mul(row[i], name)))), treeOf(row.at(-1))));
  steps.push([`Use the ${kinds.length === 1 ? 'first number' : `first ${kinds.length} numbers`} to find the letters.`, ['seq', ...asked]]);
  steps.push(['This is the solution.', ['seq', ...names.map((name, i) => is(treeOf(name), treeOf(found[i])))]]);
  const out = add(...found.flatMap((v, i) => (isZero(v) ? [] : [partOf(v, kinds[i])])));
  const first = follow(rule, starts, extra, 7).map((v) => toText(treeQ(v)));
  return [out, steps, 'n counts from 0.', { head: ['n', ...upTo(7).map(String)], rows: [['number', ...first]] }];
}
