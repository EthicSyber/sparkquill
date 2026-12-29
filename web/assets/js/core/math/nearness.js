/**
 * Sequences far out, exactly: suprema, where a sequence stays close, what it
 * comes back to, and fractions between two numbers. Mirrors
 * src/sparkquill/mathkit/nearness.py. With (-1)^n in it, the odd and the even
 * places are looked at alone. Each part is a sum of fractions of polynomials
 * times q^n, kept as a list of { q, top, low }. A function gives back
 * [value, steps, note, table].
 */
import { MathDomainError, MathLimitError } from '../errors.js';
import { polyDiff, polyDiv, polyExpr, polyGcd, polyMul, polyRoots, trim } from './algebra.js';
import { INF, add, decimal, div, evalf, isNum, letters, mul, neg, num, power, subs, sym, treeOf } from './expr.js';
import { Q } from './rational.js';
import { toText } from './syntax.js';

const MAX_PARTS = 12;
const MAX_CALM = 5000; // where the calm part of a sequence begins at the latest
const MAX_PLACE = 1e15; // the largest place that is searched
const MAX_POWER = 20000; // the largest n in q^n
const MAX_DEGREE = 40;
const [ZERO, UNIT] = [new Q(0), new Q(1)];
const [NONE, ONE] = [[ZERO], [UNIT]];
const KIND = 'This works for fractions of polynomials, a polynomial times q^n, and signs such as (-1)^n.';
const HINT = 'Some examples: n/(n + 1), (-1)^n/n, n/2^n.';

export const say = (q) => toText(treeOf(q instanceof Q ? num(q) : q));
const oddOne = () => new MathDomainError(KIND, { hint: HINT });
const isNone = (p) => p.length === 1 && p[0].n === 0n;
export const signOf = (q) => (q.n > 0n ? 1 : q.n < 0n ? -1 : 0);

// --- a part of a sequence -----------------------------------------------------

function valueAt(p, n) {
  const at = new Q(n);
  return p.reduceRight((out, c) => out.mul(at).add(c), ZERO);
}

const plus = (a, b) => trim(Array.from({ length: Math.max(a.length, b.length) }, (_, i) => (a[i] ?? ZERO).add(b[i] ?? ZERO)));

/** A fraction of polynomials in lowest terms, with 1 in front of the highest power below. */
function short(top, low) {
  if (isNone(top)) return [NONE, ONE];
  if (top.length > MAX_DEGREE || low.length > MAX_DEGREE) throw new MathLimitError('The powers are too large here.');
  const g = polyGcd(top, low);
  const [a, b] = g.length > 1 ? [polyDiv(top, g)[0], polyDiv(low, g)[0]] : [top, low];
  return [a.map((c) => c.div(b.at(-1))), b.map((c) => c.div(b.at(-1)))];
}

const pick = (f, q) => f.find((t) => t.q.eq(q));
const isOne = (q) => q.eq(UNIT);
const largestFirst = (f) => [...f].sort((a, b) => b.q.cmp(a.q));

export function sum(a, b, size = 1) {
  let out = [...a];
  for (const { q, top, low } of b) {
    const { top: t, low: u } = pick(out, q) ?? { top: NONE, low: ONE };
    const scaled = size === 1 ? top : top.map((c) => c.neg());
    const [above, below] = short(plus(polyMul(t, low), polyMul(scaled, u)), polyMul(u, low));
    const made = { q, top: above, low: below };
    if (isNone(above)) out = out.filter((k) => !k.q.eq(q));
    else if (pick(out, q)) out = out.map((k) => (k.q.eq(q) ? made : k));
    else out.push(made);
  }
  return out;
}

function times(a, b) {
  let out = [];
  for (const f of a) {
    for (const g of b) {
      const [top, low] = short(polyMul(f.top, g.top), polyMul(f.low, g.low));
      out = sum(out, [{ q: f.q.mul(g.q), top, low }]);
    }
  }
  return out;
}

