/**
 * Sums without an end: whether they settle, for which x, and what they add up
 * to. And functions written as polynomials without an end. Mirrors
 * src/sparkquill/mathkit/endless.py. Every function that is exported gives
 * back [value, steps, note, table].
 */
import { MathDomainError, MathError, MathLimitError, MathUnsolvedError } from '../errors.js';
import { Q } from './rational.js';
import { Solutions, asFraction, coefficients, factor, factorPoly, onlyThese, polyDiv, polyMul, polyOf, simplify, together } from './algebra.js';
import * as ca from './calculus.js';
// prettier-ignore
import { E, HALF, INF, MINUS, ONE, PI, TWO, ZERO, add, compileReal, decimal, div, evalf, expand, fn, has, isInt, isNum, isZero, letters, mul, neg, num,
  power, splitCoef, sub, subs, sym, treeOf } from './expr.js';
import { upright } from './integrals.js';
import { toText } from './syntax.js';

const FIRST = 40; // so many terms are looked at, one by one, for a gap
const MAX_TERMS = 200; // in a table of partial sums
const MAX_ROWS = 20;
const MAX_BELOW = 1000000000n; // exact sums with more than this below the line become decimals
const MAX_SHIFT = 60; // so many terms can be taken away from a known sum
const MAX_ORDER = 20;
const LOOKS = 201; // points where the next derivative is measured
/** The sums of 1/k^2, 1/k^4 and so on are these numbers times a power of pi. */
const ZETA = { 2: new Q(1, 6), 4: new Q(1, 90), 6: new Q(1, 945), 8: new Q(1, 9450), 10: new Q(1, 93555) };
const UNKNOWN = "SparkQuill can't tell whether this series settles.";
const LOOK = { hint: 'Look at some partial sums, such as partialsums(1/n^2, n, 1, 10).' };
const Q0 = new Q(0);
const Q1 = new Q(1);

const say = (e) => toText(treeOf(e));
const factorsIn = (e) => (e.kind === '*' ? e.args : [e]);
const powerIn = (f) => (f.kind === '^' ? f.args : [f, ONE]);
const isLess = (q, k) => q.cmp(new Q(k)) < 0;
const factorial = (n) => {
  let out = 1n;
  for (let i = 2n; i <= BigInt(n); i += 1n) out *= i;
  return out;
};
/** n(n - 1)..., with `count` factors. */
const falling = (n, count) => {
  let out = 1n;
  for (let i = 0; i < count; i += 1) out *= BigInt(n - i);
  return out;
};
const choose = (n, k) => falling(n, k) / factorial(k);

// --- how fast something grows -------------------------------------------------

/**
 * Far out, the size of a term: c * k^p * ln(k)^logs * ratio^k * (k^k)^fast.
 * `huge` is for more than that, such as e^(k^2), or for less, such as e^(-k^2).
 */
class Size {
  constructor(c = ONE, { p = Q0, logs = Q0, ratio = ONE, fast = Q0, huge = 0 } = {}) {
    Object.assign(this, { c, p, logs, ratio, fast, huge });
  }

  get order() {
    const r = evalf(this.ratio);
    return [this.huge, this.fast.toNumber(), Math.abs(r - 1) < 1e-12 ? 0 : Math.log(r), this.p.toNumber(), this.logs.toNumber()];
  }

  /** 1 when it grows without end, -1 when it goes to 0, and 0 when it goes to c. */
  get direction() {
    return Math.sign(this.order.find((v) => v) ?? 0);
  }

  get isPower() {
    return this.order.slice(0, 3).every((v) => !v);
  }

  with(c) {
    return new Size(c, this);
  }
}

function times(a, b) {
  if (a.huge * b.huge < 0) return null;
  return new Size(mul(a.c, b.c), {
    p: a.p.add(b.p),
    logs: a.logs.add(b.logs),
    ratio: simplify(mul(a.ratio, b.ratio)),
    fast: a.fast.add(b.fast),
    huge: a.huge || b.huge,
  });
}

function toThe(a, q) {
  const e = num(q);
  return new Size(power(a.c, e), {
    p: a.p.mul(q),
    logs: a.logs.mul(q),
    ratio: power(a.ratio, e),
    fast: a.fast.mul(q),
    huge: a.huge * (q.sign > 0 ? 1 : -1),
  });
}

function limitOf(e, k) {
  try {
    return ca.limit(e, k, INF);
  } catch (err) {
    onlyThese(err, MathError);
    return null;
  }
}

/** a and b of a*k + b. */
function linear(e, k) {
  const cs = coefficients(e, k);
  return cs && cs.length === 2 && cs.every(isNum) ? [cs[1].q, cs[0].q] : null;
}

const isLarger = (a, b) => {
  const i = a.findIndex((v, n) => v !== b[n]);
  return i >= 0 && a[i] > b[i];
};
const endless = (v) => has(v, '#inf');

/** How fast `e` grows as `k` grows, or null when that can't be told. */
function sizeOf(e, k) {
  if (!has(e, k)) return isZero(e) ? null : new Size(e);
  if (e.kind === 's') return new Size(ONE, { p: Q1 });
  if (e.kind === '*') {
    return e.args.reduce((out, f) => {
      const one = sizeOf(f, k);
      return out && one && times(out, one);
    }, new Size());
  }
  if (e.kind === '+') return sizeOfSum(e, k);
  if (e.kind === '^') return sizeOfPower(...e.args, k);
  return sizeOfFunction(e, k);
}

function sizeOfSum(e, k) {
  const parts = e.args.map((t) => sizeOf(t, k));
  if (parts.includes(null)) return null;
  const top = parts.map((s) => s.order).reduce((a, b) => (isLarger(b, a) ? b : a));
  const big = parts.filter((s) => s.order.every((v, i) => v === top[i]));
  const c = simplify(add(...big.map((s) => s.c)));
  if (!isZero(c)) return big[0].with(c);
  // The largest parts cancel, so write it another way, or compare it with powers.
  const one = together(e);
  const made = one.kind === '+' || one.key === e.key ? ca.rationalized(e) : null;
  const other = one.kind !== '+' && one.key !== e.key ? one : made ? div(made[1], made[2]) : null;
  const found = other && other.key !== e.key && other.kind !== '+' ? sizeOf(other, k) : null;
  if (found) return found;
  for (let twice = 1; twice < 13; twice += 1) {
    const at = limitOf(mul(e, power(sym(k), num(twice, 2))), k);
    if (!at || endless(at)) return null;
    if (!isZero(at)) return new Size(at, { p: new Q(-twice, 2) });
  }
  return null;
}

