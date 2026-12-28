/**
 * Ratios and percentages: shorten and share, more for more and less for more,
 * parts of a hundred, and what grows by percent. Mirrors
 * src/sparkquill/mathkit/ratios.py. Every function takes Q values and gives
 * back [value, steps, note, table].
 */
import { MathDomainError, MathLimitError } from '../errors.js';
import * as co from './columns.js';
import { is, plus } from './data.js';
import * as pt from './parts.js';
import { Q, absBig, gcdBig } from './rational.js';

const MAX_PARTS = 8;
const MAX_CHANGES = 12;
const MAX_YEARS = 60n;
const LIMIT = 10n ** 12n;
const ONE = new Q(1n);
const C = new Q(100n);
const HUNDRED = ['num', '100'];

function checked(...vs) {
  if (vs.some((v) => absBig(v.n) >= LIMIT || v.d >= LIMIT)) throw new MathLimitError('These numbers are too long to show every step.');
}

function above(vs, what) {
  if (vs.some((v) => v.sign <= 0)) throw new MathDomainError(`${what} above 0.`);
}

const goesOn = (v) => co.digitsAfter(v) === null;

/** With a point if the digits end, and as a mixed number if they don't. */
function say(v) {
  if (!goesOn(v)) return co.say(v);
  const [a, sign] = [absBig(v.n), v.sign < 0 ? '-' : ''];
  return a < v.d ? `${sign}${a}/${v.d}` : pt.sayMixed(v);
}
const treeOf = (v) => (goesOn(v) ? pt.treeOf(v) : co.treeOf(v));
const minus = (a, b) => plus([treeOf(a), ['neg', treeOf(b)]]);
const nearest = (v, unit) => new Q(v.mul(unit).add(new Q(1n, 2n)).floor()).div(unit);
const cents = (v) => co.point(v.mul(C).n, 2);
const colon = (ns) => ns.join(' : ');

/** A number as a percentage: 3/20 as 15%. */
function percentTree(v) {
  const size = v.abs().mul(C);
  const t = ['pct', goesOn(size) ? pt.asMixed(size) : co.treeOf(size)];
  return v.sign < 0 ? ['neg', t] : t;
}

/** For a percentage with digits that never end: about how much it is. */
const about = (v) => (goesOn(v.mul(C)) ? `That's about ${say(nearest(v.abs().mul(C), C))}%.` : '');

// --- ratios -------------------------------------------------------------------

const everyone = (vs) => (vs.length === 2 ? 'both' : 'all of them');

/** The smallest whole numbers in the same ratio, and how to get there. */
function shorter(vs) {
  if (vs.length < 2 || vs.length > MAX_PARTS) throw new MathLimitError(`A ratio has 2 to ${MAX_PARTS} numbers here.`);
  checked(...vs);
  above(vs, 'The numbers of a ratio are');
  const low = vs.reduce((a, v) => (a / gcdBig(a, v.d)) * v.d, 1n);
  let ns = vs.map((v) => (v.n * low) / v.d);
  checked(...ns.map((n) => new Q(n)));
  const steps = low > 1n ? [[`Multiply ${everyone(vs)} by ${low}, so that only whole numbers are left: ${colon(ns)}.`, null]] : [];
  const g = ns.reduce(gcdBig, 0n);
  if (g > 1n) {
    ns = ns.map((n) => n / g);
    steps.push([`Divide ${everyone(vs)} by ${g}: ${colon(ns)}.`, null]);
  }
  return [ns, steps];
}

/** A ratio with the smallest whole numbers. */
export function ratio(...vs) {
  const [ns, steps] = shorter(vs);
  if (!steps.length) steps.push([`No whole number above 1 divides ${everyone(ns)}, so it's as short as possible.`, null]);
  const [a, b] = ns;
  const note = `For every ${a} of the first, there ${b === 1n ? 'is' : 'are'} ${b} of the second. The first is ${new Q(a, a + b)} of everything.`;
  return [['word', colon(ns)], steps, ns.length === 2 ? note : '', null];
}

