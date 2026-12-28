/**
 * Whole numbers step by step: divisors, primes, the numbers on a clock, and
 * check digits. Mirrors src/sparkquill/mathkit/wholes.py. The plain
 * calculations are in numbers.js. The functions for the tools give back
 * [value, steps, note, table], and all numbers are BigInt.
 */
import { MathDomainError, MathLimitError } from '../errors.js';
import { is, plus } from './data.js';
import { intRoot } from './expr.js';
import * as nt from './numbers.js';
import { absBig, bitLength, floorDiv, gcdBig, modBig } from './rational.js';

export const MAX_ROWS = 40; // longer tables and lists of steps are cut off
const MAX_LISTED = 60; // so many solutions or pairs are shown one by one
const MAX_SIEVE = 5_000_000;
export const NO_SOLUTION = ['word', 'no solution'];
const ONE = ['num', '1'];

export const w = (n) => (n >= 0n ? ['num', String(n)] : ['neg', ['num', String(-n)]]);
const upTo = (n, make) => Array.from({ length: n }, (_, i) => make(i));
const total = (vs) => vs.reduce((a, b) => a + b, 0n);
const product = (vs) => vs.reduce((a, b) => a * b, 1n);

export function times(...trees) {
  const rest = trees.filter((t) => !(t[0] === 'num' && t[1] === '1'));
  if (!rest.length) return ONE;
  return rest.length === 1 ? rest[0] : ['mul', ...rest];
}

const powerTree = (p, k) => (k === 1 ? w(p) : ['pow', w(p), w(BigInt(k))]);
export const built = (parts) => times(...parts.map(([p, k]) => powerTree(p, k)));

/** s * a + t * b */
function mixed(a, s, b, t) {
  const last = ['mul', w(absBig(t)), w(b)];
  return ['add', ['mul', w(s), w(a)], t < 0n ? ['neg', last] : last];
}

/** a = q * b + r */
export function withRest(a, b) {
  const [q, r] = [floorDiv(a, b), modBig(a, b)];
  const part = ['mul', w(q), w(b)];
  return is(w(a), r ? ['add', part, w(r)] : part);
}

const several = (ns) => (ns.length > 1 ? `${ns.slice(0, -1).join(', ')} and ${ns.at(-1)}` : String(ns[0]));

// --- dividing ---------------------------------------------------------------

/** What's left over when you divide a by n. */
export function rest(a, n) {
  if (!n) throw new MathDomainError("You can't divide by 0.");
  const how = a >= 0n ? `Take away ${absBig(n)} as often as it fits.` : `Look for the largest multiple of ${absBig(n)} that isn't above ${a}.`;
  return [modBig(a, n), [[how, withRest(a, n)]]];
}

function euclid(a, b) {
  const steps = [];
  while (b) {
    const r = modBig(a, b);
    steps.push([`Divide ${a} by ${b}. ${r ? `The rest is ${r}.` : 'Nothing is left over.'}`, withRest(a, b)]);
    [a, b] = [b, r];
  }
  return steps.slice(0, MAX_ROWS);
}

/** The largest common divisor, by Euclid's algorithm. */
export function common(ns) {
  let [out, ...more] = ns.map(absBig); // prettier-ignore
  const steps = [];
  for (const n of more) {
    const [low, high] = out < n ? [out, n] : [n, out];
    out = gcdBig(low, high);
    if (low) steps.push(...euclid(high, low), [`The last number you divided by is the largest one that divides both ${high} and ${low}: ${out}.`]);
  }
  return [out, steps.slice(0, MAX_ROWS)];
}

/** The smallest common multiple. */
export function multiple(ns) {
  let [out, ...more] = ns.map(absBig); // prettier-ignore
  const steps = [];
  for (const n of more) {
    if (!out || !n) return [0n, []];
    const [g, before] = [gcdBig(out, n), out];
    out = (out / g) * n;
    const both = ['mul', w(before), w(n)];
    const how = g > 1n ? `${before} and ${n} share ${g}, so divide their product by it.` : `${before} and ${n} share no factor above 1, so multiply them.`;
    steps.push([how, is(g > 1n ? ['div', both, w(g)] : both, w(out))]);
  }
  return [out, steps];
}

