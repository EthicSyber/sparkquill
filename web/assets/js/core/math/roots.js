/**
 * Numbers made of roots, and what can be done with them: smallest polynomials,
 * ruler and compass, and formulas for zeros. Mirrors
 * src/sparkquill/mathkit/roots.py. A number made of roots is a sum of products
 * such as 3/4 * 2^(1/2) * 5^(1/3), kept as a map from the roots, each one a
 * pair [2, 1/2], to the number in front. The number i is (-1)^(1/2). A function
 * gives back [value, steps, note, table], as in rings.js.
 */
import { MathDomainError, MathLimitError } from '../errors.js';
import { factorPoly, polyExpr, primitive } from './algebra.js';
import { back, closure, kindOf, partOf } from './insides.js';
import { Q } from './rational.js';
import { factorize, factorsOf } from './rings.js';
import { say, upTo } from './symmetry.js';

const MAX_DEGREE = 24; // of a smallest polynomial
const MAX_SIDES = 1_000_000; // of a regular polygon
const MAX_NUMBER = 1_000_000n; // under a root
const CLOCKS = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97];

const [NONE, ONE, HALF] = [new Q(0), new Q(1), new Q(1, 2)];
const isNothing = (q) => q.n === 0n;

// --- numbers made of roots ----------------------------------------------------

/** One product of roots with a number in front, as an entry of the map. */
const single = (roots, size) => new Map([[JSON.stringify(roots.map(([p, e]) => [p, String(e)])), size]]);
const PLAIN = '[]';

function readRoots(key) {
  return JSON.parse(key).map(([p, e]) => {
    const [top, below] = e.split('/');
    return [p, new Q(top, below)];
  });
}

function put(out, key, size) {
  const now = (out.get(key) ?? NONE).add(size);
  if (isNothing(now)) out.delete(key);
  else out.set(key, now);
}

function times(a, b) {
  const out = new Map();
  for (const [s, u] of a) {
    for (const [t, v] of b) {
      let size = u.mul(v);
      const up = new Map(readRoots(s));
      for (const [p, e] of readRoots(t)) {
        let sum = (up.get(p) ?? NONE).add(e);
        if (sum.cmp(ONE) >= 0) [size, sum] = [size.mul(new Q(p)), sum.sub(ONE)];
        up.set(p, sum);
      }
      const roots = [...up].filter(([, e]) => !isNothing(e)).sort(([p], [q]) => p - q);
      const [[key, value]] = single(roots, size);
      put(out, key, value);
    }
  }
  return out;
}

const only = () =>
  new MathDomainError('This works for sums and products of fractions and roots of fractions, such as sqrt(2) + cbrt(5) or (1 + sqrt(5))/2.', {
    hint: 'Bring roots out of the denominator first.',
  });

/** A power of a fraction, such as (2/3)^(1/2). */
function rootOf(base, up) {
  if (base.n > MAX_NUMBER || base.d > MAX_NUMBER || up.abs().cmp(new Q(60)) > 0 || up.d > 12n) {
    throw new MathLimitError('The numbers under the roots are too large here.');
  }
  let out = single([], ONE);
  for (const [n, sign] of [
    [base.n, 1],
    [base.d, -1],
  ]) {
    for (const [p, k] of n > 1n ? factorize(Number(n)) : []) {
      const e = up.mul(new Q(sign * k));
      const whole = e.floor();
      const part = e.sub(new Q(whole));
      out = times(out, single(isNothing(part) ? [] : [[p, part]], new Q(p).pow(whole)));
    }
  }
  return out;
}

