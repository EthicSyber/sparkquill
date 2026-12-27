/**
 * Exact math values: fractions of any size, roots, pi, e, i, letters and
 * functions of them. Mirrors src/sparkquill/mathkit/expr.py; see it for how an
 * expression is tidied as it is made.
 */
import { MathDomainError, MathLimitError, MathSyntaxError } from '../errors.js';
import { Q, absBig, bitLength, gcdBig, sortBy } from './rational.js';
import { FUNCTIONS, parse, toTex, toText } from './syntax.js';

const MAX_BITS = 20000; // of a whole number
const MAX_TERMS = 1500; // of a sum while multiplying out
const MAX_EXPAND = 40; // the largest power that is multiplied out
const TRIAL = 2000n; // primes up to here are pulled out of roots

export class Expr {
  /** `kind` is n number, s letter, c constant, + sum, * product, ^ power or f function. */
  constructor(kind, args, key, name = '') {
    this.kind = kind;
    this.args = args;
    this.key = key;
    this.name = name;
  }

  toString() {
    return toText(treeOf(this));
  }

  get tex() {
    return toTex(treeOf(this));
  }

  /** The fraction of a number. */
  get q() {
    return this.args[0];
  }
}

export function num(value, below = 1) {
  let q = value instanceof Q ? value : new Q(value);
  if (below !== 1) q = q.div(below instanceof Q ? below : new Q(below));
  if (bitLength(q.n) > MAX_BITS || bitLength(q.d) > MAX_BITS) throw new MathLimitError('That number has too many digits.');
  return new Expr('n', [q], q.toString());
}

export const sym = (name) => new Expr('s', [], name, name);
const constant = (name) => new Expr('c', [], `#${name}`, name);

export const ZERO = num(0);
export const ONE = num(1);
export const TWO = num(2);
export const MINUS = num(-1);
export const HALF = num(1, 2);
export const PI = constant('pi');
export const E = constant('e');
export const I = constant('i');
export const INF = constant('inf');

export const isNum = (e) => e.kind === 'n';
export const isInt = (e) => e.kind === 'n' && e.q.isInt;
/** A number that is a whole power small enough to count with. */
const evenInt = (e) => isInt(e) && e.q.n % 2n === 0n;

const product = (args) => new Expr('*', args, `(* ${args.map((a) => a.key).join(' ')})`);
const rawPower = (b, e) => new Expr('^', [b, e], `(^ ${b.key} ${e.key})`);

const HYPERBOLIC = ['sinh', 'cosh', 'tanh', 'asinh', 'atanh'];
const Q1 = new Q(1);
const Q0 = new Q(0);

/** `6*x` as 6 and `x`. */
export function splitCoef(e) {
  if (e.kind === 'n') return [e.q, ONE];
  if (e.kind === '*' && e.args[0].kind === 'n') {
    const rest = e.args.slice(1);
    return [e.args[0].q, rest.length === 1 ? rest[0] : product(rest)];
  }
  return [Q1, e];
}

const sortedKeys = (map) => [...map.keys()].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));

export function add(...terms) {
  let total = Q0;
  const parts = new Map();
  const put = (t) => {
    if (t.kind === '+') {
      t.args.forEach(put);
      return;
    }
    const [c, rest] = splitCoef(t);
    if (rest.key === '1') total = total.add(c);
    else if (parts.has(rest.key)) parts.get(rest.key)[0] = parts.get(rest.key)[0].add(c);
    else parts.set(rest.key, [c, rest]);
  };
  terms.forEach(put);
  const out = [];
  for (const key of sortedKeys(parts)) {
    const [c, rest] = parts.get(key);
    if (c.is(1)) out.push(rest);
    else if (c.sign) out.push(product([num(c), ...(rest.kind === '*' ? rest.args : [rest])]));
  }
  if (total.sign || !out.length) out.unshift(num(total));
  if (out.length === 1) return out[0];
  if (out.length > MAX_TERMS) throw new MathLimitError('That expression has too many terms.');
  return new Expr('+', out, `(+ ${out.map((a) => a.key).join(' ')})`);
}

export function mul(...factors) {
  let coef = Q1;
  const parts = new Map();
  const put = (f) => {
    if (f.kind === '*') f.args.forEach(put);
    else if (f.kind === 'n') coef = coef.mul(f.q);
    else {
      const [base, exp] = f.kind === '^' ? f.args : [f, ONE];
      if (parts.has(base.key)) parts.get(base.key)[1].push(exp);
      else parts.set(base.key, [base, [exp]]);
    }
  };
  factors.forEach(put);
  if (!coef.sign) return ZERO;
  let out = [];
  let again = false;
  for (const key of sortedKeys(parts)) {
    const [base, exps] = parts.get(key);
    let t;
    if (exps.length > 1) t = power(base, add(...exps));
    else if (exps[0].key === '1') t = base;
    else t = base.key === '#i' ? power(base, exps[0]) : rawPower(base, exps[0]);
    if (t.kind === 'n') {
      coef = coef.mul(t.q);
      continue;
    }
    again = again || t.kind === '*' || (t.kind === '^' ? t.args[0] : t).key !== key;
    out.push(t);
  }
  if (again) return mul(num(coef), ...out);
  if (!out.length) return num(coef);
  out = sortBy(out, (a) => a.key);
  if (!coef.is(1)) out.unshift(num(coef));
  return out.length === 1 ? out[0] : product(out);
}

export const neg = (a) => mul(MINUS, a);
export const sub = (a, b) => add(a, neg(b));
export const div = (a, b) => mul(a, power(b, MINUS));

