/**
 * Rings: clocks that add and multiply, whole numbers with i in them, and
 * polynomials over a clock. Mirrors src/sparkquill/mathkit/rings.py. A Gaussian
 * whole number is a pair, 3 + 2i is [3, 2]. A polynomial over a clock is a list
 * of numbers from 0 to n - 1, the constant first. A function gives back
 * [value, steps, note, table]. The value is a text that is read as math, a list
 * of such texts, ['set', [...]] or ['word', '...'].
 */
import { MathDomainError, MathLimitError } from '../errors.js';
import { gcd, listed, s, say, upTo } from './symmetry.js';

export const MAX_CLOCK = 200; // numbers of a clock that adds and multiplies
const MAX_PRIME = 100; // of a clock for polynomials
const MAX_POWER = 60; // of a polynomial
const MAX_PART = 1_000_000; // of a Gaussian whole number
const MAX_LIST = 2000; // polynomials that are tried one by one
const MAX_TABLE = 16; // members of a ring whose table is written down
const MAX_SHOWN = 40;

// --- small helpers ------------------------------------------------------------

const some = (xs) => xs.slice(0, MAX_SHOWN).join(', ') + (xs.length > MAX_SHOWN ? ', ...' : '');
export const mod = (a, n) => ((a % n) + n) % n;
const total = (ns) => ns.reduce((a, b) => a + b, 0);

/** The prime factors of a number, each with its power. */
export function factorize(n) {
  const out = [];
  for (let p = 2; p * p <= n; p += 1) {
    let k = 0;
    for (; n % p === 0; n /= p) k += 1;
    if (k) out.push([p, k]);
  }
  if (n > 1) out.push([n, 1]);
  return out;
}

const isPrime = (n) => n > 1 && factorize(n)[0][0] === n;

export function inverse(a, n) {
  let [r, next, x, y] = [n, mod(a, n), 0, 1];
  while (next) {
    const q = Math.floor(r / next);
    [r, next, x, y] = [next, r - q * next, y, x - q * y];
  }
  return mod(x, n);
}

/** a^k on a clock. The numbers can be so large that their product needs BigInt. */
function powMod(a, k, n) {
  let [out, base] = [1n, BigInt(a)];
  const m = BigInt(n);
  for (; k > 0; k = Math.floor(k / 2)) {
    if (k % 2) out = (out * base) % m;
    base = (base * base) % m;
  }
  return Number(out % m);
}

// --- clocks -------------------------------------------------------------------

function clockSize(n) {
  if (n < 2 || n > MAX_CLOCK) throw new MathLimitError(`The clock can have from 2 to ${MAX_CLOCK} numbers here.`);
}

const splitUp = (n) => factorize(n).map(([p, k]) => (k === 1 ? `${p}` : `${p}^${k}`)).join(' * '); // prettier-ignore
const ownSquares = (n) => upTo(n, (a) => a).filter((a) => (a * a) % n === a);
const sharers = (n) => upTo(n, (a) => a).filter((a) => a && gcd(a, n) > 1);

export function ring(n) {
  clockSize(n);
  const all = upTo(n, (a) => a);
  const kinds = [
    ['units', all.filter((a) => gcd(a, n) === 1)],
    ['zero divisors', sharers(n)],
    ['a power is 0', all.filter((a) => powMod(a, 8, n) === 0)],
    ['its own square', ownSquares(n)],
  ];
  const table = { head: ['Members', 'How many', 'Which'], rows: kinds.map(([what, xs]) => [what, String(xs.length), some(xs) || 'none']) };
  if (isPrime(n)) {
    const why = `${n} is a prime number. So every number except 0 shares no factor with it, and has a partner that makes 1.`;
    return [['word', 'a field'], [say(why)], '', table];
  }
  const [[p]] = factorize(n);
  const why = `${n} = ${p} * ${n / p}. So ${p} times ${n / p} is 0 on this clock, though neither of them is 0.`;
  return [['word', 'not a field'], [say(why)], '', table];
}

