/**
 * The math behind encryption, step by step, with numbers small enough to
 * follow. Mirrors src/sparkquill/mathkit/locks.py. These tools are for
 * learning: they show every secret number, so they protect nothing. Every
 * function that is exported gives back [value, steps, note, table], and all
 * numbers are BigInt.
 */
import { MathDomainError, MathLimitError } from '../errors.js';
import { is } from './data.js';
import { intRoot } from './expr.js';
import * as nt from './numbers.js';
import { absBig, bitLength, gcdBig, modBig } from './rational.js';
import { MAX_ROWS, NO_SOLUTION, built, times, w, withRest } from './wholes.js';

const MAX_TRIES = 200_000; // so many steps are tried one after the other
const LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
const MANY = ['word', 'probably prime'];
const NOT_PRIME = ['word', 'composite'];
const FAR = ['word', 'O'];
const FAR_NOTE = 'O is the point at infinity, the zero of this addition.';
const upTo = (n, make) => Array.from({ length: n }, (_, i) => make(i));
const max = (...ns) => ns.reduce((a, b) => (b > a ? b : a));
const min = (...ns) => ns.reduce((a, b) => (b < a ? b : a));

function needPrime(p, least = 2n) {
  const fine = nt.isPrime(p);
  if (p < least || !fine) throw new MathDomainError(`${p} isn't a prime${fine ? ` from ${least} up` : ''}.`);
}

function needSmall(n, most, what = 'The modulus') {
  if (n > most) throw new MathLimitError(`${what} can be at most ${most}.`);
}

// --- secret messages --------------------------------------------------------

/** Compare the binary digits of two numbers. */
export function xor(a, b) {
  if (min(a, b) < 0n) throw new MathDomainError('The numbers have to be 0 or more.');
  needSmall(max(a, b), 2n ** 64n, 'The numbers');
  const out = a ^ b;
  const size = bitLength(max(a, b, 1n));
  const steps = [
    ['Write both numbers with binary digits, one below the other.'],
    ['Compare them place by place. Two different digits give 1, and two equal ones give 0.'],
  ];
  const rows = [a, b, out].map((n) => [String(n), n.toString(2).padStart(size, '0')]);
  return [out, steps, `The same again with ${b} brings back ${a}.`, { head: ['Number', 'Binary'], rows }];
}

/** What the rule a x + b makes of the alphabet, and the rule that goes back. */
export function affine(a, b) {
  const back = nt.modInverse(a, 26n);
  const rest = modBig(-back * b, 26n);
  const steps = [
    ['A is 0, B is 1, up to Z, which is 25. Only the rest for 26 counts.'],
    [`${back} undoes multiplying by ${a}, because ${a}*${back} leaves the rest 1 for 26.`],
    [`To go back, take away ${b}, and multiply by ${back}. That's ${back}x + ${rest}.`],
  ];
  const rows = upTo(26, (x) => [LETTERS[x], LETTERS[Number(modBig(a * BigInt(x) + b, 26n))]]);
  return [[back, rest], steps, 'This is the rule that goes back, modulo 26.', { head: ['Letter', 'Becomes'], rows }];
}

// --- is it a prime? ---------------------------------------------------------

function tested(n, a, least) {
  if (n < least || n % 2n === 0n) throw new MathDomainError(`This tests odd numbers from ${least} up.`);
  if (a <= 1n || a >= n - 1n) throw new MathDomainError(`Take a number from 2 to ${n - 2n} for the test.`);
}

export function fermatTest(n, a = 2n) {
  tested(n, a, 5n);
  const r = nt.powerMod(a, n - 1n, n);
  const steps = [[`If ${n} is a prime, then ${a}^${n - 1n} leaves the rest 1. That's Fermat's little theorem.`], [`It leaves the rest ${r}.`]];
  if (r !== 1n) return [NOT_PRIME, steps, `So ${n} isn't a prime, although this doesn't show a divisor.`];
  return [MANY, steps, 'Some composite numbers pass this test, too.'];
}