/** An expression as a sum of products of roots. */
function madeOf(e) {
  if (e.kind === 'n') return isNothing(e.q) ? new Map() : single([], e.q);
  if (e.kind === 'c' && e.name === 'i') return single([[-1, HALF]], ONE);
  if (e.kind === '+') {
    const out = new Map();
    for (const t of e.args) for (const [key, size] of madeOf(t)) put(out, key, size);
    return out;
  }
  if (e.kind === '*') return e.args.map(madeOf).reduce(times, single([], ONE));
  if (e.kind === '^' && e.args[1].kind === 'n') {
    const [base, { q: up }] = e.args;
    if (base.kind === 'n' && base.q.n > 0n) return rootOf(base.q, up);
    if (up.isInt && up.n > 0n && up.n <= 12n) {
      const one = madeOf(base);
      return upTo(Number(up.n), () => one).reduce(times, single([], ONE));
    }
  }
  throw only();
}

/** Numbers that mix the rows to the goal, or nothing. */
function solve(rows, goal) {
  const k = rows.length;
  const grid = goal.map((v, c) => [...rows.map((r) => r[c]), v]);
  for (let c = 0; c < k; c += 1) {
    const lead = grid.findIndex((row, i) => i >= c && !isNothing(row[c]));
    if (lead < 0) return null;
    [grid[c], grid[lead]] = [grid[lead], grid[c]];
    const first = grid[c][c];
    const row = grid[c].map((v) => v.div(first));
    grid[c] = row;
    for (let i = 0; i < grid.length; i += 1) {
      const by = grid[i][c];
      if (i !== c && !isNothing(by)) grid[i] = grid[i].map((v, j) => v.sub(by.mul(row[j])));
    }
  }
  return grid.slice(k).some((row) => !isNothing(row[k])) ? null : grid.slice(0, k).map((row) => row[k]);
}

/** The polynomial with whole numbers of the smallest degree that has this number as a zero. */
export function smallest(e) {
  const z = madeOf(e);
  const powers = [single([], ONE)];
  const keys = new Set([PLAIN]);
  let mix;
  for (;;) {
    const here = times(powers.at(-1), z);
    for (const key of here.keys()) keys.add(key);
    const inOrder = (m) => [...keys].map((key) => m.get(key) ?? NONE);
    mix = solve(powers.map(inOrder), inOrder(here));
    if (mix) break;
    powers.push(here);
    if (powers.length > MAX_DEGREE) throw new MathLimitError(`The degree is more than ${MAX_DEGREE}.`);
  }
  const d = powers.length;
  const [, p] = primitive([...mix.map((c) => c.neg()), ONE]);
  const steps = [
    say('Work out the powers 1, z, z^2 and so on. Each one is a sum of products of roots.'),
    say(`${d === 1 ? 'The first power is' : `Power ${d} is the first one that is`} a mix of the ones before. That gives the polynomial.`),
  ];
  return [polyExpr(p, 'x'), steps, `Its degree is ${d}${d === 1 ? ', so the number is a fraction' : ''}.`];
}

// --- ruler and compass --------------------------------------------------------

const FERMAT = [3, 5, 17, 257, 65537];

export function polygon(n) {
  if (n < 3 || n > MAX_SIDES) throw new MathLimitError(`From 3 to ${MAX_SIDES} corners.`);
  const found = factorize(n);
  const phi = found.reduce((left, [p]) => (left / p) * (p - 1), n);
  const bad = found.find(([p, k]) => p > 2 && (k > 1 || !FERMAT.includes(p)));
  const steps = [
    say(`${n} = ${found.map(([p, k]) => (k === 1 ? `${p}` : `${p}^${k}`)).join(' * ')}`),
    say(`The corner next to 1 has a smallest polynomial of degree phi(${n}) = ${phi}. With ruler and compass, only powers of 2 can be reached.`),
  ];
  if (bad) {
    const [p, k] = bad;
    steps.push(say(k > 1 ? `${p} comes more than once, so ${p} divides ${phi}.` : `${p} - 1 = ${p - 1} isn't a power of 2.`));
  } else steps.push(say(`${phi} = 2^${Math.round(Math.log2(phi))} is one.`));
  return [['word', bad ? 'impossible' : 'possible'], steps, 'Gauss found this rule in 1796, starting with 17 corners.'];
}

// --- formulas -----------------------------------------------------------------

