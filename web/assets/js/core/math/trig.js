/**
 * Formulas for sine, cosine and tangent: angles taken apart and put together,
 * and proofs of identities. Mirrors src/sparkquill/mathkit/trig.py. Every
 * formula is reduced to the sine and cosine of the smallest angle that all of
 * it is made of. There, `sin^2 = 1 - cos^2` leaves exactly one way to write a
 * polynomial, so two sides are equal if they look the same.
 */
import { MathDomainError, MathLimitError } from '../errors.js';
import * as al from './algebra.js';
import { Q, gcdBig } from './rational.js';
// prettier-ignore
import { HALF, ONE, PI, ZERO, add, div, evalf, expand, fn, isInt, letters, mul, neg, num, power, splitCoef, sub, subs, sym, termsOf, treeOf,
  walk } from './expr.js';
import { combinations } from './numbers.js';
import { toText } from './syntax.js';

const CIRCULAR = ['sin', 'cos', 'tan'];
const MAX_TIMES = 12; // the largest multiple of an angle that is taken apart
const MAX_ANGLES = 4; // different angles in one formula
const MAX_SIZE = 240; // characters; a longer expression isn't reduced by simplify

const SUMS = {
  sin: 'The sine of a sum: sin(a + b) = sin(a)cos(b) + cos(a)sin(b).',
  cos: 'The cosine of a sum: cos(a + b) = cos(a)cos(b) - sin(a)sin(b).',
  tan: 'The tangent of a sum: tan(a + b) = (tan(a) + tan(b))/(1 - tan(a)tan(b)).',
};
const PRODUCTS = {
  ss: 'Two sines: sin(a)sin(b) = (cos(a - b) - cos(a + b))/2.',
  cc: 'Two cosines: cos(a)cos(b) = (cos(a - b) + cos(a + b))/2.',
  sc: 'A sine and a cosine: sin(a)cos(b) = (sin(a + b) + sin(a - b))/2.',
};

const say = (e) => toText(treeOf(e));
const isFunction = (e, ...names) => e.kind === 'f' && names.includes(e.name);

/** A sine, cosine or tangent of something with a letter. */
const isOpen = (e) => isFunction(e, ...CIRCULAR) && letters(e.args[0]).length > 0;

export const hasAngles = (e) => [...walk(e)].some(isOpen);

const partsOf = (angle) => termsOf(expand(angle)).map(splitCoef);
const tooMany = () => new MathLimitError('That is too many times the same angle.', { hint: `Up to ${MAX_TIMES} times an angle can be taken apart.` });

/** For each angle, the number of pieces it has to be cut into, such as 2 for x next to x/2. */
function smallest(...es) {
  const out = new Map();
  for (const f of es.flatMap((e) => [...walk(e)]).filter(isOpen)) {
    for (const [c, rest] of partsOf(f.args[0])) {
      if (rest.key === '#pi') continue;
      const before = out.get(rest.key) ?? 1n;
      out.set(rest.key, (before * c.d) / gcdBig(before, c.d));
    }
  }
  if (out.size > MAX_ANGLES) throw new MathLimitError('There are too many different angles.');
  return out;
}

/** Sine and cosine of n times an angle, from the powers of (cos + i*sin). */
function multiple(base, n) {
  if (n > MAX_TIMES) throw tooMany();
  const [s, c] = [fn('sin', base), fn('cos', base)];
  const out = [ZERO, ZERO];
  for (let k = 0; k <= n; k += 1) {
    const front = combinations(BigInt(n), BigInt(k)) * (k % 4 > 1 ? -1n : 1n);
    out[k % 2] = add(out[k % 2], mul(num(front), power(c, num(n - k)), power(s, num(k))));
  }
  return [out[1], out[0]];
}

function sineAndCosine(angle, cut) {
  let [s, c] = [ZERO, ONE];
  for (const [k, rest] of partsOf(angle)) {
    let a;
    let b;
    if (rest.key === '#pi') [a, b] = ['sin', 'cos'].map((name) => fn(name, mul(num(k), PI)));
    else {
      const pieces = cut.get(rest.key) ?? k.d;
      const times = k.mul(new Q(pieces)).abs().n;
      if (times > MAX_TIMES) throw tooMany();
      [a, b] = multiple(mul(num(new Q(1n, pieces)), rest), Number(times));
      if (k.sign < 0) a = neg(a);
    }
    [s, c] = [expand(add(mul(s, b), mul(c, a))), expand(sub(mul(c, b), mul(s, a)))];
  }
  return [s, c];
}