export function millerRabin(n, a = 2n) {
  tested(n, a, 5n);
  let [s, d] = [0, n - 1n];
  for (; d % 2n === 0n; d /= 2n) s += 1;
  const row = [nt.powerMod(a, d, n)];
  while (row.length < s) row.push((row.at(-1) * row.at(-1)) % n);
  const steps = [['Take out the factors 2.', is(w(n - 1n), times(built([[2n, s]]), w(d)))], [`Start with ${a}^${d}, and square the rest again and again.`]];
  const table = { head: ['Exponent', 'Rest'], rows: row.map((v, k) => [String(d * 2n ** BigInt(k)), String(v)]).slice(0, MAX_ROWS) };
  if (row[0] === 1n || row.includes(n - 1n)) {
    steps.push([`The row ${row[0] === 1n ? 'starts with 1' : `comes to ${n - 1n}, and that is -1`}. That's how a prime behaves.`]);
    return [MANY, steps, 'A composite number passes for at most 1 in 4 choices of the second number.', table];
  }
  if (row.includes(1n)) {
    const root = row[row.indexOf(1n) - 1];
    steps.push([`${root}^2 leaves the rest 1, but ${root} is neither 1 nor -1. For a prime, that can't happen.`]);
  } else steps.push([`The row never comes to ${n - 1n}, which is -1. For a prime, it would have to, or start with 1.`]);
  return [NOT_PRIME, steps, `So ${n} isn't a prime.`, table];
}

// --- powers that are hard to undo -------------------------------------------

/** The smallest x for which g^x leaves the same rest as h. */
export function discreteLog(g, big, n) {
  const size = nt.orderMod(g, n);
  const h = modBig(big, n);
  const rows = [];
  let now = 1n;
  for (let x = 0n; x < min(size, BigInt(MAX_TRIES)); x += 1n) {
    if (x && rows.length < MAX_ROWS) rows.push([String(x), String(now)]);
    if (now === h) {
      const steps = [[`Multiply by ${g} again and again, and keep the rest for ${n}, until ${h} comes up.`]];
      return [x, steps, `It comes up again every ${size} steps.`, rows.length ? { head: ['Exponent', 'Rest'], rows } : null];
    }
    now = modBig(now * g, n);
  }
  if (size > MAX_TRIES) throw new MathLimitError(`The first ${MAX_TRIES} exponents don't work, and there are ${size}. That's why it's a good lock.`);
  return [NO_SOLUTION, [[`The powers of ${g} go around after ${size} steps, and ${h} isn't one of them.`]]];
}

/** How two people agree on a key in public. */
export function diffie(g, p, a, b) {
  if (p < 3n || min(a, b) < 1n) throw new MathDomainError('The modulus must be 3 or more, and the secrets 1 or more.');
  const [one, two] = [nt.powerMod(g, a, p), nt.powerMod(g, b, p)];
  const key = nt.powerMod(two, a, p);
  const steps = [
    [`Everybody may know ${g} and ${p}. One person keeps ${a} secret, the other one ${b}.`],
    [`They send ${g}^${a} and ${g}^${b}, but only the rests for ${p}: ${one} and ${two}.`],
    [`Each one takes what came to the power of their own secret: ${two}^${a} and ${one}^${b}. Both leave the rest ${key}.`],
  ];
  const rows = [
    [a, one, two, key],
    [b, two, one, key],
  ].map((r) => r.map(String));
  return [key, steps, `It's ${g}^(${a}*${b}) for both of them.`, { head: ['Secret', 'Sends', 'Gets', 'Key'], rows }];
}

/** The number n = p q for everybody, and the secret exponent. */
export function rsa(p, q, e) {
  needPrime(p);
  needPrime(q);
  if (p === q) throw new MathDomainError('Take two different primes.');
  const [n, size] = [p * q, (p - 1n) * (q - 1n)];
  if (e < 2n || gcdBig(e, size) > 1n) throw new MathDomainError(`The exponent has to be 2 or more, and coprime to ${size}.`);
  const d = nt.modInverse(e, size);
  const steps = [
    ['Multiply the primes. Everybody may know the result.', is(w(n), ['mul', w(p), w(q)])],
    [`Count the numbers that are coprime to ${n}: ${p - 1n}*${q - 1n} = ${size}. Keep it secret.`],
    [`Find the number that undoes multiplying by ${e}, modulo ${size}. It's ${d}.`, withRest(e * d, size)],
  ];
  return [[n, d], steps, `Lock a message m with m^${e} mod ${n}, and open it with the power ${d}.`];
}