export function zeroDivisors(n) {
  clockSize(n);
  const found = sharers(n);
  if (!found.length) return [['word', 'none'], [say(`${n} is a prime number. If it divides a product, it divides one of the factors.`)], ''];
  const rows = found.slice(0, MAX_SHOWN).map((a) => [a, n / gcd(a, n), (a * n) / gcd(a, n)].map(String));
  const steps = [
    say(`These are the numbers from 1 to ${n - 1} that share a factor with ${n}.`),
    say(`To make 0 with a, divide ${n} by the factor that they share.`),
  ];
  return [['set', found], steps, found.length > 1 ? `There are ${found.length}.` : "There's only one.", { head: ['a', 'b', 'a * b'], rows }];
}

export function idempotents(n) {
  clockSize(n);
  const found = ownSquares(n);
  const parts = factorize(n).map(([p, k]) => p ** k);
  if (parts.length === 1) {
    const why = `${n} is a power of a prime. a and a - 1 share no factor, so ${n} divides a * (a - 1) only if it divides one of the two.`;
    return [['set', found], [say(why)], 'Only 0 and 1 are their own squares.'];
  }
  const steps = [
    say(`Split the clock: ${n} = ${parts.join(' * ')}.`),
    say('On each small clock, only 0 and 1 are their own squares. Any mix of them gives one number on the large clock.'),
  ];
  const rows = found.map((a) => [a, ...parts.map((q) => a % q)].map(String));
  const note = `${s(parts.length, 'part')} with 2 choices each make ${found.length}.`;
  return [['set', found], steps, note, { head: ['a', ...parts.map((q) => `on Z_${q}`)], rows }];
}

// --- whole numbers with i -----------------------------------------------------

function written([a, b]) {
  if (!b) return `${a}`;
  const size = Math.abs(b) === 1 ? 'i' : `${Math.abs(b)}i`;
  if (!a) return (b < 0 ? '-' : '') + size;
  return `${a} ${b > 0 ? '+' : '-'} ${size}`;
}

const isNothing = ([a, b]) => !a && !b;
const normOf = ([a, b]) => a * a + b * b;
const times = ([a, b], [c, d]) => [a * c - b * d, a * d + b * c].map((x) => x + 0);
const conj = ([a, b]) => [a, 0 - b];

/** a / n, rounded to the nearest whole number. A half goes up. */
const nearest = (a, n) => Number((() => {
  const [top, low] = [2n * BigInt(a) + BigInt(n), 2n * BigInt(n)];
  return top >= 0n ? top / low : -((-top + low - 1n) / low);
})()); // prettier-ignore

/** The nearest quotient and the rest. */
function share(a, b) {
  const n = normOf(b);
  const q = times(a, conj(b)).map((x) => nearest(x, n));
  const back = times(q, b);
  return [q, [a[0] - back[0], a[1] - back[1]]];
}

/** The one of z, iz, -z and -iz that has a positive real part and no negative imaginary part. */
function firstQuarter(z) {
  while (!isNothing(z) && !(z[0] > 0 && z[1] >= 0)) z = [0 - z[1], z[0]];
  return z;
}

function allowed(...zs) {
  if (zs.flat().some((x) => Math.abs(x) > MAX_PART)) throw new MathLimitError(`The parts can go up to ${MAX_PART} here.`);
}

const bracket = (z) => `(${written(z)})`;

export function gaussDivide(a, b) {
  allowed(a, b);
  if (isNothing(b)) throw new MathDomainError("You can't divide by zero.");
  const [q, r] = share(a, b);
  const n = normOf(b);
  const steps = [
    say(`Make the bottom real: multiply top and bottom by ${written(conj(b))}. That gives ${bracket(times(a, conj(b)))} / ${n}.`),
    say(`Round both parts to the nearest whole number: ${written(q)}.`),
    say(`The rest is ${bracket(a)} - ${bracket(q)} * ${bracket(b)} = ${written(r)}.`),
  ];
  const note = isNothing(r) ? 'It divides evenly.' : `The norm of the rest is ${normOf(r)}, less than ${n}, the norm of ${written(b)}.`;
  return [[written(q), written(r)], steps, `The quotient, then the rest. ${note}`];
}

