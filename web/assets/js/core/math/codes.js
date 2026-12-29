/**
 * Finite fields, and codes that find and repair mistakes. Mirrors
 * src/sparkquill/mathkit/codes.py. Polynomials over a clock are lists of
 * numbers, the constant first, as in rings.js. A word of a code is a list of
 * numbers from a clock. A function gives back [value, steps, note, table], as
 * in rings.js.
 */
import { MathDomainError, MathLimitError, MathShapeError } from '../errors.js';
import { add, allBelow, divide, factorize, factorsOf, fits, inverse, mod, mul, primeClock, text, TO_DIVIDE, trim } from './rings.js';
import { s, say, upTo } from './symmetry.js';

const MAX_FIELD = 1024; // members of a finite field
const MAX_LENGTH = 32; // numbers in a word of a code
const MAX_WORDS = 5000; // words of a code that are written down one by one
const MAX_SENT = 12; // numbers of a word that is repaired by trying
const MAX_SHOWN = 40;
const MAX_EXPONENT = 10 ** 12;

const row = (xs) => `[${xs.join(', ')}]`;
const texts = (xs) => xs.map(String);
const isAlone = (f, n) => factorsOf(f, n).reduce((many, [, k]) => many + k, 0) === 1;
const restOf = (g, f, n) => divide(g, f, n)[1];

// --- finite fields ------------------------------------------------------------

const phi = (n) => factorize(n).reduce((left, [p]) => (left / p) * (p - 1), n);

/** The first irreducible polynomial of a degree that starts with 1. */
function firstIrreducible(p, n) {
  for (const low of allBelow(p, n)) {
    if (low[0] && isAlone([...low, 1], p)) return [...low, 1];
  }
  return null;
}

export function finiteField(q) {
  if (q < 2 || q > MAX_FIELD) throw new MathLimitError(`From 2 to ${MAX_FIELD} members.`);
  const found = factorize(q);
  if (found.length > 1) {
    const parts = found.map(([p, k]) => (k === 1 ? `${p}` : `${p}^${k}`)).join(' * ');
    return [['word', 'no field'], [say(`${q} = ${parts}. The number of members of a field is always a power of one prime number.`)], ''];
  }
  const [[p, n]] = found;
  const steps = [];
  if (n === 1) steps.push(say(`${p} is a prime number, so the clock Z_${p} is a field.`));
  else {
    const f = text(firstIrreducible(p, n), 'x');
    steps.push(say(`${q} = ${p}^${n}. Take the rests of polynomials over Z_${p} after dividing by ${f}, which is irreducible.`));
  }
  const makers = phi(q - 1);
  const left = `${s(q - 1, 'member')} ${q === 2 ? 'is' : 'are'} left`;
  steps.push(say(`Without 0, ${left}. With times, they're a clock: ${makers} of them ${makers === 1 ? 'makes' : 'make'} all others as powers.`));
  const sizes = upTo(n, (i) => i + 1).filter((d) => n % d === 0);
  steps.push(say(`The sizes of the fields inside: ${sizes.map((d) => p ** d).join(', ')}. There's one for each divisor of ${n}.`));
  return [['word', 'a field'], steps, `Every field with ${q} members is this one with other names.`];
}

function smallRing(f, n) {
  primeClock(n, TO_DIVIDE);
  if (f.length < 2) throw new MathDomainError('The polynomial that you divide by needs a degree of 1 or more.');
  return n ** (f.length - 1);
}

export function powerTable(g, f, n, x) {
  fits(f, g);
  const size = smallRing(f, n);
  if (size > MAX_FIELD) throw new MathLimitError(`Up to ${MAX_FIELD} members.`);
  const start = restOf(g, f, n);
  let here = start;
  const seen = new Set();
  const rows = [];
  let k = 1;
  for (; here.join() !== '1'; k += 1) {
    if (seen.has(here.join())) throw new MathDomainError(`No power of ${text(start, x)} is 1, because it has no inverse here.`);
    seen.add(here.join());
    rows.push([`${k}`, text(here, x)]);
    here = restOf(mul(here, start, n), f, n);
  }
  rows.push([`${k}`, '1']);
  const steps = [];
  if (isAlone(f, n)) {
    steps.push(say(`The rests are a field with ${size} members, so every order divides ${size - 1}.`));
    const all = `${k} = ${size - 1}: the powers are all members except 0.`;
    steps.push(say(k === size - 1 ? all : `${size - 1} / ${k} = ${(size - 1) / k}, so the powers are only a part of the field.`));
  } else {
    steps.push(say(`${text(f, x)} isn't irreducible, so the rests aren't a field. But ${text(start, x)} has an inverse, and some power is 1.`));
  }
  return [`${k}`, steps, '', { head: ['Power', 'Rest'], rows: rows.slice(0, MAX_SHOWN) }];
}

