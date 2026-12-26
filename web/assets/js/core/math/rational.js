/**
 * Fractions of whole numbers of any size: what Python's Fraction is to
 * src/sparkquill/mathkit. `n` is the top and `d` the bottom, always above zero.
 */
import { MathDomainError, MathLimitError } from '../errors.js';

export const absBig = (a) => (a < 0n ? -a : a);

export function gcdBig(a, b) {
  a = absBig(a);
  b = absBig(b);
  while (b) [a, b] = [b, a % b];
  return a;
}

/** Whole division that rounds down, and the remainder that goes with it. */
export const floorDiv = (a, b) => (a % b !== 0n && a < 0n !== b < 0n ? a / b - 1n : a / b);
export const modBig = (a, b) => a - floorDiv(a, b) * b;

export const bitLength = (a) => (a === 0n ? 0 : absBig(a).toString(2).length);

export class Q {
  /** `new Q(1n, 2n)`; whole Numbers are fine too. */
  constructor(n, d = 1n) {
    n = BigInt(n);
    d = BigInt(d);
    if (d === 0n) throw new MathDomainError("You can't divide by zero.");
    if (d !== 1n) {
      const g = gcdBig(n, d);
      if (g > 1n) {
        n /= g;
        d /= g;
      }
      if (d < 0n) {
        n = -n;
        d = -d;
      }
    }
    this.n = n;
    this.d = d;
  }

  /** From `"12"`, `"0.5"` or `"1.5e-7"`. */
  static parse(text) {
    const [head, tail] = String(text).split('e');
    const [whole, part = ''] = head.split('.');
    const e = Number(tail || 0) - part.length;
    const n = BigInt(`${whole}${part}` || '0');
    return e < 0 ? new Q(n, 10n ** BigInt(-e)) : new Q(n * 10n ** BigInt(e));
  }

  /** The exact value of a decimal number. */
  static from(x) {
    if (typeof x !== 'number') return new Q(x);
    if (!Number.isFinite(x)) throw new MathLimitError('That number is too large.');
    let d = 1n;
    while (!Number.isInteger(x)) {
      x *= 2;
      d *= 2n;
    }
    return new Q(BigInt(x), d);
  }

  get isInt() {
    return this.d === 1n;
  }

  get sign() {
    return this.n > 0n ? 1 : this.n < 0n ? -1 : 0;
  }

  add(o) {
    return this.d === o.d ? new Q(this.n + o.n, this.d) : new Q(this.n * o.d + o.n * this.d, this.d * o.d);
  }

  sub(o) {
    return this.add(o.neg());
  }

  mul(o) {
    return new Q(this.n * o.n, this.d * o.d);
  }

  div(o) {
    return new Q(this.n * o.d, this.d * o.n);
  }

  neg() {
    return new Q(-this.n, this.d);
  }

  abs() {
    return this.n < 0n ? this.neg() : this;
  }

  /** A whole power, given as a BigInt or a Number. */
  pow(k) {
    k = BigInt(k);
    return k < 0n ? new Q(this.d ** -k, this.n ** -k) : new Q(this.n ** k, this.d ** k);
  }

  mod(o) {
    return this.sub(o.mul(new Q(this.div(o).floor())));
  }

  /** The whole number at or below, as a BigInt. */
  floor() {
    return floorDiv(this.n, this.d);
  }

  ceil() {
    return -floorDiv(-this.n, this.d);
  }

  cmp(o) {
    const gap = this.n * o.d - o.n * this.d;
    return gap > 0n ? 1 : gap < 0n ? -1 : 0;
  }

  eq(o) {
    return this.n === o.n && this.d === o.d;
  }

  /** Compared with a plain whole number. */
  is(k) {
    return this.d === 1n && this.n === BigInt(k);
  }

  toString() {
    return this.d === 1n ? String(this.n) : `${this.n}/${this.d}`;
  }

  toNumber() {
    const a = Number(this.n);
    const b = Number(this.d);
    if (Number.isFinite(a) && Number.isFinite(b) && Number.isSafeInteger(a) && Number.isSafeInteger(b)) return a / b;
    if (this.d === 1n) {
      if (!Number.isFinite(a)) throw new MathLimitError('That number is too large for a decimal.');
      return a;
    }
    // keep 60 bits after the point, so the last figure is still right
    const shift = BigInt(Math.max(0, bitLength(this.d) - bitLength(this.n) + 66));
    const whole = absBig(this.n << shift) / this.d;
    const out = Number(whole) / 2 ** Number(shift);
    const value = Number.isFinite(out) && Number(shift) < 1000 ? out : (Number(whole) / 2 ** 1000) * 2 ** (1000 - Number(shift));
    if (!Number.isFinite(value)) throw new MathLimitError('That number is too large for a decimal.');
    return this.n < 0n ? -value : value;
  }

  /** The closest fraction whose bottom is at most `most`. */
  limitDenominator(most) {
    const max = BigInt(most);
    if (this.d <= max) return this;
    let [p0, q0, p1, q1] = [0n, 1n, 1n, 0n];
    let { n, d } = this;
    for (;;) {
      const a = floorDiv(n, d);
      const q2 = q0 + a * q1;
      if (q2 > max) break;
      [p0, q0, p1, q1] = [p1, q1, p0 + a * p1, q2];
      [n, d] = [d, n - a * d];
    }
    const k = (max - q0) / q1;
    const one = new Q(p0 + k * p1, q0 + k * q1);
    const two = new Q(p1, q1);
    return two.sub(this).abs().cmp(one.sub(this).abs()) <= 0 ? two : one;
  }
}

/** Order for lists of numbers, strings and booleans, one place after another, as Python sorts tuples. */
export function compare(a, b) {
  if (Array.isArray(a)) {
    for (let i = 0; i < Math.min(a.length, b.length); i += 1) {
      const c = compare(a[i], b[i]);
      if (c) return c;
    }
    return a.length - b.length;
  }
  if (a instanceof Q) return a.cmp(b);
  return a < b ? -1 : a > b ? 1 : 0;
}

/** A sorted copy, by what `key` gives for each item. */
export const sortBy = (list, key) =>
  [...list]
    .map((v) => [key(v), v])
    .sort((a, b) => compare(a[0], b[0]))
    .map((p) => p[1]);