export function gaussGcd(a, b) {
  allowed(a, b);
  if (isNothing(a) && isNothing(b)) throw new MathDomainError("Everything divides 0, so there's no greatest common divisor.");
  const steps = [];
  while (!isNothing(b)) {
    const [q, r] = share(a, b);
    steps.push(say(`${written(a)} = ${bracket(q)} * ${bracket(b)} + ${bracket(r)}`));
    [a, b] = [b, r];
  }
  const g = firstQuarter(a);
  if (written(g) !== written(a)) steps.push(say(`The last rest that isn't 0 is ${written(a)}. Up to a unit, that's ${written(g)}.`));
  const alone = 'They share no factor except the units.';
  return [written(g), steps, written(g) === '1' ? alone : '1, i, -1 and -i divide everything. So the answer is only fixed up to these four.'];
}

/** p = a^2 + b^2 with a >= b, for a prime that leaves the rest 1, divided by 4. */
function twoParts(p) {
  if (p === 2) return [1, 1];
  let c = 2;
  while (powMod(c, (p - 1) / 2, p) !== p - 1) c += 1;
  // k^2 + 1 is a multiple of p, and Euclid's way down passes the two parts.
  let [a, b] = [p, powMod(c, (p - 1) / 4, p)];
  while (b * b > p) [a, b] = [b, a % b];
  return [Math.max(b, a % b), Math.min(b, a % b)];
}

function gaussPrimes(z) {
  const found = [];
  for (const [p] of factorize(normOf(z))) {
    let tries = [[p, 0]];
    if (p % 4 !== 3) {
      const [a, b] = twoParts(p);
      tries = p === 2 ? [[a, b]] : [[a, b], [b, a]]; // prettier-ignore
    }
    for (const q of tries) {
      let k = 0;
      for (let [next, rest] = share(z, q); isNothing(rest); [next, rest] = share(z, q)) {
        z = next;
        k += 1;
      }
      if (k) found.push([q, k]);
    }
  }
  return [z, [...found.filter(([q]) => !q[1]), ...found.filter(([q]) => q[1])]]; // whole numbers first
}

const raised = (k) => (k > 1 ? `^${k}` : '');

export function gaussFactor(z) {
  allowed(z);
  if (isNothing(z)) throw new MathDomainError("0 can't be written as a product of primes.");
  const n = normOf(z);
  if (n === 1) return [written(z), [say("Its norm is 1. So it's a unit, and it has no prime factors.")], ''];
  const [unit, found] = gaussPrimes(z);
  const parts = found.map(([q, k]) => (q[1] ? bracket(q) : `${q[0]}`) + raised(k));
  const front = { 1: '', '-1': '-' }[written(unit)] ?? `${written(unit)}*`;
  const steps = [say(`The norm is ${n} = ${splitUp(n)}. The norms of the prime factors multiply to it.`)];
  for (const [p] of factorize(n)) {
    const [a, b] = p % 4 === 3 ? [p, 0] : twoParts(p);
    const here = found.filter(([q]) => normOf(q) === p).map(([q]) => written(q));
    const splits = () => `${p} = ${a}^2 + ${b}^2, so it splits. Here is ${listed(here)}.`;
    steps.push(say(b ? splits() : `${p} leaves the rest 3, divided by 4. So it stays a prime number.`));
  }
  const prime = found.length === 1 && found[0][1] === 1;
  return [front + parts.join('*'), steps, prime ? "It's a prime among these numbers." : ''];
}