function sizeOfPower(b, x, k) {
  if (!has(x, k)) {
    const inner = sizeOf(b, k);
    return inner && isNum(x) ? toThe(inner, x.q) : null;
  }
  const ab = linear(x, k);
  if (!has(b, k)) {
    if (letters(b).length || evalf(b) <= 0) return null;
    if (ab) return new Size(power(b, num(ab[1])), { ratio: simplify(power(b, num(ab[0]))) });
    const cs = coefficients(x, k);
    if (cs) return new Size(ONE, { huge: evalf(cs.at(-1)) > 0 === evalf(b) > 1 ? 1 : -1 });
    const at = limitOf(x, k);
    return !at || endless(at) ? null : new Size(power(b, at));
  }
  const base = sizeOf(b, k);
  if (!base || !base.isPower || (base.logs.sign && ab)) return null;
  if (!ab) {
    // (1 + s/k)^(k^2) is like (e^s)^k
    const cs = coefficients(x, k);
    const fits = cs && cs.length === 3 && isNum(cs[2]) && !base.p.sign && base.c.key === '1';
    const s = fits ? limitOf(mul(sym(k), sub(b, ONE)), k) : null;
    if (s && !isZero(s) && !endless(s)) return new Size(ONE, { ratio: simplify(power(E, mul(cs[2], s))) });
    const to = limitOf(x, k); // such as k^(1/k), or k^(1/k - 2)
    const at = to && isNum(to) ? limitOf(power(b, sub(x, to)), k) : null;
    return !at || isZero(at) || endless(at) ? null : times(new Size(at), toThe(base, to.q));
  }
  // b is c*k^p*(1 + s/k + ...), and (1 + s/k)^k goes to e^s
  const lead = mul(base.c, power(sym(k), num(base.p)));
  const s = limitOf(mul(sym(k), sub(div(b, lead), ONE)), k);
  if (!s || endless(s)) return null;
  const [a, d] = ab;
  return new Size(mul(power(base.c, num(d)), power(E, mul(num(a), s))), {
    p: base.p.mul(d),
    ratio: simplify(power(base.c, num(a))),
    fast: base.p.mul(a),
  });
}

function sizeOfFunction(e, k) {
  const [u] = e.args;
  if (e.name === 'factorial') {
    const ab = linear(u, k);
    if (!ab || ab[0].sign <= 0 || !ab.every((q) => q.isInt)) return null;
    const [a, b] = ab; // Stirling: n! is about sqrt(2*pi*n)*(n/e)^n
    const p = b.add(new Q(1, 2));
    return new Size(mul(power(mul(TWO, PI), HALF), power(num(a), num(p))), { p, ratio: power(div(num(a), E), num(a)), fast: a });
  }
  const inner = sizeOf(u, k);
  if (!inner) return null;
  const way = inner.direction;
  if (e.name === 'abs') return inner.with(fn('abs', inner.c));
  if (e.name === 'ln') {
    if (inner.huge) return null;
    if (inner.fast.sign) return new Size(num(inner.fast), { p: Q1, logs: Q1 });
    if (inner.order[2]) return new Size(fn('ln', inner.ratio), { p: Q1 });
    if (inner.p.sign) return new Size(num(inner.p), { logs: Q1 });
    if (inner.logs.sign) return null;
    return inner.c.key === '1' ? sizeOf(simplify(sub(u, ONE)), k) : new Size(fn('ln', inner.c));
  }
  if (['sin', 'tan', 'asin', 'atan', 'sinh', 'tanh'].includes(e.name) && way < 0) return inner;
  if (e.name === 'atan' && way > 0) return new Size(mul(PI, HALF, num(evalf(inner.c) > 0 ? 1 : -1)));
  if (['cos', 'cosh'].includes(e.name) && way < 0) return new Size();
  if (!way && ['sin', 'cos', 'tan', 'atan', 'asin', 'acos', 'sinh', 'cosh', 'tanh'].includes(e.name)) {
    const at = fn(e.name, inner.c);
    return isZero(at) ? null : new Size(at);
  }
  return null;
}

// --- whether a series settles -------------------------------------------------

/** The factors of a term as bases and exponents. `(2x)^k` gives 2 and x, because k is a whole number. */
function factorsOf(e, k) {
  return factorsIn(e).flatMap((f) => {
    const [b, x] = powerIn(f);
    if (has(x, k) && b.kind === '*') return b.args.map((g) => (g.kind === '^' && isInt(g.args[1]) ? [g.args[0], mul(g.args[1], x)] : [g, x]));
    return [has(x, k) && b.kind === '^' && isInt(b.args[1]) ? [b.args[0], mul(b.args[1], x)] : [b, x]];
  });
}

const isWhole = (ab) => ab && ab.every((q) => q.isInt);

/** A term with its powers taken apart, and with what is above and below cancelled. */
function tidy(term, k) {
  const e = term.kind === '+' ? together(term) : term;
  const pairs = factorsOf(e, k);
  let [r, front, count] = [Q1, Q1, 0];
  const out = [];
  for (const [b, x] of pairs) {
    const ab = isNum(b) ? linear(x, k) : null;
    if (isWhole(ab) && ab.every((q) => !(q.abs().cmp(new Q(MAX_ORDER)) > 0))) {
      r = r.mul(b.q.pow(Number(ab[0].n)));
      front = front.mul(b.q.pow(Number(ab[1].n)));
      count += 1;
    } else out.push(power(b, x));
  }
  if (count < 2 && !r.is(1) && r.n !== -1n) return mul(...pairs.map(([b, x]) => power(b, x)));
  const n = sym(k);
  const turn = front.sign > 0 ? ONE : MINUS;
  const signs = r.sign < 0 ? power(MINUS, front.sign > 0 ? n : add(n, ONE)) : turn;
  const powers = [
    [r.abs().n, n],
    [r.d, neg(n)],
  ].filter(([b]) => b !== 1n);
  return mul(num(front.abs()), signs, ...out, ...powers.map(([b, x]) => power(num(b), x)));
}

const isOdd = (q) => q.n % 2n !== 0n;