/** The whole part of the r-th root of a BigInt. */
export function intRoot(n, r) {
  if (n < 2n) return n;
  const k = BigInt(r);
  let x = 1n << BigInt(Math.floor(bitLength(n) / r) + 1);
  for (;;) {
    const y = ((k - 1n) * x + n / x ** (k - 1n)) / k;
    if (y >= x) return x;
    x = y;
  }
}

/** `n^(p/d)` for a whole n above 1, as factors: a number and powers of primes between 0 and 1. */
function rootOfInt(n, p, d) {
  const out = [];
  let whole = Q1;
  const put = (prime, count) => {
    const e = new Q(BigInt(count) * p, d);
    const k = e.floor();
    if (absBig(k) * BigInt(bitLength(prime)) > MAX_BITS) throw new MathLimitError('That number has too many digits.');
    whole = whole.mul(new Q(prime).pow(k));
    const left = e.sub(new Q(k));
    if (left.sign) out.push(rawPower(num(prime), num(left)));
  };
  for (let f = 2n; f <= TRIAL && f * f <= n; f += f === 2n ? 1n : 2n) {
    let k = 0;
    while (n % f === 0n) {
      n /= f;
      k += 1;
    }
    if (k) put(f, k);
  }
  if (n > 1n) {
    let k = 1;
    for (const r of [2, 3, 5, 7]) {
      let root = intRoot(n, r);
      while (root ** BigInt(r) === n) {
        n = root;
        k *= r;
        root = intRoot(n, r);
      }
    }
    put(n, k);
  }
  return [num(whole), ...out];
}

/** Surely above zero, whatever the letters are. */
export function isPositive(e) {
  if (e.kind === 'n') return e.q.sign > 0;
  if (e.key === '#pi' || e.key === '#e' || e.key === '#inf') return true;
  if (e.kind === '^') return isPositive(e.args[0]);
  if (e.kind === '*') return e.args.every(isPositive);
  return e.kind === 'f' && (e.name === 'exp' || e.name === 'cosh');
}

function numberPower(b, e) {
  const q = e.q;
  const v = b.q;
  if (!v.sign) {
    if (q.sign < 0) throw new MathDomainError("You can't divide by zero.");
    return ZERO;
  }
  if (v.is(1)) return ONE;
  if (q.isInt) {
    const size = Math.max(bitLength(v.n), bitLength(v.d));
    if (absBig(q.n) * BigInt(size) > 2 * MAX_BITS && !v.is(-1)) throw new MathLimitError('That number has too many digits.');
    return num(v.is(-1) ? (q.n % 2n ? -1 : 1) : v.pow(q.n));
  }
  if (v.sign < 0) {
    if (q.d === 2n) return mul(power(I, num(q.n)), power(num(v.neg()), e));
    if (q.d % 2n) return mul(num(q.n % 2n ? -1 : 1), power(num(v.neg()), e));
    return rawPower(b, e);
  }
  const parts = [];
  if (v.n > 1n) parts.push(...rootOfInt(v.n, q.n, q.d));
  if (v.d > 1n) parts.push(...rootOfInt(v.d, -q.n, q.d));
  if (parts.length === 1 || (parts.length === 2 && parts[0].key === '1')) return parts.at(-1);
  return mul(...parts);
}

export function power(b, e) {
  if (e.kind === 'n') {
    const { q } = e;
    if (!q.sign) {
      if (b.key === '0') throw new MathDomainError('0 to the power 0 is not defined.');
      return ONE;
    }
    if (q.is(1)) return b;
    const whole = q.isInt;
    if (b.kind === 'n') return numberPower(b, e);
    if (b.key === '#i' && whole) return [ONE, I, MINUS, neg(I)][Number(((q.n % 4n) + 4n) % 4n)];
    if (b.kind === '^') {
      const [base, inner] = b.args;
      if (whole || isPositive(base)) return power(base, mul(inner, e));
      if (evenInt(inner) && !has(base, '#i')) return power(fn('abs', base), mul(inner, e));
    }
    if (b.kind === '*') {
      if (whole) return mul(...b.args.map((f) => power(f, e)));
      const out = [];
      const rest = [];
      for (const f of b.args) {
        if (f.kind === 'n' && f.q.sign < 0 && !f.q.is(-1)) {
          out.push(power(num(f.q.neg()), e));
          rest.push(MINUS);
        } else if (isPositive(f) || (f.kind === '^' && evenInt(f.args[1]))) out.push(power(f, e));
        else rest.push(f);
      }
      if (out.length) return rest.length ? mul(...out, power(mul(...rest), e)) : mul(...out);
    }
    if (b.kind === 'f' && b.name === 'abs' && whole && q.n % 2n === 0n && !has(b, '#i')) return power(b.args[0], e);
    if (b.kind === '+' && !whole) {
      const c = content(b);
      if (!c.is(1)) {
        const pulled = power(num(c), e);
        if (pulled.kind === 'n') return mul(pulled, power(add(...b.args.map((t) => mul(num(Q1.div(c)), t))), e));
      }
    }
  } else if (b.key === '#e') {
    if (e.kind === 'f' && e.name === 'ln') return e.args[0];
    if (e.kind === '*') {
      const turn = turnOf(mul(e, neg(I))); // e^(i*pi) is -1
      const [across, up] = turn ? [sinOf(turn.add(new Q(1, 2))), sinOf(turn)] : [];
      if (across && up) return add(across, mul(I, up));
      const logs = e.args.filter((f) => f.kind === 'f' && f.name === 'ln');
      if (logs.length === 1) return power(logs[0].args[0], mul(...e.args.filter((f) => f !== logs[0])));
    }
    if (e.kind === '+') {
      // e^(2 - ln(3)) is e^2/3
      const isLog = (f) => f.kind === 'f' && f.name === 'ln';
      const logs = e.args.filter((t) => isLog(t) || (t.kind === '*' && t.args.filter(isLog).length === 1));
      if (logs.length) return mul(power(E, add(...e.args.filter((t) => !logs.includes(t)))), ...logs.map((t) => power(E, t)));
    }
  } else if (b.key === '1') return ONE;
  else if (b.kind === '^' && isPositive(b.args[0])) return power(b.args[0], mul(b.args[1], e));
  return rawPower(b, e);
}