/** The largest common divisor as a sum of multiples of a and b. */
export function mix(a, b) {
  const [g, s, t] = nt.egcd(a, b);
  const rows = [
    [a, 1n, 0n],
    [b, 0n, 1n],
  ];
  const steps = [];
  while (rows.at(-1)[0] && rows.length < MAX_ROWS) {
    const [one, two] = rows.slice(-2);
    const q = floorDiv(one[0], two[0]);
    steps.push([`Take ${q === 1n ? '' : `${q} times `}the row of ${two[0]} away from the row of ${one[0]}.`, withRest(one[0], two[0])]);
    rows.push(one.map((x, i) => x - q * two[i]));
  }
  if (g) steps.push(['The row above the 0 has the answer.', is(w(g), mixed(a, s, b, t))]);
  const table = b ? { head: ['Number', `times ${a}`, `times ${b}`], rows: rows.map((row) => row.map(String)) } : null;
  return [[g, s, t], steps, `${g} = ${s}*${a} ${t < 0n ? '-' : '+'} ${absBig(t)}*${b}`, table];
}

/** A number with the digits of another base. */
export function digits(n, base) {
  const out = nt.toBase(n, base);
  const steps = [];
  let left = absBig(n);
  while (left && steps.length < MAX_ROWS) {
    const r = left % base;
    steps.push([`Divide ${left} by ${base}. The rest is ${r}${r > 9n ? `, and that is the digit ${nt.toBase(r, base)}` : ''}.`, withRest(left, base)]);
    left /= base;
  }
  if (steps.length) steps.push([`Read the rests from the last one to the first one: ${out.replace(/^-/, '')}.`]);
  return [out, steps];
}

/** All the whole numbers x and y with a x + b y = c: a pair to start with, and how far to go from there. */
export function pairs(a, b, c) {
  if (!a || !b) throw new MathDomainError("The numbers in front of x and y can't be 0.");
  const g = absBig(gcdBig(a, b));
  if (c % g) return [NO_SOLUTION, [[`${g} divides both ${a} and ${b}, so it divides everything on the left side. But it doesn't divide ${c}.`]]];
  [a, b, c] = [a / g, b / g, c / g];
  const steps = g > 1n ? [[`Divide everything by ${g}: ${a}x ${b < 0n ? '-' : '+'} ${absBig(b)}y = ${c}.`]] : [];
  const [, s, t] = nt.egcd(a, b);
  steps.push([`${a} and ${b} share no factor, so some mix of them is 1.`, is(w(1n), mixed(a, s, b, t))]);
  if (c !== 1n) steps.push([`Multiply by ${c}.`, is(w(c), mixed(a, s * c, b, t * c))]);
  const go = absBig(b);
  const down = b > 0n ? a : -a;
  const x = modBig(s * c, go);
  const y = floorDiv(c - a * x, b);
  const how = `Other solutions: x goes up by ${go}, and y goes ${down > 0n ? 'down' : 'up'} by ${absBig(down)}.`;
  steps.push([`${how} The one with the smallest x from 0 up:`, is(w(c), mixed(a, x, b, y))]);
  let note = '';
  if (a > 0n && b > 0n) {
    const many = y >= 0n ? y / a + 1n : 0n;
    note = many ? `${many} of them ${many === 1n ? 'has' : 'have'} no negative number.` : 'Every solution has a negative number.';
  }
  return [
    [
      [x, go],
      [y, -down],
    ],
    steps,
    note,
  ];
}

// --- primes -----------------------------------------------------------------

const root = (n) => intRoot(n, 2);

/** Whether n is prime, and why. */
export function prime(n) {
  const out = nt.isPrime(n);
  if (n < 2n) return [out, [['Prime numbers start at 2.']]];
  const last = root(n);
  let small = 2n;
  while (small <= last && small <= 1000n && n % small) small += 1n;
  if (small <= last && small <= 1000n) return [out, [[`${small} divides it.`, is(w(n), ['mul', w(small), w(n / small)])]]];
  if (n < 4n) return [out, [[`Only 1 and ${n} divide it.`]]];
  if (n < 1_000_000n) {
    const tried = upTo(Number(last) - 1, (i) => BigInt(i + 2)).filter((p) => nt.isPrime(p));
    const listed = tried.length <= 12 ? several(tried) : `The ${tried.length} primes up to ${last}`;
    const how = `If it had a divisor, one of them would be at most ${last}, because ${last + 1n}*${last + 1n} is more than ${n}.`;
    return [out, [[`${how} ${listed} ${tried.length === 1 ? 'divides' : 'divide'} it with a rest.`]]];
  }
  const sure = 'A test with powers is certain for numbers of this size. It says that nothing divides it.';
  return [out, [[out ? sure : 'A test with powers says that something divides it, without telling what.']]];
}

