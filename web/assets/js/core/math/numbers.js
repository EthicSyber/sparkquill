/**
 * Whole numbers (as BigInt), counting and statistics. Mirrors
 * src/sparkquill/mathkit/numbers.py.
 */
import { MathConvergenceError, MathDomainError, MathLimitError } from '../errors.js';
import { absBig, bitLength, floorDiv, gcdBig, modBig } from './rational.js';
import { intRoot } from './expr.js';

const MAX_FACTOR_BITS = 80;
const BASES = [2n, 3n, 5n, 7n, 11n, 13n, 17n, 19n, 23n, 29n, 31n, 37n, 41n];
const bySize = (a, b) => (a < b ? -1 : a > b ? 1 : 0);

function powMod(a, b, n) {
  let out = 1n % n;
  a = modBig(a, n);
  while (b) {
    if (b % 2n) out = (out * a) % n;
    a = (a * a) % n;
    b /= 2n;
  }
  return out;
}

/** Miller and Rabin's test. With these bases it is certain below 3.3 * 10^24. */
export function isPrime(n) {
  if (n < 2n) return false;
  if (bitLength(n) > 81) throw new MathLimitError('That number is too large to test for certain.');
  for (const p of BASES) if (n % p === 0n) return n === p;
  let [d, s] = [n - 1n, 0];
  while (d % 2n === 0n) {
    d /= 2n;
    s += 1;
  }
  return BASES.every((a) => {
    let x = powMod(a, d, n);
    if (x === 1n || x === n - 1n) return true;
    for (let k = 1; k < s; k += 1) {
      x = (x * x) % n;
      if (x === n - 1n) return true;
    }
    return false;
  });
}

/** The primes of `n` and how often each comes, smallest first. */
export function factorize(n) {
  if (n < 1n) throw new MathDomainError('Only whole numbers from 1 up have prime factors.');
  if (bitLength(n) > MAX_FACTOR_BITS) throw new MathLimitError('That number is too large to take apart.');
  const out = new Map();
  const put = (p) => out.set(p, (out.get(p) || 0) + 1);
  for (let f = 2n; f < 1000n && f * f <= n; f += f === 2n ? 1n : 2n) {
    while (n % f === 0n) {
      put(f);
      n /= f;
    }
  }
  const todo = n > 1n ? [n] : [];
  while (todo.length) {
    const m = todo.pop();
    if (isPrime(m)) put(m);
    else {
      const d = rho(m);
      todo.push(d, m / d);
    }
  }
  return [...out].sort((a, b) => bySize(a[0], b[0]));
}

/** Pollard's rho: some factor of a number that is not prime. */
function rho(n) {
  const root = intRoot(n, 2);
  if (root * root === n) return root;
  for (let c = 1n; c < 50n; c += 1n) {
    const next = (v) => (v * v + c) % n;
    let [x, y, d, steps] = [2n, 2n, 1n, 0];
    while (d === 1n) {
      const keep = [x, y];
      let part = 1n;
      for (let k = 0; k < 64; k += 1) {
        x = next(x);
        y = next(next(y));
        part = (part * absBig(x - y)) % n;
      }
      steps += 64;
      d = gcdBig(part, n);
      if (d === n || part === 0n) {
        [x, y] = keep;
        d = 1n;
        while (d === 1n) {
          x = next(x);
          y = next(next(y));
          d = gcdBig(x - y, n);
        }
        break;
      }
      if (steps > 4_000_000) throw new MathLimitError('That number is too hard to take apart.');
    }
    if (d !== n) return d;
  }
  throw new MathLimitError('That number is too hard to take apart.');
}

export function divisors(n) {
  let out = [1n];
  for (const [p, k] of factorize(n)) {
    out = out.flatMap((d) => Array.from({ length: k + 1 }, (_, j) => d * p ** BigInt(j)));
    if (out.length > 2000) throw new MathLimitError('That number has too many divisors to list.');
  }
  return out.sort(bySize);
}

export function primes(low, high) {
  if (high - low > 20000n || high > 10n ** 12n) throw new MathLimitError('That range is too large.');
  const out = [];
  for (let n = low > 2n ? low : 2n; n <= high; n += 1n) if (isPrime(n)) out.push(n);
  if (out.length > 1000) throw new MathLimitError('There are more than 1000 primes in that range.');
  return out;
}