export function twoSquares(n) {
  if (n < 0 || n > MAX_PART) throw new MathLimitError(`From 0 to ${MAX_PART}.`);
  const found = [];
  for (let a = 0; 2 * a * a <= n; a += 1) {
    const b = Math.floor(Math.sqrt(n - a * a));
    if (a * a + b * b === n) found.push([a, b]);
  }
  const steps = n < 2 ? [] : [say(`${n} = ${splitUp(n)}`)];
  const bad = n > 1 && factorize(n).find(([p, k]) => p % 4 === 3 && k % 2);
  if (bad) {
    steps.push(say(`${bad[0]} leaves the rest 3, divided by 4, and it's there an odd number of times. So it can't be done.`));
    return [['word', 'impossible'], steps, ''];
  }
  steps.push(say('Every prime number that leaves the rest 3, divided by 4, is there an even number of times. So it can be done.'));
  return [['set', found], steps, found.length === 1 ? "There's one way." : `There are ${found.length} ways.`];
}

// --- polynomials over a clock -------------------------------------------------

/** The rests of fractions on a clock. */
export const onClock = (p, n) => {
  const m = BigInt(n);
  return trim(p.map((c) => (mod(Number(c.n % m), n) * inverse(Number(c.d % m), n)) % n));
};

const isZero = (p) => p.length === 1 && !p[0];
const isOne = (p) => p.length === 1 && p[0] === 1;

export function trim(p) {
  let n = p.length;
  while (n > 1 && !p[n - 1]) n -= 1;
  return p.slice(0, n);
}

/** x^k, with a number in front. */
const powerOf = (k, c = 1) => [...Array(k).fill(0), c];

export function text(p, x) {
  const out = [];
  for (let k = p.length - 1; k >= 0; k -= 1) {
    const power = k ? x + raised(k) : '';
    if (p[k]) out.push(k && p[k] === 1 ? power : `${p[k]}${power}`);
  }
  return out.join(' + ') || '0';
}

export function mul(a, b, n) {
  const out = Array(a.length + b.length - 1).fill(0);
  a.forEach((x, i) => x && b.forEach((y, j) => (out[i + j] = (out[i + j] + x * y) % n)));
  return trim(out);
}

/** a + c * b */
export const add = (a, b, n, c = 1) => trim(upTo(Math.max(a.length, b.length), (i) => mod((a[i] ?? 0) + c * (b[i] ?? 0), n)));

export function divide(a, b, n) {
  const turn = inverse(b.at(-1), n);
  let rest = a;
  const out = Array(Math.max(1, a.length - b.length + 1)).fill(0);
  while (rest.length >= b.length && !isZero(rest)) {
    const k = rest.length - b.length;
    const c = (rest.at(-1) * turn) % n;
    out[k] = c;
    const next = [...rest];
    b.forEach((y, i) => (next[i + k] = mod(next[i + k] - c * y, n)));
    rest = trim(next);
  }
  return [trim(out), rest];
}

const monic = (p, n) => p.map((c) => (c * inverse(p.at(-1), n)) % n);

function common(a, b, n) {
  while (!isZero(b)) [a, b] = [b, divide(a, b, n)[1]];
  return isZero(a) ? a : monic(a, n);
}

export function fits(...ps) {
  if (ps.some((p) => p.length > MAX_POWER + 1)) throw new MathLimitError(`The powers can go up to ${MAX_POWER} here.`);
}

export function primeClock(n, why) {
  if (n < 2 || n > MAX_PRIME) throw new MathLimitError(`The clock can have from 2 to ${MAX_PRIME} numbers here.`);
  if (!isPrime(n)) throw new MathDomainError(`${why}, so the clock needs a prime number of hours, and ${n} isn't one.`);
}

export const TO_DIVIDE = 'To divide, every number except 0 needs a partner';
const TO_FACTOR = 'Factors are only clear if every number except 0 has a partner';

export function polyOnClock(p, n, x) {
  clockSize(n);
  fits(p);
  const steps = [say(`Multiply everything out, and keep only the rests of the numbers, divided by ${n}.`)];
  return [text(p, x), steps, isZero(p) ? 'Every number is 0 on this clock.' : `The degree is ${p.length - 1}.`];
}