/** The numbers a and b of an exponent a*n + b. */
function linear(e, x) {
  const [b, a, two, five] = [0, 1, 2, 5].map((n) => subs(e, { [x]: num(n) }));
  if (![a, b, two, five].every(isNum)) return null;
  const slope = a.q.sub(b.q);
  return two.q.sub(a.q).eq(slope) && five.q.eq(slope.mul(new Q(5)).add(b.q)) ? [slope, b.q] : null;
}

const isWave = (e) => e.kind === 'f' && (e.name === 'sin' || e.name === 'cos');
const gcd = (a, b) => (b ? gcd(b, a % b) : a);
const isWhole = (q) => q.d === 1n;

/** After how many places the signs and the waves in it are back. */
export function period(e, x) {
  if (!letters(e).includes(x)) return 1;
  if (e.kind === '^' && isNum(e.args[0]) && e.args[0].q.n < 0n) {
    const ab = linear(e.args[1], x);
    if (!ab || !ab.every(isWhole)) throw oddOne();
    return ab[0].n % 2n === 0n ? 1 : 2;
  }
  if (isWave(e)) {
    const inner = e.args[0];
    const turn = linear(subs(inner, { '#pi': num(1) }), x);
    const isPure = turn && [0, 1].every((n) => subs(inner, { [x]: num(n), '#pi': num(0) }).key === '0');
    if (!isPure || subs(inner, { [x]: num(1), '#pi': num(2) }).key !== num(turn[0].add(turn[1]).mul(new Q(2))).key) throw oddOne();
    return Number(turn[0].div(new Q(2)).d);
  }
  let out = 1;
  for (const k of ['+', '*', '^'].includes(e.kind) ? e.args : []) {
    const m = period(k, x);
    out = (out / gcd(out, m)) * m;
  }
  if (out > MAX_PARTS) throw new MathLimitError('The signs and waves need too many places until they are back.');
  return out;
}

const constant = (q) => (q.n === 0n ? [] : [{ q: UNIT, top: [q], low: ONE }]);

/** An expression as a list of parts, for the places that behave as `at` does. */
export function read(e, x, at) {
  if (!letters(e).includes(x) || isWave(e)) {
    const v = subs(e, { [x]: num(at) });
    if (!isNum(v)) throw oddOne();
    return constant(v.q);
  }
  if (e.key === x) return [{ q: UNIT, top: [ZERO, UNIT], low: ONE }];
  if (e.kind === '+' || e.kind === '*') {
    const join = e.kind === '+' ? sum : times;
    return e.args.slice(1).reduce((out, k) => join(out, read(k, x, at)), read(e.args[0], x, at));
  }
  if (e.kind !== '^') throw oddOne();
  const [base, up] = e.args;
  if (isNum(up) && isWhole(up.q)) return readPower(base, Number(up.q.n), x, at);
  const ab = linear(up, x);
  const isFine = isNum(base) && ab?.every((q) => isWhole(q) && q.abs().cmp(new Q(100)) <= 0);
  if (!isFine) throw oddOne();
  const [a, b] = ab.map((q) => Number(q.n));
  const size = base.q.abs();
  const front = size.pow(b);
  const isMinus = base.q.n < 0n && Math.abs(a * at + b) % 2 === 1;
  return [{ q: size.pow(a), top: [isMinus ? front.neg() : front], low: ONE }];
}

function readPower(base, k, x, at) {
  if (Math.abs(k) > MAX_DEGREE) throw new MathLimitError('The powers are too large here.');
  let inner = read(base, x, at);
  if (k < 0) {
    if (inner.length !== 1) throw new MathDomainError(inner.length ? KIND : `${say(base)} is always 0.`, { hint: HINT });
    const [{ q, top, low }] = inner;
    const [above, below] = short(low, top);
    inner = [{ q: UNIT.div(q), top: above, low: below }];
  }
  let out = constant(UNIT);
  for (let i = 0; i < Math.abs(k); i += 1) out = times(out, inner);
  return out;
}

/** What it is `k` places further. */
export function shift(f, k) {
  const moved = (p) => p.reduceRight((out, c) => plus(polyMul(out, [new Q(k), UNIT]), [c]), NONE);
  return f.map(({ q, top, low }) => {
    const size = q.pow(k);
    const [above, below] = short(
      moved(top).map((c) => c.mul(size)),
      moved(low),
    );
    return { q, top: above, low: below };
  });
}