/** A zero of a polynomial of degree 3, by the old formula. */
export function cardano(p) {
  if (p.length !== 4) throw new MathDomainError('This formula is for polynomials of degree 3.');
  const [d, c, b] = p.slice(0, 3).map((v) => v.div(p[3]));
  const [two, three] = [new Q(2), new Q(3)];
  const shift = b.div(three);
  const up = c.sub(b.mul(shift));
  const q = two.mul(shift.pow(3)).sub(shift.mul(c)).add(d);
  const half = q.div(two);
  const below = half.pow(2).add(up.div(three).pow(3));
  const steps = [];
  if (shift.sign > 0) steps.push(say(`Put in x = t - ${shift}, and the square goes away.`));
  if (shift.sign < 0) steps.push(say(`Put in x = t + ${shift.neg()}, and the square goes away.`));
  steps.push(say(`t^3 + p t + q = 0 with p = ${up} and q = ${q}`));
  steps.push(say(`Under the square root: (q/2)^2 + (p/3)^3 = ${below}`));
  let tail = '';
  if (shift.sign > 0) tail = ` - ${shift}`;
  if (shift.sign < 0) tail = ` + ${shift.neg()}`;
  let said = `cbrt(${half.neg()} + sqrt(${below})) + cbrt(${half.neg()} - sqrt(${below}))${tail}`;
  steps.push(say(`The formula: x = ${said}`));
  const plain = factorPoly(p)[1].flatMap(([f]) => (f.length === 2 ? [f[0].neg().div(f[1])] : []));
  if (below.sign && plain.length) {
    const which = below.sign < 0 ? 'one of the zeros' : 'what the formula gives, though it looks different';
    steps.push(say(`${plain[0]} fits into the equation, so it's ${which}.`));
    said = String(plain[0]);
  }
  if (below.sign < 0) {
    const note = "There's a root of a negative number in it, though all three zeros are real. That's how i came into math.";
    return [['word', 'three real zeros'], steps, note];
  }
  return [said, steps, below.sign > 0 ? "It's the only real zero." : 'Two zeros are the same here.'];
}

/** Bareiss: whole numbers all the way. */
function determinant(given) {
  const m = given.map((r) => [...r]);
  let [sign, before] = [1n, 1n];
  const last = m.length - 1;
  for (let k = 0; k < last; k += 1) {
    const lead = m.findIndex((r, i) => i >= k && r[k]);
    if (lead < 0) return 0n;
    if (lead !== k) [m[k], m[lead], sign] = [m[lead], m[k], -sign];
    for (let i = k + 1; i <= last; i += 1) {
      for (let j = k + 1; j <= last; j += 1) m[i][j] = (m[i][j] * m[k][k] - m[i][k] * m[k][j]) / before;
    }
    before = m[k][k];
  }
  return sign * m[last][last];
}

/** Of a polynomial with whole numbers and degree 1 or more. */
function discriminant(p) {
  const n = p.length - 1;
  if (n === 1) return 1n;
  const a = [...p].reverse();
  const b = p.map((c, k) => c * BigInt(k)).slice(1).reverse(); // prettier-ignore
  const size = 2 * n - 1;
  const shifted = (r, i) => [...Array(i).fill(0n), ...r, ...Array(size - r.length - i).fill(0n)];
  const rows = [...upTo(n - 1, (i) => shifted(a, i)), ...upTo(n, (i) => shifted(b, i))];
  return ((n * (n - 1)) / 2 % 2 ? -1n : 1n) * (determinant(rows) / p[n]); // prettier-ignore
}

function isSquare(n) {
  if (n < 0n) return false;
  let r = 1n << BigInt(Math.ceil(n.toString(2).length / 2)); // Newton's method from above
  while (r * r > n) r = (r + n / r) / 2n;
  return r * r === n;
}

const whole = (p) => primitive(p)[1].map((c) => c.n);
const restsOf = (p, n) => p.map((c) => Number(((c % BigInt(n)) + BigInt(n)) % BigInt(n)));