export function polyDivide(a, b, n, x) {
  fits(a, b);
  primeClock(n, TO_DIVIDE);
  if (isZero(b)) throw new MathDomainError("On this clock, the second polynomial is 0. You can't divide by it.");
  const [q, r] = divide(a, b, n);
  const steps = [];
  for (let rest = a; rest.length >= b.length && !isZero(rest);) {
    const one = powerOf(rest.length - b.length, (rest.at(-1) * inverse(b.at(-1), n)) % n);
    rest = add(rest, mul(one, b, n), n, -1);
    steps.push(say(`Take away ${text(one, x)} times ${text(b, x)}. ${text(rest, x)} is left.`));
  }
  const note = `The quotient, then the rest, with the numbers of Z_${n}.${isZero(r) ? ' It divides evenly.' : ''}`;
  return [[text(q, x), text(r, x)], steps.slice(0, 12), note];
}

export function polyCommon(f, g, n, x) {
  fits(f, g);
  primeClock(n, TO_DIVIDE);
  if (isZero(f) && isZero(g)) throw new MathDomainError("Everything divides 0, so there's no greatest common divisor.");
  let [a, b] = [f, g];
  const steps = [];
  let [first, second] = [
    [[1], [0]],
    [[0], [1]],
  ]; // first[0]*f + first[1]*g is a, and the same with second and b
  while (!isZero(b)) {
    const [q, r] = divide(a, b, n);
    steps.push(say(`${text(a, x)} = (${text(q, x)}) * (${text(b, x)}) + ${text(r, x)}`));
    const later = first.map((u, i) => add(u, mul(q, second[i], n), n, -1));
    [a, b, first, second] = [b, r, second, later];
  }
  const turn = [inverse(a.at(-1), n)];
  const [out, u, v] = [a, ...first].map((p) => mul(p, turn, n));
  if (!isOne(turn)) steps.push(say(`Multiply by ${turn[0]}, so that the first number is 1.`));
  steps.push(say(`Going back up: ${text(out, x)} = (${text(u, x)}) * (${text(f, x)}) + (${text(v, x)}) * (${text(g, x)})`));
  return [text(out, x), steps, isOne(out) ? 'They share no factor.' : ''];
}

/** The polynomials v with v^n = v, up to multiples of p: the null space of a matrix. */
function selfPowers(p, n) {
  const d = p.length - 1;
  const [, step] = divide(powerOf(n), p, n);
  let up = [1];
  const rows = upTo(d, (i) => {
    const row = upTo(d, (j) => up[j] ?? 0);
    row[i] = mod(row[i] - 1, n);
    [, up] = divide(mul(up, step, n), p, n);
    return row;
  });
  const ways = upTo(d, (i) => upTo(d, (j) => Number(i === j)));
  let done = 0;
  for (const c of upTo(d, (i) => i)) {
    const k = rows.findIndex((row, i) => i >= done && row[c]);
    if (k < 0) continue;
    for (const list of [rows, ways]) [list[done], list[k]] = [list[k], list[done]];
    const turn = inverse(rows[done][c], n);
    for (let i = done + 1; i < d; i += 1) {
      const m = (rows[i][c] * turn) % n;
      if (m) for (const list of [rows, ways]) list[i] = list[i].map((a, j) => mod(a - m * list[done][j], n)); // prettier-ignore
    }
    done += 1;
  }
  return ways.slice(done).map(trim);
}

/** The factors of a monic polynomial in which no factor comes twice, found with Berlekamp's method. */
function halves(p, n) {
  if (p.length < 3) return p.length > 1 ? [p] : [];
  const vs = selfPowers(p, n);
  let parts = [p];
  for (const v of vs) {
    if (v.length === 1 || parts.length === vs.length) continue;
    parts = parts.flatMap((q) => upTo(n, (c) => common(q, add(v, [c], n, -1), n)).filter((g) => g.length > 1));
  }
  return parts;
}