/** `[g, s, t]` with `g = gcd(a, b) = s*a + t*b`. */
export function egcd(a, b) {
  let [s0, s1, t0, t1] = [1n, 0n, 0n, 1n];
  while (b) {
    const q = floorDiv(a, b);
    [a, b] = [b, a - q * b];
    [s0, s1] = [s1, s0 - q * s1];
    [t0, t1] = [t1, t0 - q * t1];
  }
  return a < 0n ? [-a, -s0, -t0] : [a, s0, t0];
}

export function modInverse(a, n) {
  if (n < 2n) throw new MathDomainError('The modulus must be 2 or more.');
  const [g, s] = egcd(modBig(a, n), n);
  if (g !== 1n) throw new MathDomainError(`${a} has no inverse modulo ${n}: they share the factor ${g}.`);
  return modBig(s, n);
}

export function powerMod(a, b, n) {
  if (n < 1n) throw new MathDomainError('The modulus must be 1 or more.');
  return b < 0n ? powMod(modInverse(a, n), -b, n) : powMod(a, b, n);
}

export const totient = (n) => factorize(n).reduce((out, [p]) => (out / p) * (p - 1n), n);

/** The smallest number with these remainders, and after how much it repeats. */
export function crt(rests, mods) {
  let [x, m] = [0n, 1n];
  rests.forEach((r, i) => {
    const n = mods[i];
    if (n < 1n) throw new MathDomainError('Every modulus must be 1 or more.');
    const [g, s] = egcd(m, n);
    if ((r - x) % g) throw new MathDomainError('No number has all of those remainders.');
    x += m * modBig(((r - x) / g) * s, n / g);
    m = (m / g) * n;
    x = modBig(x, m);
  });
  return [x, m];
}

/** How often `a` is multiplied by itself until it is 1 modulo `n`. */
export function orderMod(a, n) {
  if (n < 2n || gcdBig(a, n) !== 1n) throw new MathDomainError(`${a} never becomes 1 modulo ${n}.`);
  let k = totient(n);
  for (const [p, times] of factorize(k)) for (let j = 0; j < times; j += 1) if (powerMod(a, k / p, n) === 1n) k /= p;
  return k;
}

export function primitiveRoot(n) {
  if (n > 10n ** 9n) throw new MathLimitError('That number is too large.');
  if (n < 2n) throw new MathDomainError('The modulus must be 2 or more.');
  const size = totient(n);
  for (let g = 1n; g <= n && g <= 1001n; g += 1n) if (gcdBig(g, n) === 1n && orderMod(g, n) === size) return g;
  throw new MathDomainError(`There is no primitive root modulo ${n}.`);
}

export function toBase(n, base) {
  if (base < 2n || base > 36n) throw new MathDomainError('The base must be from 2 to 36.');
  return n.toString(Number(base)).toUpperCase();
}

export function fibonacci(n) {
  if (n < 0n || n > 10000n) throw new MathLimitError('The position must be from 0 to 10000.');
  let [a, b] = [0n, 1n];
  for (let k = 0n; k < n; k += 1n) [a, b] = [b, a + b];
  return a;
}

function countable(n, k) {
  if (n < 0n || k < 0n) throw new MathDomainError('Counting needs whole numbers from 0 up.');
  if (n > 5000n) throw new MathLimitError('That number is too large.');
}

export function permutations(n, k) {
  countable(n, k);
  if (k > n) return 0n;
  let out = 1n;
  for (let i = 0n; i < k; i += 1n) out *= n - i;
  return out;
}

export function combinations(n, k) {
  countable(n, k);
  if (k > n) return 0n;
  if (n - k < k) k = n - k;
  let out = 1n;
  for (let i = 0n; i < k; i += 1n) out = (out * (n - i)) / (i + 1n);
  return out;
}

// --- distributions ----------------------------------------------------------

const LANCZOS = [
  0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059, 12.507343278686905, -0.13857109526572012,
  9.9843695780195716e-6, 1.5056327351493116e-7,
];
const unsettled = () => new MathConvergenceError('The probability does not settle on a value.');

/** The logarithm of the gamma function (Lanczos), the same in both languages. */
export function lgamma(x) {
  if (x < 0.5) return Math.log(Math.PI / Math.sin(Math.PI * x)) - lgamma(1 - x);
  x -= 1;
  const s = LANCZOS.reduce((sum, c, i) => (i ? sum + c / (x + i) : c), 0);
  const t = x + 7.5;
  return 0.5 * Math.log(2 * Math.PI) + (x + 0.5) * Math.log(t) - t + Math.log(s);
}

