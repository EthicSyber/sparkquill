/**
 * Integrals with the steps somebody would take by hand, and what they are good
 * for: areas, average values, functions from their slopes. Mirrors
 * src/sparkquill/mathkit/integrals.py. `plan` finds an antiderivative and
 * remembers how, so the steps tell the way that was really taken. Every
 * function that is exported gives back [value, steps, note, table], apart from
 * `integrate` and `definite`.
 */
import { MathConvergenceError, MathDomainError, MathError, MathLimitError, MathUnsolvedError } from '../errors.js';
// prettier-ignore
import { Solutions, asFraction, coefficients, factorPoly, numberTree, onlyThese, pickLetter, polyDiff, polyDiv, polyExpr, polyMul, polyOf,
  simplify, solve, together } from './algebra.js';
import { diff, limit, quad } from './calculus.js';
import { finish, hasEasyExponents, isPower, powerTree, times } from './derivatives.js';
// prettier-ignore
import { HALF, MINUS, ONE, TWO, ZERO, add, compileReal, decimal, div, evalf, expand, fn, has, isInt, isNum, isPositive, isZero, letters, mul,
  neg, num, power, sameValue, splitCoef, sub, subs, sym, termsOf, treeOf, walk, writtenTerms } from './expr.js';
import { Q, sortBy } from './rational.js';
import { toText } from './syntax.js';
import { apart } from './systems.js';
import { inRange, putTogether, takeApart } from './trig.js';

const MAX_STEPS = 40;
const MAX_DEPTH = 5;
const MAX_TRIES = 60;
const MULTIPLY_UP_TO = 6; // polynomials up to this degree are multiplied out
const NAMES = 'uvwpqrsmnk'; // for the inside of a function, one for each level
const [LOOK, LOOKS] = [20, 997]; // how far and how closely to look for crossings that have no exact form
const FAR = 7; // and how far out to compare, in powers of 10, when a limit is infinity
const NOT_THERE = 'The function has no value somewhere between the limits, so this integral does not exist.';
const Q0 = new Q(0);
const Q1 = new Q(1);

const isFloat = (v) => typeof v === 'number';
const say = (v) => (isFloat(v) ? decimal(v) : toText(treeOf(v)));
const treeFor = (v) => (isFloat(v) ? numberTree(decimal(v)) : treeOf(v));
const sizeOf = (v) => (isFloat(v) ? v : evalf(v));
const said = (words) => [words, null];
const isEndless = (e) => has(e, '#inf');
const factorsOf = (e) => (e.kind === '*' ? e.args : [e]);
const lnAbs = (v) => fn('ln', fn('abs', v));
const attempt = (make, ...classes) => {
  try {
    return make();
  } catch (err) {
    onlyThese(err, ...classes);
    return null;
  }
};

/** How deep the search is, and what it has already tried. */
class Way {
  constructor(depth = 0, seen = new Map()) {
    this.depth = depth;
    this.seen = seen;
    this.letter = `#${depth}`;
  }

  deeper() {
    return new Way(this.depth + 1, this.seen);
  }
}

/** An antiderivative, the rule that gave it, and what that rule worked with. */
const found = (value, how, ...parts) => ({ value, how, parts });

// --- finding an antiderivative ----------------------------------------------

/** `a` when `e` is `a*x + b`. */
function linear(e, x) {
  const cs = coefficients(e, x);
  return cs && cs.length === 2 ? cs[1] : null;
}

/** The formulas for one power or function of the letter itself. */
function ofLetter(e, x) {
  const u = sym(x);
  if (e.key === x) return div(power(u, TWO), TWO);
  if (e.kind === '^') {
    const [b, p] = e.args;
    if (b.key === x && !has(p, x)) {
      const up = add(p, ONE);
      return p.key === '-1' ? lnAbs(u) : div(power(u, up), up);
    }
    if (p.key === x && !has(b, x)) return div(e, fn('ln', b));
    if (b.kind !== 'f' || b.args[0].key !== x || (b.name !== 'sin' && b.name !== 'cos')) return null;
    const [s, c] = [fn('sin', u), fn('cos', u)];
    if (p.key === '-2') return b.name === 'cos' ? fn('tan', u) : neg(power(fn('tan', u), MINUS));
    if (p.key === '-1') return lnAbs(b.name === 'cos' ? div(add(ONE, s), c) : div(sub(ONE, c), s));
    return null;
  }
  if (e.kind !== 'f' || e.args[0].key !== x) return null;
  switch (e.name) {
    case 'sin':
      return neg(fn('cos', u));
    case 'cos':
      return fn('sin', u);
    case 'tan':
      return neg(lnAbs(fn('cos', u)));
    case 'sinh':
      return fn('cosh', u);
    case 'cosh':
      return fn('sinh', u);
    case 'tanh':
      return fn('ln', fn('cosh', u));
    case 'abs':
      return div(mul(u, e), TWO);
    default:
      return null;
  }
}

/** The square root of `a*x^2 + b`, or 1 over it. */
function withRoot(e, x) {
  if (e.kind !== '^' || !['1/2', '-1/2'].includes(e.args[1].key)) return null;
  const cs = polyOf(e.args[0], x);
  if (!cs || cs.length !== 3 || cs[1].sign || (cs[2].sign < 0 && cs[0].sign <= 0)) return null;
  const r = power(num(cs[2].abs()), HALF);
  const root = power(e.args[0], HALF);
  const flat = cs[2].sign < 0 ? div(fn('asin', div(mul(sym(x), r), power(num(cs[0]), HALF))), r) : div(lnAbs(add(mul(r, sym(x)), root)), r);
  return e.args[1].key === '-1/2' ? flat : add(div(mul(sym(x), root), TWO), mul(num(cs[0].div(new Q(2))), flat));
}

/** A formula for the letter, or for `a*x + b` in its place. */
function table(e, x) {
  const done = ofLetter(e, x);
  if (done) return found(done, isPower(e, x) ? 'power' : 'known');
  if (e.kind === 'f' || e.kind === '^') {
    const inner = e.args[0].kind === 'f' ? e.args[0].args : [];
    for (const t of [...e.args, ...inner]) {
      const a = t.kind === '+' || t.kind === '*' ? linear(t, x) : null;
      const outer = a && subs(e, { [t.key]: sym('#in') });
      const known = outer && !has(outer, x) && ofLetter(outer, '#in');
      if (known) return found(div(subs(known, { '#in': t }), a), 'inside', t, a, outer, known);
    }
  }
  const root = withRoot(e, x);
  return root && found(root, 'known');
}

function rewritten(e, words, x, way) {
  const inner = plan(e, x, way.deeper());
  return inner && found(inner.value, 'rewrite', words, e, inner);
}

/** A sine and a cosine of the same angle, each with a whole number as its exponent. */
function isPair(fs) {
  const names = fs.map(([b]) => b.kind === 'f' && b.name);
  return fs.length === 2 && names.includes('sin') && names.includes('cos') && fs[0][0].args[0].key === fs[1][0].args[0].key && fs.every(([, p]) => isInt(p));
}

