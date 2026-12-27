/**
 * Formulas for sine, cosine and tangent: angles taken apart and put together,
 * and proofs of identities. Mirrors src/sparkquill/mathkit/trig.py. Every
 * formula is reduced to the sine and cosine of the smallest angle that all of
 * it is made of. There, `sin^2 = 1 - cos^2` leaves exactly one way to write a
 * polynomial, so two sides are equal if they look the same.
 */
import { MathDomainError, MathLimitError, MathUnsolvedError } from '../errors.js';
import * as al from './algebra.js';
import { Q, gcdBig, sortBy } from './rational.js';
// prettier-ignore
import { HALF, ONE, PI, ZERO, add, div, evalf, expand, fn, has, isInt, isNum, letters, mul, neg, num, power, splitCoef, sub, subs, sym, termsOf,
  treeOf, walk } from './expr.js';
import { combinations } from './numbers.js';
import { toText } from './syntax.js';

const CIRCULAR = ['sin', 'cos', 'tan'];
export const INVERSE = ['asin', 'acos', 'atan'];
const MAX_TIMES = 12; // the largest multiple of an angle that is taken apart
const MAX_ANGLES = 4; // different angles in one formula
const MAX_SIZE = 240; // characters; a longer expression isn't reduced by simplify
const MAX_SUM = 120; // terms above and below the line; more of them take too long to reduce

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
  if (both[0].args.length + both[1].args.length > MAX_SUM) return e;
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

// --- inverse functions ------------------------------------------------------

/** Sine and cosine of `asin(u)` and so on, from a right triangle. */
function ofInverse(f) {
  const [u] = f.args;
  if (f.name === 'atan') {
    const side = power(add(ONE, mul(u, u)), neg(HALF));
    return [mul(u, side), side];
  }
  const other = power(sub(ONE, mul(u, u)), HALF);
  return f.name === 'asin' ? [u, other] : [other, u];
}

const isInverse = (f) => isFunction(f, ...INVERSE);

/** `sin(acos(u))` as `sqrt(1 - u^2)`. Works for sums and multiples of such angles, too. */
export function withoutInverse(e) {
  if (!isFunction(e, ...CIRCULAR) || ![...walk(e.args[0])].some(isInverse)) return e;
  let [s, c] = [ZERO, ONE];
  try {
    for (const [k, rest] of partsOf(e.args[0])) {
      let a;
      let b;
      if (rest.key === '#pi') [a, b] = ['sin', 'cos'].map((name) => fn(name, mul(num(k), PI)));
      else if (!k.isInt || !isInverse(rest)) return e;
      else {
        if (k.abs().n > MAX_TIMES) return e;
        const hidden = sym('_');
        const [one, other] = ofInverse(rest);
        const known = { [fn('sin', hidden).key]: one, [fn('cos', hidden).key]: other };
        [a, b] = multiple(hidden, Number(k.abs().n)).map((v) => subs(v, known));
        if (k.sign < 0) a = neg(a);
      }
      [s, c] = [expand(add(mul(s, b), mul(c, a))), expand(sub(mul(c, b), mul(s, a)))];
    }
    if (e.name === 'tan') return div(s, c);
    return e.name === 'sin' ? s : c;
  } catch (err) {
    al.onlyThese(err, MathDomainError, MathLimitError);
    return e;
  }
}

// --- equations --------------------------------------------------------------

/** `a*x + b` as [b, a] when both are numbers, or null. */
function lineOf(e, x) {
  const cs = al.coefficients(expand(e), x);
  return cs?.length === 2 && !cs.some((c) => letters(c).length) ? cs : null;
}

/** Whether the letter stands only inside sines, cosines and tangents of angles such as 2x + 1. */
function isTrigOnly(f, x) {
  const names = letters(f);
  if (names.length !== 1 || names[0] !== x) return false;
  if ([...walk(f)].some((g) => isOpen(g) && !lineOf(g.args[0], x))) return false;
  return !letters(al.mapParts(f, (g) => (isOpen(g) ? ONE : g))).includes(x);
}

const hasFunctions = (es) => es.some((e) => [...walk(e)].some((g) => g.kind === 'f'));
const isSame = (a, b) => toText(a) === toText(b);