function partAt(f, n, x = 'n') {
  let out = ZERO;
  for (const { q, top, low } of f) {
    const below = valueAt(low, n);
    if (below.n === 0n) throw new MathDomainError(`There is no value at ${x} = ${n}.`);
    if (!isOne(q) && n > MAX_POWER) throw new MathLimitError('This would need too many places.');
    const v = valueAt(top, n).div(below);
    out = out.add(isOne(q) ? v : v.mul(q.pow(n)));
  }
  return out;
}

/** A place behind the last zero of a polynomial. */
function calmOf(p) {
  if (p.length < 2) return 1;
  const g = polyGcd(p, polyDiff(p));
  const one = g.length > 1 ? polyDiv(p, g)[0] : p;
  const real = polyRoots(one).filter(([re, im]) => Math.abs(im) < 1e-4 * (1 + Math.abs(re)));
  const out = Math.max(1, ...real.map(([re]) => Math.floor(re) + 2));
  if (out > MAX_CALM) throw new MathLimitError('This sequence needs too long until it is calm.');
  return out;
}

/** The sign of a part far out, and a place from which on it is right. */
export function far(f) {
  if (!f.length) return [1, 0];
  if (f.length === 1) {
    const [{ top, low }] = f;
    const n = Math.max(calmOf(top), calmOf(low));
    return [n, signOf(valueAt(top, n).div(valueAt(low, n)))];
  }
  const still = pick(f, UNIT);
  const wave = f.filter((t) => t !== still);
  if (!still || wave.length > 1 || still.top.length > 1 || still.low.length > 1) throw oddOne();
  const [c] = still.top;
  const isFading = wave[0].q.cmp(UNIT) < 0;
  const [start, side] = far(wave);
  let n = Math.max(start, far(sum(shift(wave, 1), wave, -1))[0]);
  while (partAt(wave, n).abs().cmp(c.abs()) < 0 !== isFading) {
    n += 1;
    if (n > MAX_CALM) throw new MathLimitError('This sequence needs too long until it is calm.');
  }
  return [n, isFading ? signOf(c) : side];
}

/** The limit of a part: a fraction, or plus or minus infinity. */
function goalOf(f) {
  let out = ZERO;
  for (const { q, top, low } of largestFirst(f)) {
    const size = q.cmp(UNIT);
    if (size > 0 || (size === 0 && top.length > low.length)) return signOf(top.at(-1)) * Infinity;
    if (size === 0) out = top.length === low.length ? top.at(-1) : ZERO;
  }
  return out;
}

const isEndless = (v) => typeof v === 'number';
const compareEnds = (a, b) => {
  if (!isEndless(a) && !isEndless(b)) return a.cmp(b);
  const [u, v] = [a, b].map((k) => (isEndless(k) ? k : 0));
  return u === v ? 0 : u < v ? -1 : 1;
};
const endExpr = (v) => (isEndless(v) ? (v > 0 ? INF : neg(INF)) : num(v));
const sayEnd = (v) => say(endExpr(v));

function different(list) {
  const out = [];
  for (const v of list) if (!out.some((w) => compareEnds(v, w) === 0)) out.push(v);
  return out.sort(compareEnds);
}

const isSame = (f, g) =>
  f.length === g.length &&
  f.every((t) => {
    const other = pick(g, t.q);
    const fits = (a, b) => a.length === b.length && a.every((c, i) => c.eq(b[i]));
    return other && fits(t.top, other.top) && fits(t.low, other.low);
  });