/** `1/(sin(x)*cos(x))` and `sin(x)^2/cos(x)`. */
function fractionOfWaves(e, fs, x, way) {
  const isLow = (p) => p.q.n < 0n && p.q.n >= -8n;
  if (fs.every(([, p]) => isLow(p))) {
    return rewritten(add(...fs.map(([b]) => mul(e, power(b, TWO)))), 'The 1 on top is sin(u)^2 + cos(u)^2.', x, way);
  }
  const [[b, n], [low, m]] = fs[0][1].q.n > 0n ? fs : [fs[1], fs[0]];
  if (!isLow(m) || n.q.n <= 0n || n.q.n > 8n || n.q.n % 2n) return null;
  const rest = power(sub(ONE, power(low, TWO)), num(n.q.n / 2n));
  return rewritten(expand(mul(rest, power(low, m))), `${b.name}(u)^2 is 1 - ${low.name}(u)^2.`, x, way);
}

/** Powers and products of sines, cosines and tangents, written in another way first. */
function waves(e, x, way) {
  const isWave = (f) => f.kind === 'f' && (f.name === 'sin' || f.name === 'cos');
  const isSmall = (p, low) => isInt(p) && p.q.n >= low && p.q.n <= 12n;
  const half = (p) => num(p.q.n / 2n);
  if (e.kind === '^' && e.args[0].kind === 'f' && isSmall(e.args[1], 2n)) {
    const [b, p] = e.args;
    const [u] = b.args;
    if (b.name === 'tan') {
      const less = power(b, num(p.q.n - 2n));
      return rewritten(sub(mul(less, power(fn('cos', u), num(-2))), less), 'tan(u)^2 is 1/cos(u)^2 - 1.', x, way);
    }
    if (isWave(b) && p.q.n % 2n) {
      // one stays for the chain rule, the rest becomes the other one
      const other = b.name === 'sin' ? 'cos' : 'sin';
      const rest = power(sub(ONE, power(fn(other, u), TWO)), half(p));
      return rewritten(mul(b, rest), `${b.name}(u)^2 is 1 - ${other}(u)^2.`, x, way);
    }
  }
  const fs = factorsOf(e).map((f) => (f.kind === '^' ? f.args : [f, ONE]));
  const isMixed = fs.length > 1 && fs.every(([b, p]) => b.kind === 'f' && ['sin', 'cos', 'tan'].includes(b.name) && isInt(p));
  if (isMixed && fs.some(([b]) => b.name === 'tan')) return rewritten(withoutTangents(e), 'tan(u) is sin(u)/cos(u).', x, way);
  const below = isPair(fs) && fractionOfWaves(e, fs, x, way);
  if (below) return below;
  if (!fs.every(([b, p]) => isWave(b) && isSmall(p, 1n))) return null;
  const odd = fs.find(([, p]) => p.q.n % 2n);
  if (fs.length === 2 && odd && fs[0][0].args[0].key === fs[1][0].args[0].key) {
    const [b, p] = odd;
    const [other, count] = fs.find((f) => f !== odd);
    const rest = power(sub(ONE, power(other, TWO)), half(p));
    return rewritten(mul(b, power(other, count), rest), `${b.name}(u)^2 is 1 - ${other.name}(u)^2.`, x, way);
  }
  const [flat] = putTogether(e);
  if (flat.kind !== '+' && (flat.key === e.key || flat.kind === 'f')) return null;
  return rewritten(flat, 'Write it as a sum of waves, without products.', x, way);
}

const withoutTangents = (e) => {
  const changes = {};
  for (const t of walk(e)) if (t.kind === 'f' && t.name === 'tan') changes[t.key] = div(fn('sin', t.args[0]), fn('cos', t.args[0]));
  return subs(e, changes);
};

/** `1/cos(u)^3` and the like: integration by parts lowers the power by 2. */
function lower(e, x, way) {
  if (e.kind !== '^' || e.args[0].kind !== 'f' || !['sin', 'cos'].includes(e.args[0].name) || !isInt(e.args[1])) return null;
  const [b, p] = e.args;
  const n = -p.q.n;
  const a = n >= 3n && n <= 12n ? linear(b.args[0], x) : null;
  if (!a) return null;
  const other = b.name === 'cos' ? fn('sin', b.args[0]) : neg(fn('cos', b.args[0]));
  const first = div(mul(other, power(b, num(1n - n))), mul(a, num(n - 1n)));
  const k = num(n - 2n, n - 1n);
  const rest = power(b, num(2n - n));
  const inner = plan(rest, x, way.deeper());
  return inner && found(add(first, mul(k, inner.value)), 'lower', first, k, rest, inner);
}

const isRoot = (f) => f.kind === '^' && isNum(f.args[1]) && f.args[1].q.d === 2n;

/** What to put in place of `front*x/side`, for each of the three triangles, and the way back. */
function triangleFor(cs, side, front, name, x, plain) {
  const w = sym(name);
  const [s, c] = [fn('sin', w), fn('cos', w)];
  const size = div(side, front);
  const long = mul(front, sym(x));
  const t = div(long, side);
  if (cs[2].sign < 0) {
    return { place: mul(size, s), other: mul(side, c), step: mul(size, c), sine: t, cosine: div(plain, side), angle: fn('asin', t) };
  }
  if (cs[0].sign > 0) {
    const step = div(size, power(c, TWO));
    return { place: div(mul(size, s), c), other: div(side, c), step, sine: div(long, plain), cosine: div(side, plain), angle: fn('atan', t) };
  }
  const step = div(mul(size, s), power(c, TWO));
  const [cosine, angle] = [power(t, MINUS), fn('acos', power(fn('abs', t), MINUS))];
  return { place: div(size, c), other: div(mul(side, s), c), step, sine: div(plain, long), cosine, angle };
}