/** The largest positive number that divides every term of a sum evenly. */
export function content(e) {
  let top = 0n;
  let below = 1n;
  for (const t of e.kind === '+' ? e.args : [e]) {
    const c = splitCoef(t)[0];
    top = gcdBig(top, c.n);
    below = (below * c.d) / gcdBig(below, c.d);
  }
  return top ? new Q(top, below) : Q1;
}

// --- functions --------------------------------------------------------------

const root = (n) => power(num(n), HALF);
// in twelfths of pi
const [ROOT_2, ROOT_6] = [2, 6].map((k) => mul(num(1, 4), root(k)));
const SIN = new Map([
  [0, ZERO],
  [1, add(ROOT_6, neg(ROOT_2))],
  [2, HALF],
  [3, mul(HALF, root(2))],
  [4, mul(HALF, root(3))],
  [5, add(ROOT_6, ROOT_2)],
  [6, ONE],
]);
const TAN = new Map([
  [0, ZERO],
  [1, add(TWO, neg(root(3)))],
  [2, power(num(3), num(-1, 2))],
  [3, ONE],
  [4, root(3)],
  [5, add(TWO, root(3))],
]);

/** `a/pi` when it is a plain number. */
function turnOf(a) {
  if (a.key === '0') return Q0;
  const [c, rest] = splitCoef(a);
  return rest.key === '#pi' ? c : null;
}

function sinOf(turn) {
  const n = turn.mul(new Q(12)).mod(new Q(24));
  if (!n.isInt) return null;
  let k = Number(n.n);
  const minus = k >= 12;
  if (minus) k -= 12;
  const v = SIN.get(Math.min(k, 12 - k));
  return v ? (minus ? flip(v) : v) : null;
}

/** Whether to write `-a` instead: the first term has a minus. */
function negative(e) {
  let lead = e.kind === '+' ? e.args[0] : e;
  if (e.kind === '+' && lead.kind === 'n') [, lead] = e.args;
  return splitCoef(lead)[0].sign < 0;
}

/** `-e`, with the minus inside a sum. */
const flip = (e) => (e.kind === '+' ? add(...e.args.map(neg)) : neg(e));

const func = (name, ...args) => new Expr('f', args, `(${name} ${args.map((a) => a.key).join(' ')})`, name);
export const roundHalf = (x) => Math.floor(x + 0.5);

/** The table entry for a value or its opposite: [key, sign], or null. */
/** The angle in twelfths of pi that has this value. */
function lookUp(table, value) {
  if (letters(value).length) return null;
  const a = expand(value);
  for (const [k, v] of table) {
    if (v.key === a.key) return k;
    if (flip(v).key === a.key) return -k;
  }
  return null;
}

function logarithm(a, base) {
  if (base.key === '#e') return fn('ln', a);
  if (base.kind === 'n' && (base.q.sign <= 0 || base.q.is(1))) throw new MathDomainError('The base of a logarithm must be above zero and not 1.');
  if (a.key === '1') return ZERO;
  if (a.key === base.key) return ONE;
  if (a.kind === 'n') {
    if (a.q.sign <= 0) throw new MathDomainError(`The logarithm of ${a} is not defined: it needs a number above zero.`);
    if (base.kind === 'n') {
      const k = Math.log(a.q.toNumber()) / Math.log(base.q.toNumber());
      for (let below = 1; below <= 6; below += 1) {
        const top = roundHalf(k * below);
        if (Math.abs(k * below - top) < 1e-9 && Math.abs(top) < 5000 && a.q.pow(below).eq(base.q.pow(top))) return num(top, below);
      }
    }
  }
  if (a.kind === '^' && a.args[0].key === base.key) return a.args[1];
  return func('log', a, base);
}

function absolute(a) {
  if (has(a, '#i')) {
    const [re, im] = partsOf(a);
    return power(add(mul(re, re), mul(im, im)), HALF);
  }
  if (a.kind === 'n') return num(a.q.abs());
  if (isPositive(a)) return a;
  if (!letters(a).length && !has(a, '#inf')) return evalf(a) >= 0 ? a : neg(a);
  if (a.kind === 'f' && a.name === 'abs') return a;
  if (a.kind === '*') return mul(...a.args.map((f) => (!isPositive(f) && f.kind !== 'n' && f.kind !== '^' ? func('abs', f) : fn('abs', f))));
  if (a.kind === '^' && isInt(a.args[1])) return evenInt(a.args[1]) ? a : power(fn('abs', a.args[0]), a.args[1]);
  return func('abs', negative(a) ? flip(a) : a);
}