/** Whether the signs take turns, the term without its sign, and the waves in it, such as `sin(k)`. */
function signsOf(e, k) {
  let turns = false;
  const [rest, waves] = [[], []];
  for (const [b, x] of factorsOf(e, k)) {
    const ab = has(x, k) ? linear(x, k) : null;
    if (isWhole(ab) && isNum(b) && b.q.sign < 0) {
      if (isOdd(ab[0])) turns = !turns;
      if (b.key !== '-1') rest.push(power(num(b.q.neg()), x));
    } else if (b.kind === 'f' && ['sin', 'cos'].includes(b.name) && has(b, k) && isInt(x) && x.q.sign > 0 && isWave(b, k)) {
      const cs = coefficients(b.args[0], k);
      if (b.name === 'cos' && cs && cs.length === 2 && isZero(cs[0]) && cs[1].key === PI.key) {
        if (isOdd(x.q)) turns = !turns;
      } else waves.push(b);
    } else rest.push(power(b, x));
  }
  const out = mul(...rest);
  return [turns, splitCoef(out)[0].sign < 0 ? neg(out) : out, waves];
}

function isWave(f, k) {
  const s = sizeOf(f.args[0], k);
  return !s || s.direction > 0;
}

/** Every term has to have a value, from the first one on. */
function haveValues(e, k, a) {
  for (let v = a; v < a + FIRST; v += 1) {
    try {
      evalf(simplify(subs(e, { [k]: num(v) })));
    } catch (err) {
      onlyThese(err, MathDomainError);
      throw new MathDomainError(`The term for ${k} = ${v} has no value.`, { hint: `Start later, such as converges(${say(e)}, ${k}, ${v + 1}).` });
    }
  }
}

/** The next term divided by this one, with factorials and powers cancelled. */
function nextOver(e, k) {
  const next = { [k]: add(sym(k), ONE) };
  const out = [];
  for (const [b, x] of factorsOf(e, k)) {
    const ab = has(x, k) ? linear(x, k) : null;
    const inside = b.kind === 'f' && b.name === 'factorial' ? linear(b.args[0], k) : null;
    if (ab && !has(b, k)) out.push(power(b, num(ab[0])));
    else if (!has(b, k) && !has(x, k)) continue;
    else if (inside) for (let j = 1; j <= Number(inside[0].n); j += 1) out.push(power(add(b.args[0], num(j)), x));
    else out.push(power(subs(b, next), subs(x, next)), power(b, neg(x)));
  }
  return simplify(mul(...out));
}

const RATIO = 'The ratio test: divide the size of the next term by the size of this one.';

/** Whether the sizes of the terms add up to a number, and why. */
function reason(k, turns, rest, s) {
  const [n, far] = [sym(k), s.direction];
  const factors = factorsOf(rest, k);
  const grows = factors.filter(([, x]) => has(x, k));
  if (grows.length && factors.every(([b, x]) => !has(b, k) && (linear(x, k) || !has(x, k)))) {
    const r = turns ? mul(s.ratio, MINUS) : s.ratio;
    const inside = far < 0 ? 'between -1 and 1, so this geometric series settles.' : "not between -1 and 1, so this geometric series doesn't settle.";
    return [far < 0, [[`Each term is ${say(r)} times the one before. That is ${inside}`, null]]];
  }
  if (far >= 0) {
    const goes = far ? 'grow without end' : `go to ${say(simplify(s.c))}`;
    const whose = turns ? 'The sizes of the terms' : 'The terms';
    return [false, [[`${whose} ${goes}. They would have to go to 0, or the sum can't settle.`, null]]];
  }
  if (!s.isPower) {
    const byRoot = grows.length && !factors.some(([b]) => b.kind === 'f' && b.name === 'factorial') && (s.huge || grows.some(([b]) => has(b, k)));
    const to = s.huge || s.fast.sign ? ZERO : s.ratio;
    if (byRoot) {
      const tail = to.key !== '0' && factors.some(([b, x]) => has(b, k) && !has(x, k)) ? `, because ${k}^(1/${k}) goes to 1` : '';
      const start = `The root test: take the ${k}th root of the size of a term. It goes to ${say(to)}${tail}.`;
      return [true, [[`${start} That is less than 1, so the series settles.`, null]]];
    }
    return [
      true,
      [
        [RATIO, treeOf(nextOver(rest, k))],
        [`It goes to ${say(to)}. That is less than 1, so the series settles.`, null],
      ],
    ];
  }
  const p = s.p.neg();
  const isLarge = p.cmp(Q1) > 0;
  const like = div(ONE, power(n, num(p)));
  const against = p.is(1) ? 'not larger than 1' : isLarge ? 'larger than 1' : 'smaller than 1';
  const size = `The exponent is ${say(num(p))}, ${against}, so it ${isLarge ? 'settles' : 'grows without end'}.`;
  if (s.logs.sign && p.is(1)) {
    const fine = isLess(s.logs, -1);
    const terms = say(mul(s.c, power(n, MINUS), power(fn('ln', n), num(s.logs))));
    const area = say(power(sym('u'), num(s.logs)));
    return [
      fine,
      [
        [`Compare the sum with an area. Far out, the terms are like ${terms}, and with u = ln(${k}), its integral is that of ${area}.`, null],
        [`The area is ${fine ? 'finite, so the series settles' : 'infinite, so the series does not settle'}.`, null],
      ],
    ];
  }
  if (s.logs.sign) {
    const near = say(div(ONE, power(n, num(p.add(Q1).div(new Q(2))))));
    const start = `A logarithm grows more slowly than any power of ${k}. So far out, the terms are ${isLarge ? 'smaller' : 'larger'} than those of ${near}`;
    return [isLarge, [[`${start}, and that sum ${isLarge ? 'settles' : 'grows without end'}.`, null]]];
  }
  if (rest.key === mul(s.c, power(n, num(s.p))).key) return [isLarge, [[`This is a p-series${s.c.key === '1' ? '' : ', times a number'}. ${size}`, null]]];
  const c = simplify(s.c);
  const whose = turns ? 'the sizes of the terms' : 'the terms';
  const goes = `Far out, ${whose} are like ${say(mul(c, like))}: divided by ${say(like)}, they go to ${say(c)}.`;
  return [
    isLarge,
    [
      [`${goes} So both sums do the same.`, null],
      [`The sum of ${say(like)} is a p-series. ${size}`, null],
    ],
  ];
}