/** Whether one list comes before another one. */
function bySize([p], [q]) {
  if (p.length !== q.length) return p.length - q.length;
  for (let i = p.length - 1; i >= 0; i -= 1) if (p[i] !== q[i]) return p[i] - q[i];
  return 0;
}

/** The monic irreducible factors over a clock with a prime number of hours, the small ones first. */
export function factorsOf(p, n) {
  p = monic(p, n);
  const out = [];
  if (p.length > 1) {
    const slope = trim(p.map((c, k) => (c * k) % n).slice(1));
    const shared = isZero(slope) ? p : common(p, slope, n);
    for (const q of halves(divide(p, shared, n)[0], n)) {
      let k = 0;
      for (let [next, rest] = divide(p, q, n); isZero(rest); [next, rest] = divide(p, q, n)) {
        p = next;
        k += 1;
      }
      out.push([q, k]);
    }
    if (p.length > 1) out.push(...factorsOf(p.filter((_, i) => i % n === 0), n).map(([q, k]) => [q, k * n])); // prettier-ignore
  }
  return out.sort(bySize);
}

const countOf = (found) => total(found.map(([, k]) => k));

function productOf(front, found, x) {
  if (found.length === 1 && found[0][1] === 1 && front === 1) return text(found[0][0], x);
  const parts = found.map(([q, k]) => (text(q, x) === x ? x : `(${text(q, x)})`) + raised(k));
  return [...(front > 1 || !found.length ? [front] : []), ...parts].join(' ');
}

const zerosOf = (p, n) => upTo(n, (a) => a).filter((a) => p.reduceRight((v, c) => (v * a + c) % n, 0) === 0);

export function polyFactor(p, n, x) {
  fits(p);
  primeClock(n, TO_FACTOR);
  if (isZero(p)) throw new MathDomainError('On this clock, the polynomial is 0. It has no factors.');
  const found = factorsOf(p, n);
  const zeros = zerosOf(p, n);
  const steps = [];
  if (p.length > 1 && zeros.length) {
    const which = zeros.length === 1 ? 'The zero is' : 'The zeros are';
    steps.push(say(`Try all ${n} numbers. ${which} ${listed(zeros)}, and each zero a gives a factor ${x} - a. On this clock, ${x} - a is ${x} + ${n} - a.`)); // prettier-ignore
  } else if (p.length > 1) {
    steps.push(say(`Try all ${n} numbers. None is a zero, so there's no factor of degree 1.`));
  }
  const many = countOf(found);
  if (many === 1) steps.push(say('No smaller polynomial divides it.'));
  else if (many > 1) steps.push(say(`There are ${many} factors, and none of them can be split again.`));
  return [productOf(p.at(-1), found, x), steps, many === 1 ? "It's irreducible." : ''];
}

export function polyZeros(p, n) {
  clockSize(n);
  fits(p);
  const found = zerosOf(p, n);
  const steps = [say(`Put in every number from 0 to ${n - 1}, and look at the rest, divided by ${n}.`)];
  let note = '';
  if (isZero(p)) {
    note = 'On this clock, the polynomial is 0 everywhere.';
  } else if (found.length > p.length - 1) {
    note = `That's more than the degree, ${p.length - 1}. It can happen because ${n} isn't a prime number, so there are zero divisors.`;
  } else if (found.length === n) {
    note = "Every number is a zero, though the polynomial isn't 0. As functions, the two are the same.";
  }
  return [found.length ? ['set', found] : ['word', 'no zeros'], steps, note];
}

// --- irreducible --------------------------------------------------------------

const bigGcd = (a, b) => {
  while (b) [a, b] = [b, a % b];
  return a < 0n ? -a : a;
};

/** A prime that shows that a polynomial with whole numbers can't be factored, or 0. */
function eisenstein(p) {
  const g = p.slice(0, -1).reduce(bigGcd, 0n);
  if (g < 2n || g > 10n ** 12n) return 0n;
  const fits = (q) => p.at(-1) % q !== 0n && p[0] % (q * q) !== 0n;
  return factorize(Number(g)).map(([q]) => BigInt(q)).find(fits) ?? 0n; // prettier-ignore
}