function rounding(name, args) {
  const [a, by] = args;
  let places = 0;
  if (name === 'round' && by) {
    if (!isInt(by) || by.q.abs().cmp(new Q(100)) > 0) throw new MathDomainError('The number of decimals must be a whole number up to 100.');
    places = by.q.n;
  }
  if (letters(a).length) return func(name, ...args);
  const v = a.kind === 'n' ? a.q : Q.from(evalf(a));
  if (name === 'sign') return num(v.sign);
  if (name === 'floor') return num(v.floor());
  if (name === 'ceil') return num(v.ceil());
  const scale = new Q(10).pow(places);
  const s = v.mul(scale);
  const half = new Q(1, 2);
  return num(new Q(s.sign >= 0 ? s.add(half).floor() : s.sub(half).ceil()).div(scale)); // halves go away from zero
}

function circular(name, a) {
  const turn = turnOf(a);
  if (turn) {
    if (name === 'tan') {
      const n = turn.mul(new Q(12)).mod(new Q(12));
      if (n.is(6)) throw new MathDomainError(`tan(${toText(treeOf(a))}) is not defined.`);
      const k = Number(n.n);
      const v = n.isInt ? TAN.get(Math.min(k, 12 - k)) : null;
      if (v) return k > 6 ? flip(v) : v;
    } else {
      const v = sinOf(name === 'sin' ? turn : turn.add(new Q(1, 2)));
      if (v) return v;
    }
  }
  if (negative(a)) return name === 'cos' ? func(name, flip(a)) : neg(func(name, flip(a)));
  return func(name, a);
}

function inverseCircular(name, a) {
  if (name === 'atan') {
    if (a.kind !== 'n' && splitCoef(a)[1].key === '#inf') return mul(num(splitCoef(a)[0].sign, 2), PI);
    const k = lookUp(TAN, a);
    if (k !== null) return mul(num(k, 12), PI);
  } else {
    if (a.kind === 'n' && a.q.abs().cmp(Q1) > 0) throw new MathDomainError(`${name}(${a}) is not a real number: the value must be from -1 to 1.`);
    const k = lookUp(SIN, a);
    if (k !== null) return mul(name === 'asin' ? num(k, 12) : num(6 - k, 12), PI);
  }
  return negative(a) && name !== 'acos' ? neg(func(name, flip(a))) : func(name, a);
}

export function fn(name, ...args) {
  const [a, b] = args;
  switch (name) {
    case 'sqrt':
      return power(a, HALF);
    case 'cbrt':
      return power(a, num(1, 3));
    case 'root':
      if (b.key === '0') throw new MathDomainError('There is no 0th root.');
      return power(a, power(b, MINUS));
    case 'exp':
      return power(E, a);
    case 'cot':
      return div(fn('cos', a), fn('sin', a));
    case 'sec':
      return power(fn('cos', a), MINUS);
    case 'csc':
      return power(fn('sin', a), MINUS);
    case 'sin':
    case 'cos':
    case 'tan':
      return circular(name, a);
    case 'asin':
    case 'acos':
    case 'atan':
      return inverseCircular(name, a);
    case 'ln':
      if (a.kind === 'n') {
        if (a.q.sign <= 0) throw new MathDomainError(`The logarithm of ${a} is not defined: it needs a number above zero.`);
        if (a.q.is(1)) return ZERO;
      }
      if (a.key === '#e') return ONE;
      if (a.kind === '^' && a.args[0].key === '#e') return a.args[1];
      if (a.kind === '^' && isPositive(a.args[0]) && a.args[1].kind === 'n') return mul(a.args[1], fn('ln', a.args[0]));
      return func(name, a);
    case 'log':
      return logarithm(a, b || num(10));
    case 'abs':
      return absolute(a);
    case 'floor':
    case 'ceil':
    case 'round':
    case 'sign':
      return rounding(name, args);
    case 'factorial': {
      if (a.kind !== 'n') return func(name, a);
      if (!isInt(a) || a.q.sign < 0) throw new MathDomainError('Only whole numbers from 0 up have a factorial.');
      if (a.q.n > 1500n) throw new MathLimitError('That number has too many digits.');
      let out = 1n;
      for (let k = 2n; k <= a.q.n; k += 1n) out *= k;
      return num(out);
    }
    default:
      if (a.key === '0' && ['sinh', 'tanh', 'asinh', 'atanh'].includes(name)) return ZERO;
      if (a.key === '0' && name === 'cosh') return ONE;
      if (HYPERBOLIC.includes(name) && negative(a)) return name === 'cosh' ? func(name, flip(a)) : neg(func(name, flip(a)));
      if (FUNCTIONS.includes(name)) return func(name, ...args);
      throw new MathSyntaxError(`There is no function called "${name}".`);
  }
}

// --- looking inside ---------------------------------------------------------

export function* walk(e) {
  yield e;
  if (e.kind !== 'n') for (const a of e.args) yield* walk(a);
}

export function letters(e) {
  const out = new Set();
  for (const x of walk(e)) if (x.kind === 's') out.add(x.name);
  return [...out].sort();
}

export function has(e, key) {
  if (e.key === key) return true;
  return e.kind !== 'n' && e.args.some((a) => has(a, key));
}

export function rebuild(e, args) {
  if (e.kind === '+') return add(...args);
  if (e.kind === '*') return mul(...args);
  return e.kind === '^' ? power(...args) : fn(e.name, ...args);
}

/** `e` with every part whose key is in `changes` (key to expression) replaced. */
export function subs(e, changes) {
  if (Object.hasOwn(changes, e.key)) return changes[e.key];
  if (e.kind === 'n' || e.kind === 's' || e.kind === 'c') return e;
  const args = e.args.map((a) => subs(a, changes));
  return args.every((a, i) => a === e.args[i]) ? e : rebuild(e, args);
}