/** Whether the series settles, whether it does so absolutely, and the steps. */
function verdict(term, k) {
  const e = tidy(term, k);
  if (isZero(e)) return [true, true, [['Every term is 0.', null]]];
  const [turns, rest, waves] = signsOf(e, k);
  const s = sizeOf(rest, k);
  if (!s) throw new MathUnsolvedError(UNKNOWN, LOOK);
  if (waves.length) {
    const [fine, steps] = reason(k, true, rest, s);
    if (!fine) throw new MathUnsolvedError(UNKNOWN, LOOK);
    const said = `${waves.map(say).join(' and ')} ${waves.length === 1 ? 'is' : 'are'} never larger than 1.`;
    return [true, true, [[`${said} So the sizes of the terms are at most these:`, treeOf(rest)], ...steps]];
  }
  const [fine, steps] = reason(k, turns, rest, s);
  if (!turns || !s.isPower || s.direction >= 0) return [fine, fine, steps];
  if (fine) {
    const first = ['Look at the sizes first, without the signs.', treeOf(rest)];
    return [true, true, [first, ...steps, ['When the sizes add up to a number, the series with its signs settles, too.', null]]];
  }
  const first = ['The signs take turns, and the sizes get smaller and go to 0. So the series settles.', treeOf(rest)];
  return [true, false, [first, [`But without the signs, it doesn't. ${steps[0][0]}`, steps[0][1]], ...steps.slice(1)]];
}

const race = (k) => `Far out, powers beat logarithms, b^${k} beats every power of ${k}, ${k}! beats every b^${k}, and ${k}^${k} beats ${k}!`;

/** Where `e` goes when `k` grows without end, from how fast its parts grow. Null when that can't be told. */
export function farOut(e, k) {
  if (letters(e).length !== 1 || !has(e, k)) return null;
  let out = ZERO;
  try {
    const [turns, rest, waves] = signsOf(tidy(e, k), k);
    const size = sizeOf(rest, k);
    const near = [12, 30].map((v) => evalf(subs(rest, { [k]: num(v) })));
    if (!size || waves.length || !near.every(isFloat) || (turns && size.direction >= 0)) return null;
    if (size.direction >= 0) {
      const c = evalf(size.c);
      if (size.direction === 0) out = simplify(size.c);
      else out = c > 0 ? INF : neg(INF);
      if (near[1] * c <= 0) return null;
      if (evalf(subs(e, { [k]: num(30) })) * near[1] < 0) out = neg(out); // the size has lost its minus sign
    }
  } catch (err) {
    onlyThese(err, MathError);
    return null;
  }
  return [out, [[race(k), null]], '', null];
}

/** Whether the terms add up to a number when they go on without end. */
export function converges(e, k, a = 1) {
  if (letters(e).some((x) => x !== k)) {
    throw new MathDomainError('There is another letter in the terms, so it depends.', {
      hint: 'interval(x^n/n, n, x) finds the x for which a series settles.',
    });
  }
  haveValues(e, k, a);
  const [fine, whole, steps] = verdict(e, k);
  if (!fine) return ['diverges', steps, '', null];
  const [turns, , waves] = signsOf(tidy(e, k), k);
  const notes = [];
  if (turns || waves.length) {
    notes.push(whole ? 'It converges absolutely: it does so without the signs, too.' : 'It converges conditionally: it needs its signs.');
  }
  try {
    const found = knownSum(e, k, a);
    if (found) notes.push(`The sum is ${say(found[0])}.`);
  } catch (err) {
    onlyThese(err, MathError);
  }
  return ['converges', steps, notes.join(' '), null];
}

// --- for which x --------------------------------------------------------------

const ONLY_POWERS = ['Only powers of x, or of x minus a number, can be in a power series.', { hint: 'An example: interval((x - 2)^n/n, n, x).' }];

/** The x for which a power series settles. */
export function interval(e, k, x, a = 1) {
  if (k === x || !has(e, x) || letters(e).some((v) => v !== k && v !== x)) {
    throw new MathDomainError('This needs the terms of a power series, with a counting letter and an x.', { hint: 'An example: interval(x^n/n, n, x).' });
  }
  let [base, up] = [null, ZERO];
  const rest = [];
  for (const [b, p] of factorsOf(e, k)) {
    if (!has(b, x) && !has(p, x)) {
      rest.push(power(b, p));
      continue;
    }
    const cs = coefficients(b, x);
    if (has(p, x) || !cs || cs.length !== 2 || !cs.every(isNum)) throw new MathUnsolvedError(...ONLY_POWERS);
    const lead = cs[1];
    const inside = simplify(div(b, lead));
    if (base && base.key !== inside.key) throw new MathUnsolvedError(...ONLY_POWERS);
    [base, up] = [inside, add(up, p)];
    rest.push(power(lead, p));
  }
  const step = linear(up, k);
  if (!isWhole(step) || step[0].sign <= 0) {
    throw new MathDomainError(`The exponent of ${x} has to grow with ${k}, such as ${x}^${k} or ${x}^(2${k} + 1).`);
  }
  const front = mul(...rest);
  const middle = simplify(neg(subs(base, { [x]: ZERO })));
  haveValues(front, k, a);
  const [, plain, waves] = signsOf(tidy(front, k), k);
  const s = waves.length ? null : sizeOf(plain, k);
  if (!s) throw new MathUnsolvedError("SparkQuill can't tell how fast the numbers in front of the powers grow.");
  const out = new Solutions(x);
  const size = power(fn('abs', base), num(step[0]));
  const steps = [[RATIO, s.huge ? null : treeOf(mul(size, nextOver(plain, k)))]];
  if (s.huge || s.fast.sign) {
    if (s.huge < 0 || (!s.huge && s.fast.sign < 0)) {
      [out.everything, out.ranges] = [true, [[neg(INF), INF, false, false]]];
      steps.push([`This goes to 0, whatever ${x} is. So the series settles everywhere.`, null]);
      return [out, steps, 'The radius of convergence is infinite.', null];
    }
    out.exact = [middle];
    steps.push([`This grows without end, unless ${x} is ${say(middle)}.`, null]);
    return [out, steps, 'The radius of convergence is 0.', null];
  }
  const radius = simplify(power(s.ratio, num(Q1.div(step[0]).neg())));
  const far = `Far out, that goes to ${say(mul(s.ratio, size))}, and it has to be less than 1.`;
  steps.push([`${far} So ${say(fn('abs', base))} has to be less than ${say(radius)}.`, null]);
  const ends = [];
  const belongs = [];
  for (const sign of [-1, 1]) {
    const end = simplify(add(middle, mul(num(sign), radius)));
    const here = mul(front, power(mul(num(sign), radius), up));
    const [fine, , why] = verdict(here, k);
    const because = why.length === 1 || (fine && why[0][0].startsWith('The signs')) ? why[0][0] : why.at(-1)[0];
    const last = `The number ${say(end)} ${fine ? 'is part of the interval' : 'is left out'}.`;
    steps.push([`At ${x} = ${say(end)}, the terms are ${say(tidy(here, k))}. ${because} ${last}`, null]);
    ends.push(end);
    belongs.push(fine);
  }
  out.ranges = [[...ends, ...belongs]];
  return [out, steps, `The radius of convergence is ${say(radius)}.`, null];
}