// --- squares on a clock -----------------------------------------------------

/** 1 if a is a square modulo p, -1 if it isn't, and 0 for a multiple of p. */
export function legendre(a, p) {
  needPrime(p, 3n);
  const half = (p - 1n) / 2n;
  const r = nt.powerMod(a, half, p);
  const out = r === p - 1n ? -1n : r;
  const said = out ? `So ${a} ${out === 1n ? 'is' : 'is not'} a square modulo ${p}.` : `${a} is a multiple of ${p}.`;
  return [out, [[`Take ${a} to the power of half of ${p - 1n}: ${a}^${half} leaves the rest ${r}${out < 0n ? ', and that is -1' : ''}.`]], said];
}

/** Every x from 0 to n - 1 with a square that leaves the same rest as a. */
export function squareRoots(a, n) {
  if (n < 1n) throw new MathDomainError('The modulus must be 1 or more.');
  needSmall(n, 100_000n);
  const found = [];
  for (let x = 0n; x < n; x += 1n) if ((x * x - a) % n === 0n) found.push(x);
  if (found.length > 60) throw new MathLimitError('There are more than 60 solutions.');
  const none = `No square of a number from 0 to ${n / 2n} leaves the rest ${modBig(a, n)} for ${n}, and the others only repeat these squares.`;
  if (!found.length) return [NO_SOLUTION, [[none]]];
  return [found, [[`Try the numbers from 0 to ${n / 2n}. The other half has the same squares, because x and ${n} - x are the same apart from the sign.`]]];
}

/** The rests that the squares leave, without 0. */
export function squareRests(n) {
  if (n < 2n) throw new MathDomainError('The modulus must be 2 or more.');
  needSmall(n, 200n);
  const squares = upTo(Number(n) - 1, (i) => Number((BigInt(i + 1) * BigInt(i + 1)) % n));
  const out = [...new Set(squares)].filter(Boolean).sort((a, b) => a - b);
  const how = `Square the numbers from 1 to ${n / 2n}, and keep the rests for ${n}. The other half only repeats them.`;
  return [out.map(BigInt), [[how]], `${out.length} of the ${n - 1n} rests are squares.`];
}

// --- splitting numbers ------------------------------------------------------

/** Split an odd number as a difference of two squares. */
export function fermatSplit(n) {
  if (n < 3n || n % 2n === 0n) throw new MathDomainError('This splits odd numbers from 3 up.');
  const rows = [];
  const first = intRoot(n - 1n, 2) + 1n;
  for (let x = first; x < first + BigInt(MAX_TRIES); x += 1n) {
    const gap = x * x - n;
    const y = intRoot(gap, 2);
    const fits = y * y === gap;
    if (rows.length < MAX_ROWS) rows.push([String(x), String(gap), fits ? `${y}^2` : 'no square']);
    if (fits) {
      const bracket = (last) => ['group', '(', ')', ['add', w(x), last]];
      const steps = [
        [`Look for a square that is ${n} more than another square. Start with the first one from ${n} up.`],
        [`${x}^2 - ${n} = ${gap} is the square of ${y}.`, is(w(n), ['mul', bracket(['neg', w(y)]), bracket(w(y))])],
      ];
      const note = x - y === 1n ? `${n} is a prime, so there's no better way.` : '';
      return [[x - y, x + y], steps, note, { head: ['x', `x^2 - ${n}`, 'Square?'], rows }];
    }
  }
  throw new MathLimitError(`The first ${MAX_TRIES} tries don't work. The two factors are too far apart.`);
}

