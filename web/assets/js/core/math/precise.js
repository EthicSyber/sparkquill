/**
 * Values with many digits. Everything is a whole number divided by a power of
 * ten here, so Python and JavaScript get the same digits. An ordinary number
 * holds about 16 digits. That's too few to say how wrong a calculation with
 * rounded numbers is, so the true values come from here. Mirrors
 * src/sparkquill/mathkit/precise.py.
 */
import { MathDomainError, MathLimitError, MathSyntaxError } from '../errors.js';
import { intRoot } from './expr.js';
import { Q, absBig, bitLength, floorDiv } from './rational.js';

const FIGURES = 60; // a value keeps so many digits
const WIDE = 90; // the sums inside work with so many digits after the point
const ONE = 10n ** BigInt(WIDE);
const MAX_POWER = new Q(700n); // e^700 has 305 digits
const MAX_TURNS = new Q(10n ** 20n); // larger angles aren't worked out
const [Q0, Q1, Q2] = [new Q(0n), new Q(1n), new Q(2n)];

const above = (a, b) => a.cmp(b) > 0;
const times = (n) => new Q(BigInt(n));

/** The place of the first digit that isn't 0: 2 for 345, 0 for 3.45 and -3 for 0.00345. */
export function lead(v) {
  const [top, below] = [absBig(v.n), v.d];
  const k = String(top).length - String(below).length;
  const fits = k >= 0 ? top >= below * 10n ** BigInt(k) : top * 10n ** BigInt(-k) >= below;
  return fits ? k : k - 1;
}

export const ten = (k) => new Q(10n).pow(k);

/** Rounded to so many figures. A half goes away from zero. */
export function nearest(v, figures) {
  if (!v.n) return v;
  const unit = ten(lead(v) - figures + 1);
  const n = v.abs().mul(Q2).div(unit).add(Q1).floor() / 2n;
  return unit.mul(times(v.n > 0n ? n : -n));
}

const keep = (v) => (v.d > 1n && bitLength(v.d) > 200 ? nearest(v, FIGURES) : v);
const inside = (v) => (v.n * ONE) / v.d;
const by = (a, b) => (a * b) / ONE;

/** x - x^3/3 + x^5/5 and so on for the arc tangent, and with plus signs for the inverse of tanh. */
function arcSmall(x, sign) {
  const square = by(x, x);
  let out = 0n;
  for (let [term, k] = [x, 1n]; term; [term, k] = [sign * by(term, square), k + 2n]) out += term / k;
  return out;
}

const once = (work) => {
  let value = null;
  return () => (value ??= work());
};
const wholePi = once(() => 16n * arcSmall(ONE / 5n, -1n) - 4n * arcSmall(ONE / 239n, -1n));
const wholeLn2 = once(() => 2n * arcSmall(ONE / 3n, 1n));

export const pi = () => new Q(wholePi(), ONE);

/** The nth root of a number from 0 up. */
export function root(v, n = 2) {
  if (!v.n) return v;
  const k = WIDE - Math.floor(lead(v) / n);
  return k >= 0 ? new Q(intRoot((v.n * 10n ** BigInt(n * k)) / v.d, n)).div(ten(k)) : new Q(intRoot(v.div(ten(-n * k)).floor(), n)).mul(ten(-k));
}

export function exp(v) {
  if (above(v.abs(), MAX_POWER)) throw new MathLimitError('That number is too large or too small to work with here.');
  let x = inside(v);
  const k = floorDiv(2n * x + wholeLn2(), 2n * wholeLn2());
  x -= k * wholeLn2();
  let out = 0n;
  for (let [term, n] = [ONE, 1n]; term; [term, n] = [by(term, x) / n, n + 1n]) out += term;
  return new Q(out, ONE).mul(Q2.pow(k));
}

export function ln(v) {
  if (v.n <= 0n) throw new MathDomainError("The logarithm of a number that isn't above zero is not defined.");
  let k = bitLength(v.n) - bitLength(v.d);
  let m = v.div(Q2.pow(k));
  if (above(m.mul(times(3)), times(4))) [k, m] = [k + 1, m.div(Q2)];
  return new Q(2n * arcSmall(inside(m.sub(Q1).div(m.add(Q1))), 1n) + BigInt(k) * wholeLn2(), ONE);
}

/** An angle less a whole number of quarter turns, and that number. */
function turned(v) {
  if (above(v.abs(), MAX_TURNS)) throw new MathLimitError('That angle is too large to work with here.');
  const [x, half] = [inside(v), wholePi()];
  const k = floorDiv(4n * x + half, 2n * half);
  return [x - (k * half) / 2n, Number(((k % 4n) + 4n) % 4n)];
}

/** The series of the sine from n = 1, and of the cosine from n = 0. */
function wave(x, first, start) {
  const square = by(x, x);
  let out = 0n;
  for (let [term, n] = [first, start]; term; [term, n] = [-(by(term, square) / ((n + 1n) * (n + 2n))), n + 2n]) out += term;
  return out;
}