export const termsOf = (e) => (e.kind === '+' ? e.args : [e]);
const factorsOf = (e) => (e.kind === '*' ? e.args : [e]);

/** The real and the imaginary part, with every letter taken as real. */
export function partsOf(e) {
  e = expand(e);
  const re = [];
  const im = [];
  for (const t of termsOf(e)) {
    if (!has(t, '#i')) {
      re.push(t);
      continue;
    }
    const rest = mul(...factorsOf(t).filter((f) => f.key !== '#i'));
    if (!has(rest, '#i')) {
      im.push(rest);
      continue;
    }
    const flat = expand(noIBelow(t));
    if (flat.key === t.key) throw new MathDomainError("The real and imaginary parts of that can't be separated.");
    const [a, b] = partsOf(flat);
    re.push(a);
    im.push(b);
  }
  return [add(...re), add(...im)];
}

/** A term with `i` in a denominator, made real there with the conjugate. */
function noIBelow(t) {
  return mul(
    ...factorsOf(t).map((f) => {
      if (f.kind !== '^' || f.args[1].key !== '-1' || !has(f.args[0], '#i')) return f;
      const [re, im] = partsOf(f.args[0]);
      return mul(sub(re, mul(im, I)), power(expand(add(mul(re, re), mul(im, im))), MINUS));
    }),
  );
}

// --- multiplying out --------------------------------------------------------

function times(a, b) {
  const ta = termsOf(a);
  const tb = termsOf(b);
  if (ta.length * tb.length > MAX_TERMS) throw new MathLimitError('That expression has too many terms to multiply out.');
  return add(...ta.flatMap((x) => tb.map((y) => mul(x, y))));
}

/** Every product of sums multiplied out. */
export function expand(e) {
  if (e.kind === 'n' || e.kind === 's' || e.kind === 'c') return e;
  if (e.kind === '+') return add(...e.args.map(expand));
  if (e.kind === '*') return e.args.reduce((out, f) => times(out, expand(f)), ONE);
  if (e.kind === 'f') return fn(e.name, ...e.args.map(expand));
  const base = expand(e.args[0]);
  const exp = expand(e.args[1]);
  if (base.kind === '+' && isInt(exp) && absBig(exp.q.n) > 1n && absBig(exp.q.n) <= MAX_EXPAND) {
    let n = Number(absBig(exp.q.n));
    let out = ONE;
    let square = base;
    while (n) {
      if (n % 2) out = times(out, square);
      n = Math.floor(n / 2);
      if (n) square = times(square, square);
    }
    return exp.q.sign < 0 ? power(out, MINUS) : out;
  }
  const out = power(base, exp);
  const more = (f) => f.kind === '+' || (f.kind === '^' && f.args[0].kind === '+' && isInt(f.args[1]) && f.args[1].q.sign > 0);
  return out.kind === '*' && out.key !== e.key && out.args.some(more) ? expand(out) : out;
}

// --- decimals ---------------------------------------------------------------

/** The real value as a decimal, with the letters of `env`. Throws a MathDomainError where there is none. */
export const evalf = (e, env = {}) => compileReal(e)(env);

/** A quick function for the real value of `e`, for graphs and numeric methods. */
export function compileReal(e) {
  const { kind, name } = e;
  if (kind === 'n') {
    const v = e.q.toNumber();
    return () => v;
  }
  if (kind === 'c') {
    if (name === 'i') throw new MathDomainError('That is not a real number.');
    const v = { pi: Math.PI, e: Math.E, inf: Infinity }[name];
    return () => v;
  }
  if (kind === 's') {
    return (env) => {
      if (!Object.hasOwn(env, name)) throw new MathDomainError(`The value of ${name} is not known.`);
      return env[name];
    };
  }
  const fs = e.args.map(compileReal);
  if (kind === '+') {
    return (env) => {
      let out = 0;
      for (const f of fs) out += f(env);
      return out;
    };
  }
  if (kind === '*') {
    return (env) => {
      let out = 1;
      for (const f of fs) out *= f(env);
      return out;
    };
  }
  const [fa, fb] = fs;
  if (kind === '^') {
    const q = e.args[1].kind === 'n' ? e.args[1].q : null;
    return (env) => {
      const b = fa(env);
      const x = fb(env);
      if (b === 0 && x < 0) throw new MathDomainError("You can't divide by zero.");
      if (b < 0 && x !== Math.floor(x)) {
        if (!q || q.d % 2n === 0n) throw new MathDomainError('An even root of a negative number is not real.');
        const v = (-b) ** x;
        return q.n % 2n ? -v : v;
      }
      return b ** x;
    };
  }
  if (name === 'log') return (env) => real('ln', fa(env)) / real('ln', fb(env));
  if (name === 'round' && fb) {
    return (env) => {
      const s = 10 ** fb(env);
      const v = fa(env) * s;
      return (v >= 0 ? Math.floor(v + 0.5) : Math.ceil(v - 0.5)) / s;
    };
  }
  return (env) => real(name, fa(env));
}