/** The same equation without a minus at the front. */
function upright(p) {
  const other = expand(neg(p));
  return say(p).startsWith('-') && !say(other).startsWith('-') ? other : p;
}

/** Solve an equation in which different functions of angles meet, such as `sin(2x) = cos(x)`. False if this is something else. */
export function equationAnswers(left, right, x, out) {
  const f = sub(left, right);
  if (!isTrigOnly(f, x) || new Set([...walk(f)].filter(isOpen).map((g) => g.key)).size < 2) return false;
  const ways = [];
  for (const way of [withOneAngle, withTwoFunctions]) {
    const trial = new al.Solutions(x);
    let found = null;
    try {
      found = way(left, right, x, trial);
    } catch (err) {
      al.onlyThese(err, MathDomainError, MathLimitError, MathUnsolvedError);
    }
    if (found && !trial.rounded.length) {
      ways.push([found, trial]);
      if (!hasFunctions(found)) break; // exact angles: it doesn't get better than that
    }
  }
  if (!ways.length) return false;
  const [found, trial] = ways.find(([es]) => !hasFunctions(es)) ?? ways[0];
  out.steps.push(...trial.steps);
  out.periodic = trial.periodic;
  out.exact = found;
  return true;
}

function withOneAngle(left, right, x, out) {
  const f = sub(left, right);
  const cut = smallest(f);
  if ([...cut.keys()].join() !== x) return null;
  const [above, low] = ratio(f, cut);
  const top = upright(above);
  const angle = mul(num(new Q(1n, cut.get(x))), sym(x));
  if (!isSame(al.equation(expand(f), ZERO), al.equation(top, ZERO))) {
    const words = letters(low).length
      ? 'Write everything with the sine and the cosine of one angle, over one denominator. A fraction is zero when its top is zero.'
      : 'Write everything with the sine and the cosine of one angle, and bring it to one side.';
    out.steps.push([words, al.equation(top, ZERO)]);
  } else if (right.key !== '0') out.steps.push(['Bring everything to one side.', al.equation(top, ZERO)]);
  return zeros(top, angle, x, out, 0);
}

/** A polynomial in the sine and the cosine of one angle as a Map from [i, j] in `sin^i cos^j` to the number in front. */
function gridOf(p, s, c) {
  const terms = new Map();
  for (const t of termsOf(expand(p))) {
    let [i, j] = [0, 0];
    const front = [];
    for (const g of t.kind === '*' ? t.args : [t]) {
      const [base, n] = g.kind === '^' && isInt(g.args[1]) ? [g.args[0], Number(g.args[1].q.n)] : [g, 1];
      if (base.key === s.key) i = n;
      else if (base.key === c.key) j = n;
      else front.push(g);
    }
    if (front.some((g) => letters(s).some((x) => has(g, x)))) throw new MathUnsolvedError('Another function of the angle is in the way.');
    const [, , before] = terms.get(`${i},${j}`) ?? [i, j, ZERO];
    terms.set(`${i},${j}`, [i, j, add(before, mul(...front))]);
  }
  return terms;
}