function raise(g, k, f, n) {
  let [out, base] = [restOf([1], f, n), restOf(g, f, n)];
  for (let left = k; left; left = Math.floor(left / 2)) {
    if (left % 2) out = restOf(mul(out, base, n), f, n);
    base = restOf(mul(base, base, n), f, n);
  }
  return out;
}

export function restPower(g, k, f, n, x) {
  fits(f, g);
  smallRing(f, n);
  if (k < 0 || k > MAX_EXPONENT) throw new MathLimitError(`The exponent can go from 0 to ${MAX_EXPONENT} here.`);
  const [steps, parts] = [[], []];
  let here = restOf(g, f, n);
  for (let at = 1; at <= k; at *= 2) {
    if (Math.floor(k / at) % 2) parts.unshift(at);
    steps.push(say(`Power ${at}: ${text(here, x)}`));
    here = restOf(mul(here, here, n), f, n);
  }
  if (parts.length > 1) steps.push(say(`${k} = ${parts.join(' + ')}. Multiply these powers, and take the rest.`));
  return [text(raise(g, k, f, n), x), steps, 'Square again and again. Each line is the square of the one before.'];
}

/** The polynomial over the clock that has this member as a zero, found from its powers with exponents p, p^2 and so on. */
export function smallestPolynomial(g, f, n, x) {
  fits(f, g);
  smallRing(f, n);
  if (!isAlone(f, n)) throw new MathDomainError(`${text(f, x)} isn't irreducible, so the rests aren't a field.`);
  const twins = [restOf(g, f, n)];
  for (;;) {
    const after = raise(twins.at(-1), n, f, n);
    if (after.join() === twins[0].join()) break;
    twins.push(after);
  }
  let made = [[1]]; // a polynomial whose numbers are rests, the constant first
  for (const c of twins) {
    const minus = c.map((v) => mod(-v, n));
    const old = made;
    made = upTo(old.length + 1, (i) => add(old[i - 1] ?? [0], old[i] ? restOf(mul(old[i], minus, n), f, n) : [0], n));
  }
  const t = x === 't' ? 'x' : 't';
  const which = twins.length === 1 ? 'this member' : `these ${twins.length} members`;
  const steps = [
    say(`Take the power ${n} again and again: ${twins.map((c) => text(c, x)).join(', ')}. Then it starts again.`),
    say(`Multiply ${t} - a for ${which} a. All ${x} cancel, and numbers from Z_${n} are left.`),
  ];
  const out = trim(made.map((c) => c[0]));
  return [text(out, t), steps, `Its degree is ${twins.length}, a divisor of ${f.length - 1}.`];
}

// --- words with mistakes ------------------------------------------------------

function wordOf(xs, n = 0) {
  if (xs.length > MAX_LENGTH) throw new MathLimitError(`Up to ${MAX_LENGTH} numbers in a word.`);
  return n ? xs.map((v) => mod(v, n)) : xs;
}

export function hamming(a, b) {
  if (a.length !== b.length) throw new MathShapeError('Both words need the same length.');
  wordOf(a);
  const places = upTo(a.length, (i) => i + 1).filter((i) => a[i - 1] !== b[i - 1]);
  const where = `They differ at ${places.length === 1 ? 'place' : 'the places'} ${places.join(', ')}.`;
  return [`${places.length}`, [say(places.length ? where : 'They are the same.')], ''];
}

/** The rows that are left when each one starts with a 1 of its own. */
function stairs(given, n) {
  let [rows, out] = [given, []];
  for (let c = 0; c < given[0].length; c += 1) {
    const at = rows.findIndex((r) => r[c]);
    if (at < 0) continue;
    const turn = inverse(rows[at][c], n);
    const lead = rows[at].map((v) => (v * turn) % n);
    const clear = (r) => r.map((v, i) => mod(v - r[c] * lead[i], n));
    rows = rows.filter((_, i) => i !== at).map(clear);
    out = [...out.map(clear), lead];
  }
  return out;
}

/** How many words of the code have which number of places that aren't 0. */
function weigh(rows, n) {
  if (n ** rows.length > MAX_WORDS) throw new MathLimitError(`This code has more than ${MAX_WORDS} words.`);
  const many = Array(rows[0].length + 1).fill(0);
  let words = [Array(rows[0].length).fill(0)];
  for (const r of rows) words = words.flatMap((w) => upTo(n, (k) => w.map((v, i) => (v + k * r[i]) % n)));
  for (const w of words) many[w.filter(Boolean).length] += 1;
  return many;
}