// --- partial sums -------------------------------------------------------------

const isFloat = (v) => typeof v === 'number';

/** A table of the first sums. */
export function partialSums(e, k, a, count) {
  if (count < 1 || count > MAX_TERMS) throw new MathLimitError(`There can be from 1 to ${MAX_TERMS} terms.`);
  if (letters(e).some((v) => v !== k)) throw new MathDomainError('There is another letter in the terms. Put a number in its place.');
  const terms = Array.from({ length: count }, (_, i) => simplify(subs(e, { [k]: num(a + i) })));
  let total = ZERO;
  const rows = [];
  terms.forEach((t, i) => {
    if (!isFloat(total) && isNum(t)) {
      total = add(total, t);
      if (total.q.d > MAX_BELOW) total = evalf(total);
    } else total = (isFloat(total) ? total : evalf(total)) + evalf(t);
    if (count <= MAX_ROWS || i < 5 || i >= count - 5 || (i + 1) % Math.floor(count / 10) === 0) {
      const term = isNum(t) && t.q.d <= MAX_BELOW ? say(t) : decimal(evalf(t), 8);
      rows.push([String(a + i), term, decimal(isFloat(total) ? total : evalf(total), 8)]);
    }
  });
  return [total, [], '', { head: [k, 'term', 'sum so far'], rows }];
}

// --- what a series adds up to -------------------------------------------------

const totalOf = (qs) => qs.reduce((sum, q) => sum.add(q), Q0);
const upTo = (n) => Array.from({ length: Math.max(0, n) }, (_, i) => i);

/** A polynomial, and `c/(k + h)^j` as [h, j, c]. Null when the bottom has other factors. */
export function apart(above, low) {
  const [whole, top] = polyDiv(above, low);
  const [, factors] = factorPoly(low);
  if (factors.some(([f]) => f.length !== 2)) return null;
  const out = [];
  for (const [f, m] of factors) {
    const h = f[0].div(f[1]);
    let other = low;
    for (let i = 0; i < m; i += 1) [other] = polyDiv(other, [h, Q1]);
    // top/other as powers of (k + h)
    const [up, down] = [top, other].map((p) => [...shifted(p, h.neg()), ...upTo(m).map(() => Q0)]);
    const cs = [];
    for (let i = 0; i < m; i += 1) cs.push(up[i].sub(totalOf(upTo(i).map((j) => cs[j].mul(down[i - j])))).div(down[0]));
    cs.forEach((c, i) => {
      if (c.sign) out.push([h, m - i, c]);
    });
  }
  return [whole, out];
}

/** The polynomial `p(k + by)`. */
function shifted(p, by) {
  let out = [Q0];
  for (const c of [...p].reverse()) {
    out = polyMul(out, [by, Q1]);
    out[0] = out[0].add(c);
  }
  return out;
}

const valueAt = (p, at) => [...p].reverse().reduce((sum, c) => sum.mul(new Q(at)).add(c), Q0);

/** The sum of `p(k)*r^k` from `a` on, for `r` between -1 and 1. */
function polynomialTimesPower(poly, r, a, named = false) {
  if (!isNum(r) && !named) {
    // with a letter first, so that it can be factored
    const q = sym('q');
    const turned = !letters(r).length; // e^(-k) looks better with e than with 1/e
    return subs(factor(together(polynomialTimesPower(poly, turned ? div(ONE, q) : q, a, true))), { q: turned ? div(ONE, r) : r });
  }
  const p = shifted(poly, new Q(a));
  const found = [];
  p.forEach((_, j) => {
    const before = add(...found.map((v, i) => mul(num(choose(j, i)), v)));
    found.push(j ? mul(div(r, sub(ONE, r)), before) : div(ONE, sub(ONE, r)));
  });
  return mul(a ? power(r, num(a)) : ONE, add(...found.map((v, i) => mul(num(p[i]), v))));
}

function wholeOrHalf(h, a) {
  const first = h.add(new Q(a));
  return h.d <= 2n && first.sign > 0 && first.cmp(new Q(MAX_SHIFT)) <= 0;
}

/** The sum of `c/(k + h)^j` from `a` on, added up over all of `poles`. */
function plainPoles(poles, a) {
  if (totalOf(poles.filter(([, j]) => j === 1).map(([, , c]) => c)).sign) return null;
  if (poles.some(([h, j]) => !wholeOrHalf(h, a) || (j > 1 && !ZETA[j]))) return null;
  return add(
    ...poles.map(([h, j, c]) => {
      const first = h.add(new Q(a));
      const half = first.d === 2n;
      const gone = num(totalOf(upTo(Number(first.ceil()) - 1).map((i) => Q1.div(first.sub(new Q(i + 1)).pow(j)))));
      if (j === 1) return mul(num(c.neg()), sub(gone, half ? mul(TWO, fn('ln', TWO)) : ZERO));
      return mul(num(c), sub(mul(num(ZETA[j].mul(new Q(half ? 2 ** j - 1 : 1))), power(PI, num(j))), gone));
    }),
  );
}

/** The square root of the size of `r`, and whether `r` is negative. */
function rootOf(r) {
  const below = splitCoef(r)[0].sign < 0;
  const s = power(below ? neg(r) : r, HALF);
  return [mul(...factorsIn(s).map((f) => (f.kind === 'f' && f.name === 'abs' ? f.args[0] : f))), below];
}