/** The angles that make a polynomial in the sine and the cosine of one angle zero. */
function zeros(p, angle, x, out, depth) {
  const [s, c] = [fn('sin', angle), fn('cos', angle)];
  const show = { _s: s, _c: c };
  const names = (e) => [s, c].filter((g) => [...walk(e)].some((t) => t.key === g.key)).length;
  if (depth > 4) throw new MathUnsolvedError('That is too deep.');
  if (!names(p)) return [];
  if (names(p) === 1) return al.solveZero(p, x, out, 1);
  for (const [one, other] of [
    ['sin', 'cos'],
    ['cos', 'sin'],
  ]) {
    const q = upright(al.squares(p, one, other));
    if (names(q) === 1) {
      out.steps.push([`Use ${one}(a)^2 = 1 - ${other}(a)^2, so that only one function is left.`, al.equation(q, ZERO)]);
      return al.solveZero(q, x, out, 1);
    }
  }
  const hide = { [s.key]: sym('_s'), [c.key]: sym('_c') };
  for (const q of [p, al.squares(p, 'sin', 'cos'), al.squares(p, 'cos', 'sin')]) {
    const done = al.factor(al.mapParts(q, (g) => hide[g.key] ?? g));
    const parts = (done.kind === '*' ? done.args : [done]).map((g) => (g.kind === '^' && isInt(g.args[1]) ? g.args[0] : g)).filter((g) => letters(g).length);
    if (parts.length > 1 || done.kind === '^') {
      const line = al.equation(subs(done, show), ZERO);
      const before = out.steps.at(-1)?.[1];
      if (!before || !isSame(before, line)) out.steps.push(['Factor.', line]);
      out.steps.push(['A product is zero when one of its factors is zero.', null]);
      return parts.flatMap((g) => zeros(upright(subs(g, show)), angle, x, out, depth + 1));
    }
  }
  const terms = gridOf(p, s, c);
  const rows = [...terms.values()];
  const degree = Math.max(...rows.map(([i, j]) => i + j));
  if (degree === 1 && terms.has('0,0')) return oneWaveZeros(terms, angle, x, out);
  if (rows.every(([i, j]) => (degree - i - j) % 2 === 0)) {
    const q = inTangents(rows, degree, angle);
    if (q) {
      let words = `Divide by ${say(c)}${degree > 1 ? `^${degree}` : ''}, which can't be 0 here. The sine divided by the cosine is the tangent.`;
      if (rows.some(([i, j]) => i + j < degree)) words = `Write sin(a)^2 + cos(a)^2 for 1. ${words}`;
      out.steps.push([words, al.equation(q, ZERO)]);
      return al.solveZero(q, x, out, 1);
    }
  }
  return halfAngleZeros(p, rows, degree, angle, x, out);
}

/** `a*sin + b*cos = number` as one wave. */
function oneWaveZeros(terms, angle, x, out) {
  const [a, b] = ['1,0', '0,1'].map((key) => terms.get(key)[2]);
  let end = neg(terms.get('0,0')[2]);
  let [size, turn] = oneWave(a, b);
  if (evalf(turn) < 0) {
    end = neg(end);
    [size, turn] = oneWave(neg(a), neg(b));
  }
  const wave = mul(size, fn('sin', add(angle, turn)));
  out.steps.push(['Put the sine and the cosine together. They make one wave.', al.equation(wave, end)]);
  return al.undo(wave, end, x, out, 1);
}

/** Everything divided by the highest power of the cosine, or null when the cosine can be 0. */
function inTangents(rows, degree, angle) {
  const flat = new Map();
  for (const [i, j, k] of rows) {
    const more = (degree - i - j) / 2; // 1 is sin^2 + cos^2
    for (let m = 0; m <= more; m += 1) flat.set(i + 2 * m, add(flat.get(i + 2 * m) ?? ZERO, mul(k, num(combinations(BigInt(more), BigInt(m))))));
  }
  if (expand(flat.get(degree) ?? ZERO).key === '0') return null; // where the cosine is 0, the sine isn't, so the left side isn't 0 there
  const t = fn('tan', angle);
  return upright(expand(add(...[...flat].map(([i, k]) => mul(expand(k), power(t, num(i)))))));
}

/** The last way: sine and cosine from the tangent of half the angle. */
function halfAngleZeros(p, rows, degree, angle, x, out) {
  const half = fn('tan', mul(HALF, angle));
  const t = sym('_t');
  const low = add(ONE, mul(t, t));
  const parts = rows.map(([i, j, k]) => mul(k, power(mul(num(2), t), num(i)), power(sub(ONE, mul(t, t)), num(j)), power(low, num(degree - i - j))));
  const q = expand(add(...parts));
  const words = `Write t for ${say(half)}. Then the sine is 2t/(1 + t^2), and the cosine is (1 - t^2)/(1 + t^2).`;
  out.steps.push([words, al.equation(subs(q, { _t: sym('t') }), ZERO)]);
  const found = letters(q).length ? al.solveZero(subs(q, { _t: half }), x, out, 1) : [];
  const atEnd = subs(p, { [fn('sin', angle).key]: ZERO, [fn('cos', angle).key]: neg(ONE) });
  if (expand(atEnd).key === '0') {
    out.periodic = true;
    const end = expand(div(add(PI, mul(num(2), PI, sym('n'))), lineOf(angle, x)[1]));
    out.steps.push(['Half a turn has no such t, so check it on its own. It works, too.', al.equation(sym(x), end)]);
    found.push(end);
  }
  return found;
}