const NUMBERS = 'The numbers are the length, how many numbers you can choose freely, and the smallest distance.';

function aboutCode(length, rows, n, steps) {
  const many = weigh(rows, n);
  const d = many.findIndex((m, w) => w && m);
  const table = { head: ["Places that aren't 0", 'Words'], rows: many.map((m, w) => [`${w}`, `${m}`]).filter(([, m]) => m !== '0') };
  const all = [
    ...steps,
    say(`The code has ${n}^${rows.length} = ${n ** rows.length} words.`),
    say(`The smallest number of places that aren't 0 in a word is ${d}, so two different words differ in at least ${d} places.`),
    say(`It notices up to ${s(d - 1, 'mistake')}, and it can repair ${d > 2 ? s(Math.floor((d - 1) / 2), 'mistake') : 'none'}.`),
  ];
  return [texts([length, rows.length, d]), all, NUMBERS, table];
}

export function code(given, n) {
  primeClock(n, TO_DIVIDE);
  const rows = given.map((r) => wordOf(r, n));
  const free = stairs(rows, n);
  if (!free.length) throw new MathDomainError('All rows are 0, so the code has only one word.');
  const fewer = say(`Only ${free.length} of the ${rows.length} rows are needed. The others are mixes of them.`);
  return aboutCode(rows[0].length, free, n, free.length === rows.length ? [] : [fewer]);
}

export function cyclicCode(g, length, n, x) {
  fits(g);
  primeClock(n, TO_DIVIDE);
  if (length < 1 || length > MAX_LENGTH) throw new MathLimitError(`The length can go from 1 to ${MAX_LENGTH}.`);
  if (g.join() === '0') throw new MathDomainError("You can't divide by zero.");
  const whole = upTo(length + 1, (i) => (i === length ? 1 : i ? 0 : n - 1));
  const [h, r] = divide(whole, g, n);
  if (r.join() !== '0') {
    throw new MathDomainError(`${text(g, x)} doesn't divide ${text(whole, x)}. The rest is ${text(r, x)}.`, {
      hint: 'Factors of x^n - 1 make codes of length n: factormod(x^7 - 1, Z_2).',
    });
  }
  const k = length - g.length + 1;
  if (k < 1) throw new MathDomainError('This polynomial leaves nothing to choose, so the code has only one word.');
  const rows = upTo(k, (i) => [...Array(i).fill(0), ...g, ...Array(k - 1 - i).fill(0)]);
  return aboutCode(length, rows, n, [
    say(`${text(whole, x)} = (${text(g, x)}) * (${text(h, x)}) over Z_${n}.`),
    say(`The words are the multiples of ${text(g, x)}, with ${k} numbers to choose.`),
  ]);
}

function bits(xs) {
  if (xs.some((v) => v !== 0 && v !== 1)) throw new MathDomainError('This needs a list of zeros and ones.');
}

const placesOf = (j, length) => upTo(length, (i) => i + 1).filter((i) => (i >> j) & 1);
const isOdd = (word, places) => places.reduce((sum, i) => sum + word[i - 1], 0) % 2;

/** Hamming's code: the places 1, 2, 4, 8 and so on are checks, and the data goes into the others. */
export function checkBits(data) {
  bits(data);
  let r = 2;
  while (2 ** r < data.length + r + 1) r += 1;
  const length = data.length + r;
  if (length > MAX_LENGTH - 1) throw new MathLimitError(`Up to ${MAX_LENGTH - 1} bits in all.`);
  const free = upTo(length, (i) => i + 1).filter((i) => i & (i - 1));
  const word = Array(length).fill(0);
  free.forEach((i, at) => {
    word[i - 1] = data[at];
  });
  const steps = [say(`The data goes to the places ${free.join(', ')}.`)];
  for (let j = 0; j < r; j += 1) {
    const places = placesOf(j, length);
    word[2 ** j - 1] = isOdd(word, places);
    steps.push(say(`Check ${2 ** j}: the places ${places.join(', ')} need an even number of ones, so place ${2 ** j} is ${word[2 ** j - 1]}.`));
  }
  return [texts(word), steps, 'One flipped bit can be found and repaired.'];
}