/** The tangent of a sum, from the tangents of its parts. */
function tangent(angle) {
  let [top, low] = [ZERO, ONE];
  for (const [k, rest] of partsOf(angle)) {
    const whole = rest.key === '#pi';
    let t = fn('tan', whole ? mul(num(k), PI) : mul(num(new Q(1n, k.d)), rest));
    const times = whole ? 1n : k.abs().n;
    if (times > MAX_TIMES) throw tooMany();
    if (!whole && k.sign < 0) t = neg(t);
    for (let i = 0n; i < times; i += 1n) [top, low] = [expand(add(top, mul(t, low))), expand(sub(low, mul(t, top)))];
  }
  return div(top, low);
}

/** `sin(x + y)` and `cos(2x)` with single angles inside, and the steps. */
export function takeApart(e) {
  const steps = [];
  const change = (f) => {
    if (!isOpen(f)) return f;
    const [angle] = f.args;
    const parts = partsOf(angle);
    if (parts.length === 1 && parts[0][0].abs().n === 1n) return f;
    const out = f.name === 'tan' ? tangent(angle) : sineAndCosine(angle, new Map())[f.name === 'sin' ? 0 : 1];
    const words = parts.length > 1 ? SUMS[f.name] : `${say(angle)} is a sum of equal angles. ${SUMS[f.name]}`;
    const line = al.equation(f, out);
    if (!steps.some(([w, l]) => w === words && toText(l) === toText(line))) steps.push([words, line]);
    return out;
  };
  const out = al.mapParts(e, change);
  const flat = expand(out);
  return [al.size(out) < al.size(flat) ? out : flat, steps];
}

/** Top and bottom, with only the sine and the cosine of the smallest angles. */
function ratio(e, cut) {
  const change = (f) => {
    if (!isOpen(f)) return f;
    const [s, c] = sineAndCosine(f.args[0], cut);
    if (f.name === 'tan') return div(s, c);
    return f.name === 'sin' ? s : c;
  };
  return al.asFraction(al.mapParts(e, change)).map((k) => expand(k));
}

/** At most one sine in each product. */
const reduce = (e) => al.squares(e, 'sin', 'cos');
const isNil = ([top, low]) => reduce(top).key === '0' && reduce(low).key !== '0';

/** Whether `e` is 0 for every angle, shown with formulas and not with numbers. */
export function isNothing(e) {
  try {
    return isNil(ratio(e, smallest(e)));
  } catch (err) {
    al.onlyThese(err, MathDomainError, MathLimitError);
    return false;
  }
}

/** One fraction in the sine and cosine of the smallest angle, with what both parts share divided out. */
export function shorter(e) {
  if (al.size(e) > MAX_SIZE) return e;
  const both = ratio(e, smallest(e));
  if (isNil(both)) return ZERO;
  let best = e;
  for (const [one, other] of [
    ['sin', 'cos'],
    ['cos', 'sin'],
  ]) {
    const parts = both.map((k) => al.squares(k, one, other));
    const found = new Map(parts.flatMap((k) => [...walk(k)].filter((f) => isFunction(f, 'sin', 'cos')).map((f) => [f.key, f])));
    const keys = [...found.keys()].sort();
    const hide = new Map(keys.map((key, i) => [key, sym(`_${i}`)]));
    const [a, b] = parts.map((k) => al.mapParts(k, (f) => hide.get(f.key) ?? f));
    const out = subs(al.together(div(a, b)), Object.fromEntries(keys.map((key, i) => [`_${i}`, found.get(key)])));
    if (al.size(out) < al.size(best)) best = out;
  }
  return best;
}