/** p(x + a) */
const moved = (p, a) => p.reduceRight((out, c) => upTo(out.length + 1, (i) => (out[i - 1] ?? 0n) + BigInt(a) * (out[i] ?? 0n) + (i ? 0n : c)), []);

/** With numbers below zero, too. */
function said(p, x) {
  let out = '';
  for (let k = p.length - 1; k >= 0; k -= 1) {
    const [c, power] = [p[k], k ? x + raised(k) : ''];
    if (!c) continue;
    const size = k && (c === 1n || c === -1n) ? power : `${c < 0n ? -c : c}${power}`;
    if (out) out += c < 0n ? ` - ${size}` : ` + ${size}`;
    else out = c < 0n ? `-${size}` : size;
  }
  return out;
}

const EASY_PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31];
const LINE = 'Its degree is 1, so it can\'t be a product of two smaller ones.'; // prettier-ignore

/** Steps that show that a polynomial with whole numbers (BigInt) and no common factor is irreducible over the fractions. */
export function whyIrreducible(p, x) {
  if (p.length === 2) return [say(LINE)];
  for (const a of [0, 1, -1, 2, -2, 3, -3]) {
    const q = moved(p, a);
    const prime = eisenstein(q);
    if (!prime) continue;
    const by = `${x} ${a > 0 ? '+' : '-'} ${Math.abs(a)}`;
    const first = a ? [say(`Put in ${by} for ${x}: ${said(q, x)}. If one of the two can be factored, so can the other.`)] : [];
    const why = `it divides every number except the first one, and ${prime * prime} doesn't divide the last one.`;
    return [...first, say(`Eisenstein with the prime number ${prime}: ${why}`)];
  }
  if (p.length < 5) {
    return [
      say('A factor would have the degree 1, and so there would be a zero.'),
      say('Only fractions made of a divisor of the last number over a divisor of the first one could be zeros. None of them is.'),
    ];
  }
  for (const n of EASY_PRIMES) {
    const q = p.map((c) => mod(Number(c % BigInt(n)), n));
    if (!q.at(-1) || countOf(factorsOf(q, n)) > 1) continue;
    return [
      say(`Look at it on the clock Z_${n}: ${text(q, x)}. There, no smaller polynomial divides it.`),
      say('If it had factors with whole numbers, they would be factors on every clock, too.'),
    ];
  }
  return [say('All polynomials with whole numbers that could be a factor were tried. None divides it.')];
}

export function irreducibleOnClock(p, n, x) {
  fits(p);
  primeClock(n, TO_FACTOR);
  if (p.length < 2) throw new MathDomainError('On this clock, only a number is left. The question is for polynomials of degree 1 and up.');
  const found = factorsOf(p, n);
  if (countOf(found) > 1) return [['word', 'not irreducible'], [say(`${text(p, x)} = ${productOf(p.at(-1), found, x)}`)], ''];
  let why = 'No smaller polynomial divides it.';
  if (p.length === 2) why = LINE;
  else if (p.length < 5) why = 'It has no zeros, and a factor of a polynomial of degree 2 or 3 always gives a zero.';
  return [['word', 'irreducible'], [say(why)], ''];
}

/** Every polynomial with a degree below d, in order. */
export const allBelow = (n, d) => upTo(n ** d, (k) => upTo(d, (i) => Math.floor(k / n ** i) % n));

function signOf(n) {
  const fs = factorize(n);
  if (fs.some(([, k]) => k > 1)) return 0;
  return fs.length % 2 ? -1 : 1;
}