/** How the polynomial splits on the clocks where nothing goes wrong: pairs of a prime and the degrees, the largest first. */
function typesOf(p) {
  const d = discriminant(p);
  return CLOCKS.filter((n) => p.at(-1) % BigInt(n) && d % BigInt(n)).map((n) => {
    const degrees = factorsOf(restsOf(p, n), n).flatMap(([f, k]) => Array(k).fill(f.length - 1));
    return [n, degrees.sort((a, b) => b - a)];
  });
}

/** Lists of numbers, the larger ones first. */
function byDegrees([a], [b]) {
  const at = a.findIndex((v, i) => v !== b[i]);
  return at < 0 ? 0 : (b[at] ?? 0) - a[at];
}

export function splitTypes(given) {
  const p = whole(given);
  if (p.length < 3 || p.length > 9) throw new MathLimitError('The degree can go from 2 to 8.');
  if (!discriminant(p)) throw new MathDomainError('A zero comes more than once here.', { hint: 'Factor it, and take each factor once.' });
  const types = typesOf(p);
  const kinds = new Map();
  for (const [n, ds] of types) {
    const key = ds.join(' + ');
    if (!kinds.has(key)) kinds.set(key, [ds, []]);
    kinds.get(key)[1].push(n);
  }
  if (!kinds.size) throw new MathLimitError('No clock up to Z_97 works for this polynomial.');
  const rows = [...kinds.values()].sort(byDegrees).map(([ds, ns]) => {
    const shown = ns.slice(0, 6).map((n) => `Z_${n}`).join(', '); // prettier-ignore
    return [ds.join(' + '), `${ns.length}`, shown + (ns.length > 6 ? ', ...' : '')];
  });
  const steps = [say(`Factor it on the ${types.length} clocks up to Z_97 where the first number isn't 0 and no zero comes twice.`)];
  const table = { head: ['Degrees of the factors', 'How many clocks', 'Clocks'], rows };
  return [`${kinds.size}`, steps, 'For each line, the group of the polynomial has a member with loops of these lengths.', table];
}

function groupOfCubic(p) {
  const d = discriminant(p);
  if (isSquare(d)) return ['Z_3', 3, say(`The discriminant ${d} is a square, so only even permutations of the three zeros are left.`)];
  return ['S_3', 6, say(`The discriminant ${d} isn't a square, so all permutations of the three zeros are possible.`)];
}

const HOW_MANY = ['no zero that is a fraction', 'one zero that is a fraction', 'three zeros that are fractions'];

function groupOfQuartic(p) {
  const [d, c, b, up] = upTo(4, (i) => p[i] * p[4] ** BigInt(3 - i)); // the same with 1 in front, for a times the zeros
  const disc = discriminant([d, c, b, up, 1n]);
  const helper = [-(up * up * d - 4n * b * d + c * c), up * c - 4n * d, -b, 1n].map((v) => new Q(v));
  const zeros = factorPoly(helper)[1].flatMap(([f, k]) => (f.length === 2 ? Array(Number(k)).fill(f[0].neg().div(f[1]).n) : []));
  const many = HOW_MANY[Math.min(zeros.length, 2)];
  const why = say(`The helper x^3 - b x^2 + (a c - 4d) x - (a^2 d - 4 b d + c^2) of degree 3 has ${many}.`);
  if (!zeros.length) return isSquare(disc) ? ['A_4', 12, why] : ['S_4', 24, why];
  if (zeros.length > 1) return ['Z_2*Z_2', 4, why];
  const [r] = zeros;
  const fits = [r * r - 4n * d, up * up - 4n * (b - r)].every((v) => isSquare(v) || isSquare(v * disc));
  return fits ? ['Z_4', 4, why] : ['D_4', 8, why];
}