function takenApart(n) {
  const parts = nt.factorize(n);
  const steps = [];
  let left = n;
  for (const [p, k] of parts) {
    if (left === p && k === 1) {
      steps.push([`${p} is prime.`]);
      break;
    }
    const after = left / p ** BigInt(k);
    const often = k < 3 ? ['once', 'twice'][k - 1] : `${k} times`;
    steps.push([`Divide ${left} by ${p} as often as it works: ${often}.`, is(w(left), times(powerTree(p, k), w(after)))]);
    left = after;
  }
  return [parts, steps];
}

/** The primes of a number, as a product. */
export function factors(n) {
  if (absBig(n) < 2n) return [w(n), []];
  const [parts, steps] = takenApart(absBig(n));
  return [n < 0n ? ['neg', built(parts)] : built(parts), steps];
}

function positive(n, what) {
  if (n < 1n) throw new MathDomainError(n ? `This needs a whole number from 1 up to ${what}.` : 'Every whole number divides 0.');
  return nt.factorize(n);
}

const apartStep = (n, parts) => (n > 1n ? [['Write it with primes.', is(w(n), built(parts))]] : []);

export function divisorCount(n) {
  const parts = positive(n, 'count the divisors');
  const many = parts.map(([, k]) => BigInt(k + 1));
  const out = product(many);
  const steps = apartStep(n, parts);
  const how = "A divisor takes each prime from 0 times up to as often as it's there. That's one choice more than the exponent.";
  if (parts.length) steps.push([how, is(times(...many.map(w)), w(out))]);
  return [out, steps];
}

export function divisorSum(n) {
  const parts = positive(n, 'add up the divisors');
  const powers = parts.map(([p, k]) => upTo(k + 1, (j) => p ** BigInt(j)));
  const out = product(powers.map(total));
  const steps = apartStep(n, parts);
  if (parts.length) {
    const sums = powers.map((row) => (row.length <= 9 ? ['add', ...row.map(w)] : w(total(row))));
    const how = 'Add up the powers of each prime, and multiply the sums. If you multiply out the brackets, every divisor comes up once.';
    steps.push([how, is(times(...sums), w(out))]);
  }
  const less = out - n;
  const kind = less === n ? "so it's perfect" : less < n ? 'less than the number' : 'more than the number';
  return [out, steps, `Without ${n} itself, they add up to ${less}, ${kind}.`];
}

export function divisors(n) {
  const out = nt.divisors(absBig(n));
  return [out, divisorCount(absBig(n))[1], `There ${out.length === 1 ? 'is' : 'are'} ${out.length}.`];
}

/** Euler's function: how many numbers from 1 to n share no factor with it. */
export function strangers(n) {
  const out = nt.totient(n);
  const parts = nt.factorize(n);
  const steps = apartStep(n, parts);
  if (parts.length) {
    const rows = parts.flatMap(([p, k]) => [k > 1 ? powerTree(p, k - 1) : ONE, ['group', '(', ')', ['add', w(p), w(-1n)]]]);
    const how = 'For a power of a prime, one in p numbers is a multiple of p, and all the others stay. Multiply that for all the primes.';
    steps.push([how, is(times(...rows), w(out))]);
  }
  return [out, steps];
}

function sieve(n) {
  const keep = new Uint8Array(n + 1).fill(1);
  keep.fill(0, 0, 2);
  for (let p = 2; p * p <= n; p += 1) if (keep[p]) for (let k = p * p; k <= n; k += p) keep[k] = 0;
  return keep;
}

/** How many primes there are up to n. */
export function primeCount(big) {
  if (big > BigInt(MAX_SIEVE)) throw new MathLimitError(`This crosses out the multiples one by one, so it works up to ${MAX_SIEVE}.`);
  const n = Number(big);
  const out = n > 1 ? sieve(n).reduce((a, b) => a + b, 0) : 0;
  const how = `Write down the numbers from 2 to ${n}. Cross out the multiples of each prime up to ${n > 3 ? root(big) : 1}, and count what's left.`;
  return [BigInt(out), n > 3 ? [[how]] : [], n > 9 ? `n/ln(n) says about ${Math.floor(n / Math.log(n) + 0.5)}.` : ''];
}