export function sin(v, ahead = 0) {
  const [x, turns] = turned(v);
  const k = (turns + ahead) % 4;
  const out = k % 2 ? wave(x, ONE, 0n) : wave(x, x, 1n);
  return new Q(k > 1 ? -out : out, ONE);
}

export const cos = (v) => sin(v, 1);

function tan(v) {
  const below = cos(v);
  if (!below.n) throw new MathDomainError('The tangent is not defined there.');
  return sin(v).div(below);
}

const quarter = (v) => (v.n > 0n ? pi() : pi().neg()).div(Q2);

function atan(v) {
  if (above(v.abs(), Q1)) return quarter(v).sub(atan(Q1.div(v)));
  let x = keep(v);
  for (let i = 0; i < 3; i += 1) x = new Q(inside(x.div(root(x.mul(x).add(Q1)).add(Q1))), ONE);
  return new Q(8n * arcSmall(inside(x), -1n), ONE);
}

function asin(v) {
  if (above(v.abs(), Q1)) throw new MathDomainError('asin needs a value from -1 to 1.');
  return v.abs().cmp(Q1) === 0 ? quarter(v) : atan(v.div(root(Q1.sub(v.mul(v)))));
}

function acos(v) {
  if (above(v.abs(), Q1)) throw new MathDomainError('acos needs a value from -1 to 1.');
  return pi().div(Q2).sub(asin(v));
}

const sinh = (v) => exp(v).sub(exp(v.neg())).div(Q2);
const cosh = (v) => exp(v).add(exp(v.neg())).div(Q2);

function repeat(b, n) {
  let out = Q1;
  while (n) {
    if (n % 2n) out = keep(out.mul(b));
    if (n > 1n) b = keep(b.mul(b));
    n /= 2n;
  }
  return out;
}

/** A power, also with a fraction on top. */
export function power(b, x) {
  if (x.isInt) {
    const n = absBig(x.n);
    if (!b.n && x.n <= 0n) throw new MathDomainError("You can't divide by zero.");
    if (b.n && n * BigInt(Math.abs(lead(b)) + 1) > 1000n) throw new MathLimitError('That number is too large or too small to work with here.');
    if (String(b.n).length + String(b.d).length < 8 && n <= 64n) return b.pow(x.n);
    return keep(repeat(keep(x.n >= 0n ? b : Q1.div(b)), n));
  }
  if (b.n < 0n) {
    if (x.d % 2n === 0n) throw new MathDomainError('An even root of a negative number is not real.');
    const out = power(b.neg(), x);
    return x.n % 2n ? out.neg() : out;
  }
  if (!b.n) {
    if (x.n < 0n) throw new MathDomainError("You can't divide by zero.");
    return b;
  }
  if (x.d <= 12n && absBig(x.n) <= 12n) return power(root(b, Number(x.d)), new Q(x.n));
  return exp(x.mul(ln(b)));
}

const floor = (v) => new Q(v.floor());
export const WORK = {
  sin: (v) => sin(v),
  cos,
  tan,
  asin,
  acos,
  atan,
  sinh,
  cosh,
  tanh: (v) => sinh(v).div(cosh(v)),
  ln,
  abs: (v) => v.abs(),
  sign: (v) => times(v.sign),
  floor,
  ceil: (v) => floor(v.neg()).neg(),
};

/** The value of an expression to about 60 digits, or exactly if it's a fraction. `known` has the values of the letters. */
export function fine(e, known = {}) {
  if (e.kind === 'n') return e.q;
  if (e.kind === 's') {
    if (!Object.hasOwn(known, e.name)) throw new MathSyntaxError(`The value of ${e.name} is not known.`, { hint: 'This needs a number.' });
    return known[e.name];
  }
  if (e.kind === 'c') {
    if (e.name !== 'pi' && e.name !== 'e') throw new MathDomainError('That is not a real number.');
    return e.name === 'pi' ? pi() : exp(Q1);
  }
  if (e.kind === '^' && e.args[0].kind === 'c' && e.args[0].name === 'e') return keep(exp(fine(e.args[1], known)));
  const vs = e.args.map((a) => fine(a, known));
  if (e.kind === '+') return keep(vs.reduce((a, b) => a.add(b), Q0));
  if (e.kind === '*') return vs.reduce((a, b) => keep(a.mul(b)), Q1);
  if (e.kind === '^') return keep(power(...vs));
  if (e.name === 'log') return keep(ln(vs[0]).div(ln(vs[1])));
  if (!Object.hasOwn(WORK, e.name) || vs.length > 1) throw new MathSyntaxError(`${e.name} can't be worked out with many digits here.`);
  return keep(WORK[e.name](vs[0]));
}