/** The sum of `r^k*c/(k + h)^j` from `a` on. */
function polesTimesPower(poles, r, a) {
  const out = [];
  for (const [h, j, c] of poles) {
    if (!wholeOrHalf(h, a) || (j > 1 && (r.key !== '-1' || h.d === 2n || !ZETA[j]))) return null;
    const first = h.add(new Q(a));
    if (h.d === 2n) {
      // 1/(k + h) is 2/odd, and r^k is a power of the root
      const [s, below] = rootOf(r);
      const allOdd = below ? fn('atan', s) : mul(HALF, fn('ln', div(add(ONE, s), sub(ONE, s))));
      const odd = Number(first.mul(new Q(2)).n);
      const gone = add(...upTo((odd - 1) / 2).map((i) => mul(num(below && i % 2 ? -1 : 1, 2 * i + 1), power(s, num(2 * i + 1)))));
      const turn = below && ((odd - 1) / 2 - a) % 2 ? -1 : 1;
      out.push(mul(num(c.mul(new Q(2 * turn))), power(s, num(2 * a - odd)), sub(allOdd, gone)));
      continue;
    }
    const allOf = j === 1 ? neg(fn('ln', sub(ONE, r))) : mul(num(ZETA[j].mul(new Q(1, 2 ** (j - 1)).sub(Q1))), power(PI, num(j)));
    const gone = add(...upTo(Number(first.n) - 1).map((i) => mul(num(1, (i + 1) ** j), power(r, num(i + 1)))));
    out.push(mul(num(c), power(r, num(h.neg())), sub(allOf, gone)));
  }
  return add(...out);
}

/** The sum of `p(k)*r^k/(step*k + b)!` from `a` on, for a step of 1 or 2. */
function overFactorial(poly, r, [step, b], a) {
  if (step === 1) {
    const start = a + b;
    if (start < 0 || start > MAX_SHIFT) return null;
    const p = shifted(poly, new Q(-b)); // now it's p(n)*r^(n - b)/n!
    const out = [];
    p.forEach((_, j) => {
      // n(n - 1)...(n - j + 1) turns r^n/n! into r^j*e^r
      const c = out.reduce((sum, part, i) => sum.sub(part.mul(new Q(falling(j, i)))), valueAt(p, j));
      out.push(c.div(new Q(factorial(j))));
    });
    const whole = mul(power(E, r), add(...out.map((c, j) => mul(num(c), j ? power(r, num(j)) : ONE))));
    const gone = add(...upTo(start).map((n) => mul(num(valueAt(p, n).div(new Q(factorial(n)))), n ? power(r, num(n)) : ONE)));
    return mul(b ? power(r, num(-b)) : ONE, sub(whole, gone));
  }
  if (step !== 2 || poly.length !== 1) return null;
  const [s, below] = rootOf(r);
  const [odd, first] = [Math.abs(b % 2), 2 * a + b];
  if (first < 0 || first > MAX_SHIFT) return null;
  const allOf = fn(below ? (odd ? 'sin' : 'cos') : odd ? 'sinh' : 'cosh', s);
  const gone = add(
    ...upTo((first - odd) / 2).map((i) => {
      const n = 2 * i + odd;
      return mul(num(below && i % 2 ? -1 : 1, factorial(n)), n ? power(s, num(n)) : ONE);
    }),
  );
  const turn = below && ((b - odd) / 2) % 2 ? -1 : 1;
  return mul(num(poly[0].mul(new Q(turn))), b ? power(s, num(-b)) : ONE, sub(allOf, gone));
}

/** For which letters a geometric series with the ratio `r` settles. */
function where(r) {
  const names = letters(r);
  const [c, rest] = splitCoef(r);
  const isPlain = rest.key === names[0];
  if (names.length === 1 && (isPlain || (rest.kind === '^' && rest.args[0].key === names[0] && isInt(rest.args[1]) && rest.args[1].q.sign > 0))) {
    const m = isPlain ? ONE : rest.args[1];
    return `This is true when abs(${names[0]}) is less than ${say(simplify(power(num(c.abs()), neg(div(ONE, m)))))}.`;
  }
  return `This is true when ${say(r)} is between -1 and 1.`;
}

/** What a series adds up to, when it belongs to one of the families with a known sum: a value, steps and a note. Null when it doesn't. */
export function knownSum(term, k, a) {
  let [r, below] = [ONE, null];
  const [front, rational] = [[], []];
  for (const [b, x] of factorsOf(tidy(term, k), k)) {
    if (has(x, k)) {
      const ab = linear(x, k);
      if (has(b, k) || !ab || !ab[0].isInt) return null;
      r = mul(r, power(b, num(ab[0])));
      front.push(power(b, num(ab[1])));
    } else if (b.kind === 'f' && b.name === 'factorial' && has(b, k)) {
      const ab = linear(b.args[0], k);
      if (below || !ab || x.key !== '-1' || !(ab[0].is(1) || ab[0].is(2)) || !ab[1].isInt) return null;
      below = ab.map((q) => Number(q.n));
    } else (has(b, k) ? rational : front).push(power(b, x));
  }
  const [top, low] = asFraction(together(mul(...rational))).map((p) => polyOf(p, k));
  if (!top || !low) return null;
  if (isNum(r) && !below && (r.q.abs().cmp(Q1) > 0 || (r.key === '1' && top.length >= low.length))) return null;
  const note = !letters(r).length || below ? '' : where(r);
  const parts = apart(top, low);
  if (!parts) return null;
  const [whole, poles] = parts;
  const some = whole.some((c) => c.sign);
  const steps = [];
  let out;
  if (below) {
    out = poles.length ? null : overFactorial(whole, r, below, a);
    steps.push([
      below[0] === 1 ? 'The series of e^x, x^k/k!, is behind this one.' : 'The series of a sine and a cosine, with every other factorial, are behind this one.',
      null,
    ]);
  } else if (r.key === '1') {
    out = plainPoles(poles, a);
    if (poles.length > 1) {
      steps.push(['Take the fraction apart.', treeOf(add(...poles.map(([h, j, c]) => mul(num(c), power(add(sym(k), num(h)), num(-j))))))]);
    }
    const most = Math.max(...poles.map(([, j]) => j));
    if (most === 1 && new Set(poles.map(([h]) => h.d)).size === 1) {
      steps.push(['Each part turns up again some terms later with the other sign, so nearly everything cancels.', null]);
    } else if (most === 1) steps.push(['The even and the odd parts together are the series of ln(2).', null]);
    else if (ZETA[most]) {
      const known = `The sum of ${say(power(sym(k), num(-most)))} from 1 on is known. Euler found it.`;
      steps.push([known, treeOf(mul(num(ZETA[most]), power(PI, num(most))))]);
    }
  } else {
    if (r.key === '-1' && some) return null;
    const first = some ? polynomialTimesPower(whole, r, a) : ZERO;
    const rest = poles.length ? polesTimesPower(poles, r, a) : ZERO;
    out = rest && add(first, rest);
    if (some) {
      const said = 'The derivative of the geometric series brings the powers of the counting letter down in front.';
      steps.push([whole.length > 1 ? said : 'This is a geometric series.', null]);
    }
    if (poles.some(([, j]) => j > 1)) {
      steps.push(['Without the signs, this sum is known. Take every second term away twice, and the signs are there.', null]);
    } else if (poles.length) {
      steps.push([
        poles.every(([h]) => h.isInt)
          ? 'This belongs to the series of a logarithm, x + x^2/2 + x^3/3 + ... = -ln(1 - x).'
          : 'This belongs to the series of the arctangent, x - x^3/3 + x^5/5 - ..., or to its twin without the signs.',
        null,
      ]);
    }
  }
  return out && [upright(simplify(mul(...front, out))), steps, note];
}