/** `sqrt(a^2 - x^2)` and the like, times a power of the letter: the root is a side of a right triangle. */
function triangle(e, x, way) {
  const fs = factorsOf(e);
  const root = fs.find((f) => isRoot(f) && f.args[0].kind === '+');
  const cs = root && polyOf(root.args[0], x);
  if (!cs || cs.length !== 3 || fs.some((f) => f !== root && !coefficients(f, x) && !isPower(f, x))) return null;
  const others = fs.filter((f) => f !== root);
  const [inside, half] = root.args;
  const name = way.letter;
  const w = sym(name);
  if (cs[1].sign) {
    // complete the square first
    const h = num(new Q(0).sub(cs[1]).div(new Q(2).mul(cs[2])));
    const moved = { [x]: add(w, h) };
    const under = power(expand(subs(inside, moved)), half);
    return put(sub(sym(x), h), expand(mul(under, ...others.map((f) => subs(f, moved)))), x, way);
  }
  if (cs[0].sign <= 0 && cs[2].sign <= 0) return null;
  const side = power(num(cs[0].abs()), HALF);
  const front = power(num(cs[2].abs()), HALF);
  const plain = power(inside, HALF);
  const { place, other, step, sine, cosine, angle } = triangleFor(cs, side, front, name, x, plain);
  const rest = simplify(mul(power(other, num(half.q.mul(new Q(2)))), step, ...others.map((f) => subs(f, { [x]: place }))));
  const inner = plan(rest, name, way.deeper());
  if (!inner) return null;
  const [s, c] = [fn('sin', w), fn('cos', w)];
  const [whole] = takeApart(inner.value);
  let flat;
  if (cs[2].sign < 0) {
    // only one cosine, so that everything has the same root
    const changes = {};
    for (const t of walk(whole)) {
      if (t.kind !== '^' || t.args[0].key !== c.key || !isInt(t.args[1]) || t.args[1].q.n <= 1n) continue;
      const { n } = t.args[1].q;
      changes[t.key] = mul(power(sub(ONE, power(s, TWO)), num(n / 2n)), power(c, num(n % 2n)));
    }
    flat = expand(subs(whole, changes));
  } else {
    // these logarithms are shorter without a number that goes into C
    const [p, q] = [lnAbs(div(add(ONE, s), c)), lnAbs(div(sub(ONE, c), s))];
    const [apartOne] = takeApart(subs(inner.value, { [p.key]: sym('#p'), [q.key]: sym('#q') }));
    flat = subs(apartOne, { '#p': lnAbs(add(mul(front, sym(x)), plain)), '#q': lnAbs(div(sub(plain, side), sym(x))) });
  }
  const value = subs(withoutTangents(flat), { [s.key]: sine, [c.key]: cosine, [name]: angle });
  return found(value, 'triangle', place, simplify(step), other, plain, rest, name, inner, simplify(sine), simplify(cosine), whole);
}

/** `e` over the derivative of `t`, with `u` for `t`, or null if `x` doesn't go away. */
function swapIn(e, t, x, u) {
  const d = together(diff(t, x));
  if (isZero(d)) return null;
  const changes = { [t.key]: u };
  let back = u;
  let moving = termsOf(t).filter((s) => has(s, x));
  if (moving.length === 1 && termsOf(t).length > 1) {
    // with u = x^2 + 1, x^2 is u - 1
    const [only] = moving;
    back = div(sub(u, sub(t, only)), mul(...factorsOf(only).filter((f) => !has(f, x))));
    moving = [mul(...factorsOf(only).filter((f) => has(f, x)))];
    changes[moving[0].key] = back;
  }
  if (moving.length === 1 && moving[0].kind === '^') {
    // e^(2x) is the square of e^x
    for (const w of walk(e)) {
      if (w.kind !== '^' || w.args[0].key !== moving[0].args[0].key) continue;
      const count = simplify(div(w.args[1], moving[0].args[1]));
      if (isInt(count)) changes[w.key] = power(back, count);
    }
  }
  let rest = null;
  for (const shorten of [(v) => v, together, withoutTangents]) {
    rest = subs(shorten(div(e, d)), changes);
    if (has(rest, x)) rest = shorten(div(subs(e, changes), d));
    if (!has(rest, x)) break;
  }
  if (has(rest, x) && moving.length === 1 && moving[0].key === x) rest = subs(rest, { [x]: back });
  if (has(rest, x)) return null;
  const flat = termsOf(expand(rest));
  return flat.length <= MULTIPLY_UP_TO + 1 && flat.every((s) => isPower(s, u.key)) ? expand(rest) : rest;
}

/** `x^2` for `x^4`, and `e^x` for `e^(2x)`. */
function rootsOf(t, x) {
  if (t.kind !== '^') return [];
  const [b, p] = t.args;
  if (b.key === x && isInt(p) && p.q.n > 3n) {
    const out = [];
    for (let k = 2n; k < p.q.n; k += 1n) if (p.q.n % k === 0n) out.push(power(b, num(k)));
    return out;
  }
  const [count] = splitCoef(p);
  return !has(b, x) && count.isInt && count.abs().n > 1n ? [power(b, div(p, num(count)))] : [];
}

/** What could be called u: sums first, plain powers of the letter last. */
function insides(e, x) {
  const out = new Map();
  for (const t of walk(e)) {
    for (const a of [t, ...(t.kind === 'f' || t.kind === '^' ? t.args : [])]) {
      if (!has(a, x) || a.key === x || a.key === e.key || (a.kind === '^' && isNum(a.args[1]) && a.args[0].key !== x)) continue;
      out.set(a.key, a);
      for (const smaller of rootsOf(a, x)) out.set(smaller.key, smaller);
    }
  }
  const rank = (t) => (t.kind === '+' ? 0 : t.kind === '^' && isNum(t.args[1]) ? 2 : 1);
  return sortBy([...out.values()], (t) => [rank(t), t.key.length, t.key]);
}

function swaps(e, x, u) {
  const out = [];
  for (const t of insides(e, x)) {
    if (t.kind === '*' && linear(t, x)) continue; // u = 2x alone helps with nothing
    const rest = attempt(() => swapIn(e, t, x, u), MathUnsolvedError, MathDomainError, MathLimitError);
    if (rest) out.push([t, rest]);
  }
  return out;
}

/** A number times one power or function of `u`. */
function isSingle(e, u) {
  const fs = factorsOf(e).filter((f) => has(f, u));
  return e.kind !== '+' && (!fs.length || (fs.length === 1 && Boolean(ofLetter(fs[0], u))));
}

function put(t, rest, x, way) {
  const inner = plan(rest, way.letter, way.deeper());
  return inner && found(subs(inner.value, { [way.letter]: t }), 'swap', t, rest, way.letter, inner);
}

/** The first plan that works out, or null. */
function firstPut(list, x, way) {
  for (const [t, rest] of list) {
    const done = put(t, rest, x, way);
    if (done) return done;
  }
  return null;
}

const isBelow = (e) => isNum(factorsOf(e)[0]) && factorsOf(e)[0].q.sign < 0;

/** The chain rule backwards: the derivative of the inside is there, and only one power or function is left. */
function easySwap(front, list, x, way) {
  const easy = list.filter(([, rest]) => isSingle(rest, way.letter)).map(([t, rest]) => [t, rest, mul(front, rest)]);
  const best = easy.filter(([, rest]) => has(rest, way.letter));
  const order = [...best.filter(([, rest]) => !isBelow(rest)), ...best, ...easy];
  return firstPut(
    order.map(([t, , whole]) => [t, whole]),
    x,
    way,
  );
}

function plan(e, x, way = new Way()) {
  const before = way.seen.get(e.key);
  if (before && before[0] <= way.depth) return before[1];
  if (way.depth > MAX_DEPTH || way.seen.size > MAX_TRIES) return null;
  way.seen.set(e.key, [way.depth, null]);
  const out = search(e, x, way);
  way.seen.set(e.key, [way.depth, out]);
  return out;
}