/** A sequence as parts: part `i` is for the places i + 1, i + 1 + m and so on. */
export class Parts {
  constructor(e) {
    const names = letters(e);
    if (names.length > 1) throw new MathDomainError('This needs a formula with one counting letter.', { hint: HINT });
    this.x = names[0] ?? 'n';
    this.m = period(e, this.x);
    this.parts = Array.from({ length: this.m }, (_, i) => read(e, this.x, i + 1));
    if (this.parts.every((p) => isSame(p, this.parts[0]))) [this.m, this.parts] = [1, this.parts.slice(0, 1)];
    // For each part: from where on, up or down, the limit.
    this.ways = this.parts.map((p) => {
      const [n, way] = far(sum(shift(p, this.m), p, -1));
      return [Math.max(n, ...p.map(({ low }) => calmOf(low))), way, goalOf(p)];
    });
    this.calm = Math.max(...this.ways.map(([n]) => n));
    for (let n = 1; n < this.calm; n += 1) this.term(n);
  }

  term(n) {
    return partAt(this.parts[(n - 1) % this.m], n, this.x);
  }

  /** The first place of part `i` that isn't before `n`. */
  first(i, n) {
    return n + ((((i + 1 - n) % this.m) + this.m) % this.m);
  }

  name(i) {
    if (this.m === 1) return '';
    if (this.m === 2) return i ? 'At the even places, ' : 'At the odd places, ';
    return `At the places ${i + 1}, ${i + 1 + this.m}, ${i + 1 + 2 * this.m} and so on, `;
  }

  /** The smallest number that no term from `start` on is above (or the largest that none is below), and where it is reached. */
  end(side, start = 1) {
    let [best, place] = [null, null];
    for (let n = start; n < Math.max(start, this.calm); n += 1) {
      const v = this.term(n);
      if (best === null || v.cmp(best) * side > 0) [best, place] = [v, n];
    }
    this.ways.forEach(([, way, goal], i) => {
      const n = this.first(i, Math.max(start, this.calm));
      const [v, where] = way === side ? [goal, null] : [this.term(n), n];
      const order = best === null ? side : compareEnds(v, best);
      if (order * side > 0 || (order === 0 && where !== null && (place === null || where < place))) [best, place] = [v, where];
    });
    return [best, place];
  }

  inWords() {
    const { m, x } = this;
    return this.ways.map(([n, way, goal], i) => {
      let at = this.first(i, n);
      while (way && at > m && this.term(at).cmp(this.term(at - m)) === way) at -= m;
      const here = `${this.name(i)}${m > 1 ? 'it' : 'It'} `;
      if (!way) return line(`${here}${at === i + 1 ? 'is' : `is, from ${x} = ${at} on,`} always ${say(goal)}.`);
      const start = at === i + 1 ? '' : ` from ${x} = ${at} on`;
      const size = isEndless(goal) ? ' and passes every number.' : ` and comes as close to ${say(goal)} as you like.`;
      return line(`${here}${way > 0 ? 'rises' : 'falls'}${start}${size}`);
    });
  }

  firstTerms() {
    return line(`The first terms: ${[1, 2, 3, 4, 5, 6].map((n) => say(this.term(n))).join(', ')}`);
  }
}

export const line = (words, tree = null) => [words, tree];

// --- tools --------------------------------------------------------------------

/** The supremum or the infimum of a sequence. */
export function bound(e, side) {
  const s = new Parts(e);
  const [best, place] = s.end(side);
  const steps = [s.firstTerms(), ...s.inWords()];
  const word = side > 0 ? 'above' : 'below';
  if (isEndless(best)) return [endExpr(best), steps, `No number is ${word} all terms, so it isn't bounded ${word}.`];
  const kind = side > 0 ? 'maximum' : 'minimum';
  const note = place === null ? `No term is ${say(best)}, so there's no ${kind}.` : `It's the term with ${s.x} = ${place}, so it's the ${kind}, too.`;
  return [num(best), steps, note];
}

export function boundOfSet(values, side) {
  if (!values.length || values.some((v) => letters(v).length)) throw new MathDomainError('This needs a set of numbers with at least one member.');
  const best = values.reduce((b, v) => ((evalf(v) - evalf(b)) * side > 0 ? v : b));
  return [best, [], `It's a member of the set, so it's the ${side > 0 ? 'maximum' : 'minimum'}, too.`];
}