export function repairBits(word) {
  bits(word);
  if (word.length < 3 || word.length > MAX_LENGTH - 1) throw new MathLimitError(`From 3 to ${MAX_LENGTH - 1} bits.`);
  const [steps, wrong] = [[], []];
  for (let j = 0; 2 ** j <= word.length; j += 1) {
    const places = placesOf(j, word.length);
    const odd = isOdd(word, places);
    if (odd) wrong.push(2 ** j);
    const what = `have an ${odd ? 'odd' : 'even'} number of ones${odd ? ', so something is wrong' : ''}`;
    steps.push(say(`Check ${2 ** j}: the places ${places.join(', ')} ${what}.`));
  }
  const at = wrong.reduce((a, b) => a + b, 0);
  if (!at) return [texts(word), [...steps, say('All checks are fine.')], 'Nothing to repair.'];
  const sum = wrong.join(' + ');
  if (at > word.length) {
    return [['word', 'more than one mistake'], [...steps, say(`${sum} = ${at}, and there's no such place.`)], ''];
  }
  const fixed = word.map((v, i) => (i + 1 === at ? 1 - v : v));
  const last = say(`Add the failed checks: ${sum}${wrong.length > 1 ? ` = ${at}` : ''}. So place ${at} is wrong. Flip it.`);
  return [texts(fixed), [...steps, last], "That's right if only one bit was flipped."];
}

const valueAt = (p, a, n) => p.reduceRight((v, c) => (v * a + c) % n, 0);

export function reedSolomon(given, length, n) {
  primeClock(n, TO_DIVIDE);
  const message = wordOf(given, n);
  const k = message.length;
  const most = Math.min(n, MAX_LENGTH);
  if (length < k || length > most) {
    throw new MathDomainError(`The length has to be from ${k} to ${most} here.`, {
      hint: 'You need at least as many numbers as in the message, and the clock has to have enough places.',
    });
  }
  const p = trim(message);
  const sent = upTo(length, (i) => valueAt(p, i, n));
  const extra = length - k;
  const steps = [say(`The message is a polynomial, the constant first: ${text(p, 'x')}.`), say(`Send its values at 0 to ${length - 1}: ${row(sent)}.`)];
  const note = `Any ${k} of the ${length} numbers are enough. So ${extra} may get lost, or ${Math.floor(extra / 2)} may be wrong.`;
  return [texts(sent), steps, note];
}

/** The polynomial of the smallest degree through points with different places. */
function through(points, n) {
  let out = [0];
  for (const [a, v] of points) {
    let [piece, below] = [[v], 1];
    for (const [b] of points) {
      if (b !== a) [piece, below] = [mul(piece, [mod(-b, n), 1], n), mod(below * (a - b), n)];
    }
    out = add(out, mul(piece, [inverse(below, n)], n), n);
  }
  return out;
}

/** Every choice of k of the things, the first ones first. */
function* choices(things, k, from = 0) {
  if (!k) yield [];
  else {
    for (let i = from; i <= things.length - k; i += 1) {
      for (const rest of choices(things, k - 1, i + 1)) yield [things[i], ...rest];
    }
  }
}

export function rsRepair(given, k, n) {
  primeClock(n, TO_DIVIDE);
  const got = wordOf(given, n);
  const size = got.length;
  const most = Math.min(n, MAX_SENT);
  if (size > most) throw new MathLimitError(`Up to ${most} numbers here.`);
  if (k < 1 || k > size) throw new MathDomainError(`The message has from 1 to ${size} numbers here.`);
  const may = Math.floor((size - k) / 2);
  const points = got.map((v, i) => [i, v]);
  for (const some of choices(points, k)) {
    const p = through(some, n);
    const right = upTo(size, (i) => valueAt(p, i, n));
    const wrong = upTo(size, (i) => i).filter((i) => right[i] !== got[i]);
    if (wrong.length <= may) {
      const steps = [
        say(`Look for a polynomial of degree ${k - 1} or less that has all these values, except for ${may} at most.`),
        say(`${text(p, 'x')} has ${wrong.length ? `${size - wrong.length} of the ${size}` : 'all of them'}.`),
      ];
      const which = wrong.length === 1 ? 'was the value' : 'were the values';
      if (wrong.length) steps.push(say(`Wrong ${which} at ${wrong.join(', ')}. Right is ${row(right)}.`));
      const note = "This is the message, the constant first. There can't be a second one that fits so well.";
      return [texts(upTo(k, (i) => p[i] ?? 0)), steps, note];
    }
  }
  return [['word', 'too many mistakes'], [say(`No polynomial of degree ${k - 1} or less has ${size - may} of these ${size} values.`)], ''];
}