// --- functions as polynomials without an end ----------------------------------

/** The Taylor polynomial, with a table of the derivatives. */
export function taylor(e, x, at, order) {
  const value = ca.taylor(e, x, at, order);
  const rows = [];
  let d = e;
  for (let n = 0; n <= order; n += 1) {
    if (n) d = simplify(ca.diff(d, x));
    const here = simplify(subs(d, { [x]: at }));
    rows.push([String(n), say(d), say(here), say(div(here, num(factorial(n))))]);
  }
  const by = say(isZero(at) ? sym(x) : sub(sym(x), at));
  const steps = order
    ? [
        [`Take the derivatives, put in ${x} = ${say(at)}, and divide by ${order > 1 ? '0!, 1!, 2! and so on' : '0! and 1!'}. The table shows them.`, null],
        [`The last column gives the numbers in front of the powers of ${by}.`, treeOf(value)],
      ]
    : [];
  return [value, steps, '', { head: ['n', 'derivative', `at ${say(at)}`, 'divided by n!'], rows }];
}

/** How far a Taylor polynomial is from the function at one place, and how far it can be at most. */
export function taylorError(e, x, at, order, place) {
  if (letters(e).some((v) => v !== x) || letters(at).length || letters(place).length) {
    throw new MathDomainError('Only x can be a letter here.', { hint: 'An example: taylorerror(sin(x), 0, 5, 1).' });
  }
  const p = ca.taylor(e, x, at, order);
  let d = e;
  for (let i = 0; i <= order; i += 1) d = simplify(ca.diff(d, x));
  const [run, a, b] = [compileReal(d), evalf(at), evalf(place)];
  const [real, guess] = [e, p].map((v) => compileReal(v)({ [x]: b }));
  const most = Math.max(...Array.from({ length: LOOKS }, (_, i) => Math.abs(run({ [x]: a + ((b - a) * i) / (LOOKS - 1) }))));
  const n = order + 1;
  const limit = (most * Math.abs(b - a) ** n) / Number(factorial(n));
  const off = Math.abs(real - guess);
  const steps = [
    ['The Taylor polynomial:', treeOf(p)],
    [`At ${x} = ${say(place)}, it gives ${decimal(guess)}. The function gives ${decimal(real)}.`, null],
    [`The next derivative, number ${n}, is at most ${decimal(most, 4)} in size between ${say(at)} and ${say(place)}.`, treeOf(d)],
    [`So the error is at most ${decimal(most, 4)}*${decimal(Math.abs(b - a), 6)}^${n}/${n}!, which is ${decimal(limit, 4)}.`, null],
  ];
  const value = off < 1e-15 * Math.max(1, Math.abs(real)) ? 0 : Number(decimal(off, 4));
  return [value, steps, 'This is how far the polynomial is from the function there.', null];
}

/** The general term of a well-known series, and where it starts. */
function general(u, name, k) {
  const two = mul(TWO, k);
  const odd = add(two, ONE);
  const sign = ['sin', 'cos'].includes(name) ? power(MINUS, k) : ONE;
  if (name === 'exp') return [div(power(u, k), fn('factorial', k)), 0];
  if (name === 'sin' || name === 'sinh') return [mul(sign, div(power(u, odd), fn('factorial', odd))), 0];
  if (name === 'cos' || name === 'cosh') return [mul(sign, div(power(u, two), fn('factorial', two))), 0];
  if (name === 'atan') return [mul(power(MINUS, k), div(power(u, odd), odd)), 0];
  if (name === 'ln') return [neg(div(power(u, k), k)), 1]; // of 1 - u
  if (name === 'once') return [power(u, k), 0]; // 1/(1 - u)
  return [mul(add(k, ONE), power(u, k)), 0]; // 1/(1 - u)^2
}

const SOURCES = {
  exp: 'e^u is the sum of u^k/k!.',
  sin: 'sin(u) is u - u^3/3! + u^5/5! - ...',
  cos: 'cos(u) is 1 - u^2/2! + u^4/4! - ...',
  sinh: 'sinh(u) is u + u^3/3! + u^5/5! + ...',
  cosh: 'cosh(u) is 1 + u^2/2! + u^4/4! + ...',
  atan: 'arctan(u) is u - u^3/3 + u^5/5 - ...',
  ln: 'ln(1 - u) is -u - u^2/2 - u^3/3 - ...',
  once: '1/(1 - u) is 1 + u + u^2 + u^3 + ...',
  twice: '1/(1 - u)^2 is 1 + 2u + 3u^2 + 4u^3 + ..., the derivative of the geometric series.',
};
const HOW_SERIES = 'It knows e^x, sines, cosines, arctangents, logarithms and fractions, such as powerseries(x*e^(-x^2), 0).';
const NO_PATTERN = "SparkQuill can't find the pattern behind this series.";