export function irreducibles(n, d, x = 'x') {
  primeClock(n, TO_FACTOR);
  if (d < 1 || d > 20) throw new MathLimitError('From degree 1 to degree 20.');
  const parts = upTo(d, (i) => d - i)
    .filter((e) => d % e === 0 && signOf(d / e))
    .map((e) => [signOf(d / e), e]);
  const [size, whole] = [BigInt(n) ** BigInt(d), parts.reduce((sum, [sign, e]) => sum + BigInt(sign) * BigInt(n) ** BigInt(e), 0n)];
  const many = whole / BigInt(d);
  const line = parts.map(([sign, e], i) => (i ? (sign < 0 ? ' - ' : ' + ') : '') + `${n}^${e}`).join(''); // prettier-ignore
  const steps = [
    say(`There are ${n}^${d} = ${size} polynomials of degree ${d} that start with 1 times the highest power.`),
    say(d > 1 ? `(${line}) / ${d} = ${many} of them are irreducible.` : 'All of them are irreducible.'),
  ];
  if (size > BigInt(MAX_LIST)) return [String(many), steps, 'These are too many to list.'];
  const alone = (p) => (d < 4 ? d === 1 || !zerosOf(p, n).length : countOf(factorsOf(p, n)) === 1);
  const found = allBelow(n, d)
    .map((low) => [...low, 1])
    .filter(alone);
  const rows = found.slice(0, MAX_SHOWN).map((p, i) => [String(i + 1), text(p, x)]);
  return [String(many), steps, '', { head: ['Number', 'Polynomial'], rows }];
}

// --- rests of polynomials -----------------------------------------------------

export function restRing(p, n, x) {
  fits(p);
  primeClock(n, TO_DIVIDE);
  if (p.length < 2) throw new MathDomainError('The polynomial needs a degree of 1 or more.');
  const d = p.length - 1;
  const found = factorsOf(p, n);
  const size = BigInt(n) ** BigInt(d);
  const field = countOf(found) === 1;
  const rest = (q) => text(divide(q, p, n)[1], x);
  const steps = [
    say(`Every polynomial leaves a rest with a degree below ${d}, divided by ${text(p, x)}. That makes ${n}^${d} = ${size} members.`),
    say(`Calculate with ${text(powerOf(d), x)} = ${rest(powerOf(d))}.`),
  ];
  if (field) {
    steps.push(say(`${text(p, x)} is irreducible. So every rest except 0 shares no factor with it, and has a partner that makes 1.`));
  } else {
    const [[a]] = found;
    const [b] = divide(p, a, n);
    steps.push(say(`${text(p, x)} = (${text(a, x)}) * (${text(b, x)}). So these two make 0, though neither of them is 0.`));
  }
  const out = [['word', field ? 'a field' : 'not a field'], steps, `It has ${size} members.`];
  if (size > BigInt(MAX_TABLE)) return out;
  const members = allBelow(n, d).map(trim).slice(1);
  const rows = members.map((a) => [text(a, x), ...members.map((b) => rest(mul(a, b, n)))]);
  return [...out, { head: ['*', ...members.map((b) => text(b, x))], rows }];
}

export function restInverse(g, p, n, x) {
  fits(p, g);
  primeClock(n, TO_DIVIDE);
  if (p.length < 2) throw new MathDomainError('The polynomial that you divide by needs a degree of 1 or more.');
  const [, start] = divide(g, p, n);
  let [a, b, u, v] = [p, start, [0], [1]]; // v * g leaves the rest b
  const steps = [];
  while (!isZero(b)) {
    const [q, r] = divide(a, b, n);
    steps.push(say(`${text(a, x)} = (${text(q, x)}) * (${text(b, x)}) + ${text(r, x)}`));
    [a, b, u, v] = [b, r, v, add(u, mul(q, v, n), n, -1)];
  }
  if (a.length > 1) throw new MathDomainError(`${text(start, x)} has no inverse here, because both share the factor ${text(monic(a, n), x)}.`);
  const [, out] = divide(mul(u, [inverse(a[0], n)], n), p, n);
  steps.push(say(`Going back up: (${text(out, x)}) * (${text(start, x)}) leaves the rest 1.`));
  return [text(out, x), steps, ''];
}