/** The same for all solutions of an inequality. */
export function boundOfSolutions(s, side) {
  const [word, kind] = side > 0 ? ['above', 'maximum'] : ['below', 'minimum'];
  if (s.side || s.periodic || s.complex.length) throw new MathDomainError('This needs an inequality in one letter, such as x^2 < 2.');
  if (!s.ranges && !s.everything) {
    if (!s.exact.length && !s.rounded.length) throw new MathDomainError('The set is empty.');
    return boundOfSet([...s.exact, ...s.rounded.map((v) => num(Q.from(v)))], side);
  }
  if (!s.everything && !s.ranges.length) throw new MathDomainError('The set is empty.');
  const last = side > 0 ? INF : neg(INF);
  const r = s.everything ? null : s.ranges.at(side > 0 ? -1 : 0);
  let [end, isIn] = [last, false];
  if (r) [end, isIn] = side > 0 ? [r[1], r[3]] : [r[0], r[2]];
  const steps = [line('Solve it first:', s.tree())];
  if (end.key === INF.key || end.key === neg(INF).key) return [end, steps, `No number is ${word} all members, so the set isn't bounded ${word}.`];
  return [end, steps, isIn ? `It's a member of the set, so it's the ${kind}, too.` : `It isn't a member of the set, so there's no ${kind}.`];
}

/** Whether a sequence goes one way, and from where on. */
export function rising(e) {
  const s = new Parts(e);
  const { m, x, parts } = s;
  let start = s.calm;
  const ways = new Set();
  parts.forEach((p, i) => {
    const [n, way] = far(sum(shift(parts[(i + 1) % m], 1), p, -1));
    start = Math.max(start, n);
    ways.add(way);
  });
  const steps = [s.firstTerms()];
  if (ways.has(1) && ways.has(-1)) return [['word', 'neither'], [...steps, ...s.inWords()], 'It goes up and down again and again.'];
  const way = [1, -1].find((w) => ways.has(w)) ?? 0;
  while (start > 1 && ways.has(s.term(start).cmp(s.term(start - 1)))) start -= 1;
  let word = way > 0 ? 'rising' : 'falling';
  if (!way) word = 'constant';
  else if (ways.has(0)) word = way > 0 ? 'never falls' : 'never rises';
  if (m === 1 && way) {
    const f = sum(shift(parts[0], 1), parts[0], -1);
    steps.push(line(`The next term minus this one, which is ${way > 0 ? 'above' : 'below'} 0 from ${x} = ${start} on:`, treeOf(exprOf(f, x))));
  }
  const ends = different(s.ways.map((w) => w[2]));
  let note = '';
  if (ends.length === 1 && way) {
    note = isEndless(ends[0]) ? "It isn't bounded, so it has no limit." : `It's bounded, too, so it has a limit: ${say(ends[0])}.`;
  }
  return [['word', word + (start > 1 ? ` from ${x} = ${start} on` : '')], steps, note];
}

/** A part as an expression again. */
const exprOf = (f, x) =>
  add(
    ...largestFirst(f).map(({ q, top, low }) => {
      const one = div(polyExpr(top, x), polyExpr(low, x));
      return isOne(q) ? one : mul(one, power(num(q), sym(x)));
    }),
  );

function oneGoal(s) {
  const goals = different(s.ways.map((w) => w[2]));
  if (goals.some(isEndless)) throw new MathDomainError("There's no limit: the sequence isn't bounded.");
  if (goals.length > 1) throw new MathDomainError(`There's no limit: it comes back to ${goals.map(say).join(' and to ')} again and again.`);
  return goals[0];
}

export function errorOf(eps) {
  if (!isNum(eps) || eps.q.n <= 0n) throw new MathDomainError('The error has to be a fraction above 0, such as 1/100.');
  return eps.q;
}

/** The first number from `low` on that is good, if everything after a good one is good. */
export function search(isGood, low) {
  if (isGood(low)) return low;
  let step = 1;
  while (!isGood(low + step)) {
    step *= 2;
    if (low + step > MAX_PLACE) throw new MathLimitError('This would need too many places.');
  }
  let [bad, good] = [step > 1 ? low + step / 2 : low, low + step];
  while (good - bad > 1) {
    const middle = Math.floor((bad + good) / 2);
    if (isGood(middle)) good = middle;
    else bad = middle;
  }
  return good;
}