function isMonomial(e, x) {
  const cs = coefficients(e, x);
  return Boolean(cs) && cs.length > 1 && cs.slice(0, -1).every(isZero);
}

/** c and u with `b = c*(1 - u)`, where u is a number times a power. */
function oneMinus(b, x) {
  const cs = coefficients(b, x);
  if (!cs || cs.length < 2 || isZero(cs[0]) || cs.slice(1, -1).some((c) => !isZero(c))) return null;
  return [cs[0], simplify(neg(mul(div(cs.at(-1), cs[0]), power(sym(x), num(cs.length - 1)))))];
}

/** The general term in the usual order: `(-1)^k*x^(2k + 1)/(2k + 1)!`, with `back` in place of x. */
function termTree(e, x, k, back) {
  let [up, r, front, turn] = [ZERO, Q1, Q1, null];
  const rest = [];
  for (const f of factorsIn(e)) {
    const [b, p] = powerIn(f);
    for (const g of factorsIn(b)) {
      const [h, q] = g.kind === '^' ? [g.args[0], mul(g.args[1], p)] : [g, p];
      const ab = isNum(h) ? linear(q, k) : null;
      if (h.key === x) up = add(up, expand(q));
      else if (ab) {
        r = r.mul(h.q.pow(Number(ab[0].n)));
        front = front.mul(h.q.pow(Number(ab[1].n)));
      } else if (isNum(h) && isInt(q)) front = front.mul(h.q.pow(Number(q.q.n)));
      else rest.push(power(h, q));
    }
  }
  const n = sym(k);
  if (r.sign < 0) {
    turn = treeOf(power(MINUS, front.sign > 0 ? n : add(n, ONE)));
    [r, front] = [r.neg(), front.abs()];
  }
  const powers = [
    [r.n, n],
    [r.d, neg(n)],
  ].filter(([b]) => b !== 1n);
  const plain = mul(num(front), ...rest, ...powers.map(([b, q]) => power(num(b), q)), isZero(up) ? ONE : power(sym(x), up));
  const t = treeOf(subs(plain, { [x]: back }));
  if (!turn) return t;
  const top = t[0] === 'div' ? t[1] : t;
  const isOne = top[0] === 'num' && top[1] === '1';
  const above = isOne ? turn : ['mul', turn, ...(top[0] === 'mul' ? top.slice(1) : [top])];
  return t[0] === 'div' ? ['div', above, t[2]] : above;
}

/** A function as a power series: its general term, for sums without an end that are made from the well-known ones. */
export function powerSeries(e, x, at) {
  if (letters(e).length !== 1 || letters(e)[0] !== x || letters(at).length) {
    throw new MathDomainError('This needs a function of one letter, and a number.', { hint: 'An example: powerseries(sin(x)/x, 0).' });
  }
  const k = x === 'k' ? 'n' : 'k';
  const here = isZero(at) ? e : subs(e, { [x]: add(sym(x), at) });
  const front = [];
  let [found, extra] = [null, ZERO];
  for (const g of factorsIn(here)) {
    const [b, p] = powerIn(g);
    if (!has(g, x) || g.key === x || (b.key === x && isInt(p))) {
      front.push(g);
      continue;
    }
    let hit = null;
    const made = oneMinus(b.kind === 'f' && b.name === 'ln' ? b.args[0] : b, x);
    if (b.key === E.key) {
      const cs = coefficients(p, x);
      if (cs && isMonomial(sub(p, cs[0]), x)) {
        front.push(power(E, cs[0]));
        hit = ['exp', simplify(sub(p, cs[0]))];
      }
    } else if (p.key === '1' && b.kind === 'f' && ['sin', 'cos', 'sinh', 'cosh', 'atan'].includes(b.name) && isMonomial(b.args[0], x)) {
      hit = [b.name, b.args[0]];
    } else if (p.key === '1' && b.kind === 'f' && b.name === 'ln' && made) {
      hit = ['ln', made[1]];
      extra = fn('ln', made[0]);
    } else if ((p.key === '-1' || p.key === '-2') && made) {
      front.push(power(made[0], p));
      hit = [p.key === '-1' ? 'once' : 'twice', made[1]];
    }
    if (!hit || found) throw new MathUnsolvedError(NO_PATTERN, { hint: `${HOW_SERIES} taylor(e^x*sin(x), 0, 5) gives the first powers of any function.` });
    found = hit;
  }
  if (!found) throw new MathUnsolvedError('This is a polynomial already, or it has no series there.', { hint: HOW_SERIES });
  const [name, u] = found;
  if (!isZero(extra) && front.length) throw new MathUnsolvedError(NO_PATTERN, { hint: 'Take the logarithm of the number out of it first.' });
  const [plain, start] = general(u, name, sym(k));
  const outside = mul(...front);
  const term = mul(outside, plain);
  const named = (v) => say(isZero(at) ? v : subs(v, { [x]: sym('h') }));
  const back = sub(sym(x), at);
  const steps = [];
  if (!isZero(at)) steps.push([`Write ${x} as ${say(at)} + h, and use h = ${say(back)}.`, null]);
  steps.push([`The series behind it: ${SOURCES[name]}`, null]);
  if (u.key !== x || !isZero(at)) steps.push([`Put in u = ${named(u)}.`, null]);
  if (outside.key !== '1') steps.push([`Multiply every term by ${named(outside)}.`, null]);
  const shown = [0, 1, 2, 3].map((i) => simplify(subs(term, { [k]: num(start + i) })));
  const trees = [...(isZero(extra) ? [] : [extra]), ...shown.map((t) => (isZero(at) ? t : subs(t, { [x]: back })))].map(treeOf);
  steps.push(['The first terms:', ['add', ...trees]]);
  let note = `This is true for every ${x}.`;
  if (['ln', 'once', 'twice', 'atan'].includes(name)) {
    const cs = coefficients(u, x);
    const radius = simplify(power(fn('abs', cs.at(-1)), num(-1, cs.length - 1)));
    note = `This is true when ${say(fn('abs', back))} is less than ${say(radius)}.`;
  }
  const series = ['call', 'sum', termTree(term, x, k, back), ['sym', k], ['num', String(start)], ['const', 'inf']];
  return [isZero(extra) ? series : ['add', treeOf(extra), series], steps, note, null];
}