function search(e, x, way) {
  if (!has(e, x)) return found(mul(e, sym(x)), 'still');
  if (e.kind === '+') {
    const out = [];
    for (const t of e.args) {
      out.push(plan(t, x, way));
      if (!out.at(-1)) return null;
    }
    return found(add(...out.map((f) => f.value)), 'sum', ...e.args.map((t, i) => [t, out[i]]));
  }
  const front = mul(...factorsOf(e).filter((f) => !has(f, x)));
  if (front.key !== '1') {
    const rest = mul(...factorsOf(e).filter((f) => has(f, x)));
    const easy = table(rest, x) ? null : easySwap(front, swaps(rest, x, sym(way.letter)), x, way);
    if (easy) return easy;
    const inner = plan(rest, x, way);
    return inner && found(mul(front, inner.value), 'factor', front, rest, inner);
  }
  const known = (isRoot(e) && e.args[1].key === '1/2' && triangle(e, x, way)) || table(e, x) || lower(e, x, way);
  if (known) return known;
  const list = swaps(e, x, sym(way.letter));
  const easy = easySwap(ONE, list, x, way);
  if (easy) return easy;
  const flat = expand(e);
  if (flat.kind === '+' && flat.args.every((t) => isPower(t, x))) {
    const cs = coefficients(flat, x);
    if (!cs || cs.length <= MULTIPLY_UP_TO + 1) {
      const inner = plan(flat, x, way);
      return inner && found(inner.value, 'expand', flat, inner);
    }
  }
  const out = rational(e, x) || waves(e, x, way) || firstPut(list, x, way) || triangle(e, x, way) || partsOf(e, x, way);
  if (out || flat.kind !== '+') return out;
  const inner = plan(flat, x, way.deeper());
  return inner && found(inner.value, 'expand', flat, inner);
}

/** A logarithm, an inverse function or a polynomial, times something with a known integral. */
function partsOf(e, x, way) {
  const fs = factorsOf(e);
  for (const first of ['ln', 'log', 'asin', 'acos', 'atan', 'poly']) {
    for (const f of fs) {
      const base = f.kind === '^' && isInt(f.args[1]) && f.args[1].q.sign > 0 ? f.args[0] : f;
      if (first === 'poly' ? !coefficients(f, x) : !(base.kind === 'f' && base.name === first)) continue;
      const other = mul(...fs.filter((o) => o !== f));
      const g = plan(other, x, way.deeper());
      if (!g || g.value.key === e.key) continue;
      const left = simplify(mul(g.value, diff(f, x)));
      const rest = plan(expand(left), x, way.deeper());
      if (rest) return found(sub(mul(f, g.value), rest.value), 'parts', f, other, g.value, left, rest);
    }
  }
  const wave = fs.filter((f) => f.kind === 'f' && (f.name === 'sin' || f.name === 'cos'));
  const rest = mul(...fs.filter((f) => !wave.includes(f)));
  if (wave.length !== 1 || rest.kind !== '^' || has(rest.args[0], x)) return null;
  // e^(ax) times a wave
  const [u] = wave[0].args;
  const a = linear(mul(rest.args[1], fn('ln', rest.args[0])), x);
  const b = linear(u, x);
  if (!a || !b) return null;
  const [s, c] = [fn('sin', u), fn('cos', u)];
  const top = wave[0].name === 'sin' ? sub(mul(a, s), mul(b, c)) : add(mul(a, c), mul(b, s));
  return found(div(mul(rest, top), add(mul(a, a), mul(b, b))), 'twice');
}

/** Partial fractions. */
function rational(e, x) {
  const [top, low] = asFraction(e);
  let a = polyOf(top, x);
  const b = polyOf(low, x);
  if (!a || !b || b.length < 2) return null;
  let whole;
  [whole, a] = polyDiv(a, b);
  const out = whole.map((c, k) => mul(num(c.div(new Q(k + 1))), power(sym(x), num(k + 1))));
  if (a.length === 1 && !a[0].sign) return found(add(...out), 'expand', polyExpr(whole, x), plan(polyExpr(whole, x), x));
  const [c, fs] = factorPoly(b);
  if (fs.some(([f, k]) => f.length > 3 || (f.length === 3 && k > 1))) return null;
  // unknowns: A/(f^j) for first-degree factors, (Ax + B)/f for quadratic ones
  const n = b.length - 1;
  const columns = [];
  const made = [];
  for (const [f, k] of fs) {
    for (let j = 1; j <= k; j += 1) {
      let rest = [c];
      for (const [g, m] of fs) for (let r = g === f ? m - j : m; r > 0; r -= 1) rest = polyMul(rest, g);
      columns.push(rest);
      made.push([f, j, false]);
      if (f.length === 3) {
        columns.push(polyMul(rest, [Q0, Q1]));
        made.push([f, j, true]);
      }
    }
  }
  const rows = Array.from({ length: n }, (_, i) => [...columns, a].map((col) => col[i] || Q0));
  for (let i = 0; i < n; i += 1) {
    // the matrix is always invertible here
    let k = i;
    while (!rows[k][i].sign) k += 1;
    [rows[i], rows[k]] = [rows[k], rows[i]];
    const lead = rows[i][i];
    rows[i] = rows[i].map((v) => v.div(lead));
    for (let r = 0; r < n; r += 1) {
      const by = rows[r][i];
      if (r !== i && by.sign) rows[r] = rows[r].map((v, m) => v.sub(by.mul(rows[i][m])));
    }
  }
  const solved = rows.map((row) => row.at(-1));
  const two = new Q(2);
  made.forEach(([f, j, up], i) => {
    if (up) return;
    const fx = polyExpr(f, x);
    if (f.length === 2) {
      const v = num(solved[i].div(f[1]));
      out.push(j === 1 ? mul(v, lnAbs(fx)) : mul(v, num(1, 1 - j), power(fx, num(1 - j))));
      return;
    }
    const [q, p] = [solved[i], solved[i + 1]];
    const d = num(new Q(4).mul(f[2]).mul(f[0]).sub(f[1].mul(f[1])));
    const s = polyExpr(polyDiff(f), x);
    const left = q.sub(p.mul(f[1]).div(two.mul(f[2])));
    out.push(mul(num(p.div(two.mul(f[2]))), lnAbs(fx)));
    if (d.q.sign > 0) {
      const root = power(d, HALF);
      out.push(mul(num(two.mul(left)), power(root, MINUS), fn('atan', div(s, root))));
    } else {
      const root = power(neg(d), HALF);
      out.push(mul(num(left), power(root, MINUS), lnAbs(div(sub(s, root), add(s, root)))));
    }
  });
  return found(add(...out), 'apart');
}

/** Surely positive for every `x`: `x^2 + 1`, `e^x + 1` and the like. */
function isAboveZero(e, x) {
  const p = polyOf(e, x);
  if (p && p.length === 3 && p[2].sign > 0 && p[1].mul(p[1]).sub(new Q(4).mul(p[2]).mul(p[0])).sign < 0) return true;
  const isLevel = (t) => (t.kind === '^' && isNum(t.args[1]) && t.args[1].q.n % 2n === 0n) || (t.kind === 'f' && t.name === 'abs');
  const ts = termsOf(e);
  return ts.every((t) => factorsOf(t).every((f) => isPositive(f) || isLevel(f))) && ts.some(isPositive);
}