/** A fraction, or about a decimal if the fraction is long. */
export const sizeOf = (q) => (q.d < 1_000_000_000n && q.abs().n < 1_000_000_000n ? say(q) : `about ${decimal(q.toNumber(), 6)}`);

/** The first place from which on a sequence stays closer to its limit than an error. */
export function fromWhere(e, error) {
  const s = new Parts(e);
  const eps = errorOf(error);
  const goal = oneGoal(s);
  const gap = (n) => s.term(n).sub(goal).abs();
  const isNear = (n) => gap(n).cmp(eps) < 0;
  let last = 0;
  s.parts.forEach((p, i) => {
    const begin = s.first(i, Math.max(s.calm, far(sum(p, constant(goal), -1))[0]));
    const k = search((j) => isNear(begin + j * s.m), 0);
    let n = begin + (k - 1) * s.m;
    while (n > 0 && isNear(n)) n -= s.m;
    last = Math.max(last, n);
  });
  const { x } = s;
  const first = last + 1;
  const steps = [line(`The limit is ${say(goal)}.`)];
  if (s.m === 1) {
    const f = sum(s.parts[0], constant(goal), -1);
    steps.push(line('The distance to it, without its sign:', treeOf(exprOf(far(f)[1] >= 0 ? f : sum([], f, -1), x))));
  }
  if (last) steps.push(line(`At ${x} = ${last}, the distance is ${sizeOf(gap(last))}. That isn't below ${say(eps)}.`));
  steps.push(line(`At ${x} = ${first}, it's ${sizeOf(gap(first))}, and from there on, it stays below ${say(eps)}.`));
  return [num(first), steps, ''];
}

/** The first place from which on any two terms are closer to each other than an error. */
export function cauchyFrom(e, error) {
  const s = new Parts(e);
  const eps = errorOf(error);
  oneGoal(s);
  const ends = (n) => [s.end(1, n), s.end(-1, n)];
  const isGood = (n) => {
    const [[high, a], [low, b]] = ends(n);
    const order = high.sub(low).cmp(eps);
    return order < 0 || (order === 0 && (a === null || b === null));
  };
  const first = search(isGood, 1);
  const [[high], [low]] = ends(first);
  const steps = [
    line(`From ${s.x} = ${first} on, all terms are between ${sizeOf(low)} and ${sizeOf(high)}. So two of them are never ${say(eps)} or more apart.`),
  ];
  if (first > 1) {
    const [[top], [bottom]] = ends(first - 1);
    steps.unshift(line(`From ${s.x} = ${first - 1} on, the terms still fill everything from ${sizeOf(bottom)} to ${sizeOf(top)}. That's too much.`));
  }
  return [num(first), steps, "You don't need to know the limit for this."];
}

/** The numbers that a sequence comes back to again and again. */
export function clusters(e) {
  const s = new Parts(e);
  const goals = different(s.ways.map((w) => w[2]));
  const steps = [s.firstTerms(), ...s.inWords()];
  const whole = ['group', '{', '}', ...goals.map((g) => treeOf(endExpr(g)))];
  let note = `The largest one, ${sayEnd(goals.at(-1))}, is the limit superior, and the smallest one, ${sayEnd(goals[0])}, is the limit inferior.`;
  if (goals.length === 1) note = isEndless(goals[0]) ? "It's only one, and it isn't a number, so there's no limit." : "It's only one, so it's the limit.";
  return [whole, steps, note];
}

/** The fraction with the smallest number below the line between two numbers. */
export function simplest(a, b) {
  if (a.n < 0n && b.n > 0n) return ZERO;
  if (b.n <= 0n) return simplest(b.neg(), a.neg()).neg();
  const f = new Q(a.floor());
  const next = f.add(UNIT);
  if (next.cmp(b) < 0) return next;
  if (a.eq(f)) return f.add(new Q(1n, UNIT.div(b.sub(f)).floor() + 1n));
  return f.add(UNIT.div(simplest(UNIT.div(b.sub(f)), UNIT.div(a.sub(f)))));
}