/** `sin(5x) = cos(2x)`: the angles themselves are equal, or they belong to the same point. */
function withTwoFunctions(left, right, x, out) {
  const terms = termsOf(expand(sub(left, right)));
  if (terms.length !== 2) return null;
  const [[k, f], [m, g]] = terms.map(splitCoef);
  if (k.abs().cmp(m.abs()) || !isOpen(f) || !isOpen(g) || (f.name === 'tan') !== (g.name === 'tan')) return null;
  const same = k.cmp(m.neg()) === 0;
  const turn = sym('n');
  let [a, b] = [f, g].map((h) => expand(h.args[0]));
  let pairs;
  let words;
  if (f.name === 'tan') {
    pairs = [[a, add(same ? b : neg(b), mul(PI, turn))]];
    words = 'Equal tangents belong to angles that are half turns apart.';
  } else {
    const name = f.name === 'sin' && g.name === 'sin' ? 'sin' : 'cos';
    if (name === 'cos') {
      const quarter = mul(HALF, PI);
      if (f.name === 'sin') a = sub(quarter, a);
      if (g.name === 'sin') b = sub(quarter, b);
    }
    if (!same) b = name === 'sin' ? neg(b) : sub(PI, b);
    if (f.name !== g.name || !isSame(al.equation(f, same ? g : neg(g)), al.equation(fn(name, a), fn(name, b)))) {
      const sides = [a, b].map((v) => ['call', name, treeOf(expand(v))]);
      out.steps.push([`Write both sides as a ${name === 'sin' ? 'sine' : 'cosine'}.`, ['rel', '=', ...sides]]);
    }
    const whole = mul(num(2), PI, turn);
    // prettier-ignore
    pairs = [[a, add(b, whole)], [a, add(name === 'cos' ? neg(b) : sub(PI, b), whole)]];
    words =
      name === 'cos' ? 'Equal cosines belong to equal or opposite angles.' : 'Equal sines belong to equal angles, or to angles that make half a turn together.';
  }
  const ways = pairs.map(([one, other]) => al.equation(one, f.name === 'tan' ? other : expand(other)));
  out.steps.push([words, ways.length > 1 ? ['or', ...ways] : ways[0]]);
  out.periodic = true;
  const found = [];
  for (const [one, other] of pairs) {
    const cs = al.coefficients(expand(sub(one, other)), x);
    if (cs?.length === 2 && !letters(cs[1]).length) found.push(expand(div(neg(cs[0]), cs[1]))); // else the letter cancels out, and what is left is never true
  }
  return found;
}

/** `pi/6 + 2pi*n` as its start and its step, or null. */
const familyOf = (e) => lineOf(e, 'n');

/** `pi/3 - 2pi*n` with a plus, and `2pi*n - pi` as `2pi*n + pi`. The whole number n can be anything, so the angles stay the same. */
export function tidyLine(e) {
  const line = familyOf(e);
  if (!line) return e;
  let [start, step] = line;
  if (evalf(step) < 0) step = neg(step);
  if (evalf(start) <= -evalf(step) / 2 + 1e-9) start = add(start, step);
  const parts = (evalf(start) / Math.PI) * 24;
  // atan(1/3) - asin(sqrt(10)/10) is 0
  if (hasFunctions([start]) && Math.abs(parts - Math.round(parts)) < 1e-10) start = mul(num(new Q(BigInt(Math.round(parts)), 24n)), PI);
  return al.simplify(add(start, mul(step, sym('n'))));
}

const lcm = (a, b) => (a * b) / gcdBig(a, b);
const mostly = (list, times) => list.reduce(times, 1n);

function odd(k) {
  let out = BigInt(k);
  while (out % 2n === 0n) out /= 2n;
  return out;
}