/** Pollard's rho method: a runner and one who is twice as fast. */
export function rho(n, c = 1n) {
  if (n < 4n) throw new MathDomainError('This splits numbers from 4 up.');
  if (nt.isPrime(n)) throw new MathDomainError(`${n} is a prime, so it can't be split.`);
  const next = (x) => modBig(x * x + c, n);
  let [slow, fast] = [2n, 2n];
  const rows = [];
  for (let i = 0; i < MAX_TRIES; i += 1) {
    slow = next(slow);
    fast = next(next(fast));
    const g = gcdBig(absBig(slow - fast), n);
    if (rows.length < MAX_ROWS) rows.push([slow, fast, g].map(String));
    if (g === n) throw new MathDomainError(`Both runners meet without a factor. Try another number than ${c} at the end.`);
    if (g > 1n) {
      const steps = [
        [`Two runners start at 2. In each step, a number x becomes x^2 + ${c}, and only the rest for ${n} counts. The second one takes two steps at a time.`],
        [`After each step, take the gcd of their difference and ${n}. As soon as it's more than 1, it's a factor.`, is(w(n), ['mul', w(g), w(n / g)])],
      ];
      return [g, steps, '', { head: ['Slow', 'Fast', 'gcd'], rows }];
    }
  }
  throw new MathLimitError(`The first ${MAX_TRIES} steps don't work.`);
}

// --- curves and fields ------------------------------------------------------

function needCurve(a, b, p) {
  needPrime(p, 5n);
  if ((4n * a ** 3n + 27n * b * b) % p === 0n) throw new MathDomainError("This curve has a corner or crosses itself, so points can't be added on it.");
}

const fitsCurve = (a, b, p, x, y) => (y * y - x ** 3n - a * x - b) % p === 0n;

function onCurve(a, b, p, [x, y]) {
  if (!fitsCurve(a, b, p, x, y)) throw new MathDomainError(`(${x}, ${y}) isn't on the curve.`);
  return [modBig(x, p), modBig(y, p)];
}

const samePoint = (one, two) => one[0] === two[0] && one[1] === two[1];

/** Two points added. Null stands for the point at infinity. */
function sum(a, p, one, two) {
  if (!one || !two) return one || two;
  const [[x1, y1], [x2, y2]] = [one, two];
  if (x1 === x2 && (y1 + y2) % p === 0n) return null;
  const m = samePoint(one, two) ? (3n * x1 * x1 + a) * nt.modInverse(2n * y1, p) : (y2 - y1) * nt.modInverse(x2 - x1, p);
  const x = modBig(m * m - x1 - x2, p);
  return [x, modBig(m * (x1 - x) - y1, p)];
}

export function curvePoints(a, b, p) {
  needCurve(a, b, p);
  needSmall(p, 200n);
  const all = upTo(Number(p), BigInt);
  const found = all.flatMap((x) => all.filter((y) => fitsCurve(a, b, p, x, y)).map((y) => [x, y]));
  const how = `For each x from 0 to ${p - 1n}, take the rest of x^3 + ${a}x + ${b} for ${p}, and look for every y with this square.`;
  return [found, [[how]], `With the point at infinity, there are ${found.length + 1}.`];
}

export function curveAdd(a, b, p, first, second) {
  needCurve(a, b, p);
  const [one, two] = [onCurve(a, b, p, first), onCurve(a, b, p, second)];
  const out = sum(a, p, one, two);
  if (!out) return [FAR, [['The two points lie right above each other, so the line through them meets the curve nowhere else.']], FAR_NOTE];
  const [[x1, y1], [x2, y2]] = [one, two];
  const twice = samePoint(one, two);
  const [top, under] = (twice ? [3n * x1 * x1 + a, 2n * y1] : [y2 - y1, x2 - x1]).map((v) => modBig(v, p));
  const back = nt.modInverse(under, p);
  const m = (top * back) % p;
  const how = twice
    ? `It's the same point twice, so take the tangent. Its slope is (3x^2 + ${a})/(2y), and that is ${top}/${under}`
    : `The slope of the line through both points is ${top}/${under}`;
  const steps = [
    [`${how}, modulo ${p}. ${back} undoes ${under}, so the slope is ${m}.`],
    [`x = ${m}^2 - ${x1} - ${x2}, with the rest ${out[0]}.`],
    [`y = ${m}*(${x1} - ${out[0]}) - ${y1}, with the rest ${out[1]}.`],
  ];
  return [out, steps];
}