/** The regularized lower incomplete gamma function P(a, x). */
export function gammaLower(a, x) {
  if (x <= 0) return 0;
  const front = Math.exp(a * Math.log(x) - x - lgamma(a));
  if (x < a + 1) {
    let term = 1 / a;
    let total = term;
    for (let n = 1; n < 2000; n += 1) {
      term *= x / (a + n);
      total += term;
      if (Math.abs(term) < Math.abs(total) * 1e-16) return Math.min(1, total * front);
    }
    throw unsettled();
  }
  let b = x + 1 - a;
  let c = 1e300;
  let d = 1 / b;
  let h = d;
  for (let i = 1; i < 2000; i += 1) {
    const an = -i * (i - a);
    b += 2;
    d = 1 / (an * d + b || 1e-300);
    c = b + an / c || 1e-300;
    h *= d * c;
    if (Math.abs(d * c - 1) < (i > 500 ? 1e-12 : 1e-16)) return 1 - front * h;
  }
  throw unsettled();
}

/** The regularized incomplete beta function I_x(a, b). */
export function betaLower(a, b, x) {
  if (x <= 0) return 0;
  if (x >= 1) return 1;
  if (x > (a + 1) / (a + b + 2)) return 1 - betaLower(b, a, 1 - x);
  const front = Math.exp(lgamma(a + b) - lgamma(a) - lgamma(b) + a * Math.log(x) + b * Math.log(1 - x)) / a;
  let c = 1;
  let d = 1 / (1 - ((a + b) * x) / (a + 1) || 1e-300);
  let h = d;
  const turn = (up) => {
    d = 1 / (1 + up * d || 1e-300);
    c = 1 + up / c || 1e-300;
    h *= d * c;
  };
  for (let m = 1; m < 5000; m += 1) {
    turn((m * (b - m) * x) / ((a + 2 * m - 1) * (a + 2 * m)));
    turn((-(a + m) * (a + b + m) * x) / ((a + 2 * m) * (a + 2 * m + 1)));
    if (Math.abs(d * c - 1) < 1e-15) return front * h;
  }
  throw unsettled();
}

export function normalCdf(z) {
  if (Math.abs(z) === Infinity) return z > 0 ? 1 : 0;
  const half = gammaLower(0.5, (z * z) / 2) / 2;
  return z >= 0 ? 0.5 + half : 0.5 - half;
}

export function normalInverse(p) {
  if (!(p > 0 && p < 1)) throw new MathDomainError('A probability here must be between 0 and 1.');
  if (p === 0.5) return 0;
  let [low, high] = [-40, 40];
  for (let k = 0; k < 200; k += 1) {
    const mid = (low + high) / 2;
    if (normalCdf(mid) < p) low = mid;
    else high = mid;
  }
  return (low + high) / 2;
}

function freedom(df) {
  if (!(df > 0 && df < Infinity)) throw new MathDomainError('The degrees of freedom must be a number above 0.');
}

export function tCdf(t, df) {
  freedom(df);
  const tail = betaLower(df / 2, 0.5, df / (df + t * t)) / 2;
  return t > 0 ? 1 - tail : tail;
}

export function tInverse(p, df) {
  if (!(p > 0 && p < 1)) throw new MathDomainError('A probability here must be between 0 and 1.');
  if (p === 0.5) return 0 * tCdf(0, df);
  if (p < 0.5) return -tInverse(1 - p, df);
  let [low, high] = [0, 2];
  while (tCdf(high, df) < p && high < 1e12) high *= 2;
  for (let k = 0; k < 100; k += 1) {
    const mid = (low + high) / 2;
    if (tCdf(mid, df) < p) low = mid;
    else high = mid;
  }
  return (low + high) / 2;
}

export function chi2Cdf(x, df) {
  freedom(df);
  return gammaLower(df / 2, x / 2);
}

export function chi2Inverse(p, df) {
  if (!(p > 0 && p < 1)) throw new MathDomainError('A probability here must be between 0 and 1.');
  let [low, high] = [0, 1];
  while (chi2Cdf(high, df) < p && high < 1e12) high *= 2;
  for (let k = 0; k < 100; k += 1) {
    const mid = (low + high) / 2;
    if (chi2Cdf(mid, df) < p) low = mid;
    else high = mid;
  }
  return (low + high) / 2;
}