/** The shortest stretch into which whole steps of all lengths fit, or null. */
function shared(steps) {
  if (!steps.length) return null;
  const sizes = steps.map((e) => al.simplify(div(e, steps[0])));
  if (!sizes.every(isNum)) return null;
  const below = mostly(sizes, (n, k) => lcm(n, k.q.d));
  const above = mostly(sizes, (n, k) => lcm(n, k.q.abs().mul(new Q(below)).n));
  const first = evalf(steps[0]) < 0 ? neg(steps[0]) : steps[0];
  return al.simplify(mul(num(new Q(above, below)), first));
}

/** After how much all functions in `f` start again together, or null. */
export function periodOf(f, x) {
  const steps = [];
  for (const g of [...walk(f)].filter(isOpen)) {
    const line = lineOf(g.args[0], x);
    if (!line) return null;
    steps.push(al.simplify(div(mul(num(g.name === 'tan' ? 1 : 2), PI), line[1])));
  }
  return shared(steps);
}

const FULL = 1e9;

/** Fewer lines for the same angles, without those where the equation has no value, and whether there were any. */
export function tidyFamilies(found, f, x, works) {
  const lines = found.map(familyOf);
  const turn = periodOf(f, x);
  const whole = turn && lines.length && !lines.includes(null) ? shared([turn, ...lines.map((l) => l[1])]) : null;
  if (!whole) return [found, false];
  const size = evalf(whole);
  const points = new Map();
  let isDropped = false;
  let thirds = 1n;
  for (const [start, step] of lines) {
    const count = Math.round(size / Math.abs(evalf(step)));
    thirds = lcm(thirds, odd(count));
    if (points.size + count > 400) return [found, false];
    for (let k = 0; k < count; k += 1) {
      const e = al.simplify(add(start, mul(num(k), step)));
      const part = evalf(e) / size;
      const place = Math.round((part - Math.floor(part)) * FULL) % FULL;
      if (points.has(place)) continue;
      if (works(e)) points.set(place, al.simplify(sub(e, mul(num(Math.floor(part + 1e-9)), whole))));
      else isDropped = true;
    }
  }
  const left = new Map(sortBy([...points], ([place]) => place));
  const out = [];
  while (left.size) {
    const [[place, first]] = left;
    let near = [place];
    for (let count = left.size; count > 1; count -= 1) {
      if (thirds % odd(count)) continue; // three angles in thirds of a turn are easier to read on three lines
      const same = Array.from({ length: count }, (_, j) => Math.round(place + (j * FULL) / count) % FULL);
      const hits = same.map((q) => [q, q - 1, q + 1].find((v) => left.has(v)));
      if (!hits.includes(undefined)) {
        near = hits;
        break;
      }
    }
    out.push(add(first, mul(div(whole, num(near.length)), sym('n'))));
    near.forEach((v) => left.delete(v));
  }
  const best = isDropped || out.length < found.length ? out : found;
  return [
    sortBy(best, (e) => {
      const line = familyOf(e);
      return [line ? evalf(line[0]) : Infinity, e.key];
    }),
    isDropped,
  ];
}

/** The numbers in `pi/6 + 2pi*n` and so on that lie between two ends. */
export function inRange(found, low, high, lowIn, highIn) {
  const [a, b] = [evalf(low), evalf(high)];
  const out = new Map();
  for (const e of found) {
    const line = familyOf(e);
    let tries = [e];
    if (line) {
      const [start, step] = line.map((v) => evalf(v));
      const [first, last] = [(a - start) / step, (b - start) / step].sort((p, q) => p - q);
      if (last - first > 200) throw new MathLimitError('There are too many solutions in that range.', { hint: 'Take a shorter one.' });
      tries = [];
      for (let k = Math.ceil(first - 1e-9); k <= Math.floor(last + 1e-9); k += 1) tries.push(add(line[0], mul(num(k), line[1])));
    }
    for (const v of tries.map((t) => al.simplify(t))) {
      const size = evalf(v);
      let isIn = a < size && size < b;
      if (Math.abs(size - a) < 1e-9) isIn = lowIn;
      else if (Math.abs(size - b) < 1e-9) isIn = highIn;
      if (isIn) out.set(v.key, v);
    }
  }
  return sortBy([...out.values()], (v) => evalf(v));
}