/** How often the prime p goes into n!. */
export function inFactorial(n, p) {
  if (n < 0n) throw new MathDomainError('A factorial needs a whole number from 0 up.');
  if (!nt.isPrime(p)) throw new MathDomainError(`${p} isn't prime.`);
  if (n > 10n ** 15n) throw new MathLimitError('That number is too large.');
  const found = [];
  for (let q = p; q <= n; q *= p) found.push([q, n / q]);
  const out = total(found.map(([, k]) => k));
  const steps = found.map(([q, k], i) => {
    const more = i ? 'Each one brings one more.' : 'Each one brings at least one.';
    return [`${k} of the numbers from 1 to ${n} ${k === 1n ? 'is' : 'are'} divisible by ${q}. ${more}`];
  });
  if (found.length > 1) steps.push(['Add them up.', is(plus(found.map(([, k]) => w(k))), w(out))]);
  return [out, steps.slice(0, MAX_ROWS), p === 5n ? `So ${n}! ends in ${out} zero${out === 1n ? '' : 's'}.` : ''];
}

/** The ways to write an even number as a sum of two primes. */
export function goldbach(big) {
  if (big < 4n || big % 2n) throw new MathDomainError('This needs an even number from 4 up.');
  if (big > 1000n) throw new MathLimitError('This works up to 1000.');
  const n = Number(big);
  const keep = sieve(n);
  const found = upTo(n / 2 + 1, (p) => [p, n - p]).filter(([p, q]) => keep[p] && keep[q]);
  const many = found.length === 1 ? 'is 1 way' : `are ${found.length} ways`;
  return [found.map((pair) => pair.map(BigInt)), [], `There ${many}. Nobody knows whether every even number from 4 up has one.`];
}

// --- numbers on a clock -----------------------------------------------------

/** The rest of a^b, by squaring. */
export function powerRest(a, b, n) {
  const out = nt.powerMod(a, b, n);
  if (b < 2n || n < 2n) return [out, []];
  const size = bitLength(b);
  const bits = upTo(size, (k) => k).filter((k) => (b >> BigInt(k)) & 1n);
  const [rows, need] = [[], []];
  let now = modBig(a, n);
  for (let k = 0; k < Math.min(size, MAX_ROWS); k += 1) {
    const used = bits.includes(k);
    rows.push([String(2n ** BigInt(k)), String(now), used ? 'yes' : '']);
    if (used) need.push(now);
    now = (now * now) % n;
  }
  const how = `Square again and again, starting with ${modBig(a, n)}, and keep only the rest after dividing by ${n}.`;
  const steps = [
    [`${how} The table has a^1, a^2, a^4 and so on.`],
    ['Write the exponent as a sum of powers of 2.', is(w(b), plus([...bits].reverse().map((k) => w(2n ** BigInt(k)))))],
  ];
  if (bits.length <= 12 && size <= MAX_ROWS) {
    const many = `Multiply the rests of these powers: ${need.join('*')}. The rest is ${out}.`;
    steps.push([need.length > 1 ? many : `It's one of them, so the rest is ${out}.`]);
  }
  return [out, steps, '', { head: ['Exponent', 'Rest', 'Needed'], rows }];
}

/** The number that undoes multiplying by a, modulo n. */
export function undo(a, n) {
  const out = nt.modInverse(a, n);
  const r = modBig(a, n);
  const [, s, t] = nt.egcd(r, n);
  const steps = r === a ? [] : [[`${a} and ${r} leave the same rest, so use ${r}.`]];
  if (r > 1n) {
    steps.push(...euclid(n, r));
    steps.push(['Go back through these lines, and you get 1 as a mix of both numbers.', is(w(1n), mixed(r, s, n, t))]);
    steps.push([`The multiple of ${n} doesn't count, so ${s} undoes it${s < 0n ? `. Add ${n} to get ${out}` : ''}.`]);
  }
  return [out, steps, `${r}*${out} = ${r * out} = ${(r * out) / n}*${n} + 1`];
}

/** The number with these rests, and after how much it repeats. */
export function clocks(rests, mods) {
  const [x, m] = nt.crt(rests, mods);
  let [at, go] = [modBig(rests[0], mods[0]), mods[0]];
  const steps = [[`Start with ${at}. It has the rest ${at} for ${go}.`]];
  for (let i = 1; i < rests.length; i += 1) {
    const [r, n] = [rests[i], mods[i]];
    const [now, big] = nt.crt([at, r], [go, n]);
    const jumps = (now - at) / go;
    const shown = jumps <= 12n ? upTo(Number(jumps) + 1, (k) => at + go * BigInt(k)).join(', ') : `${at}, ${at + go}, ..., ${now}`;
    steps.push([`Go on in steps of ${go}, so the rests from before stay. Stop at the rest ${modBig(r, n)} for ${n}: ${shown}.`]);
    [at, go] = [now, big];
  }
  return [x, steps.slice(0, MAX_ROWS), `It repeats every ${m}.`];
}