function real(name, x) {
  if (Number.isNaN(x)) throw new MathDomainError('That is not a number.');
  switch (name) {
    case 'ln':
      if (x <= 0) throw new MathDomainError("The logarithm of a number that isn't above zero is not defined.");
      return Math.log(x);
    case 'asin':
    case 'acos':
      if (Math.abs(x) > 1) throw new MathDomainError(`${name} needs a value from -1 to 1.`);
      return Math[name](x);
    case 'sin':
    case 'cos':
    case 'tan':
      if (!Number.isFinite(x)) throw new MathDomainError('That is not a number.');
      return Math[name](x);
    case 'sinh':
    case 'cosh':
      if (Math.abs(x) > 700) return x > 0 || name === 'cosh' ? Infinity : -Infinity;
      return Math[name](x);
    case 'round':
      return x >= 0 ? Math.floor(x + 0.5) : Math.ceil(x - 0.5);
    case 'acosh':
      if (x < 1) throw new MathDomainError('acosh needs a value of 1 or more.');
      return Math.acosh(x);
    case 'atanh':
      if (Math.abs(x) >= 1) throw new MathDomainError('atanh needs a value between -1 and 1.');
      return Math.atanh(x);
    case 'factorial': {
      if (x < 0 || x !== Math.floor(x) || x > 170) throw new MathDomainError('Only whole numbers from 0 to 170 have a factorial as a decimal.');
      let out = 1n;
      for (let k = 2n; k <= BigInt(x); k += 1n) out *= k;
      return Number(out);
    }
    default:
      return Math[name](x); // abs, sign, floor, ceil, atan, tanh and asinh
  }
}

// complex numbers as [real, imaginary]
const cmul = (a, b) => [a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0]];
const cexp = (a) => [Math.exp(a[0]) * Math.cos(a[1]), Math.exp(a[0]) * Math.sin(a[1])];
const clog = (a) => [Math.log(Math.hypot(...a)), Math.atan2(a[1], a[0])];
export const cdiv = (a, b) => {
  const d = b[0] * b[0] + b[1] * b[1];
  return [(a[0] * b[0] + a[1] * b[1]) / d, (a[1] * b[0] - a[0] * b[1]) / d];
};

/** The value as a complex number, for expressions with `i`. */
export function evalComplex(e, env) {
  if (e.key === '#i') return [0, 1];
  if (e.kind === 'n' || e.kind === 'c' || e.kind === 's') return [evalf(e, env), 0];
  const vs = e.args.map((a) => evalComplex(a, env));
  if (e.kind === '+') return vs.reduce((a, b) => [a[0] + b[0], a[1] + b[1]], [0, 0]);
  if (e.kind === '*') return vs.reduce(cmul, [1, 0]);
  const [a, x] = vs;
  const zero = a[0] === 0 && a[1] === 0;
  if (e.kind === '^') {
    if (zero) {
      if (x[0] <= 0) throw new MathDomainError("You can't divide by zero.");
      return [0, 0];
    }
    if (x[1] === 0 && Number.isInteger(x[0]) && Math.abs(x[0]) <= 64) {
      let out = [1, 0];
      for (let k = 0; k < Math.abs(x[0]); k += 1) out = cmul(out, a);
      return x[0] < 0 ? cdiv([1, 0], out) : out;
    }
    return cexp(cmul(x, clog(a)));
  }
  if (e.name === 'ln' && !zero) return clog(a);
  if (e.name === 'sin' || e.name === 'cos') {
    const p = cexp(cmul([0, 1], a));
    const m = cexp(cmul([0, -1], a));
    return e.name === 'sin' ? cdiv([p[0] - m[0], p[1] - m[1]], [0, 2]) : [(p[0] + m[0]) / 2, (p[1] + m[1]) / 2];
  }
  if (e.name === 'abs') return [Math.hypot(...a), 0];
  if (a[1] === 0) return [real(e.name, a[0]), 0];
  throw new MathDomainError(`${e.name} is only worked out for real numbers here.`);
}

/** A decimal with at most `digits` figures, without zeros at the end: `0.3333333333`, `1.5e-7`. */
export function decimal(x, digits = 10) {
  if (Number.isNaN(x)) return 'undefined';
  if (!Number.isFinite(x)) return x > 0 ? 'inf' : '-inf';
  if (x === 0) return '0';
  const [head, tail] = Math.abs(x)
    .toExponential(digits - 1)
    .split('e');
  const exp = Number(tail);
  const sign = x < 0 ? '-' : '';
  const figures = head.replace('.', '').replace(/0+$/, '');
  if (exp < -6 || exp >= 15) return `${sign}${figures[0]}${figures.length > 1 ? `.${figures.slice(1)}` : ''}e${exp}`;
  if (exp < 0) return `${sign}0.${'0'.repeat(-exp - 1)}${figures}`;
  if (figures.length <= exp + 1) return sign + figures.padEnd(exp + 1, '0');
  return `${sign}${figures.slice(0, exp + 1)}.${figures.slice(exp + 1)}`;
}

// --- the same value ---------------------------------------------------------

const SAMPLES = [0.7310585786, 1.6487212707, -0.5772156649, 2.5029078751, -1.3247179572, 3.3598856662, 0.2614972128, -2.685452001];

/** Functions that change their rule somewhere, or don't take every number. */
const BENDS = new Set(['abs', 'sign', 'floor', 'ceil', 'round', 'ln']);