/** The shortest form: a sum of powers stays a sum, and no absolute value stands around something positive. */
function tidy(value, e, x) {
  const out = termsOf(e).every((t) => isPower(t, x)) ? expand(value) : simplify(value);
  const sure = {};
  for (const t of walk(out)) if (t.kind === 'f' && t.name === 'abs' && isAboveZero(t.args[0], x)) [sure[t.key]] = t.args;
  for (const t of walk(out)) {
    // a square that was completed is multiplied out again under a root
    const isSquare = (v) => v.kind === '^' && v.args[0].kind === '+';
    if (isRoot(t) && termsOf(t.args[0]).some((v) => isSquare(splitCoef(v)[1])) && coefficients(t.args[0], x)) {
      sure[t.key] = power(expand(t.args[0]), t.args[1]);
    }
  }
  return Object.keys(sure).length ? subs(out, sure) : out;
}

/** The function and the plan that led to it. */
function backwards(e, x) {
  const way = plan(e, x);
  if (way) {
    const out = add(...termsOf(tidy(way.value, e, x)).filter((t) => has(t, x))); // any other number is part of C
    if (sameValue(diff(out, x), e)) return [out, way];
  }
  throw new MathUnsolvedError("SparkQuill can't find this integral in exact form.", { hint: 'With two limits, nint gives it as a decimal.' });
}

/** An antiderivative, without the `+ C`. It is checked by taking its derivative. */
export const integrate = (e, x) => backwards(e, x)[0];

// --- telling how --------------------------------------------------------------

/** With the letters a reader sees in place of the ones used inside. */
const shown = (e, names) => subs(e, Object.fromEntries(Object.entries(names).map(([k, v]) => [k, sym(v)])));
const integralOf = (e, x) => ['call', 'integrate', treeOf(e), ['sym', x]];

function powers(e, x) {
  const out = treeOf(tidy(plan(e, x).value, e, x));
  const ts = writtenTerms(e);
  const isLog = (t) => !has(simplify(mul(t, sym(x))), x);
  const logs = ts.filter(isLog);
  const others = ts.filter((t) => !isLog(t));
  const first = hasEasyExponents(e, x) || !others.length ? [] : [['Write it with exponents.', powerTree(e)]];
  let words = others.some((t) => has(t, x)) ? 'The exponent gets 1 bigger, and then you divide by the new exponent.' : '';
  if (!words && !logs.length) return [[`${say(e)} is the slope of a straight line.`, out]];
  if (logs.length) {
    words += `${words ? ' But ' : ''}${say(logs[0])} comes from a logarithm, because the derivative of ln(abs(${x})) is 1/${x}.`;
  }
  return [...first, [ts.length > 1 ? `Go term by term. ${words}` : words, out]];
}

/** The steps that lead to the plan `way`. The last one has the result, perhaps not in its shortest form. */
function explain(e, way, x, names) {
  const value = treeOf(tidy(way.value, e, x));
  if (termsOf(e).every((t) => isPower(t, x))) return powers(e, x);
  const { parts } = way;
  switch (way.how) {
    case 'sum': {
      const plans = Object.fromEntries(parts.map(([t, f]) => [t.key, f]));
      const steps = [];
      const plain = add(...parts.map(([t]) => t).filter((t) => isPower(t, x)));
      if (!isZero(plain)) steps.push(said(`Go term by term. ${say(plain)} becomes ${say(tidy(plan(plain, x).value, plain, x))}.`));
      for (const t of writtenTerms(e)) if (!isPower(t, x)) steps.push(...explain(t, plans[t.key], x, names));
      return [...steps, ['Put the terms together.', value]];
    }
    case 'factor': {
      const [front, rest, inner] = parts;
      return [...explain(rest, inner, x, names), [`The factor ${say(front)} in front stays.`, value]];
    }
    case 'inside': {
      const [t, a, outer, done] = parts;
      const seen = { '#in': names[0] };
      const next = a.key === '1' ? 'so nothing else changes' : `so divide by ${say(a)}`;
      return [
        said(`Inside is ${names[0]} = ${say(t)}. An antiderivative of ${say(shown(outer, seen))} is ${say(shown(simplify(done), seen))}.`),
        [`The slope of the inside is ${say(a)}, ${next}.`, value],
      ];
    }
    case 'expand':
      return [[asFraction(e)[1].key === '1' ? 'Multiply out.' : 'Divide first.', treeOf(parts[0])], ...explain(parts[0], parts[1], x, names)];
    case 'rewrite':
      return [[parts[0], treeOf(parts[1])], ...explain(parts[1], parts[2], x, names)];
    case 'swap':
      return explainSwap(parts, x, names, value);
    case 'parts': {
      const [f, other, , left, rest] = parts;
      const g = simplify(parts[2]);
      return [
        said(`Read this as f*g' with f = ${say(f)} and g' = ${say(other)}. So f' = ${say(simplify(diff(f, x)))} and g = ${say(g)}.`),
        ["Integration by parts gives f*g minus the integral of f'*g:", ['add', treeOf(mul(f, g)), ['neg', integralOf(left, x)]]],
        ...explain(expand(left), rest, x, names),
        ['Put it together.', value],
      ];
    }
    case 'lower': {
      const [first, k, rest, inner] = parts;
      return [
        ['Integration by parts lowers the power by 2:', ['add', treeOf(first), times(treeOf(k), integralOf(rest, x))]],
        ...explain(rest, inner, x, names),
        ['Put it together.', value],
      ];
    }
    case 'triangle':
      return explainTriangle(parts, x, names, value);
    case 'twice':
      return [['Integration by parts, done twice, brings the same integral back. Solve for it.', value]];
    case 'apart': {
      const split = attempt(() => apart(e), MathError);
      if (split && (!split[2] || (split[0].key !== e.key && split[0].kind === '+'))) {
        return [
          ['Take the fraction apart into simpler ones.', treeOf(split[0])],
          ['Go term by term.', value],
        ];
      }
      break;
    }
    default:
  }
  return [[`The derivative of ${say(tidy(way.value, e, x))} is ${say(e)}, so this is the way back.`, value]];
}

/** The same plan with other letters in it. */
function renamed(way, names) {
  const change = (v) => {
    if (Array.isArray(v)) return v.map(change);
    if (v?.how) return renamed(v, names);
    return v?.kind ? shown(v, names) : v;
  };
  return { value: change(way.value), how: way.how, parts: change(way.parts) };
}

/** `du = 2x*dx` */
function smallChange(t, u, x) {
  const d = simplify(diff(t, x));
  const [top, low] = asFraction(d);
  if (top.key === '1' || top.key === '-1') {
    const start = `d${u} = ${top.key === '1' ? '' : '-'}d${x}`;
    if (low.key === '1') return start;
    return `${start}/${low.kind === '*' || low.kind === '+' ? `(${say(low)})` : say(low)}`;
  }
  return d.kind === '+' ? `d${u} = (${say(d)})*d${x}` : `d${u} = ${say(d)}*d${x}`;
}

const substitute = (t, rest, u, x) => [`Substitute ${u} = ${say(t)}. Its derivative gives ${smallChange(t, u, x)}.`, integralOf(rest, u)];