/** Every x from 0 to n - 1 for which a x and b leave the same rest. */
export function solveRest(a, b, n) {
  if (n < 1n) throw new MathDomainError('The modulus must be 1 or more.');
  const g = absBig(gcdBig(a, n));
  if (b % g) return [NO_SOLUTION, [[`${g} divides both ${a} and ${n}, so it would have to divide ${b}. It doesn't.`]]];
  if (g > BigInt(MAX_LISTED)) throw new MathLimitError(`There are more than ${MAX_LISTED} solutions.`);
  const [small, left, size] = [a / g, b / g, n / g];
  const steps = g > 1n ? [[`${g} divides all three numbers. Divide by it: ${small}x and ${left} have the same rest for ${size}.`]] : [];
  const back = size > 1n ? nt.modInverse(small, size) : 0n;
  const x = modBig(left * back, size);
  if (size > 1n) {
    steps.push([`${back} undoes multiplying by ${small}, because ${small}*${back} leaves the rest 1 for ${size}.`]);
    steps.push([`Multiply ${left} by ${back}, and keep the rest: x = ${x}.`, withRest(left * back, size)]);
  }
  if (g > 1n) steps.push([`For ${n}, there are ${g} solutions, always ${size} apart.`]);
  return [upTo(Number(g), (k) => x + size * BigInt(k)), steps, `Every solution is ${x ? `${x} + ` : ''}${size}k with a whole number k.`];
}

/** How often you multiply by a until you're back at 1. */
export function cycleLength(a, n) {
  const out = nt.orderMod(a, n);
  const rows = [];
  let now = 1n;
  for (let k = 1n; k <= out && rows.length < MAX_ROWS; k += 1n) {
    now = modBig(now * a, n);
    rows.push([String(k), String(now)]);
  }
  const how = `Multiply by ${a} again and again, and keep the rest for ${n}, until it's 1.`;
  return [out, [[how]], '', { head: ['Exponent', 'Rest'], rows }];
}

/** The multiplication table of the rests from 1 to n - 1. */
export function timesTable(big) {
  if (big < 2n || big > 24n) throw new MathLimitError('The modulus must be from 2 to 24.');
  const all = upTo(Number(big) - 1, (i) => BigInt(i + 1));
  const rows = all.map((a) => all.map((b) => (a * b) % big));
  const units = all.filter((a) => gcdBig(a, big) === 1n);
  const others = `The others share a factor with ${big}.`;
  let note = units.length > 1 ? `Only the rows of ${several(units)} have a 1. ${others}` : `Only the row of 1 has a 1. ${others}`;
  if (units.length === all.length) note = 'Every row has each rest once, because the modulus is prime.';
  return [rows, [], note, { head: ['*', ...all.map(String)], rows: rows.map((row, i) => [all[i], ...row].map(String)) }];
}

// --- check digits -----------------------------------------------------------

function digitsOf(n, most) {
  if (n < 0n) throw new MathDomainError('This needs a row of digits.');
  if (n >= 10n ** BigInt(most)) throw new MathLimitError(`This takes at most ${most} digits.`);
  return [...String(n)].map(BigInt);
}

function checkDigit(n, given, change, how) {
  const counted = given.map((d, i) => ((given.length - i) % 2 ? change(d) : d));
  const s = total(counted);
  const out = modBig(-s, 10n);
  const last = out
    ? `The check digit fills it up to the next number that ends in 0: ${s} + ${out} = ${s + out}.`
    : `${s} ends in 0 already, so the check digit is 0.`;
  const table = { head: ['Digit', 'Counted as'], rows: given.map((d, i) => [String(d), String(counted[i])]) };
  return [out, [[how], ['Add everything up.', is(plus(counted.map(w)), w(s))], [last]], `The whole number is ${n}${out}.`, table];
}

/** The check digit of a credit card, by Luhn's method. */
export function luhn(n) {
  const how = "Start at the right end, and double every second digit, beginning with the last one. If that's more than 9, take away 9.";
  return checkDigit(n, digitsOf(n, 30), (d) => (d > 4n ? 2n * d - 9n : 2n * d), how);
}

/** The check digit of a barcode or an ISBN with 13 digits. */
export function barcode(n) {
  const how = 'Start at the right end, and count every second digit three times, beginning with the last one.';
  return checkDigit(n, digitsOf(n, 17), (d) => 3n * d, how);
}