/** Where a corner lies or a root begins, for parts with one letter: `|x - 7|` gives ['x', 7]. */
function bendsOf(...parts) {
  const out = [];
  let seen = false;
  for (const e of parts.flatMap((p) => [...walk(p)])) {
    if (!(e.kind === 'f' && BENDS.has(e.name)) && !(e.kind === '^' && e.args[1].kind === 'n' && !e.args[1].q.isInt)) continue;
    seen = true;
    const [name, ...others] = letters(e.args[0]);
    if (!name || others.length) continue;
    let values;
    try {
      values = [0, 1, 3].map((v) => evalf(e.args[0], { [name]: v }));
    } catch (err) {
      if (err instanceof MathDomainError || err instanceof MathLimitError) continue;
      throw err;
    }
    const [p, q, s] = values;
    const place = -p / (q - p);
    if (q === p || !(Math.abs(p + 3 * (q - p) - s) <= 1e-9 * (Math.abs(p) + Math.abs(q)))) continue;
    if (!out.some((o) => o[0] === name && o[1] === place)) out.push([name, place]);
  }
  return seen ? [...out.slice(0, 12), ['', 0]] : [];
}

/** The points at which two expressions are compared: eight fixed ones, then both sides of every corner, and far outside. */
function* samplePoints(names, bends) {
  const fixed = (n, k) => SAMPLES[(n + 3 * k) % SAMPLES.length];
  for (let n = 0; n < (names.length ? SAMPLES.length : 1); n += 1) yield Object.fromEntries(names.map((name, k) => [name, fixed(n, k)]));
  if (!names.length) return;
  for (const [n, [letter, place]] of bends.entries()) {
    for (const step of letter ? [0.3719, -0.3719, 2.9173, -2.9173] : [41.3127, -41.3127, 977.3581, -977.3581]) {
      yield Object.fromEntries(names.map((name, k) => [name, letter ? (name === letter ? place + step : fixed(n, k)) : step * (k + 1)]));
    }
  }
}

/** How much rounding can leave over when large terms cancel, as in 1000000/3 - 999999/3 - 1/3. */
function noise(a, b, env, imaginary) {
  const size = (t) => (imaginary ? Math.hypot(...evalComplex(t, env)) : Math.abs(evalf(t, env)));
  return 1e-13 * Math.max(...[...termsOf(a), ...termsOf(b)].map(size));
}

/** Whether two expressions are equal for every value of their letters; see the Python module. */
export function sameValue(a, b) {
  if (a.key === b.key) return true;
  try {
    const d = expand(sub(a, b));
    if (d.kind === 'n') return !d.q.sign;
  } catch (err) {
    if (!(err instanceof MathLimitError)) throw err;
  }
  if (has(a, '#inf') || has(b, '#inf')) return false;
  const names = [...new Set([...letters(a), ...letters(b)])].sort();
  const imaginary = has(a, '#i') || has(b, '#i');
  let good = 0;
  for (const env of samplePoints(names, imaginary ? [] : bendsOf(a, b))) {
    let x;
    let y;
    let gap;
    try {
      if (imaginary) {
        const p = evalComplex(a, env);
        const q = evalComplex(b, env);
        [x, y, gap] = [Math.hypot(...p), Math.hypot(...q), Math.hypot(p[0] - q[0], p[1] - q[1])];
      } else {
        [x, y] = [evalf(a, env), evalf(b, env)];
        gap = Math.abs(x - y);
      }
    } catch (err) {
      if (err instanceof MathDomainError || err instanceof MathLimitError) continue;
      throw err;
    }
    const size = Math.max(Math.abs(x), Math.abs(y));
    if (!Number.isFinite(size)) continue;
    if (gap > 1e-10 * Math.max(size, 1e-3) && gap > noise(a, b, env, imaginary)) return false;
    good += 1;
  }
  return good >= (names.length ? 3 : 1);
}

export const isZero = (e) => e.key === '0' || (e.kind !== 'n' && sameValue(e, ZERO));

// --- trees and values -------------------------------------------------------

const CONST = { pi: PI, e: E, i: I, inf: INF };

/** The value of a tree from `parse`. */
export function fromTree(t) {
  const [kind, a, b, c] = t;
  switch (kind) {
    case 'value': // already worked out
      return a;
    case 'num':
      return num(Q.parse(a));
    case 'mixed':
      return num(new Q(BigInt(a)).add(new Q(BigInt(b), BigInt(c))));
    case 'sym':
      return sym(a);
    case 'const':
      return CONST[a];
    case 'add':
      return add(...t.slice(1).map(fromTree));
    case 'neg':
      return neg(fromTree(a));
    case 'mul':
      return mul(...t.slice(1).map(fromTree));
    case 'div':
      return div(fromTree(a), fromTree(b));
    case 'pow':
      return power(fromTree(a), fromTree(b));
    case 'pct':
      return mul(num(1, 100), fromTree(a));
    case 'deg':
      return mul(num(1, 180), PI, fromTree(a));
    case 'call':
      if (FUNCTIONS.includes(a)) return fn(a, ...t.slice(2).map(fromTree));
      if (a === 'mod') {
        const [x, y] = t.slice(2).map(fromTree);
        if (x.kind !== 'n' || y.kind !== 'n') throw new MathSyntaxError('mod works on numbers only.');
        if (!y.q.sign) throw new MathDomainError("You can't divide by zero.");
        return num(x.q.mod(y.q));
      }
      break;
    default:
  }
  const what = { rel: 'An equation', group: 'A list', seq: 'A list', word: 'A word', pm: '±' }[kind] || 'That';
  throw new MathSyntaxError(`${what} can't be used as a number here.`);
}

/** The value of what someone typed: `expr("2x + 3x")` is `5x`. */
export const expr = (text) => fromTree(parse(text));

function degree(e) {
  if (e.kind === 's') return Q1;
  if (e.kind === '^' && isNum(e.args[1]) && letters(e.args[0]).length) return e.args[0].kind === 's' ? e.args[1].q : HALF.q;
  if (e.kind === '*') return e.args.reduce((n, a) => n.add(degree(a)), Q0);
  if ((e.kind === 'f' || e.kind === '^' || e.kind === '+') && letters(e).length) return HALF.q;
  return has(e, '#i') ? MINUS.q : Q0;
}