/** A point added to itself again and again. */
export function curveTimes(a, b, p, given, k) {
  needCurve(a, b, p);
  const point = onCurve(a, b, p, given);
  if (k < 0n) throw new MathDomainError('Take a number from 0 up.');
  let [out, now] = [null, point];
  const used = [];
  for (let bit = 1n; bit <= k; bit *= 2n) {
    if (k & bit) {
      out = sum(a, p, out, now);
      used.unshift(bit);
    }
    now = sum(a, p, now, now);
  }
  const rows = [];
  let step = null;
  for (let i = 1n; i <= min(k, BigInt(MAX_ROWS)); i += 1n) {
    step = sum(a, p, step, point);
    rows.push([String(i), step ? `(${step.join(', ')})` : 'O']);
  }
  const steps = k > 1n ? [[`Double the point again and again, and add up the ones you need: ${k} = ${used.join(' + ')}.`]] : [];
  const table = rows.length ? { head: ['Times', 'Point'], rows } : null;
  return out ? [out, steps, '', table] : [FAR, steps, FAR_NOTE, table];
}

const powerOf = (k) => ['1', 'x'][k] || `x^${k}`;

/** The binary digits of a number as a polynomial. */
const asPolynomial = (n) =>
  upTo(bitLength(n), (k) => k)
    .filter((k) => (n >> BigInt(k)) & 1n)
    .reverse()
    .map(powerOf)
    .join(' + ') || '0';

/** Two rows of bits as polynomials, multiplied modulo a third one. */
export function fieldTimes(a, b, m) {
  if (m < 2n || min(a, b) < 0n) throw new MathDomainError('The modulus must be 2 or more, and the other numbers 0 or more.');
  needSmall(m, 2n ** 33n);
  const size = BigInt(bitLength(m) - 1);
  if (max(a, b) >= 2n ** size) throw new MathDomainError(`With this modulus, the numbers go from 0 to ${2n ** size - 1n}.`);
  let [out, now] = [0n, a];
  const rows = [];
  for (let k = 0; k < bitLength(b); k += 1) {
    const used = (b >> BigInt(k)) & 1n;
    rows.push([powerOf(k), asPolynomial(now), used ? 'yes' : '']);
    if (used) out ^= now;
    now <<= 1n;
    if ((now >> size) & 1n) now ^= m;
  }
  const steps = [
    [`Read the binary digits as polynomials: ${asPolynomial(a)} and ${asPolynomial(b)}. The modulus is ${asPolynomial(m)}.`],
    [`Multiply the first one by x again and again. As soon as x^${size} comes up, add the modulus, where 1 + 1 = 0.`],
    [`Add the ones that the second one needs: ${asPolynomial(out)}.`],
  ];
  const table = rows.length ? { head: ['Times', 'Gives', 'Needed'], rows } : null;
  return [out, steps, `In binary, that's ${out.toString(2).padStart(Number(size), '0')}.`, table];
}

/** The value at 0 of the polynomial through these points, modulo p. */
export function sharedSecret(p, points) {
  needPrime(p);
  const xs = points.map(([x]) => modBig(x, p));
  if (xs.includes(0n) || new Set(xs).size < xs.length) throw new MathDomainError('Each piece needs its own number, and none of them may be 0.');
  const weights = xs.map((x) => xs.filter((other) => other !== x).reduce((left, other) => modBig(left * other * nt.modInverse(other - x, p), p), 1n));
  const pieces = points.map(([, y]) => modBig(y, p));
  const all = weights.reduce((left, weight, i) => left + weight * pieces[i], 0n);
  const steps = [
    [`${xs.length} points fix one polynomial with a degree of at most ${xs.length - 1}. The secret is its value at 0.`],
    ['Each piece gets a weight that depends only on the numbers of the pieces.'],
    [`Multiply each piece by its weight, and add them up: ${all}. The rest for ${p} is ${all % p}.`],
  ];
  return [all % p, steps, '', { head: ['Number', 'Piece', 'Weight'], rows: xs.map((x, i) => [x, pieces[i], weights[i]].map(String)) }];
}