function groupOfQuintic(p) {
  if (!p.slice(1, 5).some(Boolean)) {
    return ['F_20', 20, say("The zeros are one root of degree 5, times the fifth roots of 1. Moves send a to a * w^k and w to w^m, and that's 5 * 4 of them.")]; // prettier-ignore
  }
  const three = typesOf(p).find(([, ds]) => ds.includes(3));
  if (!three) throw new MathLimitError("The clocks up to Z_97 can't tell which group this is.");
  const why = say(
    `It's irreducible, so 5 divides the size of the group. On Z_${three[0]} it has a factor of degree 3, so there's a loop of three. Together, these make all even permutations.`,
  );
  return isSquare(discriminant(p)) ? ['A_5', 60, why] : ['S_5', 120, why];
}

export function galois(p) {
  if (p.length < 2 || p.length > 6) throw new MathLimitError('The degree can go from 1 to 5.');
  const parts = factorPoly(p)[1].map(([f]) => whole(f));
  const hard = parts.filter((f) => f.length > 2);
  if (!hard.length) return [['word', 'Z_1'], [say('All zeros are fractions, so nothing can move.')], 'It has 1 member.'];
  const steps = [];
  const many = hard.length === 1 ? 'one factor has' : `${hard.length} factors have`;
  if (parts.length > 1) steps.push(say(`Over the fractions, ${many} a degree above 1.`));
  const twos = hard.filter((f) => f.length === 3);
  const big = hard.find((f) => f.length > 3);
  const ds = twos.map(discriminant);
  let [name, size] = ['Z_2', 2];
  if (big) {
    const work = { 4: groupOfCubic, 5: groupOfQuartic, 6: groupOfQuintic }[big.length];
    const found = work(big);
    [name, size] = found;
    steps.push(found[2]);
    if (twos.length && isSquare(ds[0] * discriminant(big))) steps.push(say('The square root from the other factor is already there.'));
    else if (twos.length) {
      steps.push(say('The square root from the other factor is new, and it can change its sign alone.'));
      [name, size] = [name === 'Z_3' ? 'Z_6' : 'D_6', size * 2];
    }
  } else if (twos.length === 2 && !isSquare(ds[0] * ds[1])) {
    [name, size] = ['Z_2*Z_2', 4];
    steps.push(say(`The discriminants ${ds[0]} and ${ds[1]} give two different square roots. Each can change its sign.`));
  } else {
    steps.push(say(`The discriminant ${ds[0]} isn't a square, so there's one new square root, and it can change its sign.`));
  }
  const free = 'It is solvable, so a formula with roots gives the zeros.';
  const stuck = `${name} isn't solvable. So no formula with roots gives the zeros.`;
  return [['word', name], steps, `It has ${size} members. ${['S_5', 'A_5'].includes(name) ? stuck : free}`];
}

// --- solvable groups ----------------------------------------------------------

/** Take all commutators, then the ones of what's left, until nothing changes. */
export function solvable(g) {
  let here = upTo(g.names.length, (i) => i);
  const [rows, steps] = [[], []];
  while (here.length > 1) {
    const now = here;
    const backs = new Map(now.map((a) => [a, back(g, a)]));
    const all = new Set(now.flatMap((a) => now.map((b) => g.t[g.t[a][b]][g.t[backs.get(a)][backs.get(b)]])));
    const after = closure(g, [...all]).sort((a, b) => a - b);
    const name = kindOf(partOf(g, now)) || (now.length === g.names.length ? g.title : '');
    if (after.length === now.length) {
      rows.push([name || 'no short name', `${now.length}`, 'the same again']);
      steps.push(say(`The commutators of ${name || 'this part'} make all of it again. So it never gets down to 1.`));
      break;
    }
    rows.push([name || 'no short name', `${now.length}`, `${after.length}`]);
    const left = `${now.length}/${after.length} = ${now.length / after.length} cosets are left, and they commute`;
    steps.push(say(`The commutators of the part with ${now.length} members make a part with ${after.length}. Without them, ${left}.`));
    here = after;
  }
  const done = here.length === 1;
  const table = rows.length ? { head: ['Group', 'Members', 'Its commutators make'], rows } : null;
  return [['word', done ? 'solvable' : 'not solvable'], steps, done ? 'It comes down to 1 in steps that commute.' : '', table];
}