/** An amount that is shared in a ratio. */
export function share(amount, ...vs) {
  checked(amount);
  above([amount], 'You can only share an amount');
  const [ns, steps] = shorter(vs);
  const parts = ns.map((n) => new Q(n));
  const total = parts.reduce((a, b) => a.add(b));
  const one = amount.div(total);
  steps.push([`Count the parts: ${total}.`, is(plus(parts.map(treeOf)), treeOf(total))]);
  steps.push(['One part:', is(['div', treeOf(amount), treeOf(total)], treeOf(one))]);
  steps.push(['Give everyone their parts.', null]);
  const rows = parts.map((n, i) => [String(i + 1), String(n), say(n.mul(one))]);
  return [['group', '[', ']', ...parts.map((n) => treeOf(n.mul(one)))], steps, '', { head: ['share', 'parts', 'amount'], rows }];
}

/** If a belongs to x, what belongs to b? Twice as much for twice as many. */
export function ruleOfThree(a, x, b) {
  checked(a, x, b);
  above([a, x, b], 'This needs numbers');
  const one = x.div(a);
  const out = one.mul(b);
  const steps = [
    a.is(1)
      ? [`For 1, it's ${say(x)}.`, null]
      : [`For ${say(a)}, it's ${say(x)}. Divide by ${say(a)} to find it for 1.`, is(['div', treeOf(x), treeOf(a)], treeOf(one))],
  ];
  if (!b.is(1)) steps.push([`Multiply by ${say(b)} to find it for ${say(b)}.`, is(['mul', treeOf(b), treeOf(one)], treeOf(out))]);
  return [treeOf(out), steps, '', null];
}

/** If a belongs to x, what belongs to b? Half as much for twice as many. */
export function tradeOff(a, x, b) {
  checked(a, x, b);
  above([a, x, b], 'This needs numbers');
  const whole = a.mul(x);
  const out = treeOf(whole.div(b));
  const steps = [
    ['Multiply, because this amount always stays the same.', is(['mul', treeOf(a), treeOf(x)], treeOf(whole))],
    [`Divide it by ${say(b)}.`, is(['div', treeOf(whole), treeOf(b)], out)],
  ];
  return [out, steps, '', null];
}

// --- parts of a hundred -----------------------------------------------------------

/** A number as a percentage, or how many percent one number is of another. */
export function percent(value, whole = null) {
  let part = value;
  checked(part, whole ?? ONE);
  if (part.sign < 0) throw new MathDomainError('This works with numbers from 0 up.', { hint: 'percentchange(80, 60) finds a change, also a negative one.' });
  const steps = [];
  if (whole) {
    above([whole], 'The whole has to be');
    part = part.div(whole);
    steps.push(['Divide the part by the whole.', is(['div', treeOf(value), treeOf(whole)], treeOf(part))]);
  } else if (!part.isInt && !goesOn(part)) steps.push([`As a decimal, it's ${say(part)}.`, null]);
  steps.push(['Percent means hundredths, so take it 100 times.', is(['mul', HUNDRED, treeOf(part)], treeOf(part.mul(C)))]);
  return [percentTree(part), steps, about(part) || (part.cmp(ONE) > 0 ? 'More than 100% is more than the whole.' : ''), null];
}

/** So many percent of a number. */
export function percentOf(p, whole) {
  checked(p, whole);
  if (p.sign < 0 || whole.sign < 0) throw new MathDomainError('This works with numbers from 0 up.');
  const one = whole.div(C);
  const out = treeOf(one.mul(p));
  const steps = [['1% is a hundredth.', is(['div', treeOf(whole), HUNDRED], treeOf(one))]];
  if (!p.is(1)) steps.push([`${say(p)}% is ${say(p)} times as much.`, is(['mul', treeOf(p), treeOf(one)], out)]);
  return [out, steps, '', null];
}

/** The whole, if so many percent of it are known. */
export function hundred(p, part) {
  checked(p, part);
  above([p, part], 'This needs numbers');
  const one = part.div(p);
  const out = treeOf(one.mul(C));
  const first = p.is(1)
    ? [`1% is ${say(part)}.`, null]
    : [`${say(p)}% is ${say(part)}. Divide by ${say(p)} to find 1%.`, is(['div', treeOf(part), treeOf(p)], treeOf(one))];
  return [out, [first, ['The whole is 100%.', is(['mul', HUNDRED, treeOf(one)], out)]], '', null];
}