/** Products and powers of sines and cosines as a sum without products, and the steps. */
export function putTogether(e) {
  const [used, out] = [[], []];
  for (const t of termsOf(expand(e))) {
    const [front, waves] = [[], []];
    for (const f of t.kind === '*' ? t.args : [t]) {
      const [base, n] = f.kind === '^' ? f.args : [f, ONE];
      if (isFunction(base, 'sin', 'cos') && isInt(n) && n.q.sign > 0) {
        if (n.q.n > MAX_TIMES) throw new MathLimitError('That power is too large.');
        waves.push(...Array(Number(n.q.n)).fill([base.name[0], base.args[0]]));
      } else front.push(f);
    }
    if (waves.length < 2) {
      out.push(t);
      continue;
    }
    let made = [[mul(...front), ...waves[0]]];
    for (const [kind, b] of waves.slice(1)) {
      made = made.flatMap(([whole, first, a]) => {
        const size = mul(whole, HALF);
        const [both, apart] = [add(a, b), sub(a, b)];
        const name = first === kind ? first + kind : 'sc';
        if (!used.includes(name)) used.push(name);
        // prettier-ignore
        if (first === kind) return [[size, 'c', apart], [kind === 'c' ? size : neg(size), 'c', both]];
        // prettier-ignore
        return [[size, 's', both], [first === 's' ? size : neg(size), 's', apart]]; // sin(a)cos(b), or cos(a)sin(b)
      });
      if (made.length > 512) throw new MathLimitError('That product is too long.');
    }
    out.push(...made.map(([size, kind, a]) => mul(size, fn(kind === 's' ? 'sin' : 'cos', expand(a)))));
  }
  return [expand(add(...out)), used.map((name) => [PRODUCTS[name], null])];
}

/** The steps that make both sides the same, or null. */
export function proof(left, right) {
  const cut = smallest(left, right);
  let [a, b] = ratio(left, cut);
  let [c, d] = ratio(right, cut);
  const steps = [];
  let last = al.equation(left, right);
  const show = (words, one, other) => {
    const line = al.equation(one, other);
    if (toText(line) !== toText(last)) steps.push([words, line]);
    last = line;
  };
  const first =
    hasAngles(left) || hasAngles(right)
      ? 'Write everything with the sine and the cosine of the same angle, and multiply out.'
      : 'Write each side as one fraction, and multiply out.';
  show(first, div(a, b), div(c, d));
  [a, b, c, d] = [a, b, c, d].map(reduce);
  if (b.key === '0' || d.key === '0') return null;
  show('Use sin(a)^2 = 1 - cos(a)^2.', div(a, b), div(c, d));
  if (toText(last[2]) === toText(last[3])) return steps;
  const [p, q] = [reduce(mul(a, d)), reduce(mul(c, b))];
  show('Multiply both sides by both denominators, and do the same again.', p, q);
  return p.key === q.key ? steps : null;
}

/** A place where the two sides have different values. */
export function differentAt(left, right) {
  const names = [...new Set([...letters(left), ...letters(right)])].sort();
  const sizes = hasAngles(left) || hasAngles(right) ? [6, 4, 3].map((k) => div(PI, num(k))) : [];
  const tries = [...sizes, ...[1, 2, 3, -1, 5].map((k) => num(k)), HALF];
  for (let i = 0; i < tries.length; i += 1) {
    const env = Object.fromEntries(names.map((name, j) => [name, tries[(i + j) % tries.length]]));
    try {
      const [a, b] = [left, right].map((side) => al.simplify(subs(side, env)));
      const x = evalf(a);
      if (Math.abs(x - evalf(b)) > 1e-9 * Math.max(1, Math.abs(x))) return [env, a, b];
    } catch (err) {
      al.onlyThese(err, MathDomainError, MathLimitError);
    }
  }
  return null;
}

/** Whether there can be places without a value: a tangent, or a letter below a line. */
export function mayBreak(e) {
  return [...walk(e)].some((f) => {
    if (!letters(f).length) return false;
    if (f.kind === 'f') return !isFunction(f, 'sin', 'cos');
    return f.kind === '^' && letters(f.args[0]).length > 0 && (!isInt(f.args[1]) || f.args[1].q.sign < 0);
  });
}

/** `a*sin(x) + b*cos(x)` as `size*sin(x + angle)`. */
export function oneWave(a, b) {
  const size = al.simplify(power(add(mul(a, a), mul(b, b)), HALF));
  if (a.key === '0') return [size, mul(num(evalf(b) > 0 ? 1 : -1, 2), PI)];
  let angle = fn('atan', al.simplify(div(b, a)));
  if (evalf(a) < 0) angle = add(angle, evalf(b) >= 0 ? PI : neg(PI));
  return [size, al.simplify(angle)];
}