function explainSwap([t, inside, name, inner], x, names, value) {
  const [u] = names;
  const rest = shown(inside, { [name]: u });
  return [substitute(t, rest, u, x), ...explain(rest, renamed(inner, { [name]: u }), u, names.slice(1)), [`Put ${say(t)} back in for ${u}.`, value]];
}

function explainTriangle([place, step, other, plain, inside, name, inner, sine, cosine, whole], x, names, value) {
  const w = names.includes('w') ? 'w' : names[0];
  const seen = { [name]: w };
  const show = (e) => say(shown(e, seen));
  const rest = shown(inside, seen);
  const isWave = (t) => t.kind === 'f' && (t.name === 'sin' || t.name === 'cos');
  const isDouble = [...walk(inner.value)].some((t) => isWave(t) && t.args[0].key !== name);
  const start = `The root is a side of a right triangle. Substitute ${x} = ${show(place)}. Then d${x} = ${show(step)}*d${w}`;
  return [
    [`${start}, and ${say(plain)} becomes ${show(simplify(other))}.`, integralOf(rest, w)],
    ...explain(rest, renamed(inner, seen), w, names.replace(w, '')),
    ...(isDouble ? [['Take the double angles apart.', treeOf(shown(whole, seen))]] : []),
    [`In the triangle, sin(${w}) = ${say(sine)} and cos(${w}) = ${say(cosine)}. Put them back in.`, value],
  ];
}

const freeNames = (e) => [...NAMES].filter((n) => !has(e, n)).join('');

function howTo(e, f, way, x) {
  const names = freeNames(e);
  const steps = names.length > MAX_DEPTH + 2 ? finish(explain(e, way, x, names), f) : [];
  return steps.length <= MAX_STEPS ? steps : [];
}

// --- between two limits -------------------------------------------------------

/** The value of the antiderivative at one limit, and how to say so. */
function endOf(f, x, at, side) {
  const v = isEndless(at) ? null : attempt(() => simplify(subs(f, { [x]: at })), MathDomainError);
  if (v) return [v, `at ${x} = ${say(at)} it is ${say(v)}`];
  const near = limit(f, x, at, side); // an open end, such as ln(x) at 0
  return [near, `toward ${x} = ${say(at)} it goes to ${say(near)}`];
}

/** `ln(2)` for `-ln(1/2)`. */
export function upright(e) {
  const turned = termsOf(e).map((t) => {
    const [c, log] = splitCoef(t);
    const turn = c.sign < 0 && log.kind === 'f' && log.name === 'ln' && isNum(log.args[0]) && log.args[0].q.cmp(Q1) < 0;
    return turn ? mul(num(c.abs()), fn('ln', power(log.args[0], MINUS))) : t;
  });
  return add(...turned);
}

/** The exact integral from `a` to `b` with its steps, checked against a numeric one. */
export function definite(e, x, a, b) {
  const made = attempt(() => backwards(e, x), MathUnsolvedError);
  if (!made) {
    const cut = withoutAbs(e, x, a, b);
    if (cut) return cut;
    backwards(e, x); // raises the error again
  }
  const [f, way] = made;
  const [low, one] = endOf(f, x, a, 1);
  const [high, two] = endOf(f, x, b, -1);
  if (isEndless(low) || isEndless(high)) throw new MathDomainError('This integral does not settle on a value: it grows without end.');
  const out = upright(simplify(sub(high, low)));
  // a polynomial has a value everywhere
  if (![...letters(e).filter((n) => n !== x), ...letters(a), ...letters(b)].length && !coefficients(e, x)) {
    let guess = attempt(() => quad(compileReal(e), x, evalf(a), evalf(b)), MathDomainError, MathConvergenceError);
    if (guess === null && isRightInside(e, f, x, a, b)) guess = evalf(out);
    if (guess === null || Math.abs(guess - evalf(out)) > 1e-4 * Math.max(1, Math.abs(guess))) throw new MathDomainError(NOT_THERE);
  }
  const steps = howTo(e, f, way, x);
  const first = steps.length > 1 ? steps : [];
  return [
    out,
    [
      ...first,
      [first.length ? 'This is an antiderivative:' : 'Find an antiderivative.', treeOf(f)],
      said(`Put in the limits: ${two}, and ${one}.`),
      ['Subtract the value at the lower limit from the one at the upper limit.', treeOf(out)],
    ],
  ];
}

/** Whether the antiderivative fits everywhere but at the very ends, where a function such as 1/sqrt(1 - x^2) may have no value. */
function isRightInside(e, f, x, a, b) {
  const [low, high] = [evalf(a), evalf(b)].sort((p, q) => p - q);
  if (low === -Infinity) return false;
  let spots = [low + (high - low) * 1e-4, high - (high - low) * 1e-4];
  if (high === Infinity) spots = [low + 1e-4, ...Array.from({ length: FAR }, (_, k) => low + 10 ** k)]; // a long way, in pieces that get longer
  const works = () => {
    const [run, height] = [compileReal(f), compileReal(e)];
    return spots.slice(1).every((q, i) => {
      const gain = run({ [x]: q }) - run({ [x]: spots[i] });
      return Math.abs(quad(height, x, spots[i], q) - gain) <= 1e-6 * Math.max(1, Math.abs(gain));
    });
  };
  return attempt(works, MathDomainError, MathConvergenceError) || false;
}

/** Splits the integral where the inside of an absolute value is 0. */
function withoutAbs(e, x, a, b) {
  const signs = new Map();
  for (const t of walk(e)) if (t.kind === 'f' && t.name === 'abs' && has(t, x)) signs.set(t.key, t.args[0]);
  if (!signs.size || letters(e).join() !== x || [a, b].some((v) => letters(v).length || isEndless(v))) return null;
  if (evalf(a) > evalf(b)) {
    const [value, steps] = definite(e, x, b, a);
    return [neg(value), [...steps, ['The limits are the other way around, so the sign changes.', treeOf(neg(value))]]];
  }
  const places = new Map();
  for (const u of signs.values()) {
    const zeros = solve(u, ZERO, x);
    if (zeros.rounded.length) return null;
    for (const p of inRange(zeros.exact, a, b, false, false)) places.set(p.key, p);
  }
  const spots = [a, ...sortBy([...places.values()], (p) => [evalf(p)]), b];
  const steps = [
    places.size
      ? ['Split it where the inside of the absolute value is 0:', ['seq', ...spots.slice(1, -1).map(treeOf)]]
      : said('Between the limits, the inside of the absolute value keeps its sign.'),
  ];
  let out = ZERO;
  spots.slice(1).forEach((q, i) => {
    const p = spots[i];
    const middle = (evalf(p) + evalf(q)) / 2;
    const changes = Object.fromEntries([...signs].map(([key, u]) => [key, evalf(u, { [x]: middle }) > 0 ? u : neg(u)]));
    const plain = subs(e, changes);
    const [value] = definite(plain, x, p, q);
    out = add(out, value);
    steps.push([`From ${say(p)} to ${say(q)} it is ${say(expand(plain))}, which gives:`, treeOf(value)]);
  });
  out = simplify(out);
  return [out, spots.length > 2 ? [...steps, ['Add the parts.', treeOf(out)]] : steps];
}