/** How many percent a number has grown or shrunk. */
export function percentChange(old, now) {
  checked(old, now);
  above([old], 'The old number has to be');
  if (now.sign < 0) throw new MathDomainError('This works with numbers from 0 up.');
  const change = now.sub(old);
  if (!change.sign) return [['pct', ['num', '0']], [['Nothing has changed.', null]], '', null];
  const [size, grows] = [change.abs(), change.sign > 0];
  const [big, small] = grows ? [now, old] : [old, now];
  const share_ = change.div(old);
  const steps = [
    [`It has ${grows ? 'grown' : 'shrunk'} by ${say(size)}.`, ['rel', '=', minus(big, small), treeOf(size)]],
    [`Compare that with the old number, ${say(old)}.`, is(['div', treeOf(size), treeOf(old)], treeOf(size.div(old)))],
    [`Write it as a percentage${grows ? '.' : ', with a minus because it got less.'}`, percentTree(share_)],
  ];
  return [percentTree(share_), steps, about(share_), null];
}

function factorFor(p) {
  if (p.add(C).sign < 0) throw new MathDomainError('Nothing can shrink by more than 100%.');
  return ONE.add(p.div(C));
}

const more = (p) => `${say(p.abs())}% ${p.sign < 0 ? 'less' : 'more'}`;

/** A number after one or more changes by percent, one after the other. */
export function afterPercent(start, ...ps) {
  if (ps.length > MAX_CHANGES) throw new MathLimitError(`This works with up to ${MAX_CHANGES} changes.`);
  checked(start, ...ps);
  above([start], 'The number at the start has to be');
  let at = start;
  const [steps, rows] = [[], []];
  for (const p of ps) {
    const f = factorFor(p);
    const next = at.mul(f);
    steps.push([`${more(p)} leaves ${say(p.add(C))}%, so multiply by ${say(f)}.`, is(['mul', treeOf(at), treeOf(f)], treeOf(next))]);
    at = next;
    checked(at);
    rows.push([`${p.sign < 0 ? '-' : '+'}${say(p.abs())}%`, say(f), say(at)]);
  }
  if (ps.length < 2) return [treeOf(at), steps, '', null];
  const whole = at.div(start).sub(ONE).mul(C);
  const note = whole.sign ? `Altogether, it's ${more(whole)} than at the start.` : "In the end, it's exactly as much as at the start.";
  return [treeOf(at), steps, note, { head: ['change', 'times', 'then'], rows }];
}

/** Money that grows by the same percentage every year, with interest on the interest. Rounded to cents only at the end. */
export function interest(start, p, years) {
  checked(start, p);
  above([start, p], 'This needs numbers');
  if (!years.isInt || years.n < 1n || years.n > MAX_YEARS) throw new MathDomainError(`The number of years is a whole number from 1 to ${MAX_YEARS}.`);
  if (start.cmp(new Q(10n ** 10n)) >= 0 || p.cmp(C) > 0) throw new MathLimitError('This works with up to 100% and less than 10,000,000,000.');
  const [f, n] = [factorFor(p), Number(years.n)];
  const money = Array.from({ length: n + 1 }, (_, k) => nearest(start.mul(f.pow(k)), C));
  const rows = money.map((v, k) => [String(k), cents(v), k ? cents(v.sub(money[k - 1])) : '']);
  const last = cents(money[n]);
  const steps = [
    [`Every year leaves ${say(p.add(C))}%, so multiply by ${say(f)}.`, null],
    n > 1
      ? [`Do that ${n} times, and round to cents at the end: ${last}.`, ['mul', treeOf(start), ['pow', treeOf(f), ['num', String(n)]]]]
      : [`Round to cents: ${last}.`, ['mul', treeOf(start), treeOf(f)]],
  ];
  const flat = nearest(start.mul(factorFor(p.mul(years))), C);
  return [['num', last], steps, n > 1 ? `Without interest on the interest, it would be ${cents(flat)}.` : '', { head: ['year', 'money', 'interest'], rows }];
}