/** Puts `a^2`, `a*b` and `b^2` in that order. */
function order(t) {
  let out = '';
  for (const f of factorsOf(splitCoef(t)[1])) {
    if (f.kind === '^' && f.args[0].kind === 's' && isInt(f.args[1]) && f.args[1].q.sign > 0 && f.args[1].q.n <= 30n) {
      out += `${f.args[0].name} `.repeat(Number(f.args[1].q.n));
    } else out += `${f.kind === 's' ? f.name : f.key} `;
  }
  return out;
}

const numNode = (n) => ['num', String(n)];

function numTree(q) {
  const top = numNode(absBig(q.n));
  const t = q.isInt ? top : ['div', top, numNode(q.d)];
  return q.sign < 0 ? ['neg', t] : t;
}

/** `b^q` for q above zero, with roots written as roots. */
function powTree(b, q) {
  const base = treeOf(b);
  if (q.is(1)) return base;
  if (q.isInt) return ['pow', base, numNode(q.n)];
  if (b.kind === '+' && q.n > 1n) return ['pow', base, numTree(q)];
  let inner = base;
  if (q.n !== 1n) inner = b.kind === 'n' ? treeOf(power(b, num(q.n))) : ['pow', base, numNode(q.n)];
  if (q.d === 2n) return ['call', 'sqrt', inner];
  if (q.d === 3n) return ['call', 'cbrt', inner];
  return ['pow', base, numTree(q)];
}

/** The terms of a sum in the order people write them, or `[e]`. */
export function writtenTerms(e) {
  if (e.kind !== '+') return [e];
  const plain = !letters(e).length;
  return sortBy(e.args, (t) => [!(plain && t.kind === 'n'), degree(t).neg(), order(t)]);
}

function sumTree(e) {
  const plain = !letters(e).length;
  const out = writtenTerms(e).map(treeOf);
  const real = !has(e, '#i');
  const isNeg = (t) => t[0] === 'neg';
  if (isNeg(out[0]) && plain && real) {
    const first = out.findIndex((t) => !isNeg(t));
    if (first > 0) out.unshift(...out.splice(first, 1));
  }
  if (out.length === 2 && isNeg(out[0]) && !isNeg(out[1]) && real) out.reverse(); // 3 - x rather than -x + 3
  return ['add', ...out];
}

function productTree(e) {
  const [coef, rest] = splitCoef(e);
  const above = [];
  const below = [];
  const roots = new Map();
  for (const f of factorsOf(rest)) {
    const [base, exp] = f.kind === '^' ? f.args : [f, ONE];
    const put = (list, k) => list.push([base.kind !== 'c' && base.kind !== 'n', base.kind !== 's', base.key.length, base.key, powTree(base, k)]);
    const [c] = splitCoef(exp);
    const under = exp.kind !== '+' && c.sign < 0;
    const pile = under ? below : above;
    const q = isNum(exp) ? c.abs() : null;
    if (q && base.kind === 'n' && !q.isInt) {
      const key = `${under ? 1 : 0} ${String(q.d).padStart(12, '0')}`;
      const value = base.q.pow(q.n);
      const old = roots.get(key);
      roots.set(key, { under, d: q.d, value: old ? old.value.mul(value) : value });
    } else if (q) {
      // x*sqrt(x) rather than sqrt(x^3)
      const whole = (q.d === 2n || q.d === 3n) && !['n', '+'].includes(base.kind) ? q.n / q.d : 0n;
      if (whole) put(pile, new Q(whole));
      put(pile, q.sub(new Q(whole)));
    } else pile.push([true, true, base.key.length, base.key, ['pow', treeOf(base), treeOf(under ? neg(exp) : exp)]]);
  }
  const inOrder = (pile) => sortBy(pile, (x) => x.slice(0, 4)).map((x) => x[4]);
  const tops = inOrder(above);
  const lows = inOrder(below);
  for (const key of sortedKeys(roots).reverse()) {
    const { under, d, value } = roots.get(key);
    (under ? lows : tops).unshift(powTree(num(value), new Q(1n, d)));
  }
  const at = roots.size ? tops.findIndex((t) => t[0] === 'const' && t[1] === 'i') : -1;
  if (at > 0) tops.unshift(...tops.splice(at, 1)); // i*sqrt(3), so that the i doesn't seem to be under the root
  if (absBig(coef.n) !== 1n || !tops.length) tops.unshift(numNode(absBig(coef.n)));
  if (!coef.isInt) lows.unshift(numNode(coef.d));
  const join = (list) => (list.length === 1 ? list[0] : ['mul', ...list]);
  const t = lows.length ? ['div', join(tops), join(lows)] : join(tops);
  return coef.sign < 0 ? ['neg', t] : t;
}

/** `e` as a tree, in the order people write it: `x^2 - 3x + 2`, `(x + 1)/(x - 2)`. */
export function treeOf(e) {
  switch (e.kind) {
    case 'n':
      return numTree(e.q);
    case 's':
      return ['sym', e.name];
    case 'c':
      return ['const', e.name];
    case '+':
      return sumTree(e);
    case 'f':
      if (e.name === 'log' && e.args[1].key === '10') return ['call', 'log', treeOf(e.args[0])];
      return ['call', e.name, ...e.args.map(treeOf)];
    default:
      return productTree(e);
  }
}