// --- the tools ------------------------------------------------------------------

const plusC = (f) => {
  const t = treeOf(f);
  return ['add', ...(t[0] === 'add' ? t.slice(1) : [t]), ['sym', 'C']];
};

export function antiderivative(e, x) {
  const [f, way] = backwards(e, x);
  return [plusC(f), howTo(e, f, way, x), 'C is any number.', null];
}

/** Integration by parts with the factor to take the derivative of. The rest is read as g'. */
export function byParts(e, f, a = null, b = null) {
  const x = pickLetter(e);
  if (!has(f, x)) throw new MathDomainError(`The part to take the derivative of needs an ${x}.`, { hint: 'An example: byparts(x*e^x, x).' });
  const other = simplify(div(e, f));
  const inner = plan(other, x);
  if (!inner) {
    throw new MathUnsolvedError(`SparkQuill can't find an antiderivative of the rest, ${say(other)}.`, { hint: 'Take the derivative of another part.' });
  }
  const g = tidy(inner.value, other, x);
  const left = simplify(mul(g, diff(f, x)));
  const steps = [
    said(`Read this as f*g' with f = ${say(f)} and g' = ${say(other)}. So f' = ${say(simplify(diff(f, x)))} and g = ${say(g)}.`),
    ["Integration by parts gives f*g minus the integral of f'*g:", ['add', treeOf(mul(f, g)), ['neg', integralOf(left, x)]]],
  ];
  const [out] = backwards(e, x);
  const rest = attempt(() => backwards(expand(left), x), MathUnsolvedError);
  if (rest) steps.push(...howTo(expand(left), ...rest, x), ['Put it together.', treeOf(out)]);
  else steps.push(['This choice makes it harder. Another one leads to:', treeOf(out)]);
  if (!a || !b) return [plusC(out), steps, 'C is any number.', null];
  const [value, more] = definite(e, x, a, b);
  return [value, [...steps, ...more.slice(-2)], '', null];
}

/** The inside of a single function of `a*x + b`. */
function straight(e, x, u) {
  const out = [];
  for (const t of insides(e, x)) {
    const a = t.kind === '+' || t.kind === '*' ? linear(t, x) : null;
    const rest = a && subs(e, { [t.key]: u });
    if (rest && !has(rest, x)) out.push([t, div(rest, a)]);
  }
  return out;
}

/** An integral with a new letter for a part of it. With limits, they change as well. */
export function substitution(e, wanted = null, a = null, b = null) {
  const x = pickLetter(e);
  const [name] = freeNames(e);
  const u = sym(name);
  let t = wanted;
  let rest;
  if (!t) {
    const ways = [...straight(e, x, u), ...swaps(e, x, u)].filter((s) => plan(s[1], name));
    if (!ways.length) {
      throw new MathUnsolvedError('No part of this has a derivative that is there, too.', { hint: 'Name the part yourself: usub(x*e^(x^2), x^2).' });
    }
    [t, rest] = ways.find((s) => isSingle(s[1], name) && has(s[1], name)) || ways[0];
  } else {
    if (!has(t, x) || t.key === x) {
      throw new MathDomainError(`The new letter has to stand for something with ${x} in it.`, { hint: 'An example: usub(2x*cos(x^2), x^2).' });
    }
    rest = swapIn(e, t, x, u);
    if (!rest) throw new MathUnsolvedError(`With ${name} = ${say(t)}, there is still an ${x} left.`, { hint: 'Try another part.' });
  }
  rest = simplify(rest);
  const start = substitute(t, rest, name, x);
  if (!a || !b) {
    const [f, way] = backwards(rest, name);
    const out = tidy(subs(f, { [name]: t }), e, x);
    const steps = [start, ...finish(howTo(rest, f, way, name), f), [`Put ${say(t)} back in for ${name}.`, treeOf(out)]];
    return [plusC(out), steps, 'C is any number.', null];
  }
  const [low, high] = [a, b].map((v) => simplify(subs(t, { [x]: v })));
  const [exact] = definite(e, x, a, b);
  const [out, more] = definite(rest, name, low, high);
  if (!sameValue(out, exact)) throw new MathDomainError(`${say(t)} turns around between the limits, so the limits can't change with it.`);
  const words = `The limits change, too: ${x} = ${say(a)} gives ${name} = ${say(low)}, and ${x} = ${say(b)} gives ${name} = ${say(high)}.`;
  return [out, [start, [words, [...integralOf(rest, name), treeOf(low), treeOf(high)]], ...more], '', null];
}

/** Where two curves cross, as decimals if there is no exact way. */
function crossings(d, x, a, b) {
  const exact = attempt(() => solve(d, ZERO, x), MathUnsolvedError);
  if (exact) return exact;
  const [low, high] = a && b ? [evalf(a), evalf(b)] : [-LOOK, LOOK];
  const run = compileReal(d);
  const out = new Solutions(x);
  const height = (v) => attempt(() => run({ [x]: v }), MathDomainError) ?? 0;
  let before = low;
  for (let k = 1; k <= LOOKS; k += 1) {
    const here = low + ((high - low) * k) / LOOKS;
    let [p, q] = [before, here];
    const one = height(p);
    if (one * height(q) < 0) {
      for (let i = 0; i < 60; i += 1) {
        const mid = (p + q) / 2;
        [p, q] = height(mid) * one > 0 ? [mid, q] : [p, mid];
      }
      out.rounded.push((p + q) / 2);
    }
    before = here;
  }
  return out;
}

export function partBetween(d, x, p, q) {
  const exact = isFloat(p) || isFloat(q) ? null : attempt(() => definite(d, x, p, q)[0], MathUnsolvedError);
  return exact ?? quad(compileReal(d), x, sizeOf(p), sizeOf(q));
}

export const totalOf = (parts) => (parts.some(isFloat) ? parts.reduce((sum, v) => sum + sizeOf(v), 0) : simplify(add(...parts)));

const needsNumbers = (a, b, example) => {
  if ([a, b].some((v) => letters(v).length || isEndless(v)) || sameValue(a, b)) {
    throw new MathDomainError('The two ends have to be different numbers.', { hint: `An example: ${example}.` });
  }
  return evalf(a) < evalf(b) ? [a, b] : [b, a];
};

/**
 * The letter, and `[from, to, upper, lower]` for each stretch where one curve stays above the other.
 * Without ends, it is between the outer places where they cross.
 */