/** A fraction between two numbers, as the proof finds it, and the simplest one. */
export function fractionIn(from, to) {
  if (letters(from).length || letters(to).length) throw new MathDomainError('This needs two numbers.', { hint: 'An example: fractionin(sqrt(2), 3/2).' });
  const read1 = (v) => (isNum(v) ? v.q : Q.from(evalf(v)));
  let [a, low, high] = [from, read1(from), read1(to)];
  if (low.cmp(high) > 0) [a, low, high] = [to, high, low];
  const isExact = isNum(from) && isNum(to);
  const gap = high.sub(low);
  if (gap.n === 0n) throw new MathDomainError('The two numbers are the same, so nothing is between them.');
  if (gap.cmp(new Q(1n, 10n ** (isExact ? 30n : 9n))) < 0) throw new MathLimitError('The two numbers are too close to each other here.');
  const n = UNIT.div(gap).floor() + 1n;
  const m = low.mul(new Q(n)).floor() + 1n;
  const steps = [
    line(`The gap is ${isExact ? sizeOf(gap) : `about ${decimal(gap.toNumber(), 6)}`}, and 1/${n} is smaller.`),
    line(`So steps of 1/${n} can't jump over the gap. The first one behind ${say(a)} is this one:`, ['div', treeOf(num(new Q(m))), treeOf(num(new Q(n)))]),
  ];
  const out = simplest(low, high);
  const note = out.eq(new Q(m, n)) ? '' : `${say(out)} is between them, too, and no fraction there has a smaller number below the line.`;
  return [num(out), steps, note];
}

/** Square roots as people in Babylon found them: the middle of x and a/x, with exact fractions. */
export function babylon(number, start, count) {
  if (!isNum(number) || !isNum(start) || number.q.n <= 0n || start.q.n <= 0n) {
    throw new MathDomainError('This needs two fractions above 0.', { hint: 'An example: babylon(2, 1, 4).' });
  }
  if (count < 1 || count > 7) throw new MathLimitError('From 1 to 7 steps, because the fractions double their length each time.');
  const a = number.q;
  let v = start.q;
  if ([a.n, a.d, v.n, v.d].some((k) => k > 1_000_000n)) throw new MathLimitError('The numbers are too large here.');
  const rows = [];
  for (let k = 0; k <= count; k += 1) {
    if (k) v = v.add(a.div(v)).div(new Q(2));
    rows.push([String(k), v.n < 10n ** 12n ? say(v) : 'a long fraction', decimal(v.toNumber()), decimal(v.mul(v).sub(a).toNumber(), 4)]);
  }
  const steps = [line(`Take the middle of x and ${say(a)}/x again and again.`)];
  const isExact = v.mul(v).eq(a);
  const note = isExact ? "It's the exact root." : 'From step 1 on, every value is above the root, and each one is smaller than the one before.';
  return [num(v), steps, note, { head: ['step', 'x', 'as a decimal', `x^2 - ${say(a)}`], rows }];
}

/** The first places of a positive fraction, rounded down or up. */
function digitsOf(q, places, isUp) {
  const size = 10n ** BigInt(places);
  const n = (q.n * size) / q.d + (isUp && (q.n * size) % q.d ? 1n : 0n);
  return `${n / size}.${String(n % size).padStart(places, '0')}`;
}

/** Two sequences with the number e between them. */
export function eBounds(n) {
  if (n < 1 || n > 2000) throw new MathLimitError('From 1 to 2000.');
  const step = new Q(n + 1, n);
  const low = step.pow(n);
  const ends = [digitsOf(low, 8, false), digitsOf(low.mul(step), 8, true)];
  const steps = [
    line(`(1 + 1/${n})^${n} rises with n, and it's below e: ${ends[0]}, rounded down.`),
    line(`(1 + 1/${n})^${n + 1} falls with n, and it's above e: ${ends[1]}, rounded up.`),
    line(`The gap is the first number divided by ${n}, so it goes to 0.`),
  ];
  return [['rel', '< <', ['num', ends[0]], ['const', 'e'], ['num', ends[1]]], steps, ''];
}