export function piecesBetween(f, g, a, b, example) {
  const d = simplify(sub(f, g));
  if (isZero(d)) throw new MathDomainError('Both curves are the same, so there is no area between them.');
  const both = add(f, mul(num(2), g));
  const x = letters(both).length ? pickLetter(has(f, 'x') || has(g, 'x') ? both : d) : 'x';
  const other = letters(d).length > 1 && letters(d).find((v) => v !== x);
  if (other) throw new MathDomainError(`The value of ${other} is not known.`, { hint: 'Put a number in its place.' });
  const ends = a && b && needsNumbers(a, b, example);
  const zeros = has(d, x) ? crossings(d, x, a, b) : new Solutions(x);
  let spots;
  if (ends) {
    const [low, high] = ends.map((v) => evalf(v));
    spots = [ends[0], ...inRange(zeros.exact, ...ends, false, false), ...zeros.rounded.filter((v) => low < v && v < high), ends[1]];
  } else {
    spots = zeros.periodic ? [] : [...zeros.exact, ...zeros.rounded];
    if (spots.length < 2) {
      throw new MathDomainError("The curves don't enclose anything between two crossings.", { hint: `Give the two ends: ${example}.` });
    }
  }
  spots = sortBy(spots, (v) => [sizeOf(v)]);
  const run = compileReal(d);
  const signs = attempt(() => spots.slice(1).map((q, i) => run({ [x]: (sizeOf(spots[i]) + sizeOf(q)) / 2 }) > 0), MathDomainError);
  if (!signs) throw new MathDomainError(NOT_THERE);
  const turns = signs.map((s, i) => i).filter((i) => i && signs[i] !== signs[i - 1]);
  const cuts = [spots[0], ...turns.map((i) => spots[i]), spots.at(-1)];
  const ups = [signs[0], ...turns.map((i) => signs[i])];
  return [x, ups.map((up, i) => [cuts[i], cuts[i + 1], ...(up ? [f, g] : [g, f])])];
}

export function crossingSteps(pieces, given) {
  const starts = pieces.map(([p]) => p);
  const cuts = given ? starts.slice(1) : [...starts, pieces.at(-1)[1]];
  return cuts.length ? [['The curves cross at these places:', ['seq', ...cuts.map(treeFor)]]] : [];
}

/** The area between two curves, always counted as positive. Without ends, it is between the outer places where they cross. */
export function areaBetween(f, g, a = null, b = null) {
  const [x, pieces] = piecesBetween(f, g, a, b, 'areabetween(x^2, 0, 0, 3)');
  const called = (e) => (isZero(e) ? 'the x-axis' : say(e));
  const steps = crossingSteps(pieces, Boolean(a));
  const rows = [];
  const parts = pieces.map(([p, q, top, low]) => {
    const height = simplify(sub(top, low));
    const value = partBetween(height, x, p, q);
    rows.push([say(p), say(q), called(top), say(value)]);
    const words = `From ${say(p)} to ${say(q)}, ${called(top)} is above ${called(low)}.`;
    steps.push([`${words} Integrate the upper one minus the lower one, ${say(height)}.`, treeFor(value)]);
    return value;
  });
  const out = totalOf(parts);
  let note = '';
  if (parts.length > 1) {
    steps.push(['Add the parts.', treeFor(out)]);
    if (!isFloat(out)) {
      const less = isZero(g) ? '' : ` - ${g.kind === '+' ? `(${say(g)})` : say(g)}`;
      const signed = simplify(add(...parts.map((v, i) => (pieces[i][2] === f ? v : neg(v)))));
      note = `The integral of ${say(f)}${less} counts what is below as negative, so it is ${say(signed)}.`;
    }
  }
  return [out, steps, note, { head: ['from', 'to', 'on top', 'area'], rows }];
}

/** How high a function is on average between two ends. */
export function averageValue(e, a, b) {
  const x = letters(e).length ? pickLetter(e) : 'x';
  const [low, high] = needsNumbers(a, b, 'avgvalue(x^2, 0, 3)');
  const [whole] = definite(e, x, a, b);
  const wide = simplify(sub(b, a));
  const out = simplify(div(whole, wide));
  let note = '';
  if (letters(e).join() === x && !letters(out).length) {
    const same = attempt(() => solve(e, out, x), MathUnsolvedError, MathLimitError, MathConvergenceError);
    if (same && !same.everything && !same.ranges) {
      const spots = attempt(() => inRange(same.exact, low, high, true, true), MathLimitError) || [];
      spots.push(...same.rounded.filter((v) => evalf(low) < v && v < evalf(high)));
      const listed = sortBy(spots, (v) => [sizeOf(v)]).map(say);
      if (listed.length && listed.length <= 4) note = `The function has exactly this value at ${x} = ${listed.join(' and ')}.`;
    }
  }
  const steps = [
    ['Integrate from one end to the other.', ['rel', '=', [...integralOf(e, x), treeOf(a), treeOf(b)], treeOf(whole)]],
    [`Divide by the width, ${say(wide)}.`, treeOf(out)],
  ];
  return [out, steps, note, null];
}

/** The one function with this derivative and this value. */
export function fromSlope(d, at, value) {
  const x = letters(d).length ? pickLetter(d) : 'x';
  const [f] = backwards(d, x);
  const here = simplify(subs(f, { [x]: at }));
  const c = simplify(sub(value, here));
  const out = tidy(add(f, c), d, x);
  const C = ['sym', 'C'];
  const steps = [
    ['Every function with this derivative looks like this:', plusC(f)],
    [`At ${x} = ${say(at)}, it has to be ${say(value)}.`, ['rel', '=', ['add', treeOf(here), C], treeOf(value)]],
    ['Solve for C.', ['rel', '=', C, treeOf(c)]],
    ['Put it in.', treeOf(out)],
  ];
  return [out, steps, '', null];
}

/** The derivative of an integral with respect to a letter in its limits, by the fundamental theorem. */
export function slopeOfIntegral(e, t, a, b) {
  const names = [...new Set([...letters(a), ...letters(b)])];
  const [x] = names;
  if (names.length !== 1 || x === t) {
    throw new MathUnsolvedError('One of the limits needs a letter of its own, such as x.', { hint: 'An example: diffint(sin(t^2), t, 0, x).' });
  }
  if (has(e, x)) throw new MathUnsolvedError(`The function can't have an ${x} in it, only the limits can.`);
  const f = (v) => simplify(subs(e, { [t]: v }));
  const [da, db] = [a, b].map((v) => simplify(diff(v, x)));
  const steps = [said(`Call an antiderivative of ${say(e)} F. The integral is F(${say(b)}) - F(${say(a)}).`)];
  if (!isZero(db)) {
    const chain = db.key === '1' ? '' : `, and multiply by the derivative of ${say(b)}, the chain rule`;
    steps.push([`F' is the function itself. Put ${say(b)} into it${chain}.`, times(treeOf(f(b)), treeOf(db))]);
  }
  if (isZero(da)) steps.push(said(`The lower limit ${say(a)} doesn't change, so F(${say(a)}) is only a number, and its derivative is 0.`));
  else steps.push([`The lower limit has a letter, too, so the same for ${say(a)} is subtracted.`, ['neg', times(treeOf(f(a)), treeOf(da))]]);
  const part = (v, d) => (isZero(d) ? ZERO : mul(f(v), d));
  const out = simplify(sub(part(b, db), part(a, da)));
  return [out, finish(steps, out), 'No antiderivative was needed.', null];
}
